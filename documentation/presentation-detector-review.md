# Day 6 presentation detector review

## Readiness decision

The local human-reviewed inventory workflow is usable for a university demonstration. Reliable automatic five-brand counts on a new supermarket aisle are still unverified. The current two modes stay in the dashboard. Day 7 is paused. The previously evaluated final test set was excluded from this work, and the fresh candidate photos were reserved before any prediction scoring.

## What limits detection

The existing validator passed all 196 training images and 14 development images in the Roboflow v12 expansion. The 196 training images include 134 recorded scene groups and 20 negatives. The five-class map agrees with both displayed model profiles. Previous visual audits removed a Mojo bottle labeled Coca-Cola, a store-brand cola labeled Pepsi, and ginger ale labeled 7UP. Missing labels, repeated cooler views, and confusing package variants reduced the number of usable photos available from the large exports.

| Brand | Training images containing brand | Training boxes | Boxes smaller than 32 × 32 at 640 px | Crowded development labels |
| --- | ---: | ---: | ---: | ---: |
| Coca-Cola | 92 | 450 | 98 | 71 |
| Pepsi | 87 | 405 | 97 | 16 |
| Sprite | 94 | 357 | 35 | 29 |
| Fanta | 82 | 310 | 77 | 2 |
| 7UP | 85 | 235 | 13 | 7 |

The current Crowded model matched 17 of 57 small development boxes and 43 of 68 larger ones at the 30% cutoff. Using its existing proposals down to 1% confidence, a box overlapped 118 of 125 crowded reference units at 0.50 IoU if brand was ignored and each box was used once. The table below separates the possible error mechanisms for each reference unit. The categories are per-unit possibilities. They do not imply that accepting every low-confidence box would produce a correct count.

| Brand | Correct brand at or above 30% | Correct brand only below 30% | Only a different brand overlaps | No box overlaps enough |
| --- | ---: | ---: | ---: | ---: |
| Coca-Cola | 37 | 25 | 5 | 4 |
| Pepsi | 5 | 8 | 2 | 1 |
| Sprite | 16 | 6 | 7 | 0 |
| Fanta | 0 | 2 | 0 | 0 |
| 7UP | 2 | 1 | 2 | 2 |
| **Total** | **60** | **42** | **16** | **7** |

For this checkpoint and these crowded photos, a weak correct-brand score was more common than a complete localization miss. Pepsi and Fanta illustrate that problem. For 7UP, both localization and brand assignment still matter. Hard negatives matter too. Previous visual review showed Pepsi multipack cartons counted as individual drinks and a Mountain Dew bottle predicted as Sprite. A classifier can revisit an overlapping proposal, while a missing box requires better localization. The earlier two-stage detector increased some matches and also produced excessive extra boxes. Higher resolution, fixed tiles, row crops, and automatic routing also had consistency or latency problems. [Prior labeling and two-stage experiments](data-focused-evaluation.md) [Earlier training comparison](roboflow-bottles-evaluation.md) [Shelf cropping comparison](shelf-row-follow-up.md)

## Measured confidence change on development photos

Swept 5%, 10%, 15%, 20%, and 25% against the current 30% cutoff with the same weights, 640-pixel input and overlap settings. These 14 images were already used for development. The 20% trial had the strongest crowded F1 and lower counting error among those tested. It produced extra detections on the simpler images. It is one development result, and the existing settings remain in use.

| Crowded development at 640 px | Correct of 125 | Extra boxes | Precision | Recall | F1 | Count MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Current 30% | 60 | 22 | 73.2% | 48.0% | .580 | 2.200 |
| Trial 20% | 73 | 34 | 68.2% | 58.4% | .629 | 2.000 |
| Trial 10% | 85 | 96 | 47.0% | 68.0% | .556 | 2.571 |
| Trial 5% | 94 | 163 | 36.6% | 75.2% | .492 | 4.400 |

At 20%, Pepsi matched seven instead of five, Fanta one instead of zero, and 7UP still matched two. On the simple photos, Crowded matched zero of 18 at both 30% and 20%, with one and five extras respectively. The recorded Standard reference matched five of 18 and had a count MAE of 0.400. The Crowded checkpoint's ranking-based metrics are mAP50 0.433 and mAP50–95 0.252 from the same cached predictions. Changing the operating cutoff did not change the ranking used for those metrics. The warm 640-pixel full-frame baseline ran at a median 236 ms in the shelf-row study. [Standard and Crowded reference](scan-modes.md#development-selection)

Local evidence in `outputs/day6/presentation-study/` includes `prediction-coverage.json`, `lower-cutoff-evidence.json`, `development-counts.csv` with 70 photo-and-brand rows, and `development-comparisons/` with 14 annotated comparisons covering all development photos, including negatives.

## Dashboard rehearsal

Chromium processed a simple Fanta development photo in Standard and a Pepsi and 7UP cooler in Crowded. Standard predicted one Fanta and one 7UP, and review corrected that to two Fanta. Crowded predicted three Pepsi, one Sprite and two 7UP, and review set the recorded quantities to six Pepsi and seven 7UP. The two approved scans produced two distinct model versions and ten matching CSV rows. SQLite integrity passed, a page refresh kept the stock counts, and cancelling another review added no scan. The phone mode selector fit at 390 pixels. The initial browser harness read the selector before it had rendered after navigation. The final run waited for the selector. Model profiles, frontend, backend, and the live database were preserved. The final browser artifacts are in `outputs/day6/scan-modes/browser-presentation-readiness-retry/`.

## Online sources and evaluation candidates

| Source | Evidence and decision |
| --- | --- |
| [Flickr license-filtered public search](https://www.flickr.com/search/?text=soda%20aisle&license=4%2C5%2C9%2C10) | Downloaded and decoded 33 shortlisted photos after checking license references on their individual publisher pages. Screened out prior capture groups, irrelevant content, isolated products, and photos unsuitable for full shelf labels. The remaining candidates include commercial coolers and distinct retail displays. [Flickr license information](https://www.flickr.com/services/api/flickr.photos.licenses.getInfo.html) |
| [Adithya's Soft Drinks Fridge](https://universe.roboflow.com/adithya-pel3y/soft-drinks-fridge) | Publisher lists 70 images under CC BY 4.0. The four public previews show real stocked coolers and Coca-Cola, Sprite and Fanta. At least two views repeat the same scene. Pepsi and 7UP are outside the publisher's class list. One cooler is reserved in the prospective evaluation pool. |
| [ShelfAuditing Cold-Drink-Detection](https://universe.roboflow.com/shelfauditing/cold-drink-detection-em7b4) | The CC BY 4.0 publisher lists 33 project images and labels for all five brands, with 97 images advertised by one generated export. Audit the original images, coverage, and annotation quality before counting usable examples. The workspace received HTTP 403 from the public project page during the access check. |
| [IIMA Inventory Display Tracking, version 2](https://universe.roboflow.com/iimacapstone/inventory-display-tracking-in-retail-stores-using-computer-vision/dataset/2) | The publisher lists 269 project images under CC BY 4.0 and all five brands. Prior audits used selected retail examples from this project. Screen the full export against existing scene IDs and images before using any new scene. Good first archive for the weak classes. |
| [masterDataset](https://universe.roboflow.com/sample-aoipo/masterdataset) | CC BY 4.0 catalog lists roughly 5,000 project images and all five brand families. Count only verified original retail photos after checking the ZIP, labels, augmentation, licensing credits, and capture groups. Useful bulk lead after the first archive. |
| [sdf, version 1](https://universe.roboflow.com/soft-drinks/sdf-gtlpa/dataset/1) | Publisher lists all five brands and 10,519 generated version images. Four public examples showed an isolated can, a logo, and two handheld products. This limited screen gives no basis for counting it as a dense-shelf source. |
| [HawkEyesAI SoftDrinks-Fridges](https://huggingface.co/datasets/HawkEyesAI/SoftDrinks-Fridges) | The bottles archive needs account approval and a signed-out request returned HTTP 401. Its listed bottle project was already supplied locally as the Roboflow v12 ZIP. The other ZIP lists 122 images and five classes. Check its exact product labels and reuse conditions before including it. |

The 41 candidate files include 33 Flickr photos and eight licensed previews from the two publicly screened Roboflow projects. The audit recorded author, license, source and SHA-256 for each file. It found no exact or difference-hash matches against the 196 training and 14 development photos. A crop-sensitive screen checked 2,310 pairs between those 210 images and the 11 shortlisted candidates and raised zero flags. Visual review caught the repeated Adithya cooler that the hash screen missed. The shortlist stays outside training and tuning. It still needs retail 7UP positives, complete manual labels, final group review, and a frozen test manifest. Eleven shortlisted images are not an 11-image five-brand test result.

## Training and evaluation handoff

1. Sign in to Roboflow and open [IIMA Inventory Display Tracking v2](https://universe.roboflow.com/iimacapstone/inventory-display-tracking-in-retail-stores-using-computer-vision/dataset/2). Click **Download Dataset** or **Download This Dataset**, choose **YOLOv8**, choose **Download ZIP to computer**, and leave the ZIP in the project's `dataset/` folder. Preserve the README files in the ZIP. If a second export is available, follow the same steps at [masterDataset](https://universe.roboflow.com/sample-aoipo/masterdataset). [Roboflow download instructions](https://docs.roboflow.com/datasets/create-and-upload/download-a-dataset)
2. Separate new training and evaluation sources by capture group before training. Check exact duplicates, cropped copies, repeated store visits, class identities, and missing labels. Count one box per identifiable visible bottle or can. Exclude multipacks and fully hidden units. Keep synthetic compositions in training only. Prioritize small 7UP examples, independently filmed coolers, Fanta and Pepsi with confusing lookalike brands, and shelves with absent product classes.
3. Compare pretrained YOLO11n and YOLO11s on the same expanded split and seed. Give real shelf photos priority and retain some close shots to protect simple-image performance. Run a short smoke training first. Test larger input only if small-object development recall improves without excessive extra boxes. Record CPU inference speed for any candidate. An older local CPU run on 196 images took about 8 minutes for 5 YOLO11n epochs and 15 minutes for 4 YOLO11s epochs. The local Python environment reports CPU-only PyTorch. A Colab session could speed up larger training runs if its GPU is available. In Colab select **Runtime → Change runtime type → GPU** and verify with `nvidia-smi`. Project data requires approval before upload to that third-party service. [Ultralytics YOLO11 models](https://docs.ultralytics.com/models/yolo11/) [Google Colab availability](https://research.google.com/colaboratory/faq.html)
4. Freeze the candidate model hash, image size, confidence and suppression on development evidence. Reserve 10–15 genuine independent photos across simple, moderate and dense shelves, with all five brands represented and at least one hard negative. Compare the same reference boxes against both current modes and any frozen candidate. Measure precision, recall, F1, mAP50, mAP50–95, count MAE and latency. Include all photos in the report. Apply the 80% precision and recall target to the fresh results and inspect each brand. Use that result to decide whether to replace a mode and rerun the real dashboard workflow against an isolated database.

No retraining was run on the incomplete candidate pool. The 500–1,000 useful training image goal and the fresh-test performance target remain open. Present the current demo as AI-assisted inventory counting with explicit human review and show the development comparisons alongside the measured limitations.
