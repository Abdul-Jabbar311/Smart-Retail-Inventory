# Day 6 data-focused detector study

## Full training split audit

The audit decoded every training image, checked each YOLO label and class ID, and matched every file to its recorded scene group. The stable order is ID 0 Coca-Cola, 1 Pepsi, 2 Sprite, 3 Fanta, and 4 7UP. Visual review concentrated on the new photos, weak classes, and confusing package variants. A small box occupies less than the area of a 32 × 32 pixel square after resizing the photo to a 640-pixel input while preserving its proportions.

| Brand | Previous images | Previous boxes | Expanded images | Expanded boxes | Expanded groups | Expanded small boxes |
|---|---:|---:|---:|---:|---:|---:|
| Coca-Cola | 41 | 174 | 46 | 192 | 22 | 86 |
| Pepsi | 49 | 258 | 59 | 310 | 26 | 93 |
| Sprite | 44 | 136 | 47 | 143 | 21 | 27 |
| Fanta | 41 | 148 | 46 | 164 | 24 | 65 |
| 7UP | 42 | 82 | 48 | 97 | 21 | 8 |

The expanded split contains 130 images and 906 brand boxes from 90 recorded source groups. Twenty images are hard negatives with no monitored brand. The 15 new training photos or shelf crops contribute 108 target boxes across 12 source groups. Shared cooler shots and views of the same display stay in one group. The two development sets contain the same seven original and seven corrected crowded photos and byte-identical labels. The validator found no split crossing, exact cross-split image duplicate, or potential near duplicate within 16 bits of the 256-bit image fingerprint.

A visual crop check covered the smallest labeled Pepsi, Fanta, and 7UP unit in each recorded source group for those brands. It found a store-brand cola marked Pepsi in `sku-117` and two ginger-ale bottles marked 7UP in `sku-182`. The reviewed copy excludes `sku-117` and its crop because the full photo also contains unlabeled units. It excludes the related `sku-182` crop and moves the two verified non-target boxes in the full photo to the classifier's Other input. The first expanded run remains available for comparison. The cleaned split has 127 photos, 884 target boxes, 20 negatives, and 89 recorded source groups.

| Brand | Reviewed training images | Reviewed boxes | Reviewed groups | Reviewed small boxes |
|---|---:|---:|---:|---:|
| Coca-Cola | 43 | 185 | 21 | 86 |
| Pepsi | 56 | 301 | 25 | 92 |
| Sprite | 47 | 143 | 21 | 27 |
| Fanta | 44 | 162 | 23 | 63 |
| 7UP | 47 | 93 | 21 | 6 |

## Why the weak brands fail

Using the prior YOLO11s predictions on crowded validation, 10 of 16 Pepsi labels had an overlapping proposal with the wrong brand. Eight of those overlaps were assigned Coca-Cola. Four Pepsi units had no proposal at 0.50 intersection over union and two had a correct proposal above the prior cutoff. For crowded Fanta, one of two units had a correct proposal below that cutoff and one had no overlapping proposal. Six of seven crowded 7UP units had no overlapping proposal and the remaining unit overlapped only a Sprite proposal. These checks use saved raw predictions down to 0.01 and evaluate label overlap before the one-to-one final scoring. A second classifier can try to correct the wrong brand on a proposed unit. A unit that the detector never proposed needs better localization or a closer image.

The former crowded reference included one Sprite Zero marked as Fanta, one Mountain Dew marked as 7UP, and one unverified back label marked as 7UP. The benchmark uses the corrected references. The class ID order agrees with the application and every evaluated checkpoint. Source labels such as `7up bottel` and `pepsi can` map to the corresponding broad brand for auditing. Store-brand Twist Up, Mountain Dew, and Mirinda stay outside the five target brands. The new data adds verified 7UP cans and bottles. Removing suspect inherited examples leaves six small 7UP boxes. Pepsi supplies the most boxes, and some of those examples are close views from the same scene.

## Source screening and the 500-photo target

| Source | Screened | Accepted for detector training | Why |
|---|---:|---:|---|
| Soft Drinks Bottles public samples | 4 | 4 cooler photos or crops | Verified Fanta glass bottles, Pepsi, Sprite, and 7UP beside visually similar drinks. Grouped the views of the same cooler. The full archive mirror requires account approval. [Publisher license](https://universe.roboflow.com/soft-drink/soft-drinks-bottles-vsyco), [gated mirror](https://huggingface.co/datasets/HawkEyesAI/SoftDrinks-Fridges) |
| Bottled Drink Identifier public samples | 10 | 3 shelf photos or crops | Selected real cooler and store shelf scenes. The other samples include isolated packaging and staged products. [Publisher and CC BY 4.0 license](https://universe.roboflow.com/sarahlean/bottled-drink-identifier) |
| AIM final public samples | 4 | 2 views of one display | Verified individual cans and bottles. Kept the related arrangements in one scene group. [Publisher and CC BY 4.0 license](https://universe.roboflow.com/ssz/aim-final) |
| Additional SKU-110K training photos | 296 | 4 positive scenes and 2 real negatives | Reviewed 296 downloaded images from 300 requested. Most depict other retail categories or unreadable distant products. The retained negatives include a store-brand lemon-lime display and a fridge with sports and energy drinks. [Academic-use source](https://github.com/eg4000/SKU110K_CVPR19#dataset), [public mirror](https://huggingface.co/datasets/benjamintli/sku110k) |
| Existing Cold Drinks and Shelf Recognition exports | 246 and 32 positive filename groups | No additions this round | Multi-object contacts showed repeated views, artificial mosaics, catalog packs, and labels that need correction. Filename groups are a screening aid. The checked crops accepted earlier remain in training. [Cold Drinks v1](https://universe.roboflow.com/cold-drinks-cftkw/cold-drinks-qki32), [Shelf Recognition](https://universe.roboflow.com/imagerecognition-thisc/products-shelves-recognition) |

The reviewed sources fall short of 500 useful shelf photos. Publisher dataset totals can include augmented copies, catalog photos, or repeated views of one cooler. Public catalogs list further candidates such as `masterDataset` with five brand families, while accessible per-image samples and their scene provenance need review before acquisition counts can support a training target. The per-image source, license, group, and reviewed IDs are stored locally in `outputs/day6/data-focused/data/audit.json`. The prior audit is `outputs/day6/data-focused/previous-training-audit.json` and the detailed error analysis is `outputs/day6/data-focused/brand-failure-audit.json`. Photo files, labels, and weights stay local. [masterDataset publisher page](https://universe.roboflow.com/sample-aoipo/masterdataset)

## Comparison protocol

YOLO11n and YOLO11s use the same transfer-learning starting weights, augmentation, and epoch budgets as the last balanced experiment. Both train on the expanded snapshot at 640 pixels. YOLO11n uses five epochs with six images per batch, and YOLO11s uses four epochs with four per batch. The runs freeze the first ten layers, use AdamW at a starting learning rate of 0.00035, and apply small rotation, scale, color, and position changes. Both runs use seed 42. Training keeps mosaic, mixup, and horizontal flipping disabled so the photos preserve their original shelf layout and readable packaging. The validation that guides checkpoint selection uses the same 14 development photos.

The comparison reuses two existing inference settings. The dashboard uses a 416-pixel input with 0.45 confidence and 0.45 duplicate-suppression overlap across brands. The crowded reference uses 960 pixels with 0.20 confidence and 0.65 overlap within each brand. The code measures both settings on each development split.

A short follow-up fine-tunes each expanded checkpoint for two more epochs on the reviewed training copy. The continuation tests the corrected training data with the same operating settings and the same validation images. The extra training time also affects the comparison. The original and reviewed snapshots, previous checkpoints, and resulting weights are stored separately. Only models trained from the reviewed snapshot qualify for future selection.

The two-stage prototype uses a frozen MobileNetV3 image encoder and a trained six-way crop classifier for five brands plus Other. The classifier crops come only from the training split. The comparison uses generic COCO bottle proposals and, separately, reclassifies proposals from the prior shelf detector at its fixed setting. Classifying verified crops separately measures the brand classifier without localization errors. The generic COCO detector has a bottle class, with no dedicated beverage-can class in this prototype. [TorchVision MobileNetV3](https://docs.pytorch.org/vision/main/models/generated/torchvision.models.mobilenet_v3_small.html)

All counts cover reviewable individual units. Detection metrics use a brand-correct one-to-one match with at least 0.50 intersection over union. Count MAE averages absolute unit errors across image-brand pairs, including absent brands. Model promotion also requires an improvement on crowded development photos, preservation of the original validation F1 and counting error, and a correct crowded match for all five brands. The independent final set stays sealed until a candidate qualifies and its settings are frozen.

## Results on the unchanged development photos

The two fixed settings below are applied to both groups of photos for each checkpoint. The 416-pixel active dashboard serves as the reference. The reported latency is the median warm CPU inference time on the same four-thread machine. Cached proposals omit detection latency.

| Model and operating point | Photos | Matched | Extra boxes | Precision | Recall | F1 | mAP50 | mAP50–95 | Count MAE | Warm ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Current dashboard | original | 5/18 | 7 | 41.7% | 27.8% | 0.333 | 0.410 | 0.197 | 0.400 | 54 |
| Current dashboard | crowded | 1/125 | 7 | 12.5% | 0.8% | 0.015 | 0.045 | 0.019 | 3.686 | 58 |
| Previous balanced YOLO11n · 416 px | original | 1/18 | 23 | 4.2% | 5.6% | 0.048 | 0.116 | 0.081 | 1.143 | 48 |
| Previous balanced YOLO11n · 416 px | crowded | 29/125 | 34 | 46.0% | 23.2% | 0.309 | 0.140 | 0.064 | 3.086 | 74 |
| Previous balanced YOLO11n · 960 px | original | 7/18 | 74 | 8.6% | 38.9% | 0.141 | 0.202 | 0.076 | 2.200 | 184 |
| Previous balanced YOLO11n · 960 px | crowded | 40/125 | 271 | 12.9% | 32.0% | 0.183 | 0.370 | 0.213 | 8.114 | 198 |
| Previous balanced YOLO11s · 416 px | original | 0/18 | 0 | 0.0% | 0.0% | 0.000 | 0.455 | 0.186 | 0.514 | 117 |
| Previous balanced YOLO11s · 416 px | crowded | 30/125 | 8 | 78.9% | 24.0% | 0.368 | 0.118 | 0.063 | 2.657 | 126 |
| Previous balanced YOLO11s · 960 px | original | 0/18 | 8 | 0.0% | 0.0% | 0.000 | 0.054 | 0.013 | 0.743 | 764 |
| Previous balanced YOLO11s · 960 px | crowded | 56/125 | 46 | 54.9% | 44.8% | 0.493 | 0.201 | 0.099 | 2.029 | 694 |
| Expanded YOLO11n · 416 px | original | 5/18 | 8 | 38.5% | 27.8% | 0.323 | 0.405 | 0.190 | 0.600 | 91 |
| Expanded YOLO11n · 416 px | crowded | 22/125 | 8 | 73.3% | 17.6% | 0.284 | 0.106 | 0.062 | 2.886 | 105 |
| Expanded YOLO11n · 960 px | original | 7/18 | 29 | 19.4% | 38.9% | 0.259 | 0.261 | 0.079 | 1.143 | 301 |
| Expanded YOLO11n · 960 px | crowded | 70/125 | 75 | 48.3% | 56.0% | 0.519 | 0.425 | 0.229 | 2.743 | 364 |
| Expanded YOLO11s · 416 px | original | 0/18 | 0 | 0.0% | 0.0% | 0.000 | 0.380 | 0.161 | 0.514 | 198 |
| Expanded YOLO11s · 416 px | crowded | 30/125 | 3 | 90.9% | 24.0% | 0.380 | 0.160 | 0.089 | 2.686 | 186 |
| Expanded YOLO11s · 960 px | original | 0/18 | 7 | 0.0% | 0.0% | 0.000 | 0.078 | 0.016 | 0.657 | 978 |
| Expanded YOLO11s · 960 px | crowded | 74/125 | 82 | 47.4% | 59.2% | 0.527 | 0.222 | 0.106 | 3.571 | 972 |
| Reviewed continuation YOLO11n · 416 px | original | 6/18 | 4 | 60.0% | 33.3% | 0.429 | 0.465 | 0.262 | 0.457 | 99 |
| Reviewed continuation YOLO11n · 416 px | crowded | 28/125 | 4 | 87.5% | 22.4% | 0.357 | 0.158 | 0.081 | 2.714 | 125 |
| Reviewed continuation YOLO11n · 960 px | original | 5/18 | 34 | 12.8% | 27.8% | 0.175 | 0.196 | 0.077 | 1.114 | 385 |
| Reviewed continuation YOLO11n · 960 px | crowded | 35/125 | 51 | 40.7% | 28.0% | 0.332 | 0.303 | 0.149 | 2.714 | 593 |
| Reviewed continuation YOLO11s · 416 px | original | 2/18 | 1 | 66.7% | 11.1% | 0.190 | 0.296 | 0.095 | 0.486 | 245 |
| Reviewed continuation YOLO11s · 416 px | crowded | 26/125 | 1 | 96.3% | 20.8% | 0.342 | 0.187 | 0.090 | 2.800 | 214 |
| Reviewed continuation YOLO11s · 960 px | original | 0/18 | 24 | 0.0% | 0.0% | 0.000 | 0.038 | 0.013 | 1.200 | 1351 |
| Reviewed continuation YOLO11s · 960 px | crowded | 30/125 | 30 | 50.0% | 24.0% | 0.324 | 0.209 | 0.090 | 2.829 | 773 |
| COCO bottle and crop classifier | original | 1/18 | 11 | 8.3% | 5.6% | 0.067 | 0.015 | 0.013 | 0.743 | 2278 |
| COCO bottle and crop classifier | crowded | 62/125 | 103 | 37.6% | 49.6% | 0.428 | 0.440 | 0.225 | 3.600 | 2961 |
| Prior shelf proposals and crop classifier | original | 4/18 | 12 | 25.0% | 22.2% | 0.235 | 0.154 | 0.042 | 0.571 | cached proposals |
| Prior shelf proposals and crop classifier | crowded | 36/125 | 40 | 47.4% | 28.8% | 0.358 | 0.125 | 0.058 | 2.943 | cached proposals |

### Brand coverage and limits

The crop classifier used 700 training crops (Coca-Cola 121, Pepsi 166, Sprite 107, Fanta 87, 7UP 85, Other 134). Crops share their source photos and scene groups. The crop count is separate from the number of shelf photos.

| Crowded reference | Coca-Cola | Pepsi | Sprite | Fanta | 7UP |
|---|---:|---:|---:|---:|---:|
| Expanded YOLO11n · 416 px | 22/71 | 0/16 | 0/29 | 0/2 | 0/7 |
| Expanded YOLO11n · 960 px | 36/71 | 9/16 | 23/29 | 0/2 | 2/7 |
| Expanded YOLO11s · 416 px | 30/71 | 0/16 | 0/29 | 0/2 | 0/7 |
| Expanded YOLO11s · 960 px | 70/71 | 4/16 | 0/29 | 0/2 | 0/7 |
| Reviewed continuation YOLO11n · 416 px | 28/71 | 0/16 | 0/29 | 0/2 | 0/7 |
| Reviewed continuation YOLO11n · 960 px | 8/71 | 5/16 | 20/29 | 0/2 | 2/7 |
| Reviewed continuation YOLO11s · 416 px | 26/71 | 0/16 | 0/29 | 0/2 | 0/7 |
| Reviewed continuation YOLO11s · 960 px | 22/71 | 3/16 | 5/29 | 0/2 | 0/7 |
| COCO bottle and crop classifier | 23/71 | 8/16 | 24/29 | 2/2 | 5/7 |
| Prior shelf proposals and crop classifier | 30/71 | 1/16 | 5/29 | 0/2 | 0/7 |

With verified boxes supplied, the crop classifier's crowded top-choice brand scores were Coca-Cola 47/71, Pepsi 15/16, Sprite 23/29, Fanta 2/2, 7UP 5/7. Those scores measure recognition after localization.

### Model promotion checks

| Candidate | Development gate result |
|---|---|
| Reviewed continuation YOLO11n · 416 px | No crowded matches for Pepsi, Sprite, Fanta, 7UP. Higher original count MAE. |
| Reviewed continuation YOLO11n · 960 px | No crowded matches for Fanta. Higher original count MAE. Lower original F1. |
| Reviewed continuation YOLO11s · 416 px | No crowded matches for Pepsi, Sprite, Fanta, 7UP. Higher original count MAE. Lower original F1. |
| Reviewed continuation YOLO11s · 960 px | No crowded matches for Fanta, 7UP. Higher original count MAE. Lower original F1. |
| COCO bottle and crop classifier | Higher original count MAE. Lower original F1. |
| Prior shelf proposals and crop classifier | No crowded matches for Fanta, 7UP. Higher original count MAE. Lower original F1. |

### Dashboard decision and verification

The existing YOLO11n remains active because every candidate fell short of the development gate.
The best expanded crowded count MAE was 2.686, with 0.514 on the original photos under the same setting.
The existing dashboard analyzed a crowded cooler and a simple Fanta photo in Chromium. Approving six Pepsi and seven 7UP created one isolated SQLite scan. All five CSV rows matched the saved scan. Cancelling the simple photo preserved the same database state.

Two local comparison images show the reviewed annotations, current dashboard predictions, and reviewed YOLO11n at 416 pixels. On `sku-158` the current model matched 0 units and the candidate matched 23. On `mehar-1` the current model matched 1 of 13 units and the candidate matched 0. The images are stored in `outputs/day6/data-focused/comparison-images/` and stay local with the source photos.

The existing automated test suite passed all 57 tests. The benchmark latencies are measurements from this Windows CPU, including each approach's preprocessing and postprocessing. The measured performance covers fourteen development photos. Wider store and packaging coverage requires more evaluation.
A practical demonstration keeps all five brands and uses one clear shelf bay per photo. A staff member approves the counts before stock changes. This keeps the pilot useful while independent small-object coverage grows. Automatic five-brand reporting remains an open evaluation requirement.

The complete per-brand figures are in `outputs/day6/data-focused/per-brand-metrics.csv`. The full detector and localization records are in `benchmark-reviewed/comparison.json` and `two-stage-reviewed/report.json` under the same folder. The first expanded run remains in `benchmark/`.

## SoftDrinks-Fridges access and archive check

The Hugging Face catalog lists two Roboflow-style YOLO ZIPs containing 369 images in total. `Soft Drinks Bottles.zip` lists 247 images and 26 source classes. The linked Roboflow project lists Coca-Cola, Pepsi, Sprite, Fanta, and 7UP across different package types and credits the source under CC BY 4.0. Earlier review of the public samples verified real crowded cooler shelves. `Soft Drinks Refrigerators.zip` lists 122 images and five classes, whose names and annotation scope still need review. Use the bottle archive first for product labels. [Hugging Face dataset card](https://huggingface.co/datasets/HawkEyesAI/SoftDrinks-Fridges), [Roboflow bottle source](https://universe.roboflow.com/soft-drink/soft-drinks-bottles-vsyco)

The Hub requires manual access approval and returned HTTP 401 for a signed-out archive request. The public Hub metadata has no license field. Read the gated terms and compare each archive's license, class list, and annotation format with its source before using it. The image totals are catalog figures. Count unique training scenes, check all five brands, review box completeness and small objects, and screen for duplicate or overlapping scenes before including any files. [Hugging Face access instructions](https://huggingface.co/docs/hub/datasets-gated#access-gated-datasets-as-a-user)

## Automatic inference settings check

The active YOLO11n was evaluated at the two fixed settings on the same seven simple and seven crowded development photos. The automatic rule runs the 416-pixel setting first, with a 0.10 proposal threshold for the routing signal and 0.45 for the output. It retries at 960 only when four proposals are smaller than the area of a 32 × 32 pixel square after resizing to 416. Both profiles use the same checkpoint. The baseline detections matched the previous report on every image.

| Profile | Simple matches | Simple count MAE | Crowded matches | Crowded count MAE |
|---|---:|---:|---:|---:|
| 416 only | 5/18 | 0.400 | 1/125 | 3.686 |
| 960 only | 2/18 | 6.457 | 14/125 | 8.400 |
| Automatic retry | 5/18 | 0.400 | 1/125 | 3.686 |

The first pass produced zero small candidates at or above 0.10 on every crowded photo. The retry triggered on zero of 14 photos. Even with perfect routing by photo type, the forced 960 setting would have worsened crowded counts for this checkpoint. The dashboard continues to use its verified 416-pixel settings. A future retry needs a second setting that lowers crowded counting error and a routing signal that recognizes difficult photos. The local results and per-photo decisions are in `outputs/day6/data-focused/automatic-profile/report.json`. This check used development photos only.
