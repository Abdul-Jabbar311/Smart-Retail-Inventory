"""Compare fixed YOLO and SAHI settings on a development validation split."""

import argparse
from collections import Counter
from dataclasses import asdict
from itertools import product
import json
from pathlib import Path
import platform
from statistics import median
from time import perf_counter

from PIL import Image

from model import detector_config
from model.detector_config import configure_cpu, digest, is_empty_box, read_config
from model.evaluate import Detection, intersection_over_union, read_validation, score_counts

CONFIDENCES = (0.05, 0.10, 0.20, 0.30, 0.45)
PREDICTION_FLOOR = 0.01


def model_results(result):
    return [
        Detection(int(class_id), tuple(box), float(score))
        for box, class_id, score in zip(result.boxes.xyxy.tolist(), result.boxes.cls.tolist(),
                                       result.boxes.conf.tolist(), strict=True)
        if not is_empty_box(box)
    ]


def small_object_recall(predictions, labels, photos):
    matches = Counter()
    totals = Counter()
    for predicted, actual, photo in zip(predictions, labels, photos, strict=True):
        scale = 416 / max(photo.size)
        small = [(x2 - x1) * (y2 - y1) * scale**2 < 32**2
                 for x1, y1, x2, y2 in (item.xyxy for item in actual)]
        totals.update("small" if value else "larger" for value in small)
        available = list(range(len(actual)))
        for item in sorted(predicted, key=lambda box: box.score, reverse=True):
            overlaps = [
                (intersection_over_union(item.xyxy, actual[index].xyxy), index)
                for index in available if item.class_id == actual[index].class_id
            ]
            overlap, index = max(overlaps, default=(0, -1))
            if overlap >= 0.50:
                available.remove(index)
                matches["small" if small[index] else "larger"] += 1
    return {name: {"targets": totals[name], "matched": matches[name]} for name in ("small", "larger")}


def evaluate_predictions(raw, labels, paths, photos, classes, confidence):
    predicted = [[box for box in items if box.score >= confidence] for items in raw]
    names = [path.name for path in paths]
    return {**evaluate_counts(predicted, labels, names, classes),
            "by_size": small_object_recall(predicted, labels, photos)}


def evaluate_counts(predicted, labels, names, classes):
    metrics = score_counts(predicted, labels, names, len(classes), 0.50)
    by_class = {}
    for class_id, name in enumerate(classes):
        pred_class = [[Detection(0, box.xyxy, box.score) for box in row if box.class_id == class_id]
                      for row in predicted]
        label_class = [[Detection(0, box.xyxy) for box in row if box.class_id == class_id]
                       for row in labels]
        scored = score_counts(pred_class, label_class, names, 1, 0.50)
        by_class[name] = {key: value for key, value in scored.items() if key != "images"}
    return {**metrics, "classes": by_class}


def benchmark(predict, photos):
    # Warm up for this resolution or mode before timing the same photos.
    started = perf_counter()
    predict(photos[0])
    first_call = perf_counter() - started
    raw, times = [], []
    for photo in photos:
        started = perf_counter()
        raw.append(predict(photo))
        times.append(perf_counter() - started)
    return raw, {"first_call_ms": round(1000 * first_call, 1),
                 "median_ms": round(1000 * median(times), 1), "sample_count": len(times)}


def sahi_predictor(weights, size, tile, agnostic, threshold, merge):
    from sahi import AutoDetectionModel
    from sahi.predict import get_sliced_prediction

    detector = AutoDetectionModel.from_pretrained(
        model_type="ultralytics", model_path=str(weights), device="cpu",
        confidence_threshold=PREDICTION_FLOOR, image_size=size,
    )

    def predict(photo):
        result = get_sliced_prediction(
            photo, detector, slice_width=tile, slice_height=tile,
            overlap_width_ratio=0.20, overlap_height_ratio=0.20, perform_standard_pred=True,
            postprocess_type=merge, postprocess_match_metric="IOU" if merge == "NMS" else "IOS",
            postprocess_match_threshold=threshold, postprocess_class_agnostic=agnostic, verbose=0,
            force_postprocess_type=True,
        )
        return [Detection(item.category.id, tuple(item.bbox.to_xyxy()), float(item.score.value))
                for item in result.object_prediction_list]

    return predict


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, type=Path, help="Development dataset with images/val and labels/val.")
    parser.add_argument("--weights", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--sizes", nargs="+", default=(416, 640, 960, 1280), type=int)
    parser.add_argument("--threads", default=4, type=int)
    parser.add_argument("--tile", type=int, help="Run overlapping SAHI tiles using this size.")
    parser.add_argument("--mode", choices=("full", "tile", "both"), default="full")
    args = parser.parse_args()
    if args.mode != "full" and not args.tile:
        parser.error("Specify --tile to benchmark SAHI.")
    if not args.weights.is_file():
        parser.error("Use a verified local weights file.")
    classes = read_config()["classes"]
    if (args.dataset / "classes.txt").read_text(encoding="utf-8").splitlines() != classes:
        parser.error("Use the established five-brand class order.")
    paths, labels = read_validation(args.dataset)
    photos = []
    for path in paths:
        with Image.open(path) as image:
            photos.append(image.convert("RGB"))
    # The app's existing cache and the Git worktree are separate from this run.
    detector_config.OUTPUTS = args.output.resolve().parent / "runtime"
    configure_cpu(args.threads)
    from ultralytics import YOLO

    model = YOLO(str(args.weights.resolve()), task="detect")
    if list(model.names.values()) != classes:
        parser.error("The checkpoint class order differs from the dataset.")
    results = {"checkpoint_sha256": digest(args.weights), "weights": args.weights.name,
               "processor": platform.processor(), "threads": args.threads, "runs": []}
    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    configs = []
    if args.mode in ("full", "both"):
        configs += [("full", size, iou, agnostic, None) for size, (iou, agnostic) in product(
            args.sizes, ((0.45, True), (0.45, False), (0.65, False)),
        )]
    if args.mode in ("tile", "both"):
        configs += [("sahi", size, threshold, False, merge) for size, (merge, threshold) in product(
            args.sizes, (("NMS", 0.45), ("NMS", 0.60), ("GREEDYNMM", 0.55)),
        )]

    labels_json = [[asdict(box) for box in row] for row in labels]
    for run, (mode, size, iou, agnostic, merge) in enumerate(configs, 1):
        if mode == "full":
            def predict(photo):
                prediction = model.predict(photo, imgsz=size, rect=False, conf=PREDICTION_FLOOR, iou=iou,
                                           agnostic_nms=agnostic, max_det=100 if size == 416 else 300,
                                           device="cpu", verbose=False)[0]
                return model_results(prediction)
        else:
            predict = sahi_predictor(args.weights, size, args.tile, agnostic, iou, merge)
        raw, timing = benchmark(predict, photos)
        filename = f"predictions-{run:02}.json"
        (out / filename).write_text(json.dumps({
            "images": [path.name for path in paths], "labels": labels_json,
            "predictions": [[asdict(box) for box in row] for row in raw],
        }), encoding="utf-8")
        settings = {"mode": mode, "imgsz": size, "tile": args.tile if mode == "sahi" else None,
                    "iou": iou, "agnostic": agnostic, "merge": merge,
                    "timing": timing, "predictions_file": filename}
        for confidence in CONFIDENCES:
            stats = evaluate_predictions(raw, labels, paths, photos, classes, confidence)
            results["runs"].append({**settings, "confidence": confidence, **stats})
        best = max(results["runs"][-len(CONFIDENCES):], key=lambda entry: (entry["f1"], -entry["count_mae"]))
        overlap = "IOS" if merge == "GREEDYNMM" else "IoU"
        print(f"{mode} {size} {merge or 'NMS'} {overlap} {iou} across={agnostic}: F1={best['f1']:.3f}, "
              f"MAE={best['count_mae']:.3f}, conf={best['confidence']}, {timing['median_ms']} ms", flush=True)
        (out / "report.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
