"""Exercise a transactional admission check inside the recovered growth loop."""

import inspect
import json
from pathlib import Path
import subprocess
import sys
from time import monotonic

from shapely.geometry import box


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from admission import area_constraints, eligibility
from audit import ROOT, read_git


TRIAL_LIMIT = 8
GROWTH_COMMIT = '4163bd84ba2b5283e93b833e2c65b73aeaf7637b'


def graft(module, trace, changes, classifier, *, remember_prefix=False):
    source = inspect.getsource(module.generate_global_graph)
    for old, new in changes:
        if source.count(old) != 1:
            raise ValueError('Recovered growth source differs from verified archive')
        source = source.replace(old, new)
    start = source.index('    seed_cursor=0\n')
    stop = source.index('        unassigned.remove(seed); members={seed}; geom=faces[seed]', start)
    source = source[:start] + '''    refused_seeds = set()
    while unassigned:
        if len(refused_seeds) >= trial_limit:
            raise FrontierExhausted('candidate budget exhausted without freezing rejected geometry')
        seed = next((i for i in seed_order if i in unassigned and i not in refused_seeds), None)
        if seed is None:
            raise FrontierExhausted('no remaining untried seed at this frontier')
        before_trial = set(unassigned)
''' + source[stop:]
    if remember_prefix:
        start_marker = '        best_small = None\n'
        step_marker = '            members.add(chosen); unassigned.remove(chosen)\n'
        if source.count(start_marker) != 1 or source.count(step_marker) != 1:
            raise ValueError('Unexpected frontier prefix source')
        source = source.replace(start_marker, start_marker + '''        valid_prefix = None
        target_floor = {'P':cfg.target_area_p_m2[0], 'M':cfg.target_area_m_m2[0], 'S':cfg.target_area_s_m2[0]}[target_grade] * 1_000_000
''')
        source = source.replace(step_marker, step_marker + '''            if geom.area >= target_floor:
                prefix_grade, prefix_errors = frontier_eligibility(str(seed), geom, diagnostic_grade_classifier.classify)
                if prefix_grade == target_grade and not prefix_errors:
                    prefix_area = dict(accounted)
                    prefix_area[prefix_grade] += geom.area
                    prefix_budget = frontier_area_constraints(prefix_area, boundary.area-processed_area-geom.area, boundary.area)
                    if not prefix_budget['failures']:
                        valid_prefix = (geom, set(members))
''')
    marker = '        clusters.append(geom)\n'
    if source.count(marker) != 1:
        raise ValueError('Unexpected source before candidate freeze')
    source = source.replace(marker, '''        grade, reasons = frontier_eligibility(str(seed), geom, diagnostic_grade_classifier.classify)
        trial_area = dict(accounted)
        if grade is not None:
            trial_area[grade] += geom.area
        constraints = frontier_area_constraints(trial_area, boundary.area - processed_area - geom.area, boundary.area)
        reasons.extend(constraints['failures'])
        record = {'at_committed_count': len(clusters), 'seed_face': seed, 'planned_grade': target_grade,
                  'qualified_grade': grade, 'area_mm2': geom.area, 'piece_wkb': geom.wkb_hex,
                  'center_mm': list(geom.representative_point().coords)[0], 'reasons': reasons,
                  'free_before_faces': len(before_trial), 'used_faces': len(members), 'remaining': constraints}
        if reasons or grade is None:
            unassigned.update(members)
            if unassigned != before_trial:
                raise AssertionError('Rejected candidate did not restore its complete set of faces')
            record.update(status='rejected', free_after_faces=len(unassigned), exact_face_set_restored=True)
            frontier_trace.append(record)
            refused_seeds.add(seed)
            continue
        record.update(status='committed', free_after_faces=len(unassigned))
        frontier_trace.append(record)
        refused_seeds.clear()
''' + marker)
    if remember_prefix:
        point = "        reasons.extend(constraints['failures'])\n"
        source = source.replace(point, point + '''        used_prefix = False
        if reasons and valid_prefix is not None:
            prefix_geom, prefix_members = valid_prefix
            if prefix_members <= members:
                released = members - prefix_members
                unassigned.update(released)
                geom, members = prefix_geom, prefix_members
                grade, reasons = frontier_eligibility(str(seed), geom, diagnostic_grade_classifier.classify)
                trial_area = dict(accounted)
                trial_area[grade] += geom.area
                constraints = frontier_area_constraints(trial_area, boundary.area-processed_area-geom.area, boundary.area)
                reasons.extend(constraints['failures'])
                used_prefix = bool(released)
''')
        field = "        if reasons or grade is None:\n"
        source = source.replace(field,"        record['used_earlier_prefix'] = used_prefix\n" + field)
    module.__dict__.update(frontier_eligibility=eligibility, frontier_area_constraints=area_constraints,
                           frontier_trace=trace, FrontierExhausted=FrontierExhausted, trial_limit=TRIAL_LIMIT,
                           diagnostic_width_floor=200.0, diagnostic_grade_classifier=classifier,
                           diagnostic_grade_trace=[])
    exec(compile(source, '<isolated frontier admission>', 'exec'), vars(module))


class FrontierExhausted(RuntimeError):
    pass


def run(style, source_path, growth_script, *, remember_prefix=False):
    sys.path[:0] = [source_path, str(growth_script.parent)]
    from growth_guard import AREA_CHANGES, CHANGES
    from natural_stone_studio.core import global_graph_generator as growth, style_preset
    from natural_stone_studio.core.grading import GradeClassifier
    from natural_stone_studio.reference_paving import generate_reference_candidate
    from hashlib import sha256

    from audit import BASE, FIXTURE, PINS

    pinned = read_git(BASE, FIXTURE)
    manifest = json.loads((HERE.parent/'pin-lock.json').read_bytes())
    assert all(sha256(bytes.fromhex(pinned['stones'][key])).hexdigest()==manifest['wkb_sha256'][key] for key in PINS)
    records = json.loads((ROOT/'governance/BASELINE-IDENTITIES.json').read_bytes())['images']
    ref = next(row for row in records if row['style_id']==style)
    path = ROOT/ref['repository_path']
    image = path.read_bytes()
    profiles = json.loads((ROOT/'development/records/G0-REF-PROBE/result.json').read_bytes())
    profile = next(row['profile'] for row in profiles if row['requested_mode']=='auto' and row['profile']['style_id']==style)
    assert sha256(image).hexdigest()==ref['sha256']==profile['source_sha256']
    cfg = style_preset.GlobalGraphConfig(random_seed={'A':1022,'B':1020}[style])
    preset = style_preset.resolve_generation_preset(style_preset.PavingStylePreset(style,path.name,image,profile,cfg),
                                                   approve_custom_reference=True)
    trace = []
    graft(growth,trace,CHANGES+AREA_CHANGES,GradeClassifier(),remember_prefix=remember_prefix)
    start = monotonic()
    outcome = {'style':style,'reference_sha256':ref['sha256'],'requested_area_m2':6,
               'seed':cfg.random_seed,'rejected_attempts_per_frontier_limit':TRIAL_LIMIT,
               'verified_archived_pins':list(PINS),'pins_placed_in_new_layout':False}
    try:
        _, shaped, topology, validation = generate_reference_candidate(box(0,0,3000,2000),preset.profile,config=preset.config)
    except FrontierExhausted as error:
        outcome.update(finished_layout=False,stop=str(error))
    else:
        outcome.update(finished_layout=True,engine_accepted=validation.accepted,
                       hard_errors=[issue.code for issue in validation.report.hard_errors],
                       geometry={key:value.wkb_hex for key,value in shaped.stones.items()})
    outcome.update(elapsed_s=monotonic()-start,trace=trace)
    label = f'{style}-prefix' if remember_prefix else style
    (HERE/f'{label}.json').write_text(json.dumps(outcome,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(style, outcome['finished_layout'], len(trace), sum(row['status']=='committed' for row in trace))


if __name__ == '__main__':
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as directory:
        path = Path(directory)/'growth_guard.py'
        path.write_bytes(subprocess.check_output(['git','show',f'{GROWTH_COMMIT}:development/records/G0-GROWTH/growth_guard.py'],
                                               cwd=ROOT,timeout=10))
        run(sys.argv[2],sys.argv[1],path,remember_prefix='--prefix' in sys.argv[3:])
