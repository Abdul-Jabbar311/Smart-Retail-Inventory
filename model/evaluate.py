"""Measure a trained five-brand checkpoint on Day 3 validation images."""

import argparse
from collections import Counter
from dataclasses import dataclass
from itertools import product
import json
from pathlib import Path
import re

from model.detector_config import (
    OUTPUTS, ROOT, configure_cpu, development_fingerprints, digest, new_run,
    read_config, write_development_yaml,
)


@dataclass(frozen=True)
class Detection:
    class_id: int
    xyxy: tuple[float, float, float, float]
    score: float = 1.0


def intersection_over_union(left, right):
    lx1, ly1, lx2, ly2 = left
    rx1, ry1, rx2, ry2 = right
    width = max(0.0, min(lx2, rx2) - max(lx1, rx1))
    height = max(0.0, min(ly2, ry2) - max(ly1, ry1))
    overlap = width * height
    union = (lx2 - lx1) * (ly2 - ly1) + (rx2 - rx1) * (ry2 - ry1) - overlap
    return overlap / union if union else 0.0


def score_counts(predictions, labels, image_names, class_count, match_iou):
    """Match each labeled unit to at most one prediction of the same brand."""
    tp = fp = fn = absolute_error = exact = 0
    details = []
    for image, predicted, labeled in zip(image_names, predictions, labels, strict=True):
        remaining = list(labeled)
        for box in sorted(predicted, key=lambda item: item.score, reverse=True):
            overlaps = [
                intersection_over_union(box.xyxy, actual.xyxy)
                if box.class_id == actual.class_id else -1.0
                for actual in remaining
            ]
            best = max(range(len(overlaps)), key=overlaps.__getitem__, default=None)
            if best is not None and overlaps[best] >= match_iou:
                remaining.pop(best)
        missed = len(remaining)
        matched = len(labeled) - missed
        extras = len(predicted) - matched
        tp += matched
        fp += extras
        fn += missed

        actual_counts = Counter(box.class_id for box in labeled)
        predicted_counts = Counter(box.class_id for box in predicted)
        actual = [actual_counts[index] for index in range(class_count)]
        predicted = [predicted_counts[index] for index in range(class_count)]
        absolute_error += sum(abs(a - b) for a, b in zip(actual, predicted, strict=True))
        exact += sum(a == b for a, b in zip(actual, predicted, strict=True))
        details.append({
            "image": image, "actual": actual, "predicted": predicted,
            "correct_boxes": matched, "false_positives": extras, "missed_boxes": missed,
        })

    pairs = len(details) * class_count
    return {
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall": tp / (tp + fn) if tp + fn else 0.0,
        "f1": 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0.0,
        "count_mae": absolute_error / pairs,
        "exact_count_rate": exact / pairs,
        "correct_boxes": tp,
        "false_positives": fp,
        "missed_boxes": fn,
        "images": details,
    }


def read_validation(root, *, split="val"):
    from PIL import Image

    if split not in ("val", "test"):
        raise ValueError("Choose a validation or test split.")
    images = sorted(path for path in (root / "images" / split).iterdir()
                    if path.suffix.lower() in {".jpg", ".jpeg", ".png"})
    if not images:
        raise ValueError(f"The {split} split has no images.")
    all_labels = []
    for path in images:
        with Image.open(path) as image:
            width, height = image.size
        labels = []
        for row in (root / "labels" / split / f"{path.stem}.txt").read_text().splitlines():
            if row.strip():
                class_id, x, y, w, h = map(float, row.split())
                labels.append(Detection(int(class_id), (
                    (x - w / 2) * width, (y - h / 2) * height,
                    (x + w / 2) * width, (y + h / 2) * height,
                )))
        all_labels.append(labels)
    return images, all_labels


def pick_thresholds(model, images, labels, config, predict_options, operating_point=None):
    validation = config["validation"]
    image_names = [image.name for image in images]
    report = []
    for nms_iou, across_brands in product(
        validation["nms_iou_grid"], validation["agnostic_nms_grid"],
    ):
        raw = model.predict(
            source=[str(path) for path in images],
            conf=min(validation["confidence_grid"]), iou=nms_iou,
            agnostic_nms=across_brands, **predict_options,
        )
        if [Path(result.path).name for result in raw] != image_names:
            raise RuntimeError("Prediction order did not match the validation images.")
        detections = [
            [Detection(int(class_id), tuple(box), float(score))
             for box, class_id, score in zip(
                 result.boxes.xyxy.tolist(), result.boxes.cls.tolist(),
                 result.boxes.conf.tolist(), strict=True,
             )]
            for result in raw
        ]
        for confidence in validation["confidence_grid"]:
            filtered = [[box for box in boxes if box.score >= confidence] for boxes in detections]
            stats = score_counts(
                filtered, labels, image_names, len(config["classes"]), validation["match_iou"],
            )
            report.append({
                "confidence": confidence, "nms_iou": nms_iou,
                "agnostic_nms": across_brands, **stats,
            })
    # Prefer correct localized detections. Use count error to break ties.
    if operating_point is None:
        best = min(report, key=lambda row: (-row["f1"], row["count_mae"],
                                           -row["confidence"], row["nms_iou"]))
    else:
        best = next(row for row in report if (
            row["confidence"], row["nms_iou"], row["agnostic_nms"]
        ) == operating_point)
    grid = [{key: value for key, value in row.items() if key != "images"} for row in report]
    return best, grid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("training_run", help="Local Day 3 training run containing best.pt.")
    parser.add_argument("--name", help="Choose a new evaluation output folder under outputs/day3.")
    parser.add_argument("--imgsz", type=int, help="Override the validation input size in pixels.")
    parser.add_argument(
        "--operating-point", nargs=3, metavar=("CONF", "IOU", "MODE"),
        help="Report a specific grid setting. MODE is within-brand or across-brands.",
    )
    args = parser.parse_args()
    if args.imgsz is not None and (args.imgsz < 32 or args.imgsz % 32):
        parser.error("The input size must be a positive multiple of 32.")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", args.training_run):
        parser.error("Use lowercase letters, numbers, and hyphens for the training run.")
    trained = OUTPUTS / args.training_run
    checkpoint = trained / "weights" / "best.pt"
    record = json.loads((trained / "training.json").read_text(encoding="utf-8"))
    checksum = digest(checkpoint)
    if record.get("checkpoint_sha256") != checksum:
        parser.error("The checkpoint hash does not match the training record.")

    config = read_config()
    validation = config["validation"]
    operating_point = None
    if args.operating_point:
        confidence, nms_iou, mode = args.operating_point
        try:
            operating_point = (float(confidence), float(nms_iou), mode == "across-brands")
        except ValueError:
            parser.error("Confidence and overlap must be numbers.")
        if (mode not in {"within-brand", "across-brands"}
                or operating_point[0] not in validation["confidence_grid"]
                or operating_point[1] not in validation["nms_iou_grid"]
                or operating_point[2] not in validation["agnostic_nms_grid"]):
            parser.error("Choose a confidence, overlap, and mode from the configured validation grid.")
    fingerprints = development_fingerprints(config)
    if record["data"]["val"] != fingerprints["val"]:
        parser.error("The validation split has changed since training.")
    training = record["parameters"]
    image_size = args.imgsz if args.imgsz is not None else training["imgsz"]
    suffix = f"-{image_size}" if args.imgsz is not None else ""
    run = new_run(args.name or f"validate-{args.training_run}{suffix}")
    data = write_development_yaml(config, run)
    images, labels = read_validation(ROOT / config["dataset"])
    configure_cpu(config["cpu_threads"])

    from ultralytics import YOLO

    model = YOLO(str(checkpoint), task="detect")
    if [model.names[index] for index in range(len(model.names))] != config["classes"]:
        raise ValueError("The trained model labels do not match the five-brand class order.")

    result = model.val(
        data=str(data), split="val", device="cpu",
        imgsz=image_size, batch=training["batch"], workers=0,
        conf=validation["ap_confidence"], iou=validation["ap_nms_iou"],
        max_det=validation["max_det"], project=str(run), name="metrics",
        verbose=False, plots=False, rect=False,
    )
    boxes = result.box
    metrics = {
        "precision": float(boxes.mp),
        "recall": float(boxes.mr),
        "map50": float(boxes.map50),
        "map50_95": float(boxes.map),
        "per_class": {
            config["classes"][int(index)]: {
                "precision": float(boxes.p[row]),
                "recall": float(boxes.r[row]),
                "ap50": float(boxes.ap50[row]),
                "ap50_95": float(boxes.ap[row]),
            }
            for row, index in enumerate(boxes.ap_class_index)
        },
    }
    options = {
        "device": "cpu", "imgsz": image_size,
        "max_det": validation["max_det"], "verbose": False, "rect": False,
    }
    chosen, grid = pick_thresholds(model, images, labels, config, options, operating_point)
    annotated = run / "annotated"
    annotated.mkdir()
    for prediction in model.predict(
        source=[str(path) for path in images], conf=chosen["confidence"],
        iou=chosen["nms_iou"], agnostic_nms=chosen["agnostic_nms"], **options,
    ):
        prediction.save(filename=str(annotated / Path(prediction.path).name))

    report = {
        "split": "val",
        "validation_data": fingerprints["val"],
        "model_sha256": checksum,
        "classes": config["classes"],
        "images": len(images),
        "labeled_boxes": sum(map(len, labels)),
        "image_size": image_size,
        "metrics": metrics,
        "thresholds": chosen,
        "grid": grid,
    }
    (run / "validation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: metrics[key] for key in ("precision", "recall", "map50", "map50_95")}))
    print(f"Saved {run.relative_to(ROOT)} with {len(images)} validation annotations.")


if __name__ == "__main__":
    main()
