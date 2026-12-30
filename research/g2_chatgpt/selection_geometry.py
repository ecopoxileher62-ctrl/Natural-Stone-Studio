"""Shared, deterministic drag geometry for the canvas and isolated editor."""
from collections import defaultdict
from math import dist, isfinite
from shapely.geometry import LineString, Point, Polygon


def deviation_index(layout):
    ids = {f["number"]:f["id"] for f in layout["faces"]}
    bad = defaultdict(list)
    for item in layout.get("deviations",[]):
        bad[frozenset(item["owners"])].append(tuple(a+b for a,b in zip(item["start_mm"],layout["origin"])))
    return ids,bad


def vertices(layout, selected):
    arms = defaultdict(list)
    for i, line in enumerate(layout["seams"]):
        for pt in (line[0], line[-1]):
            arms[tuple(pt)].append(i)
    owners = defaultdict(set)
    for face in layout["faces"]:
        for pt in face["ring"]:
            if tuple(pt) in arms:
                owners[tuple(pt)].add(face["number"])
    # Deviation indices may refer to the original graph, so match the
    # two face ids and the recorded endpoint rather than indexing seams.
    ids,bad = deviation_index(layout)
    blocked = set()
    for i,line in enumerate(layout["seams"]):
        shared = owners[tuple(line[0])] & owners[tuple(line[-1])]
        pair = frozenset(ids[k] for k in shared)
        if any(min(dist(q,line[0]),dist(q,line[-1]))<1e-4 for q in bad.get(pair,())):
            blocked.add(i)
    allowed = set(selected) - set(layout.get("locked_stones", []))
    return {p: ids for p, ids in arms.items()
            if len(ids)==3 and len(owners[p])==3 and owners[p]<=allowed and blocked.isdisjoint(ids)}


def deform(layout, selected, mode, start, end):
    if mode in ("control","rim","seams"):
        return bend_lines(layout, selected, mode, start, end)
    nodes = vertices(layout, selected)
    if not nodes:
        raise ValueError("请先选中同一内部三岔点周围的全部三块未锁定板。")
    if mode=="node":
        if tuple(start) not in nodes:
            raise ValueError("只能拖动高亮的内部共享节点。")
        nodes = {tuple(start): nodes[tuple(start)]}
    delta = complex(*end)-complex(*start)
    if not isfinite(abs(delta)) or not delta:
        raise ValueError("请拖动节点后松开。")
    changed = {}
    for i in sorted({k for ids in nodes.values() for k in ids}):
        line = layout["seams"][i]
        a,b = complex(*line[0]),complex(*line[-1])
        x = a+delta if tuple(line[0]) in nodes else a
        y = b+delta if tuple(line[-1]) in nodes else b
        if a==b or x==y:
            raise ValueError("分缝不能缩为一点。")
        # Similarity preserves the registered bend instead of stretching one end.
        ratio = (y-x)/(b-a)
        path = [x]+[x+(complex(*q)-a)*ratio for q in line[1:-1]]+[y]
        changed[i] = [[p.real,p.imag] for p in path]
    return changed


def cut_points(face, start, end):
    ring = Polygon(face["ring"]).exterior
    def snap(q):
        return list(ring.interpolate(ring.project(Point(q))).coords[0])
    a,b = snap(start),snap(end)
    if dist(a,b)<1e-6:
        raise ValueError("请跨过板面拖出两个不同的切口。")
    return a,b


def cut_arc(a, b, bow, skew=0.):
    """Signed maximum offset in mm relative to the user's directed stroke."""
    if not isfinite(bow) or dist(a,b)<1e-6:
        raise ValueError("拆分弧线参数无效。")
    x,y = b[0]-a[0],b[1]-a[1]
    if skew not in (-.55,0.,.55):
        raise ValueError("弧顶位置无效。")
    def height(t):
        return 4*t*(1-t)*(1+skew*(2*t-1))
    depth = bow/(dist(a,b)*max(height(i/48) for i in range(1,48)))
    result = [a]
    for i in range(1,48):
        t=i/48
        k=height(t)*depth
        result.append([a[0]+t*x-k*y,a[1]+t*y+k*x])
    return result+[b]


def apply_drag(layout, partners, pinned, good, mode, click):
    selected=set(click["selected"])
    changes=deform(layout,selected,mode,click["start"],click["end"])
    if mode=="rim":
        handles_before=handles(layout,selected,mode)[tuple(click["start"])]
    mapping={}
    affected=set()
    for i,fresh in changes.items():
        original=layout["seams"][i]
        if len(partners[i])!=2 or not partners[i]<=selected:
            raise ValueError("调整涉及未选邻板。")
        if not good(original) or not good(fresh):
            raise ValueError("涉及原有分缝偏差或新弧线未过校核，请换节点或减小位移。")
        for a,b in zip(original,fresh,strict=True):
            if a!=b:
                key=tuple(a)
                sliding = mode=="rim" and key==tuple(click["start"])
                if (key in pinned and not sliding) or mapping.setdefault(key,b)!=b:
                    raise ValueError("不能移动边界、锁定板或产生分离节点。")
        layout["seams"][i]=fresh
        affected.update(partners[i])
    if mode=="rim":
        info=handles_before
        if len(info)==4:
            target=tuple(mapping[tuple(click["start"])])
            path,idx,_=project_contact(info[3],click["end"])
            a,b=path[idx:idx+2]
            if target not in (a,b):
                for face in layout["faces"]:
                    if face["number"] not in affected:
                        continue
                    ring=face["ring"]
                    for j,(u,v) in enumerate(zip(ring,ring[1:])):
                        if {tuple(u),tuple(v)}=={a,b}:
                            ring.insert(j+1,list(target))
                            break
                path=path[:idx+1]+[target]
            transfer_wall(layout,affected,mapping,path[:path.index(target)+1])
            return affected
    for f in layout["faces"]:
        if f["number"] in affected:
            f["ring"]=[mapping.get(tuple(q),q) for q in f["ring"]]
    return affected


def project_contact(paths,end):
    point=Point(end)
    def projections():
        for path in paths:
            for i,(a,b) in enumerate(zip(path,path[1:])):
                edge=LineString([a,b])
                q=edge.interpolate(edge.project(point)).coords[0]
                if dist(q,a)<1e-8:
                    q=a
                elif dist(q,b)<1e-8:
                    q=b
                yield path,i,q
    item=min(projections(),key=lambda record:dist(record[-1],end))
    if item[-1]==item[0][-1]:
        raise ValueError("收口不能跨越相邻节点或转角。")
    return item


def rim_path(walls, ends, start, first):
    # Stop before the next contact, sharp corner or non-manifold vertex.
    path=[start,first]
    while not ends[path[-1]] and len(walls[path[-1]])==2:
        a,b=path[-2:]
        c=next((p for p in walls[b] if p!=a),None)
        if c is None or c in path or not smooth(a,b,c):
            break
        path.append(c)
    return path


def smooth(a,b,c):
    return sum((y-x)*(z-y) for x,y,z in zip(a,b,c))>.96593*dist(a,b)*dist(b,c)


def transfer_wall(layout, affected, mapping, path):
    # One face gives the exact wall chain to the other. Do not flatten it.
    points=list(map(list,path))
    start=points[0]
    shortened=0
    for face in layout["faces"]:
        if face["number"] not in affected:
            continue
        ring=face["ring"][:-1]
        i=ring.index(start)
        ring=ring[i:]+ring[:i]
        reverse=ring[-1]==points[1]
        if reverse:
            ring=ring[:1]+ring[:0:-1]
        if ring[:len(points)]==points:
            ring=ring[len(points)-1:]
            shortened+=1
        elif tuple(ring[1]) in mapping:
            ring=points[-1:]+ring[1:]+points[:-1]
        else:
            ring=points[:0:-1]+ring
        if reverse:
            ring=ring[::-1]
        ring=[mapping.get(tuple(q),q) if q!=start else q for q in ring]
        face["ring"]=ring+ring[:1]
    if shortened!=1:
        raise ValueError("边界归属冲突，请缩短移动距离。")


def handles(layout, selected, mode):
    """Return editable handles in world coordinates, never CAD corners."""
    selected=set(selected)-set(layout.get("locked_stones",()))
    owners=defaultdict(set)
    for face in layout["faces"]:
        for a,b in zip(face["ring"],face["ring"][1:]):
            owners[tuple(sorted((tuple(a),tuple(b))))].add(face["number"])
    walls=defaultdict(list)
    for (a,b),pair in owners.items():
        if len(pair)==1:
            walls[a].append(b)
            walls[b].append(a)
    ids,bad=deviation_index(layout)
    ends=defaultdict(int)
    for line in layout["seams"]:
        for p in (line[0],line[-1]):
            ends[tuple(p)]+=1
    result={}
    for i,line in enumerate(layout["seams"]):
        if len(line)<3:
            continue
        pair=owners[tuple(sorted(map(tuple,line[:2])))]
        if len(pair)!=2 or not pair<=selected:
            continue
        key=frozenset(ids[n] for n in pair)
        if any(min(dist(q,line[0]),dist(q,line[-1]))<1e-4 for q in bad.get(key,())):
            continue
        if mode=="rim":
            for pt in (tuple(line[0]),tuple(line[-1])):
                if ends[pt]!=1 or len(walls[pt])!=2:
                    continue
                a,b=walls[pt]
                if smooth(a,pt,b):
                    paths=[rim_path(walls,ends,pt,v) for v in (a,b)]
                    if any(len(chain)>2 for chain in paths):
                        result[pt]=(i,a,b,paths)
                    elif LineString([a,b]).distance(Point(pt))<1e-9:
                        result[pt]=(i,a,b)
        else:
            samples=(.25,.5,.75) if mode=="control" else (.5,)
            for t in samples:
                j=max(1,min(len(line)-2,round((len(line)-1)*t)))
                result[tuple(line[j])]=(i,j)
    return result


def bend_lines(layout, selected, mode, start, end):
    choices=handles(layout,selected,mode)
    key=tuple(start)
    if key not in choices or not dist(start,end):
        raise ValueError("请从高亮控制点拖动。")
    changed={}
    delta=complex(*end)-complex(*start)
    if not isfinite(abs(delta)):
        raise ValueError("控制点无效。")
    for pt,info in choices.items():
        if mode!="seams" and pt!=key:
            continue
        i=info[0]
        line=layout["seams"][i]
        if mode=="rim":
            if len(info)==4:
                target=list(project_contact(info[3],end)[-1])
            else:
                wall=LineString(info[1:])
                t=wall.project(Point(end),normalized=True)
                if not 0<t<1:
                    raise ValueError("收口不能跨越边界转角或相邻节点。")
                target=list(wall.interpolate(t,normalized=True).coords[0])
            if dist(target,start)<1e-7:
                raise ValueError("请沿原边界移动收口。")
            seq=line if tuple(line[0])==key else line[::-1]
            anchor=complex(*seq[-1])
            ratio=(complex(*target)-anchor)/(complex(*start)-anchor)
            pts=[anchor+(complex(*q)-anchor)*ratio for q in seq[1:-1]]
            new=[target]+[[z.real,z.imag] for z in pts]+[seq[-1]]
            changed[i]=new if seq is line else new[::-1]
            continue
        arc=[0.]
        for a,b in zip(line,line[1:]):
            arc.append(arc[-1]+dist(a,b))
        pivot=arc[info[1]]
        new=[]
        for q,t in zip(line,arc):
            u=t/pivot if t<=pivot else (arc[-1]-t)/(arc[-1]-pivot)
            z=complex(*q)+delta*(u*u*(3-2*u))
            new.append([z.real,z.imag])
        changed[i]=new
    return changed
