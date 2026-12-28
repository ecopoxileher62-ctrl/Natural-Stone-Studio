"""Independent post-save check. No application export or readback helpers."""
from pathlib import Path
import ezdxf,json
from ezdxf.path import make_path
from shapely.geometry import LineString,Polygon,Point
from shapely.ops import polygonize_full,unary_union
from nss_app.services.project_store import open_project
root=Path(__file__).resolve().parent
for project_name,version,filename,folder,source_name in [
    ("ningbo",1,"generated","G4-44-FIELD","宁波碎拼"),
    ("ningbo",2,"variable","G4-44-FIELD","宁波碎拼"),
    ("ningbo",3,"restored","G4-44-FIELD","宁波碎拼"),
    ("nanjing",1,"nj-local","G4-48-NJ","南京大区碎拼")]:
    print(project_name,filename)
    project,assets,warnings=open_project(root/(project_name+".nssproj"))
    assert not warnings
    layouts=json.loads(assets[project.workspace["versions"][version]])
    doc=ezdxf.readfile(root/(filename+".dxf"))
    source=ezdxf.readfile(root.parent/folder/(source_name+".dxf"))
    assert doc.units==4
    m=list(doc.modelspace())
    layers={"0A-景观主线":4,"OF-填充":251,"0F-铺装编号":7}
    assert all(doc.layers.get(k).color==v for k,v in layers.items())
    boundaries,seams,labels=([e for e in m if e.dxf.layer==k] for k in layers)
    for entity in boundaries:
        original=source.entitydb[entity.dxf.handle]
        assert entity.dxftype()==original.dxftype()
        if entity.dxftype()=="LWPOLYLINE":
            # Compare the actual XY, widths and bulges, excluding a redundant
            # zero-length closing vertex on the source polyline.
            vertices=list(map(tuple,original.get_points()))
            assert entity.closed
            if vertices[-1][:2]==vertices[0][:2]:
                print("repeated terminal vertex",entity.dxf.handle)
                vertices.pop()
            else:
                assert original.closed
            assert vertices==list(map(tuple,entity.get_points()))
        else:
            assert list(make_path(entity).flattening(.01))==list(make_path(original).flattening(.01))
    assert len(boundaries)+len(seams)+len(labels)==len(m)
    by_number={e.dxf.text:Point(e.dxf.align_point.xy) for e in labels}
    assert len(by_number)==len(labels)
    offset=0
    for i,item in enumerate(layouts,1):
        assert i==item["request"]["region"]
        stones={f["number"]:Polygon(f["ring"]) for f in item["faces"]}
        domain=unary_union(list(stones.values()))
        lines=[domain.boundary]
        for width in item.get("joint_widths_mm",[0]*len(item["seams"])):
            entity=seams[offset]
            assert entity.dxftype()=="LWPOLYLINE" and not entity.closed and not entity.has_arc
            assert entity.dxf.get("const_width",0)==width
            lines.append(LineString(entity.get_points("xy")))
            offset+=1
        network=unary_union(lines)
        polygons,*errors=polygonize_full(network)
        assert all(e.is_empty for e in errors)
        cells=[g for g in polygons.geoms if domain.contains(g.representative_point())]
        assert len(cells)==len(stones)
        for number,stone in stones.items():
            anchor=by_number.pop(number)
            cell,=[g for g in cells if g.contains(anchor)]
            assert cell.symmetric_difference(stone).area<=1e-5
        diff=domain.symmetric_difference(unary_union(cells)).area
        assert diff<=1e-5
        print(i,len(cells),len(lines)-1,len(domain.interiors),diff)
    assert len(layouts)==(25 if project_name=="nanjing" else 1) and offset==len(seams) and not by_number
    print("verified",len(boundaries),len(seams),len(labels))
