"""Replay real blank-layout results without running the generation worker."""
from copy import deepcopy
import json
import pytest
from ._bootstrap import REPO_ROOT
from nss_app.services import planar

BASE=REPO_ROOT/"development/records/G4-CODEX"
ROOT=BASE/"G4-71-REPACK"


def read(path):
    return json.loads(path.read_bytes())


def test_repack_changes_adjacency(monkeypatch):
    monkeypatch.syspath_prepend(str(planar.engine_path()))
    from blank_partition import graph_signature
    before=read(BASE/"G4-70-BLANK/bridge-43.json")
    for seed in (44,45):
        after=read(ROOT/f"ui-{seed}.json")
        assert before["faces"][0]==after["faces"][0]
        assert graph_signature(before)!=graph_signature(after)
        shuffled=deepcopy(after)
        for i,f in enumerate(reversed(shuffled["faces"])):
            f["id"]=i
        assert graph_signature(shuffled)==graph_signature(after)
        before=after


@pytest.mark.parametrize("name,original,indices,cad",[
    ("R1-Mw04","G4-30-CURVES/regression/single_region_with_hole/1/layout.json",[3],
        REPO_ROOT/"application/fixtures/single_region_with_hole.dxf"),
    ("C","G4-66-FIELD/field/C-1-1800-standard/1/layout.json",[3,95],BASE/"G4-29-MATRIX/B43.dxf"),
])
def test_constraints_and_dxf(name,original,indices,cad,tmp_path):
    old=read(BASE/original)
    new=read(ROOT/f"engine-{name}/output.json")
    assert new["grade_distribution"]["passed"]
    for i in indices:
        assert old["faces"][i] in new["faces"]
    raw=planar.calculation_view(cad.read_bytes(),True)
    report=planar.export_plan(raw,[new],tmp_path/"out.dxf")
    region=report["regions"][0]
    assert region["closure_error_mm2"]==0
    assert region["coverage_error_mm2"]<=1e-5
    assert region["holes"]==int(name!="C")
