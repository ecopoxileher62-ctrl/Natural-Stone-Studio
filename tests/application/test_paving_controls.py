"""Desktop parameter and DXF regression tests."""
from pathlib import Path
import sys
import unittest

from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "research/g2_chatgpt"))
from paving_controls import apply_joints, controls, joint_widths, mixed_targets
import numpy as np


class Controls(unittest.TestCase):
    def test_old_project_and_invalid_ranges(self):
        self.assertEqual(controls({})["joint_mode"], "tight")
        for low, high in [(0, 2), (5, 2), (2, 2), (3, float("nan"))]:
            with self.assertRaises(ValueError):
                controls(dict(joint_mode="variable", joint_mm=low, joint_max_mm=high))

    def test_widths_are_reproducible(self):
        params = dict(joint_mode="variable", joint_mm=2, joint_max_mm=6, seed=43, region=1)
        values = joint_widths(params, 20)
        self.assertEqual(values, joint_widths(params, 20))
        self.assertGreater(len(set(values)), 1)
        self.assertTrue(all(2 <= width <= 6 for width in values))

    def test_net_faces_share_one_joint(self):
        faces = [dict(ring=[(x,0),(x+100,0),(x+100,100),(x,100)]) for x in (0,100)]
        seams = [[(100,0),(100,100)]]
        self.assertEqual(apply_joints(faces, seams, {}), {})
        data = apply_joints(faces, seams, dict(joint_mode="equal", joint_mm=6))
        self.assertAlmostEqual(data["joint_area_mm2"], 600)
        left, right = [Polygon(f["net_ring"]) for f in faces]
        self.assertAlmostEqual(left.distance(right), 6)
        self.assertEqual(left.bounds[0], 0)
        self.assertEqual(right.bounds[2], 200)

    def test_mix_preserves_original_area_targets(self):
        targets = np.array([1.,2.,3.,4.,5.])
        mixed = mixed_targets(targets, {(0,1):[0,2], (1,2):[2,4]})
        self.assertEqual(mixed[2], 5.)
        np.testing.assert_array_equal(np.sort(mixed), targets)

    def test_mismatched_joint_data_blocks_export(self):
        from paving_controls import audit_joints
        from copy import deepcopy
        faces = [dict(ring=[(x,0),(x+100,0),(x+100,100),(x,100)]) for x in (0,100)]
        seams = [[(100,0),(100,100)]]
        request = dict(joint_mode="equal", joint_mm=6)
        layout = dict(request=request, faces=faces, seams=seams, **apply_joints(faces, seams, request))
        audit_joints(layout)
        for key, value in (("joint_widths_mm", [4]), ("net_area_mm2", 20000)):
            with self.assertRaises(ValueError):
                audit_joints({**layout, key: value})
        for key, value in (("center", (99, 50)), ("net_ring", faces[0]["ring"])):
            changed = deepcopy(layout)
            changed["faces"][0][key] = value
            with self.assertRaises(ValueError):
                audit_joints(changed)
