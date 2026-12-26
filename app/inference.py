"""Validate an upload and count detections from a replaceable model."""

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from io import BytesIO
import json
import math
from pathlib import Path
import re
from threading import Lock
from typing import Protocol

from PIL import Image, ImageOps, JpegImagePlugin, PngImagePlugin

from app.products import PRODUCTS, PRODUCT_BY_NAME, PRODUCT_IDS
from model.detector_config import ROOT, configure_cpu, digest, is_empty_box

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 16_000_000


class DetectionMode(StrEnum):
    STANDARD = "standard"
    CROWDED = "crowded"
    ENHANCED = "enhanced"
    AUTOMATIC = "automatic"
    PRESENTATION = "presentation"


MODE_MANIFESTS = {
    DetectionMode.STANDARD: ROOT / "model" / "manifest.json",
    DetectionMode.CROWDED: ROOT / "model" / "crowded-manifest.json",
    DetectionMode.ENHANCED: ROOT / "model" / "enhanced-manifest.json",
}


class InvalidImage(ValueError):
    """The upload is not a supported, readable photo."""


class InferenceError(RuntimeError):
    """The detector could not return a valid prediction."""


class ModelUnavailable(InferenceError):
    """The approved checkpoint or its settings could not be loaded."""


@dataclass(frozen=True)
class Detection:
    product_id: str
    confidence: float
    box: tuple[float, float, float, float]


@dataclass(frozen=True)
class Prediction:
    model_version: str
    image_size: tuple[int, int]
    detections: tuple[Detection, ...]
    mode: DetectionMode = DetectionMode.STANDARD

    @property
    def counts(self) -> dict[str, int]:
        counts = {product.id: 0 for product in PRODUCTS}
        for detection in self.detections:
            counts[detection.product_id] += 1
        return counts


class Detector(Protocol):
    def detect(self, image: Image.Image) -> tuple[str, tuple[Detection, ...]]:
        """Return the model version and boxes in original oriented pixel coordinates."""
        ...


def decode_image(upload: bytes) -> Image.Image:
    """Return an oriented RGB copy of a single JPEG or PNG image."""
    if not isinstance(upload, bytes) or not 0 < len(upload) <= MAX_UPLOAD_BYTES:
        raise InvalidImage("Upload a JPEG or PNG file of at most 10 MiB.")

    # Use Pillow's JPEG and PNG decoders directly. Loading Ultralytics replaces
    # Image.open with a fallback that tries to import a HEIF plugin on invalid data.
    if upload.startswith(b"\xff\xd8\xff"):
        decoder = JpegImagePlugin.JpegImageFile
    elif upload.startswith(b"\x89PNG\r\n\x1a\n"):
        decoder = PngImagePlugin.PngImageFile
    else:
        raise InvalidImage("Upload a complete, readable JPEG or PNG file.")

    try:
        with decoder(BytesIO(upload)) as probe:
            if probe.width * probe.height > MAX_IMAGE_PIXELS:
                raise InvalidImage("The image exceeds 16 million pixels.")
            if getattr(probe, "n_frames", 1) != 1:
                raise InvalidImage("Upload one still image.")
            probe.verify()

        with decoder(BytesIO(upload)) as decoded:
            with ImageOps.exif_transpose(decoded) as oriented:
                if oriented.has_transparency_data:
                    with oriented.convert("RGBA") as rgba:
                        result = Image.new("RGB", rgba.size, "white")
                        result.paste(rgba, mask=rgba.getchannel("A"))
                        return result
                return oriented.convert("RGB")
    except Image.DecompressionBombError as error:
        raise InvalidImage("The image exceeds the decoder's size limit.") from error
    except InvalidImage:
        raise
    except (OSError, SyntaxError, EOFError, ValueError, IndexError) as error:
        raise InvalidImage("Upload a complete, readable JPEG or PNG file.") from error


class InferenceService:
    def __init__(
        self, detector: Detector | None = None, *, crowded_detector: Detector | None = None,
        enhanced_detector: Detector | None = None, automatic_detector: Detector | None = None,
        presentation_detector: Detector | None = None,
    ):
        from app.automatic import AutomaticDetector
        from app.presentation_detector import PresentationDetector

        overrides = {
            DetectionMode.STANDARD: detector,
            DetectionMode.CROWDED: crowded_detector,
            DetectionMode.ENHANCED: enhanced_detector,
        }
        self._detectors = {
            mode: override if override is not None else YoloDetector(MODE_MANIFESTS[mode])
            for mode, override in overrides.items()
        }
        self._detectors[DetectionMode.AUTOMATIC] = automatic_detector if automatic_detector is not None else (
            AutomaticDetector(
                self._detectors[DetectionMode.STANDARD],
                self._detectors[DetectionMode.CROWDED],
                self._detectors[DetectionMode.ENHANCED],
            )
        )
        self._detectors[DetectionMode.PRESENTATION] = (
            presentation_detector if presentation_detector is not None else PresentationDetector(
                self._detectors[DetectionMode.ENHANCED], ROOT / "model" / "presentation-manifest.json",
                MODE_MANIFESTS[DetectionMode.ENHANCED], ROOT / "weights",
            )
        )

    def predict(self, upload: bytes, *, mode: DetectionMode = DetectionMode.STANDARD) -> Prediction:
        with decode_image(upload) as image:
            try:
                mode = DetectionMode(mode)
                version, boxes = self._detectors[mode].detect(image)
                detections = tuple(boxes)
                width, height = image.size
                if not isinstance(version, str) or not version.strip() or len(version) > 100:
                    raise ValueError("The detector did not return a valid model version.")
                for detection in detections:
                    left, top, right, bottom = detection.box
                    if (
                        detection.product_id not in PRODUCT_IDS
                        or not 0 <= detection.confidence <= 1
                        or not (0 <= left < right <= width and 0 <= top < bottom <= height)
                    ):
                        raise ValueError("The detector returned an invalid box.")
                return Prediction(version, image.size, detections, mode)
            except InferenceError:
                raise
            except Exception as error:
                raise InferenceError("The model could not process this image.") from error


@dataclass(frozen=True)
class _ModelSpec:
    version: str
    weights: Path
    classes: tuple[str, ...]
    cpu_threads: int
    options: dict[str, object]


def _read_spec(manifest: Path) -> _ModelSpec:
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
        if data["schema_version"] != 1 or data["task"] != "detect":
            raise ValueError("Unsupported detector manifest.")
        classes = tuple(data["classes"])
        if len(classes) != len(PRODUCTS) or set(classes) != set(PRODUCT_BY_NAME):
            raise ValueError("The checkpoint must cover the five inventory products.")
        version = data["model_id"]
        if not isinstance(version, str) or not re.fullmatch(r"[a-zA-Z0-9._-]{1,100}", version):
            raise ValueError("Invalid model ID.")

        checkpoint = data["checkpoint"]
        weights = (ROOT / checkpoint["path"]).resolve(strict=True)
        if not weights.is_relative_to(ROOT / "weights") or weights.suffix.lower() != ".pt" or not weights.is_file():
            raise ValueError("The checkpoint must be a local .pt file under weights.")
        if weights.stat().st_size != checkpoint["bytes"] or digest(weights) != checkpoint["sha256"]:
            raise ModelUnavailable("The local checkpoint does not match its verified checksum.")

        settings = data["inference"]
        threads = data["runtime"]["cpu_threads"]
        size, max_det = settings["imgsz"], settings["max_det"]
        if (
            data["runtime"]["device"] != "cpu"
            or any(type(value) is not int or value <= 0 for value in (threads, size, max_det))
            or size % 32
            or any(type(settings[key]) is not bool for key in ("rect", "agnostic_nms"))
            or any(type(settings[key]) not in (float, int) or not 0 <= settings[key] <= 1
                   for key in ("confidence", "nms_iou"))
        ):
            raise ValueError("Invalid CPU inference settings.")
        options = {
            "imgsz": size, "rect": settings["rect"], "conf": settings["confidence"],
            "iou": settings["nms_iou"], "agnostic_nms": settings["agnostic_nms"],
            "max_det": max_det, "device": "cpu", "verbose": False,
        }
        return _ModelSpec(version, weights, classes, threads, options)
    except (OSError, ValueError, TypeError, KeyError) as error:
        raise ModelUnavailable("The approved model file or manifest is unavailable or invalid.") from error


class YoloDetector:
    """Load and reuse a trusted local checkpoint. Serialize predictions on this instance."""

    def __init__(self, manifest: Path | None = None, *, prepare_weights: Callable[[], None] | None = None):
        self._manifest = manifest if manifest is not None else MODE_MANIFESTS[DetectionMode.STANDARD]
        self._prepare_weights = prepare_weights
        self._lock = Lock()
        self._loaded = None

    def _load(self):
        if self._prepare_weights is not None:
            self._prepare_weights()
        spec = _read_spec(self._manifest)
        try:
            configure_cpu(spec.cpu_threads)
            from ultralytics import YOLO

            model = YOLO(str(spec.weights), task="detect")
            class_names = tuple(model.names[index] for index in range(len(model.names)))
            if class_names != spec.classes or model.task != "detect":
                raise ValueError("Checkpoint classes do not match the manifest.")
            return spec, model
        except Exception as error:
            raise ModelUnavailable("The verified checkpoint could not load on the CPU.") from error

    def detect(
        self, image: Image.Image, *, imgsz: int | None = None, confidence: float | None = None,
    ) -> tuple[str, tuple[Detection, ...]]:
        with self._lock:
            if self._loaded is None:
                self._loaded = self._load()
            spec, model = self._loaded
            options = spec.options.copy()
            if imgsz is not None:
                options["imgsz"] = imgsz
            if confidence is not None:
                options["conf"] = confidence
            result, = model.predict(source=image, **options)
            detections = []
            for row, class_index, confidence in zip(
                result.boxes.xyxy.tolist(), result.boxes.cls.tolist(),
                result.boxes.conf.tolist(), strict=True,
            ):
                if not math.isfinite(class_index) or not 0 <= class_index < len(spec.classes):
                    raise ValueError("Invalid detector class index.")
                index = int(class_index)
                if index != class_index:
                    raise ValueError("Invalid detector class index.")
                if is_empty_box(row) and 0 <= confidence <= 1:
                    continue
                product = PRODUCT_BY_NAME[spec.classes[index]]
                detections.append(Detection(product.id, confidence, tuple(row)))
            return spec.version, tuple(detections)
