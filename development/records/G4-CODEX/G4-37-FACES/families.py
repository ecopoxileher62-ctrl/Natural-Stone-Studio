from pathlib import Path
from time import perf_counter
import sys
src=Path(__file__).with_name('check.py').read_text(encoding='utf-8-sig')
exec(src.split('    # Replace')[0].split('for i,e in enumerate(edges):')[0])
counts=defaultdict(lambda:[0,0,0.])
original=runtime._owner_is_valid
def timed(*args):
    family=sys._getframe(1).f_locals['family']
    t=perf_counter()
    result=original(*args)
    row=counts[family]
    row[2]+=perf_counter()-t
    row[0]+=1
    row[1]+=result
    return result
runtime._owner_is_valid=timed
exec('for i,e in enumerate(edges):'+src.split('for i,e in enumerate(edges):')[1].split('    # Replace')[0]+'    n+=1\n    if n==32: break')
print(json.dumps(counts,indent=2))
