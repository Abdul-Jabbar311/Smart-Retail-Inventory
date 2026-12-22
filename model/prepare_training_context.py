"""Build the audited Day 3 training snapshot without opening the held-out test split."""

import csv
import json
from pathlib import Path
from random import Random
import shutil
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from model.detector_config import ROOT, development_fingerprints, digest, read_config
from model.validate_dataset import validate_dataset

SOURCE_INDEX = Path(__file__).with_name("shelf-context-sources.json")
TARGET = ROOT / "dataset" / "shelf-context-v2"
CUTOUTS = {
    0: ("package-14.jpg", "package-23.jpg"),
    1: ("package-42.jpg", "package-47.jpg"),
    2: ("package-53.jpg", "package-58.jpg"),
    3: ("package-32.jpg", "package-38.jpg"),
    4: ("package-03.jpg", "package-09.jpg"),
}


def labels_for(path, boxes, size):
    width, height = size
    rows = []
    for class_id, left, top, right, bottom in boxes:
        if not (0 <= left < right <= width and 0 <= top < bottom <= height):
            raise ValueError(f"A box is outside {path.name}.")
        coords = ((left + right) / (2 * width), (top + bottom) / (2 * height),
                  (right - left) / width, (bottom - top) / height)
        rows.append(f"{class_id} " + " ".join(f"{value:.8f}" for value in coords) + "\n")
    path.write_text("".join(rows), encoding="utf-8")


def review_crop(path, example):
    with Image.open(path) as original:
        image = ImageOps.exif_transpose(original).convert("RGB")
    if "crop" not in example:
        return image, []
    ref_width, ref_height = example["size"]
    if abs(image.width / image.height - ref_width / ref_height) > 0.015:
        raise ValueError(f"Unexpected aspect ratio for {path.name}.")
    sx, sy = image.width / ref_width, image.height / ref_height
    left, top, right, bottom = [round(a * b) for a, b in zip(example["crop"], (sx, sy, sx, sy))]
    boxes = [
        (class_id, round(x1 * sx) - left, round(y1 * sy) - top,
         round(x2 * sx) - left, round(y2 * sy) - top)
        for class_id, x1, y1, x2, y2 in example["boxes"]
    ]
    return image.crop((left, top, right, bottom)), boxes


def package_cutout(base, name, class_id):
    image_path = base / "images" / "train" / name
    label_path = base / "labels" / "train" / Path(name).with_suffix(".txt").name
    index, x, y, width, height = map(float, label_path.read_text(encoding="utf-8").split())
    if index != class_id:
        raise ValueError(f"Package {name} has an unexpected class.")
    with Image.open(image_path) as image:
        crop = (
            max(0, round((x - width / 2) * image.width) - 3),
            max(0, round((y - height / 2) * image.height) - 3),
            min(image.width, round((x + width / 2) * image.width) + 3),
            min(image.height, round((y + height / 2) * image.height) + 3),
        )
        product = ImageOps.expand(image.convert("RGB").crop(crop), border=1, fill="white")
    mask = Image.new("L", product.size)
    mask.putdata([0 if min(pixel) >= 225 and max(pixel) - min(pixel) <= 28 else 255
                  for pixel in product.get_flattened_data()])
    ImageDraw.floodfill(mask, (0, 0), 128)
    alpha = mask.point(lambda value: 0 if value == 128 else 255)
    if alpha.getbbox() is None:
        raise ValueError(f"No package pixels in {name}.")
    product.putalpha(alpha)
    return product.crop(alpha.getbbox())


def compose(background, brands, cutouts, rng):
    width, height = 640, rng.choice((420, 480, 520))
    canvas = ImageOps.fit(background, (width, height)).filter(ImageFilter.GaussianBlur(1.1))
    canvas = ImageEnhance.Brightness(canvas).enhance(rng.uniform(0.79, 1.06)).convert("RGBA")
    ledge = int(height * rng.uniform(.78, .91))
    tint = rng.choice(((105, 110, 107), (123, 115, 100), (78, 84, 80)))
    ImageDraw.Draw(canvas).rectangle((0, ledge, width, ledge + 10), fill=tint)

    lane = (width - 38) / len(brands)
    boxes, ingredients = [], []
    for position, class_id in enumerate(brands):
        name = rng.choice(CUTOUTS[class_id])
        cutout = cutouts[name]
        ideal_height = height * rng.uniform(.35, .65)
        scale = min(ideal_height / cutout.height, (.81 * lane) / cutout.width)
        product = cutout.resize((round(cutout.width * scale), round(cutout.height * scale)),
                                Image.Resampling.LANCZOS)
        left = round(19 + (position + .5) * lane - product.width / 2 + rng.uniform(-5, 5))
        top = ledge - product.height
        shadow = Image.new("RGBA", canvas.size)
        ImageDraw.Draw(shadow).ellipse((left - 4, ledge - 5, left + product.width + 4, ledge + 2),
                                      fill=(0, 0, 0, 95))
        canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(3)))
        canvas.alpha_composite(product, (left, top))
        x1, y1, x2, y2 = product.getchannel("A").point(lambda value: 255 if value >= 128 else 0).getbbox()
        boxes.append((class_id, left + x1, top + y1, left + x2, top + y2))
        ingredients.append(name)
    return canvas.convert("RGB"), boxes, ingredients


def main():
    config = read_config()
    base = ROOT / config["dataset"]
    if TARGET.exists() or TARGET.is_symlink() or TARGET.parent.resolve() != TARGET.parent:
        raise FileExistsError("The training snapshot path must be new and inside dataset/.")
    sources = json.loads(SOURCE_INDEX.read_text(encoding="utf-8"))
    original = json.loads((base / "provenance.json").read_text(encoding="utf-8"))
    reserved = [entry for entry in original if entry["split"] != "train"]
    reserved_hashes = {entry.get("source_sha256") for entry in reserved}
    reserved_groups = {entry["group"] for entry in reserved}
    reserved_authors = {entry.get("author", "").casefold() for entry in reserved}
    added_hashes = {}
    original_validation = development_fingerprints(config)["val"]

    with TemporaryDirectory(prefix=".context-build-", dir=TARGET.parent) as temp:
        draft = Path(temp) / "development"
        for kind in ("images", "labels"):
            for split in ("train", "val"):
                shutil.copytree(base / kind / split, draft / kind / split)
        shutil.copyfile(base / "classes.txt", draft / "classes.txt")
        records = [entry for entry in original if entry["split"] in ("train", "val")]
        background_paths = []
        for example in sources["examples"]:
            source = (ROOT / example["source"]).resolve(strict=True)
            if not source.is_relative_to(ROOT) or digest(source) != example["sha256"]:
                raise ValueError(f"The source for {example['name']} differs from the reviewed image.")
            checksum = example["sha256"]
            group = example["group"]
            if (checksum in reserved_hashes or group in reserved_groups
                    or example["author"].casefold() in reserved_authors):
                raise ValueError(f"Reserved source overlap for {example['name']}.")
            if added_hashes.setdefault(checksum, group) != group:
                raise ValueError(f"One source occurs in several groups for {example['name']}.")
            image, boxes = review_crop(source, example)
            image_key = f"train/{example['name']}.jpg"
            output = draft / "images" / image_key
            image.save(output, quality=94, subsampling=0)
            labels_for(draft / "labels" / Path(image_key).with_suffix(".txt"), boxes, image.size)
            records.append({
                **example, "image": image_key, "split": "train", "source_sha256": checksum,
                "purpose": "reviewed fridge positives" if boxes else "reviewed negatives",
                "prepared_sha256": digest(output),
            })
            if example["background"]:
                background_paths.append(output)

        rng = Random(sources["seed"])
        cutouts = {name: package_cutout(base, name, class_id)
                   for class_id, names in CUTOUTS.items() for name in names}
        # Slightly favor Pepsi, Sprite, and 7UP, which are scarce in real training scenes.
        deck = [1, 2, 4, 0, 3, 1, 2, 4]
        for index in range(sources["compositions"]):
            count = rng.randint(3, 6)
            brands = [deck[(index * 5 + step) % len(deck)] for step in range(count)]
            rng.shuffle(brands)
            background = background_paths[index % len(background_paths)]
            with Image.open(background) as image:
                scene, boxes, ingredients = compose(image, brands, cutouts, rng)
            image_key = f"train/context-composite-{index+1:02d}.jpg"
            path = draft / "images" / image_key
            scene.save(path, quality=94, subsampling=0)
            labels_for(draft / "labels" / Path(image_key).with_suffix(".txt"), boxes, scene.size)
            records.append({
                "image": image_key, "group": "synthetic-shelf-context", "split": "train",
                "purpose": "synthetic training with real retail background", "seed": sources["seed"],
                "background": background.name, "packages": ingredients, "prepared_sha256": digest(path),
            })

        with (draft / "groups.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["image", "group"], extrasaction="ignore")
            writer.writeheader()
            writer.writerows(records)
        (draft / "provenance.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
        summary, errors = validate_dataset(draft, len(config["classes"]), development_only=True)
        if errors:
            raise ValueError("\n".join(errors))
        if development_fingerprints({**config, "dataset": draft})["val"] != original_validation:
            raise ValueError("The development snapshot changed the reviewed validation inputs.")
        draft.rename(TARGET)
    print(summary)


if __name__ == "__main__":
    main()
