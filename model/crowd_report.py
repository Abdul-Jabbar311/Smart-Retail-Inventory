"""Build a numeric and visual comparison from recorded validation detections."""

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from model.evaluate import intersection_over_union

CLASSES = ("Coca-Cola", "Pepsi", "Sprite", "Fanta", "7UP")
COLORS = ("#E94250", "#68AEFF", "#36C483", "#F8A34C", "#C187F5")


def ap_summary(predictions, labels):
    """Compute interpolated AP for the five classes at IoU 0.50 to 0.95."""
    by_class = {}
    thresholds = [value / 100 for value in range(50, 100, 5)]
    for class_id, name in enumerate(CLASSES):
        targets = [[box["xyxy"] for box in row if box["class_id"] == class_id] for row in labels]
        count = sum(len(row) for row in targets)
        if not count:
            continue
        ranked = sorted(((box["score"], image, box["xyxy"])
                         for image, row in enumerate(predictions)
                         for box in row if box["class_id"] == class_id), reverse=True)
        evaluations = []
        for threshold in thresholds:
            available = [set(range(len(row))) for row in targets]
            hits = []
            for _, image, box in ranked:
                match, best = max(
                    ((intersection_over_union(box, targets[image][index]), index)
                     for index in sorted(available[image])), default=(0, -1),
                )
                hit = match >= threshold
                if hit:
                    available[image].remove(best)
                hits.append(hit)
            precision = np.cumsum(hits) / np.arange(1, len(hits) + 1)
            recall = np.cumsum(hits) / count
            interpolated = [float(np.max(precision[recall >= target], initial=0.0))
                            for target in np.linspace(0, 1, 101)]
            evaluations.append(sum(interpolated) / len(interpolated))
        by_class[name] = {"labels": count, "ap50": evaluations[0], "ap50_95": float(np.mean(evaluations))}
    return {"map50": float(np.mean([row["ap50"] for row in by_class.values()])),
            "map50_95": float(np.mean([row["ap50_95"] for row in by_class.values()])), "classes": by_class}


def baseline(report):
    return next(entry for entry in report["runs"]
                if (entry["mode"], entry["imgsz"], entry["iou"], entry["agnostic"], entry["confidence"])
                == ("full", 416, 0.45, True, 0.45))


def best_run(report, baseline_mae):
    eligible = [row for row in report["runs"] if row["count_mae"] <= baseline_mae]
    return max(eligible or report["runs"],
               key=lambda row: (row["f1"], -row["count_mae"], -row["timing"]["median_ms"]))


def render_panel(path, boxes, title, details):
    with Image.open(path) as source:
        photo = source.convert("RGB")
    old_width, old_height = photo.size
    photo.thumbnail((490, 670))
    sx, sy = photo.width / old_width, photo.height / old_height
    canvas = Image.new("RGB", (518, 805), "#17212c")
    left, top = (canvas.width - photo.width) // 2, 80
    canvas.paste(photo, (left, top))
    draw = ImageDraw.Draw(canvas)
    draw.text((16, 15), title, font=ImageFont.load_default(size=21), fill="#ffffff")
    font = ImageFont.load_default(size=13)
    count = Counter(box["class_id"] for box in boxes)
    draw.text((16, 47), details, font=font, fill="#cdd9e6")
    for box in boxes:
        x1, y1, x2, y2 = box["xyxy"]
        color = COLORS[box["class_id"]]
        draw.rectangle((left + x1 * sx, top + y1 * sy, left + x2 * sx, top + y2 * sy),
                       outline=color, width=2)
    for class_id, name in enumerate(CLASSES):
        offset = 15 + class_id * 100
        draw.rectangle((offset, 769, offset + 9, 778), fill=COLORS[class_id])
        draw.text((offset + 13, 765), f"{name} {count[class_id]}", font=font, fill="#ffffff")
    return canvas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidates", type=Path, required=True, nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    before_doc = json.loads(args.baseline.read_bytes())
    before = baseline(before_doc)
    candidate_pool = []
    compared = []
    for path in args.candidates:
        doc = json.loads(path.read_bytes())
        entry = best_run(doc, before["count_mae"])
        data = json.loads((path.parent / entry["predictions_file"]).read_bytes())
        compared.append({"experiment": path.parent.name, "weights": doc["weights"],
                         "sha256": doc["checkpoint_sha256"], **entry,
                         "average_precision": ap_summary(data["predictions"], data["labels"])})
        candidate_pool.append((entry, path, data))
    eligible = [item for item in candidate_pool if item[0]["count_mae"] <= before["count_mae"]]
    winning, winning_path, predictions_after = max(
        eligible or candidate_pool, key=lambda entry: (entry[0]["f1"], -entry[0]["count_mae"]),
    )
    predictions_before = json.loads((args.baseline.parent / before["predictions_file"]).read_bytes())
    if predictions_before["images"] != predictions_after["images"] or predictions_before["labels"] != predictions_after["labels"]:
        raise ValueError("The model reports do not use the same photos and labels.")
    comparison = {"baseline": {**before, "average_precision": ap_summary(
        predictions_before["predictions"], predictions_before["labels"])},
        "candidates": compared, "selected": winning_path.parent.name}
    (args.output / "comparison.json").write_text(json.dumps(comparison, indent=2), encoding="utf-8")
    # Show the densest two photos plus the most diverse scene by ground truth only.
    labels = predictions_before["labels"]
    order = sorted(range(len(labels)), key=lambda index: (-len(labels[index]), predictions_before["images"][index]))
    diverse = max(range(len(labels)), key=lambda index: (len({box["class_id"] for box in labels[index]}), len(labels[index])))
    for index in dict.fromkeys((*order[:2], diverse)):
        name = predictions_before["images"][index]
        photo = args.dataset / "images" / "val" / name
        old_boxes = [box for box in predictions_before["predictions"][index] if box["score"] >= before["confidence"]]
        new_boxes = [box for box in predictions_after["predictions"][index] if box["score"] >= winning["confidence"]]
        before_stats, after_stats = before["images"][index], winning["images"][index]
        panels = [
            render_panel(photo, labels[index], "Reviewed reference", f"{name} | {len(labels[index])} reviewed units"),
            render_panel(photo, old_boxes, "Before | Day 5 detector",
                         f"{before_stats['correct_boxes']} matched | {len(old_boxes)} predicted"),
            render_panel(photo, new_boxes, "After | development candidate",
                         f"{after_stats['correct_boxes']} matched | {len(new_boxes)} predicted"),
        ]
        sheet = Image.new("RGB", (sum(panel.width for panel in panels), panels[0].height), "#17212c")
        for column, panel in enumerate(panels):
            sheet.paste(panel, (column * panel.width, 0))
        sheet.save(args.output / f"{photo.stem}-before-after.png")
    print("Selected", comparison["selected"])
    for item in (comparison["baseline"], *compared):
        print(item.get("experiment", "baseline"), "F1", round(item["f1"], 3),
              "MAE", round(item["count_mae"], 3), "mAP50", round(item["average_precision"]["map50"], 3))


if __name__ == "__main__":
    main()
