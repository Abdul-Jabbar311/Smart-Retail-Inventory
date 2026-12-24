# Day 6 five-brand optimization

## Label and coverage audit

Each cell gives the number of labeled images, bounding boxes, and recorded scene groups in that order. The order of brands is the application's five-class order. One shelf photo can add many boxes while adding only one scene.

| Brand | Original training | Previous crowded training snapshot | Original validation | Previous crowded validation | Balanced training |
|---|---:|---:|---:|---:|---:|
| Coca-Cola | 32 / 48 / 12 | 49 / 360 / 17 | 2 / 7 / 2 | 3 / 71 / 3 | 41 / 174 / 18 |
| Pepsi | 37 / 54 / 11 | 60 / 319 / 16 | 2 / 4 / 2 | 1 / 5 / 1 | 49 / 258 / 18 |
| Sprite | 37 / 55 / 12 | 50 / 168 / 15 | 1 / 2 / 1 | 1 / 28 / 1 | 44 / 136 / 18 |
| Fanta | 35 / 51 / 15 | 42 / 184 / 17 | 2 / 4 / 2 | 1 / 3 / 1 | 41 / 148 / 19 |
| 7UP | 36 / 51 / 12 | 46 / 85 / 14 | 1 / 1 / 1 | 1 / 2 / 1 | 42 / 82 / 16 |

At 960 pixels, the previous YOLO11s checkpoint produced boxes with at least 0.50 intersection over union over all five Pepsi targets. It assigned other brands to those boxes even at the 0.01 prediction floor. Lowering the operating confidence alone could not resolve the Pepsi confusion in that photo. The earlier crowded scenes also represented each weak brand in only one image.

The box-by-box audit found three problems in the former validation reference. A clear Sprite Zero bottle was marked as Fanta. One 7UP target showed a Mountain Dew logo, and a second contained a back label with an unverified identity. The reviewed copy relabels Sprite Zero and removes the two 7UP rows. For reproducibility, the earlier images, labels, and metrics are preserved separately. The follow-up benchmarks use the corrected reference for every candidate.

## Additional data

| Use | New scenes | Review and license |
|---|---:|---|
| Training | 4 | Reviewed original retail shelf crops showing Pepsi cans, 7UP cans and bottles, Fanta cans and bottles, and look-alikes. CC BY 4.0, credited to iimacapstone. A watermarked preview was excluded. [Roboflow project and license](https://universe.roboflow.com/iimacapstone/inventory-display-tracking-in-retail-stores-using-computer-vision) |
| Training | 1 | Angled Pepsi bottle shelf crop. CC BY-NC 2.0, Like_the_Grand_Canyon. [Soda aisle #7](https://www.flickr.com/photos/like_the_grand_canyon/27973109865/) |
| Crowded validation | 1 | A separately published real cooler scene with seven 7UP and six Pepsi units. CC BY 4.0, mehar. The low-light photo has visible moiré. [Roboflow project and license](https://universe.roboflow.com/mehar/fianl) |
| Crowded validation | 1 | An independent angled scene with five readable Pepsi bottles. Other drinks and signage provide hard negatives. CC BY-NC 2.0, Like_the_Grand_Canyon. The photographer is shared with one training source. The image is from a different year and shows a different shelf arrangement. [Soda aisle](https://www.flickr.com/photos/like_the_grand_canyon/4614383476/) |

The 115 training images retain all 93 original training images, all 12 previous dense training photos, up to one existing crop per scene with Pepsi, Fanta, or 7UP, and five new shelf crops. The five new shelf scenes add eight Coca-Cola, 72 Pepsi, 33 Sprite, seven Fanta, and 16 7UP boxes. Removing repeated crops lowered the total box count and increased the number of recorded source groups for all brands. 7UP still has the lowest number of labeled boxes. The development validator found no format or coverage errors on the training snapshot. There were no exact or near visual duplicates across the training and revised validation photos at the 16-bit threshold for a 256-bit difference hash. Group assignments use source identity and visual review because full capture metadata is unavailable.

The original seven development photos and labels are byte-identical. The corrected crowded set uses seven photos with 125 reviewed units, including two negative scenes. It contains 71 Coca-Cola, 16 Pepsi, 29 Sprite, two Fanta, and seven 7UP labels. Presence in one crowded scene still limits generalization for Fanta and 7UP. Unreadable products, pictures on packages or signs, and multipacks were excluded. The final independent test remains separate from model selection.

## Training and selection procedure

The YOLO11n candidate starts from the original application checkpoint. YOLO11s starts from the previous crowded checkpoint. Both train at 640 px with AdamW, a 0.00035 initial learning rate, the first ten layers frozen, and small changes to lighting, angle, and size. The training engine retains the prior 12-image validation split for the checkpoint-loss record. The later shared comparison uses the corrected labels for selection. Saved prior weights and raw data are preserved.

The operating settings are shared across the original and crowded validation sets for each candidate. The grid compares 416, 640, 960, and 1280 px and three duplicate-suppression configurations. An initial five confidence cutoffs were expanded to 15 by applying the additional cutoffs to the same saved predictions. Previously saved models use their recorded operating settings. Detection matches use one-to-one, class-correct overlap of at least 0.50. Count MAE averages absolute errors over all image/brand combinations. mAP averages the ranked precision and recall curve over classes with reviewed labels. The reports use a 0.01 prediction floor for AP. Latency is the median for the same images on a four-thread Intel Core i7-1165G7 CPU.

A replacement must match at least one labeled unit of every brand in crowded validation, improve crowded matches and count MAE, and preserve the original validation F1 and count MAE. Model choice ranks eligible settings by macro recall, which gives each brand equal weight. If a checkpoint fails the replacement checks, its displayed research setting prioritizes options that keep counting error within the current model's levels. The report also records the lowest crowded counting error separately. The dashboard model remains active until these checks pass. Source photos, label crops, licensed derivatives, screenshots, and checkpoints stay local. Training metadata and validation JSON can be reproduced with `model.balance_data`, `model.crowd_train`, `model.crowd_eval`, and `model.balance_report`.

The local source and corrected-label audit files are `outputs/day6/balanced/data/audit.json` and `outputs/day6/balanced/crowded-reviewed/audit.json`. License links and source IDs are recorded there for every new image.

## Shared validation results

The new YOLO11n completed 5 epochs in 4.3 minutes. YOLO11s completed 4 epochs in 6.8 minutes.

| Model and split | Matched | Extra | Precision | Recall | F1 | mAP50 | mAP50–95 | Count MAE | Warm CPU ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Current YOLO11n · original | 5/18 | 7 | 41.7% | 27.8% | 0.333 | 0.410 | 0.197 | 0.400 | 54 |
| Current YOLO11n · crowded | 1/125 | 7 | 12.5% | 0.8% | 0.015 | 0.045 | 0.019 | 3.686 | 58 |
| Previous Day 6 YOLO11n · original | 2/18 | 39 | 4.9% | 11.1% | 0.068 | 0.114 | 0.073 | 1.171 | 388 |
| Previous Day 6 YOLO11n · crowded | 63/125 | 93 | 40.4% | 50.4% | 0.448 | 0.237 | 0.127 | 2.657 | 411 |
| Previous Day 6 YOLO11s · original | 2/18 | 25 | 7.4% | 11.1% | 0.089 | 0.019 | 0.004 | 1.000 | 500 |
| Previous Day 6 YOLO11s · crowded | 66/125 | 61 | 52.0% | 52.8% | 0.524 | 0.234 | 0.110 | 2.800 | 448 |
| Balanced YOLO11n · original | 5/18 | 31 | 13.9% | 27.8% | 0.185 | 0.147 | 0.063 | 1.257 | 81 |
| Balanced YOLO11n · crowded | 38/125 | 111 | 25.5% | 30.4% | 0.277 | 0.259 | 0.141 | 3.600 | 93 |
| Balanced YOLO11s · original | 6/18 | 6 | 50.0% | 33.3% | 0.400 | 0.472 | 0.196 | 0.400 | 135 |
| Balanced YOLO11s · crowded | 36/125 | 29 | 55.4% | 28.8% | 0.379 | 0.132 | 0.071 | 3.086 | 127 |
| Balanced YOLO11n final epoch · original | 2/18 | 17 | 10.5% | 11.1% | 0.108 | 0.062 | 0.044 | 0.943 | 308 |
| Balanced YOLO11n final epoch · crowded | 21/125 | 29 | 42.0% | 16.8% | 0.240 | 0.260 | 0.127 | 3.629 | 442 |

| Model | Same evaluation settings for both splits | Remaining checks for replacement |
|---|---|---|
| Previous Day 6 YOLO11n | 1280 px, confidence 0.30, IoU 0.45 across brands | No crowded matches for Fanta, 7UP; Higher original count MAE; Lower original F1 |
| Previous Day 6 YOLO11s | 960 px, confidence 0.10, IoU 0.45 across brands | No crowded matches for Fanta, 7UP; Higher original count MAE; Lower original F1 |
| Balanced YOLO11n | 640 px, confidence 0.35, IoU 0.65 within brands | No crowded matches for Pepsi, Sprite; Higher original count MAE; Lower original F1 |
| Balanced YOLO11s | 416 px, confidence 0.20, IoU 0.45 within brands | No crowded matches for Pepsi, Sprite, Fanta, 7UP |
| Balanced YOLO11n final epoch | 1280 px, confidence 0.35, IoU 0.65 within brands | No crowded matches for Fanta, 7UP; Higher original count MAE; Lower original F1 |

The lowest crowded counting error among the balanced runs was 2.029 with Balanced YOLO11s at 960 px, confidence 0.20, IoU 0.65 within brands. It matched 56 crowded units and reached 0.743 original count MAE.

### Crowded matches by brand

| Model | Coca-Cola | Pepsi | Sprite | Fanta | 7UP |
|---|---:|---:|---:|---:|---:|
| Current YOLO11n | 0/71 | 1/16 | 0/29 | 0/2 | 0/7 |
| Previous Day 6 YOLO11n | 48/71 | 2/16 | 13/29 | 0/2 | 0/7 |
| Previous Day 6 YOLO11s | 58/71 | 2/16 | 6/29 | 0/2 | 0/7 |
| Balanced YOLO11n | 35/71 | 0/16 | 0/29 | 1/2 | 2/7 |
| Balanced YOLO11s | 36/71 | 0/16 | 0/29 | 0/2 | 0/7 |
| Balanced YOLO11n final epoch | 18/71 | 1/16 | 2/29 | 0/2 | 0/7 |

The full per-brand precision, recall, AP, and counting MAE are saved to `outputs/day6/balanced/per-brand-metrics.csv`. The complete threshold grid is in `outputs/day6/balanced/comparison.json`.

### Integration decision

No candidate passed the combined validation checks, so the current dashboard detector stays active.
Independent final test results and a replacement dashboard verification remain pending.
The first browser upload revealed a zero-width box at the photo edge. The YOLO adapter now drops zero-area boxes and keeps valid detections. The offline score uses the same rule for all models. A separate Chromium session verified photo upload, prediction review, and cancellation against an isolated SQLite database.
The regression check and the full local suite passed with 57 tests. The dependency check found no broken requirements.
