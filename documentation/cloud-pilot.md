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

## Reproduce the run

From the project checkout, run the scripts with Python 3.11 and the pinned CPU runtime. Supply the local paths to the reviewed snapshots and the official base. The scripts write new directories and verify inputs before training.

```text
python -m model.build_release_dataset --workspace <project-with-reviewed-inputs> --output <new-data-folder>
python -m model.train_release_detector --dataset <new-data-folder> --base <official-yolo11n.pt> --output <new-training-folder>
python -m model.evaluate_release_detector --workspace <project-with-reviewed-inputs> --run <evaluation-parent>
```

The last command expects `data/` and `training/` under the evaluation parent. It freezes the model settings chosen on validation before opening the regression photos, and records its metrics and exact checkpoint digest.

## Cloud release checks

Use Streamlit Community Cloud for the application, a dedicated PostgreSQL database on the Neon Free plan, and a public Hugging Face model repository for the verified detector. The approved checkpoint can be downloaded without a runtime access token. Pin its artifact revision and distribute the model card, license and corresponding source link with it. Use Google reviewer sign-in before opening the inventory database. [Hosting and secrets procedure](deployment.md)

Record the public or invited-user URL only after the authorized live smoke test passes. Community Cloud can sleep after inactivity. An invited viewer can wake the app from another device. [App hibernation](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app#app-hibernation)
