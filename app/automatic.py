"""Run the automatic shelf profile frozen on the development photos."""

from typing import Protocol

from PIL import Image

from app.inference import Detection, Detector
from app.shelf_fusion import Evidence, fuse

PROFILE = "retail-auto-iima-consensus-v1"
PROPOSAL_FLOOR = 0.08
ROUTING_CONFIDENCE = 0.16
MIN_SHELF_BOXES = 5


class ProposalDetector(Protocol):
    def detect(
        self, image: Image.Image, *, imgsz: int | None = None, confidence: float | None = None,
    ) -> tuple[str, tuple[Detection, ...]]: ...


def _has_shelf_evidence(boxes: tuple[Detection, ...]) -> bool:
    return sum(box.confidence >= ROUTING_CONFIDENCE for box in boxes) >= MIN_SHELF_BOXES


class AutomaticDetector:
    """Keep the simple-scene detector and reconcile two resolutions on busier shelves."""

    def __init__(self, standard: Detector, crowded: ProposalDetector, enhanced: ProposalDetector):
        self._standard = standard
        self._crowded = crowded
        self._enhanced = enhanced

    def detect(self, image: Image.Image) -> tuple[str, tuple[Detection, ...]]:
        _, native = self._enhanced.detect(image, imgsz=800, confidence=PROPOSAL_FLOOR)
        if not _has_shelf_evidence(native):
            _, crowded = self._crowded.detect(image, imgsz=640, confidence=PROPOSAL_FLOOR)
            if not _has_shelf_evidence(crowded):
                _, boxes = self._standard.detect(image)
                return f"{PROFILE}-standard", boxes

        _, high = self._enhanced.detect(image, imgsz=960, confidence=PROPOSAL_FLOOR)
        boxes = fuse(
            {"high": high, "native": native},
            {"high": Evidence(0.30), "native": Evidence(0.60, 0.91)},
            supported_floor=0.18,
            supported_score=0.30,
        )
        return f"{PROFILE}-shelf", boxes
