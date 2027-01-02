from field import *
for f in list((root/'南京').glob('*/failed-seeds/*json'))+list((root/'compact').glob('*/failed-seeds/*json')):
 r=json.loads(f.read_bytes())
 if not (f.parent.parent/'layout.json').exists():print(f.relative_to(root),[(x['edges'][0],round(x['aspect'],1)) for x in r.get('violations',[])][:6])
