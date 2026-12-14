"""Replay one registered input, audit every shared contact and preserve limits."""
from field_sample import OUT,CASES,read,save,sha256,json,np
from field_joint import produce
from field_style import REF
from collections import Counter
import scipy,cv2,shapely,ezdxf,sys,PIL


def report():
    style=json.loads((OUT/'style.json').read_bytes())
    assert sha256(REF.read_bytes()).hexdigest()==style['sha256']
    results=[]
    for params in CASES:
        folder=OUT/'joint'/str(params[-1])
        data=json.loads((folder/'geometry.json').read_bytes())
        lines=read(folder,data)
        check=json.loads((folder/'audit.json').read_bytes())
        assert not check['failures']
        degree=Counter(p for s in lines for p in (s.coords[0],s.coords[-1]))
        w,h,n,seed=params
        pairs=[]
        sag=[]
        for line,edge in zip(lines,data['edges']):
            xy=np.array(line.coords)
            if len(edge['owners'])==1:
                assert any((xy[:,i]==v).all() for i,v in [(0,0),(0,w),(1,0),(1,h)])
                continue
            pairs.append(tuple(sorted(edge['owners'])))
            delta=xy[-1]-xy[0]
            t=(xy-xy[0])@delta/(delta@delta)
            assert np.all(np.diff(t)>0)
            sag.append(np.interp(np.arange(1,8)/8,t,(xy-xy[0])@[-delta[1],delta[0]]/(delta@delta)))
        assert all(v==(2 if x in (0,w) and y in (0,h) else 3) for (x,y),v in degree.items())
        assert len(set(pairs))==len(pairs)
        sag=np.array(sag)
        replayed=False
        if seed==43:
            fresh=produce(*params,style)
            assert fresh['edges']==data['edges']
            replayed=True
        row=dict(seed=seed,faces=check['faces'],contacts=len(pairs),replayed_equal=replayed,
                 both_sides=float(np.mean((sag.min(1)<-.01)&(sag.max(1)>.01))),
                 median_offset=float(np.median(np.max(abs(sag),axis=1))),
                 areas=[round(float(s['area_mm2']),2) for s in check['stones']],
                 legacy=Counter(s['effective_edges'] for s in check['stones']),
                 circular=Counter(s['circular_edges'] for s in check['stones']),
                 fixture_fail_ids=[i+1 for i,s in enumerate(check['stones']) if not s['fixture_fit']],
                 degree_histogram=Counter(degree.values()),
                 files={p.name:sha256(p.read_bytes()).hexdigest() for p in folder.iterdir() if p.is_file()})
        print(seed,row['both_sides'],row['fixture_fail_ids'],replayed,row['legacy'])
        results.append(row)
    assert len({r['files']['geometry.json'] for r in results})==3
    save(OUT/'verification.json',dict(python=sys.version,environment={m.__name__:m.__version__
         for m in (np,scipy,shapely,cv2,ezdxf,PIL)},samples=results,visual_accepted=False,construction_released=False))


if __name__=='__main__':
    report()
