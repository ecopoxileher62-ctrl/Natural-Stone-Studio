from exports import *
out=root/'trial'
out.mkdir(exist_ok=True)
raw=p.calculation_view(next(root.glob("南京*碎拼.dxf")).read_bytes(),True)
settings={'all':dict(style='A',size=[1800,1200],layout='reference')}
def run(i):
    if not (out/str(i)/'layout.json').exists():
        with (out/f'{i}.log').open('w',encoding='utf8') as f:
            p.generate(raw,settings,out,{4:44,9:44,21:42}.get(i,43),lambda s:print(s,file=f,flush=True),region_id=i)
    return read('trial/'+str(i))
if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(run,[3,6,25,21,4,9]))
