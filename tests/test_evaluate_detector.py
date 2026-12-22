from model.evaluate import Detection, score_counts


def test_double_and_wrong_brand_predictions_do_not_match_one_label():
    target = Detection(0, (10, 10, 20, 20))
    duplicate = Detection(0, target.xyxy, 0.7)
    wrong_brand = Detection(1, target.xyxy, 0.9)

    result = score_counts(
        [[target, duplicate, wrong_brand]], [[target]], ["shelf.jpg"], 2, 0.5,
    )

    assert (result["correct_boxes"], result["false_positives"], result["missed_boxes"]) == (1, 2, 0)
    assert result["count_mae"] == 1.0


def test_count_error_includes_negative_shelves_and_missing_units():
    box = Detection(0, (10, 10, 20, 20))
    result = score_counts(
        [[box], []], [[], [box]], ["empty-shelf.jpg", "stocked-shelf.jpg"], 2, 0.5,
    )

    assert (result["correct_boxes"], result["false_positives"], result["missed_boxes"]) == (0, 1, 1)
    assert result["count_mae"] == 0.5
    assert result["exact_count_rate"] == 0.5


def test_development_yaml_excludes_the_final_test_split(tmp_path, monkeypatch):
    import json

    from model import detector_config

    dataset = tmp_path / "dataset"
    for split in ("train", "val"):
        (dataset / "images" / split).mkdir(parents=True)
        (dataset / "labels" / split).mkdir(parents=True)
    (dataset / "classes.txt").write_text("Coca-Cola\n", encoding="utf-8")
    monkeypatch.setattr(detector_config, "ROOT", tmp_path)

    yaml = detector_config.write_development_yaml(
        {"dataset": "dataset", "classes": ["Coca-Cola"]}, tmp_path,
    )
    data = json.loads(yaml.read_text(encoding="utf-8"))

    assert set(data) == {"path", "train", "val", "names"}
    assert (data["train"], data["val"]) == ("images/train", "images/val")
