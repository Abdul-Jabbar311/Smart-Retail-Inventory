# Shelf dataset card

## Dataset status

The active Day 2 dataset is `dataset/online-five-brand/`. It has 71 images prepared from permission-cleared online sources or training-only synthetic compositions. Every split includes Coca-Cola, Pepsi, Sprite, Fanta, and 7UP. The real shelf validation and test sets pass the validator. [Verified split and sources](#verified-online-only-split) [Product scope](requirements.md#provisional-product-list)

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
- **Decision.** Keep the export as a potential training supplement for verified package variants. Resolve package variants, collect or obtain permission-cleared shelf scenes with groups, and use fresh shelf photos for the final test. No split seed, model training time, or accuracy has been established for the proposed shelf dataset.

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

Run the following from the project root in PowerShell to check the active five-brand dataset. The command reports image counts and box counts in class-index order.

```powershell
.\.venv\Scripts\python.exe model\validate_dataset.py dataset\online-five-brand --class-count 5
```

The validator checks that every image is readable, every label and group matches an image, every box stays inside the image, and every class appears in each split. It rejects exact file duplicates and capture groups shared across splits. Reviewing near-duplicates is part of assigning the capture groups.

## Public dataset comparison

This table records the publisher figures used to shortlist sources. The [archive audit below](#five-brand-archive-audit) records the measured figures for the two supplied downloads.

| Candidate | Published images and annotation format | Fit for our project |
|---|---|---|
| products-shelves-recognition | 1,081 images and 114 classes on the project page. The version lists 755 training, 219 validation, and 107 test images. The export offers YOLOv8 under CC BY 4.0. | Four of 12 public previews showed multi-product shelves. The export audit confirmed the target counts and repeated scenes. [Project and previews](https://universe.roboflow.com/imagerecognition-thisc/products-shelves-recognition) [Version 1](https://universe.roboflow.com/imagerecognition-thisc/products-shelves-recognition/dataset/1) |
| Cold Drinks | The v1 page lists 3,715 images across 3,576 training, 139 validation, and zero test images. The export offers YOLOv8 under CC BY 4.0. | Lists cans and bottles for all five brands. The supplied archive has 3,708 pairs. It may provide selected package examples for training. [Project and class list](https://universe.roboflow.com/cold-drinks-cftkw/cold-drinks-qki32) [Version 1](https://universe.roboflow.com/cold-drinks-cftkw/cold-drinks-qki32/dataset/1) |
| Grocery Dataset | 14,137 images in raw v4 and 33,919 in augmented v5. The publisher offers YOLO export and lists CC BY 4.0. | The project-level class list contains all six provisional products. Shelf coverage, the actual export IDs, and independence from RETAIL PRODUCT remain unverified. Check raw v4 first if more package examples are needed. [Class list](https://universe.roboflow.com/new-workspace-wfzw3/grocery-dataset-q9fj2) [Versions and export formats](https://universe.roboflow.com/new-workspace-wfzw3/grocery-dataset-q9fj2/dataset/5) |
| Shelf-Detection | 1,560 source-project images and 3,792 in v3. The publisher lists 34 box classes and CC BY 4.0. | A reserve for drinks. It has Fanta Orange 500 ml and Sprite 500 ml, plus Coke and Pepsi variants in other sizes. Multipack classes are separate from single units. Exact package match, class balance, and capture groups need verification. [Class list and versions](https://universe.roboflow.com/shelfdetection-zzbmd/shelf-detection-gbpkw) |
| ShelfWise Poland | About 27,000 store and lab images with COCO SKU boxes. The CC BY 4.0 archive is 11.4 GB. | Strong shelf coverage candidate for a longer project. Local package matches and group metadata are unverified. The archive size and review effort make it a lower priority for the demo. [Dataset card](https://huggingface.co/datasets/shelfwise-by-form/SKUs_on_shelves_PL) [Archive](https://huggingface.co/datasets/shelfwise-by-form/SKUs_on_shelves_PL/tree/main) |
| SKU-110K | 11,743 dense shelf photos per the Ultralytics release, with a generic product box class and YOLO conversion available. The authors permit academic, non-commercial use. | Useful as a generic shelf benchmark. Product identities for our six-class count would require relabeling. Use the original terms even when obtaining annotations through Kaggle. [Original release and terms](https://github.com/eg4000/SKU110K_CVPR19#dataset) [YOLO dataset card](https://docs.ultralytics.com/datasets/detect/sku-110k/) [Kaggle listing](https://www.kaggle.com/datasets/thedatasith/sku110k-annotations) |
| Grocery Products / GroZi-3.2k | The researchers collected 680 annotated test photos in different retail stores. | Useful evidence for a separate-source test design. A single annotation can cover a group of identical packages, so its counts would require relabeling one box per visible unit. The exact demo products and reuse terms have not been verified. [Collection and annotation paper](https://vs.inf.ethz.ch/publ/papers/mageorge_products_eccv2014.pdf#page=5) [Public mirror](https://universe.roboflow.com/feup-l3jz5/grozi-3.2k-testing) |

Earlier alternatives have a smaller scope. Bottle on Shelves lists 150 images of three drinks. HoloSelecta contains 295 vending-machine photos and uses exact product identifiers. Substituting a vending-machine scene would require a scope decision and proof of capture groups. [Bottle on Shelves](https://universe.roboflow.com/object-usecase/bottle-on-shelves) [HoloSelecta](https://data.mendeley.com/datasets/gz39ggf35n/1)

## Five-brand archive audit

Both user-supplied YOLOv8 ZIPs passed member-path and ZIP integrity checks. The originals and extracted data remain under the Git-ignored `dataset/` folder. The file counts below are measured from the archives. Each readable image has a matching text label.

| Export | Train | Validation | Test | Total images | Class IDs listed in `data.yaml` |
|---|---:|---:|---:|---:|---:|
| Shelf Recognition v1 | 755 | 219 | 107 | 1,081 | 113 |
| Cold Drinks v1 | 3,569 | 139 | 0 | 3,708 | 27 |

- **Shelf Recognition.** `products-shelves-recognition.v1i.yolov8.zip`, SHA-256 `7d60d72ca7aa7f1ba9afa332f3c204da79b05e08a620d832b7a8e2eed594c127`, extracted to `dataset/products-shelves-recognition-v1-export/`. The supplied class map contains one fewer name than the project page. The export metadata lists CC BY 4.0. [Source](https://universe.roboflow.com/imagerecognition-thisc/products-shelves-recognition/dataset/1)
- **Cold Drinks.** `cold drinks.v1i.yolov8.zip`, SHA-256 `fb927413f73bbbd2ab9eede0d91e289fc9bbc4eb365149a49df783f5cd56fe72`, extracted to `dataset/cold-drinks-v1-export/`. The archive has seven fewer training pairs than the version page lists. Its embedded URL uses the `cold-drinks-o5iud` workspace slug and identifies the same `cold-drinks-qki32` project and version 1. The export metadata lists CC BY 4.0. [Source](https://universe.roboflow.com/cold-drinks-cftkw/cold-drinks-qki32/dataset/1)

### Five-brand counts

The image columns count photos with at least one rectangle for that brand. Each image can contain multiple boxes and multiple brands. The Cold Drinks counts group the named can and bottle classes by brand for audit purposes. They include Cola variants labeled `coke` and `coca cola`. This grouping does not establish that the package variants suit the demo.

| Brand | Shelf source ID | Shelf train / val / test images | Shelf total boxes | Cold source IDs | Cold train / val / test images | Cold total boxes |
|---|---:|---:|---:|---|---:|---:|
| Coca-Cola | 28 | 13 / 5 / 1 | 373 | 6, 7, 8, 9 | 816 / 27 / 0 | 1,980 |
| Pepsi | 82 | 1 / 1 / 2 | 22 | 19, 20 | 790 / 15 / 0 | 1,690 |
| Sprite | 102 | 9 / 4 / 2 | 84 | 23, 24 | 694 / 23 / 0 | 1,717 |
| Fanta | 44 | 17 / 9 / 2 | 363 | 10, 11 | 778 / 19 / 0 | 1,792 |
| 7UP | 1 | 2 / 0 / 0 | 5 | 0, 1 | 561 / 15 / 0 | 1,687 |

Shelf Recognition has 847 target boxes across 36 images with rectangles and 25 additional target polygon rows, for 37 target images when polygons are included. Cold Drinks has 8,866 target boxes across 2,763 images. The structural scan checked class IDs, normalized coordinates, positive areas, paired files and image readability. It found 9,800 rectangles and 1,072 polygon rows in all classes of Shelf Recognition, and 13,538 rectangles in Cold Drinks. Correct geometry alone does not establish label accuracy.

### Shelf coverage, duplicates, and decision

- **Shelf Recognition.** Reviewed all 37 target-labeled images with overlays. The source contains real displays with multiple units, along with repeated edits, some stock watermarks, and cases where two versions of the same scene label different numbers of boxes. Each of the three target-labeled test images belongs to a visually recurring scene also represented in the training or validation data. The distinct repeats include a green-bottle display and a shelf beside a Hodna display. The test and validation splits both lack 7UP. The audit found only one training image with Pepsi rectangles.
- **Cold Drinks.** Reviewed four samples per source class for the 12 IDs under consideration, preferring validation examples where available. These include catalog photos and staged groups, variant packaging, and training mosaics with large cutout blocks. The export has zero test images. After removing the Roboflow suffix, 87 filenames appear in both training and validation. These names flag possible overlap and may also refer to different photos. There is no verified capture-group manifest.
- **Deduplication.** Across both archives, no files matched by SHA-256 and no decoded images matched exactly. The filename scan also flagged 17 names spanning Shelf Recognition splits. The visual comparison confirmed repeated scenes there. Perceptual hash comparisons across datasets produced matches of unrelated bottle shapes in the review sample. No pair with a shared target label met the scanned distance threshold of three bits. This screen cannot establish independence under edits or crops.
- **Audit-only preparation.** Reindexed the 37 shelf review images to the five project classes in `outputs/day2-five-brand-shelf-review/`. Kept the source split to reproduce its problems. Added eight groups for recurring images, leaving eight images unassigned where the grouping evidence was insufficient. The existing validator with `--class-count 5` exited 1 and reported 45 findings, including 10 group-overlap findings, 25 polygon rows, eight images with unverified groups, and 7UP missing in two splits. The log is `outputs/day2-five-brand-validator.txt`.
- **Decision at audit.** The two exports lack a verified independent five-class test. Recover checked shelf and isolated product examples as training data and source fresh real shelf sessions for the remaining splits.

## Prepared hybrid training pool

The ignored `dataset/hybrid-five-brand/` folder contains normal YOLO `images/` and `labels/`, `classes.txt`, the split group manifest `groups.csv`, and source paths and hashes in `provenance.json`. The local builder is `outputs/prepare_day2_hybrid.py`. It uses the existing audit records and reviewed sample indices and refuses to overwrite a prepared dataset or capture inbox.

- **Shelf images.** Recovered four crops from distinct reviewed displays. Each crop has one checked rectangle per identifiable visible unit. Renumbered the box classes, clipped and normalized coordinates to the crop, and converted two verified individual Sprite polygons to bounding rectangles. Excluded repeated scenes, images with questionable identification or annotation coverage, and watermarked examples from the prepared pool. Shelf Recognition v1 by imagerecognition is the source. These crops are adaptations under the export's CC BY 4.0 notice. [Shelf Recognition v1](https://universe.roboflow.com/imagerecognition-thisc/products-shelves-recognition/dataset/1) [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Isolated supplements.** Selected three clear, single-unit Cold Drinks images for each brand. Preserved their image bytes and remapped their labels to the project class order. Skipped mosaics, repeated package photos, watermarked images, and incomplete or ambiguous product views during review. The verified pack variants can help teach brand appearance. Their catalog backgrounds are unsuitable for the shelf evaluation. [Cold Drinks v1](https://universe.roboflow.com/cold-drinks-cftkw/cold-drinks-qki32/dataset/1)
- **Split.** All 19 public images are confined to training. This includes recovered examples from the earlier public validation or test splits. The original split had scene overlaps. The rebuilt validation and test directories are empty and are reserved for fresh real shelf captures. The shelf crops have one image per reviewed scene, and the isolated package groups have one image per selected source. No original files were revised. The two ZIPs and the 19 selected source images matched their earlier SHA-256 checks after preparation.

| Brand | Boxes in recovered shelf crops | Boxes in isolated photos | Prepared training boxes |
|---|---:|---:|---:|
| Coca-Cola | 4 | 3 | 7 |
| Pepsi | 4 | 3 | 7 |
| Sprite | 6 | 3 | 9 |
| Fanta | 6 | 3 | 9 |
| 7UP | 2 | 3 | 5 |

The 19-image pool was a small first pass. Only 37 of the 1,081 Shelf Recognition images had a target-brand annotation, including polygons. They contained repeated or edited copies, uneven box coverage, and some unreadable or watermarked products. Four shelf regions had boxes that could be checked and recovered in that pass. The Cold Drinks archive included catalog photos, mosaics and packaging variants. Three checked single-unit photos per brand established the training-only supplement. Many additional packages remained available for review. The original validator result is preserved in `outputs/day2-hybrid-validator.txt`.

## Online-first expansion

- **More real product photos.** Reviewed an additional sample of 60 Cold Drinks training images alongside the 61 original validation candidates. Added five checked packages per brand, 25 in total. The added products match the broad brand classes and still include package variants. The prepared training pool now has four shelf crops and 40 isolated package images. The two raw ZIPs, selected input image hashes, and original split audit remain intact.
- **Synthetic training only.** Composited existing package cutouts onto two-row generated shelves with a fixed seed of 742. The renderer produced 12 images and 93 YOLO boxes from the visible masks. Quantities range from zero to four units per brand, and each brand is deliberately absent in several scenes. The shared source cutouts and generated scenes stay in training. This is supplementary data. Check its effect against a real-shelf baseline on the same real validation images before drawing conclusions about training benefit.
- **Online evaluation.** Screened Wikimedia Commons, Flickr, and license-filtered Openverse results. Excluded same-session duplicates, unreadable brands, and files without a verifiable reusable license on the original page. The public Wikimedia server returned HTTP 429 for additional high-priority files. One promising Fanta photo had a catalog license record while the original publisher page was unavailable, so the photo remains outside the dataset. The six retained photos come from distinct documented scenes. They have no exact source-file matches or close perceptual-hash candidates against the two downloaded beverage exports in the recorded screen. This check does not guarantee the absence of every possible edit.

| Split | Reviewed online scene | Approved use and attribution |
|---|---|---|
| Validation | Hypermarket juice shelves, none of the five targets | Nandukrishna t ajith, CC0. [Wikimedia Commons source](https://commons.wikimedia.org/wiki/File:Soft_Drinks_on_Display.jpg) |
| Test | Target shelf crop with six Pepsi bottles | Mike Mozart (JeepersMedia), CC BY 2.0. [Flickr source](https://www.flickr.com/photos/jeepersmedia/27378220434) |
| Test | Lima retail display crop with three Coca-Cola bottles | David Berkowitz, CC BY 2.0. [Flickr source](https://www.flickr.com/photos/25897810@N00/4869909757) |
| Test | Fridge shelf crop with four Sprite bottles | Dimplemonkey, CC BY 2.0. [Flickr source](https://www.flickr.com/photos/85656432@N00/13910738878) |
| Test | Woolworths shelf crop with three 7UP bottles | SMC at English Wikipedia, author-dedicated public domain. [Wikimedia Commons source](https://commons.wikimedia.org/wiki/File:Soft_drink_shelf.JPG) |
| Test | Walmart shelf crop with Jarritos, none of the five targets | Rusty Clark, CC BY 2.0. [Flickr source](https://www.flickr.com/photos/rusty_clark/27346926391) |

The earlier builder recorded source photos, original hashes, splits, crops, licenses, and box positions in `dataset/hybrid-five-brand-expanded/provenance.json`. These six real shelf scenes also remain in the verified online-only split below.

| Split | Images in earlier version | Coca-Cola boxes | Pepsi boxes | Sprite boxes | Fanta boxes | 7UP boxes |
|---|---:|---:|---:|---:|---:|---:|
| Training | 56 | 31 | 31 | 32 | 33 | 28 |
| Validation | 1 | 0 | 0 | 0 | 0 | 0 |
| Test | 5 | 3 | 6 | 4 | 0 | 3 |

This earlier version exited 1 with two coverage findings. Validation contained one negative shelf and test had zero Fanta boxes. The local log is `outputs/day2-expanded-hybrid-validator.txt`. The verified split below resolves those findings.

## Verified online-only split

The active dataset uses the existing 56-image training pool and adds 9 manually annotated crops from 7 separately sourced shelf scenes to the six previously verified holdout scenes. All validation and test images show genuine retail shelves or coolers. The earlier 61-photo and 32-photo capture plans are retired.

| Split | Images | Independent groups | Boxes | Share of images |
|---|---:|---:|---:|---:|
| Training | 56 | 45 | 155 | 79% |
| Validation | 7 | 5 | 18 | 10% |
| Test | 8 | 8 | 25 | 11% |
| **Total** | **71** | **58** | **198** | **100%** |

Grouping follows the original shelf scenes. The two crops from Pellworm stay in the same validation group, as do the two crops from Wilfredor's photo. The split was assigned by scene and class coverage, with no random reassignment. Keeping independent scenes intact and retaining the reviewed training images took priority over the approximate 70/15/15 split. The synthetic training set uses seed 742.

| ID | Brand | Training images / boxes | Validation images / boxes | Test images / boxes |
|---:|---|---:|---:|---:|
| 0 | Coca-Cola | 18 / 31 | 2 / 7 | 1 / 3 |
| 1 | Pepsi | 18 / 31 | 2 / 4 | 2 / 9 |
| 2 | Sprite | 19 / 32 | 1 / 2 | 1 / 4 |
| 3 | Fanta | 20 / 33 | 2 / 4 | 2 / 6 |
| 4 | 7UP | 18 / 28 | 1 / 1 | 1 / 3 |

An image counts once for each brand it shows. A box counts one identifiable visible product. For example, one shelf photo with six Pepsi bottles counts as one Pepsi image and six Pepsi boxes. Mixed-brand crops and shelves with missing brands let us test whether a model counts what is present. One real shelf image in each held-out split contains none of the five brands and has an empty label file.

### Added shelf sources and licenses

The evaluation crops retain the license of their original photo, including the share-alike terms where applicable. Any redistribution must credit the source and describe the crop. The earlier six sources are credited in the [online-first expansion](#online-first-expansion).

| Split | Capture group and labeled products | Credit and original source |
|---|---|---|
| Validation | Pellworm supermarket, two Fanta bottles and one 7UP bottle in two crops | Anselm Schüler, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). [Soda bottle shelf](https://commons.wikimedia.org/wiki/File:Soda_bottle_shelf.jpg) |
| Validation | Soft drink display, two Fanta, one Pepsi, two Sprite, and two Coca-Cola in two crops | Wilfredor, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). [Soft drink shelf 2](https://commons.wikimedia.org/wiki/File:Soft_drink_shelf_2.jpg) |
| Validation | Spar refrigerator, three Pepsi cans | Wolfmann, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). [Spar supermarket photo](https://commons.wikimedia.org/wiki/File:Glass_door_freezer_display_cabinets_refrigerator_chiller_showcase_for_soft_drinks_%28Coca_Cola,_Red_Bull,_Pepsi,_etc.%29_in_Spar_Supermarket_in_Tj%C3%B8me,_Norway_2017-12-05.jpg) |
| Validation | Soda aisle, five Coca-Cola bottles | mroach, [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/). [The soda aisle](https://www.flickr.com/photos/73569497@N00/5196752602) |
| Test | Cooler, three Fanta bottles | Bjørn Erik Pedersen (Bep), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). [Coca Cola og Fanta i en kjøledisk](https://commons.wikimedia.org/w/index.php?curid=49691290) |
| Test | Supermarket cooler, three Fanta cans | Timothy Boyd (dyobmit), [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). [Softdrinks in supermarket](https://commons.wikimedia.org/wiki/File:Softdrinks_in_supermarket.jpg) |
| Test | Soda display, three Pepsi bottles | Marlith, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). [Sodas.JPG](https://commons.wikimedia.org/wiki/File:Sodas.JPG) |

The search covered Roboflow, Kaggle, Hugging Face, Wikimedia Commons, Flickr, and Openverse. A review of 13 RF100 Soda Bottles examples found an overhead cooler setup. That dataset covers Coca-Cola, Fanta, and Sprite. SKU-110K uses a generic product box and provides no brand IDs. Neither source was added to the held-out splits. [RF100 on Roboflow](https://universe.roboflow.com/roboflow-100/soda-bottles) [Hugging Face mirror](https://huggingface.co/datasets/LibreYOLO/soda-bottles) [SKU-110K on Kaggle](https://www.kaggle.com/datasets/thedatasith/sku110k-annotations)

### Verification and limits

- **Labels.** Reviewed one rectangle per identifiable visible unit, including partially hidden products with readable packaging. Excluded product pictures on signs and bottles with ambiguous or hidden identities. The validator passed with no format or coverage errors. The local box overlays are saved in `outputs/online-only-evaluation-overlays.jpg`.
- **Independence.** Found no exact file or decoded-pixel duplicates across the 71 prepared images and no group shared between splits. A 64-bit difference-hash screen compared new evaluation sources and crops against the original beverage exports and earlier holdouts. No potential near matches were flagged at a distance of three bits or fewer across those comparisons. Different crops from the same original belong to one group.
- **Local evidence.** `dataset/online-five-brand/data.yaml` declares the class order and image locations. The adjacent `groups.csv` and `provenance.json` record the group, source, license, changes, and source hash for each evaluated image. The local builder is `outputs/build_day2_online_dataset.py`. The validator output is in `outputs/day2-online-final-validator.txt`. Git excludes `dataset/` and `outputs/`.
- **Limits.** The training set has four real shelf crops, 40 isolated product images, and 12 synthetic compositions. The test covers eight independently sourced scenes, several of which are close crops or show older packaging. Sprite and 7UP each have only one positive group per held-out split. This is a small university pilot. Reliability on full aisles, current Pakistan packaging, and the university's grading targets remain unverified. Set the test aside until the model and settings are frozen.

## Day 3 context training snapshot

The training follow-up uses `dataset/shelf-context-v2/`, a local train-and-validation snapshot. It keeps the original 56 training images and byte-identical copies of the seven validation images and labels. The snapshot has no test directory. The original Day 2 dataset and its held-out test split stay in place.

| Training input | Images | Notes |
|---|---:|---|
| Original real shelf, isolated packages, and synthetic images | 56 | Four real shelf crops, 40 isolated package photos, and 12 synthetic images. |
| Additional positive fridge crops | 3 | Eleven individual units, including Coca-Cola, Fanta, and 7UP. |
| Additional negative images | 14 | Stocked shelves or displays with none of the target bottles and cans. |
| New synthetic images | 20 | Labeled packages placed over reviewed train-only retail backgrounds. |
| **Total** | **93** | **259 boxes across five classes** |

| Class | Original training boxes | Context snapshot boxes | Real positive boxes in context snapshot |
|---|---:|---:|---:|
| Coca-Cola | 31 | 48 | 8 |
| Pepsi | 31 | 54 | 4 |
| Sprite | 32 | 55 | 6 |
| Fanta | 33 | 51 | 12 |
| 7UP | 28 | 51 | 3 |

The negative examples include other beverages and a display of multipack cartons. The labels count identifiable individual units. A carton does not show the separate bottles or cans inside it. The new synthetic images favor Pepsi, Sprite, and 7UP slightly, use the seed 3507, and include only train-side backgrounds and package cutouts. They add varied product sizes and clutter while the real shelf photos provide the more important evidence.

Eleven negatives come from the original training side of the CC BY 4.0 Shelf Recognition export. The photo sources below were previously retrieved under reusable licenses and had not entered the project training or evaluation data. [Shelf Recognition v1](https://universe.roboflow.com/imagerecognition-thisc/products-shelves-recognition/dataset/1) [Source manifest with credits, hashes, and crop coordinates](../model/shelf-context-sources.json)

| Added Flickr source | Training use |
|---|---|
| julio.garciah, CC BY 2.0 | One dark fridge crop with Fanta and 7UP. [Photo](https://www.flickr.com/photos/26010466@N07/4411359548) |
| Glen Bowman, CC BY-SA 2.0 | One domestic fridge crop with four identifiable Fanta bottles. [Photo](https://www.flickr.com/photos/10978503@N00/1469042173) |
| Elizabeth Albert, CC BY 2.0 | One fridge crop with Fanta and Coca-Cola cans and one view of unrelated bottled drinks from the same capture. [Photo](https://www.flickr.com/photos/41832019@N02/4905999323) |
| David Jackmanson, CC BY 2.0 | One lemonade shelf negative. [Photo](https://www.flickr.com/photos/djackmanson/50442240266) |
| Paul L Dineen, CC BY 2.0 | One 7UP multipack display with no individual target units visible. [Photo](https://www.flickr.com/photos/21983356@N00/4419078509) |

The review also fetched 15 examples from the RF100 Soda Bottles upstream training split. All showed the same overhead cooler setup, and the dataset omits Pepsi and 7UP. The Roboflow inventory dataset covers all five brands, but its export was unavailable in this session. Several other Commons candidates could not be retrieved. These sources did not enter the snapshot. [RF100 on Hugging Face](https://huggingface.co/datasets/LibreYOLO/soda-bottles) [Roboflow inventory dataset](https://universe.roboflow.com/iimacapstone/inventory-display-tracking-in-retail-stores-using-computer-vision)

The builder checks new source hashes and capture groups against the original holdout provenance. The development validator checks the 93 training and 7 validation images without scanning a test folder. The two crops from Elizabeth Albert share a training group. No training group crosses into validation. [Reproduction steps](training.md#day-3-performance-follow-up)
