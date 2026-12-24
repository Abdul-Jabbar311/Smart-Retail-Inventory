"""Measure whether classifying beverage crops improves fixed shelf proposals."""

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import asdict
from hashlib import file_digest
import json
from pathlib import Path
from statistics import median
from time import perf_counter

from PIL import Image, ImageOps

from model import detector_config
from model.detector_config import is_empty_box
from model.crowd_eval import evaluate_counts, model_results
from model.crowd_report import CLASSES, ap_summary
from model.evaluate import Detection, intersection_over_union, read_validation


OTHER = len(CLASSES)
BRAND_CONFIDENCE = 0.55
PROPOSAL_CONFIDENCE = 0.10
BOTTLE_CHECKSUM = "0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1"
MOBILENET_CHECKSUM = "047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f"


def verify(path, expected):
    with path.open("rb") as stream:
        actual = file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"Trust check failed for {path.name}.")


def training_crops(root, others):
    with (root / "groups.csv").open(encoding="utf-8", newline="") as stream:
        groups = {row["image"]: row["group"] for row in csv.DictReader(stream) if row["image"].startswith("train/")}
    rows = defaultdict(list)
    for file in sorted((root / "images/train").iterdir()):
        labels = (root / "labels/train" / file.with_suffix(".txt").name).read_text().splitlines()
        with Image.open(file) as image:
            photo = image.convert("RGB")
        w, h = photo.size
        group = groups[f"train/{file.name}"]
        for label in labels:
            raw, x, y, bw, bh = map(float, label.split())
            class_id = int(raw)
            box = ((x - bw / 2) * w, (y - bh / 2) * h, (x + bw / 2) * w, (y + bh / 2) * h)
            if len(rows[(class_id, group)]) < 16:
                rows[(class_id, group)].append(photo.crop(box))
        if not labels:
            for fraction_x, fraction_y in ((0.1, 0.16), (0.43, 0.22), (0.18, 0.55), (0.57, 0.6)):
                x1, y1 = int(w * fraction_x), int(h * fraction_y)
                rows[(OTHER, group)].append(photo.crop((x1, y1, x1 + max(1, w // 4), y1 + max(1, h // 3))))
    for item in others:
        if item["group"] not in groups.values():
            raise ValueError("Other-brand crop is outside the audited training groups.")
        with Image.open(root / "images/train" / item["image"]) as photo:
            rows[(OTHER, item["group"])].extend(photo.crop(box).convert("RGB") for box in item["boxes"])
    return [(brand, image) for (brand, _), images in rows.items() for image in images]


def make_classifier(crops, weights):
    import torch
    import torch.nn.functional as F
    from torchvision import models, transforms

    torch.manual_seed(42)
    encoder = models.mobilenet_v3_small(weights=None)
    encoder.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True))
    encoder.classifier = torch.nn.Identity()
    encoder.eval()
    preprocess = transforms.Compose([transforms.ToTensor(),
                                     transforms.Normalize((0.485, 0.456, 0.406), (0.229, 0.224, 0.225))])

    def embed(images):
        features = []
        with torch.no_grad():
            for start in range(0, len(images), 32):
                batch = torch.stack([preprocess(ImageOps.pad(image, (224, 224), color=(114, 114, 114)))
                                     for image in images[start:start + 32]])
                features.append(F.normalize(encoder(batch), dim=1))
        return torch.cat(features)

    targets = torch.tensor([name for name, _ in crops])
    counts = targets.bincount(minlength=OTHER + 1)
    if not counts.min():
        raise ValueError("Each target brand and the other class need training examples.")
    features = embed([image for _, image in crops])
    head = torch.nn.Linear(features.shape[1], OTHER + 1)
    optimizer = torch.optim.AdamW(head.parameters(), lr=0.025, weight_decay=0.01)
    weights_by_class = len(targets) / ((OTHER + 1) * counts)
    for _ in range(160):
        optimizer.zero_grad()
        loss = F.cross_entropy(head(features), targets, weight=weights_by_class)
        loss.backward()
        optimizer.step()
    head.eval()

    def identify(images):
        if not images:
            return []
        with torch.no_grad():
            confidence, brand = head(embed(images)).softmax(dim=1).max(dim=1)
        return list(zip(brand.tolist(), confidence.tolist(), strict=True))

    return identify, dict(zip((*CLASSES, "Other"), counts.tolist(), strict=True)), head.state_dict()


def scores(proposals, labels, image_names, timing, raw):
    valid = [[box for box in boxes if box.class_id != OTHER and box.score >= BRAND_CONFIDENCE] for boxes in raw]
    metric = evaluate_counts(valid, labels, image_names, CLASSES)
    metric["average_precision"] = ap_summary(
        [[asdict(box) for box in boxes if box.class_id != OTHER] for boxes in raw],
        [[asdict(box) for box in boxes] for boxes in labels],
    )
    coverage = Counter()
    totals = Counter()
    for proposed, actual in zip(proposals, labels, strict=True):
        for target in actual:
            totals[CLASSES[target.class_id]] += 1
        remaining = list(actual)
        for box in sorted(proposed, key=lambda item: item.score, reverse=True):
            overlap, index = max(((intersection_over_union(box.xyxy, target.xyxy), index)
                                  for index, target in enumerate(remaining)), default=(0.0, -1))
            if overlap >= 0.50:
                coverage[CLASSES[remaining.pop(index).class_id]] += 1
    metric["localization_coverage"] = {brand: {"covered": coverage[brand], "labels": totals[brand]} for brand in CLASSES}
    metric["warm_median_ms"] = 1000 * median(timing) if timing else None
    return metric


def evaluate(dataset, identify, detector, candidates=None):
    paths, labels = read_validation(dataset)
    names = [file.name for file in paths]
    if candidates is not None and candidates["images"] != names:
        raise ValueError("Cached proposals do not match the selected validation images.")
    oracle, packages, output, times = [], [], [], []
    for index, file in enumerate(paths):
        with Image.open(file) as source:
            image = source.convert("RGB")
        labeled = labels[index]
        reference = identify([image.crop(box.xyxy) for box in labeled])
        oracle.append([Detection(brand, actual.xyxy, confidence) for (brand, confidence), actual in zip(reference, labeled, strict=True)])
        start = perf_counter()
        if detector is not None:
            result = detector.predict(image, imgsz=960, rect=False, conf=PROPOSAL_CONFIDENCE, iou=0.45,
                                      max_det=200, device="cpu", verbose=False)[0]
            boxes = [box for box in model_results(result) if box.class_id == 39]
        else:
            boxes = [Detection(**box) for box in candidates["predictions"][index]
                     if box["score"] >= PROPOSAL_CONFIDENCE and not is_empty_box(box["xyxy"])]
        matches = identify([image.crop(box.xyxy) for box in boxes])
        times.append(perf_counter() - start)
        packages.append(boxes)
        output.append([Detection(brand, proposal.xyxy, confidence) for (brand, confidence), proposal in zip(matches, boxes, strict=True)])
    oracle_counts = defaultdict(Counter)
    for truth, choices in zip(labels, oracle, strict=True):
        for actual, predicted in zip(truth, choices, strict=True):
            oracle_counts[CLASSES[actual.class_id]]["labeled"] += 1
            oracle_counts[CLASSES[actual.class_id]]["correct"] += actual.class_id == predicted.class_id
    return {"classified_proposals": scores(packages, labels, names, times[1:] if detector is not None else [], output),
            "oracle_crop_top1": dict(oracle_counts), "image_count": len(paths)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("training", "original", "crowded", "backbone", "detector", "output"):
        parser.add_argument(f"--{field}", type=Path, required=True)
    parser.add_argument("--original-proposals", type=Path, required=True)
    parser.add_argument("--crowded-proposals", type=Path, required=True)
    parser.add_argument("--other-labels", type=Path)
    args = parser.parse_args()
    verify(args.backbone, MOBILENET_CHECKSUM)
    verify(args.detector, BOTTLE_CHECKSUM)
    args.output.mkdir(parents=True, exist_ok=False)
    detector_config.OUTPUTS = args.output / "runtime"
    detector_config.configure_cpu(4)
    import torch
    from ultralytics import YOLO

    others = json.loads(args.other_labels.read_bytes()) if args.other_labels else []
    identify, crop_counts, head = make_classifier(training_crops(args.training, others), args.backbone)
    torch.save(head, args.output / "crop-head.pth")
    detector = YOLO(str(args.detector.resolve()), task="detect")
    if detector.names[39] != "bottle":
        raise ValueError("The COCO checkpoint does not have the expected bottle class.")
    report = {"training_crops": crop_counts, "confidence": BRAND_CONFIDENCE, "proposal_confidence": PROPOSAL_CONFIDENCE}
    for label, dataset, raw in (("original", args.original, args.original_proposals),
                                ("crowded", args.crowded, args.crowded_proposals)):
        report[label] = {"generic_bottle": evaluate(dataset, identify, detector),
                         "reclassified_prior_yolo": evaluate(dataset, identify, None, json.loads(raw.read_bytes()))}
    (args.output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for name in ("original", "crowded"):
        print(name,[(mode,row["classified_proposals"]["correct_boxes"],row["classified_proposals"]["count_mae"])
                    for mode,row in report[name].items()],flush=True)


if __name__ == "__main__":
    main()
