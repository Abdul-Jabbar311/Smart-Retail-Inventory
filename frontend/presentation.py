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
NUMBERED_LABEL_THRESHOLD = 12
Rectangle = tuple[int, int, int, int]


def _jpeg(image: Image.Image) -> bytes:
    with BytesIO() as output:
        image.save(output, format="JPEG", quality=88)
        return output.getvalue()


def _label_position(
    box: Rectangle, label_size: tuple[int, int], image_size: tuple[int, int],
    occupied: list[Rectangle],
) -> Rectangle | None:
    left, top, right, bottom = box
    label_width, label_height = label_size
    width, height = image_size
    if label_width >= width or label_height >= height:
        return None
    gap = 3
    candidates = (
        (left, top - label_height - gap), (right - label_width, top - label_height - gap),
        (left, bottom + gap), (right - label_width, bottom + gap),
        (left, top), (right - label_width, top), (right + gap, top), (left - label_width - gap, top),
    )
    for x, y in candidates:
        x = max(0, min(x, width - label_width - 1))
        y = max(0, min(y, height - label_height - 1))
        x1, y1 = x + label_width, y + label_height
        if all(x1 + gap < a or b + gap < x or y1 + gap < c or d + gap < y for a, c, b, d in occupied):
            return x, y, x1, y1
    return None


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
        numbered = len(prediction.detections) > NUMBERED_LABEL_THRESHOLD
        labels = []
        for index, detection in enumerate(prediction.detections, start=1):
            name, color = styles[detection.product_id]
            left, top, right, bottom = detection.box
            left, right = round(left * scale_x), round(right * scale_x)
            top, bottom = round(top * scale_y), round(bottom * scale_y)
            box = left, top, right, bottom
            draw.rectangle(box, outline=color, width=max(2, width // 340))
            title = str(index) if numbered else f"{name} {detection.confidence:.0%}"
            labels.append((box, title, color))
        occupied: list[Rectangle] = []
        for box, title, color in labels:
            label_size = round(draw.textlength(title, font=font)) + 10, font.size + 9
            position = _label_position(box, label_size, image.size, occupied)
            if position is not None:
                occupied.append(position)
                draw.rectangle(position, fill=color)
                draw.text((position[0] + 5, position[1] + 3), title, font=font, fill="white")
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
