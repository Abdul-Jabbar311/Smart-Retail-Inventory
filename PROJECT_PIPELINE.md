# Smart Retail Inventory Project Pipeline

**Completed.** Day 1 established the isolated Python 3.11 workspace, starter folders, and verified GitHub baseline. Day 2 added dataset validation, dependency checks, source audits, and a verified online-only dataset of five beverage brands. Day 3 trained and validated the pilot detector. Day 4 built and verified the local inventory backend. Day 5 delivered and verified the local retail workspace.

**Planned.** Final model evaluation and live deployment are planned. The shelf example uses illustrative counts.

Use this guide to understand the design. The [official roadmap](Reference/AGENTS.md) defines the approved scope and checkpoints. The [progress log](PROJECT_PROGRESS.md) tracks development status and verification evidence.

## 1. Project Introduction

- **Problem.** A shopkeeper has to count products on shelves by hand. Counts can become outdated between checks, and counting the same shelf repeatedly takes time.
- **Purpose.** Turn a shelf photo into a reviewed count of visible products and show which products need attention.
- **Objectives.** Detect and count Coca-Cola, Pepsi, Sprite, Fanta, and 7UP, let a person correct the counts, and store approved scans. Show stock status, scan history, and a downloadable report. [Product scope](documentation/requirements.md#provisional-product-list)
- **Real-world use case.** A shopkeeper photographs a shelf before restocking. The dashboard shows that only two juice bottles are visible, so the shopkeeper can check the shelf and decide what to replenish.

The prototype covers one store and one shelf per scan. A shelf photo captures visible units.

## 2. Complete Project Workflow

The shopkeeper selects a shelf and uploads a JPEG or PNG. The app checks the file and runs the detector. Each accepted detection has a product class, a box, and a confidence score. The app counts boxes by class and shows the result for review.

The shopkeeper corrects any missed or duplicate items and approves the counts. The newest approved scan becomes the current shelf snapshot, while earlier scans stay in history. The dashboard and CSV use the approved snapshot. A failed upload, failed prediction, or cancelled review leaves the previous snapshot in place.

```mermaid
flowchart TD
    Start["Select a shelf and upload a photo"] --> Valid{"Image valid?"}
    Valid -->|No| Error["Show an error and keep the previous snapshot"]
    Valid -->|Yes| Detect["Decode and orient image, then run YOLO"]
    Detect --> Result{"Prediction succeeded?"}
    Result -->|No| Error
    Result -->|Yes| Review["Review boxes and predicted counts"]
    Review --> Correct["Correct counts and confirm an empty shelf if applicable"]
    Correct --> Approve{"Approve the scan?"}
    Approve -->|Cancel| Cancelled["Keep the previous snapshot"]
    Approve -->|Confirm| Save["Save counts and scan history in one transaction"]
    Save --> Saved{"Save succeeded?"}
    Saved -->|No| Error
    Saved -->|Yes| Snapshot["Read the latest approved shelf snapshot"]
    Snapshot --> Dashboard["Dashboard, low-stock alerts, and history"]
    Snapshot --> Report["CSV report"]
```

## 3. Technology Stack

| Technology | What it does | Why we chose it and how we plan to use it |
|---|---|---|
| Python 3.11, `venv`, and `pip` | Run Python code and manage packages in an isolated environment. | Use one Python version for development and deployment. Install tested package versions into the project environment. |
| Windows PowerShell and Cursor | Provide the local terminal and editor. | Run project commands from the verified workspace and point the editor at its Python environment. |
| Ultralytics YOLO | Detects objects and draws a box around each one. | Fine-tune a small pretrained detector for the selected products, then run predictions on a CPU. |
| PyTorch and TorchVision | Provide the model runtime and compatible computer vision tools. | Choose and test a matching package pair that supports the selected YOLO model and Python version. |
| OpenCV or Pillow | Decode and prepare images and help draw annotations. | Select the image library during compatibility testing. Use it to prepare safe, readable inputs and show detections. |
| Streamlit | Builds a browser interface from Python. | Put upload, review, and reporting in a small app that can call Python services directly. |
| SQLite | Stores a local database in a file. | Develop and test inventory rules locally with simple setup. |
| PostgreSQL, SQLAlchemy, and Psycopg | PostgreSQL stores hosted records. SQLAlchemy manages database access. Psycopg is the planned PostgreSQL driver. | Use a dedicated hosted database for durable scans. Keep database access in one Python service and test against each intended database. |
| pytest and GitHub Actions | Run tests locally and in automated GitHub checks. | Use synthetic inputs and a clean installation to catch broken changes before merging. |
| Git and GitHub | Track code changes and support team review. | Use a branch for each development day and review changes in pull requests before updating `main`. |
| Streamlit Community Cloud | Hosts the Streamlit application. | Deploy the approved `main` branch with the tested Python version and configure credentials as deployment secrets. |
| CSV, Markdown, and Mermaid | Package reports as tabular files and document the design with text and diagrams. | Let a shopkeeper open a report in a spreadsheet and give the project team a readable technical reference. |

The exact package versions, annotation tool, YOLO variant, and hosting settings will be chosen during their approved checkpoints.

## 4. Machine Learning Pipeline

| Step | What and why | How it is planned |
|---|---|---|
| Dataset collection | Collect examples that resemble real shelves. Variety helps the model handle new photos. | Use licensed online sources. Review shelf scenes with different brands, counts, angles, and lighting. Include shelves with none of the target products. Keep published source and license records. The roadmap’s 150–300 images is a planning estimate. Day 2 verified 71 images. |
| Image annotation | Tell the model where each product is and which class it belongs to. | Give each product a stable ID, display name, and class index. Draw one rectangle around each identifiable visible unit. Document how partial visibility is labeled and which images intentionally have zero product boxes. |
| Data preprocessing | Prepare images and labels consistently so training reads valid inputs. | Check image readability, class IDs, box coordinates, duplicates, and missing labels. Validate box coordinates expressed as fractions of image size. Keep boxes aligned during resizing and record the preprocessing used for training and inference. |
| Data augmentation | Create realistic variations of training images to help the model handle changes in the shop. | During training, evaluate small changes such as brightness or scale. Preserve product identity and move boxes with any geometric change. Apply augmentation only to training images and record what was used. |
| Dataset splitting | Give the model separate data for learning, tuning, and final measurement. | Aim for roughly 70% training, 15% validation, and 15% test. Split by capture session or scene so near-duplicates stay together. Check that each product appears in each split and record the grouping rules, counts, and seed. |
| YOLO model training | Fine-tune a model that already has general object detection skills. | Choose a small pretrained model and verify its source and license. Run a short trial to check labels, paths, training errors, and predictions before the full run. Record the settings and save a versioned copy of the chosen weights outside Git. |
| Model validation and testing | Use validation data to make choices and test data to measure the final result. | Compare the baseline and fine-tuned model where classes can be matched. Use validation images to choose confidence and overlap rules. Freeze the model and settings before opening the held-out test set. |
| Detection and counting | Locate visible products and turn boxes into per-product totals. | On CPU, load the verified model, predict boxes and scores, apply the chosen filters to reduce unwanted or duplicate boxes, and count accepted boxes by class. Show expected classes with zero detections in the review. |

A **weight file** contains what the model learned during training. The planned model manifest will record the file’s trusted source and SHA-256 checksum, along with the model version, class order, thresholds, and runtime requirements. Comparing the checksum before loading helps verify that the app received the intended file.

### Day 2 dataset checks

- **What.** `model/validate_dataset.py` checks YOLO labels and reads each image’s capture group from `groups.csv`. Images, labels, and the group table live in the ignored `dataset/` folder.
- **Why.** Catch broken labels early and keep pictures of the same shelf scene together. This makes the later test set a fairer check on new images.
- **How.** The validator reports image and box counts by split. It checks readable images, whole-number class IDs, normalized boxes, matching labels, exact duplicates, and group overlap. A matching empty label file marks an image with zero target products. See the [dataset layout and validation command](documentation/data-card.md).
- **Verification.** The tests use generated images and labels to check valid inputs and deliberately bad data. The GitHub Actions workflow runs the same tests on daily branches, pull requests to `main`, and pushes to `main`.
- **Training dependencies.** A separate GitHub Actions check installs the CPU training requirements in clean Python 3.11 environments on Windows and Linux. It imports PyTorch, TorchVision, and Ultralytics, checks installed dependencies, and runs a TorchVision bounding-box operation on CPU to check that the compiled libraries work together.
- **Dataset audit.** The two beverage exports provided 4,789 paired images. The five-brand shelf review found repeated scenes across splits and missing 7UP in validation and test. Cold Drinks contains augmented packaging photos and no test split. Raw exports remain separate. [Verified counts and review](documentation/data-card.md#five-brand-archive-audit)
- **Training preparation.** Kept four reviewed shelf crops and converted two retained Sprite outlines to rectangular labels. Added 40 checked package photos and 12 synthetic training scenes with varied quantities and missing brands. [Training pool and expansion](documentation/data-card.md#online-first-expansion)
- **Online-only evaluation.** Grouped 15 licensed real shelf crops into 5 validation scenes and 8 test scenes. All five brands appear in each split, and the validator has passed. Use validation scenes to choose settings and keep the independent test scenes for final evaluation. The small number of distinct shelves limits what a score can tell us. [Final splits and licenses](documentation/data-card.md#verified-online-only-split)

### Day 3 detector

- **What.** Fine-tuned the five-brand YOLO11n detector on the local Windows CPU. Saved reproducible training and evaluation commands and a versioned counting checkpoint.
- **Why.** Transfer learning reuses visual features already learned by YOLO. Freezing early layers, using mild training-only changes, and stopping when validation stalls help limit memorization on the small dataset.
- **How.** Compared a two-epoch baseline, a standard fine-tune, and a head-only fine-tune on the same seven validation images. Selected the standard fine-tune for its better F1 and counting MAE at the chosen cutoff. A fresh CPU process loaded the versioned file and annotated two Fanta units. [Training record and limitations](documentation/training.md#selected-checkpoint-and-limits)
- **What remains.** The first counting baseline matched 4 of 18 labeled products on validation. The test split remains sealed until Day 6. The expected workflow includes human correction before saving stock counts.

### Day 3 performance review

- **What.** Added a 93-image development snapshot with reviewed fridge crops, real negative scenes, and training-only composites over real shelf backgrounds. The original validation inputs and baseline weights were preserved. [Data sources and label checks](documentation/data-card.md#day-3-context-training-snapshot)
- **How.** Compared four input sizes on the baseline, then evaluated two runs with the same wider augmentation and lower learning rate. The expanded-data checkpoint uses 416-pixel input and confidence and overlap thresholds of 0.45 for the counting pilot. [Comparison and thresholds](documentation/training.md#follow-up-measurements)
- **Result.** The counting candidate matched 5 of 18 validation products, up from 4, and reduced false detections from 10 to 8. It still needs human review. The final test split stays reserved for Day 6.

## 5. Application Pipeline

| Part | What and why | Implementation or next step |
|---|---|---|
| Frontend | Gives the shopkeeper one place to upload, review, and report. | `frontend/streamlit_app.py` shows the shelf selector, original and annotated images, confidence scores, editable counts, and a confirmation action. |
| Backend | Keeps file checks and stock rules consistent across the interface and tests. | Python services in `app/` validate JPEG and PNG files, reject invalid or oversized uploads, correct image orientation, and enforce inventory rules. |
| Model integration | Turns the approved detector into an application component. | `app/inference.py` loads the verified model once for reuse, runs CPU predictions, and returns class, score, box, and per-product count. Uploaded images stay isolated from other user sessions. |
| Database | Saves inventory records and retains scan history. | `app/storage.py` stores products, shelf assignments, thresholds, scan IDs, timestamps, model versions, predicted counts, and approved counts. Raw photos are temporary by default. |
| Inventory management | Uses the reviewed scan as the current shelf count. | `app/inventory.py` validates whole, nonnegative counts. Confirm an empty shelf explicitly. Save each scan once using a unique scan ID and one transaction, which saves the records together or leaves the inventory as it was. |
| Low-stock alerts | Tells the shopkeeper which approved counts need attention. | Compare the newest approved count for each product with its reorder threshold. Show an unknown state for a shelf awaiting its first approved scan. |
| Reports and dashboard | Turn approved scans into information the shopkeeper can act on. | Show visible units, low-stock and out-of-stock products, the last confirmed scan time, and history. Export shelf, product, predicted count, approved count, status, model version, and timestamp to CSV. |

Example stock rules for a product with a threshold of **3**.

| Latest approved count | Status |
|---|---|
| No approved scan | Unknown |
| 0 | Out of stock |
| 1 or 2 | Low stock |
| 3 or more | In stock |

Each scan is a fresh snapshot of the shelf. The database retains the original predictions and the approved values as separate fields. A second scan updates the displayed snapshot, and a repeated confirmation of the same scan ID leaves one record in history.

### Day 4 backend

- **What.** Built upload validation and CPU inference for all five products, a confirmation and correction service, and a SQLAlchemy-backed SQLite inventory.
- **Why.** Human approval protects stock from model mistakes. Separate predicted and approved counts preserve evidence for evaluation. A unique scan ID and one transaction protect inventory from retries and partial writes.
- **How.** Prepare a pending review with a validated photo and a versioned prediction. Confirm whole counts for every product. The newest approved snapshot drives stock and alerts while earlier snapshots stay in history. A compatible model uses the same detector interface and product IDs. [Backend guide and verification](documentation/backend.md)
- **Day 6 pending.** Collect more independent permission-cleared shelf images, retrain candidate detectors, and compare performance. Freeze the chosen checkpoint and thresholds before opening the final test split.

### Day 5 frontend dashboard

- **What.** Built Dashboard, Scan Shelf, Inventory, Scan History, and Reports. Dashboard and Inventory show the latest approved quantities. Scan History compares model predictions with the counts approved by a person. Reports exports a selected approved scan.
- **Why.** Each screen supports a specific shelf task. The same shelf selector stays available across pages. Stock badges use a written status so their meaning is visible without relying on color.
- **How.** Streamlit provides page routes and keeps the pending photo and review in session state. Reusable CSS and HTML components style the navigation, responsive tables, and status badges. The UI keeps the existing detector, Pillow previews, approval service, SQLite storage, Altair chart, and CSV serializer. The 60% review flag helps the reviewer find uncertain boxes and leaves the manifest's detection cutoff unchanged. [Dashboard workflow and file guide](documentation/dashboard.md)
- **Day 6 pending.** Additional online data collection, retraining, and final test evaluation will follow the approved roadmap.

### Day 6 crowded-shelf development

The study added permission-cleared shelf scenes and same-scene training crops. It compared 416, 640, 960, and 1280 inputs and overlapping SAHI slices with the original and retrained detector weights. On the crowded development set, the selected recipe matched 64 of 109 products and reached 3.16 count MAE. The independent final test remains pending. [Day 6 evaluation](documentation/evaluation.md)

#### Balanced five-brand follow-up

The follow-up retained the original training examples and limited repeated crowded crops. It added five reviewed training scenes, corrected brand labels in a copy of crowded validation, and compared five-brand detection on both development sets. No candidate passed the combined validation checks, so the current dashboard detector stays active. [Balanced evaluation](documentation/balanced-evaluation.md)

#### Data-focused detector comparison

Expanded the training data and corrected inherited brand labels in a reviewed 127-photo snapshot. Compared both YOLO11 models at the fixed dashboard and crowded reference settings. The crop-classifier experiment measured both localization and brand errors. The existing YOLO11n remains active because every candidate fell short of the development gate. [Data-focused evaluation](documentation/data-focused-evaluation.md)

A development check tried an automatic retry at 960 pixels when the live model found several small product candidates at 416 pixels. The signal missed all seven crowded photos. The fixed 960-pixel pass also increased counting error for this checkpoint. The dashboard continues to use 416 pixels while more real shelf examples are reviewed. [Automatic settings check](documentation/data-focused-evaluation.md#automatic-inference-settings-check)

#### Roboflow bottle expansion

The Roboflow v12 polygon labels were converted to five-brand detection boxes. Scene review and duplicate checks produced a 196-image training split with separate simple and crowded development photos. Both YOLO11 models were trained and compared at 416, 640, and 960 pixels. The existing YOLO11n stays active because every candidate fell short of the development gate. The final test remains sealed. [Roboflow bottle evaluation](documentation/roboflow-bottles-evaluation.md)

#### Selectable Scan Shelf modes

Scan Shelf offers the existing YOLO11n at 416 pixels in Standard Mode and the Roboflow YOLO11s at 640 pixels in Crowded Shelf Mode. The preview identifies the mode and model used. Human confirmation writes the approved quantities and the exact model version to the existing SQLite scan record. The locked profiles were evaluated on the same eight independent photos. The test set covers smaller scenes, so the crowded shelf comparison comes from development photos. [Modes and final evaluation](documentation/scan-modes.md)

#### Shelf-row follow-up

Compared 640 and 960 full-frame inputs, overlapping fixed sections, and automatic shelf-row crops on the same labeled development photos. Combining automatic crops with the full frame matched 72 of 125 crowded products compared with 60 for the current mode. The gain came from one photo, added false boxes, and cost about nine times as much CPU time. Full-width bands and manually marked rows also added false boxes. The dashboard keeps its two verified profiles and human review. [Results and examples](documentation/shelf-row-follow-up.md)

#### Presentation detector review

Revalidated the 196 training images, isolated localization and brand errors, and compared new confidence cutoffs with the same checkpoint on all 14 development photos. The 20% trial recovered 13 extra correct crowded detections and also added 12 false detections. Screened 41 licensed candidate files and reserved an 11-image shortlist pending complete labels and retail 7UP coverage. Model selection and the independent comparison are pending. [Presentation evidence and handoff](documentation/presentation-detector-review.md)

#### IIMA retail shelf expansion

Validated all 281 IIMA image-label pairs and added 20 reviewed views to training. Compared fine-tuned YOLO11n and YOLO11s, then froze the 800-pixel YOLO11s candidate for an independent 12-photo benchmark. It improved crowded counting overall, but Pepsi recall fell on the independent comparison. Both active modes stay in service. The IIMA candidate was also verified in an isolated dashboard. [Method and results](documentation/iima-retail-follow-up.md)

#### Enhanced Mode comparison

Added the frozen 800-pixel IIMA YOLO11s as a third selectable mode for local comparison. Its manifest uses the existing model loader, and all three modes require human review. The local demo includes the complete 12-photo evaluation set. [Browser verification and comparison](documentation/iima-retail-follow-up.md#experimental-local-comparison)

#### Unified shelf detection

Scan Shelf presents one upload workflow with the verified 800-pixel IIMA YOLO11s manifest. The 800/960-pixel routing and overlap experiment improved crowded development counts but raised independent count error from 0.92 to 1.06. The experiment remains available for offline evaluation. Box labels avoid overlapping, and dense previews link numbers to the detection table. A reviewer confirms the five counts before the existing service stores the scan and model version. [Comparison and data audit](documentation/automatic-shelf-evaluation.md)

#### Model selection for the presentation

Compared COCO-pretrained Faster R-CNN and RT-DETRv2, a custom five-brand Faster R-CNN, and DINOv2 brand classification. The selected local pipeline keeps strong YOLO11s predictions and checks uncertain crops with DINOv2. On nine fresh photos it matched 49 of 103 units, compared with 33 for the prior dashboard model. The frontend still has a single upload and approval workflow, and it stores the new version in the existing scan records. [Selection evidence and demonstration](documentation/presentation-model-selection.md)

#### Low-resolution shelf diagnosis

The attached 547 ? 365 photo exposed missed product proposals and unresolved brand errors. The frozen overlapping-view candidate improved development performance but left the fresh and diagnostic scans unchanged. The presentation detector remains the active automatic profile. Scan Shelf flags small images and asks the reviewer to check for missed bottles before approval. [Detailed diagnosis](documentation/low-resolution-shelf-diagnostic.md)

#### Packaging and missed product follow-up

The supplied shelf photo reproduced the reported dashboard counts and exposed second-row Pepsi proposal and brand failures. Outer 7UP multipacks were excluded from individual counts. Recovery from label-centered crops and row support improved some matches but worsened a real-shelf holdout and failed the development gate. The existing hybrid remains the single automatic mode. The review now clarifies how to count identifiable units and multipacks. [Final Day 6 comparison](documentation/packaging-follow-up.md)

## 6. System Architecture

Model development happens before the application uses the detector. The approved model and its manifest connect the two parts. Inside the running app, Streamlit calls Python services for predictions, stock rules, and storage. The storage service uses SQLite locally and PostgreSQL in the hosted environment.

```mermaid
flowchart LR
    Shopkeeper["Shopkeeper"]
    subgraph Training["Offline model development"]
        Data["Labeled images and splits"] --> Train["Train and evaluate YOLO"]
        Train --> Artifact["Approved weights and manifest"]
    end
    subgraph Application["Streamlit application"]
        UI["Shelf upload, review, dashboard, and CSV"]
        Inference["Image validation and CPU inference"]
        Inventory["Inventory rules and stock status"]
        Storage["Database access"]
        UI -->|Photo| Inference
        Inference -->|Boxes and predicted counts| UI
        UI -->|Confirm or request a scan| Inventory
        Inventory -->|Save or read scans| Storage
        Storage -->|Approved records| Inventory
        Inventory -->|Current counts, status, and history| UI
    end
    Shopkeeper -->|Upload and review| UI
    UI -->|Show results and export| Shopkeeper
    Artifact -->|Verify and load| Inference
    Storage -->|Local development| SQLite["SQLite"]
    Storage -->|Hosted application| PostgreSQL["PostgreSQL"]
```

## 7. Project Folder Structure

The eight project folders were created on Day 1. Day 2 added the dataset validator, tests, and supporting documents.

| Folder or file | Purpose |
|---|---|
| `app/` | Python services for image validation, inference, inventory rules, and database access. |
| `frontend/` | Streamlit entry point and dashboard components. |
| `model/` | Contains `validate_dataset.py`, `train.py`, `evaluate.py`, the detector settings, and the model manifest. Weight files are stored outside Git. |
| `dataset/` | Local photos, labels, and data splits. Git ignores this folder. |
| `notebooks/` | Optional exploration and training notes. Clear generated outputs before sharing a notebook. |
| `outputs/` | Local predictions, temporary reports, and exports. Git ignores this folder. |
| `tests/` | Contains synthetic dataset tests. Planned tests cover services, database behavior, and the app workflow. |
| `documentation/` | Contains requirements and the data card. Planned documents cover evaluation, deployment, and the viva. |
| `.github/workflows/` | GitHub Actions definitions for synthetic tests and CPU training-dependency checks. |
| `.python/`, `.venv/`, and `.vscode/` | Local portable interpreter, isolated package environment, and workspace editor settings. Git ignores these paths. |
| `.gitignore` | Rules that exclude local tools, private data, secrets, model weights, and generated files. |
| `README.md` and `requirements*.txt` | Project entry point and separate dependency lists for runtime, development, and model training. |
| `AGENTS.md` and `Reference/AGENTS.md` | Workspace instructions and the official eight-day plan. |
| `PROJECT_PIPELINE.md` | The design and learning reference for understanding how the project works. |
| `PROJECT_PROGRESS.md` | Development status, checkpoints, and verification evidence. |

## 8. Eight-Day Development Roadmap

| Day | What we build and why | Expected output | Learning outcome |
|---|---|---|---|
| 1 | Isolate Python and set up GitHub so work can be reproduced and reviewed. | Verified workspace, starter folders, and a clean first push. | Explain virtual environments, Git branches, and local versus remote commits. |
| 2 | Agree on the rubric, products, image rights, and success criteria. Validate labels and split the data to support a fair evaluation. Set up dependency lists and automated checks. | Requirements, data card, validated labels and split counts, dependency lists, and passing basic CI checks. | Explain product IDs, labeling, data leakage, and why we keep a test set. |
| 3 | Run a short training trial, then fine-tune and compare detectors to choose a CPU-ready model. | Training and evaluation scripts, recorded validation evidence, versioned weights, and a manifest. | Explain transfer learning, confidence thresholds, and reproducible training. |
| 4 | Connect predictions to approved shelf counts and protect the database from partial or repeated saves. | Inference and inventory services with tests for snapshots, validation, and duplicate confirmation. | Explain why a stock snapshot replaces the prior count and how a transaction protects a save. |
| 5 | Build the browser workflow so a shopkeeper can review photos and use the reports. | Local dashboard, count correction, scan history, and CSV export. | Explain how the UI calls the backend and how the report follows an approved scan. |
| 6 | Test the frozen model, measure counting errors and speed, and rehearse deployment. | Held-out evaluation report, passing checks, and a clean Linux CPU startup rehearsal. | Interpret detection and count metrics and explain what may affect deployment. |
| 7 | Publish the approved demo and verify how it behaves after a restart. | Live app, deployment guide, and verified access and storage behavior. | Explain deployment secrets, model artifact checks, and durable storage. |
| 8 | Rehearse setup, finish the report and viva material, and publish the approved release. | Release, project report, slides, and a backup demo recording. | Demonstrate the workflow and defend the design, measured results, and limitations. |

Before implementing a major feature, update the relevant section here with **what** will be built, **why** it is needed, and **how** it is intended to work. After implementation, update the same section with the actual behavior and important decisions.

## 9. Model Evaluation

A detection is correct when it identifies the expected class and its box overlaps the labeled box enough. **Intersection over union (IoU)** measures this overlap as the shared area divided by the total area covered by either box. Each labeled item can count as a correct match once.

| Metric | Simple meaning |
|---|---|
| Precision | Of the boxes the model predicted, how many were correct? Low precision often means many false alarms or duplicate boxes. Formula `TP / (TP + FP)`. |
| Recall | Of the labeled products in the photo, how many did the model find? Low recall means the model missed more visible items. Formula `TP / (TP + FN)`. |
| F1-score | Combines precision and recall into one score. It is high only when both are high. Formula `2 × precision × recall / (precision + recall)`. |
| mAP | Mean average precision summarizes how well boxes are detected and localized across classes. Average precision summarizes the precision–recall curve for one class. `mAP@0.5` uses one IoU threshold of 0.50. `mAP@0.5:0.95` averages across thresholds from 0.50 through 0.95, including stricter box matches. |
| Counting MAE | Mean absolute error tells us how many units the count differs by on average. Take the absolute difference between predicted and labeled counts for each image and product pair, then average the differences. Include zero-count cases. |

`TP` counts correct matches, `FP` counts wrong or extra predictions, and `FN` counts labeled objects the model missed. For example, true counts of **3, 2, 0** and predicted counts of **2, 2, 1** give absolute errors of **1, 0, 1**, so counting MAE is **2/3 of a unit per image and product pair**.

The planned Day 6 evaluation uses model predictions before any human corrections. The report will record the held-out image count, per-class precision and recall, mAP, exact-count rate, count error, and cold-start and warm-inference timing. The MAE example above is explanatory.

## 10. Deployment Pipeline

1. **Review on GitHub.** Use a daily branch and pull request. Automated checks install dependencies from a clean checkout and run tests with synthetic inputs. Review the changes and passing checks before the approved merge to `main`.
2. **Rehearse on Linux CPU.** Confirm the runtime dependencies and model work together. Rehearse loading the model and restarting the app. Test upload errors, database failures, repeat submission, and CSV output.
3. **Prepare the model and database.** Store approved model weights in a trusted versioned location outside Git and check their checksum before loading. Use a dedicated PostgreSQL database and a reviewed setup for its tables. Put database and model access credentials in deployment secrets.
4. **Deploy the approved branch.** Configure Streamlit Community Cloud to use `main`, `frontend/streamlit_app.py`, and the tested Python version. Give authorized users access to shared writes. Keep anonymous demo edits temporary and label them as such.
5. **Check the live app.** Use a second browser session to confirm model loading, permitted uploads, count corrections, alerts, CSV, and access rules. Check whether authorized records survive a restart. Record the verified URL, Git commit, model version, database schema version, and smoke-test results. Document how to recover with a known-good commit, compatible model, and compatible database schema.

### Day 7 deployment preparation

The pilot uses the frozen YOLO11s and DINOv2 hybrid. When configured for hosting, it retrieves the two checkpoints from a pinned artifact revision and checks their file sizes and SHA-256 digests before either loader runs. The detector, model ID, and human review rules are the same as in the local app.

Local development still uses SQLite. The hosted entry point checks the reviewer's Google identity and email allowlist before opening a TLS connection to PostgreSQL. A separate command initializes the dedicated demo schema. The runtime role can read inventory and append reviewed scans. The host's model cache can be replaced without clearing approved stock history. A real hosted restart check is still pending.

The Windows rehearsal loaded the frozen model and saved two approved scans through Chromium. Both were present after restart, and the ten CSV rows matched SQLite. The owner approved the project source license and chose a local pilot after the checkpoint distribution review. Streamlit Community Cloud is the first host to try if the distribution issue is resolved. [Licensing review](documentation/model-licensing.md) [Day 7 setup and hosted acceptance checks](documentation/deployment.md)

### Day 7 release-cleared cloud candidate

The cloud model was fine-tuned from the official AGPL-licensed YOLO11n checkpoint on 118 training and 23 validation photos with documented CC BY 4.0 terms. An allowlist kept restricted sources outside training and validation. The fixed 18-photo comparison found 53 correct matches for the cloud model and 64 for the local hybrid. The cloud model traded counting quality for lower CPU latency, and the owner approved it for a supervised cloud demo. [Measured comparison](documentation/cloud-pilot.md#measured-comparison)

The app routes local scans to the original hybrid and hosted scans to the exact released checkpoint after checksum verification. The current local SQLite pilot and model backups stay available. The cloud model passed the browser review and local restart rehearsal. An authenticated live deployment with persistent PostgreSQL still needs verification.

The entry file adds the repository root to Python's import path before loading the inventory and detection packages. Streamlit Community Cloud's first launch failed at that import. The CI sign-in check now starts Python in isolation with the `frontend/` directory on the import path to exercise the same startup conditions.

### Live supervised pilot

Streamlit runs the dashboard and its model even when the project laptop is off. Google verifies the reviewer. The app checks the account against its allowlist, then connects to the separate Neon PostgreSQL database. `SSL_CERT_FILE` points the cloud process to the host's CA bundle so PostgreSQL can verify the certificate and hostname. Approved stock is stored in Neon and remains available independently of the app process. [Live pilot](https://smart-retail-inventory-pilot.streamlit.app/) [Verification evidence](documentation/deployment.md#verified-live-pilot)

### Day 8 implementation notebook

The submission notebook calls the verified project modules for image validation, detection, evaluation, and count approval. It preserves the original 12-epoch training history, the frozen two-model replay on 18 photos, comparison tables, and six figures. Its inventory example uses a temporary SQLite database. A clean checkout reran the public model using the pinned GitHub Release and the notebook's credited previews. The optional hybrid requires two authorized local weights. [Implementation notebook](submission/Smart_Retail_Inventory.ipynb)

## 11. Practical Example

Imagine a photo of shelf **S1** with tea boxes, juice bottles, and cracker bags. A shelf divider partly covers one identifiable tea box. The shopkeeper can see five tea boxes and two juice bottles in the photo. The cracker section is empty.

| Product | Model count | Approved count | Status with threshold 3 |
|---|---:|---:|---|
| Tea boxes | 4 | 5 | In stock |
| Juice bottles | 2 | 2 | Low stock |
| Cracker bags | 0 | 0 | Out of stock |

1. The shopkeeper selects **S1** and uploads the image. The app shows the boxes the model found.
2. The shopkeeper notices the missed tea box, changes the tea count from **4** to **5**, and confirms all three counts.
3. The saved scan keeps both the original and approved values. The dashboard shows **7 visible units** and flags the juice and cracker sections. The CSV lists the same approved counts and stock statuses.
4. Later, a second approved scan finds **2 tea boxes**. The dashboard now shows **2** for tea and marks it low stock, while the earlier approved count of **5** remains in history.

These numbers illustrate the workflow.

## 12. Project Limitations and Future Improvements

| Limitation | Possible improvement |
|---|---|
| Photos show visible stock. Items behind the front row and stock in the backroom require another source. | Offer guided photo capture and explore an approved multi-view workflow with a way to prevent double counts. |
| Glare, crowding, and partial visibility can hide products or confuse boxes. | Collect more permission-cleared photos of difficult cases and evaluate changes on unseen images. Keep human review for uncertain counts. |
| The first detector will support the selected products, and each scan belongs to one shelf. | Extend coverage after collecting and checking independent examples of additional products. Update the class list, annotations, and tests for each addition. |
| CPU speed and hosting limits affect how quickly the app can serve results. | Measure latency in the deployment rehearsal and evaluate a smaller validated model or CPU runtime if needed. |

Live CCTV, point-of-sale integration, automatic purchasing, forecasting, multi-store support, and mobile apps are outside the eight-day scope.
