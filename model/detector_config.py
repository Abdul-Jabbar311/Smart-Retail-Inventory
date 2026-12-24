"""Shared local settings for the Day 3 detector commands."""

import hashlib
import json
import math
import os
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs" / "day3"
CONFIG = Path(__file__).with_name("detector-config.json")


def is_empty_box(box):
    """Identify finite, zero-area boxes left after the detector clips to the photo."""
    left, top, right, bottom = box
    return all(math.isfinite(value) for value in box) and (
        (left == right and top <= bottom) or (top == bottom and left <= right)
    )


def read_config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def new_run(name):
    """Reserve a new local run directory so earlier results stay intact."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise ValueError("Use lowercase letters, numbers, and hyphens for the run name.")
    run = OUTPUTS / name
    run.mkdir(parents=True, exist_ok=False)
    return run


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def development_fingerprints(config):
    """Identify the exact train and validation inputs without reading the test split."""
    root = ROOT / config["dataset"]
    fingerprints = {}
    for split in ("train", "val"):
        images = sorted(
            path for path in (root / "images" / split).iterdir()
            if path.suffix.lower() in {".jpg", ".jpeg", ".png"}
        )
        if not images:
            raise ValueError(f"No images in the {split} split.")
        checksum = hashlib.sha256()
        for image in images:
            label = root / "labels" / split / f"{image.stem}.txt"
            for path in (image, label):
                entry = f"{path.relative_to(root).as_posix()} {digest(path)}\n"
                checksum.update(entry.encode("utf-8"))
        fingerprints[split] = {"images": len(images), "sha256": checksum.hexdigest()}
    return fingerprints


def write_development_yaml(config, run):
    """Give Ultralytics just the two splits available for development."""
    root = ROOT / config["dataset"]
    splits = {"train": "images/train", "val": "images/val"}
    for relative in splits.values():
        images = root / relative
        labels = root / relative.replace("images", "labels", 1)
        if not images.is_dir() or not labels.is_dir():
            raise FileNotFoundError(f"Missing development images or labels for {relative}.")
    source_classes = (root / "classes.txt").read_text(encoding="utf-8").splitlines()
    if source_classes != config["classes"]:
        raise ValueError("Dataset class order does not match the detector configuration.")
    data = run / "development.yaml"
    data.write_text(json.dumps({
        "path": root.as_posix(),
        **splits,
        "names": config["classes"],
    }, indent=2) + "\n", encoding="utf-8")
    return data


def configure_cpu(threads):
    """Keep library settings and caches local, and disable run integrations."""
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    os.environ["YOLO_CONFIG_DIR"] = str(OUTPUTS / "ultralytics-config")
    os.environ["MPLCONFIGDIR"] = str(OUTPUTS / "matplotlib")
    os.environ["YOLO_AUTOINSTALL"] = "false"
    os.environ["YOLO_OFFLINE"] = "true"
    os.environ.setdefault("OMP_NUM_THREADS", str(threads))
    os.environ.setdefault("MKL_NUM_THREADS", str(threads))

    import torch
    from ultralytics import settings

    torch.set_num_threads(threads)
    settings.update({
        key: False for key in (
            "sync", "hub", "wandb", "tensorboard", "mlflow",
            "comet", "clearml", "dvc", "neptune", "raytune",
        ) if key in settings
    })
