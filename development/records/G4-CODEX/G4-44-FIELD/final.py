from exports import *
out=root/'final'
out.mkdir(exist_ok=True)
raw=p.calculation_view(next(root.glob("南京*碎拼.dxf")).read_bytes(),True)
settings={'all':dict(style='A',size=[1800,1200],layout='reference'),'14':dict(style='A',size=[1800,1800],layout='reference')}
def run(i):
    if not (out/str(i)/'layout.json').exists():
        with (out/f'{i}.log').open('w',encoding='utf8') as f:
            p.generate(raw,settings,out,43,lambda s:print(s,file=f,flush=True),region_id=i)
    return read('final/'+str(i))
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(run,[3,6,14,5,8,25]))
