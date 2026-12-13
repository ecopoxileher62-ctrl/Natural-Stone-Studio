"""Self-contained stock comparison for the archived P09 DXF trial."""
import json
from shapely.affinity import rotate
from shapely import from_wkb

from p09_stock_loss import HERE, source_parts


def outline(p,spec):
    rotated=rotate(p,-spec['angle_deg'],origin=(0,0))
    a,b,c,d=rotated.bounds
    assert abs(c-a-spec['box_mm'][0])<1e-5 and abs(d-b-spec['box_mm'][1])<1e-5
    return dict(points=' '.join(f'{600+x-(a+c)/2:.6f},{300-y+(b+d)/2:.6f}'
                                for x,y in rotated.exterior.coords),
                side=spec['max_combined_per_side_mm'],width=d-b,
                legacy=min((1200-spec['manifest_box_mm'][0])/2,(600-spec['manifest_box_mm'][1])/2))


def build():
    baseline=json.loads((HERE/'baseline.json').read_bytes())
    verified=json.loads((HERE/'verified.json').read_bytes())
    old=source_parts()
    data={}
    for name in ('P09-R05','P09-R01','P09-R02','P09-R03','P09-R04','P05-02'):
        new=from_wkb(verified['measured'][name]['wkb'])
        data[name]=[outline(old[name],baseline['nominal']['parts'][name]),
                    outline(new,verified['fixture_only']['parts'][name])]
    html=(HERE.parent/'p09_loss_view.html.in').read_text(encoding='utf-8-sig')
    (HERE/'P09-check.html').write_text(html.replace('__SHAPES__',json.dumps(data)),encoding='utf-8')


if __name__=='__main__':
    build()
