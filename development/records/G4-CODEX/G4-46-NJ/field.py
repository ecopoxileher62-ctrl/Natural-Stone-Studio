from pathlib import Path
import json,hashlib,traceback,sys
from concurrent.futures import ThreadPoolExecutor
from nss_app.services import planar as p
root=Path(__file__).resolve().parent
def field(name):
    raw=p.calculation_view(next(root.glob(name+'*碎拼.dxf')).read_bytes(),True)
    out=root/name
    out.mkdir(exist_ok=True)
    settings={'all':dict(style='A',size=[1800,1200],layout='reference')}
    n=len(p.inspect(raw))
    def run(i):
        try:
            d=out/str(i)
            if not (d/'layout.json').exists():
                if d.exists():return
                with (out/f'{i}.log').open('w',encoding='utf8') as f:
                    p.generate(raw,settings,out,43,lambda s:print(s,file=f,flush=True),region_id=i)
            print(name,i,'OK',flush=True)
        except Exception as exc:print(name,i,exc,flush=True)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(run,([n,23]+[k for k in range(1,n) if k!=23]) if n>1 else [1]))
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(field,['宁波','南京']))
