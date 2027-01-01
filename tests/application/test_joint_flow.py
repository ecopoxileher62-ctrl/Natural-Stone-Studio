from pathlib import Path
import json
import ezdxf
from nss_app.services import planar

def test_duplicate_before_bulge(tmp_path):
    doc=ezdxf.new()
    doc.units=4
    poly=doc.modelspace().add_lwpolyline([(0,0,0),(4200,0,0),(4200,2000,0),
        (4200,2000,.12),(0,2000,0),(0,0,0)],format="xyb")
    source=tmp_path/"重复顶点.dxf"
    doc.saveas(source)
    raw=planar.calculation_view(source.read_bytes())
    assert len(planar.inspect(raw))==1
    from io import BytesIO
    from ezdxf.recover import read
    check,_=read(BytesIO(raw))
    clean=next(iter(check.modelspace()))
    assert clean.closed and len(clean)==4 and clean[2][4]==.12
    assert planar.calculation_view(raw)==raw

def test_existing_layers_and_split_widths(tmp_path):
    base=Path(__file__).resolve().parents[2]/"development/records/G4-CODEX"
    cad=ezdxf.readfile(base/"G4-70-BLANK/bridge.dxf")
    for name in planar.LAYERS:
        layer=cad.layers.get(name) if name in cad.layers else cad.layers.add(name)
        layer.off()
        layer.freeze()
        layer.rgb=(255,0,0)
    for entity in cad.modelspace():
        entity.rgb=(255,0,0)
    source=tmp_path/"source.dxf"
    cad.saveas(source)
    data=json.loads((base/"G4-80-COMPOUND/fixture.json").read_bytes())
    data.pop("locked_stones",None)
    parts=data["joint_parts"]
    for mode,low,high in [("tight",0,0),("equal",5,5),("variable",2,9)]:
        new=planar.reapply_joints(data,dict(data["request"],joint_mode=mode,joint_mm=low,joint_max_mm=high))
        assert new["joint_parts"]==parts and new["seams"]==data["seams"]
        data=json.loads(json.dumps(new))
    target=tmp_path/"result.dxf"
    report=planar.export_plan(source.read_bytes(),[data],target)
    assert report["regions"][0]["coverage_error_mm2"]==0
    check=ezdxf.readfile(target)
    for name,color in planar.LAYERS.items():
        layer=check.layers.get(name)
        assert not layer.is_off() and not layer.is_frozen()
        assert layer.rgb is None and layer.color==color
    assert all(e.rgb is None for e in check.modelspace())
