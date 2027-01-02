"""Compare candidate-only decisions and all subsequently published fields."""
from pathlib import Path
import importlib.util
import numpy as np
from unittest.mock import patch
from collections import Counter
src=Path(__file__).with_name("check.py").read_text(encoding="utf-8-sig")
setup, body=src.split("    # Replace")[0].split("for i,e in enumerate(edges):")
counts=Counter()
dot=np.vecdot
def checked_dot(a,b):
    got=dot(a,b)
    expected=np.asarray([x@y for x,y in zip(a,b)])
    assert got.tobytes()==expected.tobytes()
    counts["dots"]+=len(got)
    return got
with patch.object(np,"vecdot",checked_dot):
    exec(setup)
q=runtime.seam_quality
spec=importlib.util.spec_from_file_location("frozen_wave",q.__file__)
baseline=importlib.util.module_from_spec(spec)
spec.loader.exec_module(baseline)
fast=q.seam_metrics.passes
def verify(points,thresholds,style):
    verdict=fast(points,thresholds,style)
    full=baseline.seam_metrics(points,thresholds,style)
    assert verdict==full["passed"]
    assert q.seam_metrics(points,thresholds,style)==full
    counts["accepted" if verdict else "refused"]+=1
    return verdict
with patch.object(q.seam_metrics,"passes",verify):
    exec("for i,e in enumerate(edges):"+body+"    n+=1\n    if n==32: break")
print(n,counts)
assert n==32 and min(counts.values())>0
