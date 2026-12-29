"""Check lock constraints and DXF closure without rerunning the full worker."""
import json
import pytest
from ._bootstrap import REPO_ROOT
from nss_app.services import planar

ROOT = REPO_ROOT/"development/records/G4-CODEX/G4-70-BLANK"


def read(name):
    return json.loads((ROOT/name).read_bytes())


def test_blank_independent_domains(monkeypatch):
    monkeypatch.syspath_prepend(str(planar.engine_path()))
    from blank_partition import domains, frame
    a, b = read("bridge-43.json"), read("ui-44.json")
    assert a["seams"] != b["seams"]
    first, pins, parts = domains(a)
    other, locks, new = domains(b)
    assert pins == locks and len(parts) == len(new) == 2
    assert frame(a,pins) == frame(b,locks)
    assert first.equals(other) and len(first.interiors)==2
    assert all(x.equals(y) for x,y in zip(parts,new))
    b["blank_domain"]["holes"].pop()
    with pytest.raises(ValueError):
        domains(b)


def test_blank_all_locked_rejects():
    v = read("bridge-43.json")
    v["locked_stones"] = [f["number"] for f in v["faces"]]
    before = json.dumps(v)
    with pytest.raises(ValueError,match="全部锁定"):
        planar.edit_stone(v,v["locked_stones"][0],"blank",1,None)
    assert json.dumps(v)==before


def test_blank_variable_readback(tmp_path):
    initial, v = read("bridge-43.json"), read("ui-44.json")
    assert initial["faces"][0]==v["faces"][0]
    assert len(set(v["joint_widths_mm"]))>1
    raw=planar.calculation_view((ROOT/"bridge.dxf").read_bytes(),True)
    report=planar.export_plan(raw,[v],tmp_path/"out.dxf")
    region=report["regions"][0]
    assert region["holes"]==2
    assert region["coverage_error_mm2"]==region["closure_error_mm2"]==0
