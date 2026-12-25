"""Compare expanded detectors at predeclared inventory operating points."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
from time import perf_counter

from PIL import Image

from model import detector_config
from model.balance_report import gate_failures
from model.crowd_eval import benchmark, evaluate_predictions, model_results
from model.crowd_report import ap_summary
from model.crowd_train import CLASSES
from model.evaluate import read_validation


REFERENCE_POINTS = (
    ("live-416", {"imgsz": 416, "conf": 0.45, "iou": 0.45, "agnostic_nms": True, "max_det": 100}),
    ("crowded-960", {"imgsz": 960, "conf": 0.20, "iou": 0.65, "agnostic_nms": False, "max_det": 300}),
)
MIDPOINT = ("shelf-640", {"imgsz": 640, "conf": 0.30, "iou": 0.50, "agnostic_nms": True, "max_det": 200})


def open_development(path):
    if (path / "classes.txt").read_text(encoding="utf-8").splitlines() != list(CLASSES):
        raise ValueError("Use the established five-class order in both development sets.")
    files, boxes = read_validation(path)
    photos = []
    for path in files:
        with Image.open(path) as photo:
            photos.append(photo.convert("RGB"))
    return files, boxes, photos


def evaluate(model, development, settings):
    paths, labels, photos = development
    options = {**settings, "conf": 0.01}

    def predict(photo):
        result, = model.predict(photo, device="cpu", verbose=False, rect=False, **options)
        return model_results(result)

    raw, timing = benchmark(predict, photos)
    stats = evaluate_predictions(raw, labels, paths, photos, CLASSES, settings["conf"])
    ap = ap_summary([[asdict(box) for box in row] for row in raw], [[asdict(box) for box in row] for row in labels])
    return {**stats, "average_precision": ap, "timing": timing, "settings": settings,
            "image_names": [image.name for image in paths]}


def compare(args):
    args.output.mkdir(parents=True, exist_ok=False)
    data = {"original": open_development(args.original), "crowded": open_development(args.crowded)}
    detector_config.OUTPUTS = args.output / "runtime"
    detector_config.configure_cpu(4)
    from ultralytics import YOLO

    reference = json.loads(args.prior.read_bytes())
    baseline = reference["models"][0]
    for name, subset in data.items():
        actual = [path.name for path in subset[0]]
        expected = [entry["image"] for entry in baseline[name]["images"]]
        if actual != expected:
            raise ValueError(f"The fixed comparison would use a different {name} image list.")
    if args.previous_results:
        rows = json.loads(args.previous_results.read_bytes())["models"]
        prefix = f"{args.run_label or 'reviewed'}-"
        references = []
    else:
        rows = []
        prefix = f"{args.run_label or 'expanded'}-"
        references = [("prior-balanced-n", args.prior_n, "balanced-n"), ("prior-balanced-s", args.prior_s, "balanced-s")]
    references.extend([(prefix + "yolo11n", args.weights_n, None), (prefix + "yolo11s", args.weights_s, None)])
    if any(row["model"].startswith(prefix) for row in rows):
        raise ValueError("Use a new label for the two checkpoints being evaluated.")
    points = (*REFERENCE_POINTS, MIDPOINT) if args.include_midpoint else REFERENCE_POINTS
    for name, checkpoint, earlier in references:
        digest = detector_config.digest(checkpoint)
        if earlier:
            expected_hash = next(row["sha256"] for row in reference["models"] if row["name"] == earlier)
        else:
            expected_hash = json.loads((checkpoint.parent.parent / "experiment.json").read_bytes())["best_sha256"]
        if digest != expected_hash:
            raise ValueError(f"The checkpoint changed after recording its hash: {name}")
        checkpoint_start = perf_counter()
        model = YOLO(str(checkpoint.resolve()), task="detect")
        cold_load_ms = 1000 * (perf_counter() - checkpoint_start)
        if tuple(model.names.values()) != CLASSES:
            raise ValueError(f"The model label order changed: {name}")
        for point, settings in points:
            assessments = {name: evaluate(model, subset, settings) for name, subset in data.items()}
            failures = gate_failures(assessments["original"], assessments["crowded"], baseline["original"], baseline["crowded"])
            rows.append({"model": name, "point": point, **assessments, "gate_failures": failures,
                         "sha256": digest, "weight_load_ms": cold_load_ms})
            original, crowded = assessments["original"], assessments["crowded"]
            print(name, point, "original", original["correct_boxes"], round(original["count_mae"], 3),
                  "crowded", crowded["correct_boxes"], round(crowded["count_mae"], 3), failures, flush=True)
            (args.output / "comparison.json").write_text(json.dumps({"baseline": baseline, "models": rows}, indent=2) + "\n",
                                                         encoding="utf-8")
    passed = [row for row in rows if row["model"].startswith(prefix) and not row["gate_failures"]]
    selected = max(passed, key=lambda row: sum(item["recall"] for item in row["crowded"]["classes"].values()), default=None)
    summary = {"baseline": baseline, "models": rows, "selected": selected}
    (args.output / "comparison.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("Eligible expanded model:", selected["model"] if selected else None, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "crowded", "prior", "prior-n", "prior-s", "weights-n", "weights-s", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--previous-results", type=Path)
    parser.add_argument("--run-label", choices=("bottles",))
    parser.add_argument("--include-midpoint", action="store_true")
    compare(parser.parse_args())


if __name__ == "__main__":
    main()
