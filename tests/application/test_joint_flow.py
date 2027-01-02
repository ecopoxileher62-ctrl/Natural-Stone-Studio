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

def test_export_format_guard(tmp_path):
    import pytest
    assert planar.dxf_destination(tmp_path/"plan")==tmp_path/"plan.dxf"
    assert planar.dxf_destination(tmp_path/"plan.DXF")==tmp_path/"plan.DXF"
    for name in ["plan.DWG","a.nssproj","plan.dxf.zip","plan."]:
        target=tmp_path/name
        if name.endswith("."):
            with pytest.raises(ValueError):
                planar.dxf_destination(target)
            continue
        target.write_bytes(b"keep")
        with pytest.raises(ValueError, match="DXF"):
            planar.export_plan(b"",[],target)
        assert target.read_bytes()==b"keep"


def test_legacy_arc_with_repeat(tmp_path):
    from io import BytesIO
    from ezdxf.recover import read
    doc=ezdxf.new(units=4)
    poly=doc.modelspace().add_polyline2d([(0,0),(4000,0),(4000,2500),(4000,2500),(0,2500),(0,0)])
    poly.vertices[3].dxf.bulge=.12
    source=tmp_path/"legacy.dxf"
    doc.saveas(source)
    original=source.read_bytes()
    raw=planar.calculation_view(original)
    result,audit=read(BytesIO(raw))
    assert not audit.has_errors and not audit.has_fixes
    clean=next(iter(result.modelspace()))
    assert clean.is_closed and len(clean.vertices)==4 and clean.vertices[2].dxf.bulge==.12
    assert len(planar.inspect(raw))==1
    assert original==source.read_bytes() and planar.calculation_view(raw)==raw
