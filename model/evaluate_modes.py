"""Freeze the two Scan Shelf modes and evaluate each on the same held-out photos."""

import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from time import perf_counter

from app.inference import DetectionMode, InferenceService, MODE_MANIFESTS, _read_spec, decode_image
from app.products import PRODUCTS
from model import detector_config
from model.crowd_eval import evaluate_counts, model_results
from model.crowd_report import ap_summary
from model.evaluate import Detection, read_validation


CLASSES = tuple(product.name for product in PRODUCTS)
CLASS_IDS = {product.id: i for i, product in enumerate(PRODUCTS)}
PACKED_REFERENCE_MINIMUM = 15
AP_SCORE_FLOOR = 0.01
ORIGINAL_MODES = (DetectionMode.STANDARD, DetectionMode.CROWDED)


def write_once(path, report):
    with path.open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2)
        file.write("\n")


def profiles():
    configs = {}
    for mode in ORIGINAL_MODES:
        manifest = MODE_MANIFESTS[mode]
        spec = _read_spec(manifest)
        data = json.loads(manifest.read_bytes())
        if spec.classes != CLASSES:
            raise ValueError("Both frozen checkpoints must have the project class order.")
        configs[mode] = {"model_id": spec.version, "manifest_sha256": detector_config.digest(manifest),
                         "weights_sha256": data["checkpoint"]["sha256"], "inference": data["inference"],
                         "runtime": data["runtime"], "classes": list(spec.classes)}
    if len({row["model_id"] for row in configs.values()}) != len(configs):
        raise ValueError("The two profiles require distinct model versions for scan history.")
    return configs


def freeze(output):
    configs = profiles()
    output.mkdir(parents=True, exist_ok=False)
    write_once(output / "locked.json", {"frozen_at_utc": datetime.now(timezone.utc).isoformat(),
                                      "profiles": configs, "packed_reference_minimum": PACKED_REFERENCE_MINIMUM,
                                      "ap_score_floor": AP_SCORE_FLOOR})
    return configs


def held_out_inputs(dataset):
    file_paths, labels = read_validation(dataset, split="test")
    if (dataset / "classes.txt").read_text(encoding="utf-8").splitlines() != list(CLASSES):
        raise ValueError("The held-out labels must use the frozen class IDs.")
    with (dataset / "groups.csv").open(encoding="utf-8", newline="") as file:
        groups = {row["image"].removeprefix("test/"): row["group"] for row in csv.DictReader(file)
                  if row["image"].startswith("test/")}
    if set(groups) != {path.name for path in file_paths}:
        raise ValueError("The held-out groups must cover the same photos as the labels.")
    contents, fingerprints = [], []
    for path in file_paths:
        contents.append(path.read_bytes())
        annotation = dataset / "labels/test" / path.with_suffix(".txt").name
        fingerprints.append((path.name, sha256(contents[-1]).hexdigest(), detector_config.digest(annotation)))
    coverage = {"images": len(file_paths), "source_groups": len(set(groups.values())),
                "labeled_units": sum(map(len, labels)), "maximum_labeled_units_in_one_photo": max(map(len, labels)),
                "packed_reference_photos": sum(len(row) >= PACKED_REFERENCE_MINIMUM for row in labels),
                "photos": [{"name": path.name, "group": groups[path.name], "labeled_units": len(row)}
                           for path, row in zip(file_paths, labels, strict=True)]}
    split_sha = sha256(json.dumps(fingerprints, sort_keys=True).encode()).hexdigest()
    return file_paths, contents, labels, coverage, split_sha


def benchmark(mode, dataset, output):
    frozen = json.loads((output / "locked.json").read_bytes())
    if (frozen["profiles"] != profiles() or frozen["packed_reference_minimum"] != PACKED_REFERENCE_MINIMUM
            or frozen["ap_score_floor"] != AP_SCORE_FLOOR):
        raise ValueError("Both profiles and the scoring protocol must match the freeze record.")
    destination = output / f"{mode}.json"
    if destination.exists():
        raise FileExistsError("This frozen profile has already been evaluated.")

    paths, uploads, labels, coverage, split_sha = held_out_inputs(dataset)
    detector_config.OUTPUTS = output / f"runtime-{mode}"
    service = InferenceService()
    started = perf_counter()
    first = service.predict(uploads[0], mode=mode)
    cold_ms = (perf_counter() - started) * 1000
    if first.model_version != frozen["profiles"][mode]["model_id"]:
        raise ValueError("The application loaded a different checkpoint from the frozen profile.")
    predictions, times = [], []
    for upload in uploads:
        started = perf_counter()
        result = service.predict(upload, mode=mode)
        times.append((perf_counter() - started) * 1000)
        predictions.append([Detection(CLASS_IDS[box.product_id], box.box, box.confidence) for box in result.detections])

    from ultralytics import YOLO

    spec = _read_spec(MODE_MANIFESTS[mode])
    ranked_model = YOLO(str(spec.weights), task="detect")
    ranked = []
    for upload in uploads:
        with decode_image(upload) as photo:
            row, = ranked_model.predict(source=photo, **{**spec.options, "conf": AP_SCORE_FLOOR})
            ranked.append([asdict(box) for box in model_results(row)])
    ap = ap_summary(ranked, [[asdict(box) for box in row] for row in labels])
    counts = evaluate_counts(predictions, labels, [path.name for path in paths], CLASSES)
    report = {"mode": mode, "profile": frozen["profiles"][mode], "test_sha256": split_sha,
              "coverage": coverage, "metrics": counts, "average_precision": ap,
              "cpu_timing": {"cold_first_scan_ms": cold_ms, "warm_median_ms": median(times), "warm_samples_ms": times}}
    write_once(destination, report)
    return {"mode": mode, "coverage": coverage, "precision": counts["precision"], "recall": counts["recall"],
            "f1": counts["f1"], "count_mae": counts["count_mae"], "mAP50": ap["map50"],
            "mAP50_95": ap["map50_95"], "cold_ms": cold_ms, "warm_ms": median(times)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    tasks = parser.add_subparsers(dest="task", required=True)
    tasks.add_parser("freeze").add_argument("--output", type=Path, required=True)
    run = tasks.add_parser("run")
    run.add_argument("--output", type=Path, required=True)
    run.add_argument("--dataset", type=Path, required=True)
    run.add_argument("--mode", type=DetectionMode, choices=ORIGINAL_MODES, required=True)
    args = parser.parse_args()
    result = freeze(args.output) if args.task == "freeze" else benchmark(args.mode, args.dataset, args.output)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
