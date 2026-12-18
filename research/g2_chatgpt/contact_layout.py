"""Resolve competing hole contacts during layout, before generating seams."""
import numpy as np


def distribute_contacts(points, adjacency, curves, refs, origin, unit):
    from junctions import ALIGNED, SHORT
    from scipy.spatial import cKDTree

    junctions = sorted({node for edge, owners in adjacency.items()
                        if len(owners) == 2 for node in edge})
    if len(junctions) < 2:
        return
    tree = cKDTree(points[junctions])
    for first, second in sorted(tree.query_pairs(SHORT * unit)):
        a, b = junctions[first], junctions[second]
        middle = (a, b) if (a, b) in refs else (b, a)
        if middle not in refs:
            continue
        span = refs[middle][0]
        # Both contacts are trapped on one short polygon segment. Borrow
        # a portion of each adjacent free segment from the same native polyline.
        changes = {}
        positions = {}
        transfers = {}
        bounds = []
        for node in middle:
            sides = [edge for edge in refs if node in edge and edge != middle]
            if len(sides) != 1:
                break
            side = sides[0]
            corner = side[1 - side.index(node)]
            if corner in junctions or refs[side][0] != span:
                break
            outer = [edge for edge in refs if corner in edge and edge != side]
            if len(outer) != 1 or adjacency[outer[0]] != adjacency[side]:
                break
            edge = outer[0]
            index, start, end = refs[edge]
            source = curves[index]
            if source.handle != curves[span].handle or source.kind != "LINE" or curves[span].kind != "LINE":
                break
            tip = (start, end)[edge.index(corner)]
            contact = tip + 0.75 * (start + end - 2 * tip)
            position = source.at(contact) - origin
            if np.linalg.norm(position - points[node]) > ALIGNED * unit:
                break
            bounds.append(refs[side][side.index(corner) + 1])
            transfers[node] = corner
            positions[node] = position
            changes[edge] = (index, contact, end) if edge[0] == corner else (index, start, contact)
            changes[side] = (index, tip, contact) if side[0] == node else (index, contact, tip)
        if len(positions) != 2 or len(changes) != 4:
            continue
        others = points[[node for node in junctions if node not in middle]]
        if np.linalg.norm(positions[a] - positions[b]) < ALIGNED * unit:
            continue
        if any(np.any(np.linalg.norm(others - pos, axis=1) < ALIGNED * unit)
               for pos in positions.values()):
            continue
        # The old junction becomes the original CAD vertex. Its neighbour
        # becomes a contact. Retain all internal owners and wall coverage.
        relinked = {}
        for edge, owners in adjacency.items():
            if len(owners) == 2:
                edge = tuple(transfers.get(n, n) for n in edge)
            elif edge in changes and any(n in transfers for n in edge):
                owners = adjacency[middle]
            relinked[edge] = owners
        if len(relinked) != len(adjacency):
            continue
        adjacency.clear()
        adjacency.update(relinked)
        junctions[first], junctions[second] = transfers[a], transfers[b]
        changes[middle] = (span, *bounds)
        refs.update(changes)
        for edge in changes:
            index, start, end = refs[edge]
            for node, parameter in zip(edge, (start, end)):
                points[node] = curves[index].at(parameter) - origin
