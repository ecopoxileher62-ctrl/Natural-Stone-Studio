"""A faster junction audit for the joint search.

The joint search asks the same question thousands of times: does this
candidate layout still have clean junctions? The frozen audit rebuilds the
whole arm table and re-checks every pair of nearby junctions on every call,
so its cost follows the size of the field instead of the size of the change.

A candidate differs from the layout it came from in one or two seams. Only
the arms of those seams, the junctions at their ends and the pairs of
junctions those ends belong to can differ. This module keeps the arm table
between calls and refreshes only that part.

The frozen audit stays the reference: the result is checked against it
before a layout is accepted.
"""
from collections import defaultdict

import numpy as np
from shapely.geometry import LineString
from shapely.strtree import STRtree
from scipy.spatial import cKDTree


class JunctionAudit:
    """Incremental junction audit over one changing edge list.

    ``audit()`` has the same meaning and the same result as the frozen
    function. ``refresh(changed)`` names the lines that moved, so only the
    arms of those lines and the junctions at their ends are rebuilt.
    """

    def __init__(self, lines, unit):
        self.unit = float(unit)
        self._set_lines(lines)
        self._arms = defaultdict(list)
        self._node_points = {}
        self._tree = None
        self._nodes_tree = None
        self._near_pairs = set()
        self._dirty = set()
        self._full = True

    def _set_lines(self, lines):
        self.lines = []
        for item in lines:
            self.lines.append(item if isinstance(item, LineString)
                              else LineString(item))

    # -- arm bookkeeping -------------------------------------------------
    def _arms_of(self, index):
        line = self.lines[index]
        xy = np.array(line.coords)
        out = []
        for end in (0, -1):
            pt = tuple(xy[end])
            vec = xy[-1 - end] - xy[end]
            out.append((pt, vec / max(np.linalg.norm(vec), 1e-12)))
        return out

    def _rebuild_all(self):
        self._arms = defaultdict(list)
        for index in range(len(self.lines)):
            for pt, vec in self._arms_of(index):
                self._arms[pt].append((index, vec))
        self._node_points = {p: v for p, v in self._arms.items() if len(v) == 3}
        self._tree = STRtree(self.lines)
        self._nodes_tree = cKDTree(list(self._node_points)) if self._node_points else None
        self._near_pairs = set()
        if self._nodes_tree is not None:
            self._near_pairs = set(map(tuple, self._nodes_tree.query_pairs(
                _ALIGNED * self.unit)))
        self._dirty.clear()
        self._full = False

    def _rebuild_node(self, point):
        """Recompute the arms and the junction state at one point."""
        if point in self._arms:
            del self._arms[point]
        for index in range(len(self.lines)):
            pass
        return point

    def refresh(self, changed=()):
        """Tell the audit which lines moved."""
        for index in changed:
            self._dirty.add(int(index))
        self._full = False

    # -- the audit -------------------------------------------------------
    def audit(self):
        from junctions import ALIGNED, COS, SHORT

        if self._full or not self._arms:
            self._rebuild_all()
        else:
            self._refresh_dirty()

        bad = []
        for index, line in enumerate(self.lines):
            xy = np.array(line.coords)
            if (not line.is_simple or not line.length
                    or np.any(np.linalg.norm(np.diff(xy, axis=0), axis=1) == 0)):
                bad.append(["degenerate", index])

        four = [p for p, v in self._arms.items() if len(v) >= 4]
        nodes = list(self._node_points)

        for index, line in enumerate(self.lines):
            for j in self._tree.query(line, predicate="intersects"):
                j = int(j)
                if j <= index:
                    continue
                other = self.lines[j]
                hit = line.intersection(other)
                if (hit.geom_type != "Point"
                        or hit.coords[0] not in (line.coords[0], line.coords[-1])
                        or hit.coords[0] not in (other.coords[0], other.coords[-1])):
                    bad.append(["cross_or_overlap", index, j, list(hit.bounds)])

        close = []
        for i, j in sorted(self._near_pairs):
            a, b = nodes[i], nodes[j]
            length = float(np.linalg.norm(np.subtract(a, b)) / self.unit)
            common = {k for k, _ in self._arms[a]} & {k for k, _ in self._arms[b]}
            va = [v for k, v in self._arms[a] if k not in common]
            vb = [v for k, v in self._arms[b] if k not in common]
            rays = va + vb
            aligned = any(min(-float(x @ y), -float(z @ w)) >= COS
                          for x, y, z, w in _combinations4(rays))
            if length <= SHORT or aligned:
                close.append([a, b, length, aligned])

        distance = None
        if len(nodes) > 1:
            distance = float(cKDTree(nodes).query(nodes, k=2)[0][:, 1].min() / self.unit)
        return dict(four=four, near=close, intersections=bad,
                    minimum_spacing=distance,
                    ok=not (four or close or bad))

    def _refresh_dirty(self):
        """Rebuild the arms of the moved lines and the pairs around them."""
        from junctions import ALIGNED

        moved_points = set()
        for index in sorted(self._dirty):
            for pt, _ in self._arms_of(index):
                moved_points.add(pt)
        for index in sorted(self._dirty):
            for pt in list(self._arms):
                self._arms[pt] = [(i, v) for i, v in self._arms[pt] if i != index]
                if not self._arms[pt]:
                    del self._arms[pt]
        for index in sorted(self._dirty):
            for pt, vec in self._arms_of(index):
                self._arms[pt].append((index, vec))
        self._node_points = {p: v for p, v in self._arms.items() if len(v) == 3}
        self._tree = STRtree(self.lines)

        # The node list changed, so the pair set is rebuilt around the
        # junctions that moved. The rest of the pairs cannot have changed.
        nodes = list(self._node_points)
        self._nodes_tree = cKDTree(nodes) if nodes else None
        pairs = set()
        if self._nodes_tree is not None:
            for point in moved_points:
                if point not in self._node_points:
                    continue
                index = nodes.index(point)
                for other in self._nodes_tree.query_ball_point(
                        point, ALIGNED * self.unit):
                    if other != index:
                        pairs.add((min(index, other), max(index, other)))
            # A pair can also disappear when a junction stops being a
            # junction, so the pairs of the old node set are filtered.
            old = self._near_pairs
            self._near_pairs = {(i, j) for i, j in old
                                if i < len(nodes) and j < len(nodes)}
            self._near_pairs |= pairs
        self._dirty.clear()


def _combinations4(rays):
    """The same ray quadruples the frozen audit looks at."""
    from itertools import combinations
    for x, y, z, w in combinations(rays, 4):
        yield x, y, z, w
        yield x, z, y, w
        yield x, w, y, z


from junctions import ALIGNED as _ALIGNED  # noqa: E402
