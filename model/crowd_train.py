"""Build scene-separated development data and train a local crowded-shelf candidate."""

import argparse
from collections import Counter
import csv
from hashlib import file_digest
import json
from pathlib import Path
import shutil
from time import perf_counter

from PIL import Image

from model import detector_config


CLASSES = ("Coca-Cola", "Pepsi", "Sprite", "Fanta", "7UP")


def layout(path, splits):
    for split in splits:
        for kind in ("images", "labels"):
            (path / kind / split).mkdir(parents=True, exist_ok=True)
    (path / "classes.txt").write_text("\n".join(CLASSES) + "\n", encoding="utf-8")


def encoded_rows(boxes, width, height):
    lines = []
    for class_id, left, top, right, bottom in boxes:
        if not (0 <= class_id < len(CLASSES) and 0 <= left < right <= width and 0 <= top < bottom <= height):
            raise ValueError(f"Invalid box in {width}x{height}: {class_id, left, top, right, bottom}")
        values = ((left + right) / (2 * width), (top + bottom) / (2 * height),
                  (right - left) / width, (bottom - top) / height)
        lines.append(f"{class_id} " + " ".join(f"{value:.7f}" for value in values))
    return "\n".join(lines) + ("\n" if lines else "")


def tiles(image, boxes):
    width, height = image.size
    if min(width, height) < 850 or len(boxes) < 5:
        return
    regions = ((0, 0, int(width * 0.65), int(height * 0.68)),
               (int(width * 0.35), 0, width, int(height * 0.68)),
               (0, int(height * 0.32), int(width * 0.65), height),
               (int(width * 0.35), int(height * 0.32), width, height))
    for x1, y1, x2, y2 in regions:
        subset = []
        for class_id, left, top, right, bottom in boxes:
            l, t, r, b = max(left, x1), max(top, y1), min(right, x2), min(bottom, y2)
            if r <= l or b <= t:
                continue
            visible = (r - l) * (b - t) / ((right - left) * (bottom - top))
            if visible >= 0.70:
                subset.append((class_id, l - x1, t - y1, r - x1, b - y1))
        if len(subset) >= 3:
            yield image.crop((x1, y1, x2, y2)), subset


def write_example(root, split, name, image, labels):
    image.save(root / "images" / split / f"{name}.jpg", quality=94)
    (root / "labels" / split / f"{name}.txt").write_text(
        encoded_rows(labels, *image.size), encoding="utf-8",
    )


def build(base, review, dataset, crowded):
    if dataset.exists() or crowded.exists():
        raise FileExistsError("Use new directories for the development datasets.")
    layout(dataset, ("train", "val"))
    layout(crowded, ("val",))
    with (base / "groups.csv").open(encoding="utf-8", newline="") as source:
        groups = {row["image"]: row["group"] for row in csv.DictReader(source)
                  if row["image"].startswith(("train/", "val/"))}
    for split in ("train", "val"):
        for path in sorted((base / "images" / split).iterdir()):
            if path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                continue
            shutil.copyfile(path, dataset / "images" / split / path.name)
            label = f"{path.stem}.txt"
            shutil.copyfile(base / "labels" / split / label, dataset / "labels" / split / label)

    records = json.loads(review.read_text(encoding="utf-8"))
    tally = {split: {"photos": 0, "tiles": 0, "boxes": Counter(), "groups": set()} for split in ("train", "val")}
    known_groups = {group: image.split("/")[0] for image, group in groups.items()}
    seen = set()
    for record in records:
        split, group = record["split"], record["group"]
        if split not in tally or known_groups.setdefault(group, split) != split:
            raise ValueError(f"Capture group crossed splits: {group}")
        name = record["name"]
        if name in seen or not record["license"] or not record["source"]:
            raise ValueError(f"Duplicate title or missing source terms: {name}")
        seen.add(name)
        boxes = record["boxes"]
        with Image.open(record["file"]) as original:
            photo = original.convert("RGB")
            write_example(dataset, split, name, photo, boxes)
            groups[f"{split}/{name}.jpg"] = group
            tally[split]["photos"] += 1
            tally[split]["groups"].add(group)
            tally[split]["boxes"].update(CLASSES[box[0]] for box in boxes)
            if split == "val":
                write_example(crowded, split, name, photo, boxes)
            else:
                for index, (tile, tile_boxes) in enumerate(tiles(photo, boxes), 1):
                    tile_name = f"{name}-crop{index}"
                    write_example(dataset, split, tile_name, tile, tile_boxes)
                    groups[f"{split}/{tile_name}.jpg"] = group
                    tally[split]["tiles"] += 1
    with (dataset / "groups.csv").open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(("image", "group"))
        writer.writerows(sorted(groups.items()))
    for stats in tally.values():
        stats["groups"] = sorted(stats["groups"])
    (dataset / "additional-data.json").write_text(json.dumps(tally, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(tally, indent=2))


def train(dataset, weights, run, expected_hash, epochs, batch, threads, profile="crowded"):
    with weights.open("rb") as checkpoint:
        if file_digest(checkpoint, "sha256").hexdigest() != expected_hash:
            raise ValueError("Checkpoint differs from its trusted SHA-256.")
    run.mkdir(parents=True, exist_ok=False)
    data = run / "development.yaml"
    data.write_text(json.dumps({"path": dataset.resolve().as_posix(), "train": "images/train",
                                "val": "images/val", "names": list(CLASSES)}), encoding="utf-8")
    detector_config.OUTPUTS = run.resolve().parent / "runtime"
    detector_config.configure_cpu(threads)
    from ultralytics import YOLO

    settings = dict(imgsz=640, epochs=epochs, batch=batch, patience=4, workers=0, freeze=10,
                    optimizer="AdamW", lr0=0.0009, nbs=batch, seed=42, deterministic=True,
                    degrees=2.0, translate=0.08, scale=0.18, hsv_s=0.20, hsv_v=0.25, hsv_h=0.002,
                    mosaic=0, fliplr=0, mixup=0, warmup_epochs=0.0, amp=False)
    if profile == "balanced":
        settings.update(lr0=0.00035, degrees=1.5, translate=0.05, scale=0.12,
                        hsv_s=0.12, hsv_v=0.20, hsv_h=0.001)
    model = YOLO(str(weights.resolve()), task="detect")
    started = perf_counter()
    model.train(data=str(data.resolve()), project=str(run.resolve().parent), name=run.name,
                exist_ok=True, plots=False, cache=False, val=True, device="cpu", **settings)
    trained = run / "weights" / "best.pt"
    with trained.open("rb") as checkpoint:
        fingerprint = file_digest(checkpoint, "sha256").hexdigest()
    (run / "experiment.json").write_text(json.dumps({
        "weights": weights.name, "initial_sha256": expected_hash, "best_sha256": fingerprint,
        "seconds": perf_counter() - started, "settings": settings, "threads": threads, "profile": profile,
    }, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    prepare = commands.add_parser("build")
    for name in ("base", "review", "dataset", "crowded"):
        prepare.add_argument(f"--{name}", required=True, type=Path)
    training = commands.add_parser("train")
    for name in ("dataset", "weights", "run"):
        training.add_argument(f"--{name}", required=True, type=Path)
    training.add_argument("--sha256", required=True)
    training.add_argument("--epochs", type=int, default=8)
    training.add_argument("--batch", type=int, default=6)
    training.add_argument("--threads", type=int, default=4)
    training.add_argument("--profile", choices=("crowded", "balanced"), default="crowded")
    args = parser.parse_args()
    if args.operation == "build":
        build(args.base, args.review, args.dataset, args.crowded)
    else:
        train(args.dataset, args.weights, args.run, args.sha256, args.epochs, args.batch, args.threads, args.profile)


if __name__ == "__main__":
    main()
