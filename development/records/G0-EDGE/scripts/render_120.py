"""Render the 120 m2 layout for visual review."""
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from shapely import from_wkb
from PIL import Image, ImageDraw

root = Path(sys.argv[2]); out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
records = json.loads((root/'governance/BASELINE-IDENTITIES.json').read_text(encoding='utf-8'))['images']
for style in ('A','B'):
    gp = Path(sys.argv[4])/f'{style}-120m2-geometry.json'
    if not gp.exists():
        print(style, 'missing'); continue
    d = json.loads(gp.read_text(encoding='utf-8'))
    boundary = from_wkb(bytes.fromhex(d['boundary_wkb']))
    stones = {k: from_wkb(bytes.fromhex(v)) for k, v in d['stones'].items()}
    row = next(i for i in records if i['style_id']==style)
    ref = Image.open(root/row['repository_path']).convert('RGB')
    minx,miny,maxx,maxy = boundary.bounds
    W=1400; scale=W/(maxx-minx); H=int((maxy-miny)*scale); pad=26
    canvas = Image.new('RGB',(W*2+3*pad,H+2*pad),'white')
    canvas.paste(ref.resize((W,H)),(pad,pad))
    plan = Image.new('RGB',(W,H),'white'); pdr = ImageDraw.Draw(plan)
    pdr.rectangle([0,0,W-1,H-1], outline=(30,30,30), width=3)
    for sid, poly in sorted(stones.items()):
        pts=[((x-minx)*scale, H-(y-miny)*scale) for x,y in poly.exterior.coords]
        pdr.line(pts+[pts[0]], fill=(15,15,15), width=1)
        for ring in poly.interiors:
            ip=[((x-minx)*scale, H-(y-miny)*scale) for x,y in ring.coords]
            pdr.line(ip+[ip[0]], fill=(15,15,15), width=1)
    canvas.paste(plan,(2*pad+W,pad))
    dr = ImageDraw.Draw(canvas)
    dr.text((pad,6), f'{style} original reference', fill=(0,0,0))
    dr.text((2*pad+W,6), f'{style} generated 120 m2 layout ({len(stones)} stones)', fill=(0,0,0))
    canvas.thumbnail((1500,1500)); canvas.save(out/f'{style}-120m2-reference-vs-generated.png', optimize=True)
    plan.thumbnail((1400,1400)); plan.save(out/f'{style}-120m2-paving.png', optimize=True)
    print(style, 'rendered', len(stones))
