from field import *
raw=p.calculation_view(next(root.glob('南京*碎拼.dxf')).read_bytes(),True)
def run(i):
 folder=root/'南京'
 if (folder/str(i)).exists():return
 config={'all':dict(style='A',size=[1800,1200],layout='reference')}
 try:
    with (folder/f'{i}.log').open('x',encoding='utf8') as f:
        p.generate(raw,config,folder,43,lambda s:print(s,file=f,flush=True),region_id=i)
    print(i,'ok',flush=True)
 except Exception as exc: print(i,exc,flush=True)
with ThreadPoolExecutor(3) as pool:list(pool.map(run,[24,*range(22,6,-1)]))
