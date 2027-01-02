from pathlib import Path
from collections import defaultdict
import sys,statistics,json
root=Path(__file__).resolve().parent
for name in sys.argv[1:]:
    path=root/name/'C1800/1/worker.log'
    workers=defaultdict(list)
    tasks=defaultdict(list)
    for line in path.read_text(encoding='utf8').splitlines():
        if line.startswith('prediction '): print(line)
        if not line.startswith('LOAD '):continue
        _,pid,kind,submitted,start,end,cpu=line.split()
        record=tuple(map(float,(submitted,start,end,cpu)))
        workers[pid].append(record)
        tasks[kind].append(record)
    if not workers:raise ValueError(name)
    span=max(r[2] for v in workers.values() for r in v)-min(r[0] for v in workers.values() for r in v)
    stats={}
    for k,v in list(workers.items())+list(tasks.items()):
        times=[r[2]-r[1] for r in v]
        stats[k]=dict(count=len(v),wall=sum(times),cpu=sum(r[3] for r in v),max=max(times),median=statistics.median(times),queue=statistics.mean(r[1]-r[0] for r in v))
    print(name,span,[(k,round(stats[k]['wall'],3)) for k in workers])
    for k in tasks:print(k,*[round(v,4) for v in stats[k].values()])
    (root/name/'load.json').write_text(json.dumps(dict(span=span,stats=stats),indent=2))
