"""Build a license-allowlisted training and validation snapshot outside Git."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import random
from shutil import copyfile

from PIL import Image

from app.products import PRODUCTS
from model.balance_data import image_hash
from model.detector_config import digest
from model.validate_dataset import validate_dataset

CC4 = "https://creativecommons.org/licenses/by/4.0/"
IIMA = "https://universe.roboflow.com/iimacapstone/inventory-display-tracking-in-retail-stores-using-computer-vision"
BOTTLES = "https://universe.roboflow.com/soft-drink/soft-drinks-bottles-vsyco"
SHELVES = "https://universe.roboflow.com/imagerecognition-thisc/products-shelves-recognition"
COLD = "https://universe.roboflow.com/cold-drinks-o5iud/cold-drinks-qki32"
SEED = 712


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def source_index(project):
    study = project / "outputs/day6"
    sources = {}
    for item in read_json(project / "dataset/online-five-brand/provenance.json"):
        if item["split"] != "train":
            continue
        source = item.get("source", "")
        if source.startswith("dataset/cold-drinks-v1-export/"):
            sources[Path(item["image"]).name] = ("Cold Drinks", COLD, source)
        if source.startswith("dataset/products-shelves-recognition-v1-export/"):
            sources[Path(item["image"]).name] = ("products-shelves-recognition", SHELVES, source)
    for item in read_json(study / "iima-study/training-audit.json")["sources"]:
        if item["source"] == IIMA + "/dataset/2" and item["license"] == "CC BY 4.0":
            sources[f"iima-{item['id']:03d}.jpg"] = ("iimacapstone", item["source"], item["source_path"])
    for item in read_json(study / "balanced/data/audit.json")["training_sources"]:
        if item["source"].startswith(IIMA + "/images/") and item["license"] == CC4:
            sources[item["name"] + ".jpg"] = ("iimacapstone", item["source"], item["group"])
    for item in read_json(study / "roboflow-bottles/data/audit.json")["new_sources"]:
        if item["source"] == BOTTLES + "/dataset/12" and item["license"] == "CC BY 4.0":
            sources[item["image"]] = ("Soft Drink", item["source"], item["archive_image"])
    return sources


def choose_groups(rows):
    """Keep previously reviewed scenes and near-identical frames in one partition."""
    parent = {row["group"]: row["group"] for row in rows}

    def component(group):
        while parent[group] != group:
            group = parent[group]
        return group

    for index, row in enumerate(rows):
        for other in rows[:index]:
            if (row["visual_hash"] ^ other["visual_hash"]).bit_count() <= 16:
                parent[component(row["group"])] = component(other["group"])
    groups = defaultdict(list)
    for row in rows:
        row["group"] = component(row["group"])
        groups[row["group"]].append(row)
    eligible = sorted(
        group for group, members in groups.items()
        if all(item["author"] != "Cold Drinks" for item in members)
    )
    counts = Counter()
    for row in rows:
        counts.update(row["classes"])
    rng = random.Random(SEED)
    best = None
    for _ in range(4000):
        holdout = rng.sample(eligible, min(len(eligible), rng.randint(6, 14)))
        scenes = [row for group in holdout for row in groups[group]]
        labels = Counter()
        for row in scenes:
            labels.update(row["classes"])
        if min(labels[i] for i in range(len(PRODUCTS))) < 3:
            continue
        score = abs(len(scenes) / len(rows) - 0.18)
        score += sum(abs(labels[i] / counts[i] - 0.18) for i in range(len(PRODUCTS)))
        score += 0.2 if not any(not row["classes"] for row in scenes) else 0
        if best is None or score < best[0]:
            best = score, set(holdout)
    if best is None:
        raise ValueError("No license-cleared validation split covers all five classes.")
    return best[1]


def build(project, output):
    snapshot = project / "outputs/day6/iima-study/training-reviewed"
    sources = source_index(project)
    rows = []
    existing_hashes = set()
    with (snapshot / "groups.csv").open(encoding="utf-8", newline="") as stream:
        originals = sorted(csv.DictReader(stream), key=lambda row: row["image"])
    for row in originals:
        name = Path(row["image"]).name
        if not row["image"].startswith("train/") or name not in sources:
            continue
        photo = snapshot / "images" / row["image"]
        label = (snapshot / "labels" / row["image"]).with_suffix(".txt")
        sha = digest(photo)
        if sha in existing_hashes:
            continue
        existing_hashes.add(sha)
        author, url, original = sources[name]
        with Image.open(photo) as image:
            visual = image_hash(image)
        classes = Counter(int(line.split()[0]) for line in label.read_text(encoding="utf-8").splitlines() if line)
        rows.append(dict(name=name, group=row["group"], author=author, source=url, provider_file=original,
                         license=CC4, image=photo, label=label, sha256=sha, visual_hash=visual, classes=classes))

    validation = choose_groups(rows)
    output.mkdir(parents=True, exist_ok=False)
    (output / "classes.txt").write_text("\n".join(item.name for item in PRODUCTS) + "\n", encoding="utf-8")
    for split in ("train", "val"):
        for folder in ("images", "labels"):
            (output / folder / split).mkdir(parents=True)
    provenance = []
    with (output / "groups.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("image", "group"))
        for row in rows:
            split = "val" if row["group"] in validation else "train"
            destination = f"{split}/{row['name']}"
            copyfile(row["image"], output / "images" / destination)
            copyfile(row["label"], (output / "labels" / destination).with_suffix(".txt"))
            writer.writerow((destination, row["group"]))
            public_fields = ("group", "author", "source", "provider_file", "license", "sha256", "classes")
            provenance.append(dict(image=destination, label_sha256=digest(row["label"]),
                                   **{field: row[field] for field in public_fields}))
    summary, errors = validate_dataset(output, len(PRODUCTS), development_only=True)
    if errors:
        raise ValueError("\n".join(errors))
    record = {"seed": SEED, "summary": summary, "sources": dict(Counter(row["author"] for row in rows)),
              "groups": {split: len({row["group"] for row in provenance if row["image"].startswith(split + "/")})
                         for split in ("train", "val")}, "files": provenance}
    (output / "release-provenance.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in record.items() if key != "files"}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build(args.workspace.resolve(), args.output.resolve())


if __name__ == "__main__":
    main()
