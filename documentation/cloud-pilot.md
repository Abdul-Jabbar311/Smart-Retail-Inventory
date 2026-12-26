# Day 7 release-cleared pilot

The cloud candidate starts from the official Ultralytics YOLO11n checkpoint. The repository supplies the AGPL v3 source, data preparation, training, and evaluation code. The existing local pilot uses the frozen YOLO11s and DINOv2 hybrid. Its release review remains in effect. [Upstream YOLO11 release](https://github.com/ultralytics/assets/releases/tag/v8.3.0) [Ultralytics license](https://www.ultralytics.com/license) [Original checkpoint review](model-licensing.md)

## Training provenance

The allowlist uses source records with CC BY 4.0 terms from four published dataset exports. It includes previously reviewed, relabeled, or cropped shelf views and isolated product examples. The source records identify the publisher and the corresponding upstream file. Prepared images, labels, and per-file receipts stay in the ignored local workspace.

| Source | Retained photos before splitting | Credit and terms |
| --- | ---: | --- |
| IIMA Retail v2 and reviewed views from the same project | 24 | iimacapstone. [Dataset](https://universe.roboflow.com/iimacapstone/inventory-display-tracking-in-retail-stores-using-computer-vision/dataset/2) |
| Soft Drinks Bottles v12 | 73 | Soft Drink. [Dataset](https://universe.roboflow.com/soft-drink/soft-drinks-bottles-vsyco) |
| Cold Drinks v1 | 40 | Cold Drinks project. [Dataset](https://universe.roboflow.com/cold-drinks-cftkw/cold-drinks-qki32) |
| Products Shelves Recognition v1 | 4 | ImageRecognition project. [Dataset](https://universe.roboflow.com/imagerecognition-thisc/products-shelves-recognition) |

The project verified the source terms against the downloaded export metadata. SKU-110K, all Flickr photos, synthetic compositions, and samples without allowlisted provenance are outside the new snapshot. The fresh run starts from the recorded official base SHA-256. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) [Base and class order](../model/detector-config.json)

| Split | Photos | Scene groups | Coca-Cola boxes | Pepsi boxes | Sprite boxes | Fanta boxes | 7UP boxes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Training | 118 | 87 | 273 | 178 | 236 | 166 | 156 |
| Validation | 23 | 10 | 58 | 40 | 52 | 33 | 35 |

The split keeps reviewed scene groups and near-identical images together. The project validator checked image readability, exact duplicates, label coordinates, and all five classes. The report uses 18 separate, previously recorded shelf photos to compare the frozen candidate and the local hybrid. These regression photos stay outside training and threshold selection.

The release audit compared the 141 retained images with 59 excluded SKU-110K, Flickr, and synthetic files. The 8,319 exact- and visual-hash comparisons returned zero flags. A fresh copy of the official YOLO11n base matched the training fingerprint. The trained checkpoint contains 5,478,426 bytes and has SHA-256 `83feef22e1b34e41a973463eeef2ca6af6cc5dea71e0dda6e53c06854899dc55`. [Cloud manifest](../model/cloud-manifest.json)

## Measured comparison

CPU training took 642.61 seconds over 12 epochs on an Intel Core i7-1165G7. The 23-photo validation set selected a 512 px size, 0.20 confidence cutoff and 0.50 cross-brand suppression IoU. Settings were frozen before the comparison on 18 separate photos with 139 reviewed products.

| Measurement | Existing local hybrid | Release-cleared cloud detector |
| --- | ---: | ---: |
| Correctly matched visible products | 64/139 | 53/139 |
| False boxes | 38 | 84 |
| Precision | 62.7% | 38.7% |
| Recall | 46.0% | 38.1% |
| F1 | 0.531 | 0.384 |
| mAP at 50% IoU | 0.363 | 0.247 |
| Average count error per photo and brand | 1.189 | 1.400 |
| Exact brand counts | 66.7% | 57.8% |
| Median warm CPU inference | 452 ms | 63 ms |

The timings use the existing four-thread hybrid and the two-thread cloud detector on the same computer. The candidate found 12 of 17 7UP units and added 32 false 7UP boxes. It matched one of 15 Sprite units. The owner approved the new profile for a supervised cloud demonstration with mandatory count review. The original hybrid remains the default for the local app.

Chromium verified actual predictions from the exact release checkpoint, two corrected scans, the phone viewport, cancellation, refresh, and ten CSV rows matching SQLite after restart. The rehearsal used a separate database and the hosted loader's verified local cache. Public model delivery, signed-in use, and restart retention still need hosted evidence.

## Reproduce the run

From the project checkout, run the scripts with Python 3.11 and the pinned CPU runtime. Supply the local paths to the reviewed snapshots and the official base. The scripts write new directories and verify inputs before training.

```text
python -m model.build_release_dataset --workspace <project-with-reviewed-inputs> --output <new-data-folder>
python -m model.train_release_detector --dataset <new-data-folder> --base <official-yolo11n.pt> --output <new-training-folder>
python -m model.evaluate_release_detector --workspace <project-with-reviewed-inputs> --run <evaluation-parent>
```

The last command expects `data/` and `training/` under the evaluation parent. It freezes the model settings chosen on validation before opening the regression photos, and records its metrics and exact checkpoint digest.

## Cloud release checks

Use Streamlit Community Cloud for the application, a dedicated PostgreSQL database on the Neon Free plan, and the versioned GitHub Release for the verified detector. The approved checkpoint is a public release asset outside Git history. Its published size and SHA-256 were verified by downloading it without credentials. The release contains the model card, license, and corresponding source link. Use Google reviewer sign-in before opening the inventory database. [Published checkpoint release](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/releases/tag/day7-cloud-model-v1) [Hosting and secrets procedure](deployment.md)

Record the public or invited-user URL only after the authorized live smoke test passes. Community Cloud can sleep after inactivity. An invited viewer can wake the app from another device. [App hibernation](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app#app-hibernation)
