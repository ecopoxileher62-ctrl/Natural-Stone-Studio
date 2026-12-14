"""Aggregate original seam and adjacency statistics. No pixel coordinates exported."""
from pathlib import Path
from hashlib import sha256
import json
import numpy as np
from PIL import Image
from scipy import ndimage
from collections import defaultdict

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BASE=HERE.parent/'AB-VISUAL-RESTORE'
def source(key):
    path,=(ROOT/'references/originals'/key).glob('*.webp')
    digest=sha256(path.read_bytes()).hexdigest()
    register=(ROOT/'references/ABCDE-ORIGINAL-IMAGE-REGISTER.md').read_text(encoding='utf8')
    if not any(line.startswith('| '+key+' |') and digest in line for line in register.splitlines()):
        raise ValueError('Original identity mismatch')
    return path,digest

def fit(key):
    path,digest=source(key)
    if key=='A':
        result=json.loads((BASE/'a-field/style.json').read_bytes())
        if digest!=result['sha256']: raise ValueError('A mismatch')
        return result
    gray=np.asarray(Image.open(path).convert('L'))
    labels,n=ndimage.label(gray>140)
    areas=np.bincount(labels.ravel())
    labels[areas[labels]<gray.size*.0005]=0
    closest=ndimage.distance_transform_edt(labels==0,return_indices=True,return_distances=False)
    ids=labels[tuple(closest)]
    border=set(np.r_[ids[0],ids[-1],ids[:,0],ids[:,-1]])
    area=np.bincount(ids.ravel())
    full=sorted(set(np.flatnonzero(area))-border)
    interior=area[full]
    samples=defaultdict(list)
    for axis in (0,1):
        yy,xx=np.where(np.diff(ids,axis=axis)!=0)
        for y,x in zip(yy.tolist(),xx.tolist()):
            a,b=sorted((int(ids[y,x]),int(ids[y+1-axis,x+axis])))
            if a not in border and b not in border:
                samples[a,b].append((x+.5*axis,y+.5*(1-axis)))
    angles=[]; profiles=[]; pairs=[]
    for pair,points in samples.items():
        if len(points)<20:continue
        pts=np.asarray(points)
        axis=np.linalg.eigh(np.cov(pts.T))[1][:,-1]
        u=pts@axis
        start=pts[u.argmin()]
        v=pts[u.argmax()]-start
        length=np.linalg.norm(v)
        if length<28:continue
        angles.append(np.arctan2(abs(v[1]),abs(v[0])))
        pairs.append(pair)
        if length<48:continue
        t=(pts-start)@v/length**2
        h=(pts-start)@np.array([-v[1],v[0]])/length**2
        bins=[h[abs(t-x)<.0625] for x in np.arange(1,8)/8]
        if min(map(len,bins))==0:continue
        profile=np.array([np.median(b) for b in bins])
        if max(abs(profile))<.24:profiles.extend([profile,profile[::-1]])
    if len(full)<5 or len(profiles)<10:raise ValueError((key,len(full),len(profiles)))
    p=np.array(profiles)
    q=np.linspace(0,1,21)
    return dict(sha256=digest,complete=len(full),contact_pairs=len(pairs),chord_samples=len(p)//2,
        median_adjacent_ratio=float(np.median([max(area[a],area[b])/min(area[a],area[b]) for a,b in pairs])),
        small_pair_fraction=float(np.mean([max(area[a],area[b])<=np.quantile(interior,.2) for a,b in pairs])),
        area_quantiles=np.quantile(interior/interior.mean(),q).tolist(),
        direction_quantiles=np.quantile(angles,q).tolist(),sag_quantiles=np.quantile(abs(p).max(1),q).tolist(),
        both_sides=float(np.mean((p.min(1)<-.01)&(p.max(1)>.01))),second_moment=(p.T@p/len(p)).tolist())

if __name__=='__main__':
    data={k:fit(k) for k in 'ABCDE'}
    for k,p in data.items():
        print(k,p['complete'],p['chord_samples'],np.round([p['both_sides'],p['median_adjacent_ratio'],p['sag_quantiles'][10],*p['area_quantiles'][::5]],3))
    with (HERE/'profiles.json').open('x') as f:json.dump(data,f,indent=2,allow_nan=False)
