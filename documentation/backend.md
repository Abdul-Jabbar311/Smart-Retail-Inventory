# Day 4 inventory backend

The Python backend prepares a shelf photo for review and saves approved counts as a snapshot. The default database is `outputs/day4/inventory.db`. It has one demo shelf, five assigned products, and a reorder threshold of three units per product.

## Files and responsibilities

| File | What it does |
|---|---|
| [app/products.py](../app/products.py) | Keeps the five product IDs stable across model versions. |
| [app/inference.py](../app/inference.py) | Checks JPEG and PNG uploads, corrects orientation, and returns boxes and counts. |
| [app/inventory.py](../app/inventory.py) | Prepares a review, checks corrections and confirmation, and calculates stock status. |
| [app/storage.py](../app/storage.py) | Uses SQLAlchemy to create SQLite tables and save or retrieve approved snapshots. |
| [tests/test_inference.py](../tests/test_inference.py) and [tests/test_inventory.py](../tests/test_inventory.py) | Verify the backend with generated images, fake detections, and temporary databases. |

## Revision steps for the viva

1. **Validate the photo.** Pillow checks the actual JPEG or PNG bytes. It rejects corrupt and animated images, uploads over 10 MiB, and images over 16 million pixels. It corrects EXIF orientation and converts to RGB. The returned box coordinates refer to that oriented image. [Pillow image API](https://pillow.readthedocs.io/en/stable/reference/Image.html)
2. **Count detections.** The adapter checks the local checkpoint's SHA-256 and class list before loading YOLO. Each accepted box adds one visible unit. Counts include all five products, including zeros. [Active model manifest](../model/manifest.json)
3. **Review the counts.** `prepare_review()` returns a unique scan ID and predictions. Give `approve()` a whole, nonnegative count for each product and set `confirmed=True`. An all-zero review also requires `confirm_empty=True`. A cancelled review can be discarded. Saved rows contain counts and model metadata. The decoded upload is temporary.
4. **Save one snapshot.** SQLite uses one transaction to save the scan and its count rows. Sending the same approval twice returns the same saved record. A changed approval with that scan ID is rejected. If inserting any count fails, SQLite rolls the whole save back. [SQLAlchemy SQLite documentation](https://docs.sqlalchemy.org/en/20/dialects/sqlite.html)
5. **Read current stock.** A new snapshot of two units replaces the previous visible count of five. Both snapshots stay in history. At threshold three, zero is out of stock, one or two is low, and three or more is in stock. Before the first approval, the status is unknown.

## Replace the detector

The inventory service accepts an `InferenceService`. Choose an approved checkpoint with `YoloDetector(Path("model/manifest.json"))`. The manifest specifies the version, checksum, class names, and prediction settings. A replacement checkpoint may use a different order of the five class names if its manifest agrees. The adapter maps them to the same product IDs, so callers keep the same prediction format. A lock protects the shared model while it runs a prediction. [Ultralytics thread-safe inference](https://docs.ultralytics.com/guides/yolo-thread-safe-inference)

Additional permission-cleared dataset collection, retraining, and performance comparison are pending on Day 6. Freeze the chosen model and thresholds before opening the final test set.

## Local checks

Run the lightweight automated tests from the repository root.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
~~~

For real predictions, [requirements.txt](../requirements.txt) includes the pinned CPU runtime. This workspace already has those packages and SQLAlchemy in `outputs/day3/venv/`. A Python caller can use the following example with an isolated learning database and the existing validation photo.

~~~python
from pathlib import Path
from app.inventory import InventoryService
from app.storage import DEFAULT_SHELF_ID, InventoryStore

store = InventoryStore(Path("outputs/day4/learning.db"))
try:
    inventory = InventoryService(store)
    photo = Path("dataset/online-five-brand/images/val/wilfredor-sprite-and-coke.jpg")
    review = inventory.prepare_review(DEFAULT_SHELF_ID, photo.read_bytes())
    print(review.prediction.counts)
    corrected = review.prediction.counts
    corrected["sprite"] = 2
    saved = inventory.approve(review, corrected, confirmed=True)
    print(saved.counts)
    print(inventory.stock(DEFAULT_SHELF_ID))
finally:
    store.close()
~~~

## Verified results

- **Automated tests.** All 53 passed. The suite includes invalid uploads, JPEG orientation, checksum rejection, a prediction failure, cancellation, explicit empty-shelf approval, a `5 → 2` update, duplicate and concurrent approval, and a failed count insert that rolls back the scan.
- **Real model and database.** The v2 CPU checkpoint counted two Coca-Cola and one Sprite on the validation photo. The simulated review corrected Sprite to two. Replaying confirmation kept one record, and reopening SQLite preserved both counts. Results are in `outputs/day4/backend-smoke.json`. [Validation photo credit](https://commons.wikimedia.org/wiki/File:Soft_drink_shelf_2.jpg)
- **Model swap.** v1 returned two boxes and v2 returned three using the same service on the same photo. Both returned the same five product keys. This checks the interface on one photo. The final test remains reserved. [v1 manifest](../model/baseline-manifest.json) [v2 manifest](../model/manifest.json)
- **Pilot database.** The initial database has five products, five shelf assignments, and no saved scans. Verification records are in `outputs/day4/verification.db`.

## Viva questions

**Why keep predicted and corrected counts?** The prediction shows what the model did. The correction shows what the reviewer approved. Later we can measure the original model's errors.

**Why does five followed by two show two?** Each scan measures stock at a point in time. The newest approved scan supplies the current count, and earlier scans stay in history.

**How do we prevent duplicate updates?** SQLite accepts only one row per scan ID. Replaying an identical approval returns that saved row.

**What happens if the model fails?** The backend reports an error before it saves inventory. A genuinely empty shelf needs explicit human confirmation.

**How does Day 6 replace the model?** Use a verified checkpoint and manifest with the same five products. The detector adapter keeps the inventory inputs consistent.
