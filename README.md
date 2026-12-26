# AI-Based Smart Retail Inventory Management Using Deep Learning and Computer Vision

Smart Retail Inventory is a university prototype for counting visible products in a shelf photo. A shopkeeper can review detected products, correct counts, confirm a shelf scan, view low-stock alerts, and export a CSV.

## Prototype scope

- One store, one shelf per scan, and five target beverage brands. [Day 2 product scope](documentation/requirements.md#provisional-product-list)
- A YOLO detector for visible items and a Streamlit interface for review and inventory history.
- SQLite for local development and PostgreSQL for durable hosted storage in the supervised pilot.

## Development setup

The project targets Python 3.11. In a prepared Windows workspace, `.venv` contains the isolated interpreter and its packages. From the project root, `.\.venv\Scripts\python.exe --version` reports the version without requiring PowerShell activation.

On Windows with Python 3.11 registered in the Python launcher and no existing `.venv`, `py -3.11 -m venv .venv` creates the environment. The full application dependencies are pinned in [requirements.txt](requirements.txt).

## Run the local dashboard

From the project folder in the prepared Windows workspace, run the following command using the environment that already contains the CPU detector.

```powershell
.\outputs\day3\venv\Scripts\python.exe -m streamlit run frontend\streamlit_app.py --server.address 127.0.0.1 --server.port 8505 --server.headless true
```

Open [http://127.0.0.1:8505](http://127.0.0.1:8505) in your browser. Start with **Scan Shelf**, upload a JPEG or PNG, and correct any AI counts before confirming. **Dashboard** shows approved quantities and alerts, and **Inventory** lets you search and filter stock. Compare predictions and approved counts in **Scan History**, then download a CSV from **Reports**.

A fresh Python 3.11 environment can install the runtime with `python -m pip install -r requirements.txt`. Run the presentation detector with the two verified local files referenced by the [presentation manifest](model/presentation-manifest.json) and [IIMA localizer manifest](model/enhanced-manifest.json). SQLite creates a local database on first launch. See the [dashboard guide](documentation/dashboard.md) for a manual check and the file guide.

The [Day 6 model comparison](documentation/balanced-evaluation.md) records five-brand label coverage, the licensed shelf sources, and performance on the original and crowded development photos.

The [data-focused follow-up](documentation/data-focused-evaluation.md) compares a reviewed expansion of those training scenes and a two-stage bottle-and-brand prototype on the same development photos.

The [Roboflow bottle expansion](documentation/roboflow-bottles-evaluation.md) records how polygon labels were converted to detection boxes and how the extra cooler scenes were screened for training.

Scan Shelf uses IIMA YOLO11s to find products and DINOv2 to check uncertain brands. Review the AI count for each of the five brands before confirming a scan. The complete ten-photo evaluation, including weak results and model timings, is available in the prepared workspace under `outputs/day6/unified-study/fresh-results/`. [Detector evidence and limitations](documentation/automatic-shelf-evaluation.md)

The [presentation model report](documentation/presentation-model-selection.md) contains the model comparisons, fresh test results, limitations, and a live demonstration walkthrough.

The [low-resolution shelf diagnostic](documentation/low-resolution-shelf-diagnostic.md) records the exact-photo comparison and the limits of dense-shelf counting.

The [final packaging follow-up](documentation/packaging-follow-up.md) documents the latest detector comparison and supervised deployment readiness.

## Hosted pilot

The supervised pilot runs on Streamlit Community Cloud with Neon Free PostgreSQL. Open the app and sign in with an approved Google reviewer account. Human review is required before saving counts. [Open the live pilot](https://smart-retail-inventory-pilot.streamlit.app/) [Deployment and verification](documentation/deployment.md#verified-live-pilot)

The cloud pilot uses a release-cleared YOLO11n checkpoint. The original YOLO11s and DINOv2 hybrid remains the local model. YOLO11n runs faster and had lower counting accuracy in our comparison. [Measured comparison](documentation/cloud-pilot.md#measured-comparison) [Original model licensing review](documentation/model-licensing.md)

The approved cloud checkpoint is available as a [versioned release asset](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/releases/tag/day7-cloud-model-v1).

## License

The original project source is licensed under GNU AGPL v3. Third-party materials retain their own terms. [License text](LICENSE) [Third-party credits and model provenance](documentation/model-licensing.md)

## Development progress

Day 1 setup is complete. The isolated development environment and the first push to `main` were verified. See the [eight-day roadmap](Reference/AGENTS.md) for the planned work and the [progress log](PROJECT_PROGRESS.md) for the baseline commit and verification details.

Day 2 prepared and verified an online-only dataset for Coca-Cola, Pepsi, Sprite, Fanta, and 7UP. It contains 56 training images, 7 real shelf validation images, and 8 real shelf test images. Photos and labels stay outside Git. The dataset covers a small prototype. [Dataset counts and sources](documentation/data-card.md#verified-online-only-split)

Day 3 trained a lightweight YOLO11n detector on the local CPU. The selected checkpoint is available locally and has preliminary results on seven validation photos. [Training commands and results](documentation/training.md#day-3-performance-follow-up)

Day 4 added local image inference, reviewed inventory counts, SQLite snapshots, and backend tests. [Backend setup, verification, and viva notes](documentation/backend.md)

Day 5 added the five-page Streamlit workspace for stock, photo review, inventory search, scan history, and CSV exports. [Dashboard setup and walkthrough](documentation/dashboard.md)
