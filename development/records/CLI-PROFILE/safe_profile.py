import collections
import json
import runpy
import sys
import time
from pathlib import Path
root=Path(__file__).resolve().parents[3]
output=Path(__file__).resolve().parent
start=time.monotonic()
counts=collections.Counter()
last=[]
class Limit(Exception): pass

def sample(frame,event,arg):
    if event=='call':
        key=f'{frame.f_code.co_filename}:{frame.f_code.co_firstlineno}:{frame.f_code.co_name}'
        counts[key]+=1
        if time.monotonic()-start>15:
            f=frame
            while f:
                last.append(f'{f.f_code.co_filename}:{f.f_lineno}:{f.f_code.co_name}')
                f=f.f_back
            sys.setprofile(None)
            raise Limit
sys.argv=['natural_stone_studio','generate',str(root/'development/records/CLI-RUN/boundary.dxf'),str(output/'safe-candidate'),'--image',str(root/'references/originals/A/REF-A-original.webp'),'--seed','1022','--approve-reference']
try:
    sys.setprofile(sample)
    runpy.run_module('natural_stone_studio',run_name='__main__')
except Limit:
    print('STOP: 15-second Python-event limit')
finally:
    sys.setprofile(None)
    (output/'calls.json').write_text(json.dumps(dict(elapsed=time.monotonic()-start,stack=last,calls=counts.most_common(40)),indent=2))
