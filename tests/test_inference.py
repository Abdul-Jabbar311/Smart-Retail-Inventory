import json
from hashlib import sha256
from io import BytesIO
from types import SimpleNamespace

from PIL import Image
import pytest

from app import inference
from app.inference import Detection, InferenceError, InvalidImage, ModelUnavailable
from app.products import PRODUCTS


def upload(format="PNG", size=(10, 12), **options):
    buffer = BytesIO()
    with Image.new("RGB", size, "blue") as image:
        image.save(buffer, format, **options)
    return buffer.getvalue()


class FakeDetector:
    def __init__(self, boxes=()):
        self.boxes = boxes
        self.calls = []

    def detect(self, image):
        self.calls.append((image.mode, image.size))
        return "detector-test-v1", self.boxes


def test_predict_returns_all_five_counts_and_boxes():
    boxes = (Detection("coca_cola", 0.8, (0, 0, 3, 9)), Detection("coca_cola", 0.7, (4, 0, 8, 9)),
             Detection("seven_up", 0.6, (0, 9, 3, 12)))
    detector = FakeDetector(boxes)
    result = inference.InferenceService(detector).predict(upload())

    assert detector.calls == [("RGB", (10, 12))]
    assert result.image_size == (10, 12)
    assert result.model_version == "detector-test-v1"
    assert result.detections == boxes
    assert result.counts == {"coca_cola": 2, "pepsi": 0, "sprite": 0, "fanta": 0, "seven_up": 1}


def test_unavailable_crowded_mode_never_falls_back_to_standard():
    class MissingCrowdedDetector:
        def detect(self, _image):
            raise ModelUnavailable("Missing crowded checkpoint.")

    standard = FakeDetector()
    service = inference.InferenceService(standard, crowded_detector=MissingCrowdedDetector())
    with pytest.raises(ModelUnavailable, match="Missing crowded checkpoint"):
        service.predict(upload(), mode=inference.DetectionMode.CROWDED)
    assert not standard.calls
    assert service.predict(upload()).mode == inference.DetectionMode.STANDARD


def test_unavailable_enhanced_mode_never_falls_back_to_other_detectors():
    class MissingEnhancedDetector:
        def detect(self, _image):
            raise ModelUnavailable("Missing enhanced checkpoint.")

    standard, crowded = FakeDetector(), FakeDetector()
    service = inference.InferenceService(standard, crowded_detector=crowded,
                                         enhanced_detector=MissingEnhancedDetector())
    with pytest.raises(ModelUnavailable, match="Missing enhanced checkpoint"):
        service.predict(upload(), mode=inference.DetectionMode.ENHANCED)
    assert not standard.calls and not crowded.calls


def test_unknown_mode_never_runs_any_detector():
    standard, crowded, enhanced = FakeDetector(), FakeDetector(), FakeDetector()
    service = inference.InferenceService(standard, crowded_detector=crowded, enhanced_detector=enhanced)
    with pytest.raises(InferenceError):
        service.predict(upload(), mode="unknown")
    assert not standard.calls
    assert not crowded.calls
    assert not enhanced.calls


def test_jpeg_orientation_is_corrected_before_inference():
    exif = Image.Exif()
    exif[274] = 6
    detector = FakeDetector()
    result = inference.InferenceService(detector).predict(upload("JPEG", (3, 7), exif=exif))

    assert detector.calls == [("RGB", (7, 3))]
    assert result.image_size == (7, 3)
    assert set(result.counts.values()) == {0}


def test_transparent_png_is_flattened_onto_white():
    buffer = BytesIO()
    with Image.new("RGBA", (2, 1), (255, 0, 0, 0)) as image:
        image.putpixel((1, 0), (0, 0, 255, 255))
        image.save(buffer, "PNG")
    with inference.decode_image(buffer.getvalue()) as decoded:
        assert (decoded.getpixel((0, 0)), decoded.getpixel((1, 0))) == ((255, 255, 255), (0, 0, 255))


@pytest.mark.parametrize("bad_upload", [b"", b"not-a-photo", upload("GIF"), upload("PNG")[:30], upload("JPEG")[:90]])
def test_invalid_uploads_never_reach_model(bad_upload):
    detector = FakeDetector()

    with pytest.raises(InvalidImage):
        inference.InferenceService(detector).predict(bad_upload)

    assert detector.calls == []


def test_upload_byte_and_pixel_limits(monkeypatch):
    data = upload()
    detector = FakeDetector()
    service = inference.InferenceService(detector)
    monkeypatch.setattr(inference, "MAX_UPLOAD_BYTES", len(data) - 1)
    with pytest.raises(InvalidImage, match="MiB"):
        service.predict(data)

    monkeypatch.setattr(inference, "MAX_UPLOAD_BYTES", len(data))
    monkeypatch.setattr(inference, "MAX_IMAGE_PIXELS", 119)
    with pytest.raises(InvalidImage, match="pixels"):
        service.predict(data)

    assert detector.calls == []


def test_decoder_handles_corrupt_png_after_pillow_open_is_patched(monkeypatch):
    valid = upload()

    def optional_plugin_fallback(*args, **kwargs):
        raise ModuleNotFoundError("Optional HEIF decoder")

    monkeypatch.setattr(Image, "open", optional_plugin_fallback)
    with inference.decode_image(valid) as image:
        assert image.size == (10, 12)
    with pytest.raises(InvalidImage, match="readable JPEG or PNG"):
        inference.decode_image(valid[:30])


@pytest.mark.parametrize("bad_box", [
    Detection("unknown-product", .6, (0, 0, 3, 3)),
    Detection("pepsi", float("nan"), (0, 0, 3, 3)),
    Detection("pepsi", .6, (3, 0, 2, 3)),
    Detection("pepsi", .6, (0, 0, 11, 3)),
])
def test_invalid_model_output_is_an_error(bad_box):
    service = inference.InferenceService(FakeDetector((bad_box,)))
    with pytest.raises(InferenceError):
        service.predict(upload())


def test_model_failure_is_an_error():
    class FailingDetector:
        def detect(self, image):
            raise RuntimeError("synthetic detector failure")

    with pytest.raises(InferenceError, match="could not process"):
        inference.InferenceService(FailingDetector()).predict(upload())


def test_yolo_clipped_empty_box_keeps_the_other_detections(monkeypatch):
    def fake_tensor(rows):
        return SimpleNamespace(tolist=lambda: rows)

    model_output = SimpleNamespace(boxes=SimpleNamespace(
        xyxy=fake_tensor([[10, 4, 10, 12], [1, 2, 5, 12]]),
        cls=fake_tensor([0.0, 1.0]),
        conf=fake_tensor([0.8, 0.7]),
    ))
    model = SimpleNamespace(predict=lambda **kwargs: [model_output])
    spec = SimpleNamespace(classes=("Coca-Cola", "Pepsi"), options={}, version="detector-test-v1")
    detector = inference.YoloDetector()
    monkeypatch.setattr(detector, "_load", lambda: (spec, model))

    result = inference.InferenceService(detector).predict(upload())

    assert result.detections == (Detection("pepsi", 0.7, (1, 2, 5, 12)),)


@pytest.fixture
def fake_manifest(tmp_path, monkeypatch):
    monkeypatch.setattr(inference, "ROOT", tmp_path)
    models = tmp_path / "weights"
    models.mkdir()
    checkpoint = models / "fixture.pt"
    checkpoint.write_bytes(b"test data, never load as a real checkpoint")
    path = tmp_path / "manifest.json"
    data = {
        "schema_version": 1,
        "task": "detect",
        "model_id": "replaceable-v3",
        "classes": [product.name for product in reversed(PRODUCTS)],
        "checkpoint": {"path": "weights/fixture.pt", "bytes": checkpoint.stat().st_size,
                       "sha256": sha256(checkpoint.read_bytes()).hexdigest()},
        "runtime": {"device": "cpu", "cpu_threads": 1},
        "inference": {"imgsz": 416, "confidence": 0.45, "nms_iou": 0.45,
                      "rect": False, "agnostic_nms": True, "max_det": 100},
    }
    path.write_text(json.dumps(data), encoding="utf-8")
    return path, checkpoint


def test_manifest_allows_a_verified_reordered_model(fake_manifest):
    path, checkpoint = fake_manifest
    spec = inference._read_spec(path)

    assert spec.version == "replaceable-v3"
    assert spec.classes[0] == "7UP"
    assert spec.weights == checkpoint
    assert spec.options["conf"] == 0.45


@pytest.mark.parametrize("problem", ["missing", "mismatch", "outside-weights"])
def test_untrusted_checkpoint_rejected_before_yolo_setup(fake_manifest, problem, monkeypatch):
    path, checkpoint = fake_manifest
    if problem == "missing":
        data = json.loads(path.read_text(encoding="utf-8"))
        data["checkpoint"]["path"] = "weights/missing.pt"
        path.write_text(json.dumps(data), encoding="utf-8")
    elif problem == "mismatch":
        checkpoint.write_bytes(b"x" * checkpoint.stat().st_size)
    else:
        checkpoint = checkpoint.rename(path.parent / "outside.pt")
        data = json.loads(path.read_text(encoding="utf-8"))
        data["checkpoint"]["path"] = checkpoint.name
        path.write_text(json.dumps(data), encoding="utf-8")

    def must_not_start(_threads):
        pytest.fail("An unverified checkpoint reached the model loader.")

    monkeypatch.setattr(inference, "configure_cpu", must_not_start)
    service = inference.InferenceService(inference.YoloDetector(path))
    with pytest.raises(ModelUnavailable):
        service.predict(upload())
