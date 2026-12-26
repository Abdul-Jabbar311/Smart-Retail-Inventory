"""Cover routing, competing brands and annotation placement."""

from PIL import Image

from app.automatic import AutomaticDetector, PROFILE
from app.inference import Detection
from frontend.presentation import _label_position


class FixedDetector:
    def __init__(self, *passes):
        self.passes = iter(passes)
        self.options = []

    def detect(self, image, **options):
        self.options.append(options)
        return "test-checkpoint", next(self.passes)


def test_falls_back_to_standard_when_neither_probe_finds_shelf_evidence():
    expected = Detection("fanta", 0.72, (2, 2, 8, 12))
    standard = FixedDetector((expected,))
    crowded = FixedDetector(())
    enhanced = FixedDetector(())
    detector = AutomaticDetector(standard, crowded, enhanced)
    with Image.new("RGB", (80, 40)) as image:
        assert detector.detect(image) == (f"{PROFILE}-standard", (expected,))
    assert standard.options == [{}]
    assert crowded.options == [{"imgsz": 640, "confidence": 0.08}]
    assert enhanced.options == [{"imgsz": 800, "confidence": 0.08}]


def test_shelf_keeps_adjacent_bottles_and_resolves_competing_brands():
    pepsi = Detection("pepsi", 0.52, (1, 1, 7, 18))
    wrong_brand = Detection("coca_cola", 0.31, (1, 1, 7, 18))
    adjacent = Detection("coca_cola", 0.82, (7, 1, 13, 18))
    low = Detection("sprite", 0.20, (1, 1, 7, 18))
    signals = tuple(Detection("sprite", 0.16, (i, 20, i + 3, 25)) for i in range(15, 60, 10))
    enhanced = FixedDetector((pepsi, *signals), (wrong_brand, pepsi, adjacent, low))
    detector = AutomaticDetector(FixedDetector(), FixedDetector(), enhanced)
    with Image.new("RGB", (80, 40)) as image:
        assert detector.detect(image) == (f"{PROFILE}-shelf", (adjacent, pepsi))
    assert enhanced.options == [{"imgsz": 800, "confidence": 0.08}, {"imgsz": 960, "confidence": 0.08}]


def test_annotations_fit_without_overlapping_and_decline_when_no_space_is_available():
    occupied = []
    box = (12, 18, 23, 30)
    first = _label_position(box, (20, 8), (80, 70), occupied)
    assert first is not None
    occupied.append(first)
    second = _label_position(box, (20, 8), (80, 70), occupied)
    assert second is not None
    assert first[3] < second[1] or second[3] < first[1]
    assert _label_position(box, (20, 8), (80, 70), [(0, 0, 79, 69)]) is None
