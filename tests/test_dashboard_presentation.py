import csv
from io import BytesIO, StringIO

from PIL import Image

from app.inference import Detection, Prediction
from app.inventory import InventoryService
from app.storage import DEFAULT_SHELF_ID, InventoryStore
from frontend.presentation import photo_previews, scan_csv


def test_previews_resize_the_same_photo_and_draw_scaled_boxes():
    upload = BytesIO()
    with Image.new("RGB", (1600, 800), "white") as image:
        image.save(upload, "PNG")
    prediction = Prediction("test-model", (1600, 800), (Detection("sprite", 0.75, (400, 320, 800, 640)),))

    original, annotated = photo_previews(upload.getvalue(), prediction)

    with Image.open(BytesIO(original)) as photo, Image.open(BytesIO(annotated)) as overlay:
        assert photo.size == overlay.size == (1200, 600)
        assert photo.getpixel((300, 310))[0] > 240
        red, green, blue = overlay.getpixel((300, 310))
        assert green > red + 20 and green > blue + 20
        assert photo.getpixel((850, 480)) == overlay.getpixel((850, 480))


def test_overview_and_csv_use_approved_counts_from_one_snapshot(tmp_path):
    store = InventoryStore(tmp_path / "inventory.db")
    try:
        service = InventoryService(store)
        shelf = DEFAULT_SHELF_ID
        products = store.products_for(shelf)
        predicted = dict.fromkeys((product.id for product in products), 0)
        predicted["sprite"] = 1
        approved = {**predicted, "sprite": 2, "coca_cola": 4}
        assert service.overview(shelf)[0] is None
        store.save_approved(scan_id="prior", shelf_id=shelf, model_version="test-model",
                            predicted=predicted, approved=predicted, empty_shelf_confirmed=False)
        saved = store.save_approved(scan_id="reviewed", shelf_id=shelf, model_version="test-model",
                                    predicted=predicted, approved=approved, empty_shelf_confirmed=False)

        snapshot, levels = service.overview(shelf)
        report = scan_csv(snapshot, products).decode("utf-8-sig")
        rows = {row["product_id"]: row for row in csv.DictReader(StringIO(report))}

        assert snapshot == saved
        assert {level.product.id: level.approved_count for level in levels} == approved
        assert set(rows) == set(predicted)
        assert {row["scan_id"] for row in rows.values()} == {saved.scan_id}
        assert {row["approved_at_utc"] for row in rows.values()} == {saved.approved_at.isoformat()}
        assert rows["sprite"]["predicted_count"] == "1"
        assert rows["sprite"]["approved_count"] == "2"
        assert rows["sprite"]["stock_status"] == "low_stock"
        assert rows["coca_cola"]["stock_status"] == "in_stock"
        assert rows["pepsi"]["stock_status"] == "out_of_stock"
    finally:
        store.close()
