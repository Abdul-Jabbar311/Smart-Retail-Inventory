# Day 2 requirements

## Prototype scope

Build a university demo for one store and one shelf per photo. The shopkeeper reviews visible product counts, corrects them if needed, then approves a scan. The dashboard uses the latest approved scan for stock alerts and CSV export. See the [official roadmap](../Reference/AGENTS.md).

## Provisional product list

These examples have different shapes. Select one specific package for each slot once the physical products or a suitable licensed dataset are available. The class index is the number written in the first column of each YOLO label.

| Class index | Product ID | Proposed display name |
|---|---|---|
| 0 | `tea_box` | Tea box |
| 1 | `juice_bottle` | Juice bottle |
| 2 | `cracker_bag` | Cracker bag |

Use a reorder threshold of 3 units for the demo example. Approved count 0 means out of stock, counts 1 and 2 mean low stock, and counts of at least 3 mean in stock. Before the first approved scan, the status is unknown. Choose the final thresholds with the demo scope.

## Constraints and open decisions

| Item | Evidence or decision still needed |
|---|---|
| University rubric and deadline | Confirm from the official assignment materials. |
| Training compute | Local Python ran on CPU. GPU or hosted training access is pending. |
| Product availability and image rights | Confirm the exact packages and the right to use the photos for training and the demo. Use only permission-cleared imagery and exclude faces and private information. |
| Deployment audience and hosting | Confirm who can access the demo, who can save shared inventory, and which hosting accounts are available. Streamlit Community Cloud is the planned host. |
| Model distribution | Confirm the license of the selected pretrained weights and how the resulting weights may be distributed before publishing a model. |

## Acceptance checks

- **Day 2 data.** Keep capture groups together. Every product must have labels in each split. Record image and box counts, provenance, class order, and exclusions in the [data card](data-card.md).
- **Day 2 testing.** A deliberately invalid synthetic label must fail validation. GitHub Actions must install the development dependencies and run the synthetic checks from a clean checkout.
- **Demo behavior.** A new approved scan replaces the visible counts for that shelf and preserves the old scan in history. A repeated confirmation creates one scan record, and a failed prediction leaves inventory as it was.
- **Day 6 evaluation.** Measure detection, count accuracy, and CPU latency on the agreed held-out data. Confirm numeric targets after reviewing the rubric and available hardware.
