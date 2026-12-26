"""Prepare shelf photo previews and approved inventory CSV reports."""

import csv
from datetime import timezone
from io import BytesIO, StringIO

from PIL import Image, ImageDraw, ImageFont

from app.inference import Prediction, decode_image
from app.inventory import StockStatus, stock_status
from app.products import PRODUCTS
from app.storage import ShelfProduct, Snapshot

STATUS_LABELS = {
    StockStatus.UNKNOWN: "Awaiting scan",
    StockStatus.OUT_OF_STOCK: "Out of stock",
    StockStatus.LOW_STOCK: "Low stock",
    StockStatus.IN_STOCK: "In stock",
}
BOX_COLORS = ("#D3294E", "#2857CF", "#14684E", "#9B4300", "#6543B8")
PRODUCT_NAMES = {product.id: product.name for product in PRODUCTS}


def _jpeg(image: Image.Image) -> bytes:
    with BytesIO() as output:
        image.save(output, format="JPEG", quality=88)
        return output.getvalue()


def photo_previews(upload: bytes, prediction: Prediction) -> tuple[bytes, bytes]:
    """Draw detector coordinates on a smaller copy of the same oriented image."""
    styles = {product.id: (product.name, color) for product, color in zip(PRODUCTS, BOX_COLORS, strict=True)}
    with decode_image(upload) as image:
        image.thumbnail((1200, 1200))
        original = _jpeg(image)
        width, height = image.size
        original_width, original_height = prediction.image_size
        scale_x, scale_y = width / original_width, height / original_height
        draw = ImageDraw.Draw(image)
        font = ImageFont.load_default(size=max(12, min(23, width // 46)))
        for detection in prediction.detections:
            name, color = styles[detection.product_id]
            left, top, right, bottom = detection.box
            left, right = round(left * scale_x), round(right * scale_x)
            top, bottom = round(top * scale_y), round(bottom * scale_y)
            draw.rectangle((left, top, right, bottom), outline=color, width=max(2, width // 340))
            title = f"{name} {detection.confidence:.0%}"
            label_width = round(draw.textlength(title, font=font)) + 10
            label_height = font.size + 9
            label_left = max(0, min(left, width - label_width))
            label_top = max(0, min(top - label_height, height - label_height))
            draw.rectangle((label_left, label_top, label_left + label_width, label_top + label_height), fill=color)
            draw.text((label_left + 5, label_top + 3), title, font=font, fill="white")
        return original, _jpeg(image)


def scan_csv(snapshot: Snapshot, products: tuple[ShelfProduct, ...]) -> bytes:
    """Export one row per approved product with its original prediction."""
    assignments = {product.id: product for product in products}
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow((
        "scan_id", "shelf_id", "approved_at_utc", "model_version", "product_id", "product",
        "predicted_count", "approved_count", "stock_status",
    ))
    for count in snapshot.counts:
        product = assignments[count.product_id]
        writer.writerow((
            snapshot.scan_id, snapshot.shelf_id, snapshot.approved_at.astimezone(timezone.utc).isoformat(),
            snapshot.model_version, product.id, product.name, count.predicted, count.approved,
            stock_status(count.approved, product.threshold),
        ))
    return output.getvalue().encode("utf-8-sig")
