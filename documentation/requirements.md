# Day 2 requirements

## Prototype scope

Build a university demo for one store and one shelf per photo. The shopkeeper reviews visible product counts, corrects them if needed, then approves a scan. The dashboard uses the latest approved scan for stock alerts and CSV export. See the [official roadmap](../Reference/AGENTS.md).

## Provisional product list

The Day 2 dataset target is five beverage brands and uses online images only. Keep the same class order for training, testing, and the demo. Choose demo photos from permission-cleared online sources and credit their creators. The university rubric is pending.

| Project class index | Shelf Recognition source ID | Stable product ID | Display name |
|---:|---:|---|---|
| 0 | 28 | `coca_cola` | Coca-Cola |
| 1 | 82 | `pepsi` | Pepsi |
| 2 | 102 | `sprite` | Sprite |
| 3 | 44 | `fanta` | Fanta |
| 4 | 1 | `seven_up` | 7UP |

The goal is to count visible units by brand. The dataset must contain hard cases such as Pepsi and Coca-Cola together, Sprite and 7UP together, and a shelf with none of the selected drinks. The source exports include multiple brands, sizes, and formulations. Audit a package before mapping its label to a project class. [Archive audit](data-card.md#five-brand-archive-audit) [Pakistan soft-drink listings](https://www.carrefour.pk/mafpak/en/c/FPAK1550000)

Use a reorder threshold of 3 units for the demo example. Approved count 0 means out of stock, counts 1 and 2 mean low stock, and counts of at least 3 mean in stock. Before the first approved scan, the status is unknown. Choose the final thresholds with the demo scope.

## Constraints and open decisions

| Item | Evidence or decision still needed |
|---|---|
| University rubric and deadline | Confirm from the official assignment materials. |
| Training compute | CPU package compatibility passed on Windows and Linux. Training time and GPU or hosted access are unverified. |
| Product availability and image rights | Use permission-cleared online images and record their licenses. Exclude faces and private information. Matching Pakistan shelf packaging is an untested assumption. |
| Deployment audience and hosting | Confirm who can access the demo, who can save shared inventory, and which hosting accounts are available. Streamlit Community Cloud is the planned host. |
| Model distribution | Confirm the license of the selected pretrained weights and how the resulting weights may be distributed before publishing a model. |

## Acceptance checks

- **Day 2 data.** Keep capture groups together. Every product must have labels in each split. Record image and box counts, provenance, class order, and exclusions in the [data card](data-card.md).
- **Day 2 evaluation sources.** Use genuine shelf photos for validation and test. Keep isolated product photos and synthetic compositions in training. Assign all crops from the same source scene to the same split.
- **Day 2 testing.** A deliberately invalid synthetic label must fail validation. GitHub Actions must install the development dependencies and run the synthetic checks from a clean checkout.
- **Demo behavior.** A new approved scan replaces the visible counts for that shelf and preserves the old scan in history. A repeated confirmation creates one scan record, and a failed prediction leaves inventory as it was.
- **Day 6 evaluation.** Measure detection, count accuracy, and CPU latency on the agreed held-out data. Confirm numeric targets after reviewing the rubric and available hardware.
