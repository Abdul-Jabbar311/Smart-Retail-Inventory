# AI-Based Smart Retail Inventory Management Using Deep Learning and Computer Vision

Smart Retail Inventory is a university prototype for counting visible products in a shelf photo. The planned workflow lets a shopkeeper review detected products, correct counts, confirm a shelf scan, view low-stock alerts, and export a CSV.

## Prototype scope

- One store, one shelf per scan, and a provisional target of 5–10 packaged products. Six products are shortlisted for the demo. [Product shortlist](documentation/requirements.md#provisional-product-list)
- A YOLO detector for visible items and a Streamlit interface for review and inventory history.
- SQLite for local development, with PostgreSQL planned for durable hosted storage.

## Development setup

The project targets Python 3.11. In a prepared Windows workspace, `.venv` contains the isolated interpreter and its packages. From the project root, `.\.venv\Scripts\python.exe --version` reports the version without requiring PowerShell activation.

On Windows with Python 3.11 registered in the Python launcher and no existing `.venv`, `py -3.11 -m venv .venv` creates the environment. Runtime dependencies will be pinned after compatibility testing.

Day 1 setup is complete. The isolated development environment and the first push to `main` were verified. See the [eight-day roadmap](Reference/AGENTS.md) for the planned work and the [progress log](PROJECT_PROGRESS.md) for the baseline commit and verification details.

Day 2 added dataset validation and automated checks. The candidate dataset audit found gaps in shelf coverage and capture-group separation. A validated shelf split is still needed. [Dataset audit](documentation/data-card.md)
