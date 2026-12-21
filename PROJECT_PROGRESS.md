# Project progress

| Day | Outcome | Status | Evidence / issue / PR | Next action |
|---|---|---|---|---|
| 1 | Independent workspace and GitHub | Complete | Isolated workspace and first push to `main` verified. | Continue on Day 2. |
| 2 | Data and splits | Blocked on shelf data | Audited 2,611 images, checked 20 classes, and shortlisted six products. Synthetic tests and CPU dependency checks passed. [Issue #1](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/issues/1) [Draft PR #2](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/2) | Obtain permission-cleared shelf photos with verified capture groups and validate the splits. |
| 3 | Trained detector | Pending | — | Verify dataset. |
| 4 | Inventory service | Pending | — | Test snapshots. |
| 5 | Dashboard | Pending | — | Check the review workflow. |
| 6 | Evaluation and CI | Pending | — | Freeze the candidate. |
| 7 | Online deployment | Pending | — | Verify hosting. |
| 8 | Release and viva | Pending | — | Rehearse submission. |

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
- **Remaining data work.** Verify the exact demo packages and permission for new, grouped shelf photos. Build and validate an approximately 70/15/15 group split when suitable data is available. The shortlist, assessment targets, compute, and hosting assumptions remain provisional while the university rubric and access are pending. [Requirements](documentation/requirements.md)
- **GitHub.** GitHub Actions passed dependency installation, `pip check`, and synthetic tests on the Day 2 branch. The authenticated repository owner opened the tracking issue and the draft from `day-02/data` into `main`. [Passing synthetic checks](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/actions/runs/50823141000) [Day 2 issue](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/issues/1) [Draft pull request](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/2)
