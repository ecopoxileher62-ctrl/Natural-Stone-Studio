"""Recheck final CAD and build the immutable five-profile comparison set."""
import base64,json
from pathlib import Path
from hashlib import sha256
import numpy as np
from shapely.geometry import shape
from five import HERE,CASES,BASE,read,source,audit,inspect,save
from field_limits import stone
from ring_edges import count
from shapely import union_all

def image(path):
    return 'data:image/'+path.suffix[1:]+';base64,'+base64.b64encode(path.read_bytes()).decode()

def stats(data):
    area=np.array([p['area_mm2'] for p in data['stones']])
    return (np.quantile(area,.9)/np.quantile(area,.1)).item()

def measure(paths,data):
    profiles=[];angles=[]
    for l,e in zip(paths,data['edges']):
        if len(e['owners'])!=2:continue
        q=np.array(l.coords)
        d=q[-1]-q[0]
        angles.append(np.arctan2(abs(d[1]),abs(d[0])))
        h=(q-q[0])@np.array([-d[1],d[0]])/(d@d)
        profiles.append([max(abs(h)),float(min(h)<-.01 and max(h)>.01)])
    return dict(sag=float(np.median(np.array(profiles)[:,0])),
        opposing=float(np.mean(np.array(profiles)[:,1])),angle=float(np.median(angles)))

def verify(folder,root=HERE):
    data=json.loads((folder/'geometry.json').read_bytes())
    paths=read(folder,data)
    domain=shape(data['boundary']) if 'boundary' in data else None
    area=domain.area if domain is not None else data['width']*data['height']
    u=np.sqrt(area/data['stones'])
    post=audit(paths,u)
    if not post['ok']:raise ValueError((folder,post))
    if domain is None:
        d=inspect(data,paths)
        if d['failures'] or d['net_blocked']:raise ValueError(folder)
        metrics=dict(ratio=d['median_adjacent_ratio'],spread=stats(d),**measure(paths,data))
    else:
        edges=list(zip(paths,data['edges']))
        if not domain.boundary.equals(union_all([l for l,e in edges if len(e['owners'])==1])):
            raise ValueError('Boundary drift')
        faces=[]
        for i in range(data['stones']):
            s=stone([l for l,e in edges if i in e['owners']])
            if s['hard'] or not s['stock'].fits:raise ValueError((folder,i))
            faces.append(s['face'])
        net=union_all(faces)
        if domain.symmetric_difference(net).area>1e-6 or abs(sum(p.area for p in faces)-net.area)>1e-6:
            raise ValueError('Coverage')
        metrics={}
    return dict(folder=folder.relative_to(root).as_posix(),faces=data['stones'],junctions=post,
                cad_sha256=sha256((folder/'network.dxf').read_bytes()).hexdigest(),**metrics)

def build():
    profiles=json.loads((HERE/'profiles.json').read_bytes())
    results={};gallery={}
    for key in CASES:
        profile=profiles[key]
        path,digest=source(key)
        if digest!=profile['sha256']:raise ValueError('Profile identity')
        q=profile['area_quantiles']
        gallery[key]=dict(original=image(path),ref=[profile['median_adjacent_ratio'],q[18]/q[2],
            profile['sag_quantiles'][10],profile['both_sides']],examples={})
        for seed in range(43,46):
            code=key+str(seed)
            folder=next(HERE/r/code for r in ['exchange','local','v2'] if (HERE/r/code/'report.json').exists())
            results[code]=v=verify(folder)
            old=BASE/'a-field/locked'/str(seed) if key=='A' else HERE/'runs'/code
            gallery[key]['examples'][seed]=dict(result=image(folder/'sample.png'),
                old=image(old/'sample.png') if old.exists() else None,
                metrics=[v[k] for k in ('ratio','spread','sag','opposing')])
    boundary={}
    for folder in sorted((HERE/'boundary').iterdir()):
        results[folder.name]=verify(folder)
        boundary[folder.name]=image(folder/'sample.png')
    if len(results)!=21:raise ValueError('Missing sample')
    save(HERE/'verified.json',results)
    html=(HERE/'review.in').read_text(encoding='utf8')
    (HERE/'review.html').write_text(html.replace('__DATA__',json.dumps([gallery,boundary])),encoding='utf8')
    print('samples',len(results),'faces',sum(v['faces'] for v in results.values()))
    for k,item in gallery.items():
        print(k,np.round(item['ref'],3),np.round(np.median([v['metrics'] for v in item['examples'].values()],0),3))

if __name__=='__main__':build()
