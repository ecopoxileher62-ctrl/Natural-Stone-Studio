from pathlib import Path
import json
root=Path(__file__).resolve().parent
def load(path):
    return json.loads(path.read_bytes())

for name, runs in [('C1800',['fixed','faster']),('two_small_regions',['serial','parallel','faster'])]:
    before=None
    for run in runs:
        folder=root/run/name
        result=load(folder/'result.json')
        assert 'failure' not in result
        outputs=[]
        for layout in sorted(folder.glob('*/layout.json')):
            data=load(layout)
            assert data.get('effective_seed',data['request']['seed'])==43
            assert data['grade_distribution']['passed']
            outputs.append({k:data.get(k) for k in ('seams','faces','joint_widths_mm','grade_distribution','deviations')})
            r=load(layout.parent/'actual/report.json')
            assert r['local_pass'] and r['native_unchanged'] and r['area_error_mm2']==0
            if name=='C1800':
                g=load(layout.parent/'actual/geometry.json')
                owners=[e['owners'] for e in g['edges'] if 33 in e['owners']]
                print('owner 33',owners,r['requested_stone_limits']['faces'][33])
                assert len(owners)>=4 and r['requested_stone_limits']['faces'][33]['fits_requested_net']
        print(name,run,result['seconds'],result['total'],len(outputs),result['export']['deviations'])
        if before is not None:
            assert outputs==before
            print('Exact match of faces, seams, labels, widths, grade distribution, deviations')
        before=outputs
