"""Resolve legacy overlay incompatibilities by restoring the archived cut."""
import json
from shutil import copyfile

import ezdxf

from check_curved_overlay import TARGET, audit, export_and_check
from curve_machining import SRC, OUT, LAYER, read, check


def run():
    issue=json.loads((TARGET/'overlay-regression.json').read_bytes())
    assert issue['failures']=={'P09-02':['OUTSIDE_5_TO_8']}
    target=OUT/'verified'
    target.mkdir(exist_ok=False)
    name='A-pair-check.dxf'
    before=ezdxf.readfile(SRC/name)
    doc=ezdxf.readfile(TARGET/name)
    archived=read(before)[1]
    trial=read(doc)[1]
    owners=json.loads((TARGET/'A-readback.json').read_bytes())['owners']
    affected=[i for i,(p,q) in enumerate(zip(archived,trial,strict=True))
              if 'P09-02' in owners[i] and not p.equals(q)]
    assert affected==[4]
    entities=[e for e in doc.modelspace() if e.dxf.layer==LAYER]
    for i in affected:
        entities[i].set_points(archived[i].coords,format='xy')
    doc.saveas(target/name)
    report=check('A',target,internal=True)
    print(report['new'])
    (target/'A-readback.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    changed=export_and_check('A',target)
    print([(k,p['hard_failures']) for k,p in changed['machined'].items() if p['hard_failures']])
    # Only A changed. Carry B's already verified readback and cycle counts.
    b=issue['reports'][1]
    assert b['style']=='B' and all(not m['hard_failures'] for m in b['machined'].values())
    for filename in ('B-pair-check.dxf','B-cuts-only.dxf','B-readback.json'):
        copyfile(TARGET/filename,target/filename)
        assert (TARGET/filename).read_bytes()==(target/filename).read_bytes()
    failures=audit([changed],target)
    if failures:
        raise RuntimeError(failures)
    path=target/'overlay-regression.json'
    result=json.loads(path.read_bytes())
    result['reports'].append(b)
    result['representations']+=sum(m['verified_representations'] for m in b['machined'].values())
    result['restored_indices_A']=affected
    print('final',result['representations'])
    path.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    run()
