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

A fresh CPU process loaded the versioned weights and saved two Fanta boxes in `outputs/day3/cpu-count-validation-smoke.jpg`. The primary checkpoint and its same-workspace backup matched the SHA-256 in [the v1 baseline manifest](../model/baseline-manifest.json). The validation reports and training logs stay under `outputs/day3/`. The locally resolved dependencies are recorded in `outputs/day3/environment-freeze.txt`. Both weights and images stay outside Git.

## Day 3 performance follow-up

The original model's 28 to 33 training boxes per class looked reasonably balanced. The source mix was the larger gap. Only four training crops were real shelves, and the set had no explicit negative images. The original checkpoint sometimes labeled Pepsi cans as Coca-Cola and generated competing brand boxes for one bottle. On the seven validation images the narrowest labeled box still spans about 70 pixels at 416 input size. Several original crops have little native detail, so a larger input cannot recover the missing package text.

The follow-up kept the original counting checkpoint, backup, and validation inputs. It first compared 320, 416, 512, and 640 pixel inference on the same saved model. It then compared two new runs from the same pretrained YOLO11n. Both new runs use a lower learning rate (0.0006), slightly wider brightness and crop variation, mild perspective change, and a 20% chance of mosaic early in training. They keep color shifts small, disable mirroring, and use early stopping. The second run adds reviewed photos, negatives, and training composites. [Data audit and source details](data-card.md#day-3-context-training-snapshot)

### Reproduce the comparison

The original Day 3 environment and source ingredients must be present locally. The snapshot builder checks the source file hashes listed in `model/shelf-context-sources.json`. It creates a new local snapshot and refuses to replace an existing one.

~~~powershell
.\outputs\day3env\Scripts\python.exe -m model.evaluate fine-tune --imgsz 512 --name compare-baseline-512
.\.venv\Scripts\python.exe -m model.prepare_training_context
.\.venv\Scripts\python.exe -m model.validate_dataset dataset\shelf-context-v2 --class-count 5 --development-only
.\outputs\day3env\Scripts\python.exe -m model.train --profile shelf-context --name augment-control
.\outputs\day3env\Scripts\python.exe -m model.evaluate augment-control
.\outputs\day3env\Scripts\python.exe -m model.train --profile shelf-context --dataset shelf-context-v2 --name context-data
.\outputs\day3env\Scripts\python.exe -m model.evaluate context-data
~~~

Use a new `--name` for repeated runs. Use the original validation set for comparison. This followed the same one-to-one matching rule and pre-existing confidence and overlap grid. The seven validation images influenced checkpoint selection. Their results show development progress and leave final generalization to Day 6.

### Follow-up measurements

Each row uses the same seven validation photos and 18 visible products. Precision, recall, F1, and counting error are measured at that row's confidence and overlap settings. mAP summarizes detections across confidence settings.

| Run | Pixels | Precision | Recall | F1 | mAP@0.5 | mAP@0.5:0.95 | Count MAE | Matches / extras / misses |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 416 | 0.286 | 0.222 | 0.250 | 0.109 | 0.073 | 0.457 | 4 / 10 / 14 |
| Baseline resize | 320 | 0.400 | 0.111 | 0.174 | 0.072 | 0.041 | 0.543 | 2 / 3 / 16 |
| Baseline resize | 512 | 0.400 | 0.111 | 0.174 | 0.134 | 0.053 | 0.371 | 2 / 3 / 16 |
| Baseline resize | 640 | 0.133 | 0.111 | 0.121 | 0.053 | 0.012 | 0.600 | 2 / 13 / 16 |
| Augmentation and lower learning rate | 416 | 0.244 | 0.556 | 0.339 | 0.399 | 0.218 | 1.057 | 10 / 31 / 8 |
| Augmentation and lower learning rate | 512 | 0.375 | 0.333 | 0.353 | 0.296 | 0.179 | 0.629 | 6 / 10 / 12 |
| Expanded data, best F1 | 416 | 0.296 | 0.444 | 0.356 | 0.490 | 0.220 | 0.543 | 8 / 19 / 10 |
| Expanded data, best F1 | 512 | 0.286 | 0.556 | 0.377 | 0.453 | 0.166 | 0.657 | 10 / 25 / 8 |
| Expanded data, selected counting settings | 416 | 0.385 | 0.278 | 0.323 | 0.490 | 0.220 | 0.429 | 5 / 8 / 13 |

The augmentation run stopped at 15 epochs and took 252.28 seconds on the local CPU. It found ten products at 416 pixels but made 31 false detections. The 93-image run stopped at 12 epochs, peaking at epoch 5, and took 326.24 seconds. On the same 416-pixel evaluation it reached 0.490 mAP@0.5. The 512-pixel setting added matches at a lower confidence but increased count error.

The counting candidate uses 416 pixels, a 0.45 confidence cutoff, and across-brand overlap suppression at 0.45. It matched one more product and made two fewer false detections than v1. The total absolute count error fell from 16 to 15 across 35 image and brand pairs. The versioned v2 weights and backup match the new manifest. The v1 file, backup, and manifest are preserved. [Counting candidate manifest](../model/manifest.json) [v1 baseline](../model/baseline-manifest.json)

In the fresh CPU check on Wilfredor's shelf photo, v2 matched a Sprite can and a Coca-Cola can. It also drew a duplicate Coke box and missed two other labeled cans. It left the juice-only validation shelf empty, but it still failed to match any Pepsi at the selected cutoff. The small, reused validation set and the limited supply of genuine Pepsi, Sprite, and 7UP training photos mean the observed improvement needs independent confirmation on Day 6. [Shelf photo and credit](https://commons.wikimedia.org/wiki/File:Soft_drink_shelf_2.jpg)
