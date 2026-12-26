"""Fine-tune the verified official YOLO11n base on the release-cleared snapshot."""

import argparse
import json
from pathlib import Path
import time

from model import detector_config
from model.validate_dataset import validate_dataset


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--epochs", type=int, default=12)
    args = parser.parse_args()
    config = detector_config.read_config()
    base = args.base.resolve(strict=True)
    checksum = detector_config.digest(base)
    if checksum != config["pretrained"]["sha256"]:
        raise ValueError("The base file does not match the official YOLO11n checkpoint.")
    dataset = args.dataset.resolve(strict=True)
    provenance = json.loads((dataset / "release-provenance.json").read_text(encoding="utf-8"))
    if not provenance["files"] or any(
        row["license"] != "https://creativecommons.org/licenses/by/4.0/"
        or detector_config.digest(dataset / "images" / row["image"]) != row["sha256"]
        or detector_config.digest((dataset / "labels" / row["image"]).with_suffix(".txt")) != row["label_sha256"]
        for row in provenance["files"]
    ):
        raise ValueError("The training inputs do not match the reviewed release snapshot.")
    summary, errors = validate_dataset(dataset, len(config["classes"]), development_only=True)
    if errors:
        raise ValueError("\n".join(errors))
    if sum(item[0] for item in summary.values()) != len(provenance["files"]):
        raise ValueError("Every image needs a reviewed provenance record.")

    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    descriptor = output / "data.yaml"
    descriptor.write_text(json.dumps({
        "path": dataset.as_posix(), "train": "images/train", "val": "images/val", "names": config["classes"],
    }), encoding="utf-8")
    detector_config.OUTPUTS = output / "runtime"
    detector_config.configure_cpu(4)
    from ultralytics import YOLO

    settings = dict(
        epochs=args.epochs, device="cpu", imgsz=512, batch=6, nbs=24,
        workers=0, amp=False, seed=712, deterministic=True, freeze=10,
        optimizer="AdamW", lr0=0.0018, cos_lr=True, patience=max(8, args.epochs),
        warmup_epochs=0.5, degrees=2.0, translate=0.05, scale=0.30, fliplr=0.0,
        hsv_h=0.002, hsv_s=0.20, hsv_v=0.24, mosaic=0.25, close_mosaic=3,
        mixup=0.0, cache=False, plots=False, save_period=4,
    )
    metadata = {"base_source": config["pretrained"]["source"], "base_sha256": checksum,
                "settings": settings, "splits": summary}
    receipt = output / "recipe.json"
    receipt.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    start = time.perf_counter()
    YOLO(str(base)).train(data=str(descriptor), project=str(output), name="detector", **settings)
    weight = output / "detector/weights/best.pt"
    metadata.update(seconds=round(time.perf_counter() - start, 2), checkpoint_sha256=detector_config.digest(weight))
    receipt.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2), flush=True)


if __name__ == "__main__":
    main()
