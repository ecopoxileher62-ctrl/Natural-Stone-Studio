from exports import *
out=root/'full'
out.mkdir(exist_ok=True)
raw=p.calculation_view(next(root.glob("南京*碎拼.dxf")).read_bytes(),True)
settings={'all':dict(style='A',size=[1800,1200],layout='reference')}
def run(i):
    if not (out/str(i)/'layout.json').exists():
        with (out/f'{i}.log').open('w',encoding='utf8') as f:
            p.generate(raw,settings,out,43,lambda s:print(s,file=f,flush=True),region_id=i)
    return read('full/'+str(i))
if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(run,[14,25,7,6,3,4,5,8,9,10,11,13,15,21,24,1,2,12,16,17,18,19,20,22,23]))
