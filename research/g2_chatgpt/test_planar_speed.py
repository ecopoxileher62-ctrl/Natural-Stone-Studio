"""Differential checks against frozen routines, with fixed inputs only."""
import sys
import unittest
from time import monotonic
import numpy as np
from shapely.geometry import Polygon
from stone_limit_worker import LIVE
import planar_speed as fast


def load_tests(loader, tests, pattern):
    # Discovery may have imported another generation of the grading code.
    # The frozen engine explicitly requires a clean interpreter.
    if __name__ == "__main__":
        return tests
    import subprocess

    def run_isolated():
        result = subprocess.run([sys.executable, __file__, "-v"], capture_output=True,
                                text=True, timeout=120)
        if result.returncode:
            raise AssertionError(result.stdout + result.stderr)
    return unittest.TestSuite([unittest.FunctionTestCase(run_isolated)])


class EquivalenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(LIVE))
        import curve_trial
        cls.engine = curve_trial

    def test_rotated_strip_interior_draws_and_hole_reassignment(self):
        from shapely import contains_xy, union_all
        from shapely.affinity import rotate
        from shapely.geometry import box
        domain = rotate(box(0,0,10000,1),43)
        pts = fast._inside_pool(domain,np.random.default_rng(43).random((256,2)))
        self.assertEqual(len(pts),256)
        self.assertTrue(contains_xy(domain,*pts.T).all())
        domain = box(0,0,12,4).difference(box(2,1,3,3)).difference(box(9,1,10,3))
        centres = np.array([[1.,2.],[6.,2.],[11.,2.]])
        weights = np.zeros(len(centres))
        original = fast.power_cells(centres,weights,domain)
        self.assertTrue(any(c.interiors for c in original))
        # Three sites cannot supply a pair of distinct triple junctions.
        _, rejected = fast._repair_initial_sites(centres,weights,domain,original)
        self.assertTrue(any(c.interiors for c in rejected))
        domain = box(0,0,20,8).difference(box(4,3,6,5)).difference(box(14,3,16,5))
        centres = np.array([[5.,4.],[1.,1.],[1.,7.],[15.,4.],[19.,1.],[19.,7.]])
        weights = np.zeros(len(centres))
        original = fast.power_cells(centres,weights,domain)
        self.assertEqual(sum(len(c.interiors) for c in original),2)
        sites,cells = fast._repair_initial_sites(centres,weights,domain,original)
        self.assertEqual(len(cells),len(centres))
        self.assertTrue(all(c.is_valid and not c.interiors for c in cells))
        self.assertTrue(union_all(cells).equals(domain))
        self.assertAlmostEqual(sum(c.area for c in cells),domain.area)
        self.assertTrue(contains_xy(domain,*sites.T).all())

    def test_scalar_owner_topology_matches_public_api(self):
        from shapely import polygonize_full, get_geometry, get_num_geometries
        from shapely.geometry import LineString
        from shared_seam_runtime import _owner_shape, _circular_count
        def ring(coords):
            return tuple(LineString([a,b]) for a,b in zip(coords, coords[1:]))
        outer = ring([(0,0),(500,0),(700,300),(500,700),(0,700),(-200,300),(0,0)])
        hole = ring([(100,100),(200,100),(200,200),(100,200),(100,100)])
        bow = ring([(0,0),(400,400),(0,400),(400,0),(0,0)])
        for parts in (outer, outer[::-1], outer[:-1], outer + hole, bow,
                      outer + (outer[1],), outer + (LineString([(0,0),(20,20)]),)):
            cells, cuts, dangles, invalid = polygonize_full(parts)
            expected = None
            if get_num_geometries(cells) == 1 and cuts.is_empty and dangles.is_empty and invalid.is_empty:
                cell = get_geometry(cells, 0)
                if cell.is_valid and not cell.interiors:
                    expected = cell
            for build in (_owner_shape, _owner_shape.__wrapped__):
                result = build(parts, True)
                if expected is None:
                    self.assertEqual(result, (None, -1))
                else:
                    self.assertEqual(result[0].wkb, expected.wkb)
                    self.assertEqual(result[1], _circular_count(expected))

    def test_nan_bounds_only_match_identical_rejections(self):
        from joint_audit_cache import same_report
        def rejected():
            return dict(ok=False, intersections=[["cross_or_overlap", 1, 2, [float("nan")]*4]])
        a, b = rejected(), rejected()
        self.assertTrue(same_report(a, b))
        self.assertFalse(same_report(a, dict(b, ok=True)))
        b["intersections"][0][1] = 3
        self.assertFalse(same_report(a, b))

    def test_owner_gate_is_ordered_and_request_local(self):
        from joint_audit_cache import owner_gate, make_audit
        line, _ = make_audit()
        calls = []
        def gate(edges, owners, net):
            calls.append(owners)
            return {o: {"id": o, "bad": [net]} for o in owners}
        edges = [dict(owners=[0, 1], points=[[0., 0.], [1., 1.]]),
                 dict(owners=[1], points=[[0., 0.], [2., 0.]])]
        check = owner_gate(gate, edges, line, {})
        check(edges, [0, 1], (3, 4))[0]["bad"].clear()
        edges[1]["points"].reverse()
        self.assertTrue(check(edges, [0, 1], (3, 4))[0]["bad"])
        check(edges, [0, 1], (4, 5))
        self.assertEqual(calls, [[0, 1], [1], [0, 1]])

    def test_junction_reuse_matches_original(self):
        from shapely.geometry import LineString
        from joint_audit_cache import make_audit
        from junctions import audit
        line, check = make_audit()
        a = [[0., 0.], [1., 1.]]
        b = [[0., 1.], [1., 0.]]
        star = [[[0., 0.], end] for end in ((1, 1), (1, -1), (-1, 1), (-1, -1))]
        for paths in ([a, b], [a, a], [a, b[::-1]], star, star[:-1],
                      [[[1., 0.], [1., 0.]]], [a, b]):
            for scale in (1., 4.):
                self.assertEqual(check(list(map(line, paths)), scale),
                                 audit(list(map(LineString, paths)), scale))
        first = line(a)
        a[0][0] += .125
        self.assertNotEqual(line(a), first)
        self.assertEqual(check([line(a), line(b)], 1.),
                         audit([LineString(a), LineString(b)], 1.))

    def test_region_pool_is_closed_even_when_export_fails(self):
        import score_cleanup
        from unittest.mock import patch
        pool = object()
        with patch.object(score_cleanup, "close_scores") as close:
            with self.assertRaises(ValueError):
                with score_cleanup.region_scores():
                    score_cleanup.idle_scores.get()["context"] = pool
                    raise ValueError("failed")
            close.assert_called_once_with(pool)
            self.assertIsNone(score_cleanup.idle_scores.get())

    def test_adjacent_prediction_never_publishes_a_stale_ring(self):
        from concurrent.futures import Future
        from unittest.mock import patch
        from shapely.geometry import LineString
        import parallel_seams as q
        edges = [dict(owners=[0, i+1], points=[[0., i], [3., i]]) for i in range(4)]
        lines = [LineString(e["points"]) for e in edges]
        incident = {0: list(range(4)), **{i+1: [i] for i in range(4)}}
        metrics = {i: {"passed": False} for i in range(4)}

        class Immediate:
            def submit(self, fn, *args):
                future = Future()
                if fn is q.trial:
                    i, edge, rings = args[:3]
                    height = rings[0][i-1].coords[1][1]+1 if i else 10
                    result = [[0., i], [1., height], [3., i]]
                    future.set_result(((result, {}, {}), False, [None]*3))
                else:
                    future.set_result((None, False))
                return future
        rng = np.random.default_rng(43)
        state = rng.bit_generator.state
        q._coordinate(edges, lines, incident, metrics, {}, "C", (), {}, {},
                      43, rng, Immediate(), None, None)
        self.assertEqual([line.coords[1][1] for line in lines], [10, 11, 12, 13])
        self.assertEqual(rng.bit_generator.state, state)

    def test_submit_primary_before_fallback_and_preserve_order(self):
        from concurrent.futures import Future
        from unittest.mock import patch
        from shapely.geometry import LineString
        import parallel_seams as q
        from planar_speed import frozen_search_task
        calls = []
        class Pool:
            def submit(self, fn, *args):
                calls.append(fn)
                future = Future()
                if fn is q.trial:
                    i, edge = args[:2]
                    selected = edge["points"] if i == 1 else None
                    future.set_result(((selected, {}, {}), False, [None]*3))
                else:
                    future.set_result((None, False))
                return future
        edges = [dict(owners=[2*i, 2*i+1], points=[[0., i], [3., i]]) for i in range(3)]
        incident = {owner: [i] for i, e in enumerate(edges) for owner in e["owners"]}
        lines = [LineString(e["points"]) for e in edges]
        metrics = {i: {"passed": False} for i in range(3)}
        with (patch.dict("os.environ", NSS_PRIMARY_FIRST="1"),
              patch("shared_seam_runtime._frozen_reselect", return_value=None) as fallback):
            q._coordinate(edges, lines, incident, metrics, {}, "C", (), {}, {},
                          43, np.random.default_rng(43), Pool(), None, None)
        self.assertEqual(calls, [q.trial]*3 + [frozen_search_task]*2)
        self.assertEqual([call.args[3] for call in fallback.call_args_list], [0, 2])

    def test_invalidated_winner_resumes_untested_tail(self):
        from unittest.mock import patch
        from collections import defaultdict
        import parallel_seams as queue
        import shared_seam_runtime as runtime
        from shapely.geometry import LineString
        points = [[0., 0.], [10., 0.]]
        edge = dict(points=points, owners=[0, 1])
        def choices(*_):
            for height in (1., 2., 3.):
                yield dict(family="test", points=[points[0], [5., height], points[1]])
        def run(minimum, replay):
            rings = {o: {0: LineString(points)} for o in edge["owners"]}
            def valid(lines, incident, owner, limits, net, *, trial_local=False):
                self.assertTrue(trial_local)
                return owner == 0 or lines[0].coords[1][1] >= minimum
            with (patch.object(runtime, 'redistributed', choices),
                  patch.object(runtime, 'shallow_bow', return_value=[]),
                  patch.object(runtime, '_owner_is_valid', valid),
                  patch.object(runtime.seam_quality, 'seam_metrics') as metrics):
                metrics.passes.return_value = True
                return queue.trial(0, edge, rings, {"straight_run": {}, "failures": []},
                                   {}, "C", (), {}, {}, (), replay)
        empty = [None] * 3
        _, consumed, history = run(2., empty)
        self.assertFalse(consumed)
        restored = queue._map_coordinates(history, bytes)
        prefix = queue.retain(restored[0], {0}, defaultdict(int))
        self.assertIsInstance(prefix, queue.Prefix)
        self.assertEqual(len(prefix), 2)
        result = run(3., [prefix, None, None])[0]
        self.assertEqual(result, run(3., empty)[0])
        self.assertEqual(result[1]["attempt"], 3)

    def test_queue_replay_geometry_and_verdict(self):
        import json
        import seam_curvature as sc
        from parallel_seams import phase_one, reserve_random
        from shared_seam_runtime import thresholds, seam_quality
        profiles = json.loads((LIVE.parent / "G0-FIVE-JUNCTIONS/profiles.json").read_bytes())
        fast.install_seam_math()
        for style in "ABCDE":
            rules = thresholds(style)
            profile = profiles[style]
            for points in ([[0., 0.], [700., 0.]],
                           [[10., 20.], [100., 130.], [400., 110.], [670., 15.]]):
                ref = np.random.default_rng(43)
                rng = np.random.default_rng(43)
                _, predicted = reserve_random(np.random.default_rng(43), profile, points)
                new = phase_one(points, profile, rng, rules)
                # Evaluate the fast verdict before the full reports populate
                # the geometry cache.
                passes = [seam_quality.seam_metrics.passes(item["points"], rules, style)
                          for item in new]
                old = sc.candidates_for_seam(points, profile, ref, rules)
                self.assertEqual(predicted, rng.bit_generator.state)
                self.assertEqual(ref.bit_generator.state, predicted)
                for a, b, ok in zip(new, old[:20]+old[-6:], passes, strict=True):
                    self.assertEqual(a["family"], b["family"])
                    np.testing.assert_array_equal(a["points"], b["points"])
                    self.assertEqual(ok, b["metrics"]["passed"])

    def test_turn_blocks_preserve_frozen_counts_across_boundaries(self):
        from ring_edges import count
        from shared_seam_runtime import _circular_count, _turn_block
        _turn_block.cache_clear()
        for n in (15, 16, 17, 31, 32, 33, 64, 65):
            theta = np.arange(n) * (2 * np.pi / n)
            radius = np.where(np.arange(n) % 5 == 0, 370., 500.)
            ring = np.column_stack((radius*np.cos(theta), radius*np.sin(theta)))
            for index in (0, min(15, n-1), min(16, n-1), n-1):
                moved = ring.copy()
                moved[index, 0] += 0.01
                for coords in (moved, moved[::-1], np.insert(moved, index, moved[index], axis=0)):
                    face = Polygon(coords)
                    self.assertEqual(count(face), _circular_count(face))
        self.assertGreater(_turn_block.cache_info().hits, 0)

    def test_complete_scores_and_seam_measurements(self):
        import json
        from shapely.geometry import LineString
        from field_sample import GRADER
        from pair import score
        from shared_seam_runtime import seam_quality, thresholds
        from stone_limit_generation import candidate_penalty
        raw = (LIVE.parent / "UI-02/A43/1/actual/geometry.json").read_bytes()
        edges = json.loads(raw)["edges"]
        rules = thresholds("A")
        seams = [e["points"] for e in edges if len(e["owners"]) == 2]
        expected = [seam_quality.seam_metrics(p, rules, "A") for p in seams]
        fast.install_seam_math()
        self.assertEqual(expected, [seam_quality.seam_metrics(p, rules, "A") for p in seams])
        for owner in sorted({i for e in edges for i in e["owners"]}):
            lines = [LineString(e["points"]) for e in edges if owner in e["owners"]]
            for net in ((1200.,600.),(330.,220.)):
                limits = dict(maximum_length_mm=net[0], maximum_width_mm=net[1])
                expected = score(lines,net)+candidate_penalty(
                    lines,limits,net,grader=GRADER,stock_fit=fast.batched_fit)
                self.assertEqual(expected, fast.combined_score(lines,net,limits))

    def test_power_clip_order(self):
        from prototype import power_cells
        domain = Polygon([(0,0),(12,0),(12,8),(7,8),(7,5),(0,5)])
        rng = np.random.default_rng(43)
        sites = rng.uniform(0,8,(90,2))
        for weights in [np.zeros(90), rng.uniform(-1,1,90)]:
            args = sites, weights, domain
            self.assertEqual([c.wkb for c in power_cells(*args)],
                             [c.wkb for c in fast.power_cells(*args)])

    def test_fit_all_fields(self):
        from stock_fit_continuous import exact_stock_fit
        for pts in [[(0,0),(1200,0),(1200,600),(0,600)],
                    [(100,1),(1020,20),(1150,670),(99,500),(10,200)],
                    [(0,0),(1300,1),(1501,1200),(200,1400)]]:
            for net in [(1170,570),(1200,600)]:
                self.assertEqual(exact_stock_fit(pts,*net,tolerance=0),
                                 fast.batched_fit(pts,*net,tolerance=0))

    def test_full_scaffold(self):
        import json
        import regions
        profile = json.loads((regions.LOCKED/"profiles.json").read_bytes())["A"]
        domain = Polygon([(0,0),(3000,0),(3000,2000),(0,2000)])
        args = domain,38,43,profile,monotonic()+60
        cells, unit = regions.scaffold(*args)
        actual, _ = fast.scaffold(*args)
        self.assertEqual([c.wkb for c in cells],[c.wkb for c in actual])
        pts,adj,areas = regions.extract(cells,domain,38)
        other,links,values = fast.extract(actual,domain,38)
        self.assertEqual(list(adj.items()),list(links.items()))
        np.testing.assert_array_equal(pts,other)
        np.testing.assert_array_equal(areas,values)
        params = pts,adj,3000,2000,38,unit,areas/unit**2,regions.ALIGNED,(1170,570),domain
        np.testing.assert_array_equal(regions.optimize(*params),fast.optimize(*params))


if __name__ == "__main__":
    unittest.main()
