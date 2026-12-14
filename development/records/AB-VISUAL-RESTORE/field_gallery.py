"""Assemble a local comparison viewer using the locked CAD readbacks verbatim."""
from base64 import b64encode
from field_locked import LOCK,ROOT,HOME,json,verify


def url(path):
    typ={'.webp':'image/webp','.png':'image/png','.dxf':'application/octet-stream'}[path.suffix]
    return 'data:'+typ+';base64,'+b64encode(path.read_bytes()).decode('ascii')


def build():
    lock=json.loads(LOCK.read_bytes())
    verify(lock)
    samples=[]
    for case in lock['cases']:
        w,h,n,seed=case['params']
        folder=LOCK.parent/'locked'/str(seed)
        log=json.loads((folder/'result.json').read_bytes())
        samples.append(dict(w=w,h=h,n=n,seed=seed,art=url(folder/'sample.png'),
                prev=url(LOCK.parent/'joint'/str(seed)/'sample.png') if seed<=45 else None,
                dxf=url(folder/'network.dxf'),old=len(log['before']['cluster_ids']),
                new=len(log['after']['cluster_ids']),share=round(log['after']['area']['S']*100,1)))
    ref=ROOT/'references/originals/A/REF-A-original.webp'
    html=(HOME/'field_gallery.html.in').read_text(encoding='utf-8-sig')
    (LOCK.parent/'locked'/'review.html').write_text(html.replace('__DATA__',json.dumps(samples))
        .replace('__REF__',url(ref)),encoding='utf-8')

if __name__=='__main__':
    build()
