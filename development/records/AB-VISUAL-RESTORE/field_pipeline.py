"""A Field 1.0. Fixed 6 m² visual trial and bounded material constraints."""
import json
from time import monotonic
from pathlib import Path
from hashlib import sha256
from collections import Counter
import numpy as np
from field_sample import OUT,CASES,export,read,inspect,preview,save
from field_joint import produce
from field_limits import Layout

VALIDATION=[*CASES,(3200,1875,38,46),(3000,2000,38,47)]
RELEASE='A-field-1.0'


def fingerprint(data):
    return sha256(json.dumps(data['edges'],sort_keys=True,separators=(',',':')).encode()).hexdigest()


def compare(base,final):
    assert len(base['edges'])==len(final['edges'])
    shift=error=0.
    for a,b in zip(base['edges'],final['edges']):
        assert a['nodes']==b['nodes'] and a['owners']==b['owners']
        x,y=[np.array(e['points']) for e in (a,b)]
        assert x.shape==y.shape
        shift=max(shift,float(np.linalg.norm(x-y,axis=1).max()))
        def normalized(xy):
            t=xy[:,0]+1j*xy[:,1]
            return (t-t[0])/(t[-1]-t[0])
        error=max(error,float(np.max(abs(normalized(x)-normalized(y)))))
    if error>1e-6:raise ValueError('edge profile changed')
    return dict(max_coordinate_delta_mm=shift,max_normalized_shape_error=error)


def check(folder,base,final,log):
    diff=compare(base,final)
    export(folder,final)
    paths=read(folder,final)
    audit=inspect(final,paths)
    degrees=Counter(q for line in paths for q in (line.coords[0],line.coords[-1]))
    assert all(k==(2 if x in (0,final['width']) and y in (0,final['height']) else 3)
               for (x,y),k in degrees.items())
    assert log['after']==Layout(final).metrics()
    assert audit['net_blocked']==len(log['after']['blocked'])
    audit.update(comparison=diff,algorithm=RELEASE,base_edges=fingerprint(base),
                 output_edges=fingerprint(final),actual_grading=log['after'])
    save(folder/'audit.json',audit)
    preview(folder,final,paths)
    return audit


def trial(params,folder,record=False):
    start=monotonic()
    seed=params[-1]
    style=json.loads((OUT/'style.json').read_bytes())
    base=produce(*params,style)
    if params in CASES:
        original=json.loads((OUT/'joint'/str(seed)/'geometry.json').read_bytes())
        assert fingerprint(base)==fingerprint(original)
    final,log=Layout(base).refine(start)
    if record:
        save(folder/'original.json',base)
    save(folder/'geometry.json',final)
    save(folder/'result.json',log)
    audit=check(folder,base,final,log)
    if monotonic()-start>90:raise TimeoutError('end-to-end sample budget')
    print(seed,log['after'],audit['comparison'],flush=True)
    return audit


def registered():
    for params in VALIDATION:
        seed=params[-1]
        folder=OUT/'locked'/str(seed)
        if params in CASES:
            base=json.loads((OUT/'joint'/str(seed)/'geometry.json').read_bytes())
            data,log=[json.loads((folder/name).read_bytes()) for name in ('geometry.json','result.json')]
            if (folder/'audit.json').exists():raise FileExistsError(folder)
            print(seed,check(folder,base,data,log)['comparison'],flush=True)
        else:
            folder.mkdir(exist_ok=False)
            trial(params,folder,True)

if __name__=='__main__':
    registered()
