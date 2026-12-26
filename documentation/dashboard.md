# Day 5 inventory dashboard

The workspace has five pages. The sidebar switches between them, and the toolbar selects the monitored shelf.

| Page | Purpose |
|---|---|
| Dashboard | View approved visible units, monitored brands, stock alerts, and the most recent approval time. |
| Scan Shelf | Upload a shelf photo, compare the image previews, and review the five product counts. |
| Inventory | Search products and filter by stock status. Check each approved quantity and threshold. |
| Scan History | Browse approved scans and compare AI counts with the quantities a reviewer approved. |
| Reports | Choose an approved scan, preview its stock information, and download its CSV. |

## Run it locally

From the project root in the prepared Windows workspace, run this in PowerShell.

```powershell
.\outputs\day3\venv\Scripts\python.exe -m streamlit run frontend\streamlit_app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true
```

Open [http://127.0.0.1:8501](http://127.0.0.1:8501). Keep the terminal open while using the dashboard. The app uses `outputs/day4/inventory.db` by default. For a separate practice inventory, set `$env:SMART_RETAIL_DB = 'outputs/day5/practice.db'` in the PowerShell window before running the command. A path relative to the project root works.

## Walk through the workflow

1. Open **Dashboard**. A new database starts with five brands and shows **Awaiting scan** before any counts are approved.
2. Open **Scan Shelf** and upload a JPEG or PNG using the drop zone or **Upload**. The limit is 10 MiB and 16 million pixels.
3. Click **Analyze photo**. Compare the original and annotated photo, then open **Detected boxes** to read each brand and confidence. A flag marks detections below 60% for closer review. A previously approved validation example is `dataset/online-five-brand/images/val/wilfredor-sprite-and-coke.jpg`.
4. In **Verify quantities**, enter the number you can actually see for each brand. Click **Cancel review** to discard the draft or **Confirm inventory** to save it. If all five counts are zero, first check **I confirm no monitored products are visible**.
5. Return to **Dashboard** to check the approved quantities. With the demo threshold of 3, a count of 0 is out of stock, 1 or 2 is low, and 3 or more is in stock.
6. Open **Scan History**, select the approved scan, and click **Open report**. In **Reports**, click **Download CSV**. The five CSV rows contain the separate AI and approved counts for that scan. Refresh the browser and check that the history still shows one entry for the approval.

## Files and responsibilities

| File | Purpose |
|---|---|
| [frontend/streamlit_app.py](../frontend/streamlit_app.py) | Page routing, sidebar, shelf toolbar, and cached backend services. |
| [frontend/scan_page.py](../frontend/scan_page.py) | Upload, image previews, per-session review, and approval controls. |
| [frontend/inventory_pages.py](../frontend/inventory_pages.py) | Dashboard chart, stock filters, history, and CSV download. |
| [frontend/components.py](../frontend/components.py) | Shared page headers, status badges, empty states, and accessible tables. |
| [frontend/presentation.py](../frontend/presentation.py) | Pillow image previews and box labels, plus CSV formatting. |
| [frontend/dashboard.css](../frontend/dashboard.css) and [.streamlit/config.toml](../.streamlit/config.toml) | Layout, typography, colors, and Streamlit upload and theme settings. |
| [app/inference.py](../app/inference.py) | Explicit Pillow decoders for JPEG and PNG keep upload validation consistent after YOLO loads. |
| [app/inventory.py](../app/inventory.py) | Shared review and approval rules, stock statuses, and dashboard counts from a single approved snapshot. |
| [app/storage.py](../app/storage.py) | Existing SQLAlchemy transactions and SQLite history. |
| [model/manifest.json](../model/manifest.json) | Existing model settings and local checkpoint. A compatible approved checkpoint keeps the same five stable product IDs. Restart the app to load its replacement. |
| [tests/test_dashboard_presentation.py](../tests/test_dashboard_presentation.py) | Tests that boxes scale to the preview and that stock and CSV use the same approved scan. |

Streamlit keeps drafts in the browser session's server-side state. SQLite records approved snapshots. A unique scan ID makes a retried approval safe, and each snapshot replaces the displayed counts for that shelf. The pilot detector has limited validation recall, so check all five brands before approving a scan. [Day 3 validation results](training.md#follow-up-measurements)

The interface uses a locally served Inter variable font with a dark navy sidebar, emerald actions, and off-white and white surfaces. The font ships with the project under the SIL Open Font License. [Inter source and license](https://github.com/rsms/inter/tree/v4.1)

## Verified results

| Check | Observed result |
|---|---|
| Python tests and packages | 56 tests passed. `pip check` found no broken requirements. |
| Real validation JPEG | The approved local YOLO11n v2 model drew three boxes. After correcting Sprite from 1 to 2, the dashboard showed 4 visible units, 5 monitored brands, 2 low-stock brands, and 3 out-of-stock brands. |
| Upload and verification | Chrome accepted the JPEG and valid PNG, rejected a corrupt PNG, and discarded a canceled review. The blank PNG produced two Sprite detections. Correcting both to zero required an explicit empty-shelf confirmation. |
| History, refresh, and CSV | Two approvals produced exactly two database scans. Reloading and canceling added no records. All five exported rows agreed with the first approved snapshot in SQLite. SQLite integrity check reported `ok`. |
| Local and narrow layout | The normal app answered on port 8501. Chrome displayed the tested overview with no page overflow at 390 pixels. |

The Chrome run used a separate database. Browser screenshots, the downloaded CSV, and the database checks are available locally in `outputs/day5/browser-run-9/`.

### Interface verification

- Inspected all five pages in Chrome at 1440 px desktop and 390 px phone widths. The compact tables show all stock columns at 390 px, and the mobile approval and cancel labels fit.
- Chrome loaded Inter from the local app and verified keyboard activation of the mobile sidebar. Inventory search returned Sprite alone, and the out-of-stock filter returned Pepsi, Fanta, and 7UP after the approved validation photo.
- Repeated the real JPEG approval, corrupt image rejection, cancel action, empty-shelf confirmation, report download, and browser refresh. SQLite recorded two approvals and the five exported rows matched the selected scan.
- The local proof is in `outputs/day5/redesign-browser-2/` for the scan workflow, `outputs/day5/redesign-browser-5/` for the final desktop and mobile screenshots, and `outputs/day5/mobile-keyboard-final/` for the navigation check.
