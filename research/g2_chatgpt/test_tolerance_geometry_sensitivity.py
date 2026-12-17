import json
import unittest
from pathlib import Path

from shapely.geometry import LineString
from shapely.strtree import STRtree

from g0_bridge import _validate_edges

ROOT = Path(__file__).resolve().parents[2]
G0 = ROOT / "development/records"


def _load_geometry(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _audit_geometry(geometry, near_radius_mm=0.001):
    _, edges, _ = _validate_edges(geometry)
    lines = [LineString(e["points"]) for e in edges]
    node_pairs = [set(e["_g2_nodes"]) for e in edges]
    tree = STRtree(lines)
    minimum_nonadjacent_within_probe = None
    near_counts = {1e-6: 0, 1e-5: 0, 1e-4: 0, 1e-3: 0}
    for i, line in enumerate(lines):
        for j in tree.query(line, predicate="dwithin", distance=near_radius_mm).tolist():
            if j <= i or node_pairs[i].intersection(node_pairs[j]):
                continue
            distance = float(line.distance(lines[j]))
            minimum_nonadjacent_within_probe = distance if minimum_nonadjacent_within_probe is None else min(minimum_nonadjacent_within_probe, distance)
            for tolerance in near_counts:
                if distance <= tolerance:
                    near_counts[tolerance] += 1
    seam_lengths = [
        float(lines[i].length)
        for i, edge in enumerate(edges)
        if len(edge["owners"]) == 2
    ]
    if not seam_lengths:
        raise AssertionError("geometry has no shared seams")
    return {
        "faces": int(geometry["stones"]),
        "edges": len(edges),
        "shared_seams": len(seam_lengths),
        "minimum_nonadjacent_edge_distance_within_probe_mm": minimum_nonadjacent_within_probe,
        "near_nonadjacent_pairs_by_tolerance": {str(k): v for k, v in near_counts.items()},
        "minimum_complete_shared_seam_length_mm": min(seam_lengths),
        "p01_complete_shared_seam_length_mm": sorted(seam_lengths)[max(0, int(len(seam_lengths) * 0.01) - 1)],
    }


class G2ToleranceGeometrySensitivityTests(unittest.TestCase):
    def test_intersection_tolerance_candidate_has_no_false_near_contacts(self):
        cases = {
            "120m2_A_seed23": _load_geometry(G0 / "G0-FIVE-JUNCTIONS/large/A-120m2-seed23-geometry.json"),
            **{
                name: _load_geometry(G0 / f"G0-LIVE-REGION/solved/{name}/geometry.json")
                for name in ("arc", "spline", "bulge", "hole")
            },
        }
        results = {name: _audit_geometry(geometry) for name, geometry in cases.items()}
        for name, metrics in results.items():
            self.assertTrue(metrics["minimum_nonadjacent_edge_distance_within_probe_mm"] is None or metrics["minimum_nonadjacent_edge_distance_within_probe_mm"] > 1e-6, name)
            self.assertEqual(metrics["near_nonadjacent_pairs_by_tolerance"]["1e-06"], 0, name)
            self.assertEqual(metrics["near_nonadjacent_pairs_by_tolerance"]["1e-05"], 0, name)
        print("G2-03 INTERSECTION TOLERANCE PROBE " + json.dumps(results, sort_keys=True))

    def test_minimum_shared_seam_numerical_floor_does_not_reject_fixed_valid_samples(self):
        cases = {
            "120m2_A_seed23": _load_geometry(G0 / "G0-FIVE-JUNCTIONS/large/A-120m2-seed23-geometry.json"),
            **{
                name: _load_geometry(G0 / f"G0-LIVE-REGION/solved/{name}/geometry.json")
                for name in ("arc", "spline", "bulge", "hole")
            },
        }
        results = {name: _audit_geometry(geometry) for name, geometry in cases.items()}
        for name, metrics in results.items():
            self.assertGreater(metrics["minimum_complete_shared_seam_length_mm"], 0.01, name)
        print("G2-03 MINIMUM SEAM FLOOR PROBE " + json.dumps(results, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
