"""Select the cloud operating point on validation and compare frozen models."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
from shutil import copyfile
from statistics import median
from time import perf_counter

from PIL import Image

from app.inference import DetectionMode, InferenceService, YoloDetector
from app.products import PRODUCTS
from model import detector_config
from model.balance_data import image_hash
from model.crowd_eval import evaluate_counts, model_results
from model.crowd_report import ap_summary
from model.evaluate import Detection, read_validation, score_counts

ROOT = detector_config.ROOT
MODEL_ID = "retail-yolo11n-release-v1"
NAMES = [item.name for item in PRODUCTS]
CLASS_IDS = {item.id: index for index, item in enumerate(PRODUCTS)}


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")


def checked_copy(source, target, checksum):
    if detector_config.digest(source) != checksum:
        raise ValueError(f"Checksum mismatch for {source.name}.")
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        copyfile(source, target)
    if detector_config.digest(target) != checksum:
        raise ValueError(f"Checksum mismatch after staging {target.name}.")


def select_on_validation(checkpoint, dataset):
    from ultralytics import YOLO

    paths, labels = read_validation(dataset)
    names = [path.name for path in paths]
    model = YOLO(str(checkpoint), task="detect")
    if list(model.names.values()) != NAMES:
        raise ValueError("The candidate must use the approved class order.")
    grid = []
    for size in (512, 640, 800):
        raw = [model_results(result) for result in model.predict(
            source=[str(path) for path in paths], stream=True, batch=1, imgsz=size,
            conf=0.05, iou=0.50, agnostic_nms=True, max_det=160, rect=False, device="cpu", verbose=False,
        )]
        for confidence in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50):
            selected = [[item for item in row if item.score >= confidence] for row in raw]
            metrics = score_counts(selected, labels, names, len(NAMES), 0.50)
            grid.append({key: value for key, value in metrics.items() if key != "images"}
                        | {"imgsz": size, "confidence": confidence})
    chosen = min(grid, key=lambda row: (-row["f1"], row["count_mae"], row["imgsz"], -row["confidence"]))
    return chosen, grid


def verify_heldout(heldout, data_root):
    def signatures(dataset, splits):
        result = []
        for split in splits:
            for path in sorted((dataset / "images" / split).glob("*")):
                if path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                    continue
                with Image.open(path) as image:
                    result.append((path.name, detector_config.digest(path), image_hash(image)))
        return result

    development = signatures(data_root, ("train", "val"))
    reference = [row for dataset in heldout for row in signatures(dataset, ("test",))]
    for name, checksum, visual in reference:
        for prior, sha, prior_visual in development:
            if checksum == sha or (visual ^ prior_visual).bit_count() <= 16:
                raise ValueError(f"Evaluation overlap needs review for {name} and {prior}.")
    return len(reference)


def benchmark(inference, paths, labels):
    cold_start = perf_counter()
    inference.predict(paths[0].read_bytes(), mode=DetectionMode.PRESENTATION)
    setup_seconds = perf_counter() - cold_start
    predicted, timings = [], []
    for path in paths:
        start = perf_counter()
        result = inference.predict(path.read_bytes(), mode=DetectionMode.PRESENTATION)
        predicted.append([Detection(CLASS_IDS[item.product_id], item.box, item.confidence)
                          for item in result.detections])
        timings.append(perf_counter() - start)
    metrics = evaluate_counts(predicted, labels, [path.name for path in paths], NAMES)
    precision = ap_summary([[asdict(box) for box in row] for row in predicted],
                           [[asdict(box) for box in row] for row in labels])
    metrics.update(model_id=result.model_version, average_precision=precision,
                   first_seconds=setup_seconds, median_seconds=median(timings))
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--run", type=Path, required=True)
    args = parser.parse_args()
    project, run = args.workspace.resolve(), args.run.resolve()
    dataset = run / "data"
    candidate = run / "training/detector/weights/best.pt"
    checksum = load_json(run / "training/recipe.json")["checkpoint_sha256"]
    selected_path = ROOT / "weights/day7" / f"{MODEL_ID}.pt"
    checked_copy(candidate, selected_path, checksum)
    detector_config.OUTPUTS = run / "evaluation-runtime"
    detector_config.configure_cpu(2)

    frozen = run / "cloud-manifest.json"
    selection = run / "validation-selection.json"
    if frozen.exists():
        manifest = load_json(frozen)
        chosen = load_json(selection)["selected"]
        if (
            manifest["checkpoint"]["sha256"] != checksum
            or manifest["model_id"] != MODEL_ID
            or any(manifest["inference"][key] != chosen[key] for key in ("imgsz", "confidence"))
        ):
            raise ValueError("Frozen evaluation settings no longer match the validation receipt.")
    else:
        chosen, grid = select_on_validation(selected_path, dataset)
        manifest = {
            "schema_version": 1, "task": "detect", "classes": NAMES,
            "runtime": {"python": "3.11", "device": "cpu", "cpu_threads": 2,
                        "torch": "2.12.0+cpu", "torchvision": "0.27.0+cpu", "ultralytics": "8.4.251"},
            "model_id": MODEL_ID,
            "checkpoint": {"path": selected_path.relative_to(ROOT).as_posix(), "bytes": selected_path.stat().st_size,
                           "sha256": checksum, "license": "AGPL-3.0",
                           "source": "Day 7 release-cleared YOLO11n fine-tune"},
            "inference": {"imgsz": chosen["imgsz"], "confidence": chosen["confidence"],
                          "nms_iou": 0.50, "agnostic_nms": True, "rect": False, "max_det": 160},
        }
        save_json(selection, {"selected": chosen, "grid": grid})
        save_json(frozen, manifest)
    print("Frozen validation operating point", manifest["inference"], flush=True)

    first = load_json(ROOT / "model/enhanced-manifest.json")["checkpoint"]
    second = load_json(ROOT / "model/presentation-manifest.json")["brand_classifier"]
    for relative, metadata in ((Path(first["path"]), first), (Path("weights") / second["file"], second)):
        checked_copy(project / relative, ROOT / relative, metadata["sha256"])
    heldout = [project / "outputs/day6/model-selection/independent", project / "outputs/day6/shelf-diagnostic/fresh"]
    checked = verify_heldout(heldout, dataset)
    tests = [read_validation(path, split="test") for path in heldout]
    paths = [path for images, _ in tests for path in images]
    labels = [row for _, annotations in tests for row in annotations]
    if checked != len(paths):
        raise ValueError("Evaluation image coverage changed.")
    previous = benchmark(InferenceService(), paths, labels)
    candidate = benchmark(InferenceService(presentation_detector=YoloDetector(frozen)), paths, labels)
    comparison = {"images": len(paths), "labeled": sum(map(len, labels)),
                  "hybrid": previous, "release_candidate": candidate}
    save_json(run / "comparison.json", comparison)
    keys = ("model_id", "precision", "recall", "f1", "count_mae", "exact_count_rate", "median_seconds")
    for row in (previous, candidate):
        print({key: row[key] for key in keys}, flush=True)


if __name__ == "__main__":
    main()
