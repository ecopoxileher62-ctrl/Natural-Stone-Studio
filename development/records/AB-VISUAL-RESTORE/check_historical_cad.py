"""Compare a supplied native DXF against the locked rectangular A/B output."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import ezdxf
from shapely.geometry import LineString
from shapely.ops import polygonize, unary_union

from natural_stone_studio.cad_outline import load_cad_outline
from natural_stone_studio.construction_package import recover_candidate_stones


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('style', choices=('A', 'B'))
    parser.add_argument('dxf', type=Path)
    args = parser.parse_args()
    boundary = load_cad_outline(args.dxf).geometry
    entities = ezdxf.readfile(args.dxf).modelspace()
    legacy = '0F-填充'
    if not any(e.dxf.layer == legacy for e in entities):
        count = len(recover_candidate_stones(boundary, args.dxf))
        format_version = 'current'
    else:
        curves = [e for e in entities.query('LWPOLYLINE')
                  if e.dxf.layer in {legacy, '0A-景观主线'}]
        lines = []
        for curve in curves:
            points = list(curve.get_points('xy'))
            if curve.closed:
                points.append(points[0])
            lines.append(LineString(points))
        count = sum(boundary.covers(face.representative_point())
                    for face in polygonize(unary_union(lines)))
        format_version = 'legacy-fill-layer'
    approved = {'A': 114, 'B': 102}[args.style]
    # A matching count is only a prefilter. It cannot establish identical
    # seams, original parameters, or authorship.
    result = {
        'style': args.style, 'dxf': args.dxf.name,
        'sha256': sha256(args.dxf.read_bytes()).hexdigest(),
        'boundary_area_m2': boundary.area / 1e6,
        'cad_format': format_version, 'native_stone_count': count, 'approved_image_stone_count': approved,
        'count_matches': count == approved,
    }
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
