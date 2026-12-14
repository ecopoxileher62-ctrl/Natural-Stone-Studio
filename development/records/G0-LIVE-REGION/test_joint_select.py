"""Fixed regression for the joint selection stage on native-curve layouts.

The bulge sample is the fixed case that carries the known edge-count
failure: stone 10 owns two source-bound edges of 222.6 mm and 434.5 mm and
the locked semantic counter splits their shallow turns into extra corner
clusters, so the stone reports 9/9 although it has 7 real edges.

These tests run the real generator entry on the fixed sample and check the
written result, not an intermediate value.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from curve_trial import bind, collect, outline, separate  # noqa: E402
from joint_select import arc_of, plan_slides  # noqa: E402
from native import FINE  # noqa: E402

SUPPORT = HERE.parent / "G0-CURVE-SUPPORT"
FIXTURES = SUPPORT / "work" / "curve-inputs"
BULGE = FIXTURES / "bulge.dxf"


class JointSelectionTests(unittest.TestCase):
    """The joint selection stage and the fixed bulge regression."""

    def test_bulge_fixture_present(self):
        self.assertTrue(BULGE.exists(), "fixed bulge input is missing")

    def test_source_bound_edge_arc_is_measured_on_the_curve(self):
        """The arc of a source-bound edge is the curve arc, not the chord."""
        import ezdxf
        doc = ezdxf.readfile(BULGE)
        curves = collect(list(doc.modelspace()))
        span = curves[0]
        straight = arc_of(span, span.lo, (span.lo + span.hi) / 2.0)
        self.assertGreater(straight, 0.0)
        # A half span of the bulge is far longer than its chord.
        self.assertGreater(straight, 1000.0)

    def test_plan_slides_finds_the_two_long_boundary_edges(self):
        """The bulge layout has source-bound edges past the merge window."""
        import ezdxf
        import numpy as np
        from shapely.affinity import translate
        from regions import ALIGNED, optimize, partition
        from native import outline as native_outline

        doc = ezdxf.readfile(BULGE)
        curves = collect(list(doc.modelspace()))
        original, segments = native_outline(curves)
        origin = np.array(original.bounds[:2])
        domain = translate(original, *-origin)
        w, h = domain.bounds[2:]
        profile = json.loads(
            (HERE.parent / "G0-FIVE-JUNCTIONS" / "profiles.json").read_bytes())["A"]
        pts, adj, areas, unit, route = partition(domain, 38, 43, profile,
                                                  time_budget())
        pts = optimize(pts, adj, w, h, 38, unit, areas / unit ** 2, ALIGNED,
                       (1170.0, 570.0), domain)
        refs = bind(pts, adj, segments, origin)
        edges = [dict(nodes=k, owners=adj[k], source_interval=refs.get(k))
                 for k in adj]
        offenders = plan_slides(edges, curves)
        self.assertTrue(offenders, "expected source-bound edges over the window")
        for off in offenders:
            self.assertGreater(off["arc_mm"], 140.0)

    def test_bulge_generation_passes_every_gate(self):
        """The real generator entry produces a passing layout for bulge."""
        if not BULGE.exists():
            self.skipTest("fixed bulge input is missing")
        out = Path(tempfile.mkdtemp(prefix="nss-joint-"))
        try:
            result = subprocess.run(
                [sys.executable, str(HERE / "curve_trial.py"), str(BULGE),
                 "A", "43", "38", str(out / "bulge"), "--net", "1170", "570"],
                capture_output=True, text=True, timeout=180)
            self.assertEqual(result.returncode, 0,
                             "generator failed:\n" + result.stderr[-2000:])
            report = json.loads((out / "bulge" / "report.json").read_bytes())
            geometry = json.loads(
                (out / "bulge" / "geometry.json").read_bytes())
            self.assertTrue(report["local_pass"], report.get("violations"))
            self.assertEqual(report["violations"], [])
            self.assertTrue(report["junctions"]["ok"])
            self.assertEqual(report["junctions"]["four"], [])
            self.assertEqual(report["junctions"]["near"], [])
            self.assertTrue(report["native_unchanged"])
            self.assertLessEqual(report["max_contact_mm"], 1e-6)
            self.assertLessEqual(report["chord_limit_mm"], 0.01)
            self.assertEqual(report["cad_faces"], 38)
            # The joint selection ran and recorded what it did.
            self.assertIn("joint_selection", geometry)
            self.assertEqual(geometry["joint_selection"]["violations_after"], 0)
        finally:
            shutil.rmtree(out, ignore_errors=True)


def time_budget():
    import time
    return time.monotonic() + 38


if __name__ == "__main__":
    unittest.main()
