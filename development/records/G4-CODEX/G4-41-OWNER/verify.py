from pathlib import Path
import runpy
import curve_trial, shared_seam_runtime as rt
from field_limits import GRADER
from ring_edges import count, geometry
original=rt._owner_is_valid
checked=0
def verify(lines,incident,owner,limits,net):
    global checked
    result=original(lines,incident,owner,limits,net)
    shape=rt._owner_shape(tuple(lines[j] for j in incident[owner]),True)
    if shape[0] is not None:
        assert shape[1]==count(shape[0])
        if shape[2] is not None:
            assert shape[2]==geometry.semantic_edge_count(shape[0])
    assert result==(not rt._owner_violations(lines,incident,owner,limits,net))
    checked+=1
    return result
rt._owner_is_valid=verify
runpy.run_path(str(Path(__file__).with_name('check.py')))
print('owner decisions verified',checked)
