"""Compare the archived G0 A/B fixtures without relying on their WKB digests."""

import argparse
import json
import math
from pathlib import Path

from shapely import from_wkb
from shapely.errors import ShapelyError


STYLES = {'STYLE_DENSE', 'STYLE_LARGE'}
TOLERANCE_MM = 1e-5


def read_fixtures(path):
    fixtures = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        fixture = json.loads(line)
        style = fixture['style']
        if style in fixtures:
            raise ValueError(f'{path}: duplicate {style}')
        fixtures[style] = fixture
    if fixtures.keys() != STYLES:
        raise ValueError(f'{path}: expected {sorted(STYLES)}, got {sorted(fixtures)}')
    return fixtures


def rings(geometry):
    if geometry.is_empty or geometry.has_z or geometry.has_m:
        raise ValueError('expected nonempty 2D geometry')
    if geometry.geom_type == 'Polygon':
        return [geometry.exterior.coords, *(ring.coords for ring in geometry.interiors)]
    if geometry.geom_type == 'LineString':
        return [geometry.coords]
    raise ValueError(f'unsupported geometry {geometry.geom_type}')


def coordinate_delta(left, right):
    a, b = (from_wkb(bytes.fromhex(value)) for value in (left, right))
    if a.geom_type != b.geom_type:
        raise ValueError('geometry type changed')
    a_rings, b_rings = rings(a), rings(b)
    if [len(ring) for ring in a_rings] != [len(ring) for ring in b_rings]:
        raise ValueError('ring or vertex count changed')
    maximum = 0.0
    for a_ring, b_ring in zip(a_rings, b_rings):
        for (ax, ay), (bx, by) in zip(a_ring, b_ring):
            if not all(map(math.isfinite, (ax, ay, bx, by))):
                raise ValueError('non-finite coordinate')
            maximum = max(maximum, abs(ax - bx), abs(ay - by))
    return maximum


def common_ids(left, right, label, issues):
    missing, extra = left.keys() - right.keys(), right.keys() - left.keys()
    if missing or extra:
        issues.append(f'{label}: missing={sorted(missing)}, extra={sorted(extra)}')
    return sorted(left.keys() & right.keys())


def compare_fixture(reference, candidate):
    issues = []
    maxima = {'stones': 0.0, 'seams': 0.0, 'boundary': 0.0}

    def check_geometry(group, label, left, right):
        try:
            delta = coordinate_delta(left, right)
        except (ValueError, ShapelyError) as error:
            issues.append(f'{label}: {error}')
            return
        maxima[group] = max(maxima[group], delta)
        if delta > TOLERANCE_MM:
            issues.append(f'{label}: coordinate delta {delta:.9g} mm exceeds {TOLERANCE_MM:g} mm')

    for key in ('style', 'seed', 'image_sha256', 'errors', 'flags'):
        if reference[key] != candidate[key]:
            issues.append(f'{key} changed')

    stones_a, stones_b = reference['stones'], candidate['stones']
    if not stones_a or not stones_b:
        issues.append('empty stone map')
    for key in common_ids(stones_a, stones_b, 'stones', issues):
        check_geometry('stones', key, stones_a[key], stones_b[key])

    top_a, top_b = reference['topology'], candidate['topology']
    check_geometry('boundary', 'boundary', top_a['boundary_geometry'], top_b['boundary_geometry'])
    for key in ('inferred', 'stone_uses'):
        if top_a[key] != top_b[key]:
            issues.append(f'topology.{key} changed')
    seams_a, seams_b = top_a['seams'], top_b['seams']
    if not seams_a or not seams_b:
        issues.append('empty seam map')
    for key in common_ids(seams_a, seams_b, 'seams', issues):
        a, b = seams_a[key], seams_b[key]
        if ({k: v for k, v in a.items() if k != 'geometry'} !=
                {k: v for k, v in b.items() if k != 'geometry'}):
            issues.append(f'{key}: seam attributes or uses changed')
        check_geometry('seams', key, a['geometry'], b['geometry'])

    return {
        'style': reference['style'],
        'seed': reference['seed'],
        'image_sha256': reference['image_sha256'],
        'stone_counts': [len(stones_a), len(stones_b)],
        'seam_counts': [len(seams_a), len(seams_b)],
        'wkb_digest_equal': reference['digest'] == candidate['digest'],
        'max_coordinate_delta_mm': maxima,
        'issues': issues,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('candidate', type=Path)
    args = parser.parse_args()
    try:
        reference = read_fixtures(args.reference)
        candidate = read_fixtures(args.candidate)
        results = [compare_fixture(reference[style], candidate[style]) for style in sorted(STYLES)]
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f'Invalid fixture input: {error}\n')
    print(json.dumps({'tolerance_mm': TOLERANCE_MM, 'fixtures': results}, indent=2))
    return int(any(result['issues'] for result in results))


if __name__ == '__main__':
    raise SystemExit(main())
