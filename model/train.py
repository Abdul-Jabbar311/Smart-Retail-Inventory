"""Fine-tune the five-brand YOLO11n detector with the checked Day 3 settings."""

import argparse
import json
import platform
import re
import time

from model.detector_config import (
    ROOT, configure_cpu, development_fingerprints, digest, new_run,
    read_config, write_development_yaml,
)


def main():
    config = read_config()
    profiles = config["training_profiles"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trial", action="store_true", help="Run the two-epoch CPU trial.")
    parser.add_argument("--name", help="Choose a new run name under outputs/day3.")
    parser.add_argument("--profile", choices=profiles, help="Use a checked alternative training profile.")
    parser.add_argument("--dataset", help="Choose an audited local dataset folder under dataset/.")
    args = parser.parse_args()
    if args.dataset:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", args.dataset):
            parser.error("Use lowercase letters, numbers, and hyphens for the dataset folder.")
        datasets = ROOT / "dataset"
        chosen = (datasets / args.dataset).resolve()
        if chosen.parent != datasets or not chosen.is_dir():
            parser.error("Use an existing folder directly under the local dataset directory.")
        config["dataset"] = chosen.relative_to(ROOT).as_posix()

    pretrained = config["pretrained"]
    weights = ROOT / pretrained["path"]
    if not weights.is_file() or digest(weights) != pretrained["sha256"]:
        parser.error("The trusted pretrained checkpoint is missing or its checksum differs.")

    name = args.name or ("trial" if args.trial else args.profile or "fine-tune")
    run = new_run(name)
    data = write_development_yaml(config, run)
    options = {**config["training"], **profiles.get(args.profile, {})}
    if args.trial:
        options["epochs"] = config["trial_epochs"]
    configure_cpu(config["cpu_threads"])

    import psutil
    import torch
    import torchvision
    import ultralytics

    hardware = {
        "os": platform.system(),
        "cpu": platform.processor(),
        "logical_cores": psutil.cpu_count(),
        "training_threads": torch.get_num_threads(),
        "ram_gib": round(psutil.virtual_memory().total / 1024 ** 3, 1),
    }
    record = {
        "environment": {
            "python": platform.python_version(),
            "torch": torch.__version__,
            "torchvision": torchvision.__version__,
            "ultralytics": ultralytics.__version__,
        },
        "hardware": hardware,
        "pretrained": pretrained,
        "classes": config["classes"],
        "dataset": config["dataset"],
        "data": development_fingerprints(config),
        "parameters": options,
        "profile": args.profile or "standard",
        "started_from": "pretrained weights",
    }
    log = run / "training.json"
    log.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"Training on {hardware['training_threads']} CPU threads.", flush=True)

    started = time.perf_counter()
    model = ultralytics.YOLO(str(weights), task="detect")
    model.train(
        data=str(data), project=str(run.parent), name=run.name, exist_ok=True,
        device="cpu", plots=False, cache=False, val=True, **options,
    )
    checkpoint = run / "weights" / "best.pt"
    if not checkpoint.is_file():
        raise RuntimeError("Training did not produce a best checkpoint.")
    record["seconds"] = round(time.perf_counter() - started, 2)
    record["checkpoint_sha256"] = digest(checkpoint)
    log.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {checkpoint.relative_to(ROOT)} in {record['seconds']} seconds.")


if __name__ == "__main__":
    main()
