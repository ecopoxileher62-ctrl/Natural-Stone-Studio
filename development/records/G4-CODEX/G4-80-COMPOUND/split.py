from setup_case import *
from shapely.geometry import LineString
for f in owners(edge)[::-1]:
    print(f["number"])
    for t in (23,21,18):
        start=edge[t]
        end=[10470,9460] if f["number"].endswith("125") else [10900,8470]
        names=[v["number"] for v in owners(edge)]
        from selection_geometry import cut_points
        from shapely.geometry import Point
        contact=cut_points(f,start,end)[1]
        for l in data["seams"]:
            if LineString(l).distance(Point(contact))<1e-6:
                names+= [v["number"] for v in owners(l) if v["number"] not in names]
        spec=dict(number=f["number"],mode="cut",amount=1,click=dict(selected=names,start=start,end=end))
        try:out=edit(data,**spec)
        except ValueError as error:
            print(t,error)
            continue
        print(spec,out["joint_parts"])
        (root/"split-case.json").write_text(json.dumps(spec))
        kids=sorted({v["number"] for v in out["faces"]}-{v["number"] for v in data["faces"]})
        if len(kids)==1:kids.append(f["number"])
        try:merged=edit(out,kids[0],"combine",1,dict(selected=kids,start=[0,0],end=[1,1]))
        except ValueError as error:
            print("merge",error)
            continue
        print("merge OK",kids)
        exit()
