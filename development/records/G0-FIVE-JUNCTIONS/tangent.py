"""At a crowded face, join two adjacent curves with a common physical tangent."""
from local import *
from collections import defaultdict
from scipy.interpolate import CubicHermiteSpline

def smooth(line,reverse,tangent,length):
    xy=np.array(line.coords)[::-1 if reverse else 1]
    t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
    j=min(len(t)-1,np.searchsorted(t,length))
    end=xy[j]-xy[j-1]
    end/=np.linalg.norm(end)
    arc=CubicHermiteSpline([0,t[j]],xy[[0,j]],[tangent,end])(np.linspace(0,t[j],15))
    arc[[0,-1]]=xy[[0,j]]
    return LineString(np.vstack([arc,xy[j+1:]])[::-1 if reverse else 1])

def solve(folder,face):
    start=time.monotonic()
    data=json.loads((folder/'geometry.json').read_bytes())
    layout=Layout(data)
    unit=np.sqrt(layout.total/data['stones'])
    pairs=defaultdict(list)
    for j in layout.links[face]:
        e=layout.edges[j]
        if len(e['owners'])==2:
            for k,node in enumerate(e['nodes']):pairs[node].append((j,k))
    results=[]
    best=None
    for node,uses in pairs.items():
        if len(uses)!=2:continue
        dirs=[]
        for j,k in uses:
            xy=np.array(layout.lines[j].coords)[::-1 if k else 1]
            v=xy[-1]-xy[0]
            dirs.append(v/np.linalg.norm(v))
        tangent=dirs[0]-dirs[1]
        tangent/=np.linalg.norm(tangent)
        for reach in (45,75,110,145):
            if time.monotonic()-start>55:raise TimeoutError()
            new=layout.lines.copy()
            touched=set()
            for (j,k),sign in zip(uses,[1,-1]):
                new[j]=smooth(new[j],k,sign*tangent,reach)
                touched.update(layout.edges[j]['owners'])
            passed=True
            for i in sorted(touched):
                try:s=stone([new[j] for j in layout.links[i]])
                except ValueError:
                    passed=False;break
                if s['hard'] or not s['stock'].fits or s['sharp']>max(.48,layout.states[i]['sharp']+1e-6):
                    passed=False;break
            if passed:passed=audit(new,unit)['ok']
            shift=max(layout.lines[j].hausdorff_distance(new[j]) for j,k in uses)
            results.append([node,reach,shift,bool(passed)])
            if passed and (best is None or shift<best[0]):best=(shift,node,reach,new)
    out=HERE/'tangent'/folder.name
    out.mkdir(parents=True,exist_ok=False)
    save(out/'trials.json',results)
    if best is None:raise ValueError('No feasible tangent')
    shift,node,reach,lines=best
    for e,line in zip(data['edges'],lines):e['points']=list(line.coords)
    save(out/'geometry.json',data)
    export(out,data)
    paths=read(out,data)
    report=inspect(data,paths)
    after=audit(paths,unit)
    preview(out,data,paths)
    report.update(after=after,unit=unit,node=node,reach=reach,shift_mm=shift,seconds=time.monotonic()-start,
                  local_pass=bool(after['ok'] and not report['failures'] and not report['net_blocked']),
                  diagnostic_only=True,production_released=False)
    save(out/'report.json',report)
    print(folder.name,node,reach,shift,report['local_pass'])

if __name__=='__main__':
    for p in sorted((HERE/'local').glob('*/report.json')):
        d=json.loads(p.read_bytes())
        if not d['local_pass']:
            i,=[i for i,s in enumerate(d['stones']) if s['effective_edges']>8]
            solve(p.parent,i)
