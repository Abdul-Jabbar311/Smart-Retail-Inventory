"""Verified two-stage CPU detector for the presentation scan workflow."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from pathlib import Path
from threading import Lock
from typing import Protocol

from PIL import Image, ImageOps

from app.inference import Detection, ModelUnavailable
from app.products import PRODUCTS
from app.shelf_fusion import overlap
from model.detector_config import digest

PROPOSAL_FLOOR = 0.10
TRUSTED_DETECTOR_CONFIDENCE = 0.45
BRAND_CONFIDENCE = 0.70
DUPLICATE_IOU = 0.55
DETECTION_LIMIT = 160
CROP_PADDING = 0.06
CROP_SIZE = 140
CLASSIFIER_BATCH = 32


class Localizer(Protocol):
    def detect(
        self, image: Image.Image, *, imgsz: int, confidence: float,
    ) -> tuple[str, tuple[Detection, ...]]: ...


class BrandReader(Protocol):
    def read(self, image: Image.Image, proposals: Sequence[Detection]) -> list[tuple[int, float]]: ...


@dataclass(frozen=True)
class _Profile:
    version: str
    localizer: str
    brands: BrandReader


class _TorchBrands:
    """Load a trusted local classifier exported from the frozen DINOv2 experiment."""

    def __init__(self, checkpoint: Path):
        import torch
        from torchvision.transforms import Normalize, PILToTensor

        self._torch = torch
        self._encoder = torch.jit.load(str(checkpoint), map_location="cpu").eval()
        self._to_tensor = PILToTensor()
        self._normalize = Normalize((0.485, 0.456, 0.406), (0.229, 0.224, 0.225))

    def _crop(self, image: Image.Image, box: Detection):
        left, top, right, bottom = box.box
        pad_x = (right - left) * CROP_PADDING
        pad_y = (bottom - top) * CROP_PADDING
        window = (
            max(0, math.floor(left - pad_x)), max(0, math.floor(top - pad_y)),
            min(image.width, math.ceil(right + pad_x)), min(image.height, math.ceil(bottom + pad_y)),
        )
        with image.crop(window) as crop:
            with ImageOps.pad(crop, (CROP_SIZE, CROP_SIZE), color=(124, 116, 104)) as padded:
                return self._normalize(self._to_tensor(padded).float().div_(255))

    def read(self, image: Image.Image, proposals: Sequence[Detection]) -> list[tuple[int, float]]:
        decisions = []
        with self._torch.inference_mode():
            for start in range(0, len(proposals), CLASSIFIER_BATCH):
                boxes = proposals[start:start + CLASSIFIER_BATCH]
                batch = self._torch.stack([self._crop(image, box) for box in boxes])
                probabilities = self._encoder(batch)
                if probabilities.shape != (len(boxes), len(PRODUCTS) + 1) or not self._torch.isfinite(probabilities).all():
                    raise ValueError("The brand classifier returned invalid scores.")
                confidence, labels = probabilities.max(dim=1)
                decisions.extend(zip(labels.tolist(), confidence.tolist(), strict=True))
        return decisions


def _load_profile(path: Path, localizer_manifest: Path, weights_root: Path) -> _Profile:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        localizer = json.loads(localizer_manifest.read_text(encoding="utf-8"))
        configuration = json.dumps(localizer, sort_keys=True, separators=(",", ":")).encode("utf-8")
        if (
            data["schema_version"] != 1
            or data["brands"] != [product.name for product in PRODUCTS] + ["Other"]
            or data["localizer"]["config_sha256"] != sha256(configuration).hexdigest()
        ):
            raise ValueError("The shelf profile does not match the approved localizer or brand order.")
        locator_id = localizer["model_id"]
        if locator_id != data["localizer"]["model_id"]:
            raise ValueError("The localizer ID does not match the shelf profile.")
        checkpoint = data["brand_classifier"]
        weights = (weights_root / checkpoint["file"]).resolve(strict=True)
        if (
            not weights.is_relative_to(weights_root.resolve()) or weights.suffix != ".pt" or not weights.is_file()
            or weights.stat().st_size != checkpoint["bytes"] or digest(weights) != checkpoint["sha256"]
        ):
            raise ValueError("The brand classifier does not match the approved checkpoint.")
        version = data["model_id"]
        if not isinstance(version, str) or not version or len(version) > 100:
            raise ValueError("The shelf profile has an invalid model ID.")
        return _Profile(version, locator_id, _TorchBrands(weights))
    except (OSError, RuntimeError, TypeError, ValueError, KeyError, ImportError) as error:
        raise ModelUnavailable("The verified shelf profile or brand classifier could not load.") from error


def _refine(
    image: Image.Image, proposals: Sequence[Detection], brands: BrandReader,
) -> tuple[Detection, ...]:
    eligible = [box for box in proposals if box.confidence >= PROPOSAL_FLOOR]
    uncertain = [box for box in eligible if box.confidence < TRUSTED_DETECTOR_CONFIDENCE]
    predictions = iter(brands.read(image, uncertain)) if uncertain else iter(())
    ranked = []
    for box in eligible:
        if box.confidence >= TRUSTED_DETECTOR_CONFIDENCE:
            ranked.append(box)
            continue
        label, confidence = next(predictions)
        if 0 <= label < len(PRODUCTS) and confidence >= BRAND_CONFIDENCE:
            ranked.append(Detection(PRODUCTS[label].id, math.sqrt(box.confidence * confidence), box.box))
    accepted = []
    for box in sorted(ranked, key=lambda candidate: candidate.confidence, reverse=True):
        if all(overlap(box.box, prior.box) <= DUPLICATE_IOU for prior in accepted):
            accepted.append(box)
            if len(accepted) == DETECTION_LIMIT:
                break
    return tuple(accepted)


class PresentationDetector:
    """Find products with IIMA YOLO11s and verify lower-confidence brands with DINOv2."""

    def __init__(
        self, localizer: Localizer, manifest: Path, localizer_manifest: Path, weights_root: Path,
        *, prepare_weights: Callable[[], None] | None = None,
    ):
        self._localizer = localizer
        self._manifest = manifest
        self._localizer_manifest = localizer_manifest
        self._weights_root = weights_root
        self._prepare_weights = prepare_weights
        self._loaded: _Profile | None = None
        self._lock = Lock()

    def detect(self, image: Image.Image) -> tuple[str, tuple[Detection, ...]]:
        with self._lock:
            if self._loaded is None:
                if self._prepare_weights is not None:
                    self._prepare_weights()
                self._loaded = _load_profile(self._manifest, self._localizer_manifest, self._weights_root)
            profile = self._loaded
            model, proposals = self._localizer.detect(image, imgsz=800, confidence=0.05)
            if model != profile.localizer:
                raise ModelUnavailable("The shelf profile requires its verified localization model.")
            return profile.version, _refine(image, proposals, profile.brands)
