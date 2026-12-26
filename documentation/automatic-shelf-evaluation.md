# Day 6 automatic shelf detection evaluation

Scan Shelf now has one upload workflow. It uses the existing IIMA YOLO11s checkpoint at 800 pixels with 30% confidence. The automatic routing experiment stays available to the backend for evaluation. It failed the independent counting comparison and was kept out of the dashboard. All five brands remain in the review form and inventory saves only after explicit approval.

## What caused the misses

On seven crowded development photos, the existing IIMA model missed 50 of 125 labeled units. For 23 misses, it proposed the right brand below the active threshold. For nine, only a wrong brand overlapped the unit. For 18, no proposal overlapped by at least 50%, even with an 8% proposal floor. Its 26 extra detections consisted of 20 boxes with insufficient overlap and six wrong-brand boxes. No extra box met the duplicate match rule on these seven photos. These measurements describe the development photos. The manually reported shelf photo was unavailable for diagnosis.

The training data has fewer 7UP boxes, and many images come from related captures or prepared compositions. The 20-image IIMA expansion added 151 boxes. One was smaller than a 32 × 32 pixel square at a 640-pixel long side. Clean training labels for tiny, partially hidden bottles and competing brands remain scarce. Small products lose detail when a whole aisle is downscaled. Limited examples of package variants and nearby lookalikes also make brand classification harder. [Training snapshot and source audit](iima-retail-follow-up.md#dataset-audit)

## Data audit

The prepared training set has 216 photos in 137 groups. The existing development set has 14 photos in 12 groups. Counts show how many images contain a brand and how many individual units are labeled. One image can count toward several brands.

| Brand | Training images | Training boxes | Development images | Development boxes | Fresh images | Fresh boxes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Coca-Cola | 97 | 493 | 5 | 78 | 2 | 9 |
| Pepsi | 94 | 447 | 5 | 20 | 2 | 15 |
| Sprite | 96 | 379 | 2 | 31 | 2 | 7 |
| Fanta | 85 | 332 | 3 | 6 | 2 | 9 |
| 7UP | 90 | 257 | 2 | 8 | 1 | 2 |

New online review produced ten separate evaluation scenes and two candidate training files. The training supplement is one Sprite Cherry checkout photo and one hard negative with Pepsi-branded crates holding Sosyo bottles. Both have verified source attribution and YOLO labels. Catalog previews and ambiguous scenes were excluded. Two training files do not address the main coverage gaps, so they were kept separate and no training was run in this follow-up. The existing checkpoints and their hashes were preserved. [Sprite Cherry by Phillip Pessar, CC BY 2.0](https://www.flickr.com/photos/southbeachcars/53987440582/) [Sosyo crates by Abhisek Sarda, CC BY 2.0](https://www.flickr.com/photos/reallynuts/3615551027/)

An exact hash and perceptual hash screen plus a crop-sensitive local-feature screen compared the new images with 272 previously used photos. The first pass flagged a Fanta and Diet Coke refrigerator photo against the existing training examples. That scene was removed before inference. The retained ten photos and both training supplements raised zero flags. The existing YOLO validator passed on the combined copy of the train, development and fresh test splits. Manual labels count identifiable visible bottles and cans. A brand logo on a crate, printed sign or outer multipack is outside the count.

## Development comparison

Only the original development photos were used to choose the routing experiment. They contain 18 simple and 125 crowded reference units. Automatic routing checks for at least five proposals at 16% confidence. It checks the 800-pixel IIMA model first and probes the older 640-pixel Crowded model if needed. It uses Standard for low proposal counts. When shelf evidence is sufficient, it reconciles IIMA proposals at 800 and 960 pixels and chooses one brand where boxes overlap. The settings and checkpoint hashes were frozen before fresh testing.

| Crowded development method | Correct | False detections | Recall | F1 | Count MAE |
| --- | ---: | ---: | ---: | ---: | ---: |
| Enhanced at 800 px | 75 | 26 | 60.0% | .664 | 1.714 |
| Enhanced at 960 px | 78 | 28 | 62.4% | .675 | 1.286 |
| Automatic routing and box agreement | 86 | 31 | 68.8% | .711 | 1.086 |
| Automatic shelf sections plus full image | 94 | 66 | 75.2% | .660 | 1.743 |
| Overlapping grid plus full image | 95 | 74 | 76.0% | .646 | 2.171 |

The routing experiment kept Standard's five correct matches, seven false detections and 0.400 count MAE on the simple development photos. Additional crops found more products on crowded development photos and raised false detections enough to worsen count error.

## Independent results

All four frozen profiles processed the same ten photos containing 42 labeled units. The set includes six retail photos or shelf crops and four supplementary scenes from a home, a hostel or a close-up. It spans simple, moderate and dense layouts. One dense scene has readable target products. The two 7UP positives are in one close-up. These limits matter when interpreting the results.

Precision measures how often the model was right when it marked a product. Recall measures how many labeled products it found. A match needs the same brand and at least 50% box overlap. F1 balances precision and recall. Average precision ranks the returned boxes by confidence. mAP averages AP over the five brands. Count MAE measures the average absolute difference across the 50 photo and brand pairs. Exact count measures how many of those pairs matched, including pairs with no products. Warm CPU times include image decoding and inference and exclude the browser.

| Frozen profile | Correct | False detections | Precision | Recall | F1 | mAP50 | mAP50–95 | Count MAE | Exact count | Median CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Standard | 4 | 30 | 11.8% | 9.5% | .105 | .207 | .139 | 1.28 | 66% | 106 ms |
| Crowded | 2 | 21 | 8.7% | 4.8% | .062 | .019 | .011 | 1.22 | 66% | 251 ms |
| Enhanced | 4 | 16 | 20.0% | 9.5% | .129 | .094 | .034 | 0.92 | 70% | 407 ms |
| Automatic experiment | 5 | 30 | 14.3% | 11.9% | .130 | .050 | .018 | 1.06 | 64% | 1,528 ms |

The automatic experiment correctly matched one additional product overall and produced 14 additional false detections compared with Enhanced. It matched no Sprite. Enhanced had the best counting MAE and achieved correct quantities across all five brands on two of ten photos. Automatic did so on one. On the 10-bottle Pepsi display, Crowded matched two Pepsi bottles and returned five false Fanta boxes. Automatic returned one false Fanta box. On the dense Hong Kong shelf, Enhanced matched three of the 17 units and the automatic experiment matched two. The 80% precision and recall targets were missed.

| Profile | Brand | Correct / visible | Precision | Recall | F1 | AP50 | AP50–95 | Count MAE | Exact count |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Enhanced | Coca-Cola | 3 / 9 | 60.0% | 33.3% | .429 | .217 | .145 | 0.80 | 70% |
| Enhanced | Pepsi | 0 / 15 | 0% | 0% | .000 | .000 | .000 | 2.00 | 70% |
| Enhanced | Sprite | 0 / 7 | 0% | 0% | .000 | .000 | .000 | 0.80 | 70% |
| Enhanced | Fanta | 0 / 9 | 0% | 0% | .000 | .000 | .000 | 0.70 | 70% |
| Enhanced | 7UP | 1 / 2 | 33.3% | 50.0% | .400 | .252 | .025 | 0.30 | 70% |
| Automatic | Coca-Cola | 2 / 9 | 20.0% | 22.2% | .211 | .065 | .048 | 1.10 | 50% |
| Automatic | Pepsi | 1 / 15 | 8.3% | 6.7% | .074 | .035 | .014 | 2.30 | 50% |
| Automatic | Sprite | 0 / 7 | 0% | 0% | .000 | .000 | .000 | 0.70 | 80% |
| Automatic | Fanta | 1 / 9 | 11.1% | 11.1% | .111 | .024 | .017 | 1.00 | 60% |
| Automatic | 7UP | 1 / 2 | 25.0% | 50.0% | .333 | .126 | .013 | 0.20 | 80% |

## Dashboard and evidence

The review image uses non-overlapping labels. Busy scans use number markers linked to the detection table. Tight areas can show only the colored outline. The table preserves the brand and confidence for every returned box. The human review step, stored model version, inventory history and CSV export use the existing inventory service and SQLite schema.

Chromium processed the two-bottle 7UP close-up and the dense Sogo photo. A reviewer corrected the counts before saving both scans. The browser predictions agreed with the offline comparison. SQLite passed its integrity check and recorded ten matching CSV rows. Refresh kept the approved counts, cancelling a third review added no scan, and the upload page fit at 390 pixels without horizontal scrolling.

All ten comparisons are in `outputs/day6/unified-study/fresh-results/` with the reference and predictions from each profile. `quantities.csv` has 50 actual-versus-predicted rows. `metrics.json` holds per-class metrics, image-level predictions, and CPU times. `fresh-data/provenance.json` records source links, author credit, license, hashes and crop coordinates. All photos, derived previews, and checkpoints stay in ignored folders.

The prototype is ready to demonstrate upload, AI suggestions and human correction. First improve representative crowded training coverage with independently captured, permission-cleared photos and complete boxes for all five brands. Prioritize Pepsi and Sprite packaging variants, dense 7UP shelf examples, Fanta cans and hard negatives. A further model comparison needs a new holdout once these ten photos have been evaluated. Day 7 deployment remains paused.

## Evaluation photo credits

| Scene | Photographer or project | License and source |
| --- | --- | --- |
| Pepsi store display | JeepersMedia | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) [Photo](https://www.flickr.com/photos/jeepersmedia/27193523532/) |
| Munchie Stop cooler row | Rusty Clark | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) [Photo](https://www.flickr.com/photos/rusty_clark/5998534667/) |
| Sogo supermarket cooler | Benson Kua | [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/) [Photo](https://www.flickr.com/photos/bensonkua/4052025468/) |
| Sprite shelf | Rajamangala University of Technology Thanyaburi | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) [Roboflow project](https://universe.roboflow.com/rajamangala-university-of-technology-thanyaburi-k7xnw/soft-drink-v6x74) |
| Stellina cooler | Sarah Stierch | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) [Photo](https://www.flickr.com/photos/sarahvain/53342612719/) |
| Home Fanta shelf | viZZZual.com | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) [Photo](https://www.flickr.com/photos/vizzzual-dot-com/2333227458/) |
| Two glass 7UP bottles | blmurch | [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/) [Photo](https://www.flickr.com/photos/blmurch/354638226/) |
| German cooler | bigbirdz | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) [Photo](https://www.flickr.com/photos/bigbirdz/4485029173/) |
| Ghana hostel cooler | acameronhuff | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) [Photo](https://www.flickr.com/photos/acameronhuff/865973960/) |
| Branded 7UP cooler with no visible units | kate on Flickr | [CC BY-NC-SA 2.0, local noncommercial evaluation](https://creativecommons.org/licenses/by-nc-sa/2.0/) [Photo](https://www.flickr.com/photos/kate/65906043/) |
