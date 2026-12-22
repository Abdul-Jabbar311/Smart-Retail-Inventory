"""Check a YOLO shelf dataset before training."""

import argparse
import csv
import hashlib
import math
from pathlib import Path

from PIL import Image

SPLITS = ("train", "val", "test")
IMAGE_FORMATS = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG"}
BOX_TOLERANCE = 1e-6


def read_groups(path: Path, errors: list[str]) -> dict[str, str]:
    """Read one capture group for each path relative to the images directory."""
    groups = {}
    try:
        with path.open(encoding="utf-8-sig", newline="") as manifest:
            rows = csv.DictReader(manifest, strict=True)
            if rows.fieldnames != ["image", "group"]:
                errors.append("groups.csv must have the header image,group")
                return groups
            for row in rows:
                image = (row.get("image") or "").strip()
                group = (row.get("group") or "").strip()
                if None in row or not image or not group:
                    errors.append(f"groups.csv line {rows.line_num}: expected an image and a group")
                elif image in groups:
                    errors.append(f"groups.csv line {rows.line_num}: duplicate image {image}")
                else:
                    groups[image] = group
    except (OSError, UnicodeError, csv.Error):
        errors.append("groups.csv is missing or unreadable")
    return groups


def count_labels(path: Path, image_key: str, counts: list[int], errors: list[str]) -> None:
    """Check one YOLO label file. An empty file explicitly marks a negative image."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        errors.append(f"{image_key}: missing or unreadable label file")
        return

    for number, line in enumerate(lines, start=1):
        fields = line.split()
        if not fields:
            continue

        location = f"{image_key}, label line {number}"
        try:
            class_text, *coordinates = fields
            class_id = int(class_text)
            center_x, center_y, width, height = map(float, coordinates)
        except ValueError:
            errors.append(f"{location}: expected a class ID and four box numbers")
            continue

        if not 0 <= class_id < len(counts):
            errors.append(f"{location}: class ID {class_id} is outside the configured classes")
            continue
        if not (
            all(math.isfinite(value) and 0 <= value <= 1 for value in (center_x, center_y, width, height))
            and width > 0
            and height > 0
            and center_x - width / 2 >= -BOX_TOLERANCE
            and center_y - height / 2 >= -BOX_TOLERANCE
            and center_x + width / 2 <= 1 + BOX_TOLERANCE
            and center_y + height / 2 <= 1 + BOX_TOLERANCE
        ):
            errors.append(f"{location}: invalid normalized box")
            continue
        counts[class_id] += 1


def validate_dataset(
    root: Path, class_count: int, *, development_only: bool = False,
) -> tuple[dict[str, tuple[int, list[int]]], list[str]]:
    """Return image and per-class box counts by split, and any validation errors."""
    errors: list[str] = []
    groups = read_groups(root / "groups.csv", errors)
    group_splits: dict[str, str] = {}
    image_hashes: dict[str, str] = {}
    matched_images: set[str] = set()
    summaries: dict[str, tuple[int, list[int]]] = {}

    splits = SPLITS[:2] if development_only else SPLITS
    for split in splits:
        images_dir = root / "images" / split
        labels_dir = root / "labels" / split
        images = sorted(
            path for path in images_dir.rglob("*")
            if path.is_file() and path.suffix.lower() in IMAGE_FORMATS
        )
        expected_labels: set[Path] = set()
        box_counts = [0] * class_count

        for image in images:
            relative_image = image.relative_to(images_dir)
            image_key = f"{split}/{relative_image.as_posix()}"
            matched_images.add(image_key)

            group = groups.get(image_key)
            if group is None:
                errors.append(f"{image_key}: missing capture group")
            else:
                first_split = group_splits.setdefault(group, split)
                if first_split != split:
                    errors.append(f"{image_key}: capture group {group} also appears in {first_split}")

            try:
                with image.open("rb") as data:
                    digest = hashlib.file_digest(data, "sha256").hexdigest()
                    data.seek(0)
                    with Image.open(data) as decoded:
                        if decoded.format != IMAGE_FORMATS[image.suffix.lower()]:
                            raise ValueError("file contents do not match the extension")
                        decoded.load()
                first_image = image_hashes.setdefault(digest, image_key)
                if first_image != image_key:
                    errors.append(f"{image_key}: exact duplicate of {first_image}")
            except (OSError, ValueError, Image.DecompressionBombError):
                errors.append(f"{image_key}: unreadable image or unexpected file format")

            label = relative_image.with_suffix(".txt")
            if label in expected_labels:
                errors.append(f"{image_key}: shares a label filename with another image")
            else:
                expected_labels.add(label)
                count_labels(labels_dir / label, image_key, box_counts, errors)

        for label_path in sorted(labels_dir.rglob("*.txt")):
            label = label_path.relative_to(labels_dir)
            if label_path.is_file() and label not in expected_labels:
                errors.append(f"{split}/{label.as_posix()}: label has no matching image")

        absent_classes = [str(i) for i, count in enumerate(box_counts) if count == 0]
        if not images:
            errors.append(f"{split}: no JPEG or PNG images")
        elif absent_classes:
            errors.append(f"{split}: no boxes for class IDs {', '.join(absent_classes)}")
        summaries[split] = len(images), box_counts

    for image_key in sorted(groups.keys() - matched_images):
        errors.append(f"groups.csv: no matching image for {image_key}")

    return summaries, errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="folder containing images, labels and groups.csv")
    parser.add_argument("--class-count", type=int, required=True, help="number of classes in the dataset")
    parser.add_argument("--development-only", action="store_true", help="check a train/val snapshot")
    args = parser.parse_args(argv)
    if args.class_count < 1:
        parser.error("--class-count must be at least 1")

    summaries, errors = validate_dataset(args.dataset, args.class_count, development_only=args.development_only)
    for split, (images, boxes) in summaries.items():
        print(f"{split}: {images} images, boxes by class ID {boxes}")
    for error in errors:
        print(f"ERROR: {error}")
    if errors:
        print(f"Validation failed with {len(errors)} error(s).")
        return 1
    print("Validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
