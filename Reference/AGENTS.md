# Smart Retail Inventory • Eight-day implementation plan

**AI-Based Smart Retail Inventory Management Using Deep Learning and Computer Vision**

This is the project guide for the student and Codex. Work through one approved stage at a time in Windows PowerShell in Cursor. Reading this plan does not authorize implementation, publication or spending.

## Start here every session

1. Confirm the exact working folder before listing anything. Work only in the approved Smart-Retail-Inventory root. Never inspect, modify or reuse another university project, its environment, Git configuration, branches, remotes or chat. Never scan sibling folders or initialize Git in a parent. Stop on a wrong path, redirected folder, unexpected Git configuration or ambiguous ownership.
2. Read this file and, if present, PROJECT_PROGRESS.md. Verify the current stage against actual files, local Git state after repository verification, tests and GitHub evidence. Preserve existing work. Never repeat a completed stage solely because a new chat started.
3. Explain the next command in plain English before running or presenting it. Give one command at a time. In guided mode wait for its result. If authorized to execute, report the result. Wait for confirmation at each checkpoint and before advancing a day.
4. Ask before editing existing files, overwriting, deleting, merging, publishing, sharing data or using paid resources. Describe affected paths first. Never force-push, reset work, kill unrelated processes, alter global Git settings or relax system security policies. Never print or request credentials. Use browser authentication and the host's secret manager.
5. Teach briefly after each stage. Explain what changed, why it matters, how to verify it and one viva question. Update the progress log with permission. A plan, screenshot of code or attempted command alone never proves success.

**Starting evidence** — The student's PowerShell showed the correct folder and an empty listing including hidden items before this guide was added. Python, Git, remote ownership, deployment and model results remain unverified. Recheck live state. Keep local machine details in chat or ignored notes.

## Delivery target and assumptions

The eight days include setup. Finish the Day 1 GitHub checkpoint before any model or application work. This schedule assumes access to suitable images, a training environment and hosting accounts. Check the university rubric on Day 2. The scope below is a proposed student prototype, not a claim about university requirements.

**Demo story** — A shopkeeper selects a shelf, uploads one clear photo, sees labeled boxes and counts, corrects missed products, confirms the scan, reviews low-stock alerts and exports a CSV. A second scan updates the same shelf without adding the previous count again.

| Decision | Proposed approach |
|---|---|
| Scope | One store, one shelf per scan, three visually distinct packaged products. Expand to five only after the full workflow works. |
| Vision | Fine-tune a small pretrained YOLO detector using labeled images. Use OpenCV or Pillow for decoding and annotation. Run inference on CPU. |
| Application | Python 3.11 if supported by the selected packages and host. Streamlit UI calling tested Python services. No separate API required for this scope. |
| Storage | Local SQLite for development. Use a dedicated hosted PostgreSQL database for durable deployment via SQLAlchemy. Use synthetic demo data. |
| Delivery | One GitHub repository named Smart-Retail-Inventory, default branch main, GitHub Actions checks, Streamlit Community Cloud deployment. |
| Outside the eight-day target | Live CCTV, POS integration, automatic purchasing, forecasting, multi-store access and mobile apps. |

A photo measures **visible units**. Hidden stock, items behind the front row and backroom quantities cannot be inferred reliably. Use product names only when labels support those identities. A bottle detector alone cannot identify a specific brand. Keep original predictions separate from human corrections.

## Day 1 — Independent workspace and first push

**Outcome** — A clean, verified repository on GitHub with its own Python environment. No application or YOLO code today.

### 1A • Read-only checks

Use each row separately. Stop if anything unexpected appears.

| Purpose | PowerShell command |
|---|---|
| Confirm the agreed absolute project path | `Get-Location` |
| Verify this directory is not a link or junction | `(Get-Item -LiteralPath . -Force).Attributes` |
| Inspect only the current folder, including hidden entries | `Get-ChildItem -Force` |
| Check for Git overrides by name only | `(Get-ChildItem Env:GIT_*).Name` |
| Check Python availability | `python --version` |
| If necessary, list Python launcher versions | `py -0` |
| Verify Git is installed | `git --version` |

A newly added AGENTS.md is expected. If the attributes include ReparsePoint or the folder is a link, Git paths are overridden, an unexpected .git exists or the parent is known to be a repository, stop and establish isolation. Do not run Git discovery from an uninitialized folder. Verify the student's separate Cursor window visually without accessing the other project.

**Checkpoint A** — Confirm the root, contents, interpreter choice and Git availability. If needed, resolve missing tools first.

### 1B • Isolated Python and skeleton

- Create a new environment only when .venv is absent. With the verified Windows launcher use `py -3.11 -m venv .venv`. If the verified python command already selects the intended interpreter, use `python -m venv .venv` instead. Run only one creation command.
- Activate it in PowerShell with `.\.venv\Scripts\Activate.ps1`. If blocked, use `.\.venv\Scripts\python.exe` directly for every Python command. Do not change system policy.
- Confirm the interpreter with `python -c "import sys; print(sys.executable); print(sys.prefix != sys.base_prefix)"` using that direct executable if necessary. Expect the project .venv path and True. Select that interpreter in the ML workspace only. Use `python -m pip` through this interpreter. Use `deactivate` to leave an activated environment.
- With permission create only missing files. Start requirements.txt with a comment explaining that runtime pins follow compatibility testing. Create README.md with title, purpose, setup status and scope. Create PROJECT_PROGRESS.md using the template below. Keep the guide at the root.
- Create the following folders. Use short README files or .gitkeep in empty tracked folders. Recreate ignored directories on demand.

| Path | Purpose |
|---|---|
| app/ | Image validation, inference service, inventory rules and database access |
| frontend/ | Streamlit entry point and dashboard components |
| model/ | Training, evaluation, class map and model manifest, excluding weight files |
| dataset/ | Local images, annotations and splits, excluded from Git |
| notebooks/ | Optional exploration and training notes with outputs cleared |
| outputs/ | Local predictions, reports and temporary exports, excluded from Git |
| tests/ | Unit, integration and smoke tests using synthetic fixtures |
| documentation/ | Requirements, architecture, data card, results, deployment guide and viva notes |

Create .gitignore before staging. Start with these patterns and review new artifacts every day.

```gitignore
.venv/
venv/
__pycache__/
*.py[cod]
.pytest_cache/
.ruff_cache/
.ipynb_checkpoints/
.env
.env.*
!.env.example
.streamlit/secrets.toml
*.pem
*.key
*.db
*.db-*
*.sqlite*
dataset/
outputs/
runs/
weights/
checkpoints/
uploads/
*.pt
*.pth
*.onnx
*.safetensors
*.engine
*.h5
*.zip
*.log
.vscode/
.idea/
.DS_Store
Thumbs.db
```

**Checkpoint B** — Verify the interpreter, all eight folders and ignore rules. Show the proposed public files. Do not include private paths, personal notes, raw photos or access details.

### 1C • Initialize Git and verify GitHub

1. Reconfirm the path and absence of .git. Initialize only here with `git init -b main .`. If already initialized, verify ownership and skip initialization. Verify `git rev-parse --show-toplevel` matches the agreed root and `git rev-parse --absolute-git-dir` points to its own .git directory.
2. Check ignored examples with `git check-ignore -v .venv/ dataset/ outputs/ model/example.pt .env .streamlit/secrets.toml`. Confirm every example matches. Inspect `git status --short --ignored`. Review author privacy before committing. If required, set only the approved repository-local identity using git config --local.
3. Confirm the GitHub owner and exact repository name. Reuse the correct empty repository if present. Otherwise, after confirmation use [GitHub New](https://github.com/new), choose Smart-Retail-Inventory, use the full project title as description, confirm public visibility, and leave README, ignore template and license unselected. If the remote has commits, stop and compare histories with permission. Never overwrite existing work.
4. Check remote names with `git remote`. Only if origin is absent, substitute the verified owner in `git remote add origin https://github.com/OWNER/Smart-Retail-Inventory.git`. Confirm the safe URL with `git remote -v` for this newly added clean remote. For pre-existing remotes, redact credentials before displaying anything. Verify fetch and push destinations. Check remote refs with `git ls-remote origin`. Empty output is valid only with a successful exit.
5. Review only the intended files. Stage individually reviewed paths with `git add -- .gitignore AGENTS.md README.md PROJECT_PROGRESS.md requirements.txt app frontend model notebooks tests documentation`. Inspect `git diff --cached --name-status` and then `git diff --cached` locally. Stop if a secret or unintended file appears. Do not paste sensitive diffs into chat.
6. After approval create the baseline with `git commit -m "chore: initialize isolated retail inventory workspace"`. Confirm publication approval, then run `git push -u origin main`.
7. Compare `git rev-parse HEAD` with the SHA from `git ls-remote origin refs/heads/main`. Check `git status -sb`. Inspect the GitHub file list and default branch. Verify ignored files really are absent. Record the repository URL and commit in the next progress update.

**Checkpoint C** — Stop here. Require a verified first push and explicit approval to begin Day 2. Never start model work to bypass a GitHub blocker.

## Daily GitHub workflow • Days 2–8

- Track one outcome per day with an issue and acceptance checklist. Reuse an existing issue if appropriate. Keep the public text free of private details. Get approval for external writes.
- Begin from a verified clean main aligned with origin/main. Use `git switch main`, then `git pull --ff-only origin main`, then `git switch -c day-02/data` for Day 2. Use the matching branch below on later days. Resume existing work without recreating branches.
- Run the day's checks. Review `git status --short`, stage explicit files, review the staged diff, commit and push the named branch with upstream tracking. Open a pull request into main with issue link, changes, evidence, limitations and rollback instructions. Never invent URLs or test results.
- Wait for passing checks and approval before merging. Verify the resulting main SHA on GitHub. Keep main runnable once the UI exists. If blocked, record the exact pending action and do not claim the day is complete.

## Day 2 — Product definitions, data and reproducibility

**Branch** `day-02/data` • **Suggested commit** `docs: define shelf products and validate dataset splits`

- [ ] Confirm the grading rubric, deadline, compute access, image rights, product list, thresholds and deployment audience. Record decisions and success criteria in documentation/requirements.md. Confirm hosting access and model distribution rights early.
- [ ] Choose three visually distinct products available for photography. Assign stable IDs, display names and class indices. Take varied, permission-cleared photos with multiple counts, backgrounds, angles, glare, empty shelves and unrelated products. Avoid faces and sensitive information.
- [ ] Aim for 150–300 varied images if feasible. Treat this as a planning estimate. Record actual totals. Draw one bounding box per identifiable visible unit. Document partial visibility and exclusions. Validate class IDs, normalized coordinates, image readability, duplicate images and missing labels.
- [ ] Split by capture session or scene, roughly 70% training, 15% validation, 15% test. Keep near-duplicates together. Ensure all products occur in each split. Seal test labels from tuning. Save split rules, counts, seed and provenance in documentation/data-card.md. Keep actual data outside Git.
- [ ] Create separate training and development dependency lists, with compatible versions tested in isolated environments. Add a GitHub Actions workflow for clean installation and lightweight tests on pull requests and main. Use synthetic test inputs without credentials or downloads of private data.

**Pass when** the validator catches a deliberately invalid synthetic label, the real splits have no group overlap, class counts are documented and CI passes. If data or compute is insufficient, propose fewer classes or a permitted labeled dataset for approval. Do not invent examples or claim custom training.

## Day 3 — Train and select a detector

**Branch** `day-03/detector` • **Suggested commit** `feat: add reproducible detector training and validation`

- [ ] Document model source, license, environment, hardware and random seed. Choose a small pretrained YOLO variant compatible with the dataset and deployment plan. Obtain permission before uploading any data to an external notebook service.
- [ ] Build model/train.py and model/evaluate.py. Run a short training trial to verify class IDs, paths, losses and predictions. Estimate the full run time. Start the full run only after the trial succeeds.
- [ ] Compare a baseline and fine-tuned model on validation images using the same class mapping where applicable. Record epochs, preprocessing, image size, precision, recall, mAP@0.5 and mAP@0.5:0.95. Inspect false positives, missed items and double detections. Choose confidence and overlap thresholds using validation data only.
- [ ] Save a versioned checkpoint outside Git with a backup. Record its trusted source, SHA-256 digest, class order, thresholds and runtime requirements in model/manifest.json. Confirm a fresh CPU process can load it and annotate a validation image.

**Pass when** another run can reproduce the configuration, validation results are real and the selected checkpoint loads on CPU. If training runs late, continue independent inventory tests with clearly labeled synthetic detections after approval. Keep training marked pending.

## Day 4 — Inference and inventory rules

**Branch** `day-04/inventory` • **Suggested commit** `feat: turn reviewed shelf detections into stock snapshots`

- [ ] Build app/inference.py to validate JPEG/PNG input, decode safely, correct orientation, load the verified model, filter detections and return class, score, box and per-product counts. Reject corrupt or oversized files. Never use arbitrary uploaded model files.
- [ ] Build app/inventory.py and app/storage.py. Store products, shelf assignments, reorder thresholds, scan ID, timestamp, shelf ID, model version, predicted counts and approved counts. Keep original and corrected counts separately. Do not retain raw images by default.
- [ ] Require explicit review before saving. Show every expected product, including zeros. A failed inference must never create a zero-stock scan. Require explicit confirmation of a genuinely empty shelf. Reject negative or fractional counts.
- [ ] Store each confirmed scan once in a transaction. Use a unique scan ID to prevent double submission. The newest approved snapshot for a shelf replaces its displayed counts. Preserve history. If multiple shelves are later added, use only the latest snapshot per shelf.

| Approved count with threshold 3 | Expected result |
|---|---|
| 0 | Out of stock |
| 1 or 2 | Low stock |
| 3 or more | In stock |
| No approved scan | Unknown |

**Pass when** tests prove 5 followed by 2 displays 2, both scans remain in history, repeated confirmation adds no duplicate, cancelled scans change nothing and a failed write leaves no partial data.

## Day 5 — Dashboard and end-to-end workflow

**Branch** `day-05/dashboard` • **Suggested commit** `feat: add shelf review dashboard and CSV export`

- [ ] Create frontend/streamlit_app.py with a shelf selector, scan page, inventory summary and history. Keep logic in app/. Cache the verified model without sharing uploaded images between users.
- [ ] Show original and annotated images, confidence, product counts, editable corrected quantities, thresholds and a clear confirmation action. Flag uncertain results. Distinguish missing data, empty shelf and processing failure.
- [ ] Show total visible units, low-stock products, out-of-stock products and last confirmed scan time. Export a CSV with shelf, product, predicted count, confirmed count, status, model version and timestamp.
- [ ] Run from the root using `python -m streamlit run frontend/streamlit_app.py`. Walk through one normal photo, one correction, one empty shelf and one invalid upload. Check layout on a small screen. Prevent browser refresh from committing another scan.

**Pass when** a complete local run works without editing code, the dashboard matches the database and the exported CSV agrees with the last confirmed scan.

## Day 6 — Evaluation, CI and deployment rehearsal

**Branch** `day-06/quality` • **Suggested commit** `test: verify counting accuracy and deployment readiness`

- [ ] Freeze the model and thresholds before opening the held-out test set. Evaluate predictions before human corrections. Report test image count, per-class precision and recall, mAP, exact-count rate and count error. Include zero-count cases and challenging images.
- [ ] Calculate count MAE as the sum of absolute predicted-versus-true count differences divided by the number of image/product pairs. Example: true counts [3, 2, 0] and predictions [2, 2, 1] give MAE 2/3. This example is illustrative. Record measured results in documentation/evaluation.md.
- [ ] Measure cold start separately from typical warm inference on named hardware. Record sample size and median latency. Compare with the agreed Day 2 targets. Report missed targets honestly. If retuning, reserve fresh unseen data before claiming a new final score.
- [ ] Run `python -m pytest -q` and `python -m pip check` separately. Cover invalid files, missing model, missing database, zero counts, correction history, duplicate submissions, CSV and threshold boundaries. Run database integration tests against a dedicated test database.
- [ ] Confirm CI installs from a clean checkout. Test deployment dependencies on Linux CPU. Keep runtime packages in requirements.txt and training tools out of the deployment. Rehearse model download, checksum validation and restart recovery.

**Pass when** checks are green, the report contains measured results and limitations, and the deployment candidate starts cleanly. Keep one day for deployment fixes.

## Day 7 — Deploy and verify online

**Branch** `day-07/deploy` • **Suggested commit** `chore: configure cloud deployment and persistence`

1. Confirm publication rights, hosting access, audience and costs. Use a dedicated database with restricted credentials. Create tables through a reviewed, non-destructive migration. Use an isolated demo database. Require access control for shared writes. For an anonymous public demo, keep edits session-only and label them temporary.
2. Store the approved model in a versioned artifact location outside Git. Use a fixed trusted source and verify the recorded checksum before loading. Avoid logging signed links. On failure show an unavailable state and prevent writes.
3. After review and merge, open [Streamlit Community Cloud](https://share.streamlit.io/). Choose the verified GitHub repository, main and frontend/streamlit_app.py. Match the tested Python version. Set database and artifact credentials through deployment secrets only. Confirm deployment approval before publishing.
4. Inspect build and runtime logs with secrets redacted. Test the URL from a second browser. Verify model loading, an approved test photo, count correction, alert, export, access restrictions and persistence after restart for authorized users. Ensure sessions do not expose each other's uploads.
5. Record the URL, deployed SHA, model version, database schema version and smoke-test results in documentation/deployment.md. Document recovery by redeploying a known-good revision with its matching model and compatible schema. Obtain approval before rolling back.

**Pass when** the intended audience can access a working hosted app and authorized records survive a restart. If the host cannot run the model, try a smaller validated CPU runtime or propose an alternate host. A local recording is a demo backup. Mark online deployment blocked until a live test passes.

## Day 8 — Final release, submission and viva

**Branch** `day-08/submission` • **Suggested commit** `docs: publish reproducible setup and final evaluation`

- [ ] Rehearse setup from a clean checkout in an approved isolated location or CI. Verify documented commands, dependency pins, artifact recovery, tests and the live app. Keep the existing local workspace intact.
- [ ] Finish README.md with objective, screenshots approved for public use, architecture, installation, run/test commands, model access, dataset rights, measured results, limitations and demo URL. Include a project report, data card, training record, test evidence, deployment guide and references in documentation/.
- [ ] Prepare a short slide deck and a backup demo recording. Show the problem, data, model, inventory rules, measured errors, limitations and next steps. Confirm university submission format before exporting.
- [ ] Review the final pull request and CI. After approval merge into main, verify deployment again, review tracked files and history for sensitive artifacts, and create an approved v1.0.0 tag and GitHub release on the verified commit. Do not attach private data or unlicensed weights.
- [ ] Provide repository, release and deployment links, final SHA, model digest, test summary, report location, known limitations and any pending items. Never label a blocked deliverable complete.

**Three-minute demo** — Open the hosted app. Upload a mixed shelf photo. Explain one detection. Correct a missed item and save. Scan the same shelf with fewer units. Show a low-stock alert, history and CSV. Explain why repeated scans do not inflate stock. Finish with one real failure case and a measured result.

**Viva practice** — Why detection instead of classification? How did you prevent data leakage? What does count MAE measure that mAP does not? Why require manual review? What happens when a model download fails? How does inventory survive a restart?

## Progress log template

Create PROJECT_PROGRESS.md on Day 1. Keep this plan stable and put changing status in the log. Use Pending, In Progress, Blocked or Complete. Record evidence only after verification. Reference a previous commit or use the PR link to avoid trying to include a commit's own SHA inside it.

| Day | Outcome | Status | Evidence / issue / PR | Next action |
|---|---|---|---|---|
| 1 | Independent workspace and GitHub | In Progress | Student verified path and empty folder before guide | Recheck root, then Python |
| 2 | Data and splits | Pending | — | Confirm scope |
| 3 | Trained detector | Pending | — | Verify dataset |
| 4 | Inventory service | Pending | — | Test snapshots |
| 5 | Dashboard | Pending | — | Run full workflow |
| 6 | Evaluation and CI | Pending | — | Freeze candidate |
| 7 | Online deployment | Pending | — | Verify hosting |
| 8 | Release and viva | Pending | — | Rehearse submission |

At each handoff record branch, last verified SHA, changed paths, checks and results, decisions, blockers, approvals and exactly one next action. Keep credentials and personal paths out of this log.

## Reference links

- [GitHub • Publish locally hosted code](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)
- [Python • Virtual environments](https://docs.python.org/3/library/venv.html)
- [Ultralytics • Training](https://docs.ultralytics.com/modes/train/) and [validation](https://docs.ultralytics.com/modes/val/)
- [Streamlit • Repository layout](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/file-organization) and [deployment](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
