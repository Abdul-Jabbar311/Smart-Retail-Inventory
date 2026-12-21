# Shelf dataset card

## Dataset status

RETAIL PRODUCT v5 was audited as a candidate source. The current export cannot support a fair test of shelf counting. The [requirements](requirements.md) list six provisional demo products. A training-ready shelf dataset and verified capture-group splits are pending.

## Source and export

- **Attribution.** RETAIL PRODUCT v5 by Fitria Dewi, supplied as a Roboflow YOLOv8 export under CC BY 4.0. Credit the creator, link the source and license, and describe any changes when sharing adapted material. [Roboflow v5](https://universe.roboflow.com/fitria-dewi-c1vvv/retail-product-xeisr/dataset/5) [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Provenance.** The supplied `RETAIL PRODUCT.v5i.yolov8.zip` passed its ZIP integrity check. Its SHA-256 is `6c6cd4d417bf0311a4da019e920336c2f4aa1a0a8b7eb34c1d956b91d47c1f10`. The archive and extracted images and labels stay in the Git-ignored `dataset/` folder.
- **Layout.** In `dataset/retail-product-v5-export/`, `data.yaml` contains the source class order. `train/`, `valid/`, and `test/` each contain `images/` and matching `labels/`. The archive contains 2,611 readable 640×640 JPEGs and 2,611 label files. The supplied split has 2,298 training, 190 validation, and 123 test images.
- **Preprocessing.** The export notes describe EXIF auto-orientation, stretching to 640×640, and training augmentation with rotations, flips, random crops, and salt-and-pepper noise. The 2,298 training files have 763 distinct source names before the Roboflow filename suffix. A source name can be reused for different photos, so it gives an approximation of source images and cannot identify a capture session on its own.

## Verified class counts

The three image columns count a photo once per class if it has any annotation for that product. The last column counts valid rectangular YOLO boxes. For example, a photo of four Fanta bottles counts as one image and four boxes. A photo with several classes can appear in several rows.

| Class ID | Product name in `data.yaml` | Training images | Validation images | Testing images | Total bounding boxes |
|---:|---|---:|---:|---:|---:|
| 0 | Chocolatechip cookie | 108 | 10 | 4 | 122 |
| 1 | Coca Cola Can 250ml | 102 | 10 | 6 | 118 |
| 2 | Fanta 500ml | 39 | 37 | 0 | 76 |
| 3 | Lays Masala | 105 | 7 | 8 | 122 |
| 4 | Lifebuoy Soap | 108 | 11 | 3 | 122 |
| 5 | Meezan Ultra Rich Tea 190g | 105 | 10 | 5 | 120 |
| 6 | Oreo Biscuit Half Roll | 108 | 11 | 3 | 122 |
| 7 | Pocari Sweat | 95 | 11 | 7 | 136 |
| 8 | Roma Kelapa | 111 | 9 | 4 | 129 |
| 9 | Sunsilk Shampoo 160ml | 114 | 8 | 4 | 126 |
| 10 | Super Crisp BBQ 30gm | 114 | 4 | 8 | 126 |
| 11 | Supreme Tea 95g | 108 | 11 | 3 | 122 |
| 12 | Teh Sosro-Kotak | 96 | 11 | 7 | 34 |
| 13 | Vaseline Lotion 100ml | 105 | 7 | 8 | 120 |
| 14 | aqua | 283 | 4 | 32 | 319 |
| 15 | chitato | 286 | 4 | 32 | 322 |
| 16 | indomie | 281 | 6 | 31 | 322 |
| 17 | pepsodent | 289 | 12 | 24 | 325 |
| 18 | shampoo | 279 | 14 | 21 | 314 |
| 19 | tissue | 287 | 13 | 22 | 322 |

All 20 IDs are present. The export contains 3,519 valid boxes and 105 additional polygon outlines across 98 images. The polygon rows belong to Roma Kelapa (17) and Teh Sosro-Kotak (88). Their images count in the split columns. Their polygon rows contribute zero to the box column.

## Visual review, leakage, and validator result

- **Shelf coverage.** The review used four samples per class, preferring validation and test where available, with training examples included. A fixed seed of 142 made the sample repeatable. The 80 selections represented 79 file paths. The 24 samples for the six shortlisted products showed isolated items on floors, tables, fabrics, or held by hand. Sampled boxes generally matched the visible packages. This sample did not establish supermarket shelf coverage or label quality for the full export.
- **Counting coverage.** The six classes appeared in 728 files and had 730 rectangular boxes. Only two images had two boxes for the selected products. This gives little evidence for counting multiple units on a shelf.
- **Independence.** No identical files or decoded images were detected. Across all classes, 89 stripped filenames appeared in more than one split (55 train/test and 34 train/validation). Visual review showed both filename collisions and recurring scenes. For example, `aqua-1-` shows the same bottle and wood-patterned floor in training and test. Adjacent Supreme Tea frames with different filenames also share a scene across training and validation. The export contains no verified capture-group manifest.
- **Validator.** The existing script ran with `--class-count 20` using a local audit copy of the folder layout. It reproduced 3,519 boxes and exited with code 1. It reported the missing `groups.csv`, 2,611 missing group assignments, 105 non-rectangular rows, and zero Fanta boxes in test. The export files and the validator were preserved. The local log is `outputs/retail-product-v5-validator.txt`.
- **Decision.** Keep the export for audit and class selection. Resolve package variants, collect or obtain permission-cleared shelf scenes with groups, and use fresh shelf photos for the final test. No split seed, model training time, or accuracy has been established for the proposed shelf dataset.

## Capture and label rules

1. Use photos the project has permission to use. Record the capture date or source, license or consent, and any exclusions. Keep raw images and private details in the ignored dataset folder.
2. Photograph varied shelf arrangements, counts, viewpoints, and lighting. Include glare, empty shelves, and unrelated products. Treat 150–300 images as a planning estimate.
3. Draw one box per identifiable, visible unit of a selected product. Label a partly hidden item when its identity and visible extent are clear. Exclude obscured or ambiguous items.
4. Write one row per box as class ID, normalized center x, center y, width, and height. Divide pixel x values and widths by image width. Divide pixel y values and heights by image height.
5. Save a matching empty label file when a reviewer confirms the photo contains none of the target products.

[Ultralytics label format](https://docs.ultralytics.com/datasets/detect/)

## Split rules

Assign a stable group to each capture session or shelf scene. Keep adjacent frames, cropped copies, and near-duplicates in the same group. Review similar scenes together before assigning groups. Choose a reproducible group order with a recorded seed, then aim for roughly 70% training, 15% validation, and 15% test by image count. Record the achieved ratios. Every selected class needs examples in every split. Apply any augmentation after splitting, using training images only. Set the test labels aside for final evaluation after the model and settings are frozen.

The validator expects these locations. Nested paths under a split are allowed if each image has a matching label in the same relative location.

| Path under the dataset folder | Contents |
|---|---|
| images/train, images/val, images/test | JPEG or PNG photographs. |
| labels/train, labels/val, labels/test | Matching YOLO .txt files with the same filename stem. |
| groups.csv | Two columns named image and group. Use paths relative to images/, such as train/photo.png. |

When a six-class shelf dataset is ready in `dataset/shelf-demo`, run the following from the project root in PowerShell. The command reports image counts and box counts in class-index order.

```powershell
.\.venv\Scripts\python.exe model\validate_dataset.py dataset\shelf-demo --class-count 6
```

The validator checks that every image is readable, every label and group matches an image, every box stays inside the image, and every class appears in each split. It rejects exact file duplicates and capture groups shared across splits. Reviewing near-duplicates is part of assigning the capture groups.

## Public fallback candidates

- ShelfWise publishes labeled shelf photos under CC BY 4.0. The documented download is a single 11.4 GB archive. A capture-group field has yet to be confirmed. [ShelfWise dataset card](https://huggingface.co/datasets/shelfwise-by-form/SKUs_on_shelves_PL) [Published files](https://huggingface.co/datasets/shelfwise-by-form/SKUs_on_shelves_PL/tree/main)
- Bottle on Shelves lists 150 images with three labeled drinks and a CC BY 4.0 license. The capture grouping and usable export have yet to be verified. The API export route requires Roboflow authentication. [Dataset and license](https://universe.roboflow.com/object-usecase/bottle-on-shelves) [API export requirements](https://docs.roboflow.com/reference/fr/platform/rest-api/platform-api-openapi)
- HoloSelecta provides 295 photos of vending-machine shelves under CC BY 4.0, with boxes tied to exact product identifiers. The authors collected photos at multiple locations, but a per-image machine or session mapping has yet to be verified. Approval to substitute vending-machine shelves and proof of separate capture groups for the chosen products are still needed. [Published dataset](https://data.mendeley.com/datasets/gz39ggf35n/1) [Collection methods](https://cocoa.ethz.ch/downloads/2022/02/2552_1-s2.0-S2352340920311744-main.pdf)
