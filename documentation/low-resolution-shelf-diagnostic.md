# Low-resolution shelf diagnosis

The 547 × 365 original JPEG produced the same counts in the browser and backend. Both loaded `retail-yolo11s-iima-dinov2-v1` with the verified IIMA localizer and DINOv2 classifier. The review of the supplied photo was cancelled in an isolated database. The photo, its annotations and its screenshots are stored locally outside Git.

## Supplied photo

The shelf rows were examined before model inference. The reference covers individually identifiable visible units. Several labels were too blurred, partly hidden or too similar to another brand to identify confidently. The central group has 14 Pepsi-like labels. Those bottles are marked tentative. No Coca-Cola labels could be confirmed from the supplied pixels. A zero verified count means that a brand could not be confirmed in the reviewed regions.

| Brand | Confirmed visible | Tentative | Dashboard suggestions on full photo | Suggestions in scored regions |
| --- | ---: | ---: | ---: | ---: |
| Coca-Cola | 0 | Unresolved dark bottles | 30 | 2 |
| Pepsi | 0 | 14 | 1 | 0 |
| Sprite | 9 | Unreadable labels excluded | 8 | 8 |
| Fanta | 13 | Unreadable labels excluded | 4 | 2 |
| 7UP | 6 | Unreadable labels excluded | 0 | 0 |

A correct match needs the confirmed brand and 50% box overlap with a visible reference unit. The model matched **8 of 28 confirmed bottles**, with 4 extra boxes in the scored regions and 20 misses. Thirty-one other suggestions fell in ambiguous regions and could not be verified. On the scored regions, precision was 66.7%, recall was 28.6%, F1 was 0.400, mAP50 was 0.274, mAP50–95 was 0.196 and counting MAE was 4.00 units per brand. One of five scored brand counts was exactly right, including absent brands. These figures describe a partially labeled diagnostic scene. They cannot establish the accuracy on the entire photo.

## What caused the misses

- **The localizer lost boxes.** At the raw 5% proposal floor, it found an overlapping box for 19 of the 28 confirmed units. Only 12 still had a proposal at the 10% floor used in the two-stage pipeline. Nine confirmed bottles had no proposal at the measured raw floor.
- **The classifier struggled with the packaging.** When supplied with manually drawn boxes, DINOv2 labeled 7 of 9 Sprite, 7 of 13 Fanta and 4 of 6 7UP correctly before applying a confidence cutoff. Better boxes alone would still leave ten brand errors. Twenty-six of the 30 Coca-Cola suggestions had scores of at least 45%, where the existing profile keeps the YOLO brand. Most are in regions where the source label could not be verified.
- **The input was low-resolution and the model was also at fault.** Many bottle fronts occupy roughly 15–20 source pixels across. Resizing the same JPEG supplies more pixels for inference and cannot recover label detail that was lost in the original. The fresh photos also produced wrong brands on clear unrelated products, including a green Mountain Dew bottle classified as Sprite. New model failures on readable items show that the problem extends beyond resolution.
- **Duplicate suppression was not the main failure on the attachment.** None of the extra predictions met the same-brand duplicate match rule inside the scored regions. A fresh single-brand Pepsi case still produced one extra box. The existing suppression and human review remain necessary when adjacent bottles overlap.

The browser and backend received identical image bytes and reported the same version and counts. No wrong checkpoint, browser resizing discrepancy or new reference annotation defect was found. The earlier training audit describes limited coverage of tiny products and package variants. This diagnosis does not prove which additional labels would fix those gaps. [Previous selection and annotation audit](presentation-model-selection.md)

## Bounded comparison

Previous studies found that permissive crop merging could add false positives. This round used the original 14 development images, resampled to a 640-pixel long edge where needed. The candidates tested a larger full-frame input, a brand check, and two overlapping views with stricter acceptance. A new box from a crop needed detector and classifier brand agreement and had to avoid overlapping an already accepted box.

| Development profile | Matched / 143 | Extra boxes | F1 | Count MAE |
| --- | ---: | ---: | ---: | ---: |
| Current presentation detector | 82 | 37 | .626 | 1.057 |
| 1152-pixel full-frame input | 79 | 75 | .532 | 1.329 |
| Recheck brands, including high-confidence boxes | 84 | 39 | .632 | 1.086 |
| Add independently agreed boxes from overlapping views | 91 | 43 | .657 | .986 |
| Recheck brands and add overlapping-view boxes | 88 | 44 | .640 | 1.043 |

Overlapping views were frozen on development results before scoring new photos. They returned the same boxes on the attachment. On the attachment, a larger full frame returned six correct matches and six extras in scored regions. Rechecking brands returned nine matches and seven extras. Neither result justified changing the production thresholds from a diagnostic photo.

## Fresh independent evaluation

Nine licensed source photos contained 36 reviewed units across all five brands. They cover a single-brand Pepsi fridge, mixed-brand supermarket shelves, crowded cans, small bottles behind glass, a tilted and partially hidden market bottle, an isolated large bottle, an almost empty shelf and non-target drinks in varied lighting. Two proposed photos were removed because the overlap check connected them to prior training images. The final nine raised no hash or crop-feature flags against 278 prior images, including the attachment. The split validator passed. The fresh set contains only two 7UP units.

| Fresh evaluation | Correct / 36 | Misses | Extra | Precision | Recall | F1 | mAP50 | mAP50–95 | Count MAE | Exact brand counts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reviewed frames at their prepared resolution | 15 | 21 | 21 | 41.7% | 41.7% | .417 | .290 | .193 | .800 | 30 / 45 |
| Same frames at a maximum long edge of 640 pixels | 16 | 20 | 19 | 45.7% | 44.4% | .451 | .298 | .199 | .733 | 31 / 45 |

The current detector and the frozen overlapping-view candidate produced identical detections for both inputs. Each got all five quantities right on one of the nine photos. The two rows use the same scenes at different input sizes. Extra detections and misses can cancel in a count, so exact counts and box matches should be read together. The native inputs had 3 correct Coca-Cola matches out of 4, 12 Pepsi out of 17, and zero matches on the 6 Sprite, 7 Fanta and 2 7UP references. The low-resolution replay added one Fanta match. The missed classes and lookalike false positives confirm a generalization problem.

## Application decision

The candidate added no verified detection improvement on fresh photos. The existing presentation model remains active, along with its backups, the single automatic scan flow and human approval. Scan Shelf now flags images at or below 640 pixels on their long edge and prompts the reviewer to check for missed products and unreadable labels. The notice uses original decoded dimensions and leaves the counts untouched.

Show the model suggestions, correct a missed count, approve the scan and open its history and CSV for the university demonstration. The workflow is ready for a supervised presentation. Reliable unattended shelf counting and the 100% target remain unmet. Additional progress depends on representative labeled photos of small bottles, varied packaging and nearby lookalikes, followed by another independent test.

Chromium displayed the notice on the exact attachment and reproduced the backend counts. The attachment review was cancelled. Two separate approved scans verified SQLite history, the model version, ten matching CSV rows, refresh, and the 390-pixel upload layout. The isolated test left the demo inventory available for the presentation.

The local study includes the attachment count table, its conservative reference, before-and-after overlays, all nine independent comparisons and all per-brand rows in `outputs/day6/shelf-diagnostic/results/`. The model settings and photo provenance are also recorded locally. None of the photos, weights, screenshots or databases are attached to the repository.

## Evaluation photo credits

The Pexels photos were used locally for evaluation under the [Pexels license](https://www.pexels.com/license/). The vintage 7UP bottle is by Andrew Filer under [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/).

| Scene | Source |
| --- | --- |
| Single-brand Pepsi fridge | [Gökçe Gök](https://www.pexels.com/photo/9737410/) |
| Crowded mixed cans | [乾 黄](https://www.pexels.com/photo/27312375/) |
| Small bottles behind glass | [Sulav Jung Hamal](https://www.pexels.com/photo/18925023/) |
| Sprite cans in a refrigerated display | [Anurag Jamwal](https://www.pexels.com/photo/29336185/) |
| Vintage 7UP bottle | [Andrew Filer](https://commons.wikimedia.org/wiki/File:7-Up_bottle.jpg) |
| Partly occluded 7UP bottle at a market | [Aqsa Munir Ahmed](https://www.pexels.com/photo/18816966/) |
| Non-target bottles behind angled glass | [Esra Saltürk](https://www.pexels.com/photo/26969901/) |
| Near-empty shelves and unrelated products | [Kate Trifo](https://www.pexels.com/photo/4019401/) |
| Green soda lookalike in a fridge | [Erik Mclean](https://www.pexels.com/photo/9395975/) |
