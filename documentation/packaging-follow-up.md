# Final Day 6 packaging follow-up

The exact 678 by 452 JPEG produced the same counts in the backend and Chromium. The scan used `retail-yolo11s-iima-dinov2-v1` with the verified IIMA localizer and DINOv2 brand classifier. I kept the attachment out of training, development and threshold selection. An exact hash, perceptual hash and crop-sensitive feature check found no flagged match among 300 previously used project images. The attachment and its marked copies stay local.

## Manual reference and exact-photo result

| Brand | Confirmed individual units | Outside confirmed count | Current dashboard | Offline trial |
| --- | ---: | --- | ---: | ---: |
| Coca-Cola | 17 | Rear caps without identifiable units | 14 | 14 |
| Pepsi | 17 | One tentative bottle at the right edge of row two | 10 | 10 |
| Sprite | 2 | — | 3 | 3 |
| Fanta | 6 | One reverse-facing bottle | 2 | 4 |
| 7UP | 0 | Four clear multipack fronts and two side faces with uncertain pack boundaries | 0 | 0 |

The 7UP wrapping identifies the brand. It does not show how many individual cans are inside each pack. The verified count follows the inventory rule for individually identifiable bottles and cans. The multipack region and two tentative single bottles were excluded from scoring.

The current model correctly matched 26 of 42 visible units at 50% overlap with the right brand. It made three extra detections and missed 16. Precision was 89.7%, recall 61.9%, F1 .732, mAP50 .628 and counting MAE 3.00 units per brand. The offline trial matched 27 units, made four extra detections and missed 15. Precision was 87.1%, recall 64.3%, F1 .740, mAP50 .656 and counting MAE 2.60 units per brand. Both matched the count for one of the five brands, including the zero count for individual 7UP cans.

## Why the products were missed

All nine confirmed Pepsi bottles on the top row matched. None of the eight confirmed Pepsi bottles on the second row matched. Three second-row bottles had no overlapping proposal at the 5% detector floor. Two had proposals below the 10% floor used by the hybrid. Three had eligible proposals that did not survive brand verification or box filtering. The second row contains more face graphics and side-facing labels. Detection confidence and crop-level classification were both limiting factors on that packaging.

The brand classifier recognized Pepsi on 16 of 17 manually cropped Pepsi bottles before thresholding. This isolates the classifier from the preceding localization step. Fanta missed five of six products. Three had no matching low-floor proposal, one proposal was below the active floor and one eligible proposal did not make the final output. The case demonstrates missed proposals and package-dependent classification under the verified production settings.

## Focused optimization and holdout checks

The trial reused the existing 800-pixel localizer and DINOv2 classifier. It tested agreement between normal product crops and label-centered crops on proposals omitted by the current hybrid. The row-supported variant also checked the size and position of an accepted nearby box before admitting certain weaker proposals. A box could not be added if its overlap or containment suggested an existing count. No new weights were trained. The attachment was used only for the final diagnostic comparison.

On the 14 development images, the current hybrid matched 96 of 143 units with 45 extras. Label-crop agreement matched 101 with 60 extras. Row-supported agreement matched 103 with 62 extras. Row support raised overall count MAE from .914 to 1.057 and did not qualify for promotion. It was frozen for comparison on the two existing training-independent holdouts. These are regression checks on previously recorded real shelf scenes, separate from the new user attachment.

| Evaluation | Current matches / extras | Trial matches / extras | Current F1 | Trial F1 | Current count MAE | Trial count MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Presentation holdout, 103 units | 49 / 17 | 55 / 20 | .580 | .618 | 1.578 | 1.511 |
| Real-shelf holdout, 36 units | 15 / 21 | 15 / 23 | .417 | .405 | .800 | .844 |
| Both holdouts, 139 units | 64 / 38 | 70 / 43 | .531 | .556 | 1.189 | 1.178 |

The trial traded some precision for extra matches. Across the 18 photos, precision went from 62.7% to 61.9% and recall from 46.0% to 50.4%. Exact-count rate decreased from 66.7% to 64.4%. Pepsi stayed at 18 matched units and 7UP stayed at four. The real-shelf decline and development result prevented integration. [Presentation holdout and licenses](presentation-model-selection.md) [Real-shelf holdout and licenses](low-resolution-shelf-diagnostic.md)

## Application and Day 7 readiness

The verified hybrid remains active. The review text now explains how to handle outer multipacks. Chromium displayed the guidance and reproduced the exact-photo counts. The attachment review was cancelled. Two separate approvals verified the existing SQLite snapshots, history, CSV output, refresh and mobile workflow. Checkpoints and backups remain available.

The local app is ready for a supervised pilot demonstration with human-verified counts. Automatic Pepsi coverage on the second row and generalization to unfamiliar packaging remain open. Day 7 deployment still requires approval, a licensed and versioned model artifact source, isolated demo storage, access controls and a hosted end-to-end check.

The before-and-trial overlays, manual reference, attachment counts and all 90 holdout count rows are under `outputs/day6/packaging-follow-up/results/`. No attachment, screenshots, model weights or databases are included in Git.
