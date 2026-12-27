from field import *
raw=p.calculation_view(next(root.glob('南京*碎拼.dxf')).read_bytes(),True)
def trial(i):
    folder=root/sys.argv[1]
    folder.mkdir(exist_ok=True)
    with (folder/f'{i}.log').open('w',encoding='utf8') as f:
        config={'all':dict(style='A',size=[1800,1200],layout='reference')}
        p.generate(raw,config,folder,43,lambda s:print(s,file=f,flush=True),region_id=int(i))
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:list(pool.map(trial,sys.argv[2:]))
