from copy import deepcopy
import pytest
from ._bootstrap import REPO_ROOT
from nss_app.services import planar


def region(i,locked=False):
    return dict(request=dict(region=i),faces=[dict(number=str(i),shape="old")],
                locked_stones=[str(i)] if locked else [])


def test_repack_mixed_selection(monkeypatch,tmp_path):
    original=[region(1,True),region(2),region(3),region(4,True)]
    before=deepcopy(original)
    def edit(old,number,mode,*args,**kw):
        assert mode=="blank"
        result=deepcopy(old)
        result["faces"].append(dict(number="new"))
        if number=="4":
            result["faces"][0]["shape"]="corrupt"
        return result
    def generate(*args,region_ids,**kw):
        assert region_ids==(2,)
        return [region(3),dict(region(2),new=True)]
    monkeypatch.setattr(planar,"edit_stone",edit)
    monkeypatch.setattr(planar,"generate",generate)
    out,failed=planar.batch_repack(b"",{},tmp_path,43,(1,2,4),original,{},lambda _:None,lambda:False)
    assert original==before and list(failed)==[4]
    assert out[0]["faces"][-1]["number"]=="new" and out[1]["new"]
    assert out[2:]==before[2:]


def test_cancel_discards_staged_batch(tmp_path,monkeypatch):
    previous=[region(1),region(2)]
    calls=[]
    def stage(*args,region_ids,**kw):
        calls.append(region_ids)
        return [dict(region(1),new=True)]
    monkeypatch.setattr(planar,"generate",stage)
    with pytest.raises(InterruptedError):
        planar.batch_repack(b"",{},tmp_path,43,(1,2),previous,{},lambda _:None,lambda:bool(calls))
    assert calls==[(1,)] and previous==[region(1),region(2)]
