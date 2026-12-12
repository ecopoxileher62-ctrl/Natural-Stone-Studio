import json, hashlib, sys
from pathlib import Path
from shapely import wkb
from shapely.geometry import Polygon

root = Path(__file__).resolve().parent
mine = [json.loads(l) for l in (root/'fixture-output.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
codex = [json.loads(l) for l in Path('codex-base.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]

def coords(hexwkb):
    g = wkb.loads(bytes.fromhex(hexwkb))
    return list(g.exterior.coords) if isinstance(g, Polygon) else list(g.coords)

report = []
for m, c in zip(mine, codex):
    ms, cs = m['stones'], c['stones']
    ids = sorted(set(ms) & set(cs))
    maxdiff = 0.0; per = {}
    for sid in ids:
        a = coords(ms[sid]); b = coords(cs[sid])
        if len(a) != len(b):
            per[sid] = {'vertices': [len(a), len(b)], 'max_coord_diff_mm': None}
            continue
        d = max(max(abs(p[0]-q[0]), abs(p[1]-q[1])) for p, q in zip(a, b))
        per[sid] = {'vertices': len(a), 'max_coord_diff_mm': round(d, 6)}
        maxdiff = max(maxdiff, d)
    report.append({
        'style': m['style'],
        'seed_windows': m['seed'], 'seed_archive': c['seed'],
        'stones_windows': len(ms), 'stones_archive': len(cs),
        'digest_windows': m['digest'], 'digest_archive': c['digest'],
        'digest_equal': m['digest'] == c['digest'],
        'flags_equal': m['flags'] == c['flags'],
        'flags_nonzero': {k: v for k, v in m['flags'].items() if v},
        'closed_region_errors_windows': m['errors'],
        'max_coord_diff_mm': round(maxdiff, 6),
        'per_stone': per,
        'shapely_windows': m['shapely'], 'shapely_archive': c['shapely'],
        'image_sha256_windows': m['image_sha256'], 'image_sha256_archive': c['image_sha256'],
    })

(root/'compare-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps([{k: v for k, v in r.items() if k != 'per_stone'} for r in report], ensure_ascii=False, indent=2))
