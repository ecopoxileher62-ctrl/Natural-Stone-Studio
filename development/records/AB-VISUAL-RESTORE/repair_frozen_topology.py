"""Build a numbered CAD derivative from the archived A/B seams without regeneration."""
import argparse
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tempfile
import zipfile

import ezdxf
import numpy as np
from PIL import Image
from shapely.geometry import LineString, box
from shapely.ops import polygonize, unary_union

from dxf_output_gate import inspect_dxf
from natural_stone_studio.core.grading import GradeClassifier
from natural_stone_studio.io_dxf import assign_construction_numbers

WIDTH, HEIGHT = 12000, 10000
BOUNDARY = box(0, 0, WIDTH, HEIGHT)
EXPECTED = {'A': (120, 'A-contact-fit.png'), 'B': (103, 'B-staggered.png')}
MAX_SHIFT = 1e-6


def canonicalize(seams):
    result = []
    max_shift = 0.
    for original in seams:
        line = original.copy()
        for index in (0, -1):
            point = np.round(line[index], 7)
            for axis, limit in enumerate((WIDTH, HEIGHT)):
                if abs(point[axis]) <= MAX_SHIFT:
                    point[axis] = 0
                elif abs(point[axis] - limit) <= MAX_SHIFT:
                    point[axis] = limit
            max_shift = max(max_shift, float(np.linalg.norm(point - line[index])))
            line[index] = point
        assert np.array_equal(line[1:-1], original[1:-1])
        result.append(line)
    if max_shift > MAX_SHIFT:
        raise ValueError('Endpoint change exceeds the historical node precision budget')
    return result, max_shift


def derive(style, expected, png, archive, render, output):
    raw = archive.read(f'frozen/{style}-seams.npz')
    with np.load(io.BytesIO(raw), allow_pickle=False) as z:
        original = [z[key] for key in z.files]
    fixed, displacement = canonicalize(original)
    image = Image.open(io.BytesIO(archive.read('frozen/' + png)))
    actual = np.asarray(render(fixed))
    reference = np.asarray(image)
    mismatch = int(np.count_nonzero(actual != reference)) if actual.shape == reference.shape else -1
    noded = unary_union([BOUNDARY.boundary, *(LineString(path) for path in fixed)])
    faces = sorted(polygonize(noded), key=lambda face: (face.centroid.y, face.centroid.x))
    coverage = unary_union(faces).symmetric_difference(BOUNDARY).area
    result = dict(style=style, snapshot_sha256=sha256(raw).hexdigest(), seam_count=len(fixed),
                  closed_stone_regions=len(faces), expected_regions=expected, coverage_delta_mm2=coverage,
                  max_endpoint_shift_mm=displacement, changed_pixels=mismatch, numbered_cad_written=False)
    if len(faces) != expected or coverage > .001 or mismatch != 0:
        return result
    stones = {str(i): face for i, face in enumerate(faces)}
    numbers = assign_construction_numbers(stones)
    assert len(set(numbers.values())) == expected
    classifier = GradeClassifier()
    edges = Counter(classifier.classify(key, face).measure.effective_edge_count for key, face in stones.items())
    doc = ezdxf.new('R2018')
    doc.units = 4
    for name, color in (('0A-景观主线', 4), ('OF-填充', 251), ('0F-铺装编号', 7)):
        doc.layers.new(name, dxfattribs={'color': color})
    model = doc.modelspace()
    model.add_lwpolyline(list(BOUNDARY.exterior.coords)[:-1], close=True,
                         dxfattribs={'layer': '0A-景观主线'})
    for path in fixed:
        model.add_lwpolyline(path.tolist(), dxfattribs={'layer': 'OF-填充'})
    for key, face in stones.items():
        point = face.representative_point()
        model.add_text(numbers[key], dxfattribs={'layer': '0F-铺装编号', 'height': 50,
                                               'insert': (point.x, point.y)})
    path = output / f'{style}-numbered-diagnostic.dxf'
    doc.saveas(path)
    preflight = inspect_dxf(path, expected_faces=expected)
    result.update(numbered_cad_written=True, dxf_sha256=sha256(path.read_bytes()).hexdigest(),
                  edge_histogram=dict(sorted(edges.items())), diagnostic_dxf=path.name, preflight=preflight)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(args.archive) as archive, tempfile.TemporaryDirectory() as directory:
        for name in archive.namelist():
            if name.startswith('frozen/') and name.endswith('.py'):
                (Path(directory) / Path(name).name).write_bytes(archive.read(name))
        sys.path.insert(0, directory)
        from adjust_seam_amplitude import render
        results = [derive(style, *params, archive, render, args.output) for style, params in EXPECTED.items()]
    (args.output / 'topology-repair.json').write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
    for row in results:
        print(row['style'], row['closed_stone_regions'], row['changed_pixels'], row['numbered_cad_written'])


if __name__ == '__main__':
    main()
