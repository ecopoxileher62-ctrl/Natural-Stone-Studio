from full import root,raw,p,json
from arc_sites import boundary_capacity
from check import load,read,sha
from areas import stats

def test_capacity():
    region=p.inspect(raw)[24]
    for paths in (region["paths"], [ring[::-1] for ring in region["paths"]]):
        assert boundary_capacity(paths,0)==37
        assert boundary_capacity(paths,50)==50

def test_grade_and_unchanged_regions():
    before=load()
    assert stats(before)["failed"]==[25]
    assert sum(len(l["deviations"]) for l in before)<653
    hashes=json.loads((root/'NJ-hashes.json').read_bytes())
    assert len(hashes)==25
    for i,(r,l) in enumerate(zip(hashes,before),1):
        assert sha(l)==r['old']
        assert (r['new']==r['old'])==(i!=25)
    assert sha(read("regen/25"))==hashes[-1]['new']

def test_native_contacts_and_hole():
    for run in ('balanced','regen'):
        d=root/run/'25'/'actual'
        r=json.loads((d/'report.json').read_bytes())
        assert r['native_unchanged'] and r['max_contact_mm']<=1e-6 and r['local_pass']
        data=json.loads((d/'geometry.json').read_bytes())
        for slide in data['joint_selection']['slides']:
            refs=[]
            for edge in data['edges']:
                ref=edge.get('source_interval')
                if ref and slide['node'] in edge['nodes']:
                    refs.append((ref[0],ref[1+edge['nodes'].index(slide['node'])]))
            assert len(refs)==2 and all(ref==(slide['span'],slide['to']) for ref in refs)
    for item in json.loads((root/'audit.json').read_bytes()):
        assert len(item['regions'])==25
        assert item['regions'][-1]['holes']==1
        assert all(r['delta_mm2']==0 and not any(r['defects']) for r in item['regions'])

def test_small_board_components():
    from distribution import metrics
    for path in ('balanced','regen'):
        data=metrics(root/path/'25')
        assert data['pairs']['SS']<14
        assert max(map(len,data['groups']))<=7
        assert data['shares']['S']<.3231
        assert data['shares']['P']>=.2734

def test_bend_transfers_no_area():
    import numpy as np
    def geometry(run):
        return json.loads((root/run/'25/actual/geometry.json').read_bytes())
    first,second=geometry('joint'),geometry('balanced')
    edits=[x['edge'] for x in second['joint_selection']['shared_seam_changes'] if x['family']=='ring_bend']
    assert edits
    for i in edits:
        x,y=[np.asarray(g['edges'][i]['points']) for g in (first,second)]
        assert x.shape==y.shape
        np.testing.assert_array_equal(x[[0,-1]],y[[0,-1]])
        def twice_area(v):
            v=v-v[0]
            return v[:-1,0]@v[1:,1]-v[:-1,1]@v[1:,0]
        assert abs(twice_area(x)-twice_area(y))<1e-6
