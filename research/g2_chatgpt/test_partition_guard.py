"""The partition guard: what it reports and what it leaves alone.

The rules under test are the frozen ones: the merge window of the semantic
edge counter decides which contacts the joint search may slide, and a
crossing that no such contact can reach survives every repair the joint
search can make.
"""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import partition_guard as guard


def edge(nodes, owners, points, source=None):
    return {"nodes": list(nodes), "owners": list(owners), "points": points,
            "source_interval": source}


def seam(nodes, a, b, owners=(0, 1), source=None):
    """A straight seam between two points."""
    return edge(nodes, owners, [[float(a[0]), float(a[1])],
                                 [float(b[0]), float(b[1])]], source)


class MovableContactTests(unittest.TestCase):
    def test_only_a_long_source_bound_contact_may_move(self):
        edges = [
            seam((0, 100), (0, 0), (100, 0), owners=(0,), source=[0, 0.0, 1.0]),
            seam((100, 300), (100, 0), (300, 0), owners=(0,),
                 source=[0, 1.0, 2.0]),
            seam((300, 500), (300, 0), (500, 0), owners=(0,),
                 source=[0, 2.0, 3.0]),
            seam((100, 101), (100, 0), (100, 100), owners=(0, 1)),
        ]
        # The first wall is 100 mm long, below the merge window. The
        # second and third are longer and may carry a contact.
        movable = guard.movable_contacts(edges)
        self.assertNotIn(0, movable)
        self.assertIn(100, movable)
        self.assertIn(300, movable)

    def test_an_interior_seam_never_carries_a_movable_contact(self):
        edges = [seam((0, 1), (0, 0), (500, 0)), seam((0, 2), (0, 0), (0, 500))]
        self.assertEqual(guard.movable_contacts(edges), set())


class CrossingTests(unittest.TestCase):
    def test_two_seams_that_meet_at_a_contact_are_not_a_crossing(self):
        edges = [seam((0, 1), (0, 0), (100, 0)), seam((1, 2), (100, 0), (100, 100))]
        self.assertEqual(guard.crossing_pairs(edges), [])

    def test_two_seams_that_cross_are_reported(self):
        edges = [seam((0, 1), (0, 0), (100, 100)), seam((2, 3), (0, 100), (100, 0))]
        self.assertEqual(len(guard.crossing_pairs(edges)), 1)

    def test_a_crossing_between_two_interior_seams_is_beyond_repair(self):
        edges = [seam((0, 1), (0, 0), (100, 100)), seam((2, 3), (0, 100), (100, 0))]
        broken = guard.unrepairable(edges)
        self.assertEqual(len(broken), 1)
        self.assertEqual(broken[0]["owners"], [0, 1])

    def test_a_crossing_a_slidable_contact_can_reach_is_not_beyond_repair(self):
        # The wall from (0,0) to (400,0) is long enough to carry a movable
        # contact, and the crossing seam ends on that contact.
        edges = [
            seam((0, 1), (0, 0), (400, 0), owners=(0,), source=[0, 0.0, 1.0]),
            seam((1, 2), (400, 0), (400, 400), owners=(0, 1)),
            seam((3, 4), (0, 200), (400, 100), owners=(1, 2)),
        ]
        self.assertEqual(guard.unrepairable(edges), [])


class GuardTests(unittest.TestCase):
    def test_a_layout_without_a_crossing_is_left_alone(self):
        edges = [seam((0, 1), (0, 0), (100, 0)), seam((1, 2), (100, 0), (100, 100))]
        self.assertIs(guard.guard_partition(edges, {}, 1, (1800.0, 1200.0)),
                      edges)

    def test_a_broken_partition_is_refused(self):
        edges = [seam((0, 1), (0, 0), (100, 100)), seam((2, 3), (0, 100), (100, 0))]
        with self.assertRaises(guard.PartitionCrossing):
            guard.guard_partition(edges, {}, 1, (1800.0, 1200.0))


if __name__ == "__main__":
    unittest.main()
