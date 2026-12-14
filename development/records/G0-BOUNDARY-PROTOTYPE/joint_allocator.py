"""Second and final bounded experiment: score both faces of every seam.

This allocates existing A shoulder profiles, their reflections and straight
seams. It changes actual shared coordinates, never edge labels or counters.
"""
from time import monotonic
import numpy as np
from shapely.geometry import LineString
from shapely.ops import polygonize_full
from field_balance import bend
from ring_edges import count
from natural_stone_studio.core.grading import GradeClassifier


def allocate(lines, faces, domain, style, unit, seed, deadline):
    grader = GradeClassifier()
    rng = np.random.default_rng(np.random.SeedSequence([seed,2026]))
    owners, links, variants = {}, [[] for _ in faces], {}
    for j,line in enumerate(lines):
        midpoint = line.interpolate(.5,normalized=True)
        sides = [i for i,p in enumerate(faces) if p.boundary.distance(midpoint)<2e-5]
        if len(sides) not in (1,2):
            raise ValueError('Scaffold ownership mismatch')
        owners[j] = sides
        for i in sides:
            links[i].append(j)
        if len(sides)==1:
            continue
        a,b = np.asarray(line.coords)[[0,-1]]
        curve = bend(a,b,style,rng,unit)
        direction = (b-a)/np.linalg.norm(b-a)
        mirror = a+2*np.outer((curve-a)@direction,direction)-(curve-a)
        mirror[[0,-1]] = [a,b]
        variants[j] = [LineString(curve),LineString(mirror),line]
    def score(i):
        polygons,cuts,dangles,invalid = polygonize_full([lines[j] for j in links[i]])
        if len(polygons.geoms)!=1 or cuts.length+dangles.length+invalid.length>1e-5:
            return 1e8
        p = polygons.geoms[0]
        if not p.is_valid or p.interiors:
            return 1e8
        counts = [count(p),grader.classify(str(i),p).measure.effective_edge_count]
        return sum(max(0,5-c,c-8)**2 for c in counts)
    scores = [score(i) for i in range(len(faces))]
    initial = sum(scores)
    # Fixed order and exactly two sweeps. No seed search or extra retries.
    order = sorted(variants,key=lambda j:-lines[j].length)
    choices = {j:2 for j in variants}
    for sequence in (order,order[::-1]):
        for j in sequence:
            if monotonic()>deadline:
                raise TimeoutError('Joint allocation budget')
            old = lines[j]
            candidates = []
            for k,line in enumerate(variants[j]):
                lines[j] = line
                current = [score(i) for i in owners[j]]
                candidates.append((sum(current)+(0 if k<2 else .15),k,current))
            _,k,current = min(candidates,key=lambda x:(x[0],x[1]))
            lines[j] = variants[j][k]
            choices[j] = k
            for i,value in zip(owners[j],current):
                scores[i] = value
    return lines,dict(initial_count_penalty=initial,final_count_penalty=sum(scores),
                      curved=sum(k<2 for k in choices.values()),
                      straight=sum(k==2 for k in choices.values()),sweeps=2)
