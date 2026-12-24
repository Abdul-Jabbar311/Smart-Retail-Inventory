# Day 6 crowded-shelf detector evaluation

## Scope

The user reported that a real supermarket photo produced one Fanta detection at 82% confidence and zero for the other four brands. The photo was unavailable for this experiment. This report uses explicitly labeled development photos to measure the same type of failure. The current application remains on the Day 3 checkpoint. The independent project test split stays sealed.

## Development data

| Set | Images | Role |
|---|---:|---|
| Existing training | 93 | Prior audited photos, packages, and composites |
| Added training | 12 | Eight real shelf photos containing a target brand and four real non-target retail shelves |
| Crops of new training photos | 25 | Overlapping crops with enough of each labeled item to identify it |
| Original development validation | 7 | Retained to compare with the prior results |
| New crowded development validation | 5 | Three real beverage shelves with 109 labeled units and two hard negatives |

The new photographs come from the public SKU-110K training source. Brand identity and individual units were reviewed visually using the images and published generic product boxes. The review excluded multipack cartons, labels on promotional signs, and indistinguishable partial products. The 12 additional training photos contain 104 Coca-Cola, 75 Pepsi, 28 Sprite, 45 Fanta, and 8 7UP boxes before cropping. Crops inherit their original photo's capture group. The local audit found zero exact or close perceptual image matches across the combined development splits. The source has academic, non-commercial terms. The photos and derived checkpoints are kept local. [Original SKU-110K release and terms](https://github.com/eg4000/SKU110K_CVPR19#dataset) · [Source image mirror](https://huggingface.co/datasets/benjamintli/sku110k)

Only training and validation were assembled. The joint validation data was used for training checkpoint selection. The five crowded photos were used to compare and tune inference settings. Their scores are development results. Counts refer to the reviewed, recognizable single units. Distant or obscured facings were excluded when they could not be confirmed. An unmatched detection on an unreviewed facing can contribute to the reported extra boxes.

The online screening covered 182 retail photos from SKU-110K. The 17 selected originals had usable beverage examples or clear non-target shelves. After combining the sources, the training split contained 130 images and 1,116 boxes. Validation contained 12 images and 127 boxes. Capture groups are scene assignments based on the available source information and visual review. Camera and capture-session IDs were unavailable.

## Training recipe

Both models used a 640-pixel input, AdamW, a fixed seed, and ten frozen layers. Small rotations, shifts, scale changes, and brightness changes simulate normal photo variation. Hue changes were limited to preserve brand colors. Mosaic, mixing multiple images, and horizontal flips were disabled for these runs. Overlapping real shelf crops gave smaller products more pixels during training. These experiments changed the dataset and training recipe together, so they measure the combined effect.

## Measurement

- Count a prediction as matched when the brand agrees and the box overlaps a labeled unit by at least 0.50 IoU. Each actual unit can match once.
- Count error is the mean absolute difference over the 25 image-brand pairs in the crowded development set. This includes absent brands and both negative shelves.
- The small-object diagnostic uses the box area after scaling the full photo to 416 pixels on its longest side. All 109 crowded labels were below (32^2) pixels by this diagnostic. The old validation set had no boxes below that cutoff.
- Standard inference compares 416, 640, 960, and 1280 inputs. The overlap checks compare 0.45 and 0.65 IoU and suppression within or across brands where applicable. SAHI includes the full-image pass and runs overlapping 640-pixel tiles with 20% overlap.
- Candidate selection ranks F1 among settings with count error at or below the fixed baseline. Lower count error breaks F1 ties. The fixed baseline uses the live 416-pixel input, 0.45 confidence, 0.45 suppression IoU, and suppression across brands.
- Average precision is computed from the stored ranked predictions above a 0.01 confidence floor. The report uses 101 recall points and ten overlap thresholds from 0.50 to 0.95. The app's approval workflow is separate from these automated counts.

## Fixed baseline at 0.45 confidence

| Full-image input | Correct boxes | Extra boxes | Missed boxes | Counting MAE |
|---:|---:|---:|---:|---:|
| 416 | 0 | 2 | 109 | 4.44 |
| 640 | 0 | 6 | 109 | 4.36 |
| 960 | 3 | 38 | 106 | 5.20 |
| 1280 | 4 | 93 | 105 | 6.96 |

The original checkpoint was trained on smaller-scale shelf examples. Raising inference resolution alone increased extra boxes. Tiling keeps more local image detail and introduces boundary duplicates, which the merge settings must address. [Ultralytics prediction settings](https://docs.ultralytics.com/modes/predict/) · [SAHI sliced inference](https://github.com/obss/sahi/blob/main/docs/guides/sliced-inference.md)

## Reproduce locally

The local review manifest in `outputs/day6/reviewed-shelf-labels.json` records the reviewed box IDs, coordinates, image sources, and assigned scene groups. `outputs/day6/data-audit.json` records the copied splits and duplicate checks. The Python experiments run in the existing CPU environment. SAHI 0.16.0, Shapely 2.1.2, tqdm 4.70.2, Fire 0.7.1, and termcolor 3.4.0 are installed in the experiment-only directory `outputs/day6/optional`.

From the project root, a new baseline run can use these commands.

```powershell
$env:PYTHONPATH = "$PWD/outputs/day6/worktree;$PWD/outputs/day6/optional"
.\outputs\day3\venv\Scripts\python.exe -m model.crowd_eval --dataset outputs/day6/crowded-val --weights weights/day3/retail-yolo11n-count-v2.pt --output outputs/day6/repeat-baseline
```

Use `model.crowd_train --help` for dataset assembly and verified-weight training. Use `model.crowd_eval --mode tile --tile 640 --sizes 640` with the evaluation arguments to compare class-aware NMS and merging of overlapping tile predictions. Each evaluation writes the settings, raw boxes, metrics, and CPU latency under a new output directory. The example images are drawn from those saved boxes.

## Results on the five crowded development photos

| Model and mode | Input and duplicate handling | Confidence | Matched | Extra | Precision | Recall | F1 | Count MAE | mAP50 | mAP50-95 | Median CPU ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Current YOLO11n, fixed app setting | 416 px, IoU 0.45 across brands | 0.45 | 0 | 2 | 0.0% | 0.0% | 0.000 | 4.44 | 0.000 | 0.000 | 118 |
| Retrained YOLO11n, full image | 1280 px, IoU 0.45 across brands | 0.30 | 61 | 75 | 44.9% | 56.0% | 0.498 | 3.16 | 0.230 | 0.119 | 386 |
| Retrained YOLO11s, full image | 960 px, IoU 0.45 across brands | 0.10 | 64 | 54 | 54.2% | 58.7% | 0.564 | 3.16 | 0.244 | 0.117 | 549 |
| Original YOLO11n, SAHI | 416 input, 640 tile, NMS IoU 0.45 | 0.45 | 17 | 147 | 10.4% | 15.6% | 0.125 | 8.20 | 0.068 | 0.025 | 899 |
| Retrained YOLO11n, SAHI | 640 input, 640 tile, GREEDYNMM IOS 0.55 | 0.45 | 40 | 82 | 32.8% | 36.7% | 0.346 | 4.04 | 0.183 | 0.079 | 1865 |
| Retrained YOLO11s, SAHI | 640 input, 640 tile, NMS IoU 0.45 | 0.30 | 38 | 48 | 44.2% | 34.9% | 0.390 | 3.72 | 0.216 | 0.119 | 3167 |

**Selected for continued local research.** Retrained YOLO11s, full image matched 64 of 109 labeled units. Count MAE was 3.16, a 28.8% reduction from the fixed baseline. It missed 45 labeled units and returned 54 extra boxes. Its exact per-photo, per-brand count rate was 48.0%.

| Brand | Labeled | Matched | Missed | Extra | Count MAE |
|---|---:|---:|---:|---:|---:|
| Coca-Cola | 71 | 58 | 13 | 23 | 3.60 |
| Pepsi | 5 | 0 | 5 | 28 | 6.20 |
| Sprite | 28 | 6 | 22 | 2 | 4.80 |
| Fanta | 3 | 0 | 3 | 0 | 0.60 |
| 7UP | 2 | 0 | 2 | 1 | 0.60 |

The same configuration on the original seven development photos matched 2 of 18 units with count MAE 1.000. The fixed model matched 5 of 18 with count MAE 0.429 there.

The candidate increased count error on the original validation photos. The crowded-set improvement supports continued development, while replacement of the application model remains pending.

The selected candidate had zero correct matches for Pepsi, Fanta, 7UP on the crowded set. Those brands need more varied shelf examples and separate development checks.

### Full-image resolution comparison

For each size, the table shows the confidence and suppression setting with the highest F1. The overall candidate selection above also applies the counting-error constraint.

| Retrained model | Input | Confidence | Matched | Extra | F1 | Count MAE | First inference ms | Warm median ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| YOLO11n | 416 | 0.30 | 35 | 40 | 0.380 | 4.00 | 4804 | 94 |
| YOLO11n | 640 | 0.45 | 41 | 28 | 0.461 | 3.12 | 418 | 214 |
| YOLO11n | 960 | 0.30 | 55 | 80 | 0.451 | 4.56 | 328 | 221 |
| YOLO11n | 1280 | 0.30 | 61 | 75 | 0.498 | 3.16 | 610 | 386 |
| YOLO11s | 416 | 0.05 | 35 | 40 | 0.380 | 3.84 | 348 | 153 |
| YOLO11s | 640 | 0.20 | 43 | 26 | 0.483 | 3.60 | 331 | 280 |
| YOLO11s | 960 | 0.10 | 64 | 54 | 0.564 | 3.16 | 628 | 549 |
| YOLO11s | 1280 | 0.05 | 67 | 164 | 0.394 | 6.08 | 893 | 919 |

### Training and limitations

- YOLO11n started from the current five-brand weights and completed eight epochs at 640 px. Measured training time was 12.4 minutes.
- YOLO11s started from the official general detector and completed five epochs at 640 px. It resumed from epoch 2 after the interruption. Combined measured training time was about 16.5 minutes. The model comparison covers those training recipes and initialization choices. [Official YOLO11 release](https://huggingface.co/Ultralytics/YOLO11)
- Measurements ran on the Intel Core i7-1165G7 using four CPU threads. Warm latency is the median over the same five photos. First inference is the first call for the configuration, excluding checkpoint loading and application startup.
- The crowded set is small, with few Fanta and 7UP examples. Scene grouping used visual review and local duplicate checks. The reporting images were selected using labeled density and class mix before comparing predictions.
- The live app still uses its verified existing model and configuration. The independent project test split is reserved for a separate final evaluation.

### Local evidence

See `outputs/day6/comparison/` for the numeric JSON and the same-photo comparison images. The selected settings and checkpoint SHA-256 are recorded in `outputs/day6/recommended-candidate.json`.
