"""Independently read machining overlays against unmodified parent boundaries."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import ezdxf
from shapely import from_wkb, union_all
from shapely.geometry import LineString
from shapely.ops import polygonize

from natural_stone_studio.core.grading import GradeClassifier
from probe_frozen_machining import EPS, measured


def decode(wkb):
    return from_wkb(bytes.fromhex(wkb))


def inspect(directory, closed_cad_dir):
    batches = json.loads((directory / 'machining-probe.json').read_bytes())
    rows = []
    grader = GradeClassifier()
    for group in batches:
        style = group['style']
        original = closed_cad_dir / f'{style}-numbered-diagnostic.dxf'
        assert sha256(original.read_bytes()).hexdigest() == group['source_dxf_sha256']
        overlay = directory / f'{style}-machining-overlay.dxf'
        cad = ezdxf.readfile(overlay)
        assert cad.units == 4
        assert all(e.dxftype() == 'LWPOLYLINE' and e.dxf.layer == 'NSS-加工分缝-试验'
                   for e in cad.modelspace())
        entities = iter(LineString(e.get_points('xy')) for e in cad.modelspace())
        for row in group['cases']:
            parent = decode(row['parent_outline_wkb'])
            supplied = [decode(item['wkb']) for item in row['added_machining_seams']]
            passed = row['passed_all_local_checks']
            cuts = [next(entities) for _ in supplied] if passed else supplied
            assert all(file_line.equals(expected) for file_line,expected in zip(cuts,supplied,strict=True))
            raw = list(polygonize(union_all([parent.boundary,*cuts])))
            # Precision noding is limited to this derived verification; both
            # the frozen parent and the separately saved overlay are read-only.
            noded = union_all([parent.boundary,*cuts], grid_size=1e-6)
            faces = list(polygonize(noded))
            discrepancy = parent.symmetric_difference(union_all(faces)).area
            assert discrepancy < EPS and len(faces) == len(row['pieces'])
            checks = [measured(face,grader) for face in faces]
            if passed:
                assert all(not item['hard_failures'] for item in checks)
            rows.append({'style':style,'parent':row['parent'],
                         'source':'DXF overlay' if passed else 'diagnostic WKB',
                         'overlay_sha256':sha256(overlay.read_bytes()).hexdigest(),
                         'raw_float_face_count':len(raw),'grid_mm':1e-6,
                         'verified_face_count':len(faces),'parent_coverage_delta_mm2':discrepancy,
                         'total_added_seam_mm':sum(cut.length for cut in cuts),
                         'piece_effective_edges':sorted(item['effective_edges'] for item in checks),
                         'piece_stock_pass_count':sum(item['stock_fits'] for item in checks),
                         'hard_failures':[item['hard_failures'] for item in checks if item['hard_failures']]})
        assert next(entities,None) is None
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('closed_cad_dir',type=Path)
    args = parser.parse_args()
    report = inspect(args.directory,args.closed_cad_dir)
    (args.directory/'independent-overlay-check.json').write_text(
        json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print([(row['parent'],row['verified_face_count'],row['hard_failures']) for row in report])
