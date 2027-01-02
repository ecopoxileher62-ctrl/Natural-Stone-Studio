from pathlib import Path
import os,sys,time,json
from unittest.mock import patch
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'G4-29-MATRIX'))
import matrix,extended
case=next(c for c in extended.cases if c[0]=='two_small_regions')
def signature(folder):
    return [(v['seams'],v['faces'],v['joint_widths_mm'],v['grade_distribution']) for v in
            [json.loads((folder/str(i)/'layout.json').read_bytes()) for i in (1,2)]]
os.environ['NSS_FIXED_SEED_TEST']='1'
for mode in ['serial','parallel']:
    matrix.root=root/mode
    matrix.root.mkdir()
    with patch.object(os,'cpu_count',return_value=2 if mode=='serial' else 8):
        matrix.run(case)
    folder=matrix.root/case[0]
    assert signature(folder)==signature(root/'leader'/case[0])
    print(mode,'exact geometry, widths, grades and labels match')
