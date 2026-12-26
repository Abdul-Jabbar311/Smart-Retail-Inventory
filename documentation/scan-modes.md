# Day 6 Scan Shelf modes

## What to choose

Select a mode on **Scan Shelf** before analyzing a photo. **Standard Mode** uses the existing YOLO11n at 416 pixels for clear, close photos. **Crowded Shelf Mode** uses the Roboflow-trained YOLO11s at 640 pixels for scenes with tightly packed products. Both modes show and accept corrections for Coca-Cola, Pepsi, Sprite, Fanta, and 7UP. Confirm the review to update stock. The selected mode locks while a review is open, and the preview displays the mode and model version that generated the counts. Scan History and CSV use the existing model-version field. The SQLite schema stays the same.

## Development selection

The crowded development set has seven photos and 125 labeled units. Counting MAE measures the average absolute error in units per photo and brand. Lower is better. YOLO11s at 640 was chosen for its lower counting error, fewer extra boxes, and better precision than the 640-pixel YOLO11n on these photos. YOLO11n had higher recall and ran faster. YOLO11s missed both labeled Fanta units and matched two of seven 7UP units. These photos informed selection. [Roboflow development comparison](roboflow-bottles-evaluation.md#before-and-after-development-results)

| On crowded development photos | Matched | Extra boxes | Precision | Recall | F1 | mAP50 | mAP50–95 | Count MAE | Warm CPU |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Standard YOLO11n · 416 px | 1/125 | 7 | 12.5% | 0.8% | .015 | .045 | .019 | 3.686 | 58 ms |
| Roboflow YOLO11n · 640 px | 87/125 | 93 | 48.3% | 69.6% | .570 | .522 | .301 | 3.171 | 200 ms |
| Crowded YOLO11s · 640 px | 60/125 | 22 | 73.2% | 48.0% | .580 | .433 | .252 | 2.200 | 378 ms |

On the seven simple development photos, Standard matched 5 of 18 units and had count MAE 0.400. Crowded matched 0 of 18 and had count MAE 0.543. This supported keeping Standard as the default. The development timings cover the detector benchmark. The held-out timings below also include image decoding and prediction validation in the app service.

## Frozen configuration and independent test

The two manifests and checked weight files were frozen on 25 December 2026 at 08:09:53 UTC, before any independent test photos were opened for this evaluation. Both use four CPU threads and suppress overlapping boxes across brands. Each mode ran in a new Python process with a fixed confidence threshold. Detection matches use an intersection over union of at least 0.50. Average precision ranks model boxes from a separate fixed 0.01 score floor. These measurements informed no changes to the frozen settings.

| Mode | Model version | Image size | Confidence | Suppression IoU | Maximum boxes |
|---|---|---:|---:|---:|---:|
| Standard | `retail-yolo11n-count-v2` | 416 | .45 | .45 | 100 |
| Crowded | `retail-yolo11s-roboflow-v12-640` | 640 | .30 | .50 | 200 |

The configured test directories returned Windows access denied. The eight Day 2 JPEGs were replayed into an ignored folder from their archived sources and recorded crops. All eight recovered JPEGs matched their original prepared SHA-256 hashes. The original ground-truth rectangles were recovered with the same coordinates and normalization rules, with 25 labels from eight source groups. The original test directories were left intact. [Day 2 test inventory and sources](data-card.md#verified-online-only-split)

| On the same eight independent photos | Matched | Extra boxes | Precision | Recall | F1 | mAP50 | mAP50–95 | Count MAE | Warm CPU |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Standard | 7/25 | 13 | 35.0% | 28.0% | .311 | .258 | .197 | .675 | 52.6 ms |
| Crowded | 6/25 | 0 | 100.0% | 24.0% | .387 | .283 | .163 | .475 | 297.0 ms |

The warm figures are medians of eight scans per mode on an Intel Core i7-1165G7 Windows CPU. In the two fresh processes, loading the runtime and checkpoint plus the first scan took 7.76 seconds for Standard and 3.56 seconds for Crowded. Those are single cold samples and include process initialization and filesystem caching effects.

| Brand | Labeled units | Standard matches | Crowded matches |
|---|---:|---:|---:|
| Coca-Cola | 3 | 1 | 0 |
| Pepsi | 9 | 3 | 6 |
| Sprite | 4 | 0 | 0 |
| Fanta | 6 | 1 | 0 |
| 7UP | 3 | 2 | 0 |

**Coverage limit.** The most populated independent photo had six labeled units. Zero met the preregistered threshold of 15 labels for dense-reference coverage. The 100% precision for Crowded Mode means all six of its predictions were correct, all for Pepsi. It missed the other 19 products. Exact counts across the 40 photo-and-brand pairs were 62.5% for Standard and 85.0% for Crowded, including correct zeros. On the photo with no monitored brands, Standard returned two Fanta detections and Crowded returned zero. The test supports a small independent pilot assessment. A separate densely packed test set is still needed to establish crowded-shelf reliability.

## Browser and storage verification

Chromium analyzed a real simple Fanta photo in Standard Mode and a real crowded Pepsi and 7UP cooler in Crowded Shelf Mode. Reviewers corrected and approved two Fanta units on the first scan, then six Pepsi and seven 7UP on the second. SQLite stored exactly two approved scans with distinct model versions, and all ten exported CSV rows matched their respective scans. The dashboard kept the approved total after refresh, cancelling a later draft created no scan, and the selector fit a 390-pixel viewport. The tests used an isolated database. The 60 automated tests cover mode routing, missing weights without a fallback, model-version history, and the earlier inventory rules.

Local evidence under `outputs/day6/scan-modes/` includes the freeze record at `held-out/locked.json`, per-class metrics at `held-out/standard.json` and `held-out/crowded.json`, and browser and database proofs under `browser-verified/`. `model/evaluate_modes.py` runs each locked profile and refuses to score a model that differs from the recorded configuration.

## Local weights and rollback

The Standard checkpoint stays at `weights/day3/retail-yolo11n-count-v2.pt`. Crowded uses `weights/day6/retail-yolo11s-roboflow-v12-640.pt`. Its SHA-256 is `f285f4a43fed420d839c267e5ff5ce6a87fd0cda46620053ff579c9a8eb92647`. Both have same-hash backups at the paths in their manifests. The app loads the model on first use and checks the weight size, hash, and class names. Select Standard for the earlier inference behavior or restore the corresponding verified file from its manifest backup if it becomes unavailable. Photos, weights, test results with photo filenames, and SQLite files stay local.
