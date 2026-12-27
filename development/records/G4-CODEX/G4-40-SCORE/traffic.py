from pathlib import Path
from collections import defaultdict
import json,sys
root=Path(__file__).resolve().parent
def read(case):
    cost=defaultdict(lambda:[0,0,0])
    scores={}
    for line in (root/case/'C1800/1/worker.log').read_text(encoding='utf8').splitlines():
        parts=line.split()
        if not parts:continue
        if parts[0]=='SCORE':
            _,sweep,j,a,b,*values=parts
            assert len(values)==6 and (sweep,j) not in scores
            scores[sweep,j]=values
            category='sweep'+sweep
        elif parts[0]=='WIRE':
            _,category,a,b=parts
        else:continue
        row=cost[category]
        row[0]+=1
        row[1]+=int(a)
        row[2]+=int(b)
    assert len(scores)==774
    print(case,dict(cost),sum(a+b for n,a,b in cost.values()))
    (root/case/'traffic.json').write_text(json.dumps(cost,indent=2))
    return scores
base=read('before')
for name in sys.argv[1:]:
    current=read(name)
    assert base==current,[i for i in base if base[i]!=current.get(i)][:5]
    print(name,'4644 score values bit-identical')
