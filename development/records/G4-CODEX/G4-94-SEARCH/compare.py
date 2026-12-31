from pathlib import Path
import json, sys, hashlib
from stone_limit_worker import LIVE
sys.path.insert(0,str(LIVE))
import curve_trial, joint_select as j, ezdxf
from planar_joint import boundary_plan
root=Path(__file__).resolve().parent
base=root.parent/'G4-92-JOINT'
def load(p):
    return json.loads(p.read_bytes())
def frozen_order(folder):
    data=load(folder/'joint-first.json')
    edges=data['edges']
    curves=curve_trial.collect(ezdxf.readfile(folder.parent/'source.dxf').modelspace())
    plan=boundary_plan(edges, curves, original=j.plan_slides)
    failing={x['id'] for x in data['report']['violations']}
    plan.sort(key=lambda o: 0 if failing.intersection(o['owners']) else 1)
    for off in plan:
        for side,node in off['movable']:
            for target in j.slide_range(edges,node,curves):
                span=target['span']
                for param in j.candidate_params(curves[span],*target['interval'],target['current']):
                    yield [node,float(param),span]
for case in sys.argv[1:]:
    old=base/('after' if case.startswith('C') else 'final')
    new=root/case
    a,b=[load(x/'1/layout.json') for x in (old,new)]
    print(case,load(old/'result.json')['seconds'],load(new/'result.json')['seconds'])
    print('different fields',[k for k in a if a[k]!=b.get(k)])
    assert a==b
    print(hashlib.sha256(json.dumps(a,sort_keys=True).encode()).hexdigest())
    for name in ('first','second'):
        for row in load(new/'result.json')[name]:
            assert row['coverage_error_mm2']==row['closure_error_mm2']==0
    if case.startswith('E'):
        for folder in ('before-mix','actual'):
            prev,now=[x/'1'/folder for x in (old,new)]
            t=load(now/'size-generation-trace.json')
            baseline=load(prev/'size-generation-trace.json')
            print(folder, 'calls',baseline['joint_layout_gate_calls'],t['joint_layout_gate_calls'],
                  'scores',baseline['joint_candidate_scores'],t['joint_candidate_scores'],
                  'progress',t['joint_progress'],'window',t.get('search_window'),'reused',t.get('reused_gate_results'))
            assert t['joint_candidate_scores']>=baseline['joint_candidate_scores']
            assert t['joint_layout_gate_calls']>=baseline['joint_layout_gate_calls']
            assert 'audit_difference' not in t
            it=frozen_order(prev)
            for i,entry in enumerate(t['search_order']):
                assert next(it)==entry,i
            print(len(t['search_order']),'moves in frozen order')
