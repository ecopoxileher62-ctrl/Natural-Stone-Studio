"""Exercise single-stone edits against actual G4 geometry."""
import json
from pathlib import Path
from unittest.mock import patch
import pytest
from ._bootstrap import REPO_ROOT
from nss_app.services import planar

ROOT = REPO_ROOT/"development/records/G4-CODEX"


def sample():
    return json.loads((ROOT/"G4-66-FIELD/field/C-1-1800-standard/1/layout.json").read_bytes())


@pytest.mark.parametrize("mode,index,amount",[("size",0,5.),("shape",2,2.),("bend",4,5.)])
def test_edit_native_plan(tmp_path,mode,index,amount):
    d = sample()
    f = d["faces"][index]
    result = planar.edit_stone(d,f["number"],mode,amount,f["center"])
    assert d==sample()
    assert result["faces"][index]["ring"]!=f["ring"]
    assert result["grade_distribution"]["passed"]
    assert not result["production_released"]
    assert result["deviations"]==d["deviations"]
    assert result["wall_spans"]==d["wall_spans"]
    assert result["seams"]!=d["seams"]
    for a,b in zip(d["faces"],result["faces"]):
        if a["number"] not in result["manual_edits"][-1]["affected"]:
            assert a==b
    raw = planar.calculation_view((ROOT/"G4-29-MATRIX/B43.dxf").read_bytes(),True)
    report = planar.export_plan(raw,[result],tmp_path/"plan.dxf")
    assert report["regions"][0]["closure_error_mm2"]==0
    assert report["faces"]==144 and report["seams"]==387


def test_locked_reject_and_retain():
    d = sample()
    d["locked_stones"]=[d["faces"][0]["number"]]
    planar.guard_locks([d],[2])
    with pytest.raises(ValueError,match="锁定"):
        planar.guard_locks([d],[1])
    with pytest.raises(ValueError,match="解锁"):
        planar.edit_stone(d,d["locked_stones"][0],"size",5.,[0,0])
    assert not d.get("manual_edits")


def test_dwg_adapter_isolated_and_missing(tmp_path):
    path = tmp_path/"项目.dwg"
    path.write_bytes(b"original")
    with patch("ezdxf.addons.odafc.is_installed",return_value=False):
        with pytest.raises(ValueError,match="ODA"):
            planar.drawing_source(path)
    def convert(src,dest,**kw):
        assert Path(src).parent!=tmp_path and Path(src).read_bytes()==path.read_bytes()
        assert kw["audit"] is False
        Path(dest).write_bytes(b"converted")
    with patch("ezdxf.addons.odafc.is_installed",return_value=True), patch("ezdxf.addons.odafc.convert",convert):
        assert planar.drawing_source(path)==(path.with_suffix(".dxf"),b"converted")
    assert path.read_bytes()==b"original"
    assert not path.with_suffix(".dxf").exists()
