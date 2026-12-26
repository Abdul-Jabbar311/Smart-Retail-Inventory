"""Combine competing brand predictions in the coordinate system of one shelf photo."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.inference import Detection


def overlap(first, second) -> float:
    left, top, right, bottom = first
    x0, y0, x1, y1 = second
    intersection = max(0.0, min(right, x1) - max(left, x0)) * max(0.0, min(bottom, y1) - max(top, y0))
    area_first = (right - left) * (bottom - top)
    area_second = (x1 - x0) * (y1 - y0)
    total = area_first + area_second - intersection
    return intersection / total if total > 0 else 0.0


@dataclass(frozen=True)
class Evidence:
    minimum: float
    weight: float = 1.0


def _merge_cluster(boxes, rules, supported_floor, supported_score):
    votes = {}
    for name, detection in boxes:
        if detection.confidence < supported_floor:
            continue
        sources = votes.setdefault(detection.product_id, {})
        current = sources.get(name)
        if current is None or detection.confidence > current.confidence:
            sources[name] = detection
    accepted = []
    for sources in votes.values():
        ranked = sorted(sources.items(), key=lambda pair: pair[1].confidence * rules[pair[0]].weight, reverse=True)
        lead_name, lead = ranked[0]
        clears_threshold = any(box.confidence >= rules[name].minimum for name, box in ranked)
        has_support = len(ranked) >= 2 and lead.confidence >= supported_score
        if not clears_threshold and not has_support:
            continue
        # Keep the strongest box coordinates. Averages can drift across adjacent bottles.
        evidence = lead.confidence * rules[lead_name].weight + min(0.16, 0.09 * (len(ranked) - 1))
        accepted.append((evidence, lead))
    if not accepted:
        return None
    return max(accepted, key=lambda item: item[0])


def fuse(
    batches: Mapping[str, Sequence[Detection]], rules: Mapping[str, Evidence], *,
    iou: float = .52, supported_floor: float = .12, supported_score: float = .24,
    limit: int = 200,
) -> tuple[Detection, ...]:
    """Group by spatial overlap, arbitrate the brand and return one vote per physical box."""
    proposals = [
        (name, box) for name, boxes in batches.items() for box in boxes if box.confidence >= supported_floor
    ]
    proposals.sort(key=lambda pair: pair[1].confidence * rules[pair[0]].weight, reverse=True)
    clusters = []
    for name, detection in proposals:
        agreement, index = max(
            ((overlap(detection.box, anchor.box), i) for i, (anchor, _) in enumerate(clusters)),
            default=(0.0, -1), key=lambda pair: pair[0],
        )
        if agreement >= iou:
            clusters[index][1].append((name, detection))
        else:
            clusters.append((detection, [(name, detection)]))
    ranked = [
        match for _, group in clusters
        if (match := _merge_cluster(group, rules, supported_floor, supported_score)) is not None
    ]
    kept = []
    for _, detection in sorted(ranked, key=lambda item: item[0], reverse=True):
        if not any(overlap(detection.box, accepted.box) >= iou for accepted in kept):
            kept.append(detection)
            if len(kept) == limit:
                break
    return tuple(kept)
