# AI-Based Smart Retail Inventory Management Using Deep Learning and Computer Vision

Smart Retail Inventory is a university prototype for counting visible products in a shelf photo. The planned workflow lets a shopkeeper review detected products, correct counts, confirm a shelf scan, view low-stock alerts, and export a CSV.

## Prototype scope

- One store, one shelf per scan, and five target beverage brands. [Day 2 product scope](documentation/requirements.md#provisional-product-list)
- A YOLO detector for visible items and a Streamlit interface for review and inventory history.
- SQLite for local development, with PostgreSQL planned for durable hosted storage.

## Development setup

The project targets Python 3.11. In a prepared Windows workspace, `.venv` contains the isolated interpreter and its packages. From the project root, `.\.venv\Scripts\python.exe --version` reports the version without requiring PowerShell activation.

On Windows with Python 3.11 registered in the Python launcher and no existing `.venv`, `py -3.11 -m venv .venv` creates the environment. Runtime dependencies will be pinned after compatibility testing.

Day 1 setup is complete. The isolated development environment and the first push to `main` were verified. See the [eight-day roadmap](Reference/AGENTS.md) for the planned work and the [progress log](PROJECT_PROGRESS.md) for the baseline commit and verification details.

Day 2 prepared and verified an online-only dataset for Coca-Cola, Pepsi, Sprite, Fanta, and 7UP. It contains 56 training images, 7 real shelf validation images, and 8 real shelf test images. Photos and labels stay outside Git. The dataset covers a small prototype. [Dataset counts and sources](documentation/data-card.md#verified-online-only-split)

Day 3 trained a lightweight YOLO11n detector on the local CPU. The selected checkpoint is available locally and has preliminary results on seven validation photos. [Training commands and results](documentation/training.md#day-3-performance-follow-up)

Day 4 added local image inference, reviewed inventory counts, SQLite snapshots, and backend tests. [Backend setup, verification, and viva notes](documentation/backend.md)
