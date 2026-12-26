"""Review detections before saving counts, then calculate stock status."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from uuid import uuid4

from app.inference import DetectionMode, InferenceService, Prediction
from app.storage import InventoryStore, ShelfProduct, Snapshot

MAX_COUNT = 2**63 - 1  # Shared limit for SQLite INTEGER and PostgreSQL BIGINT.


class ReviewRequired(ValueError):
    """The reviewer has not confirmed the scan or its empty counts."""


class InvalidCounts(ValueError):
    """The corrected counts do not match the required shelf products."""


class StockStatus(StrEnum):
    UNKNOWN = "unknown"
    OUT_OF_STOCK = "out_of_stock"
    LOW_STOCK = "low_stock"
    IN_STOCK = "in_stock"


@dataclass(frozen=True)
class ScanReview:
    scan_id: str
    shelf_id: str
    products: tuple[ShelfProduct, ...]
    prediction: Prediction


@dataclass(frozen=True)
class StockLevel:
    product: ShelfProduct
    approved_count: int | None
    status: StockStatus


def stock_status(approved_count: int | None, threshold: int) -> StockStatus:
    if approved_count is None:
        return StockStatus.UNKNOWN
    if approved_count == 0:
        return StockStatus.OUT_OF_STOCK
    if approved_count < threshold:
        return StockStatus.LOW_STOCK
    return StockStatus.IN_STOCK


class InventoryService:
    def __init__(self, store: InventoryStore, inference: InferenceService | None = None):
        self._store = store
        self._inference = inference if inference is not None else InferenceService()

    def prepare_review(
        self, shelf_id: str, upload: bytes, *, mode: DetectionMode = DetectionMode.STANDARD,
    ) -> ScanReview:
        products = self._store.products_for(shelf_id)
        prediction = self._inference.predict(upload, mode=mode)
        return ScanReview(uuid4().hex, shelf_id, products, prediction)

    def approve(
        self, review: ScanReview, corrected_counts: Mapping[str, int],
        *, confirmed: bool, confirm_empty: bool = False,
    ) -> Snapshot:
        if confirmed is not True or not isinstance(review, ScanReview):
            raise ReviewRequired("Review and confirm the shelf before saving.")
        ids = {product.id for product in review.products}
        if not ids or not isinstance(corrected_counts, Mapping) or set(corrected_counts) != ids:
            raise InvalidCounts("Enter a count for every assigned product.")
        approved = dict(corrected_counts)
        if any(type(count) is not int or not 0 <= count <= MAX_COUNT for count in approved.values()):
            raise InvalidCounts("Counts must be nonnegative whole numbers within the database range.")

        empty_shelf = not any(approved.values())
        if empty_shelf and confirm_empty is not True:
            raise ReviewRequired("Confirm that none of the assigned products are visible.")
        detected = review.prediction.counts
        predicted = {product_id: detected[product_id] for product_id in ids}

        return self._store.save_approved(
            scan_id=review.scan_id, shelf_id=review.shelf_id, model_version=review.prediction.model_version,
            predicted=predicted, approved=approved, empty_shelf_confirmed=empty_shelf,
        )

    def stock(self, shelf_id: str) -> tuple[StockLevel, ...]:
        return self.overview(shelf_id)[1]

    def overview(self, shelf_id: str) -> tuple[Snapshot | None, tuple[StockLevel, ...]]:
        """Use one approved scan for both the dashboard timestamp and quantities."""
        products = self._store.products_for(shelf_id)
        latest = self._store.latest(shelf_id)
        counts = {row.product_id: row.approved for row in latest.counts} if latest else {}
        levels = []
        for product in products:
            approved_count = counts.get(product.id)
            levels.append(StockLevel(product, approved_count, stock_status(approved_count, product.threshold)))
        return latest, tuple(levels)
