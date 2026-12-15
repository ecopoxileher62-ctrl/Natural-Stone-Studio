"""Offline comparison. The displayed images are the registered original and CAD readbacks."""
from field_style import OUT,REF
from field_sample import CASES,read,json,polygonize_full
from base64 import b64encode


def url(path):
    return 'data:image/'+path.suffix[1:]+';base64,'+b64encode(path.read_bytes()).decode()


def build():
    samples=[]
    for w,h,n,seed in CASES:
        folder=OUT/'joint'/str(seed)
        data=json.loads((folder/'geometry.json').read_bytes())
        paths=read(folder,data)
        by_face=[[] for _ in range(n)]
        neighbors=[[] for _ in range(n)]
        for path,e in zip(paths,data['edges']):
            for i in e['owners']:
                by_face[i].append(path)
                neighbors[i].extend(j for j in e['owners'] if i!=j)
        shapes=[]
        for group in by_face:
            f=polygonize_full(group)[0].geoms[0]
            shapes.append(' '.join(f'{x:.3f},{h-y:.3f}' for x,y in f.exterior.coords))
        samples.append(dict(w=w,h=h,seed=seed,src=url(folder/'sample.png'),shapes=shapes,neighbors=neighbors))
    html=(OUT.parent/'field_review.html.in').read_text(encoding='utf-8-sig')
    (OUT/'review.html').write_text(html.replace('__ORIGINAL__',url(REF)).replace('__RUNS__',
        json.dumps(samples,separators=(',',':'))),encoding='utf8')

if __name__=='__main__':
    build()
