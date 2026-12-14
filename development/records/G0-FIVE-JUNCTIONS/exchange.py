"""Local T1 exchange. Separate old faces and connect the two endpoint neighbours."""
from copy import deepcopy
from local import *
from field_balance import bend

def flip(data,j,gap,curved):
    data=deepcopy(data)
    e=data['edges'][j]
    a,b=e['nodes']
    left,right=e['owners']
    x,y=np.array(e['points'])[[0,-1]]
    mid=(x+y)/2
    normal=(y-x)[::-1]*[-1,1]/np.linalg.norm(y-x)
    endpoint={};sides={}
    for other in data['edges']:
        if other is e:continue
        for k,node in enumerate(other['nodes']):
            if node not in (a,b):continue
            common=set(other['owners'])&{left,right}
            if len(common)!=1 or len(other['owners'])!=2:return None
            owner=common.pop()
            third,=set(other['owners'])-{owner}
            if endpoint.setdefault(node,third)!=third:return None
            xy=np.array(other['points'])[::-1 if k else 1]
            side=1 if np.dot(xy[-1]-mid,normal)>0 else -1
            if sides.setdefault(owner,side)!=side:return None
            other['nodes'][k]=a if side>0 else b
            pos=mid+side*normal*gap/2
            z=xy[:,0]+1j*xy[:,1]
            z=complex(*pos)+(z-z[0])*(z[-1]-complex(*pos))/(z[-1]-z[0])
            other['points']=np.round(np.stack([z.real,z.imag],1),5)[::-1 if k else 1].tolist()
    if len(endpoint)!=2 or len(set(sides.values()))!=2:return None
    e['owners']=[endpoint[a],endpoint[b]]
    if len(set(e['owners']))!=2:return None
    if any(other is not e and set(other['owners'])==set(e['owners']) for other in data['edges']):return None
    xy=np.round([mid+normal*gap/2,mid-normal*gap/2],5)
    if curved:
        profile=json.loads((HERE/'profiles.json').read_bytes())[data['style']]
        xy=bend(*xy,profile,np.random.default_rng(data['seed']),gap*2)
    e.update(points=xy.tolist(),profile='T1')
    return data

def solve(folder,face,root=HERE):
    start=time.monotonic()
    data=json.loads((folder/'geometry.json').read_bytes())
    unit=np.sqrt(data['width']*data['height']/data['stones'])
    results=[];best=None
    for j,e in enumerate(data['edges']):
        if face not in e['owners'] or len(e['owners'])!=2:continue
        order=sorted((.47,.55,.65))
        for length in order:
            for curved in (True,False):
                if time.monotonic()-start>55:raise TimeoutError()
                trial=flip(data,j,length*unit,curved)
                log=dict(edge=j,length=length,curved=curved)
                results.append(log)
                if trial is None:log['reject']='topology';continue
                lines=[LineString(edge['points']) for edge in trial['edges']]
                status=audit(lines,unit)
                if not status['ok'] or status['minimum_spacing']<.36:
                    log['reject']='junctions';continue
                try:
                    touched=set(e['owners']+trial['edges'][j]['owners'])
                    states={i:stone([l for l,u in zip(lines,trial['edges']) if i in u['owners']]) for i in touched}
                    bad=[i for i,s in states.items() if s['hard'] or not s['stock'].fits or s['sharp']>.48]
                    if bad:log['reject']=bad;continue
                    report=inspect(trial,lines)
                    if report['failures'] or report['net_blocked']:log['reject']='full';continue
                except (AssertionError,ValueError):
                    log['reject']='invalid';continue
                metric=sum((s['face'].area/unit**2-1)**2 for s in states.values())
                log['score']=metric
                if best is None or metric<best[0]:best=(metric,trial,log)
    out=root/'exchange'/folder.name
    out.mkdir(parents=True,exist_ok=False)
    save(out/'trials.json',results)
    if best is None:raise ValueError('No feasible exchange')
    _,data,move=best
    save(out/'geometry.json',data)
    export(out,data)
    paths=read(out,data)
    report=inspect(data,paths)
    after=audit(paths,unit)
    preview(out,data,paths)
    report.update(after=after,unit=unit,exchange=move,seconds=time.monotonic()-start,
                  local_pass=bool(after['ok'] and not report['failures'] and not report['net_blocked']),
                  diagnostic_only=True,production_released=False)
    save(out/'report.json',report)
    print(folder.name,move,report['local_pass'])

if __name__=='__main__':
    for p in sorted((HERE/'local').glob('*/report.json')):
        d=json.loads(p.read_bytes())
        if not d['local_pass']:
            i,=[i for i,s in enumerate(d['stones']) if s['effective_edges']>8]
            solve(p.parent,i)
