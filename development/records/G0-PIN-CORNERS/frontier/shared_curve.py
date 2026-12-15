"""Fit one reversible shared curve to each measured gradual turn."""

import json
from pathlib import Path
import sys

import numpy as np
from shapely import from_wkb
from shapely.geometry import LineString, Point


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from audit import BASE, FIXTURE, read_git


def fit(points):
    steps = np.diff(points, axis=0)
    lengths = np.linalg.norm(steps, axis=1)
    start, end = points[[0, -1]]
    incoming, outgoing = steps[0] / lengths[0], steps[-1] / lengths[-1]
    t = np.r_[0, np.cumsum(lengths)] / lengths.sum()
    first = 3 * t * (1 - t) ** 2
    second = 3 * t**2 * (1 - t)
    fixed = ((1 - t)**3 + first)[:, None] * start + (second + t**3)[:, None] * end
    matrix = np.column_stack([(first[:, None] * incoming).ravel(),
                              (-second[:, None] * outgoing).ravel()])
    handles, _, rank, _ = np.linalg.lstsq(matrix, (points - fixed).ravel(), rcond=None)
    assert rank == 2 and np.all(handles > 0)
    controls = np.array([start, start + handles[0] * incoming, end - handles[1] * outgoing, end])
    t = np.linspace(0, 1, 65)
    weights = np.column_stack([(1 - t)**3, 3 * t * (1 - t)**2, 3 * t**2 * (1 - t), t**3])
    curve = weights @ controls
    assert np.array_equal(curve[[0, -1]], points[[0, -1]])
    assert np.allclose(weights @ controls[::-1], curve[::-1], atol=1e-10, rtol=0)
    chord = (end - start) / np.linalg.norm(end - start)
    normal = np.array([-chord[1], chord[0]])
    observed_offset = (points - start) @ normal
    fitted_offset = (curve - start) @ normal
    observed_peak = observed_offset[np.argmax(np.abs(observed_offset))]
    fitted_peak = fitted_offset[np.argmax(np.abs(fitted_offset))]
    assert np.sign(observed_peak) == np.sign(fitted_peak)
    return {'controls_mm': controls.tolist(),
            'sampled_hausdorff_mm': LineString(curve).hausdorff_distance(LineString(points)),
            'observed_peak_offset_mm': observed_peak, 'fitted_peak_offset_mm': fitted_peak}


def main():
    corners = json.loads((HERE.parent / 'corners.json').read_bytes())
    seams = read_git(BASE, FIXTURE)['topology']['seams']
    output = []
    for stone, evidence in corners.items():
        for group in evidence['counted_turns']:
            turns = group['constituent_turns']
            if len(turns) != 9:
                continue
            owner, = group['incident_seams']
            assert len(owner['ids']) == 2 and not owner['boundary']
            seam = from_wkb(bytes.fromhex(seams[owner['seam_id']]['geometry']))
            points = np.array([turn['point_mm'] for turn in turns])
            assert all(seam.distance(Point(point)) < 1e-5 for point in points)
            output.append({'stone': stone, 'owners': owner['ids'], 'seam_id': owner['seam_id'],
                           'samples_mm': points.tolist(), **fit(points)})
    assert len(output) == 3
    (HERE / 'shared-curve.json').write_text(json.dumps(output, indent=2) + '\n', encoding='utf-8', newline='\n')
    print([(row['stone'], round(row['sampled_hausdorff_mm'], 4)) for row in output])


if __name__ == '__main__':
    main()
