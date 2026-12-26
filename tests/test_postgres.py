import os

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError

from app.inventory import MAX_COUNT, InventoryService, StockStatus
from app.storage import DEFAULT_SHELF_ID, InventoryStore, ScanConflict


def test_postgres_persists_reviewed_counts_with_restricted_role():
    connection = os.environ.get("SMART_RETAIL_TEST_POSTGRES")
    if not connection:
        pytest.skip("Requires the disposable PostgreSQL service in GitHub Actions.")
    url = make_url(connection)
    for _ in range(2):
        InventoryStore(url, initialize=True).close()

    owner = create_engine(url)
    try:
        with owner.begin() as db:
            db.execute(text("CREATE ROLE pilot_writer LOGIN PASSWORD 'synthetic-ci-password'"))
            db.execute(text("GRANT USAGE ON SCHEMA public TO pilot_writer"))
            db.execute(text("GRANT SELECT ON ALL TABLES IN SCHEMA public TO pilot_writer"))
            db.execute(text("GRANT INSERT ON scans, scan_counts TO pilot_writer"))
            db.execute(text("GRANT USAGE ON scans_sequence_seq TO pilot_writer"))
    finally:
        owner.dispose()

    writer = url.set(username="pilot_writer", password="synthetic-ci-password")
    runtime = create_engine(writer)
    try:
        with pytest.raises(DBAPIError), runtime.begin() as db:
            db.execute(text("DELETE FROM products"))
    finally:
        runtime.dispose()

    store = InventoryStore(writer)
    shelf = DEFAULT_SHELF_ID
    try:
        products = store.products_for(shelf)
        predicted = dict.fromkeys((product.id for product in products), 0)
        args = dict(scan_id="review-one", shelf_id=shelf, model_version="synthetic-ci",
                    predicted=predicted, approved={**predicted, "sprite": MAX_COUNT},
                    empty_shelf_confirmed=False)
        original = store.save_approved(**args)
        assert store.save_approved(**args) == original
        with pytest.raises(ScanConflict):
            store.save_approved(**{**args, "approved": {**predicted, "sprite": 2}})
        change = store.save_approved(**{**args, "scan_id": "review-two", "approved": {**predicted, "sprite": 2}})
    finally:
        store.close()

    restarted = InventoryStore(writer)
    try:
        snapshot, levels = InventoryService(restarted).overview(shelf)
        assert snapshot == change
        assert [row.scan_id for row in restarted.history(shelf)] == ["review-two", "review-one"]
        assert {row.product.id: row.status for row in levels}["sprite"] == StockStatus.LOW_STOCK
    finally:
        restarted.close()
