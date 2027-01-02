from pathlib import Path
import sys,os
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'G4-29-MATRIX'))
import matrix,extended
matrix.root=root/sys.argv[1]
matrix.root.mkdir(exist_ok=True)
if sys.argv[1]!='regression':
    os.environ['NSS_FIXED_SEED_TEST']='1'
cases=extended.cases+matrix.cases
with matrix.ThreadPoolExecutor(4) as pool:
    list(pool.map(matrix.run,[c for c in cases if c[0] in sys.argv[2:]]))
