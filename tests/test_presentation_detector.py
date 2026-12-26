"""Verify the frozen brand review rules without loading weights in CI."""

from hashlib import sha256
import json

from PIL import Image
import pytest

from app.inference import Detection, ModelUnavailable
from app.presentation_detector import _load_profile, _refine
from app.products import PRODUCTS


class Brands:
    def __init__(self, *answers):
        self.answers = answers
        self.received = None

    def read(self, image, proposals):
        self.received = proposals
        return self.answers


def test_refinement_keeps_strong_boxes_and_only_accepts_supported_brands():
    strong = Detection("coca_cola", 0.84, (1, 1, 5, 13))
    duplicate = Detection("sprite", 0.26, (1, 1, 5, 13))
    weak = Detection("sprite", 0.24, (6, 1, 11, 13))
    other = Detection("fanta", 0.18, (12, 1, 16, 13))
    uncertain = Detection("sprite", 0.16, (17, 1, 23, 13))
    noise = Detection("fanta", 0.09, (24, 1, 30, 13))
    brands = Brands((1, 0.90), (3, 0.80), (5, 0.92), (2, 0.69))
    with Image.new("RGB", (32, 20)) as image:
        result = _refine(image, (strong, duplicate, weak, other, uncertain, noise), brands)
    assert brands.received == [duplicate, weak, other, uncertain]
    assert result == (strong, Detection("fanta", (0.24 * 0.80)**0.5, weak.box))


def test_refinement_skips_brand_inference_when_no_proposals_need_it():
    brands = Brands()
    with Image.new("RGB", (32, 20)) as image:
        assert _refine(image, (), brands) == ()
    assert brands.received is None


def test_classifier_rejects_wrong_checkpoint_before_loading(tmp_path, monkeypatch):
    weights_root = tmp_path / "weights"
    weights_root.mkdir()
    (weights_root / "brand.pt").write_bytes(b"wrong data")
    localizer = tmp_path / "enhanced.json"
    configuration = json.dumps({"model_id": "frozen-localizer"}, sort_keys=True, separators=(",", ":"))
    localizer.write_text(configuration, encoding="utf-8")
    manifest = tmp_path / "presentation.json"
    manifest.write_text(json.dumps({
        "schema_version": 1,
        "model_id": "frozen-presentation",
        "brands": [product.name for product in PRODUCTS] + ["Other"],
        "localizer": {"model_id": "frozen-localizer", "config_sha256": sha256(configuration.encode()).hexdigest()},
        "brand_classifier": {"file": "brand.pt", "bytes": 10, "sha256": "0" * 64},
    }), encoding="utf-8")

    def never_load(_):
        pytest.fail("Attempted to load classifier weights before checking the digest.")

    monkeypatch.setattr("app.presentation_detector._TorchBrands", never_load)
    with pytest.raises(ModelUnavailable):
        _load_profile(manifest, localizer, weights_root)
