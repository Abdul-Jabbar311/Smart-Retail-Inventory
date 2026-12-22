import shutil
from pathlib import Path

import pytest
from PIL import Image

from model.validate_dataset import SPLITS, main, validate_dataset

VALID_LABELS = "0 0.25 0.50 0.20 0.25\n1 0.50 0.50 0.20 0.25\n2 0.75 0.50 0.20 0.25\n"


@pytest.fixture
def sample_dataset(tmp_path: Path) -> Path:
    rows = ["image,group"]
    for index, split in enumerate(SPLITS):
        images = tmp_path / "images" / split
        labels = tmp_path / "labels" / split
        images.mkdir(parents=True)
        labels.mkdir(parents=True)
        with Image.new("RGB", (8, 8), (index, 0, 0)) as image:
            image.save(images / "shelf.png")
        (labels / "shelf.txt").write_text(VALID_LABELS, encoding="utf-8")
        rows.append(f"{split}/shelf.png,scene-{index}")
    (tmp_path / "groups.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    return tmp_path


def test_valid_dataset_and_explicit_empty_shelf(sample_dataset: Path):
    with Image.new("RGB", (8, 8), (12, 0, 0)) as image:
        image.save(sample_dataset / "images" / "train" / "empty.png")
    (sample_dataset / "labels" / "train" / "empty.txt").touch()
    with (sample_dataset / "groups.csv").open("a", encoding="utf-8") as manifest:
        manifest.write("train/empty.png,empty-scene\n")

    summary, errors = validate_dataset(sample_dataset, 3)

    assert errors == []
    assert summary == {"train": (2, [1, 1, 1]), "val": (1, [1, 1, 1]), "test": (1, [1, 1, 1])}


@pytest.mark.parametrize(
    ("annotation", "message"),
    [
        ("3 0.50 0.50 0.20 0.20", "class ID 3 is outside"),
        ("1.5 0.50 0.50 0.20 0.20", "expected a class ID and four box numbers"),
        ("0 0.50 0.50 0.20", "expected a class ID and four box numbers"),
        ("0 0.50 0.50 0.00 0.20", "invalid normalized box"),
        ("0 0.99 0.50 0.20 0.20", "invalid normalized box"),
        ("0 0.50 NaN 0.20 0.20", "invalid normalized box"),
    ],
)
def test_invalid_labels_fail(sample_dataset: Path, annotation: str, message: str, capsys):
    (sample_dataset / "labels" / "train" / "shelf.txt").write_text(annotation, encoding="utf-8")

    assert main([str(sample_dataset), "--class-count", "3"]) == 1
    report = capsys.readouterr().out
    assert "train/shelf.png, label line 1" in report
    assert message in report


def test_group_cannot_cross_splits(sample_dataset: Path):
    manifest = sample_dataset / "groups.csv"
    manifest.write_text(manifest.read_text(encoding="utf-8").replace("scene-1", "scene-0"), encoding="utf-8")
    _, errors = validate_dataset(sample_dataset, 3)
    assert any("capture group scene-0 also appears in train" in error for error in errors)


def test_exact_duplicate_fails(sample_dataset: Path):
    shutil.copyfile(sample_dataset / "images" / "train" / "shelf.png", sample_dataset / "images" / "test" / "shelf.png")
    _, errors = validate_dataset(sample_dataset, 3)
    assert "test/shelf.png: exact duplicate of train/shelf.png" in errors


def test_missing_and_orphan_labels_fail(sample_dataset: Path):
    (sample_dataset / "labels" / "train" / "shelf.txt").rename(
        sample_dataset / "labels" / "train" / "other.txt"
    )
    _, errors = validate_dataset(sample_dataset, 3)
    assert "train/shelf.png: missing or unreadable label file" in errors
    assert "train/other.txt: label has no matching image" in errors


def test_unreadable_image_fails(sample_dataset: Path):
    (sample_dataset / "images" / "train" / "shelf.png").write_text("not an image", encoding="utf-8")
    _, errors = validate_dataset(sample_dataset, 3)
    assert "train/shelf.png: unreadable image or unexpected file format" in errors


def test_every_class_must_be_in_each_split(sample_dataset: Path):
    (sample_dataset / "labels" / "test" / "shelf.txt").write_text(VALID_LABELS.splitlines()[0], encoding="utf-8")
    _, errors = validate_dataset(sample_dataset, 3)
    assert "test: no boxes for class IDs 1, 2" in errors


def test_group_manifest_must_match_images(sample_dataset: Path):
    manifest = sample_dataset / "groups.csv"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace("train/shelf.png", "train/other.png"),
        encoding="utf-8",
    )
    _, errors = validate_dataset(sample_dataset, 3)
    assert "train/shelf.png: missing capture group" in errors
    assert "groups.csv: no matching image for train/other.png" in errors


def test_development_snapshot_never_reads_test_paths(sample_dataset: Path, monkeypatch):
    manifest = sample_dataset / "groups.csv"
    lines = manifest.read_text(encoding="utf-8").splitlines()
    manifest.write_text("\n".join(line for line in lines if not line.startswith("test/")) + "\n")

    original_rglob = Path.rglob

    def only_development_paths(path, pattern):
        if path.name == "test":
            pytest.fail("The development validator accessed the test split.")
        return original_rglob(path, pattern)

    monkeypatch.setattr(Path, "rglob", only_development_paths)
    summary, errors = validate_dataset(sample_dataset, 3, development_only=True)

    assert errors == []
    assert summary == {"train": (1, [1, 1, 1]), "val": (1, [1, 1, 1])}
