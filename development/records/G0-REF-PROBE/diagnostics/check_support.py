"""Bounded sensitivity check for shared-seam evidence and reference contours."""

from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

import cv2
import numpy as np


def crossings(labels, accepted, gap_cap):
    """Collect the coordinate and width of each uninterrupted axis crossing."""
    hits = defaultdict(list)
    for vertical, lines in enumerate((labels, labels.T)):
        for index, line in enumerate(lines):
            edges = np.r_[0, np.flatnonzero(line[1:] != line[:-1]) + 1, len(line)]
            runs = line[edges[:-1]]
            for i in np.flatnonzero(runs[1:-1] == 0) + 1:
                gap = int(edges[i + 1] - edges[i])
                a, b = int(runs[i - 1]), int(runs[i + 1])
                if gap > gap_cap or a == b or a not in accepted or b not in accepted:
                    continue
                center = int((edges[i] + edges[i + 1]) // 2)
                x, y = (index, center) if vertical else (center, index)
                hits[tuple(sorted((a, b)))].append((gap, x, y))
    return hits


def check_synthetic():
    labels = np.zeros((24, 24), dtype=np.int32)
    labels[4:20, 2:8], labels[4:20, 13:19] = 1, 2
    assert not crossings(labels, {1, 2}, 4)
    assert len(crossings(labels, {1, 2}, 8)[(1, 2)]) == 16
    labels[:] = 0
    labels[2:8, 2:8], labels[9:16, 9:16] = 1, 2
    assert not crossings(labels, {1, 2}, 8)
    labels[7, 9:16] = 2
    assert len(crossings(labels, {1, 2}, 8)[(1, 2)]) == 1


def contour_errors(labels, stats, records):
    errors = {name: [] for name in ('0.018', '0.008')}
    height, width = labels.shape
    for i in records:
        x, y, w, h, pixels = (int(k) for k in stats[i])
        if x <= 1 or y <= 1 or x + w >= width - 1 or y + h >= height - 1:
            continue
        component = np.uint8(labels[y:y + h, x:x + w] == i)
        contours, _ = cv2.findContours(component, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            continue
        contour = max(contours, key=cv2.contourArea)
        perimeter = cv2.arcLength(contour, True)
        for mode in errors:
            outline = cv2.approxPolyDP(contour, float(mode) * perimeter, True)
            if mode == '0.018' and len(outline) < 5:
                outline = cv2.approxPolyDP(contour, 0.008 * perimeter, True)
            raster = np.zeros_like(component)
            cv2.fillPoly(raster, [outline], 1)
            mismatch = int(np.count_nonzero(raster != component))
            errors[mode].append({'id': i, 'vertices': len(outline), 'mismatch_px': mismatch,
                                 'mismatch_fraction': mismatch / pixels})
    return errors


def sample_points(rows):
    widest = sorted((row for row in rows if row['narrow'] == 0 and row['wide'] >= 5),
                    key=lambda row: (-row['wide'], row['pair']))
    unsupported = [row for row in rows if row['wide'] == 0 and row['point'] is not None]
    return widest[:2] + unsupported[:2]


def audit(style, source, output):
    root = Path(__file__).resolve().parents[4]
    previous = json.loads((Path(__file__).parent / f'{style}-regions.json').read_text(encoding='utf-8'))
    lock = json.loads((root / 'governance/BASELINE-IDENTITIES.json').read_text(encoding='utf-8'))
    record = next(row for row in lock['images'] if row['style_id'] == style)
    path = root / record['repository_path']
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != record['sha256'] or previous['image_sha256'] != record['sha256']:
        raise ValueError('Current lock and diagnostic must refer to identical original bytes')
    image = source._load_image(path, raw)
    mask, _ = source._segment_linework(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    valid = {i for i in range(1, count) if max(36, int(mask.size * .00018)) <= stats[i, 4] <= int(mask.size * .24)}
    radius = previous['dilation_radius_px']
    hits = crossings(labels, valid, radius * 2)
    rows = []
    kernel = np.ones((radius * 2 + 1, radius * 2 + 1), np.uint8)
    for pair in (tuple(row['labels']) for row in previous['proximity_pairs']):
        spans = hits.get(pair, [])
        point = None
        if spans:
            point = sorted(spans, key=lambda hit: (hit[2], hit[1]))[len(spans) // 2][1:]
        else:
            contact = np.argwhere((cv2.dilate(np.uint8(labels == pair[0]), kernel) > 0) & (labels == pair[1]))
            if len(contact):
                y, x = map(int, contact[len(contact) // 2])
                point = (x, y)
        rows.append({'pair': pair, 'narrow': sum(gap < radius for gap, _, _ in spans),
                     'wide': len(spans), 'point': point})

    if [row['narrow'] for row in rows] != [row['axis_crossings'] for row in previous['proximity_pairs']]:
        raise ValueError('Narrow pass does not reproduce previous diagnostic')
    errors = contour_errors(labels, stats, sorted(valid))
    overview = []
    samples = sample_points(rows)
    for row in samples:
        panel = image.copy()
        x, y = row['point']
        for label, color in zip(row['pair'], ((15, 154, 255), (255, 153, 43))):
            region = labels == label
            panel[region] = (panel[region].astype(np.uint16) * 3 + np.array(color)) // 4
        cv2.drawMarker(panel, (x, y), (25, 40, 225), cv2.MARKER_CROSS, 17, 2)
        patch = panel[max(0, y - 72):y + 73, max(0, x - 72):x + 73]
        tile = np.full((169, 145, 3), 255, np.uint8)
        tile[24:24 + patch.shape[0], :patch.shape[1]] = patch
        cv2.putText(tile, f'{row["pair"][0]}-{row["pair"][1]} ({x},{y})', (2, 15),
                    cv2.FONT_HERSHEY_SIMPLEX, .38, (0, 0, 0), 1)
        overview.append(tile)
    if overview:
        (output / f'{style}-seam-samples.png').write_bytes(cv2.imencode('.png', np.hstack(overview))[1].tobytes())
    summary = {mode: {'mismatch_px': sum(row['mismatch_px'] for row in values),
                      'vertices': sum(row['vertices'] for row in values),
                      'median_mismatch_fraction': float(np.median([row['mismatch_fraction'] for row in values]))}
               for mode, values in errors.items()}
    return {'style': style, 'image_sha256': record['sha256'], 'seam_gap_limits_px': [radius - 1, radius * 2],
            'proximity_pairs': len(rows), 'supported_narrow': sum(row['narrow'] > 0 for row in rows),
            'supported_wide_5_or_more': sum(row['wide'] >= 5 for row in rows),
            'unsupported_wide': sum(row['wide'] == 0 for row in rows), 'sample_points': samples,
            'contour_summary': summary, 'pairs': rows, 'contour_details': errors}


if __name__ == '__main__':
    sys.path.insert(0, sys.argv[1])
    from natural_stone_studio.core import reference_learning

    check_synthetic()
    print('Synthetic seam checks passed: wide seam, corner-only, single-axis sample')
    output = Path(sys.argv[2])
    result = audit(sys.argv[3], reference_learning, output)
    (output / f'{sys.argv[3]}-support.json').write_text(json.dumps(result, indent=2) + '\n',
                                                       encoding='utf-8', newline='\n')
