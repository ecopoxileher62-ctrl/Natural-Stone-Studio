"""Check shape and area attainability together before a growth face is frozen."""

from collections import Counter
from math import isfinite
from pathlib import Path
import sys

from shapely import from_wkb

from audit import read_git, write


BANDS = {'P':(.30,.40),'M':(.45,.55),'S':(.10,.20)}
TRACES = '4163bd84ba2b5283e93b833e2c65b73aeaf7637b'


def area_constraints(committed, free_area, domain_area):
    """Necessary conditions only: real remaining space can still be infeasible."""
    if domain_area <= 0 or not isfinite(free_area) or free_area < -.001:
        raise ValueError('Invalid remaining area')
    missing = {key:max(0.0, low*domain_area-committed[key]) for key,(low,_) in BANDS.items()}
    excess = [key for key,(_,high) in BANDS.items() if committed[key] > high*domain_area+.001]
    failures = [f'{key}_MAX_EXCEEDED' for key in excess]
    if sum(missing.values()) > free_area + .001:
        failures.append('REMAINING_AREA_CANNOT_MEET_GRADE_MINIMUMS')
    return {'required_mm2':missing,'free_mm2':max(0.0,free_area),'failures':failures}


def eligibility(key, shape, classify):
    verdict = classify(key, shape)
    edges = verdict.measure.effective_edge_count
    reasons = list(verdict.reasons)
    if edges > 8:
        reasons.append('EFFECTIVE_EDGES_OVER_8')
    if verdict.grade is None or not verdict.valid or not 5 <= edges <= 8:
        return None, reasons
    return verdict.grade.value, reasons


def replay(trace, classify):
    domain = 6_000_000.0
    committed = dict.fromkeys(BANDS,0.0)
    occupied = 0.0
    rows = []
    for index, item in enumerate(trace, 1):
        shape = from_wkb(bytes.fromhex(item['polygon_wkb']))
        occupied += shape.area
        grade, failures = eligibility(str(index),shape,classify)
        if grade:
            committed[grade] += shape.area
        budget = area_constraints(committed,domain-occupied,domain)
        rows.append({'index':index,'requested':item['planned'],'candidate_grade':grade,'center_mm':item['center_mm'],
                     'geometry_rejections':failures,'still_attainable':not budget['failures'],**budget})
    assert abs(occupied-domain) < .001
    return {'candidates':len(rows),'local_valid':sum(bool(row['candidate_grade']) for row in rows),
            'geometry_reasons':dict(Counter(reason for row in rows for reason in row['geometry_rejections'])),
            'first_impossible_frozen_prefix':next((row['index'] for row in rows if not row['still_attainable']),None),
            'qualified_ratios':{key:area/domain for key,area in committed.items()},'rows':rows}


if __name__ == '__main__':
    sys.path.insert(0,sys.argv[1])
    from natural_stone_studio.core.grading import GradeClassifier

    results = {}
    for style in ('A','B'):
        for mode in ('area','area-plan'):
            key = f'{style}-{mode}'
            trace = read_git(TRACES,f'development/records/G0-GROWTH/{key}/grade-trace.json')
            results[key] = replay(trace,GradeClassifier().classify)
    write('admission-replay.json',results)
    print({key:(row['local_valid'],row['candidates'],row['first_impossible_frozen_prefix']) for key,row in results.items()})
