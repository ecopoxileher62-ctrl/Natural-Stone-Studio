"""Evaluate separate machining seams on four fixed frozen CAD parent stones."""
import argparse
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import json
from math import ceil, cos, degrees, hypot, pi, radians, sin
from pathlib import Path
from time import monotonic

import ezdxf
from shapely.geometry import LineString, MultiPoint, Point, box
from shapely.ops import split, unary_union

from natural_stone_studio.construction_package import recover_candidate_stones
from natural_stone_studio.core.grading import GradeClassifier
from stock_fit_continuous import exact_stock_fit
from dxf_output_gate import _junction_degrees


DOMAIN = box(0, 0, 12000, 10000)
EPS = .001
MAX_CUTS = 1200
MAX_SECONDS = 12
MAX_DEPTH = 4
STOCK_AREA = 720000


def measured(face, calculator):
    coords = list(face.exterior.coords)[:-1]
    fit = exact_stock_fit(coords)
    stock_possible = face.area <= STOCK_AREA + EPS and fit.fits
    grade = calculator.classify('part', face)
    edges = grade.measure.effective_edge_count
    return {'area_mm2': face.area, 'effective_edges': edges, 'stock_fits': stock_possible,
            'stock_fit': asdict(fit), 'effective_width_mm': grade.measure.effective_width_mm,
            'aspect_ratio': grade.measure.aspect_ratio,
            'hard_failures': list(grade.reasons) + ([] if 5 <= edges <= 8 else ['OUTSIDE_5_TO_8'])
                             + ([] if stock_possible else ['STOCK_FIT_FAILED'])}


def cutting_options(polygon, fit_angle):
    center = polygon.centroid
    coords = list(polygon.exterior.coords)[:-1]
    extent = 2 * hypot(polygon.bounds[2] - polygon.bounds[0], polygon.bounds[3] - polygon.bounds[1])
    angle = radians(fit_angle)
    for delta in (0, pi / 2, pi / 6, -pi / 6, pi / 3, -pi / 3):
        ux, uy = cos(angle + delta), sin(angle + delta)
        x0, y0 = center.x, center.y
        projection = [(x-x0)*ux + (y-y0)*uy for x,y in coords]
        lo, hi = min(projection), max(projection)
        for fraction in (.5, 1/3, 2/3):
            normal_offset = lo + fraction * (hi-lo)
            x, y = x0+ux*normal_offset, y0+uy*normal_offset
            yield LineString([(x - uy*extent, y+ux*extent), (x+uy*extent, y-ux*extent)])


class Search:
    def __init__(self, grader, fixed_junctions):
        self.grader = grader
        self.fixed_junctions = fixed_junctions
        self.started = monotonic()
        self.trials = 0
        self.rejects = Counter()
        self.best = None
        self.best_rank = None
        self.stop = 'tree_exhausted'

    def exhausted(self):
        if self.trials >= MAX_CUTS or monotonic() - self.started >= MAX_SECONDS:
            self.stop = 'budget_reached'
            return True
        return False

    def consider(self, pieces, cuts):
        metrics = [row for _, row in pieces]
        fits = sum(row['stock_fits'] for row in metrics)
        passed = sum(not row['hard_failures'] for row in metrics)
        good_area = sum(row['area_mm2'] for row in metrics if not row['hard_failures'])
        fit_area = sum(row['area_mm2'] for row in metrics if row['stock_fits'])
        over = sum(max(0, row['effective_edges']-8) + max(0, 5-row['effective_edges']) for row in metrics)
        rank = (passed == len(pieces), fits == len(pieces), good_area, fit_area, -over, -len(cuts))
        if self.best_rank is None or rank > self.best_rank:
            self.best_rank, self.best = rank, (pieces, cuts)
        return passed == len(pieces)

    def plan(self, parent):
        root = (parent, measured(parent, self.grader))
        result = self.visit([(root, 0)], [])
        return result or self.best

    def visit(self, state, cuts):
        pieces = [piece for piece, _ in state]
        if self.consider(pieces, cuts):
            self.stop = 'qualified_local_partition'
            return pieces, cuts
        if self.exhausted():
            return None
        bad = [(i, piece, depth) for i, (piece, depth) in enumerate(state)
               if piece[1]['hard_failures']]
        movable = [item for item in bad if item[2] < MAX_DEPTH]
        if not movable:
            return None
        i, (target, stats), depth = max(movable, key=lambda entry:
             (not entry[1][1]['stock_fits'], entry[1][1]['effective_edges'], entry[1][0].area))
        proposals = []
        for line in cutting_options(target, stats['stock_fit']['best_rotation_degrees']):
            if self.exhausted():
                break
            self.trials += 1
            children = list(split(target, line).geoms)
            if len(children) != 2 or any(not part.is_valid or part.interiors or part.area < 40000 for part in children):
                self.rejects['not_two_valid_workable_faces'] += 1
                continue
            shared = children[0].boundary.intersection(children[1].boundary)
            if shared.geom_type != 'LineString' or shared.length <= EPS:
                self.rejects['cut_not_one_shared_span'] += 1
                continue
            if any(self.fixed_junctions.distance(Point(end)) < EPS for end in (shared.coords[0], shared.coords[-1])):
                self.rejects['existing_junction_contact'] += 1
                continue
            updated = [(part, measured(part, self.grader)) for part in children]
            if any(row['effective_edges'] < 5 for _, row in updated):
                self.rejects['child_below_five_edges'] += 1
                continue
            priority = (sum(not row['hard_failures'] for _, row in updated),
                        sum(row['stock_fits'] for _, row in updated),
                        -max(row['effective_edges'] for _, row in updated),
                        -max(row['stock_fit']['best_violation'] for _, row in updated))
            proposals.append((priority, updated, shared))
        for _, pieces, seam in sorted(proposals, key=lambda proposal: proposal[0], reverse=True):
            branch = state[:i] + state[i+1:] + [(piece, depth+1) for piece in pieces]
            answer = self.visit(branch, [*cuts, seam])
            if answer is not None:
                return answer
            if self.exhausted():
                return None
        return None


def case(style, root, output):
    path = root / f'{style}-numbered-diagnostic.dxf'
    faces = recover_candidate_stones(DOMAIN, path)
    geometry = ezdxf.readfile(path)
    original_lines = []
    for entity in geometry.modelspace().query('LWPOLYLINE[layer=="OF-填充"]'):
        original_lines.append(LineString(entity.get_points('xy')))
    junctions = MultiPoint([Point(path.coords[k]) for path in original_lines for k in (0,-1)]
                           + [Point(p) for p in list(DOMAIN.exterior.coords)[:-1]])
    classifier = GradeClassifier()
    source = [(key, face, measured(face, classifier)) for key, face in sorted(faces.items())]
    slight = min(source, key=lambda item: (item[2]['stock_fit']['best_violation'], item[0]))
    by_area = sorted(source, key=lambda item: item[1].area)
    typical = by_area[len(by_area)//2]
    assert slight[0] != typical[0]
    rows = []
    chosen_seams = []
    for label, (key, parent, row) in zip(('lowest-stock-pressure', 'median-area'), (slight, typical)):
        planner = Search(classifier, junctions)
        pieces, cuts = planner.plan(parent)
        footprint = unary_union([face for face,_ in pieces])
        discrepancy = footprint.symmetric_difference(parent).area
        assert discrepancy < EPS and abs(sum(face.area for face,_ in pieces) - footprint.area) < EPS
        new_degree = sum(v >= 4 for v in _junction_degrees(unary_union([parent.boundary, *cuts])).values())
        approved = all(not stats['hard_failures'] for _, stats in pieces) and new_degree == 0
        if approved:
            chosen_seams.extend(cuts)
        rows.append(dict(selection=label,parent=key,parent_outline_wkb=parent.wkb_hex,parent_measurement=row,
                         cut_attempts=planner.trials,elapsed_seconds=monotonic()-planner.started,
                         stop=planner.stop,rejections=dict(planner.rejects),footprint_discrepancy_mm2=discrepancy,
                         new_local_high_degree_nodes=new_degree,passed_all_local_checks=approved,
                         pieces=[dict(wkb=face.wkb_hex, **stats) for face,stats in pieces],
                         added_machining_seams=[dict(wkb=seam.wkb_hex, length_mm=seam.length) for seam in cuts]))
    if chosen_seams:
        overlay = ezdxf.new('R2018')
        overlay.units = 4
        overlay.layers.new('NSS-加工分缝-试验', dxfattribs={'color': 1})
        for seam in chosen_seams:
            overlay.modelspace().add_lwpolyline(list(seam.coords), dxfattribs={'layer': 'NSS-加工分缝-试验'})
        overlay.saveas(output / f'{style}-machining-overlay.dxf')
    return {'style':style, 'source_dxf_sha256':sha256(path.read_bytes()).hexdigest(), 'cases':rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('closed_cad_dir', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    results = [case(style, args.closed_cad_dir, args.output) for style in ('A','B')]
    (args.output / 'machining-probe.json').write_text(json.dumps(results, indent=2)+'\n', encoding='utf-8')
    for row in results:
        for sample in row['cases']:
            print(row['style'], sample['parent'], sample['cut_attempts'], sample['stop'],
                  [(p['effective_edges'], p['stock_fits']) for p in sample['pieces']])


if __name__ == '__main__':
    main()
