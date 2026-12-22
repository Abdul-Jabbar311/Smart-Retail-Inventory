# Day 3 detector training

## Model and execution environment

Day 3 uses Ultralytics YOLO11n, the nano detector, initialized from its official COCO checkpoint. Transfer learning lets the model reuse general visual features and learn our five brand labels. The COCO box labels do not identify these brands. The two-epoch model is the five-class baseline for a like-for-like validation comparison. [YOLO11 model guide](https://docs.ultralytics.com/models/yolo11/) [Official checkpoint release](https://github.com/ultralytics/assets/releases/tag/v8.3.0)

The official weight file is 5,613,764 bytes. Its SHA-256 is in [the training configuration](../model/detector-config.json). GitHub's release asset metadata supplied the file size but no publisher digest, so the recorded hash fingerprints the copy received from that official link. Ultralytics documents AGPL-3.0 terms for YOLO11 and derived weights. This day uses local training and keeps all checkpoints outside Git. Review the applicable terms and dataset rights before publishing weights or hosting the application. [Ultralytics licensing](https://www.ultralytics.com/license)

The local Windows run uses four threads on an Intel Core i7-1165G7 (four cores, eight logical processors, 7.7 GiB RAM). The separate environment has Python 3.11.18, PyTorch 2.12.0+cpu, TorchVision 0.27.0+cpu, and Ultralytics 8.4.251. The CPU package and non-maximum suppression checks passed. The laptop has Intel Iris Xe graphics. A Colab GPU can help with longer runs. Free GPU availability and session limits vary. Local execution keeps the existing dataset in the workspace. [Google Colab resource limits](https://research.google.com/colaboratory/faq.html#resource-limits)

## How to reproduce the runs

Run these PowerShell commands individually from the project root. Use new run names for repeats so the earlier evidence stays available.

~~~powershell
.\.venv\Scripts\python.exe -m venv outputs\day3\venv
.\outputs\day3\venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-train.txt
.\outputs\day3\venv\Scripts\python.exe -m pip check
~~~

Place [YOLO11n from the official release](https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.pt) at `weights/day3/yolo11n.pt`. The training command verifies the file hash before loading it. The dataset must match the [Day 2 data card](data-card.md#verified-online-only-split).

~~~powershell
.\outputs\day3\venv\Scripts\python.exe -m model.train --trial
.\outputs\day3\venv\Scripts\python.exe -m model.evaluate trial
.\outputs\day3\venv\Scripts\python.exe -m model.train
.\outputs\day3\venv\Scripts\python.exe -m model.evaluate fine-tune
.\outputs\day3\venv\Scripts\python.exe -m model.train --profile head-only
.\outputs\day3\venv\Scripts\python.exe -m model.evaluate head-only
~~~

The trial verifies that YOLO reads the labels and runs training and validation. The full run starts again from the same official checkpoint. It uses 416-pixel input, batches of eight, seed 42, and a 32-epoch limit with eight epochs of early-stopping patience. The first ten model blocks stay frozen. Light color and position changes add variety. The training options turn off image flips, mosaics, and mixup to preserve recognizable package text and shelf layouts. The head-only profile freezes the first 23 blocks and lowers AdamW's starting learning rate to 0.00035. It has a 24-epoch limit and six epochs of patience. It is a single follow-up to check whether keeping more pretrained features helps on real shelves. Every run records parameters and separate image-and-label hashes for training and validation in `training.json`. The generated development YAML contains only those two splits.

## How to read the measurements

The seven validation images come from five real shelf scenes and contain 18 labeled units. Ultralytics computes mean precision, recall, and mAP from the confidence curves. The threshold comparison separately counts one matching prediction per real product, of the same brand and with at least 50% box overlap. It checks confidence thresholds from 0.05 to 0.85 at suppression IoUs of 0.45, 0.60, and 0.70. It compares suppression within each brand with suppression across brands. Across-brand suppression can remove two overlapping labels assigned to one bottle, and it can also remove a nearby product if their boxes overlap. It ranks settings by F1, then by counting MAE. Counting MAE averages the absolute difference between predicted and labeled counts over all image and brand pairs, including brands absent from a shelf. The final test split is reserved for Day 6. [Ultralytics validation guide](https://docs.ultralytics.com/modes/val/)

## Measured results

All three checkpoints used the same seven validation photos and 18 labeled products. The table reports Ultralytics' mean precision and recall from the precision–recall curves. The same 416-pixel input and validation settings were used for every checkpoint.

| Run | Epochs | Local CPU time | Precision | Recall | mAP@0.5 | mAP@0.5:0.95 |
|---|---:|---:|---:|---:|---:|---:|
| Two-epoch trial | 2 | 42.85 s | 0.338 | 0.050 | 0.081 | 0.045 |
| Standard fine-tune | 14 | 202.05 s | 0.503 | 0.157 | 0.109 | 0.073 |
| Head-only fine-tune | 19 | 219.98 s | 0.781 | 0.100 | 0.206 | 0.129 |

The trial verified the class map, labels, finite losses, and saved predictions. It put a 32-epoch CPU run at roughly ten minutes. The standard run stopped after 14 epochs, with its best training-time validation score at epoch 6. The head-only run stopped after 19 epochs and peaked at epoch 13. Running both on the available CPU took about three to four minutes per run. No Colab runtime or data transfer was needed.

The following scores are at each checkpoint's validation-selected settings. A match requires the correct brand and at least 0.50 overlap with an unused labeled box.

| Run | Confidence | Suppression IoU | Suppress overlapping boxes | Matches / extras / misses | F1 | Count MAE |
|---|---:|---:|---|---:|---:|---:|
| Two-epoch trial | 0.65 | 0.60 | Within each brand | 4 / 38 / 14 | 0.133 | 1.314 |
| Standard fine-tune | 0.30 | 0.45 | Across brands | 4 / 10 / 14 | 0.250 | 0.457 |
| Head-only fine-tune | 0.20 | 0.45 | Across brands | 4 / 20 / 14 | 0.190 | 0.914 |

## Selected checkpoint and limits

The standard fine-tune is the counting pilot. It had the best F1 and lowest count error at its chosen settings. The head-only run ranked boxes better across confidence levels and had the highest mAP. At its chosen cutoff it matched the same four units and made twice as many false detections. The model manifest freezes confidence at 0.30 and overlap suppression at 0.45 across brands.

The counting pilot matched both Fanta bottles in the Pellworm crop and left the juice-only photo empty. It missed the 7UP bottle in another crop, confused the Pepsi cans with Coca-Cola, and labeled some Coca-Cola bottles as Fanta. The 0.457 count MAE averages 16 units of absolute error over 35 image and brand pairs, including the many pairs where a brand was absent. The pilot matched just 4 of 18 labeled boxes. Reliable five-brand counting remains unproven. Manual review is needed for this prototype. The final test stays reserved for Day 6. [Pellworm source and photo license](https://commons.wikimedia.org/wiki/File:Soda_bottle_shelf.jpg)

A fresh CPU process loaded the versioned weights and saved two Fanta boxes in `outputs/day3/cpu-count-validation-smoke.jpg`. The primary checkpoint and its same-workspace backup matched the SHA-256 in [the model manifest](../model/manifest.json). The validation reports and training logs stay under `outputs/day3/`. The locally resolved dependencies are recorded in `outputs/day3/environment-freeze.txt`. Both weights and images stay outside Git.
