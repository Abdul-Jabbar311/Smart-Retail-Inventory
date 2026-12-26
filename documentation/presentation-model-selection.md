# Presentation model selection

The application counts individually visible Coca-Cola, Pepsi, Sprite, Fanta and 7UP units in a photo. A review is still required because a missed bottle and an incorrect brand affect stock differently. The selection uses the same photo files for each candidate and compares predictions before any corrections.

## Models considered

| Approach | Why it was considered | How it was evaluated |
| --- | --- | --- |
| IIMA YOLO11s | The existing 800-pixel dashboard model already knows all five labels. | Frozen dashboard comparison at 30% confidence. |
| Faster R-CNN with MobileNetV3 FPN | Region proposals and several feature-map scales give a different way to find nearby products. | Tested official COCO proposals and a custom five-brand model. The pretrained backbone stayed frozen while the proposal and box heads trained for two CPU epochs. |
| RT-DETRv2 R18 | A transformer detects objects by comparing candidate positions across the frame. Its small backbone made local CPU evaluation practical. | Tested official COCO proposals with the brand classifier. |
| DINOv2 Small brand classifier | Training on product crops lets the classifier learn packaging details separately from box localization. | Trained a six-class head on frozen image features. The sixth class represents other items. Compared the same classifier with YOLO, Faster R-CNN, RT-DETRv2, and combinations of their proposals. |
| Grounding DINO, RF-DETR and SKU-110K detectors | Open-vocabulary queries and dense retail pretraining offer alternative box proposals. | Reviewed the sources. The zero-shot prompts would still need verification for specific brands. Generic dense product labels would require a separate brand classifier. These models were outside the measured shortlist. |

Model downloads came from the publishers and were checked before loading. RT-DETRv2 and DINOv2 use Apache-2.0 releases. The Torchvision model uses the published COCO checkpoint from PyTorch. The Transformers dependencies were installed in an isolated local study folder. Experiment checkpoints, their source revisions, and their SHA-256 hashes are kept outside Git. [Faster R-CNN](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.detection.fasterrcnn_mobilenet_v3_large_fpn.html) [RT-DETRv2](https://huggingface.co/PekingU/rtdetr_v2_r18vd) [DINOv2](https://github.com/facebookresearch/dinov2) [Grounding DINO](https://huggingface.co/IDEA-Research/grounding-dino-tiny) [RF-DETR](https://github.com/roboflow/RF-DETR) [SKU-110K](https://openaccess.thecvf.com/content_CVPR_2019/papers/Goldman_Precise_Detection_in_Densely_Packed_Scenes_CVPR_2019_paper.pdf)

## Data and fair comparison

The custom detector used 216 training photos with 1,908 boxes. The classifier used 1,628 crops drawn from the reviewed training split and the independently recorded Sprite Cherry training supplement. There were 392 Coca-Cola, 305 Pepsi, 333 Sprite, 257 Fanta, 249 7UP, and 92 background or other-item crops. Some crops were reduced to 38 pixels before resizing to expose the classifier to the loss of detail seen on distant shelves.

The two development groups still have seven simple photos and seven crowded photos. They informed brand confidence, proposal confidence and duplicate suppression. The visible-unit match uses the correct brand and at least 50% overlap with a reference box. The development ranking weights simple and crowded F1. A replacement must improve the combined F1 and count error and preserve crowded recall and simple counting performance. A selected replacement must also pass the independent comparison with correct matches for all five brands.

The new evaluation has nine photos across seven recorded groups. It covers a simple display, moderately crowded scenes, dense shelves, and negative examples. It contains 47 Coca-Cola, seven Pepsi, nine Sprite, 25 Fanta and 15 7UP units. Eight photos came from unused IIMA views. One is an independently licensed Flickr display. Reused scenes and watermarked images were excluded. Manual review added missing boxes, including the Fanta row and silver 7UP cans. Exact and perceptual hashes and a crop-sensitive feature check found no match against 270 previously used images for the final nine reference crops. The YOLO format and capture-group validator passed across the training, development and new test partitions. [IIMA v2 data and license](https://universe.roboflow.com/iimacapstone/inventory-display-tracking-in-retail-stores-using-computer-vision/dataset/2) [Flickr carton display by rkelland, CC BY-SA 2.0](https://www.flickr.com/photos/rkelland/3099638514/) [Sprite Cherry by Phillip Pessar, CC BY 2.0](https://www.flickr.com/photos/southbeachcars/53987440582/)

The earlier test sets were used only for checking overlap. The models did not train or tune on any of the nine new reference photos. Their source credits, crop coordinates, annotations and file hashes stay with the local evaluation artifacts.

## Measured performance

Custom Faster R-CNN trained for two epochs on the CPU in 584 seconds. Its mean training loss fell from 1.150 to 0.893. The model decision uses detection and counting results from the held-back images.

The proposal audit checks whether a model put a box over a product before considering the brand. At a 10% proposal floor, existing YOLO covered 11 of 18 simple units and 105 of 125 crowded units. RT-DETRv2 covered 18 and 103 at that same floor, and Faster R-CNN covered 14 and 36. RT-DETRv2 generated many additional boxes. When the DINOv2 classifier received clean crops taken from the reference boxes, it identified 14 of 18 simple units and 117 of 125 crowded units. Missing and poorly positioned proposals still limit the whole system.

| Development profile | Simple F1 | Crowded F1 | Overall F1 | Overall counting MAE |
| --- | ---: | ---: | ---: | ---: |
| Existing IIMA YOLO11s | .087 | .664 | .610 | 1.157 |
| Custom Faster R-CNN, epoch 1 | .049 | .022 | .027 | 2.814 |
| Custom Faster R-CNN, epoch 2 | .250 | .000 | .040 | 2.043 |
| Faster R-CNN + DINOv2 | .216 | .174 | .182 | 2.014 |
| RT-DETRv2 + DINOv2 | .235 | .408 | .378 | 1.743 |
| YOLO + Faster R-CNN proposals + DINOv2 | .222 | .557 | .513 | 1.671 |
| YOLO + RT-DETRv2 proposals + DINOv2 | .250 | .565 | .511 | 1.614 |
| DINOv2 classifies every retained YOLO proposal | .303 | .655 | .617 | 1.186 |
| DINOv2 checks uncertain YOLO proposals | .286 | .719 | .676 | 0.914 |
| DINOv2 checks uncertain combined YOLO + Faster R-CNN proposals | .222 | .589 | .542 | 1.714 |
| DINOv2 checks uncertain combined YOLO + RT-DETRv2 proposals | .286 | .637 | .586 | 1.114 |

### Fresh independent results

The two finalists and the dashboard baseline were frozen before seeing any new test predictions. Counting MAE averages the absolute error for each brand in each photo. Exact count measures matching brand and photo pairs, including absent products. mAP applies to the boxes returned at the frozen operating points.

| Frozen profile | Correct / 103 | False detections | Precision | Recall | F1 | mAP50 | mAP50–95 | Count MAE | Exact counts | Median warm CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Existing IIMA YOLO11s | 33 | 19 | 63.5% | 32.0% | .426 | .300 | .167 | 1.933 | 62.2% | 315 ms |
| Selected hybrid checks uncertain YOLO proposals | 49 | 17 | 74.2% | 47.6% | .580 | .467 | .265 | 1.578 | 66.7% | 788 ms |
| DINOv2 classifies every retained YOLO proposal | 54 | 17 | 76.1% | 52.4% | .621 | .571 | .331 | 1.378 | 66.7% | 788 ms |

The selected hybrid improved both the development and fresh comparisons. The version that reclassifies every proposal scored higher on the fresh photos, but its crowded development F1 and counting error were worse than the baseline. Promoting that model based on its stronger fresh result would override the choice made before testing.

| Brand | Reference units | Correct detections | Precision | Recall | F1 | AP50 | Count MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Coca-Cola | 47 | 14 | 100.0% | 29.8% | 0.459 | 0.297 | 3.667 |
| Pepsi | 7 | 6 | 54.5% | 85.7% | 0.667 | 0.636 | 0.667 |
| Sprite | 9 | 5 | 31.2% | 55.6% | 0.400 | 0.347 | 1.667 |
| Fanta | 25 | 20 | 100.0% | 80.0% | 0.889 | 0.802 | 0.556 |
| 7UP | 15 | 4 | 80.0% | 26.7% | 0.400 | 0.255 | 1.333 |

The selected profile matched all five quantities on two of nine photos. Sprite recall improved but its counting error increased from 0.778 to 1.667 because of extra detections. Coca-Cola and 7UP recall remain below 30%. This evaluation has one simple positive scene and only seven Pepsi units. Many references are resized shelf sections, which limits what the results establish about wider, blurrier aisle photos. The 100% target remains unmet.

## Dashboard integration

The dashboard still has one scan flow. At 800 pixels, IIMA YOLO11s proposes locations. It keeps its labels at 45% confidence or higher. At lower confidence, proposals above the 10% floor go through DINOv2. A predicted brand needs 70% classifier confidence. The system discards overlapping boxes at more than 55% intersection over union and shows the five counts for human review. Reclassified boxes display a combined detector and brand score.

The exported CPU classifier is a verified local TorchScript file. The existing inference service checks the paired localizer configuration and classifier checksum before use. The dashboard records `retail-yolo11s-iima-dinov2-v1` in the same history and CSV fields as the previous model. Older checkpoints and their backups are preserved.

Production reproduced the frozen class, coordinates and confidence of each returned box on all nine reference photos. The first production prediction took 2.93 seconds. The median warm time was 612 ms on the nine photos. This measurement starts after Python imports and includes image decoding and both inference stages. The classifier export matched the original probabilities for batches of one, five and 32 crops. The app uses its existing CPU Torch and Torchvision packages to load the classifier.

## University demonstration

1. Open Scan Shelf and upload a credited comparison photo.
2. Point to the AI suggestions and explain that the detector finds a product while the classifier checks uncertain brand labels.
3. Compare the suggestions with the visible shelf, correct any missing or extra units, and approve the scan.
4. Open Inventory, Scan History and Reports. Show the approved counts and the saved model version, then download the CSV.
5. Show one failure from the comparison set. Explain that denser scenes, glare, occlusion and package variants still cause missed and incorrect detections.

Chromium compared a simple 7UP display and a crowded three-brand shelf with the offline outputs. Both browser predictions agreed with production parity. Two approved scans saved ten matching CSV rows, SQLite integrity passed, refresh preserved the latest counts, cancelling a third review added no scan, and the upload page fit the 390-pixel layout.

The local evidence includes nine annotated comparisons and 45 photo-by-brand count rows under `outputs/day6/model-selection/results/`. The same folder contains the per-class metrics. The local study includes the development leaderboard, frozen configuration, provenance, split audit, CPU training logs and export parity check. Dataset copies, weights and screenshots remain outside Git.
