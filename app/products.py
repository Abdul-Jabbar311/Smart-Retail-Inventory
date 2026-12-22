"""Stable product IDs shared by the detector and inventory."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Product:
    id: str
    name: str


PRODUCTS = (
    Product("coca_cola", "Coca-Cola"),
    Product("pepsi", "Pepsi"),
    Product("sprite", "Sprite"),
    Product("fanta", "Fanta"),
    Product("seven_up", "7UP"),
)
PRODUCT_BY_NAME = {product.name: product for product in PRODUCTS}
PRODUCT_IDS = frozenset(product.id for product in PRODUCTS)
