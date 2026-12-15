"""Repair only failed networks. Move shared junctions, preserving normalized curve profiles."""
import json,time,sys
import numpy as np
from scipy.spatial import cKDTree
from five import HERE,save,inspect,preview,export,read,audit
from field_limits import Layout,stone
from shapely.geometry import LineString

def moves(layout,i,unit):
    s=layout.states[i]
    ids=sorted({k for j in layout.links[i] for k in layout.edges[j]['nodes']})
    p=layout.current
    if not s['stock'].fits:
        theta=np.deg2rad(s['stock'].best_rotation_degrees)
        for angle in (theta,theta+.08,theta-.08):
            axis=np.array([-np.sin(angle),np.cos(angle)])
            span=p[ids]@axis
            for extra in (2,8,16):
                for pivot in (.5,.15,.85):
                    q=p.copy()
                    center=span.min()+pivot*np.ptp(span)
                    q[ids]-=np.outer(span-center,axis)*(s['stock'].best_violation+extra)/np.ptp(span)
                    q[layout.fixed]=p[layout.fixed]
                    yield np.round(q,5)
    center=np.array(s['face'].centroid.coords[0])
    for ratio in (.065,.12,.185,.225):
        for k in ids:
            axis=center-p[k]
            axis/=np.linalg.norm(axis)
            for vec in (axis,-axis,axis[::-1]*[-1,1],axis[::-1]*[1,-1]):
                q=p.copy()
                q[k]+=ratio*unit*vec
                q[layout.fixed]=p[layout.fixed]
                yield np.round(q,5)

def repair(folder,root=HERE):
    start=time.monotonic()
    data=json.loads((folder/'geometry.json').read_bytes())
    out=root/'local'/folder.name
    out.mkdir(parents=True,exist_ok=False)
    layout=Layout(data)
    unit=np.sqrt(layout.total/data['stones'])
    def bad(s):return s['hard'] or not s['stock'].fits
    failed=[i for i,s in enumerate(layout.states) if bad(s)]
    log=[]
    for i in failed:
        if not bad(layout.states[i]):continue
        for trial,q in enumerate(moves(layout,i,unit),1):
            if trial>160 or time.monotonic()-start>80:break
            delta=np.linalg.norm(q-layout.origin,axis=1)
            if max(delta)>.24*unit or (q<0).any() or (q>[data['width'],data['height']]).any():continue
            changed=set(np.flatnonzero((q!=layout.current).any(axis=1)))
            if not changed:continue
            new=layout.lines.copy()
            touched=set()
            for j,e in enumerate(layout.edges):
                a,b=e['nodes']
                if not changed.intersection((a,b)):continue
                if np.linalg.norm(q[b]-q[a])<.24*unit:break
                p0,p1=complex(*q[a]),complex(*q[b])
                z=p0+layout.local[j]*(p1-p0)
                new[j]=LineString(np.round(np.stack((z.real,z.imag),axis=1),5))
                touched.update(e['owners'])
            else:
                states=layout.states.copy()
                try:
                    for k in [i,*sorted(touched-{i})]:
                        s=stone([new[j] for j in layout.links[k]])
                        if bad(s) and (k==i or not bad(layout.states[k])):break
                        if s['sharp']>max(.48,layout.states[k]['sharp']+1e-6):break
                        states[k]=s
                    else:
                        check=audit(new,unit)
                        if not check['ok'] or check['minimum_spacing']<.36:continue
                        layout.states,layout.current,layout.lines=states,q,new
                        log.append(dict(face=i,trial=trial,changed=sorted(map(int,changed)),affected=sorted(touched)))
                        break
                except ValueError:continue
    for e,line in zip(data['edges'],layout.lines):e['points']=list(line.coords)
    save(out/'geometry.json',data)
    export(out,data)
    paths=read(out,data)
    report=inspect(data,paths)
    after=audit(paths,unit)
    preview(out,data,paths)
    report.update(after=after,unit=unit,moves=log,seconds=time.monotonic()-start,
                  local_pass=bool(after['ok'] and not report['failures'] and not report['net_blocked']),
                  diagnostic_only=True,production_released=False)
    save(out/'report.json',report)
    print(folder.name,failed,log,report['failures'],report['net_blocked'],after['minimum_spacing'],flush=True)

if __name__=='__main__':
    for path in sorted((HERE/'v2').glob('*/report.json')):
        if not json.loads(path.read_bytes())['local_pass']:repair(path.parent)
