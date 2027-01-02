"""P1 selected board edits. Exercise the actual isolated geometry worker."""
import json
from copy import deepcopy

import pytest

from ._bootstrap import REPO_ROOT
from nss_app.services import planar

BASE = REPO_ROOT / "development/records/G4-CODEX"


@pytest.fixture
def sample():
    layout = json.loads((BASE/"G4-66-FIELD/field/C-1-1800-standard/1/layout.json").read_bytes())
    cases = json.loads((BASE/"G4-77-EDIT/cases.json").read_bytes())
    layout["locked_stones"] = ["R1-M04"]
    return layout,cases


@pytest.mark.parametrize("mode",["node","group","cut"])
def test_preserved(sample,mode):
    data,cases = sample
    spec = cases[mode]
    before = deepcopy(data)
    result = planar.edit_stone(data,**spec)
    assert before == data
    assert result["locked_stones"] == before["locked_stones"]
    assert all(f in result["faces"] for f in before["faces"]
               if f["number"] not in spec["click"]["selected"])
    assert result["manual_edits"][-1]["gesture"] == spec["click"]
    assert result["grade_distribution"]["passed"]
    assert result["seams"] != before["seams"]


@pytest.mark.parametrize("mode",["node","cut"])
def test_missing_neighbour_rejected(sample,mode):
    data,cases = sample
    spec = cases[mode]
    spec["click"]["selected"] = [spec["number"]]
    with pytest.raises(ValueError,match="邻板|三岔"):
        planar.edit_stone(data,**spec)


def test_locked_member_rejected(sample):
    data,cases = sample
    spec = cases["group"]
    data["locked_stones"].append(spec["click"]["selected"][-1])
    with pytest.raises(ValueError,match="锁定"):
        planar.edit_stone(data,**spec)


def test_custom_curve_does_not_fall_back(sample):
    data,cases = sample
    spec = cases["cut"]
    spec["click"].update(bow_mm=-60.93,skew=.55)
    result = planar.edit_stone(data,**spec)
    from selection_geometry import cut_arc, cut_points
    face = next(f for f in data["faces"] if f["number"]==spec["number"])
    a,b = cut_points(face,spec["click"]["start"],spec["click"]["end"])
    expected = cut_arc(a,b,-60.93,.55)
    assert result["seams"][-1] in (expected,expected[::-1])
    spec["click"]["bow_mm"] = 1000
    with pytest.raises(ValueError):
        planar.edit_stone(data,**spec)


@pytest.mark.parametrize("label", ["rim","control","seams","merge3"])
def test_shape_selection(label):
    merge=label=="merge3"
    source="G4-66-FIELD/field/A-1-1800-standard/1/layout.json" if merge else "G4-70-BLANK/bridge-43.json"
    data=json.loads((BASE/source).read_bytes())
    spec=json.loads((BASE/"G4-78-SHAPE"/("merges.json" if merge else "cases.json")).read_bytes())[label]
    before=deepcopy(data)
    result=planar.edit_stone(data,**spec)
    assert data==before and result!=data
    selected=spec["click"]["selected"]
    assert all(face in result["faces"] for face in data["faces"] if face["number"] not in selected)
    assert result.get("locked_stones")==data.get("locked_stones")
    if merge:
        assert len(result["faces"])==len(data["faces"])-2
    else:
        assert data["joint_widths_mm"]==result["joint_widths_mm"]
        changed=sum(a!=b for a,b in zip(data["seams"],result["seams"],strict=True))
        assert changed>=2 if label=="seams" else changed==1


def test_piecewise_merge_and_curve_contact():
    from shapely import Polygon,union_all
    planar.engine_path()
    from paving_controls import joint_segments,audit_joints
    root=BASE/"G4-79-RIM"
    for name,case in [("variable.json","merges.json"),
                      ("../G4-30-CURVES/final/concave_hole/1/layout.json","curve-case.json")]:
        original=json.loads((root/name).read_bytes())
        spec=json.loads((root/case).read_bytes())
        if case=="merges.json":
            spec=spec["merge3"]
        after=planar.edit_stone(original,**spec)
        untouched=[f for f in original["faces"] if f["number"] not in spec["click"]["selected"]]
        assert all(f in after["faces"] for f in untouched)
        def domain(data):
            return union_all([Polygon(f["ring"]) for f in data["faces"]])
        assert domain(original).equals(domain(after))
        audit_joints(after)
        if case=="merges.json":
            pieces=next(group for group in joint_segments(after) if len(group)>1)
            assert len({width for _,width in pieces})==2
            for path,width in pieces:
                index=next(i for i,edge in enumerate(original["seams"]) if edge in (path,path[::-1]))
                assert width==original["joint_widths_mm"][index]
            next(iter(after["joint_parts"].values()))[0][0]+=1
            with pytest.raises(ValueError):
                audit_joints(after)


def test_cut_width_inheritance():
    data=json.loads((BASE/"G4-70-BLANK/bridge-43.json").read_bytes())
    for op in json.loads((BASE/"G4-78-SHAPE/cuts.json").read_bytes()):
        data=planar.edit_stone(data,**op)
        widths=dict(zip(data["joint_slots"],data["joint_widths_mm"],strict=True))
        assert all(len({widths[k] for k in run})==1 for run in data["joint_runs"])
    assert len(data["joint_runs"])==2


def test_compound_cut_roundtrip():
    root=BASE/"G4-80-COMPOUND"
    sample=json.loads((root/"fixture.json").read_bytes())
    op=json.loads((BASE/"G4-78-SHAPE/cuts.json").read_bytes())[0]
    split=planar.edit_stone(sample,**op)
    from paving_controls import joint_segments
    groups=list(joint_segments(split))
    before=list(joint_segments(sample))[227]
    assert [v for _,v in groups[227]]==[v for _,v in before]
    assert groups[-2][0][1]==before[-1][1]
    spec=json.loads((root/"join.json").read_bytes())
    restored=planar.edit_stone(split,**spec)
    for key in ("seams","joint_parts","joint_widths_mm","locked_stones"):
        assert restored[key]==sample[key]
    assert {f["number"]:f["ring"] for f in sample["faces"]}=={f["number"]:f["ring"] for f in restored["faces"]}
    protected=spec["click"]["selected"][-1]
    frozen=deepcopy(split)
    frozen["locked_stones"].append(protected)
    with pytest.raises(ValueError,match="锁定"):
        planar.edit_stone(frozen,**spec)
    spec["click"]["selected"].remove(protected)
    with pytest.raises(ValueError,match="补选"):
        planar.edit_stone(split,**spec)


def test_rim_drag_between_samples():
    data=json.loads((BASE/"G4-30-CURVES/final/concave_hole/1/layout.json").read_bytes())
    spec=json.loads((BASE/"G4-80-COMPOUND/curve-case.json").read_bytes())
    out=planar.edit_stone(data,**spec)
    q=spec["click"]["end"]
    assert all(q not in f["ring"] for f in data["faces"])
    assert sum(q in f["ring"] for f in out["faces"])==2
    assert out["wall_spans"]==data["wall_spans"]


def test_cut_stack_and_historical_recovery():
    base=json.loads((BASE/"G4-70-BLANK/bridge-43.json").read_bytes())
    cuts=json.loads((BASE/"G4-78-SHAPE/cuts.json").read_bytes())
    data=base
    for cut in cuts:
        data=planar.edit_stone(data,**cut)
    latest=data
    for _ in cuts:
        names=data["last_cut"]["changed"]
        data=planar.edit_stone(data,names[0],"rejoin",1,dict(selected=names))
    assert data["seams"]==base["seams"]
    assert "last_cut" not in data and "earlier_cuts" not in data
    names=[f["number"] for f in latest["faces"] if f not in base["faces"]]
    spec=dict(selected=names,snapshot=base,version="original")
    out=planar.edit_stone(latest,names[0],"history",1,spec)
    assert out["seams"]==base["seams"]
    assert out["locked_stones"]==latest["locked_stones"]
    assert "snapshot" not in out["manual_edits"][-1]["gesture"]
    with pytest.raises(ValueError,match="未选"):
        planar.edit_stone(latest,names[0],"history",1,dict(spec,selected=names[:-1]))
    locked=deepcopy(latest)
    locked["locked_stones"].append(names[-1])
    with pytest.raises(ValueError,match="锁定"):
        planar.edit_stone(locked,names[0],"history",1,spec)
