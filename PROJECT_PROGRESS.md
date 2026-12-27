# Project progress

| Day | Outcome | Status | Evidence / issue / PR | Next action |
|---|---|---|---|---|
| 1 | Independent workspace and GitHub | Complete | Isolated workspace and first push to `main` verified. | Continue on Day 2. |
| 2 | Data and splits | Complete | The five-class dataset passed validation. The reviewed pull request merged to `main`. [Dataset evidence](documentation/data-card.md#verified-online-only-split) [PR #2](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/2) | Continue with the approved Day 3 scope. |
| 3 | Trained detector | Complete | Compared two improvement runs and reloaded the selected v2 checkpoint on CPU. [Follow-up results](documentation/training.md#follow-up-measurements) [Issue #3](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/issues/3) | Approved and merged. [PR #4](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/4) |
| 4 | Inventory service | Complete | 53 local tests, a CPU model swap, and a SQLite restart smoke test passed. [Backend evidence](documentation/backend.md#verified-results) [Issue #5](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/issues/5) | Approved and merged. [PR #6](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/6) |
| 5 | Dashboard | Complete | Five-page dashboard verified on desktop and phone. [Dashboard results](documentation/dashboard.md#verified-results) [Merged PR #8](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/8) | Maintain the verified design. |
| 6 | Evaluation and CI | Complete | The frozen hybrid and one automatic mode were approved for supervised use. [Final Day 6 results](documentation/packaging-follow-up.md) [Merged PR #10](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/10) | Keep the selected model frozen for Day 7. |
| 7 | Online deployment | Live pilot | Streamlit serves the approved reviewer workflow over Neon Free. Verified Google sign-in, real shelf detection, and a corrected PostgreSQL scan. [Live pilot](https://smart-retail-inventory-pilot.streamlit.app/) [Verification](documentation/deployment.md#verified-live-pilot) [Issue #11](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/issues/11) | Finish any remaining hosted acceptance checks listed in the deployment guide. |
| 8 | Release and viva | In Progress | The implementation notebook ran successfully with both models, and a clean checkout reran the public profile. [Notebook](submission/Smart_Retail_Inventory.ipynb) [Issue #18](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/issues/18) | Presentation preparation is with the project owner. |

## Day 1 workspace evidence

- **Interpreter.** The portable CPython 3.11.18 archive matched Astral’s published SHA-256. The project’s `.venv` reported 3.11.18 and excluded system packages. An in-memory SQLite query passed. The environment contained only pip and setuptools. [Astral release and checksums](https://github.com/astral-sh/python-build-standalone/releases/expanded_assets/20261215)
- **Compatibility.** Published support covers Python 3.11 for Ultralytics, PyTorch and TorchVision, OpenCV or Pillow, SQLAlchemy, Psycopg, and Streamlit Community Cloud. Package pins and an end-to-end Linux CPU deployment test are pending. [Ultralytics](https://pypi.org/project/ultralytics/) [PyTorch and TorchVision](https://github.com/pytorch/vision#installation) [OpenCV](https://pypi.org/project/opencv-python/) [Pillow](https://pypi.org/project/Pillow/) [SQLAlchemy](https://pypi.org/project/SQLAlchemy/) [Psycopg](https://pypi.org/project/psycopg/) [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) [Python release status](https://devguide.python.org/versions/)
- **Workspace.** The root `AGENTS.md` links to the canonical `Reference/AGENTS.md`, whose checksum matched its pre-setup value. Verified placeholders in `app/`, `frontend/`, `model/`, `notebooks/`, `tests/`, and `documentation/`, and local `dataset/` and `outputs/` directories. The workspace editor setting resolves to the isolated interpreter.
- **Ignore rules.** Git reported matches for all 16 sample paths, covering portable Python, virtual environments, editor settings, datasets, outputs, model weights, environment files, Streamlit secrets, and key files.

## Day 1 GitHub handoff

- **Approval.** The student approved the three Day 1 checkpoints, including the baseline commit and push to the supplied repository.
- **Repository.** Git initialized on `main` inside the project directory. Fetch and push both point to the verified repository. GitHub reported an empty commit history, and Git advertised zero remote refs before the first push. [Smart Retail Inventory on GitHub](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory)
- **Branch and verified baseline.** GitHub’s default branch is `main`. Immediately after the first push, local `HEAD`, the local `origin/main` tracking ref, and GitHub’s `main` all resolved to `0b17603fe8368199f1dabd327c0533bfcc92b984`. The working tree was clean when the baseline was verified. [Initial commit](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/commit/0b17603fe8368199f1dabd327c0533bfcc92b984)
- **Published files.** GitHub’s tree matched the 12 reviewed paths. It contains `.gitignore`, `AGENTS.md`, `Reference/AGENTS.md`, `README.md`, `requirements.txt`, this log, and six folder placeholders.
- **Completion update.** This follow-up updates `README.md` and `PROJECT_PROGRESS.md` with the evidence from the initial push.

## Day 2 handoff

- **Branch and baseline.** Day 2 was authorized. The work is on `day-02/data`, created from verified `main` at `45514bdc616c1577c88d8656ed6b25a42b8be671`.
- **Changed paths.** Preserved the root `AGENTS.md` documentation edits and maintained `PROJECT_PIPELINE.md`. Added the requirements and data card under `documentation/`, `model/validate_dataset.py`, `tests/test_validate_dataset.py`, separate development and training requirement lists, and GitHub Actions workflows for synthetic tests and training dependencies.
- **Local evidence.** On Python 3.11, the development dependencies installed and `pip check` reported no broken requirements. `python -m pytest -q` passed 13 tests, including deliberately invalid labels and a capture group crossing two splits. The training list resolved in a pip dry run.
- **Training environment verification.** On commit `2d21b64bab750aebaab88a929abf692ef1522f5f`, clean Windows and Ubuntu Python 3.11 environments installed the pinned CPU packages and passed `pip check`, the PyTorch, TorchVision, and Ultralytics imports, and a CPU bounding-box operation. [Passing training-dependency run](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/actions/runs/50822345784)
- **Data audit.** Verified the user-supplied CC BY 4.0 export, decoded 2,611 images, and counted 3,519 valid boxes across 20 classes. A separate review found 105 polygon outlines and recurring scenes across export splits. The validator reproduced the box counts with `--class-count 20` and rejected the supplied split because capture groups were missing, polygon rows were present, and Fanta had no test boxes. The six shortlisted classes had only two images with multiple selected units. [Class counts and validation evidence](documentation/data-card.md)
- **Five-brand scope.** The student selected Coca-Cola, Pepsi, Sprite, Fanta, and 7UP for the new dataset audit. Assigned consecutive IDs for the audit. RETAIL PRODUCT v5 remains a possible supplementary source for verified package matches. [Requirements](documentation/requirements.md)
- **Five-brand audit.** Safely extracted the two v1 archives and checked all 4,789 image-label pairs. Shelf Recognition has 847 target boxes and repeats both target test scenes in earlier splits. Cold Drinks has 8,866 target boxes and zero test images. In the local five-brand shelf review, the existing validator exited 1 with 45 findings. The two raw archives stay separate because they do not provide a verified independent shelf split. [Audit evidence](documentation/data-card.md#five-brand-archive-audit)
- **Hybrid preparation.** Recovered four real shelf crops, verified two polygon-to-box conversions, and retained 15 isolated package images as training supplements. Confirmed the original archives were preserved. The validator read 37 boxes across all five training classes and reported only the empty validation and test folders. [Prepared pool](documentation/data-card.md#prepared-hybrid-training-pool)
- **Online-first expansion.** Added 25 checked isolated packages and 12 synthetic shelf compositions to training. Added one licensed shelf negative to validation and five licensed external shelf scenes to test. The validator reports no positive validation classes and no test Fanta. Data remains outside Git. [Expansion and license evidence](documentation/data-card.md#online-first-expansion)
- **Online-only pilot.** Added 9 reviewed shelf crops from 7 licensed independent scenes. The active dataset is `dataset/online-five-brand/`. All five brands appear in both real shelf splits. The validator passed on 71 images and 198 boxes, and the group and duplicate checks found no overlap between splits. The 61-photo and 32-photo collection plans are retired. [Verified counts, licenses, and limitations](documentation/data-card.md#verified-online-only-split)
- **Final local checks.** The 13 synthetic tests passed again, including rejection of a deliberately invalid YOLO label. `pip check` reported no broken requirements. The actual dataset validator output is in `outputs/day2-online-final-validator.txt` and the new box overlays are in `outputs/online-only-evaluation-overlays.jpg`. Both stay local. The rubric, model accuracy, training time, and hosting access remain unverified.
- **GitHub.** GitHub Actions passed dependency installation, `pip check`, and synthetic tests on the Day 2 branch. The authenticated repository owner opened the tracking issue and the draft from `day-02/data` into `main`. [Passing synthetic checks](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/actions/runs/50823141000) [Day 2 issue](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/issues/1) [Draft pull request](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/2)

## Day 3 handoff

- **Baseline.** The reviewed Day 2 pull request merged into `main` at `712efb5616987394df64e718442a6d37eee5d8f7`. Day 3 work is on `day-03/detector`. [Approved Day 2 PR](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/2)
- **Training.** The isolated Python 3.11 CPU environment installed the pinned stack and passed `pip check` and the CPU box operation. The YOLO11n trial took 42.85 seconds. The standard and head-only follow-ups stopped at 14 and 19 epochs. [Reproduction steps](documentation/training.md#how-to-reproduce-the-runs)
- **Selection.** The standard checkpoint had the best F1 and count MAE at its cutoff on seven real validation photos. It matched 4 of 18 labeled products, with 10 false detections and 14 misses. The Day 6 test was excluded from every training and evaluation command. [Measured results](documentation/training.md#measured-results)
- **Verification.** A fresh CPU process loaded the versioned checkpoint, matched its hash against the backup, and saved a validation annotation. All 16 local tests passed. Weights, dataset files, and training outputs stay outside Git. [Model manifest](model/manifest.json)

## Day 3 performance follow-up

- **Baseline.** Preserved the v1 counting weights and backup and verified their original hash. Recorded the original settings in the [baseline manifest](model/baseline-manifest.json).
- **Audit.** Found no explicit negatives in the 56-image training set and only four real shelf crops. Reviewed licensed photo sources and prepared a 93-image training snapshot with 14 confirmed negatives. The seven validation files and labels retained their original fingerprint. No final test image or label was opened. [Data and source review](documentation/data-card.md#day-3-context-training-snapshot)
- **Comparison.** Two training runs tested the augmentation profile on the original and expanded training sets. Evaluated confidence and input size without opening the final test. The selected 416-pixel v2 model matched 5 of 18 validation products, with 8 extra boxes and 13 misses. Counting MAE improved from 0.457 to 0.429. Both v1 and v2 weights stay local. [Measured results](documentation/training.md#follow-up-measurements)
- **Verification.** The development validator reported 93 training images and 7 validation images. All 17 local tests passed. A fresh CPU process loaded the selected v2 checkpoint, checked the backup hash, and annotated a validation photo. [Current manifest](model/manifest.json) [Draft PR #4](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/4)

## Day 4 handoff

- **Baseline.** The approved Day 3 pull request merged into `main` at `e0cda55502f20dc068865326f8475161bc82b634`. Created `day-04/inventory` and the tracking issue. The verified v2 checkpoint and the v1 baseline stayed outside Git. [Day 3 PR #4](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/4) [Day 4 issue #5](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/issues/5)
- **Implementation.** Added image checks, five-brand inference, review and correction, transaction-backed snapshots, stock status, and history. Pinned Pillow and SQLAlchemy for backend tests and carried the approved CPU model packages into runtime requirements. [File guide](documentation/backend.md#files-and-responsibilities)
- **Verification.** All 53 automated tests and both dependency checks passed locally. The real model smoke saved a corrected scan once and verified persistence after reopening SQLite. Switching from v1 to v2 required only a different manifest. The initial inventory database contains one seeded shelf and no approved scans. [Evidence](documentation/backend.md#verified-results)
- **Scope.** The final test split remains reserved. Further dataset collection, retraining, and model improvements are pending on Day 6.

## Day 5 handoff

- **Baseline.** The approved Day 4 pull request merged at `a2ad2081b154a993209c90e80ecad1b7113c3130`. Created `day-05/dashboard` from that commit and opened the tracking issue. [Day 4 PR #6](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/6) [Day 5 issue #7](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/issues/7)
- **Implementation.** Added three Streamlit pages, side-by-side previews, per-brand corrections, empty-shelf confirmation, approved stock alerts, history, and CSV. Kept inference and approval in the existing services. Fixed corrupt upload handling after the model loads. [Dashboard file guide](documentation/dashboard.md#files-and-responsibilities)
- **Verification.** All 56 tests passed with Python 3.11, and pip reported no broken requirements. Chrome exercised the actual CPU detector, JPEG and PNG uploads, corrupt upload handling, cancellation, corrections, history, export, refresh, and a 390-pixel viewport. The two approved scans yielded exactly two SQLite records. All five CSV product rows match the selected saved scan. Local proof is in `outputs/day5/browser-run-9/`. [Browser and database results](documentation/dashboard.md#verified-results)
- **Scope.** The default demo database was checked separately and had zero approved scans. The checkpoint and final test split were left untouched. Additional online dataset collection, retraining, and final evaluation remain on Day 6.

### Day 5 interface refinement

- **Design.** Extended the existing Day 5 branch with Dashboard, Scan Shelf, Inventory, Scan History, and Reports. A shared sidebar and shelf toolbar connect the pages. A local Inter font, compact white panels, written stock badges, and mobile-friendly tables provide consistent presentation.
- **Verification.** Visually inspected five desktop and five phone views in Chrome at 1440 and 390 pixels. Adjusted mobile table columns and approval labels after review. Verified keyboard activation of the phone sidebar, product search, stock filtering, and the scan-to-CSV workflow. The SQLite check found exactly two approved scans and five CSV rows matching the selected scan. All 56 automated tests and the runtime dependency check passed. [Design verification](documentation/dashboard.md#interface-verification)
- **Review.** The detector, approval rules, database schema, and CSV format stay with the existing Day 5 services. [Draft PR #8](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/8)

## Day 6 crowded-shelf development

- Visually reviewed and labeled 17 additional shelf photos. Added 12 training photos and 25 training crops, with five crowded development photos held separate from training.
- Compared the current model with retrained YOLO11n and YOLO11s at multiple input sizes and with SAHI. The selected development recipe matched 64 of 109 units and reduced count MAE from 4.44 to 3.16.
- On the original seven development photos, the same recipe had count MAE 1.000. The original detector had count MAE 0.429.
- The independent project test split is pending. The current application configuration and detector remain in service.

## Day 6 balanced follow-up

- Checked class counts, corrected three crowded validation labels, and added five licensed training shelves and two separate validation shelves. The previous artifacts are preserved.
- Compared the original detector and earlier crowded checkpoints with both balanced fine-tuning runs using a shared protocol. No candidate passed the combined validation checks, so the current dashboard detector stays active.
- [Day 6 issue #9](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/issues/9)
- Fixed an empty-box inference failure and verified that the same crowded shelf photo reaches quantity review in Chromium. The live checkpoint hash still matches the previous version.
- [Balanced validation evidence](documentation/balanced-evaluation.md#shared-validation-results)

## Day 6 data-focused follow-up

- Audited all 115 prior training files. Added 15 reviewed shelf photos or crops from 12 source groups. After quarantining three inherited views and correcting two rows, the reviewed snapshot has 127 images and 884 boxes.
- Compared both transfer-learning runs with two fixed operating points and measured generic bottle proposals and crop classification. The existing YOLO11n remains active because every candidate fell short of the development gate.
- Chromium verified two real development uploads, review, stock update, scan history, CSV export, and cancellation in an isolated database.
- [Day 6 issue #9](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/issues/9) [Draft PR #10](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/10)

### Gated archive and automatic settings

- Confirmed that the two SoftDrinks-Fridges ZIPs require manual approval. The bottle source lists all five brands. An approved download and a local audit are pending before training can use either archive.
- Compared the active checkpoint at 416 and 960 pixels on the same 14 development photos. A small-box rule triggered no retries. Forced 960-pixel crowded count MAE was 8.400, compared with 3.686 at 416. The final test set remains sealed. [Evaluation details](documentation/data-focused-evaluation.md#automatic-inference-settings-check)

### Roboflow bottle expansion

- Extracted the licensed Roboflow v12 ZIP, converted reviewed polygon labels, and kept 73 views across 47 source groups. The merged data has 196 training photos and 1,757 boxes. The 14 development photos stayed identical.
- Fine-tuned YOLO11n and YOLO11s and evaluated three fixed settings on simple and crowded photos. The existing YOLO11n stays active because every candidate fell short of the development gate. The final test remains sealed.
- Verified upload, detection, count review, refresh, stock, history, and CSV in Chromium with a temporary SQLite database. All 57 automated tests passed and the runtime dependency checks passed.
- [Day 6 issue #9](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/issues/9) [Draft PR #10](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/10)
- [Roboflow bottle results](documentation/roboflow-bottles-evaluation.md#before-and-after-development-results)

### Selectable detection modes and final evaluation

- Added Standard Mode at 416 pixels and Crowded Shelf Mode at 640 pixels. Crowded Shelf Mode uses Roboflow YOLO11s because it delivered lower crowded-development counting error than YOLO11n at the same setting.
- Froze both manifests and verified both on the original eight held-out photos. The verified replay matched all eight recorded crop hashes. The held-out set has 25 labeled units and no photo with 15 or more. [Final metrics and limitations](documentation/scan-modes.md#frozen-configuration-and-independent-test)
- Chromium verified two real scans, approved corrections, two model versions in SQLite, ten matching CSV rows, refresh, cancellation, and the phone layout. All 60 automated tests and the runtime dependency check passed locally. The Linux CI job checks CPU dependencies and performs a local dashboard startup and restart with no deployment.

### Day 6 shelf-row follow-up

- Ran fixed crops, automatic shelf-row crops, full-width bands, and 960-pixel inference with the current Crowded checkpoint on existing development photos. Automatic sections plus the full frame matched 72 of 125, up from 60, with 39 extra boxes, up from 22. All 12 additional matches came from one photo.
- Verified both dashboard profiles and checkpoint hashes. The development results did not justify a runtime change. The previously evaluated independent test set was excluded. [Measurements and failure examples](documentation/shelf-row-follow-up.md)

### Day 6 presentation detector review

- Revalidated 196 training images and 14 development images. The 20% Crowded trial matched 73 of 125 crowded labels compared with 60 at the active cutoff, with 34 extra boxes compared with 22. Saved all 14 annotated comparisons and all 70 count rows.
- Screened 41 licensed candidate images and shortlisted 11 for fresh evaluation. The shortlist still needs complete annotations and real retail 7UP coverage. The training expansion needs a signed-in archive export. Active models were preserved and Day 7 is paused. [Presentation evidence and handoff](documentation/presentation-detector-review.md)
- Rehearsed both real-image scan workflows in Chromium. Verified manual corrections, two saved scans, ten matching CSV rows, refresh, cancellation and the phone mode selector in an isolated database. All 60 Day 6 worktree tests passed. [Dashboard rehearsal](documentation/presentation-detector-review.md#dashboard-rehearsal)

### Day 6 IIMA retail shelf expansion

- Verified and extracted 281 IIMA v2 image-label pairs. The merged training split passed validation with 216 images and 1,908 boxes. Kept the 14 development photos byte-identical and reviewed 12 independent test photos with 118 labeled units.
- Trained YOLO11n and YOLO11s. The frozen YOLO11s candidate matched 57 of 118 independent labels compared with 50 for current Crowded. Precision was 79.2% and recall 48.3%. The regression from 12 to 10 Pepsi matches blocked activation.
- Verified the two active modes and the isolated candidate in Chromium. Both browser runs agreed with the offline predictions and each verified two approved scans and ten CSV rows. Day 7 remains paused. [Full IIMA evidence](documentation/iima-retail-follow-up.md)

### Day 6 Enhanced Mode comparison

- Added Enhanced Mode as an experimental 800-pixel option alongside Standard and Crowded Shelf. Verified the checkpoint and backup. The original two-mode evaluation uses its original profiles and freeze record.
- Verified all three modes on the same photo in Chromium. All predictions matched the expected counts, and three confirmed scans stored three model versions with 15 matching CSV rows. Refresh, chart rendering, cancellation, and the phone selector worked. All 61 Day 6 worktree tests passed.
- Launched the local dashboard with a separate demo database and prepared the complete set of 12 credited evaluation photos for manual comparison. Deployment stays paused. [Comparison evidence](documentation/iima-retail-follow-up.md#experimental-local-comparison)
- [Data-focused evaluation](documentation/data-focused-evaluation.md#results-on-the-unchanged-development-photos)

### Day 6 single scan workflow and independent evaluation

- Verified 216 training images, 14 development images, and ten newly reviewed reference images with 42 visible units. Checked two additional candidate training files. Both remain outside the trained snapshot. Ran no new training.
- Evaluated increased resolution, automatic shelf sections, grid crops, and overlap-aware routing. The frozen automatic experiment matched 86 of 125 crowded development targets and five of 42 fresh test targets. Fresh count MAE was 1.06 versus 0.92 with Enhanced, so the dashboard uses the existing 800-pixel IIMA checkpoint for its one scan workflow.
- Chromium verified two real scans, corrections, two approved SQLite records, ten matching CSV rows, refresh, cancellation and the 390-pixel upload layout. All 64 local tests passed. The runtime dependency check passed.
- All ten comparison images and the CSV stay local in `outputs/day6/unified-study/fresh-results/`. Five-brand reliability on unseen shelves remains below the target. Day 7 deployment stays paused. [Day 6 evidence](documentation/automatic-shelf-evaluation.md)

### Day 6 independent presentation model selection

- Compared two pretrained non-YOLO detectors, two custom Faster R-CNN checkpoints, and DINOv2 brand classification. Prepared nine held-out photos with 103 units across all five classes. The split validator passed.
- Selected the IIMA YOLO11s and DINOv2 hybrid by development results, then confirmed 49 correct detections on new photos. Precision was 74.2%, recall was 47.6%, and counting MAE was 1.578 compared with 1.933 for the previous dashboard model.
- Integrated the checksum-verified classifier and its backup. The new model reproduced all nine frozen predictions. Two real browser scans verified corrections, ten CSV rows, SQLite integrity, refresh, cancellation and the narrow layout.
- All 67 tests passed in this checkout, and the runtime dependency check passed. Deployment stays paused. [Presentation model evidence](documentation/presentation-model-selection.md)

### Day 6 exact low-resolution shelf follow-up

- Reviewed the supplied 547 ? 365 JPEG in an isolated browser and verified both model stages. The dashboard matched 8 of 28 confirmed units and missed 20 in scored regions. Ambiguous areas stay outside the scores.
- Verified nine new licensed photos with 36 labeled products after excluding two reused scenes. The frozen overlapping-view candidate returned identical boxes in the new tests. The production model and weights stay active.
- Added a low-resolution review notice. Chromium verified it on the attachment and cancelled the diagnostic scan. Two separate workflow scans verified SQLite and CSV. All 67 tests and the runtime dependency check passed. [Diagnostic and before-and-after comparison](documentation/low-resolution-shelf-diagnostic.md)

### Day 6 final packaging and missed-product follow-up

- Reviewed the original 678 by 452 JPEG, verified 42 individual units and reproduced the dashboard counts in Chromium. The active hybrid matched 26 units, including none of the eight confirmed Pepsi bottles on row two.
- Tested label-centered crop agreement and row-supported recovery on the development split. The frozen trial matched 70 rather than 64 units across 18 independent regression photos. It worsened one holdout and failed the development gate, so the hybrid and backups remain active.
- Clarified the multipack counting rule in the review. The exact-photo review was cancelled, and separate test approvals proved SQLite and CSV agreement. All 67 tests and the runtime dependency check passed. Day 7 deployment remains pending approval. [Diagnostic report](documentation/packaging-follow-up.md)

## Day 7 reproducible deployment preparation

- The project owner approved merging Day 5 and Day 6. GitHub main and local main were synchronized at `bd0cb9f877d098a384d5cf71bacfe57009531f65` after successful checks. The Day 7 implementation has a separate branch.
- Prepared TLS-enforced PostgreSQL support, separate schema initialization and a restricted runtime role. Hosted reviewer access requires a verified, allowlisted Google identity. Local SQLite and the approved single-scan workflow are preserved.
- Verified the unchanged YOLO11s and DINOv2 checkpoint files by size and SHA-256. Added authenticated download and verification from a pinned artifact revision. No model checkpoints or datasets were committed.
- Rehearsed real-image inference, human corrections, history, cancellation, a phone viewport, and reports in Chromium. Two approved scans persisted across a local app restart. Ten CSV rows matched SQLite. The single-photo local cold run took 9.23 seconds. The median of three warm runs was 1.29 seconds, with about 619 MiB peak sampled process memory.
- The public URL, real provider credentials, live model download, hosted sign-in and hosted restart checks await approval and account access. [Hosting assessment and release requirements](documentation/deployment.md)

### Day 7 source release and local pilot decision

- The owner approved GNU AGPL v3 for the original source and authorized merging [Day 7 PR #12](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/12) after checks. The project includes the license text, third-party credits and a hosted source link.
- Verified the final 216-image training snapshot, including 20 SKU-110K sample files from 16 groups and a retained CC BY-NC Flickr crop. The frozen detector and brand head both use this training lineage. Both primary files and backups matched their recorded SHA-256 digests.
- The owner confirmed Streamlit sign-in and chose the local-only pilot while checkpoint public distribution rights remain unresolved. Hosted PostgreSQL, Google sign-in, model downloads and persistence still require a live verification after approval. [Release review and evidence](documentation/model-licensing.md)

### Day 7 release-cleared training

- The owner authorized a separate free cloud candidate. The checkout starts from the approved Day 7 implementation on `main`. The current hybrid files and backups stay local.
- Built and validated an allowlisted snapshot of 118 training and 23 validation images. All five classes appear in both partitions. The split uses 87 training and 10 validation scene groups. Restrictive and synthetic sources are excluded. [Dataset provenance and training procedure](documentation/cloud-pilot.md)
- Trained YOLO11n from the checksum-verified official base. Exact and visual hash checks raised no alerts across 8,319 comparisons between retained and excluded inputs. The 18-image regression matched 53 of 139 products with the release model and 64 with the existing hybrid. The cloud model had lower counting accuracy and a faster median CPU scan. The owner approved it for supervised cloud use after final checks. [Metrics and frozen settings](documentation/cloud-pilot.md#measured-comparison) [PR #13](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/13)
- Verified the release model through real local browser uploads, approved corrections, the phone viewport, cancellation, refresh, and ten CSV rows matching two SQLite scans after restart. The existing local pilot and model backups remain available. Hosted artifact publication, Google sign-in, database credentials, and live URL verification are pending.

- Published the authorized Day 7 model as a public GitHub Release asset outside Git history. An anonymous download matched the 5,478,426-byte checkpoint and its SHA-256. The Free database project and hosted sign-in are being configured. [Published model](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/releases/tag/day7-cloud-model-v1)

### Day 7 first cloud launch

- Verified the hosted application services against the restricted Neon Free role over TLS. Loaded the checksum-verified public model from a fresh cache and ran inference with the real backend. Inventory history was unchanged by that check.
- Configured Google sign-in for the single approved test account. Saved the provider settings in Streamlit secrets and submitted the deployment from `main` using Python 3.11.
- Streamlit's first build reached the entry file but failed at `import app.hosting`. Reproduced the missing `app` package with an isolated Python import path. The entry file now adds the repository root before it imports project code. CI exercises the same import-path conditions on the hosted sign-in screen. Hosted login, inventory updates, mobile layout, CSV, and restart verification remain pending.

### Day 7 live pilot verification

- Merged [PR #15](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/15) after six checks passed. The new `main` passed all three checks. Verified the public sign-in page and the read-only access gate, then completed an approved Google sign-in in Edge.
- Fixed the PostgreSQL connection by making the runtime use Streamlit's Linux CA bundle, with certificate and hostname verification still enabled. The dashboard opened and produced annotated detections using `retail-yolo11n-release-v1` on the uploaded image.
- Used the approved backend and a licensed reference photo to verify a real Neon snapshot. Saved five visible units after count correction. A repeat approval kept one record. Low-stock and out-of-stock rules, the five-row CSV, and an independent database reconnection passed. [Hosted verification](documentation/deployment.md#verified-live-pilot)
- After the owner-approved reboot request, the browser reconnected and displayed the same scan in History and Reports. The report showed the corrected units and stock badges. The reports controls were present in a 516-pixel browser window. The browser file download still needs a check on the hosted app.

### Day 7 repository overview

- Verified the public GitHub description and website field point readers to the supervised pilot. The README now opens with the live demo, explains reviewer access, and links to setup, deployment, dataset provenance, and measured model limitations.
- Rendered Dashboard and Reports in Chromium using a copy of the approved rehearsal database. The screenshots show the stock chart and corrected-count report. [Repository overview](README.md) [Day 7 issue](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/issues/11)

### Day 8 university implementation notebook

- Executed all 11 code cells and saved six figures. Both frozen profiles reproduced the recorded comparison totals on 18 held-out photos and 139 labeled units. Displayed the original 12 training epochs and verified the output in Chromium. [Implementation notebook](submission/Smart_Retail_Inventory.ipynb)
- Confirmed the public YOLO11n download and inference in a clean checkout with no local dataset or private checkpoints. That run still produced charts, predictions, reviewed SQLite records, stock statuses, and CSV rows. Optional model training was skipped in both runs.
- Reviewed the notebook's visible outputs and embedded evidence. Published examples are credited CC BY 4.0 previews. The notebook uses a fresh temporary SQLite database and holds no connection settings for the live app. [Day 8 issue](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/issues/18)

### Day 8 final academic revision

- Finalized the standalone notebook with the core project implementation inline, clickable contents, academic references, metric formulas, and architecture and methodology diagrams. The instructor copy and original backup are local. The existing GitHub notebook contains the same technical work with a project-only cover.
- Executed 16 cells in a clean Python 3.11 environment. Verified both frozen checkpoints on all 18 reference images, the reviewed training and validation split, and a temporary SQLite approval and reporting workflow. Saved seven figures and checked 16 navigation links. Chromium rendered the notebook and followed an evaluation link.
- Reran a renamed file with no repository imports, no private datasets, and no hybrid checkpoints. The public release model, embedded evidence, figures, and inventory example ran successfully. The original 12 training epochs are recorded evidence. [Implementation notebook](submission/Smart_Retail_Inventory.ipynb) [Existing review](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/19)
