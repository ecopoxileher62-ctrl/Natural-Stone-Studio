"""Keep the A layout and normalized seam shapes while bounding stock and S contacts."""
from collections import Counter,defaultdict
from copy import deepcopy
from math import radians,cos,sin
from time import monotonic
import numpy as np
from shapely.geometry import LineString
from shapely.ops import polygonize_full
from field_sample import GRADER,exact_stock_fit
from ring_edges import count
from natural_stone_studio.core.grading import Grade,GradeDistributionOptimizer

# Historical pressure test only. Not a vendor specification.
FIXTURE=(1170.,570.)
MAX_SHIFT=42.
MAX_STRETCH=.23


def stone(lines):
    polys,c,d,u=polygonize_full(lines)
    if len(polys.geoms)!=1 or not (c.is_empty and d.is_empty and u.is_empty):
        raise ValueError('Open or intersecting stone')
    p=polys.geoms[0]
    if not p.is_valid or p.interiors:raise ValueError('Invalid face')
    coords=np.array(p.exterior.coords)[:-1]
    grade=GRADER.classify('sample',p)
    m=grade.measure
    net=exact_stock_fit(coords.tolist(),*FIXTURE,tolerance=0)
    t=np.roll(coords,-1,axis=0)-coords
    t=t/np.linalg.norm(t,axis=1)[:,None]
    worst=float(np.max(-np.sum(t*np.roll(t,1,axis=0),axis=1)))
    return dict(face=p,small=grade.grade==Grade.S,grade=grade.grade,measure=m,stock=net,
                hard=not(grade.valid and 5<=m.effective_edge_count<=8 and 5<=count(p)<=8),
                sharp=worst)


class Layout:
    def __init__(self,data):
        self.base=data
        self.edges=data['edges']
        self.links=defaultdict(list)
        self.neighbors=defaultdict(set)
        self.contacts=[]
        nodes={}
        self.local=[]
        self.lines=[]
        for j,e in enumerate(self.edges):
            for k in e['owners']:self.links[k].append(j)
            if len(e['owners'])==2:
                a,b=e['owners']
                self.contacts.append((a,b))
                self.neighbors[a].add(b)
                self.neighbors[b].add(a)
            xy=np.array(e['points'])
            self.lines.append(LineString(xy))
            for k,q in zip(e['nodes'],xy[[0,-1]]):
                if k in nodes:assert np.array_equal(nodes[k],q)
                nodes[k]=q
            z=xy[:,0]+1j*xy[:,1]
            self.local.append((z-z[0])/(z[-1]-z[0]))
        self.origin=np.array([nodes[i] for i in range(len(nodes))])
        self.current=self.origin.copy()
        self.fixed=(self.origin==0)|(self.origin==[data['width'],data['height']])
        self.states=[stone([self.lines[j] for j in self.links[i]]) for i in range(data['stones'])]
        self.total=data['width']*data['height']

    def metrics(self):
        faces={str(i+1):s['face'] for i,s in enumerate(self.states)}
        _,r=GradeDistributionOptimizer(GRADER.config).evaluate(
            faces,[(str(i+1),str(j+1)) for i,j in self.contacts])
        return dict(area={g.value:float(v) for g,v in r.area_ratio_by_grade.items()},
                    small_pairs=len(r.small_cluster_pairs),cluster_ids=list(r.small_cluster_violations),
                    warnings=list(r.warnings),blocked=[i+1 for i,s in enumerate(self.states) if not s['stock'].fits],
                    hard=[i+1 for i,s in enumerate(self.states) if s['hard']])

    def quality(self,states):
        sm={i for i,s in enumerate(states) if s['small']}
        area=sum(states[i]['face'].area for i in sm)/self.total
        clusters=sum(len(self.neighbors[i]&sm)>GRADER.config.max_small_neighbor_fraction*len(self.neighbors[i]) for i in sm)
        links=sum(a in sm and b in sm for a,b in self.contacts)
        return (sum(s['hard'] for s in states),sum(not s['stock'].fits for s in states),
                clusters,round(max(0.,.10-area,area-.20),7),links,round(abs(area-.15),7))

    def propose(self,i,stock,mode):
        s=self.states[i]
        m=s['measure']
        ids=sorted({k for j in self.links[i] for k in self.edges[j]['nodes']})
        pos=self.current[ids]
        if stock:
            fit=s['stock']
            t=radians(fit.best_rotation_degrees)
            axis=np.array([-sin(t),cos(t)])
            amount=-fit.best_violation-2.
        else:
            axis=np.array([cos(m.orientation_rad),sin(m.orientation_rad)])
            amount=502.-m.major_length_mm
        span=pos@axis
        center=(span.min()+span.max())/2
        vector=span-center
        if mode==1:vector=np.sign(vector)*np.minimum(abs(vector)*1.8,np.ptp(span)/2)
        motion=vector[:,None]*axis
        motion[self.fixed[ids]]=0
        projected=motion@axis
        denom=projected[span.argmax()]-projected[span.argmin()]
        if denom<1:return None
        result=self.current.copy()
        result[ids]=pos+motion*amount/denom
        return np.round(result,5)

    def evaluate(self,next_xy):
        if next_xy is None:return 'fixed'
        delta=np.linalg.norm(next_xy-self.origin,axis=1)
        if delta.max()>MAX_SHIFT:return 'movement'
        if (next_xy<0).any() or (next_xy>[self.base['width'],self.base['height']]).any():return 'outside'
        changed=set(np.flatnonzero((next_xy!=self.current).any(axis=1)))
        new=self.lines.copy()
        touched=set()
        for j,e in enumerate(self.edges):
            a,b=e['nodes']
            if a not in changed and b not in changed:continue
            p,q=complex(*next_xy[a]),complex(*next_xy[b])
            orig=complex(*(self.origin[b]-self.origin[a]))
            scale=(q-p)/orig
            if abs(scale-1)>MAX_STRETCH:return 'seam distortion'
            z=p+self.local[j]*(q-p)
            new[j]=LineString(np.round(np.stack([z.real,z.imag],axis=1),5))
            touched.update(e['owners'])
        states=self.states.copy()
        for i in sorted(touched):
            try:s=stone([new[j] for j in self.links[i]])
            except ValueError:return 'geometry'
            prev=self.states[i]
            if s['hard'] and not prev['hard']:return 'hard gate'
            if not s['stock'].fits and prev['stock'].fits:return 'blank'
            if s['sharp']>max(.48,prev['sharp']+1e-6):return 'corner'
            if abs(s['face'].area/self.base['target_mm2'][i]-1)>1.0:return 'area'
            states[i]=s
        if self.quality(states)>=self.quality(self.states):return 'no benefit'
        return states,new

    def refine(self,started,extend=True):
        before=self.metrics()
        moves=[]
        rejected=Counter()
        # Bounded greedy cover of actual S contacts. All incident stones
        # are rechecked together before any displacement is committed.
        for stock in (True,False):
            remaining=set(range(len(self.states)))
            while remaining:
                if monotonic()-started>83:raise TimeoutError('field budget')
                sm={i for i,s in enumerate(self.states) if s['small']}
                if stock:
                    eligible=[i for i in remaining if not self.states[i]['stock'].fits]
                else:
                    if self.quality(self.states)[2:5]==(0,0.,0):break
                    eligible=[i for i in remaining&sm if self.states[i]['measure'].major_length_mm>=418]
                if not eligible:break
                i=max(eligible,key=lambda k:(len(self.neighbors[k]&sm)*20+
                            self.states[k]['measure'].major_length_mm,-k))
                remaining.remove(i)
                for mode in range(2):
                    xy=self.propose(i,stock,mode)
                    trial=self.evaluate(xy)
                    if isinstance(trial,str):
                        rejected[trial]+=1
                        continue
                    self.states,self.lines=trial
                    self.current=xy
                    moves.append(dict(stone=i+1,purpose='stock' if stock else 'grade',mode=mode))
                    break
        if extend:
            from field_coupled import coupled
            sm={i for i,s in enumerate(self.states) if s['small']}
            candidates=sorted(sm,key=lambda i:(-len(self.neighbors[i]&sm),-self.states[i]['measure'].major_length_mm,i))
            for i in candidates:
                if monotonic()-started>83:raise TimeoutError('coupled budget')
                if self.quality(self.states)[2:5]==(0,0.,0):break
                if not self.states[i]['small'] or self.states[i]['measure'].major_length_mm<418:continue
                xy=coupled(self,i)
                trial=self.evaluate(xy)
                if isinstance(trial,str):
                    rejected['coupled '+trial]+=1
                    continue
                self.states,self.lines=trial
                self.current=xy
                moves.append(dict(stone=i+1,purpose='grade',mode='coupled'))
        output=deepcopy(self.base)
        for e,line in zip(output['edges'],self.lines):e['points']=[list(p) for p in line.coords]
        after=self.metrics()
        log=dict(before=before,after=after,moves=moves,rejected=dict(rejected),
                 max_shift_mm=float(np.linalg.norm(self.current-self.origin,axis=1).max()))
        return output,log
