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
