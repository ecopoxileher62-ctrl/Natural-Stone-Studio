from final import *
def sha(item):
    return hashlib.sha256(json.dumps(item,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def load():
    return [read(('final' if i in (3,5,6,8,14,25) else '南京')+'/'+str(i)) for i in range(1,26)]
def check(old,new,tag):
    rows=[]
    for i,(before,after) in enumerate(zip(old,new,strict=True),1):
        assert before['request']['region']==after['request']['region']==i
        row=dict(region=i,old=sha(before),new=sha(after),unchanged=before==after,
                 count=len(after['faces']),grade=after['grade_distribution']['passed'],deviations=len(after['deviations']))
        assert row['unchanged']==(i!=25),i
        rows.append(row)
    assert len(rows)==25
    (root/(tag+'-hashes.json')).write_text(json.dumps(rows,indent=2))
    print('unchanged',sum(r['unchanged'] for r in rows),'grade',sum(r['grade'] for r in rows),flush=True)
if __name__=='__main__':
    old=load()
    hashes=list(map(sha,old))
    export('南京',old,'NJ-before')
    out=root/'local'
    out.mkdir(exist_ok=True)
    with (out/'progress.log').open('w',encoding='utf8') as log:
        new=p.generate(raw,settings,out,44,lambda s:print(s,file=log,flush=True),region_id=25,previous=old)
    assert hashes==list(map(sha,old))
    check(old,new,'NJ')
    export('南京',new,'NJ-after')
