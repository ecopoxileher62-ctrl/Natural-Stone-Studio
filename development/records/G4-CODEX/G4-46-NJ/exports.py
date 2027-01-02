from field import *
def export(name,layouts,tag):
    raw=p.calculation_view(next(root.glob(name+'*碎拼.dxf')).read_bytes(),True)
    result=p.export_plan(raw,layouts,root/(tag+'.dxf'))
    (root/(tag+'.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print(tag,str(result)[:250],flush=True)
def read(path):
    return json.loads((root/path/'layout.json').read_bytes())
if __name__=='__main__':
    export('宁波',[read('宁波/1')],'NB43')
    raw=p.calculation_view(next(root.glob('南京*碎拼.dxf')).read_bytes(),True)
    for name,index in [('南京',25),('宁波',1)]:
        raw=p.calculation_view(next(root.glob(name+'*碎拼.dxf')).read_bytes(),True)
        out=root/('rerun'+str(index))
        out.mkdir(exist_ok=True)
        with (out/'progress.log').open('w',encoding='utf8') as f:
            layouts=p.generate(raw,{'all':dict(style='A',size=[1800,1200],layout='reference')},out,44,lambda s:print(s,file=f,flush=True),region_id=index)
        if index==1:export(name,layouts,'NB44')
