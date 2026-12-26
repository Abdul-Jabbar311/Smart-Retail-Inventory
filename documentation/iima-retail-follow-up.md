# Day 6 IIMA retail shelf follow-up

## Dataset audit

The supplied IIMA v2 export is marked CC BY 4.0. ZIP validation checked all 574 entries, including directory entries, before extraction. The archive contained 197 training, 57 validation, and 27 test image-label pairs. The export was resized to 640 × 640 by stretching. The publisher's splits were reviewed for related scenes before any files were used. [IIMA source and license](https://universe.roboflow.com/iimacapstone/inventory-display-tracking-in-retail-stores-using-computer-vision/dataset/2)

| Product and dashboard ID | Source bottle ID | Source can ID | Source images containing product | Source boxes | Source small boxes | Added training boxes | Merged training boxes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Coca-Cola · 0 | 2 | 3 | 85 | 1,326 | 71 | 43 | 493 |
| Pepsi · 1 | 17 | 18 | 68 | 635 | 9 | 42 | 447 |
| Sprite · 2 | 19 | 20 | 63 | 521 | 24 | 22 | 379 |
| Fanta · 3 | 6 | 7 | 57 | 447 | 14 | 22 | 332 |
| 7UP · 4 | 0 | 1 | 69 | 372 | 5 | 22 | 257 |

Source totals include all valid rows before visual screening. A small box covers less than a 32 × 32 pixel square when the image is resized to a 640-pixel long side. The archive label reader found 4,967 boxes and 57 valid polygons across all 23 source classes. Polygon-to-box conversion encloses the visible outline in a rectangle. Source labels sometimes omitted obvious individual products or included multipacks. Visual review also found Alamy, Shutterstock and Getty watermarks. Those photos and their edits were excluded. Original source files are retained separately from derived data.

The training copy combines 196 existing examples and 20 reviewed IIMA views from four capture groups. One group was already represented in the existing training snapshot, bringing the merged total to 137 groups. Three views are checked negatives, including a display of cartons that should not count as stock units. Related views were grouped using shelf fixtures and source images. The source comparison detected crops that basic image hashes missed. The prepared training split has 216 images and 1,908 boxes. Only one of the 151 new boxes is small at the 640-pixel scale, and it is Fanta. The new 7UP labels mainly show close bottles. The existing 14 development photos and their label files passed byte-for-byte checks. Benchmark training and preview copies remain in ignored directories.

## Fresh independent evaluation

The evaluation set has 12 genuine retail shelf, display or cooler photos representing 12 recorded scenes. There are three negatives, including an empty section and a multipack display, and two scenes with at least 15 readable products. The labels cover all five brands. IIMA scenes for evaluation were set aside as whole capture groups. Flickr and Adithya photos remained outside the training copy. Labels use the original published layout or an explicitly recorded shelf-area crop, and count only individually identifiable visible bottles and cans. Transformed artwork, hidden product, and multipack outer packaging remain outside the count. [Adithya cooler source](https://universe.roboflow.com/adithya-pel3y/soft-drinks-fridge) [Flickr license information](https://www.flickr.com/services/api/flickr.photos.licenses.getInfo.html)

| Coca-Cola | Pepsi | Sprite | Fanta | 7UP | Total |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 39 | 33 | 17 | 14 | 15 | 118 |

The reference overlays were reviewed before seeing predictions. Format verification found zero errors. Exact and near-image hashes raised no matches. A separate local-feature screen compared the held-out images with 230 previously prepared training and development photos in 2,760 pairs and compared all 66 pairs within the test set. No pair crossed the matching threshold. These checks reduce detectable leakage and do not establish every source photo's identity with certainty. The previously evaluated eight-image final set was excluded. Attribution, hashes, crop coordinates, label counts, and verification are stored with the ignored evidence under `outputs/day6/iima-study/`.

## Model comparison rule

Keep the two current dashboard profiles as baselines. Fine-tune locally from the verified YOLO11n and YOLO11s checkpoints, using the same 216 training images. Mild position, scale, color and mosaic augmentation helps the models see the reviewed products in varied contexts. Validation retains simple and crowded examples. Use the existing development photos to compare candidate confidence thresholds and grid sizes. Once selected, freeze the checkpoint hash and settings before running any candidate on the fresh set. Deployment remains paused. [Earlier Day 6 results](presentation-detector-review.md)

## Training and development results

Both CPU smoke runs completed, then each model trained for four epochs with seed 42. YOLO11n trained at 512 pixels in 613 seconds and YOLO11s at 640 pixels in 1,036 seconds. Mild mosaic was limited to the early epochs. The longer run times include overlapping CPU use on the i7-1165G7. Each candidate was evaluated at 640 and 800 pixels and at 20%, 25%, and 30% confidence on the same 14 development photos. The two existing runtime checkpoints were preserved.

| Crowded development, 125 labeled units | Correct | Extra boxes | Precision | Recall | F1 | Count MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Current Crowded, 640 px at 30% | 60 | 22 | 73.2% | 48.0% | .580 | 2.200 |
| Best YOLO11n trial, 640 px at 20% | 49 | 33 | 59.8% | 39.2% | .473 | 2.486 |
| Selected YOLO11s trial, 800 px at 30% | 75 | 26 | 74.3% | 60.0% | .664 | 1.714 |

YOLO11s at 800 pixels and 30% was the only trial that passed the development gate. It matched 28 of 57 small units compared with 17 for current Crowded. It matched one of 18 products on the simple development photos, where the current Standard reference matched five. The threshold, image size, remaining prediction settings and checkpoint digest were frozen before independent inference. Supporting records are `candidate-n/recipe.json`, `candidate-s/recipe.json`, `development-leaderboard.json`, and `frozen-profiles.json` in the ignored study folder.

## Independent results and decision

All modes saw the same 12 fresh photos and 118 reference units. A match requires the right brand and at least 50% overlap with an unused reference box. Count MAE averages absolute count error across all photo and product pairs. CPU timing includes warm prediction and filtering at the common 1% proposal floor, and excludes browser overhead.

| Frozen profile | Correct | Extra boxes | Precision | Recall | F1 | mAP50 | mAP50–95 | Count MAE | Median CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Standard, 416 px | 9 | 39 | 18.8% | 7.6% | .108 | .032 | .016 | 2.067 | 41 ms |
| Current Crowded, 640 px | 50 | 14 | 78.1% | 42.4% | .549 | .508 | .264 | 1.300 | 165 ms |
| IIMA YOLO11s, 800 px | 57 | 15 | 79.2% | 48.3% | .600 | .570 | .293 | 1.200 | 359 ms |

| Product | Reference count | Current Crowded matches | IIMA candidate matches |
| --- | ---: | ---: | ---: |
| Coca-Cola | 39 | 22 | 24 |
| Pepsi | 33 | 12 | 10 |
| Sprite | 17 | 4 | 11 |
| Fanta | 14 | 2 | 2 |
| 7UP | 15 | 10 | 10 |

The candidate matched 38 of 58 products across the two crowded photos, up from 28 for current Crowded. The candidate also gave two fewer correct matches in simple photos and one fewer across the four moderately populated photos. Pepsi recall went from 36.4% to 30.3%. Fanta recall was 14.3% for both models and 7UP recall was 66.7% for both. The candidate produced three extra boxes across the negatives, compared with one for current Crowded. The two dense examples had readable targets, but none of the 118 fresh labels met the study's small-box area cutoff after the shelf crops. The observed small-box gains are development results only.

The predeclared promotion check required improvement in detection and counting while preserving recall for Pepsi, Fanta, and 7UP. The Pepsi regression blocked promotion. Current Crowded also had more photo-and-brand pairs with exact counts, 60.0% compared with 58.3%. The existing two profiles remain active, both IIMA checkpoints are retained, and no result from the fresh set was used to choose another threshold. The valid demo scope remains AI-assisted counting with human review. The 80% precision and recall target was not met. Per-photo comparisons and the 60 actual-versus-predicted count rows are under `outputs/day6/iima-study/fresh-results/`.

## Dashboard verification

Chromium used two separately started dashboard instances and temporary SQLite databases. One used both active profiles. The other used Standard and a Crowded preview configured with the frozen IIMA checkpoint. Both agreed with the offline predictions. The dense IIMA shelf held 28 reviewed units. Current Crowded predicted 15 units, all of which matched. The candidate predicted 20 units, 19 of which matched. Both interfaces accepted the corrected counts. Each verification recorded two scans with the expected model versions and ten matching CSV rows. Refresh preserved inventory, cancellation created no scan, and the mode selector fit at phone width. The live dashboard profiles and inventory database stayed in place. Results are in `outputs/day6/scan-modes/browser-iima-active/` and `outputs/day6/scan-modes/browser-iima-candidate/`.

## Experimental local comparison

The user approved adding **Enhanced Mode** as a separate comparison option. Scan Shelf now offers Standard YOLO11n at 416 pixels, Crowded Shelf YOLO11s at 640 pixels, and the experimental IIMA YOLO11s at 800 pixels. Standard remains the default. Review and explicit confirmation are required for every mode. The candidate uses the frozen 30% confidence threshold and checkpoint hash. Existing checkpoint files and model manifests were verified unchanged.

Chromium uploaded the same 28-item shelf photo in each mode. Standard predicted zero, Crowded Shelf predicted 15, and Enhanced predicted 20. The browser counts agreed with the prior benchmark. Reviewers approved the 28 verified units for each scan. Three SQLite records carried three distinct model versions, and all 15 CSV product rows matched the database. The chart and counts survived refresh, cancellation saved nothing, and the three mode labels fit a 390-pixel screen. The dashboard suite passed 60 tests, the Day 6 worktree passed 61, and the runtime dependency check passed.

The live local comparison uses `http://127.0.0.1:8501/scan` and its own demo database. The `outputs/demo-shelf-images/` folder contains all 12 images used for the independent evaluation, with sources, license notices and human-reviewed counts. Use the same image and cancel between modes to compare without saving a scan. Browser evidence is under `outputs/day6/scan-modes/browser-enhanced-comparison-verified/`. Deployment remains paused.
