"""Read the complete training split and audit its five-brand IDs and coverage."""

import argparse
from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path

from PIL import Image

from model.crowd_train import CLASSES
from model.detector_config import read_config


def audit(root, size):
    names = (root / "classes.txt").read_text(encoding="utf-8").splitlines()
    if names != list(CLASSES) or names != read_config()["classes"]:
        raise ValueError("Training class IDs differ from the established detector class order.")
    with (root / "groups.csv").open(encoding="utf-8", newline="") as stream:
        groups = {row["image"]: row["group"] for row in csv.DictReader(stream) if row["image"].startswith("train/")}
    photos = sorted(file for file in (root / "images/train").iterdir() if file.suffix.lower() in {".jpg", ".jpeg", ".png"})
    labels = {file.stem: file for file in (root / "labels/train").glob("*.txt")}
    if {photo.stem for photo in photos} != labels.keys() or {f"train/{photo.name}" for photo in photos} != groups.keys():
        raise ValueError("Each training photo must have exactly one label file and capture-group entry.")
    counts, scenes = defaultdict(Counter), defaultdict(set)
    negatives = 0
    image_rows = []
    for path in photos:
        path_key = f"train/{path.name}"
        with Image.open(path) as photo:
            photo.load()
            width, height = photo.size
        scale = size / max(width, height)
        active = set()
        for number, row in enumerate(labels[path.stem].read_text(encoding="utf-8").splitlines(), 1):
            if not row.strip():
                continue
            class_index, x, y, w, h = row.split()
            index = int(class_index)
            x, y, w, h = map(float, (x, y, w, h))
            if (not 0 <= index < len(CLASSES) or not all(math.isfinite(v) for v in (x, y, w, h))
                    or not 0 < w <= 1 or not 0 < h <= 1
                    or min(x - w / 2, y - h / 2, 1 - x - w / 2, 1 - y - h / 2) < -1e-6):
                raise ValueError(f"Invalid box in {labels[path.stem].name}, line {number}")
            active.add(index)
            counts[index]["boxes"] += 1
            counts[index]["small_boxes"] += (w * width * scale) * (h * height * scale) < 32 ** 2
            scenes[index].add(groups[path_key])
        counts_for_image = sorted(active)
        for index in active:
            counts[index]["images"] += 1
        negatives += not active
        image_rows.append({"file": path.name, "group": groups[path_key], "classes": counts_for_image})
    return {"training_images": len(photos), "negative_images": negatives, "recorded_groups": len(set(groups.values())),
            "input_size": size, "brands": {name: {"id": index, **counts[index], "groups": len(scenes[index])}
                                             for index, name in enumerate(CLASSES)}, "images": image_rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--input-size", type=int, default=640)
    args = parser.parse_args()
    stats = audit(args.dataset, args.input_size)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in stats.items() if key != "images"}, indent=2))


if __name__ == "__main__":
    main()
