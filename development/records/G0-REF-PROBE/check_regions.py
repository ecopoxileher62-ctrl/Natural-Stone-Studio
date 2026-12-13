"""Check contour coverage and support for proximity-based adjacency on current A/B."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import cv2
import numpy as np

from probe import ROOT


def audit(record, output, learning):
    path = ROOT / record['repository_path']
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != record['sha256']:
        raise ValueError(f'Original identity check failed: {path}')
    image = learning._load_image(path, raw)
    height, width = image.shape[:2]
    area = width * height
    mask, _ = learning._segment_linework(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    valid = {i for i in range(1, count) if max(36, int(area * .00018)) <= stats[i, 4] <= int(area * .24)}
    polygons, truncated = learning._component_polygons(mask, area)
    size = int(np.clip(round(min(height, width) / 100), 5, 21)) | 1
    radius = size // 2
    kernel = np.ones((size, size), np.uint8)
    pairs = set()
    for i in valid:
        expanded = cv2.dilate(np.uint8(labels == i), kernel)
        pairs.update((i, int(j)) for j in np.unique(labels[expanded > 0]) if j > i and j in valid)

    # Cross a continuous zero-label run between two positive labels. Each row or
    # column crossing contributes independent support along the possible seam.
    crossings = Counter()
    for lines in (labels, labels.T):
        for line in lines:
            edges = np.r_[0, np.flatnonzero(line[1:] != line[:-1]) + 1, len(line)]
            runs = line[edges[:-1]]
            for i in np.flatnonzero(runs[1:-1] == 0) + 1:
                if edges[i + 1] - edges[i] >= radius:
                    continue
                left, right = int(runs[i - 1]), int(runs[i + 1])
                if left != right and left in valid and right in valid:
                    crossings[tuple(sorted((left, right)))] += 1

    overlay = image.copy()
    for polygon in polygons:
        points = np.rint(np.array(polygon.exterior.coords)).astype(np.int32)
        cv2.polylines(overlay, [points], True, (29, 162, 30), 2, cv2.LINE_AA)
    style = record['style_id']
    (output / f'{style}-contour-diagnostic.png').write_bytes(cv2.imencode('.png', overlay)[1].tobytes())
    return {
        'style': style, 'image_sha256': record['sha256'], 'size_px': [width, height],
        'closed_contours': len(polygons), 'truncated': truncated, 'neighborhood_components': len(valid),
        'closed_polygon_fraction_of_image': sum(poly.area for poly in polygons) / area,
        'mask_fraction_of_image': int(np.count_nonzero(mask)) / area,
        'oversized_components_px': sorted(int(row[4]) for row in stats[1:] if row[4] > int(area * .24)),
        'dilation_radius_px': radius,
        'proximity_pairs': [{'labels': pair, 'axis_crossings': crossings[pair]} for pair in sorted(pairs)],
        'pairs_without_axis_crossings': sum(crossings[pair] == 0 for pair in pairs),
        'pairs_with_one_axis_crossing': sum(crossings[pair] == 1 for pair in pairs),
    }


if __name__ == '__main__':
    sys.path.insert(0, sys.argv[1])
    from natural_stone_studio.core import reference_learning

    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    images = json.loads((ROOT / 'governance/BASELINE-IDENTITIES.json').read_text(encoding='utf-8'))['images']
    results = [audit(record, out, reference_learning) for record in images if record['style_id'] == sys.argv[3]]
    if len(results) != 1:
        raise ValueError('Expected exactly one registered style')
    (out / f'{sys.argv[3]}-regions.json').write_text(json.dumps(results[0], indent=2) + '\n', encoding='utf-8', newline='\n')
