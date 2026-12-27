from pathlib import Path
from time import perf_counter
src=Path(__file__).with_name('check.py').read_text(encoding='utf-8-sig')
exec(src.split('    # Replace')[0].split('for i,e in enumerate(edges):')[0])
from unittest.mock import patch
original_solver=np.linalg.lstsq
matrices=set()
samples=set()
n=0
calls=0
elapsed=0.
def solve(a,b,rcond=None):
    global calls,elapsed
    if a.shape==(64,3):
        start=perf_counter()
        result=original_solver(a,b,rcond=rcond)
        elapsed+=perf_counter()-start
        raw=a.tobytes()
        matrices.add(raw)
        samples.add((raw,b.tobytes()))
        calls+=1
        return result
    return original_solver(a,b,rcond=rcond)
with patch.object(np.linalg,'lstsq',solve):
    exec('for i,e in enumerate(edges):'+src.split('for i,e in enumerate(edges):')[1].split('    # Replace')[0]+'    n+=1\n    if n==32: break')
print(n,calls,len(matrices),len(samples),elapsed)
