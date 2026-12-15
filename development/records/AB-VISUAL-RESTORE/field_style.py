"""Fit aggregate style statistics. No reference coordinates enter the generator."""
from pathlib import Path
from hashlib import sha256
from collections import defaultdict
import json

import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt

HERE=Path(__file__).resolve().parent
OUT=HERE/'a-field'
REF=HERE.parents[2]/'references/originals/A/REF-A-original.webp'


def fit():
    prior=json.loads((HERE.parent/'G0-REF-PROBE/diagnostics/A-regions.json').read_bytes())
    raw=REF.read_bytes()
    assert sha256(raw).hexdigest()==prior['image_sha256']
    grey=cv2.imdecode(np.frombuffer(raw,np.uint8),0)
    _,mask=cv2.threshold(grey,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
    n,label,stats,_=cv2.connectedComponentsWithStats(mask)
    assert n-1==prior['closed_contours']
    nearest=distance_transform_edt(label==0,return_distances=False,return_indices=True)
    ids=label[tuple(nearest)]
    border=set(np.r_[ids[0],ids[-1],ids[:,0],ids[:,-1]])
    complete=sorted(set(range(1,n))-border)
    area=np.bincount(ids.ravel())
    interior=area[complete]
    # Pixel transitions vote on local seam chords. Store only population
    # moments of their normalized offsets. Discard every individual curve.
    samples=defaultdict(list)
    for axis in (0,1):
        yy,xx=np.where(np.diff(ids,axis=axis)!=0)
        for y,x in zip(yy.tolist(),xx.tolist()):
            key=tuple(sorted((int(ids[y,x]),int(ids[y+1-axis,x+axis]))))
            samples[key].append((x+.5*axis,y+.5*(1-axis)))
    supported={tuple(p['labels']) for p in prior['proximity_pairs']}
    angles=[]
    profiles=[]
    ratios=[]
    adjacent=[]
    for (a,b),data in samples.items():
        if (a,b) not in supported or len(data)<20:continue
        pts=np.array(data)
        axis=np.linalg.eigh(np.cov(pts.T))[1][:,-1]
        t=pts@axis
        start,end=pts[t.argmin()],pts[t.argmax()]
        vec=end-start
        length=np.linalg.norm(vec)
        if length<28:continue
        angles.append(float(np.arctan2(abs(vec[1]),abs(vec[0]))))
        if a not in border and b not in border:
            ratios.append(max(area[a],area[b])/min(area[a],area[b]))
            adjacent.append((a,b))
        if length<48:continue
        along=(pts-start)@vec/length**2
        side=(pts-start)@np.array([-vec[1],vec[0]])/length**2
        profile=[np.median(side[np.abs(along-u)<.0625]) for u in np.arange(1,8)/8]
        if np.isfinite(profile).all() and np.max(np.abs(profile))<.24:
            profiles.extend([profile,profile[::-1]])
    profiles=np.asarray(profiles)
    q=np.linspace(0,1,21)
    cutoff=np.quantile(interior,.2)
    small=sum(max(area[a],area[b])<=cutoff for a,b in adjacent)
    result=dict(sha256=prior['image_sha256'],components=n-1,complete=len(complete),
                contact_pairs=len(adjacent),small_pair_fraction=small/len(adjacent),
                median_adjacent_ratio=float(np.median(ratios)),
                area_quantiles=np.quantile(interior/interior.mean(),q).tolist(),
                direction_quantiles=np.quantile(angles,q).tolist(),
                sag_quantiles=np.quantile(np.max(np.abs(profiles),axis=1),q).tolist(),
                both_sides=float(np.mean((profiles.min(1)<-.01) & (profiles.max(1)>.01))),
                chord_samples=len(profiles)//2,second_moment=(profiles.T@profiles/len(profiles)).tolist())
    return result


if __name__=='__main__':
    result=fit()
    OUT.mkdir(exist_ok=True)
    (OUT/'style.json').write_text(json.dumps(result,indent=2)+'\n')
    for k,v in result.items():
        if k!='second_moment':print(k, [round(x,3) for x in v[::4]] if isinstance(v,list) else v)
