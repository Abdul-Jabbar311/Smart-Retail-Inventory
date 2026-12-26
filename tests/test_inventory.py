from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from sqlite3 import connect
from threading import Barrier

from PIL import Image
import pytest

from app.inference import Detection, DetectionMode, InferenceError, InferenceService, InvalidImage
from app.inventory import InvalidCounts, InventoryService, ReviewRequired, StockStatus, stock_status
from app.products import PRODUCTS
from app.storage import DEFAULT_SHELF_ID, InventoryStorageError, InventoryStore, ScanConflict, UnknownShelf

SHELF = DEFAULT_SHELF_ID


class Detector:
    def __init__(self, count=0, version="test-detector-v1"):
        self.count = count
        self.version = version

    def detect(self, _image):
        return self.version, tuple(Detection("coca_cola", 0.9, (0, 0, 4, 4)) for _ in range(self.count))


def counts(**changed):
    result = {product.id: 0 for product in PRODUCTS}
    result.update(changed)
    return result


@pytest.fixture
def photo():
    buffer = BytesIO()
    with Image.new("RGB", (8, 8), "red") as image:
        image.save(buffer, "PNG")
    return buffer.getvalue()


@pytest.fixture
def database(tmp_path):
    path = tmp_path / "test-inventory.db"
    store = InventoryStore(path)
    try:
        yield path, store
    finally:
        store.close()


def levels(service):
    return {item.product.id: (item.approved_count, item.status) for item in service.stock(SHELF)}


def test_review_snapshot_history_and_idempotent_retry(database, photo):
    path, store = database
    service = InventoryService(store, InferenceService(Detector(2)))
    assert [shelf.id for shelf in store.shelves()] == [SHELF]
    assert len(store.products_for(SHELF)) == 5
    assert set(levels(service).values()) == {(None, StockStatus.UNKNOWN)}

    first_review = service.prepare_review(SHELF, photo)
    assert first_review.prediction.counts["coca_cola"] == 2
    assert not store.history(SHELF)
    first = service.approve(first_review, counts(coca_cola=5), confirmed=True)
    assert levels(service)["coca_cola"] == (5, StockStatus.IN_STOCK)

    # Use a replacement detector to show each snapshot keeps its own model version.
    other = InventoryService(store, InferenceService(Detector(1, "test-detector-v2")))
    second_review = other.prepare_review(SHELF, photo)
    second = other.approve(second_review, counts(coca_cola=2, pepsi=3), confirmed=True)

    assert levels(other)["coca_cola"] == (2, StockStatus.LOW_STOCK)
    assert levels(other)["pepsi"] == (3, StockStatus.IN_STOCK)
    assert levels(other)["sprite"] == (0, StockStatus.OUT_OF_STOCK)
    assert store.history(SHELF) == (second, first)
    assert (first.model_version, second.model_version) == ("test-detector-v1", "test-detector-v2")
    first_coke = next(row for row in first.counts if row.product_id == "coca_cola")
    assert (first_coke.predicted, first_coke.approved) == (2, 5)

    assert service.approve(first_review, counts(coca_cola=5), confirmed=True) == first
    assert store.latest(SHELF) == second
    with pytest.raises(ScanConflict):
        other.approve(second_review, counts(coca_cola=4), confirmed=True)
    assert store.history(SHELF) == (second, first)

    restarted = InventoryStore(path)
    try:
        assert restarted.history(SHELF) == (second, first)
    finally:
        restarted.close()


def test_selectable_modes_preserve_model_version_per_approved_scan(database, photo):
    path, store = database
    service = InventoryService(store, InferenceService(
        Detector(2, "standard-v1"), crowded_detector=Detector(1, "crowded-v1"),
        enhanced_detector=Detector(4, "enhanced-v1"),
    ))
    standard = service.prepare_review(SHELF, photo)
    crowded = service.prepare_review(SHELF, photo, mode=DetectionMode.CROWDED)
    enhanced = service.prepare_review(SHELF, photo, mode=DetectionMode.ENHANCED)
    assert standard.prediction.mode == DetectionMode.STANDARD
    assert crowded.prediction.mode == DetectionMode.CROWDED
    assert enhanced.prediction.mode == DetectionMode.ENHANCED
    assert [review.prediction.counts["coca_cola"] for review in (standard, crowded, enhanced)] == [2, 1, 4]
    with pytest.raises(ReviewRequired, match="Review and confirm"):
        service.approve(enhanced, counts(coca_cola=4), confirmed=False)
    assert not store.history(SHELF)

    first = service.approve(standard, counts(coca_cola=3), confirmed=True)
    second = service.approve(crowded, counts(coca_cola=5), confirmed=True)
    third = service.approve(enhanced, counts(coca_cola=6), confirmed=True)
    assert service.approve(standard, counts(coca_cola=3), confirmed=True) == first
    with connect(path) as connection:
        model_versions = connection.execute("SELECT model_version FROM scans ORDER BY sequence").fetchall()
    assert model_versions == [("standard-v1",), ("crowded-v1",), ("enhanced-v1",)]
    assert store.history(SHELF) == (third, second, first)
    assert levels(service)["coca_cola"] == (6, StockStatus.IN_STOCK)


def test_explicit_confirmation_is_needed_for_any_scan_and_for_empty_shelves(database, photo):
    _, store = database
    service = InventoryService(store, InferenceService(Detector()))
    draft = service.prepare_review(SHELF, photo)

    with pytest.raises(ReviewRequired, match="Review and confirm"):
        service.approve(draft, counts(coca_cola=5), confirmed=False)
    with pytest.raises(ReviewRequired, match="none"):
        service.approve(draft, counts(), confirmed=True)

    assert set(levels(service).values()) == {(None, StockStatus.UNKNOWN)}
    assert not store.history(SHELF)

    saved = service.approve(draft, counts(), confirmed=True, confirm_empty=True)
    assert saved.empty_shelf_confirmed
    assert set(levels(service).values()) == {(0, StockStatus.OUT_OF_STOCK)}


@pytest.mark.parametrize("bad_counts", [
    {"coca_cola": 1}, counts(coca_cola=-1), counts(coca_cola=1.5),
    counts(coca_cola=True), counts(coca_cola="2"), counts(coca_cola=2**63),
    counts(unexpected=1),
])
def test_invalid_corrections_never_write(database, photo, bad_counts):
    _, store = database
    service = InventoryService(store, InferenceService(Detector()))
    draft = service.prepare_review(SHELF, photo)

    with pytest.raises(InvalidCounts):
        service.approve(draft, bad_counts, confirmed=True)
    assert not store.history(SHELF)


def test_cancel_invalid_upload_and_prediction_failure_leave_last_snapshot(database, photo):
    _, store = database
    service = InventoryService(store, InferenceService(Detector(1)))
    saved = service.approve(service.prepare_review(SHELF, photo), counts(coca_cola=5), confirmed=True)

    cancelled = service.prepare_review(SHELF, photo)
    with pytest.raises(ReviewRequired):
        service.approve(cancelled, counts(coca_cola=2), confirmed=False)
    with pytest.raises(InvalidImage):
        service.prepare_review(SHELF, b"not an image")
    with pytest.raises(UnknownShelf):
        service.prepare_review("missing-shelf", photo)

    class FailingDetector:
        def detect(self, image):
            raise RuntimeError("synthetic inference failure")

    failed = InventoryService(store, InferenceService(FailingDetector()))
    with pytest.raises(InferenceError):
        failed.prepare_review(SHELF, photo)
    assert store.history(SHELF) == (saved,)


def test_count_failure_rolls_back_scan_header_and_partial_rows(database, photo):
    path, store = database
    service = InventoryService(store, InferenceService(Detector(1)))
    first = service.approve(service.prepare_review(SHELF, photo), counts(coca_cola=5), confirmed=True)
    draft = service.prepare_review(SHELF, photo)

    # Fail after earlier count rows have been attempted in the same transaction.
    with connect(path) as database_connection:
        database_connection.executescript(
            "CREATE TRIGGER test_count_failure BEFORE INSERT ON scan_counts "
            "WHEN NEW.product_id = 'sprite' AND NEW.approved = 9 "
            "BEGIN SELECT RAISE(ABORT, 'test inventory write failure'); END;"
        )
    with pytest.raises(InventoryStorageError):
        service.approve(draft, counts(coca_cola=2, sprite=9), confirmed=True)

    assert store.history(SHELF) == (first,)
    with connect(path) as database_connection:
        assert database_connection.execute("SELECT count(*) FROM scans").fetchone() == (1,)
        assert database_connection.execute("SELECT count(*) FROM scan_counts").fetchone() == (5,)

    saved = service.approve(draft, counts(coca_cola=2, sprite=3), confirmed=True)
    assert store.history(SHELF) == (saved, first)


def test_concurrent_approval_creates_one_scan(database, photo):
    _, store = database
    service = InventoryService(store, InferenceService(Detector(1)))
    draft = service.prepare_review(SHELF, photo)
    start = Barrier(2, timeout=10)

    def approve_once(_):
        start.wait()
        return service.approve(draft, counts(coca_cola=2), confirmed=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first, retry = pool.map(approve_once, range(2))
    assert first == retry
    assert store.history(SHELF) == (first,)


@pytest.mark.parametrize(("count", "status"), [
    (None, StockStatus.UNKNOWN),
    (0, StockStatus.OUT_OF_STOCK),
    (1, StockStatus.LOW_STOCK),
    (2, StockStatus.LOW_STOCK),
    (3, StockStatus.IN_STOCK),
    (4, StockStatus.IN_STOCK),
])
def test_stock_threshold_boundaries(count, status):
    assert stock_status(count, 3) == status
