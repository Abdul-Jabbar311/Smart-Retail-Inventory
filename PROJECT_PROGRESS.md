# Project progress

| Day | Outcome | Status | Evidence / issue / PR | Next action |
|---|---|---|---|---|
| 1 | Independent workspace and GitHub | Complete | Isolated workspace and first push to `main` verified. | Await approval to begin Day 2. |
| 2 | Data and splits | Pending | — | Confirm scope. |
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
