from copy import deepcopy
from unittest.mock import patch
import pytest
from nss_app.services import planar


def test_atomic_selection():
    a = dict(request={"region":1}, faces=[{"number":x} for x in "abcd"], locked_stones=["d"])
    b = dict(request={"region":2}, faces=[{"number":x} for x in "efg"])
    original=deepcopy([a,b])
    def edit(work,*args,**kwargs):
        assert work["locked_stones"]==["c","d"]
        work["manual_edits"]=[{}]
        return work
    def run(picks):
        return planar.repack_picks([a,b],picks,lambda m:None,lambda:False)
    with patch.object(planar,"edit_stone",side_effect=edit):
        result=run({(1,"a"),(1,"b")})
        assert result[0]["locked_stones"]==["d"] and result[1]==b
        with pytest.raises(ValueError):
            run({(1,"d"),(1,"a")})
        with pytest.raises(ValueError):
            run({(1,"a"),(1,"b"),(2,"f")})
    def corrupt(work,*args,**kwargs):
        work["faces"][-1]["ring"]=[1]
        return work
    with patch.object(planar,"edit_stone",side_effect=corrupt),pytest.raises(ValueError):
        run({(1,"a"),(1,"b")})
    assert [a,b]==original


def test_reverse_turns():
    from board_clearance import reverses
    assert reverses([(0,0),(10,4),(20,-4),(30,4),(40,0)])
    assert not reverses([(0,0),(10,4),(20,5),(30,4),(40,0)])
    assert not reverses([(0,0),(10,2),(20,0),(30,-2),(40,0)])
