"""Compare the same detector settings on original and reviewed shelf photos."""

import argparse
from functools import cache
import json
from pathlib import Path

from model.crowd_eval import evaluate_counts
from model.crowd_report import CLASSES, ap_summary
from model.detector_config import is_empty_box
from model.evaluate import Detection


REFINED_CONFIDENCES = (0.075, 0.125, 0.15, 0.175, 0.25, 0.35, 0.40, 0.50, 0.55, 0.60)


def settings(row):
    return row["imgsz"], row["confidence"], row["iou"], row["agnostic"]


def read_report(folder, split):
    root = folder / split
    data = json.loads((root / "report.json").read_bytes())
    runs = {settings(row): row for row in data["runs"] if row["mode"] == "full"}
    if len(runs) != len(data["runs"]):
        raise ValueError("Only one set of standard full-image settings can be compared.")
    return root, data["checkpoint_sha256"], score_grid(root, runs)


@cache
def raw_predictions(path):
    data = json.loads(path.read_bytes())
    data["predictions"] = [[box for box in row if not is_empty_box(box["xyxy"])] for row in data["predictions"]]
    return data


def label_signature(root, runs):
    example = next(iter(runs.values()))
    raw = raw_predictions(root / example["predictions_file"])
    return raw["images"], raw["labels"]


def macro_recall(crowded):
    return sum(crowded["classes"][name]["recall"] for name in CLASSES) / len(CLASSES)


def gate_failures(legacy, crowded, original, reference):
    reasons = []
    missing = [name for name in CLASSES if crowded["classes"][name]["correct_boxes"] == 0]
    if missing:
        reasons.append("No crowded matches for " + ", ".join(missing))
    if legacy["count_mae"] > original["count_mae"] + 1e-9:
        reasons.append("Higher original count MAE")
    if legacy["f1"] < original["f1"] - 1e-9:
        reasons.append("Lower original F1")
    if crowded["count_mae"] >= reference["count_mae"]:
        reasons.append("Crowded count MAE did not improve")
    if crowded["correct_boxes"] <= reference["correct_boxes"]:
        reasons.append("Crowded correct matches did not improve")
    return reasons


def run_rank(pair):
    legacy, crowded = pair["original"], pair["crowded"]
    classes_hit = sum(crowded["classes"][name]["correct_boxes"] > 0 for name in CLASSES)
    return (not pair["gate_failures"], -len(pair["gate_failures"]), classes_hit, macro_recall(crowded),
            -crowded["count_mae"], crowded["f1"], legacy["f1"], -crowded["timing"]["median_ms"])


def display_run(candidates, original_reference, crowded_reference):
    eligible = [pair for pair in candidates if not pair["gate_failures"]]
    if eligible:
        return max(eligible, key=run_rank)
    crowd_bounded = [pair for pair in candidates if pair["crowded"]["count_mae"] <= crowded_reference["count_mae"]]
    both_bounded = [pair for pair in crowd_bounded if pair["original"]["count_mae"] <= original_reference["count_mae"]]
    return max(both_bounded or crowd_bounded or candidates, key=run_rank)


def add_ap(row, directory):
    raw = raw_predictions(directory / row["predictions_file"])
    return {**row, "average_precision": ap_summary(raw["predictions"], raw["labels"])}


def score_grid(directory, runs, *, refine=False):
    expanded = dict(runs)
    for row in runs.values():
        if row["confidence"] != 0.10:
            continue
        raw = raw_predictions(directory / row["predictions_file"])
        labels = [[Detection(**box) for box in boxes] for boxes in raw["labels"]]
        predictions = [[Detection(**box) for box in boxes] for boxes in raw["predictions"]]
        inference_fields = {key: row[key] for key in ("mode", "imgsz", "tile", "iou", "agnostic", "merge",
                                                       "timing", "predictions_file")}
        cutoffs = tuple(key[1] for key in runs if key[0] == row["imgsz"]
                        and key[2:] == (row["iou"], row["agnostic"]))
        if refine:
            cutoffs += REFINED_CONFIDENCES
        for confidence in cutoffs:
            filtered = [[box for box in boxes if box.score >= confidence] for boxes in predictions]
            result = {**inference_fields, "confidence": confidence,
                      **evaluate_counts(filtered, labels, raw["images"], CLASSES)}
            expanded[settings(result)] = result
    return expanded


def compare(folders, output):
    directories = [(folder.name, read_report(folder, "original"), read_report(folder, "crowded"))
                   for folder in folders]
    baseline_name, (base_original, _, original_runs), (base_crowded, _, crowded_runs) = directories[0]
    if baseline_name != "live-baseline":
        raise ValueError("Provide the live baseline first.")
    app_settings = (416, 0.45, 0.45, True)
    original_reference, crowded_reference = original_runs[app_settings], crowded_runs[app_settings]
    base_labels = (label_signature(base_original, original_runs), label_signature(base_crowded, crowded_runs))
    models = []
    all_settings = []
    for name, (orig_root, checkpoint, orig_runs), (crowd_root, crowded_checkpoint, crowd_runs) in directories:
        if checkpoint != crowded_checkpoint or orig_runs.keys() != crowd_runs.keys():
            raise ValueError(f"Settings or weights changed between validation sets: {name}")
        if (label_signature(orig_root, orig_runs), label_signature(crowd_root, crowd_runs)) != base_labels:
            raise ValueError(f"Validation labels changed between models: {name}")
        if name == baseline_name:
            keys = [app_settings]
        elif name == "prior-n":
            keys = [(1280, 0.30, 0.45, True)]
        elif name == "prior-s":
            keys = [(960, 0.10, 0.45, True)]
        else:
            orig_runs = score_grid(orig_root, orig_runs, refine=True)
            crowd_runs = score_grid(crowd_root, crowd_runs, refine=True)
            keys = list(orig_runs)
        candidates = []
        for key in keys:
            legacy, crowded = orig_runs[key], crowd_runs[key]
            pair = {"name": name, "sha256": checkpoint, "original": legacy, "crowded": crowded,
                    "gate_failures": gate_failures(legacy, crowded, original_reference, crowded_reference)}
            candidates.append(pair)
            all_settings.append({"name": name, "settings": key, "gate_failures": pair["gate_failures"],
                                 "macro_recall": macro_recall(crowded), "original_f1": legacy["f1"],
                                 "original_count_mae": legacy["count_mae"], "crowded_count_mae": crowded["count_mae"]})
        best = display_run(candidates, original_reference, crowded_reference)
        dense_best = min(candidates, key=lambda pair: (pair["crowded"]["count_mae"], -pair["crowded"]["f1"]))
        models.append({**best, "original": add_ap(best["original"], orig_root),
                       "crowded": add_ap(best["crowded"], crowd_root), "settings_reviewed": len(keys),
                       "lowest_crowded_mae": dense_best})
    qualified = [row for row in models[1:] if not row["gate_failures"]]
    selected = max(qualified, key=run_rank)["name"] if qualified else None
    output.write_text(json.dumps({"models": models, "selected": selected, "settings": all_settings}, indent=2) + "\n",
                      encoding="utf-8")
    for row in models:
        legacy, crowded = row["original"], row["crowded"]
        print(row["name"], settings(crowded), "original", legacy["correct_boxes"], round(legacy["count_mae"], 3),
              "crowded", crowded["correct_boxes"], round(crowded["count_mae"], 3), row["gate_failures"])
    print("Eligible selection:", selected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    compare(args.reports, args.output)


if __name__ == "__main__":
    main()
