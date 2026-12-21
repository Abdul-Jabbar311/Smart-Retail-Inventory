# Day 2 requirements

## Prototype scope

Build a university demo for one store and one shelf per photo. The shopkeeper reviews visible product counts, corrects them if needed, then approves a scan. The dashboard uses the latest approved scan for stock alerts and CSV export. See the [official roadmap](../Reference/AGENTS.md).

## Provisional product list

The student requested 5–10 packaged products. The six below form the provisional demo shortlist while the university rubric is pending. Each has 50 distinct source filenames across the audited export, including 34–38 in the training split. The `data.yaml` ID is the number written in the first column of the source label. The proposed project indices will be consecutive if these six products are confirmed.

| Proposed class index | Source ID | Stable product ID | Proposed display name and package check |
|---:|---:|---|---|
| 0 | 1 | `coca_cola_can_250ml` | Coca-Cola can, 250 ml. The sampled red slim can shows Zero Sugar branding. Verify the class variant before labeling demo photos. [Pakistan listing](https://www.naheed.pk/coca-cola-zero-calories-can-local-250ml) |
| 1 | 3 | `lays_masala` | Lay’s Masala chips. Confirm the red packet design. [Pakistan listing](https://www.naheed.pk/lay-s-masala-chips-30g) |
| 2 | 4 | `lifebuoy_soap` | Lifebuoy Total Protect soap. Match the pictured red-and-white packaging. [Pakistan listing](https://dwatson.pk/lifebuoy-pak-soap-128gm-total-protect.html) |
| 3 | 5 | `meezan_ultra_rich_tea_190g` | Meezan Ultra Rich Tea, 190 g. Match the box shown in the sample. [Pakistan listing](https://khaksar.pk/product/meezan-ultra-rich-tea-190gm/) |
| 4 | 6 | `oreo_biscuit_half_roll` | Oreo Original half roll. Match the pictured blue wrapper. [Pakistan listing](https://www.cartpk.com/oreo-original-half-roll-58.8gm) |
| 5 | 10 | `super_crisp_bbq_30g` | Super Crisp BBQ chips, labeled 30 g. The flavor is listed locally. Check the exact pack size and design. [Pakistan listing](https://www.carrefour.pk/mafpak/en/chips/supercrisp-bbq-37g/p/223126) |

Use photos with both red chip brands together to test whether the detector can tell them apart. Fanta 500 ml is a locally listed reserve if independent shelf photos are obtained for every split. Pepsi and Sprite have no class IDs in this export. The `aqua` class shows branded AQUA bottles and has a train/test scene overlap. Treat other water brands as separate products. See the [dataset audit](data-card.md#verified-class-counts) and [Fanta listing](https://www.carrefour.pk/mafpak/en/c/Offers111_Coke).

Use a reorder threshold of 3 units for the demo example. Approved count 0 means out of stock, counts 1 and 2 mean low stock, and counts of at least 3 mean in stock. Before the first approved scan, the status is unknown. Choose the final thresholds with the demo scope.

## Constraints and open decisions

| Item | Evidence or decision still needed |
|---|---|
| University rubric and deadline | Confirm from the official assignment materials. |
| Training compute | CPU package compatibility passed on Windows and Linux. Training time and GPU or hosted access are unverified. Six classes keep package matching and labeling manageable within the eight-day plan. |
| Product availability and image rights | Confirm the packages in hand match the pictured variants. Confirm permission for new shelf photos. Use only permission-cleared imagery and exclude faces and private information. |
| Deployment audience and hosting | Confirm who can access the demo, who can save shared inventory, and which hosting accounts are available. Streamlit Community Cloud is the planned host. |
| Model distribution | Confirm the license of the selected pretrained weights and how the resulting weights may be distributed before publishing a model. |

## Acceptance checks

- **Day 2 data.** Keep capture groups together. Every product must have labels in each split. Record image and box counts, provenance, class order, and exclusions in the [data card](data-card.md).
- **Day 2 testing.** A deliberately invalid synthetic label must fail validation. GitHub Actions must install the development dependencies and run the synthetic checks from a clean checkout.
- **Demo behavior.** A new approved scan replaces the visible counts for that shelf and preserves the old scan in history. A repeated confirmation creates one scan record, and a failed prediction leaves inventory as it was.
- **Day 6 evaluation.** Measure detection, count accuracy, and CPU latency on the agreed held-out data. Confirm numeric targets after reviewing the rubric and available hardware.
