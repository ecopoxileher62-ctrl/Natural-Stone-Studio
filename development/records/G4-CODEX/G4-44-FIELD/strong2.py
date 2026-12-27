from field import root,p,ThreadPoolExecutor,json,hashlib
import os
raw=(root.parent/'G4-28-CONTROLS/small/input.dxf').read_bytes()
def run(k):
    path,digest=p.references()[k]
    for mode in {'A':['balanced','free'],'E':['close','free'],'C':['free']}[k]:
        folder=root/'strong'/k/mode
        if folder.exists():continue
        folder.mkdir(parents=True)
        config=dict(style=k,size=[1200,1200],layout='reference',custom_sha=digest,fidelity=mode)
        try:
            with (folder/'progress.log').open('w',encoding='utf8') as f:
                layouts=p.generate(raw,{'all':config},folder,43,lambda s:print(s,file=f,flush=True),images={digest:path.read_bytes()})
            item=layouts[0]
            report=p.export_plan(raw,layouts,folder/'plan.dxf')
            print(k,mode,item.get('effective_seed',43),item['grade_distribution']['passed'],report,flush=True)
        except Exception as exc:print(k,mode,exc,flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(run,'ACE'))


