"""Rebuild only aggregate dimensions from each registered G0 original."""
from pathlib import Path
import json
import sys
import cv2
import numpy as np
from scipy import ndimage
from shapely.geometry import MultiPoint
from PIL import Image

HERE = Path(__file__).resolve().parent
G0 = HERE.parents[1]/"development/records/G0-FIVE-JUNCTIONS"


def measure(key):
    sys.path.insert(0, str(G0))
    from fit import source
    path, digest = source(key)
    profile = json.loads((G0/"profiles.json").read_bytes())[key]
    if digest != profile["sha256"]:
        raise ValueError("Reference mismatch")
    # Same component and border conventions as field_style.py and fit.py.
    if key == "A":
        gray = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), 0)
        mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY+cv2.THRESH_OTSU)[1]
        labels = cv2.connectedComponentsWithStats(mask)[1]
    else:
        gray = np.asarray(Image.open(path).convert("L"))
        labels, _ = ndimage.label(gray > 140)
        labels[np.bincount(labels.ravel())[labels] < gray.size*.0005] = 0
    index = ndimage.distance_transform_edt(labels == 0, return_indices=True, return_distances=False)
    ids = labels[tuple(index)]
    border = set(np.r_[ids[0], ids[-1], ids[:, 0], ids[:, -1]])
    areas = np.bincount(ids.ravel())
    full = sorted(set(np.flatnonzero(areas))-border)
    mean = areas[full].mean()
    np.testing.assert_allclose(np.quantile(areas[full]/mean, np.linspace(0,1,21)),
                               profile["area_quantiles"], atol=1e-10)
    largest = max(full, key=lambda i: areas[i])
    hull = MultiPoint(np.argwhere(ids == largest)).minimum_rotated_rectangle
    sides = np.linalg.norm(np.diff(hull.exterior.coords, axis=0), axis=1)
    return dict(sha256=digest, complete=len(full), peak_area=float(areas[largest]/mean),
                long=float(max(sides)/np.sqrt(mean)), short=float(min(sides)/np.sqrt(mean)))


if __name__ == "__main__":
    key = sys.argv[1]
    print(json.dumps(measure(key)))
