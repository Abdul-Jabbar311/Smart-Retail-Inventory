# Day 6 crowded-shelf troubleshooting

## What we tested

The dashboard operator reported sparse Standard predictions and a concentration of Coca-Cola predictions in Crowded Mode. The original photo was unavailable for this investigation. The measurements below use seven previously reviewed crowded development photos with 125 labeled units and seven simpler development photos with 18 labeled units. The crowded group includes two photos with zero in-scope products. Labels cover visible, identifiable individual bottles and cans. Barely identifiable units and multipacks are outside that count. The previously evaluated independent test set was excluded.

The earlier Day 6 study found that generic overlapping SAHI tiles recovered 38 of 109 labels at about 3.17 seconds per image with the earlier YOLO11s. Larger full frames, suppression variants, a crop classifier, and a model-triggered resolution retry had also been evaluated. This follow-up uses the current Crowded YOLO11s checkpoint and compares shelf-aware crops with fixed crops and full-frame input at 640 and 960 pixels. It keeps the earlier 1280 and SAHI results as historical evidence. [Earlier resolution and SAHI study](evaluation.md) [Crop classifier and resolution retry](data-focused-evaluation.md) [Current scan modes](scan-modes.md)

- **Automatic rows.** OpenCV looked for long, nearly horizontal shelf edges. The trial used a full-frame fallback when it found too few lines. It proposed rows on four of the seven crowded photos. Angled rails were missed, and some lines ran through products or followed unrelated packaging edges.
- **Smaller sections.** The fixed control used three horizontal bands. Detected rows or fixed bands were divided into overlapping sections when wide. Each section was resized for YOLO inference, and boxes were mapped back to full-image coordinates. A second experiment used full-width bands to preserve context and two manually marked photos to check whether better row boundaries would solve the problem.
- **Box matching.** Each correct prediction must have the right brand and overlap one unused reference box by at least 50% intersection over union. Small refers to a reference box with area below 32 × 32 pixels after scaling the image to a 640-pixel long edge. Count MAE is the mean absolute difference per photo and brand. CPU times are warm medians and exclude model loading and browser overhead. Where passes were combined, their separately measured times include the box merge.

## Crowded development results

All rows use the current Crowded checkpoint and 0.30 confidence. The full-frame baseline reproduced the recorded 60 matches and 22 extra boxes. MAE can improve when false positives and missed units cancel in the count, so box matching and count accuracy are both shown.

| Strategy | Matches out of 125 | Extra boxes | Small matches out of 57 | F1 | mAP50 | Count MAE | Median CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Current full image at 640 px | 60 | 22 | 17 | .580 | .433 | 2.200 | 236 ms |
| Full image at 960 px | 60 | 32 | 19 | .553 | .360 | 2.200 | 601 ms |
| Fixed small sections, crop centers | 57 | 30 | 26 | .538 | .333 | 1.886 | 1,549 ms |
| Automatic rows split into sections, crop centers | 56 | 19 | 24 | .560 | .410 | 1.943 | 1,847 ms |
| Automatic row sections plus full image | 72 | 39 | 27 | .610 | .492 | 1.886 | 2,116 ms |
| Automatic full-width bands | 62 | 40 | 20 | .546 | — | 2.429 | 1,192 ms |
| Automatic full-width bands plus full image | 72 | 46 | 24 | .593 | — | 2.371 | 1,461 ms |

The 12 additional matches from combining automatic sections with the full image came from one aisle photo, where matches rose from 42 to 54 and extra boxes rose from 9 to 19. The crowded refrigerator stayed at five matches out of 13 and added one extra box. The 960-pixel full frame improved the angled aisle from 9 to 11 matches and added six extra boxes. It fell from five to one match on the refrigerator. The largest gain from combining crops and the full image was concentrated in one scene, and the median CPU time rose by about nine times.

On the two manually marked photos, the baseline matched 47 of 82 units with 10 extra boxes. The manual full-width crop passes matched 46 with 26 extras. Combining those crops and the full frame matched 55 with 28 extras and raised count MAE from 4.500 to 5.500. Better-looking row boundaries alone left false positives unresolved.

| Product | Reviewed units | Current 640 matches | Automatic row sections plus full image matches |
| --- | ---: | ---: | ---: |
| Coca-Cola | 71 | 37 | 39 |
| Pepsi | 16 | 5 | 5 |
| Sprite | 29 | 16 | 25 |
| Fanta | 2 | 0 | 1 |
| 7UP | 7 | 2 | 2 |

## Confidence, wrong brands, and duplicate boxes

- **Confidence.** At the current 30% cutoff, 42 of the 62 baseline boxes below 60% were correct, and 20 were extra. Raising the cutoff to 45% gave 44 matches, six extras, and 2.429 count MAE. At 60% it kept 18 matches and two extras, with 3.057 count MAE. A 60% cutoff would discard many correct detections in these scenes.
- **Wrong brands.** At the matching overlap threshold, the current Crowded profile's 22 extras fell on background, out-of-scope objects, or areas that overlapped the reference too little. Visual examples include Pepsi predictions on multipack cartons and Sprite on a Mountain Dew bottle. Fixed crops also had direct brand errors, including eight Coca-Cola boxes predicted as Sprite and one as Pepsi before across-brand suppression.
- **Duplicate suppression.** Across-brand overlap suppression on the fixed sections reduced extras from 44 to 41 and also reduced matches from 61 to 58. Keeping detections whose centers fell inside each automatic crop's assigned section reduced extras from 25 to 19 with the same 56 matches. One same-brand duplicate still met the matching overlap threshold. Boundary filtering helps with overlap artifacts and leaves errors on lookalikes and packaging.
- **Simple photos.** The current Crowded model matched zero of 18 labeled products on the simpler set, consistent with the earlier mode comparison. Combining automatic sections with the full image also matched zero and increased extras from one to 18. A juice-only photo accounted for 17 of those 18 predictions. The earlier evaluation found Standard matched five of the 18 units and only one of 125 on the crowded photos. [Standard mode reference](scan-modes.md#development-selection)

## Dashboard decision

Keep the two verified mode profiles. The extra matches, small-product gains, and lower count error in one cropping configuration are promising development evidence. The high false-box count, slowdown, and unchanged Pepsi and 7UP matches make it unsuitable as the default option. The two Fanta labels and absence of a densely packed independent test scene also limit what can be concluded about five-brand reliability. Keep the human verification step in the stock workflow. Future improvement should prioritize independent crowded photos with weak brands, annotated hard negatives such as multipacks and lookalike packaging, and scenes with no target brands. That evidence would support a new comparison before changing inference settings.

The manifests and weights for both dashboard modes matched their pre-study SHA-256 digests. The experiments ran outside the app without changing its frontend or saving inventory updates.

## Local evidence

- `outputs/day6/shelf-row-study/benchmarks/report.json` has per-image and per-brand results, all three confidence cutoffs, timings, and the fixed and automatic crop coordinates.
- `outputs/day6/shelf-row-study/benchmarks/crowded-predictions.json` and `simple-predictions.json` hold the boxes used in scoring.
- `outputs/day6/shelf-row-study/benchmarks/sku-158-fusion-comparison.png` and `mehar-1-fusion-comparison.png` show the reviewed labels beside the baseline, 960-pixel run, and automatic crop fusion.
- `outputs/day6/shelf-row-study/row-width-check/report.json` contains the full-width and manual-boundary comparisons. The standalone scripts used the existing local Day 3 Python environment.
