# Smart Retail Inventory

[![Open the live demo](https://img.shields.io/badge/Live%20Demo-Open%20the%20pilot-047857?style=for-the-badge)](https://smart-retail-inventory-pilot.streamlit.app/)

[![Project checks](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/actions/workflows/checks.yml) [![Python 3.11](https://img.shields.io/badge/Python-3.11-245787)](https://www.python.org/downloads/) [![GNU AGPL v3](https://img.shields.io/badge/License-AGPL%20v3-374151)](LICENSE)

Turn a supermarket shelf photo into a reviewable stock count. Smart Retail Inventory detects visible units of **Coca-Cola, Pepsi, Sprite, Fanta, and 7UP**, then gives a reviewer the final say before the counts become part of inventory. It is a supervised university pilot built around one store and one shelf per scan.

**Live access requires an approved Google account.** The sign-in page is public. The app opens inventory and uploads after it verifies your identity and finds your email on the reviewer's allowlist. Ask the repository owner for access if you are evaluating the project. [Live demo](https://smart-retail-inventory-pilot.streamlit.app/) · [Verified deployment](documentation/deployment.md#verified-live-pilot)

## What you can do

- **Scan a shelf.** Upload a JPEG or PNG and compare the original photo with labeled detection boxes and confidence scores.
- **Review AI counts.** Correct any of the five counts before approving a scan. An empty shelf requires its own confirmation.
- **Monitor stock.** See the latest approved quantities, low-stock and out-of-stock alerts, and the last update time.
- **Trace changes.** Open scan history and export a CSV with the original AI counts, approved counts, stock statuses, and model version. A repeated confirmation keeps one scan record.

## Screenshots

Actual app screens from the browser rehearsal with approved demo data.

![Dashboard with approved stock totals, a chart, and stock alerts](documentation/screenshots/dashboard.png)

<details>
<summary>View the Reports screen</summary>

![Report with separate AI and approved quantities, stock badges, and the Download CSV button](documentation/screenshots/reports.png)

</details>

## Architecture

```mermaid
flowchart LR
    Google[Google sign-in] -->|Verified reviewer| UI[Streamlit dashboard]
    Photo[Shelf photo] --> UI
    UI -->|Validated image| Model[CPU object detection]
    Release[Versioned GitHub Release] -->|Checksum-verified weight| Model
    Model -->|Boxes and AI counts| Review[Reviewer confirms quantities]
    Review --> Inventory[Python inventory service]
    Inventory -->|SQLAlchemy| Cloud[(Neon PostgreSQL online)]
    Inventory -->|SQLAlchemy| Local[(SQLite for local development)]
    Inventory -->|Approved counts| UI
```

The release download is part of the hosted path. Each approved scan is saved as a snapshot. The latest snapshot drives the dashboard, and earlier scans stay in history.

| Technology | Role |
| --- | --- |
| Python 3.11 and Streamlit | Run the application and its browser interface. |
| Ultralytics YOLO and PyTorch | Detect and count products on CPU. DINOv2 adds brand classification in the local hybrid. |
| Pillow and Altair | Validate and annotate photos, and display approved stock charts. |
| SQLAlchemy, SQLite, and Neon PostgreSQL | Use the same inventory logic with a local file or a persistent hosted database. |
| GitHub Actions, Streamlit Community Cloud, and Google OAuth | Test changes, run the public web service, and grant access to approved reviewers. |

## Install and run locally

Install Git and Python 3.11. Run these commands in Windows PowerShell.

```powershell
git clone https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory.git
cd Smart-Retail-Inventory
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run frontend/streamlit_app.py --server.address 127.0.0.1 --server.port 8505
```

Open [http://127.0.0.1:8505](http://127.0.0.1:8505). The app creates its SQLite database on first use. Local image detection requires trusted copies of the two project checkpoints at the paths defined by the [YOLO11s manifest](model/enhanced-manifest.json) and [DINOv2 manifest](model/presentation-manifest.json). The app checks their hashes before loading. Use the live pilot to try detection through the public checkpoint. [Local dashboard guide](documentation/dashboard.md)

Run the automated tests from the project root.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

GitHub Actions also tests the Linux CPU startup and PostgreSQL persistence.

## Deploy the hosted pilot

1. **Database.** Create a dedicated Neon PostgreSQL database, seed the schema with an administrator connection, and give the app a restricted runtime login. Use certificate and hostname verification.
2. **Authentication.** Create a Google OAuth web client. Set its callback to `https://<your-app>.streamlit.app/oauth2callback` and approve each reviewer in the application allowlist and Google test audience.
3. **Hosting.** In Streamlit Community Cloud select this GitHub repository, branch `main`, file `frontend/streamlit_app.py`, and Python 3.11. Add the database connection, OAuth credentials, cookie secret, reviewer allowlist, and release settings in Streamlit Secrets.
4. **Model.** Use the `day7-cloud-model-v1` GitHub Release. The app checks the checkpoint’s byte count and SHA-256 against its manifest before loading it.
5. **Updates.** Push a branch, open a pull request, and merge to `main` after approval and passing checks. Streamlit picks up changes on its configured branch. Check sign-in and one approved scan after an app or model update.

[Deployment steps, settings, and checks](documentation/deployment.md) · [Verified public model release](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/releases/tag/day7-cloud-model-v1)

## Model choice and limitations

The cloud app runs a **YOLO11n** detector fine-tuned on training images with verified CC BY 4.0 source terms. The released checkpoint is about 5.5 MB and runs on CPU. The **YOLO11s + DINOv2** hybrid performed better in the comparison and remains available locally. Some of its training inputs have restrictions or unresolved redistribution terms, so the existing hybrid checkpoints stayed local. [Training provenance and evaluation](documentation/cloud-pilot.md) · [Licensing review](documentation/model-licensing.md)

Both models were compared on the same **18 shelf photos and 139 labeled visible products**. Timing is median warm inference on the same local CPU.

| Model | Matched products | Precision | Recall | Count MAE | CPU time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cloud YOLO11n | 53 / 139 | 38.7% | 38.1% | 1.400 | 63 ms |
| Local YOLO11s + DINOv2 | 64 / 139 | 62.7% | 46.0% | 1.189 | 452 ms |

Count MAE is the average absolute difference between the predicted and labeled quantity per photo and brand. The detector can miss visible units or confuse brands, especially with small labels, crowded shelves, glare, and unusual packaging. A photo covers the visible shelf face. Backroom and hidden stock are outside this pilot. **Check every count before approving it.** [Measured comparison](documentation/cloud-pilot.md#measured-comparison)

## Project references

[University implementation notebook](submission/Smart_Retail_Inventory.ipynb) includes the core implementation, saved training and evaluation results, and a standalone public-model and inventory workflow.

[Technical pipeline](PROJECT_PIPELINE.md) · [Progress and evidence](PROJECT_PROGRESS.md) · [Dataset sources and labels](documentation/data-card.md) · [Eight-day roadmap](Reference/AGENTS.md)

The original project source is licensed under GNU AGPL v3. Third-party models and material retain their own terms. [License](LICENSE) · [Third-party credits](documentation/model-licensing.md)
