"""Assemble a five-brand development snapshot from reviewed training sources."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import shutil

from PIL import Image

from model.crowd_train import CLASSES, layout, write_example
from model.validate_dataset import validate_dataset


def group_rows(root):
    with (root / "groups.csv").open(encoding="utf-8", newline="") as stream:
        return {row["image"]: row["group"] for row in csv.DictReader(stream)
                if row["image"].startswith(("train/", "val/"))}


def box_counts(labels):
    return Counter(int(line.split()[0]) for line in labels.read_text().splitlines() if line.strip())


def choose_previous_images(root, groups):
    crops = defaultdict(list)
    chosen = []
    for key, group in sorted(groups.items()):
        if key.startswith("train/sku-") and "-crop" in key:
            boxes = box_counts(root / "labels" / Path(key).with_suffix(".txt"))
            crops[group].append((3 * boxes[4] + 2 * boxes[3] + boxes[1], key))
        else:
            chosen.append(key)
    for options in crops.values():
        score, name = max(options)
        if score > 0:
            chosen.append(name)
    return chosen


def image_hash(image):
    grey = image.convert("L").resize((17, 16), Image.Resampling.LANCZOS)
    pixels = grey.tobytes()
    return sum(int(pixels[y * 17 + x] > pixels[y * 17 + x + 1]) << (y * 16 + x)
               for y in range(16) for x in range(16))


def verify_snapshot(root, groups):
    _, errors = validate_dataset(root, len(CLASSES), development_only=True)
    if errors:
        raise ValueError("Development snapshot failed validation: " + str(errors))
    summary = {}
    fingerprints = {}
    for split in ("train", "val"):
        counts = {brand: {"images": 0, "boxes": 0, "groups": set()} for brand in CLASSES}
        files = sorted((root / "images" / split).iterdir())
        fingerprints[split] = []
        for photo in files:
            group = groups[f"{split}/{photo.name}"]
            with Image.open(photo) as image:
                fingerprints[split].append((photo.name, image_hash(image)))
            for class_id, count in box_counts(root / "labels" / split / photo.with_suffix(".txt").name).items():
                row = counts[CLASSES[class_id]]
                row["images"] += 1
                row["boxes"] += count
                row["groups"].add(group)
        for row in counts.values():
            row["groups"] = len(row["groups"])
        summary[split] = {"images": len(files), "brands": counts}
    pairs = [(train_name, val_name) for train_name, train_hash in fingerprints["train"]
             for val_name, val_hash in fingerprints["val"] if (train_hash ^ val_hash).bit_count() <= 16]
    if pairs:
        raise ValueError(f"Review potentially related train and validation images before training: {pairs}")
    return {"splits": summary, "near_duplicate_pairs_16_of_256": pairs}


def build(previous, records, root):
    if root.exists():
        raise FileExistsError("Choose a new output directory to preserve previous runs.")
    layout(root, ("train", "val"))
    previous_groups = group_rows(previous)
    groups = {}
    for key in choose_previous_images(previous, previous_groups):
        shutil.copyfile(previous / "images" / key, root / "images" / key)
        label = Path(key).with_suffix(".txt")
        shutil.copyfile(previous / "labels" / label, root / "labels" / label)
        groups[key] = previous_groups[key]
    used_sources = set()
    for record in records:
        name = record["name"]
        key = f"train/{name}.jpg"
        if (record["split"] != "train" or not record["license"] or not record["source"]
                or record["source"] in used_sources or key in groups or record["group"] in groups.values()):
            raise ValueError(f"Unverified or repeated training source: {name}")
        with Image.open(record["file"]) as photo:
            write_example(root, "train", name, photo.convert("RGB"), record["boxes"])
        groups[key] = record["group"]
        used_sources.add(record["source"])
    with (root / "groups.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("image", "group"))
        writer.writerows(sorted(groups.items()))
    summary = verify_snapshot(root, groups)
    summary["training_sources"] = [{field: record[field] for field in ("name", "source", "license", "author", "group")}
                                    for record in records]
    summary["validation_policy"] = "Previous 12 development photos and labels copied byte-for-byte"
    (root / "audit.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("previous", "review", "output"):
        parser.add_argument(f"--{option}", type=Path, required=True)
    args = parser.parse_args()
    build(args.previous, json.loads(args.review.read_bytes()), args.output)


if __name__ == "__main__":
    main()
