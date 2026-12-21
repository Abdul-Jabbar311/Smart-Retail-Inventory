# Shelf dataset card

## Dataset status

The Day 2 validator found 0 images and 0 boxes in each of train, validation, and test. It reported a missing `groups.csv` and exited with code 1. Split coverage and group separation still need a real dataset. The product slots are listed in the [requirements](requirements.md).

## Capture and label rules

1. Use photos the project has permission to use. Record the capture date or source, license or consent, and any exclusions. Keep raw images and private details in the ignored dataset folder.
2. Photograph varied shelf arrangements, counts, viewpoints, and lighting. Include glare, empty shelves, and unrelated products. Treat 150–300 images as a planning estimate.
3. Draw one box per identifiable, visible unit of a selected product. Label a partly hidden item when its identity and visible extent are clear. Exclude obscured or ambiguous items.
4. Write one row per box as class ID, normalized center x, center y, width, and height. Divide pixel x values and widths by image width. Divide pixel y values and heights by image height.
5. Save a matching empty label file when a reviewer confirms the photo contains none of the target products.

[Ultralytics label format](https://docs.ultralytics.com/datasets/detect/)

## Split rules

Assign a stable group to each capture session or shelf scene. Keep adjacent frames, cropped copies, and near-duplicates in the same group. Review similar scenes together before assigning groups. Choose a reproducible group order with a recorded seed, then aim for roughly 70% training, 15% validation, and 15% test by image count. Record the achieved ratios. All three classes need examples in every split. Set the test labels aside for final evaluation after the model and settings are frozen.

The validator expects these locations. Nested paths under a split are allowed if each image has a matching label in the same relative location.

| Path under the dataset folder | Contents |
|---|---|
| images/train, images/val, images/test | JPEG or PNG photographs. |
| labels/train, labels/val, labels/test | Matching YOLO .txt files with the same filename stem. |
| groups.csv | Two columns named image and group. Use paths relative to images/, such as train/photo.png. |

From the project root in PowerShell, the following command checks the dataset and reports image counts and box counts in class-index order.

```powershell
.\.venv\Scripts\python.exe model\validate_dataset.py dataset --class-count 3
```

The validator checks that every image is readable, every label and group matches an image, every box stays inside the image, and every class appears in each split. It rejects exact file duplicates and capture groups shared across splits. Reviewing near-duplicates is part of assigning the capture groups.

## Public fallback candidates

- ShelfWise publishes labeled shelf photos under CC BY 4.0. The documented download is a single 11.4 GB archive. A capture-group field has yet to be confirmed. [ShelfWise dataset card](https://huggingface.co/datasets/shelfwise-by-form/SKUs_on_shelves_PL) [Published files](https://huggingface.co/datasets/shelfwise-by-form/SKUs_on_shelves_PL/tree/main)
- Bottle on Shelves lists 150 images with three labeled drinks and a CC BY 4.0 license. The capture grouping and usable export have yet to be verified. The API export route requires Roboflow authentication. [Dataset and license](https://universe.roboflow.com/object-usecase/bottle-on-shelves) [API export requirements](https://docs.roboflow.com/reference/fr/platform/rest-api/platform-api-openapi)
- HoloSelecta provides 295 photos of vending-machine shelves under CC BY 4.0, with boxes tied to exact product identifiers. The authors collected photos at multiple locations, but a per-image machine or session mapping has yet to be verified. Approval to substitute vending-machine shelves and proof of separate capture groups for the chosen products are still needed. [Published dataset](https://data.mendeley.com/datasets/gz39ggf35n/1) [Collection methods](https://cocoa.ethz.ch/downloads/2022/02/2552_1-s2.0-S2352340920311744-main.pdf)
