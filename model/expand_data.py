"""Assemble an expanded training snapshot with frozen development validation."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import shutil

from PIL import Image

from model.balance_data import group_rows, verify_snapshot
from model.crowd_train import layout, write_example
from model.data_audit import audit


def copy_split(source, target, split, groups, reference):
    for path in sorted((source / "images" / split).iterdir()):
        key = f"{split}/{path.name}"
        if key in groups:
            raise ValueError(f"Repeated image filename: {key}")
        groups[key] = reference[key]
        shutil.copyfile(path, target / "images" / key)
        label = Path(key).with_suffix(".txt")
        original_label = source / "labels" / label
        copied_label = target / "labels" / label
        shutil.copyfile(original_label, copied_label)
        if split == "val" and (sha256(path.read_bytes()).digest() != sha256((target / "images" / key).read_bytes()).digest()
                               or original_label.read_bytes() != copied_label.read_bytes()):
            raise ValueError(f"Validation evidence changed during copying: {key}")


def build(previous, original, crowded, reviews, output):
    if output.exists():
        raise FileExistsError("Use a new destination so prior training runs remain available.")
    layout(output, ("train", "val"))
    previous_groups = group_rows(previous)
    groups = {}
    copy_split(previous, output, "train", groups, previous_groups)
    copy_split(original, output, "val", groups, previous_groups)
    copy_split(crowded, output, "val", groups, group_rows(crowded))
    sources, other_labels = [], []
    new_keys = set()
    existing_groups = set(groups.values())
    for record in reviews:
        filename = f"{record['name']}.jpg"
        source, group = record["source"], record["group"]
        key = f"train/{filename}"
        if (not source or not record["license"] or record["split"] != "train"
                or key in groups or group in existing_groups or source in new_keys):
            raise ValueError(f"Invalid review or repeated source: {key}")
        with Image.open(record["file"]) as photo:
            write_example(output, "train", record["name"], photo.convert("RGB"), record["boxes"])
            for left, top, right, bottom in record["other_boxes"]:
                if not (0 <= left < right <= photo.width and 0 <= top < bottom <= photo.height):
                    raise ValueError(f"Non-target box is outside its training photo: {key}")
        groups[key] = group
        new_keys.add(source)
        sources.append({key: record[key] for key in ("name", "group", "source", "author", "license", "annotation")})
        other_labels.append({"image": filename, "group": group, "boxes": record["other_boxes"]})
    with (output / "groups.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("image", "group"))
        writer.writerows(sorted(groups.items()))
    check = verify_snapshot(output, groups)
    check.update({"full_training_audit": audit(output, 640), "additional_sources": sources,
                  "validation_policy": "Byte-identical copies of the original and corrected crowded development splits"})
    (output / "audit.json").write_text(json.dumps(check, indent=2) + "\n", encoding="utf-8")
    (output / "other-boxes.json").write_text(json.dumps(other_labels, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in check.items() if key in {"splits", "near_duplicate_pairs_16_of_256"}}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for setting in ("previous", "original", "crowded", "output"):
        parser.add_argument(f"--{setting}", type=Path, required=True)
    parser.add_argument("--review", nargs="+", type=Path, required=True)
    args = parser.parse_args()
    reviews = [row for path in args.review for row in json.loads(path.read_bytes())]
    build(args.previous, args.original, args.crowded, reviews, args.output)


if __name__ == "__main__":
    main()
