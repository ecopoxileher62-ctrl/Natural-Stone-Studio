import json, math
from pathlib import Path
from shapely import wkb
from shapely.geometry import Polygon
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parent
cand = root / 'NaturalStoneStudio-0.8.6-dev'
outdir = root / 'previews'
outdir.mkdir(exist_ok=True)
rows = [json.loads(l) for l in (root/'fixture-output.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
style_img = {'STYLE_DENSE': 'REF-A-original.webp', 'STYLE_LARGE': 'REF-B-original.webp'}
bounds = {'STYLE_DENSE': (0,0,4000,3000), 'STYLE_LARGE': (0,0,4000,3000)}

for row in rows:
    style = row['style']
    minx,miny,maxx,maxy = bounds[style]
    scale = 1600.0/(maxx-minx)
    W = int((maxx-minx)*scale); H = int((maxy-miny)*scale)
    pad = 24
    img = Image.new('RGB', (W+2*pad, H+2*pad), 'white')
    d = ImageDraw.Draw(img)
    d.rectangle([pad,pad,pad+W,pad+H], outline=(40,40,40), width=3)
    for sid, hexwkb in sorted(row['stones'].items()):
        g = wkb.loads(bytes.fromhex(hexwkb))
        if not isinstance(g, Polygon): continue
        pts = [(pad+(x-minx)*scale, pad+H-(y-miny)*scale) for x,y in g.exterior.coords]
        d.line(pts+[pts[0]], fill=(20,20,20), width=2)
        for ring in g.interiors:
            pts_i = [(pad+(x-minx)*scale, pad+H-(y-miny)*scale) for x,y in ring.coords]
            d.line(pts_i+[pts_i[0]], fill=(20,20,20), width=2)
        cx = sum(p[0] for p in pts[:-1])/max(1,len(pts)-1); cy = sum(p[1] for p in pts[:-1])/max(1,len(pts)-1)
        d.text((cx-14, cy-6), sid, fill=(150,30,30))
    paving = img.copy()
    paving.save(outdir/f'paving-{style}.png')

    ref = Image.open(cand/'natural_stone_studio'/'default_styles'/style_img[style]).convert('RGB')
    ref = ref.resize((W, H))
    canvas = Image.new('RGB', (W*2+3*pad, H+2*pad), 'white')
    canvas.paste(ref, (pad,pad)); canvas.paste(paving, (2*pad+W,pad))
    dr = ImageDraw.Draw(canvas)
    dr.text((pad, 4), 'Original reference image bundled in candidate (RETIRED reference, historical only)', fill=(0,0,0))
    dr.text((2*pad+W, 4), 'Candidate engine output on Windows (4000x3000 mm, seed %s, %d stones)' % (row['seed'], len(row['stones'])), fill=(0,0,0))
    canvas.save(outdir/f'compare-{style}.png')

    # vector version
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           f'<rect width="{W}" height="{H}" fill="white"/>']
    for sid, hexwkb in sorted(row['stones'].items()):
        g = wkb.loads(bytes.fromhex(hexwkb))
        if not isinstance(g, Polygon): continue
        pts = ' '.join('%.2f,%.2f' % ((x-minx)*scale, H-(y-miny)*scale) for x,y in g.exterior.coords)
        svg.append(f'<polygon points="{pts}" fill="none" stroke="#202020" stroke-width="2"/>')
    svg.append('</svg>')
    (outdir/f'paving-{style}.svg').write_text('\n'.join(svg), encoding='utf-8')
    print('rendered', style, len(row['stones']), 'stones')
print('files:', [p.name for p in sorted(outdir.iterdir())])
