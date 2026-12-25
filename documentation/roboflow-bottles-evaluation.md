# Day 6 Roboflow bottle expansion

## Archive and label audit

The supplied ZIP is Soft Drinks Bottles v12 by Soft Drink. Its metadata and publisher page list CC BY 4.0. The ZIP contains 247 JPEGs, 247 labels, and three metadata files. All ZIP entries passed their integrity checks. The export contains one training split and reports no export-time augmentation. The archive SHA-256 is `5bbd3161eab5503506b372b72c3d851dc3e14f56b8ae763e7c6fe24efc3c5b7d`. [Publisher](https://universe.roboflow.com/soft-drink/soft-drinks-bottles-vsyco), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

The labels are polygon outlines. A polygon traces an item's visible shape. The audit checks each class ID, coordinate, and polygon area, then takes the smallest rectangle that encloses it. This produces ordinary YOLO detection boxes while keeping the original archive intact.

| Brand | Project ID | Roboflow source IDs and variants | Source photos | Source boxes | Merged training photos | Merged training boxes | Merged small boxes |
|---|---:|---|---:|---:|---:|---:|---:|
| Coca-Cola | 0 | 2, 3, 4 (`coca_cola_c`, `coca_cola_gb`, `coca_cola_pb`) | 160 | 682 | 92 | 450 | 98 |
| Pepsi | 1 | 17, 18 (`pepsi_gb`, `pepsi_pb`) | 71 | 186 | 87 | 405 | 97 |
| Sprite | 2 | 23, 24 (`sprite_gb`, `sprite_pb`) | 148 | 487 | 94 | 357 | 35 |
| Fanta | 3 | 7, 8, 9 (`fanta_a_pb`, `fanta_gb`, `fanta_o_pb`) | 121 | 377 | 82 | 310 | 77 |
| 7UP | 4 | 0, 1 (`7up_gb`, `7up_pb`) | 68 | 229 | 85 | 235 | 13 |

One photo can contain several brands. The 247 source photos include 223 with at least one labeled target and 1,961 mapped source boxes before visual selection. Small boxes occupy less area than a 32 × 32 pixel square after resizing the photo to a 640-pixel long side.

## Scene review and leakage checks

- Reviewed full contact sheets and enlarged selected labels, including small and partly hidden bottles. Excluded excessive repeats, rotated views with shifted annotations, visibly incomplete rows, and shelves with recognizable cans absent from source labels. Removed a Mojo bottle labeled Coca-Cola from selected photo 217. The five brand IDs stay consistent with the products in the dashboard.
- The file and decoded-image hashes found zero exact duplicate pairs in this ZIP. The 256-bit difference hash flagged three close pairs at a distance of 16 bits or less. Visual review of cooler doors, shelf contents, and camera angles found many additional repeated scenes. Related views share a conservative scene group. Each chosen photo stays in training.
- Added 73 views from 47 reviewed groups, containing 892 target boxes. Replaced four prior crops from the same Roboflow source in the new copy. The prior snapshot remains available. The merged snapshot has 196 training images, 134 recorded scene groups, 20 negative images, and 1,757 target boxes. Resized the new local copies to a maximum long side of 1,600 pixels and kept the box coordinates aligned.
- Copied the 14 earlier development photos and their labels byte for byte. The validator found zero train-to-development group overlaps, exact duplicates, or flagged near duplicates. A second check matched local image features across 1,022 new-training and development pairs to screen for cropped copies. It flagged zero pairs. The independent final images and labels stay sealed throughout selection. The confirmed source export contributes only training data.

Local evidence is in `outputs/day6/roboflow-bottles/`. `extraction.json` records the archive check. `export-polygons-audit.json` records the polygon-derived boxes and image hashes. `reviewed-scenes.json` records the chosen views and groups. `data/audit.json` records the final sample counts and source provenance. The archive, photos, derived labels, and weights remain in ignored folders.

## Comparison protocol

The study fine-tunes YOLO11n and YOLO11s from the same verified starting weights used in the previous data-focused comparison. It uses the same 640-pixel training size, five epochs for YOLO11n and four for YOLO11s, frozen early layers, AdamW with a 0.00035 starting rate, and seed 42. Small color and position changes are applied during training. The existing 416-pixel setting uses 0.45 confidence and 0.45 overlap for suppression across brands. The 960-pixel setting uses 0.20 confidence and 0.65 overlap for suppression within each brand. The prespecified 640-pixel middle setting checks the speed and counting trade-off with 0.30 confidence, 0.50 overlap across brands, and a 200-box limit.

The two comparison sets contain seven simple photos with 18 products and seven crowded photos with 125 products. A correct match needs the right brand and at least 0.50 intersection over union with an unused label. Counting MAE measures the average absolute error across all image-and-brand pairs. Promotion requires crowded count MAE and correct matches to improve, a correct crowded match for every brand, and simple-photo count MAE and F1 to hold up. Timings are warm CPU measurements on the local Windows machine.

If one candidate qualifies in development, lock its checkpoint hash and operating point before opening the independent final split. Compare it once with the current dashboard model. Promotion also requires preserving final count MAE and F1.

## Before-and-after development results

YOLO11n finished 5 epochs in 8.5 minutes. YOLO11s finished 4 epochs in 15.0 minutes on the same four-thread CPU. Both best checkpoints and their earlier versions are retained locally.

| Model | Photos | Matched | Extra boxes | Precision | Recall | F1 | mAP50 | mAP50–95 | Count MAE | Warm ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pre-expansion dashboard | Simple | 5/18 | 7 | 41.7% | 27.8% | 0.333 | 0.410 | 0.197 | 0.400 | 54 |
| Pre-expansion dashboard | Crowded | 1/125 | 7 | 12.5% | 0.8% | 0.015 | 0.045 | 0.019 | 3.686 | 58 |
| Previous expanded YOLO11n · 960 px | Simple | 7/18 | 29 | 19.4% | 38.9% | 0.259 | 0.261 | 0.079 | 1.143 | 301 |
| Previous expanded YOLO11n · 960 px | Crowded | 70/125 | 75 | 48.3% | 56.0% | 0.519 | 0.425 | 0.229 | 2.743 | 364 |
| Previous expanded YOLO11s · 960 px | Simple | 0/18 | 7 | 0.0% | 0.0% | 0.000 | 0.078 | 0.016 | 0.657 | 978 |
| Previous expanded YOLO11s · 960 px | Crowded | 74/125 | 82 | 47.4% | 59.2% | 0.527 | 0.222 | 0.106 | 3.571 | 972 |
| Roboflow YOLO11n · 416 px | Simple | 2/18 | 7 | 22.2% | 11.1% | 0.148 | 0.347 | 0.154 | 0.657 | 136 |
| Roboflow YOLO11n · 416 px | Crowded | 44/125 | 35 | 55.7% | 35.2% | 0.431 | 0.176 | 0.083 | 2.743 | 135 |
| Roboflow YOLO11n · 960 px | Simple | 4/18 | 17 | 19.0% | 22.2% | 0.205 | 0.170 | 0.074 | 0.886 | 298 |
| Roboflow YOLO11n · 960 px | Crowded | 68/125 | 157 | 30.2% | 54.4% | 0.389 | 0.559 | 0.304 | 4.171 | 309 |
| Roboflow YOLO11n · 640 px | Simple | 7/18 | 20 | 25.9% | 38.9% | 0.311 | 0.254 | 0.122 | 0.886 | 167 |
| Roboflow YOLO11n · 640 px | Crowded | 87/125 | 93 | 48.3% | 69.6% | 0.570 | 0.522 | 0.301 | 3.171 | 200 |
| Roboflow YOLO11s · 416 px | Simple | 3/18 | 2 | 60.0% | 16.7% | 0.261 | 0.460 | 0.153 | 0.486 | 211 |
| Roboflow YOLO11s · 416 px | Crowded | 37/125 | 3 | 92.5% | 29.6% | 0.448 | 0.325 | 0.179 | 2.429 | 213 |
| Roboflow YOLO11s · 960 px | Simple | 0/18 | 8 | 0.0% | 0.0% | 0.000 | 0.078 | 0.022 | 0.686 | 712 |
| Roboflow YOLO11s · 960 px | Crowded | 79/125 | 80 | 49.7% | 63.2% | 0.556 | 0.377 | 0.190 | 2.743 | 810 |
| Roboflow YOLO11s · 640 px | Simple | 0/18 | 1 | 0.0% | 0.0% | 0.000 | 0.025 | 0.004 | 0.543 | 399 |
| Roboflow YOLO11s · 640 px | Crowded | 60/125 | 22 | 73.2% | 48.0% | 0.580 | 0.433 | 0.252 | 2.200 | 378 |

### Crowded-shelf brand coverage

| Model | Coca-Cola | Pepsi | Sprite | Fanta | 7UP |
|---|---:|---:|---:|---:|---:|
| Pre-expansion dashboard | 0/71 | 1/16 | 0/29 | 0/2 | 0/7 |
| Roboflow YOLO11n · 416 px | 43/71 | 0/16 | 1/29 | 0/2 | 0/7 |
| Roboflow YOLO11n · 960 px | 33/71 | 7/16 | 23/29 | 2/2 | 3/7 |
| Roboflow YOLO11n · 640 px | 56/71 | 5/16 | 24/29 | 2/2 | 0/7 |
| Roboflow YOLO11s · 416 px | 30/71 | 1/16 | 5/29 | 0/2 | 1/7 |
| Roboflow YOLO11s · 960 px | 50/71 | 6/16 | 23/29 | 0/2 | 0/7 |
| Roboflow YOLO11s · 640 px | 37/71 | 5/16 | 16/29 | 0/2 | 2/7 |

### Selection and application check

The existing YOLO11n stays active because every candidate fell short of the development gate. The final test remains sealed.

At 640 pixels, the new YOLO11n had the most crowded matches and the new YOLO11s had the lowest crowded count error of the two new checkpoints. The earlier balanced YOLO11s at 960 pixels had a lower crowded count MAE of 2.029, with simple count MAE of 0.743. The new YOLO11n at 960 pixels matched all five brands on crowded photos. Its extra predictions raised its crowded count MAE to 4.171. [Earlier fixed comparisons](data-focused-evaluation.md#results-on-the-unchanged-development-photos)

Two local comparison images show the all-five-brand 960-pixel candidate against the prior dashboard. It matched 46 units on the densest aisle photo compared with 0 before and 7 units on the Pepsi and 7UP cooler compared with 1 before. These pictures are development examples. The rendered images and matching counts are saved in `outputs/day6/roboflow-bottles/pictures-verified/`.

- **Roboflow YOLO11n · 416 px.** No crowded matches for Pepsi, Fanta, 7UP. Higher original count MAE. Lower original F1.
- **Roboflow YOLO11n · 960 px.** Higher original count MAE. Lower original F1. Crowded count MAE did not improve.
- **Roboflow YOLO11n · 640 px.** No crowded matches for 7UP. Higher original count MAE. Lower original F1.
- **Roboflow YOLO11s · 416 px.** No crowded matches for Fanta. Higher original count MAE. Lower original F1.
- **Roboflow YOLO11s · 960 px.** No crowded matches for Fanta, 7UP. Higher original count MAE. Lower original F1.
- **Roboflow YOLO11s · 640 px.** No crowded matches for Fanta. Higher original count MAE. Lower original F1.

Chromium loaded the dashboard model `retail-yolo11n-count-v2` and analyzed a crowded cooler and a simple Fanta photo. The review approved 6 Pepsi and 7 7UP in an isolated SQLite database. Refreshing the dashboard kept the total at 13. The same scan appeared in history and all five rows matched the CSV export. Cancelling the simple scan left one saved scan. SQLite reported `ok` and all 57 automated tests passed. The runtime dependency check found no broken requirements.

Local results include `benchmark/comparison.json`, `per-brand-metrics.csv`, and `dashboard-verify/sqlite-proof.json` under `outputs/day6/roboflow-bottles/`. The fourteen development photos measure performance on the available examples. New shops and packaging remain a broader evaluation need.
