from check import *
import ezdxf
from shapely.geometry import LineString
from shapely.ops import polygonize_full,unary_union
def audit(tag,src,layouts):
    raw=p.calculation_view(src.read_bytes(),True)
    regions=p.inspect(raw)
    wanted={h for r in regions for h in r['entity_handles']}
    orig=[e for e in ezdxf.readfile(src).modelspace() if e.dxf.handle in wanted]
    file=root/(tag+'.dxf')
    doc=ezdxf.readfile(file)
    p._audit_export(doc,orig,regions,layouts,p._has_curves(orig))
    boundaries=[e for e in doc.modelspace() if e.dxf.layer==p.OUTLINE]
    seams=iter(e for e in doc.modelspace() if e.dxf.layer==p.JOINT)
    rows=[]
    for i,(region,layout) in enumerate(zip(regions,layouts,strict=True),1):
        domain=p._readback_domain([e for e in boundaries if e.dxf.handle in region['entity_handles']],layout,region)
        lines=[LineString(r.coords) for r in [domain.exterior,*domain.interiors]]
        lines.extend(LineString(next(seams).get_points('xy')) for _ in layout['seams'])
        polys,*issues=polygonize_full(unary_union(lines))
        cells=[g for g in polys.geoms if domain.contains(g.representative_point())]
        delta=unary_union(cells).symmetric_difference(domain).area
        assert delta<=1e-5 and len(cells)==len(layout['faces']) and not any(len(x.geoms) for x in issues)
        rows.append(dict(region=i,seed=layout.get('effective_seed',layout['request']['seed']),stock=layout['request']['size'],holes=len(domain.interiors),cells=len(cells),delta_mm2=delta,defects=[len(x.geoms) for x in issues],area_pass=layout['grade_distribution']['passed'],deviations=len(layout['deviations']),sha256=sha(layout)))
    print(tag,sum(r['cells'] for r in rows),sum(r['holes'] for r in rows),max(r['delta_mm2'] for r in rows),sum(r['deviations'] for r in rows),flush=True)
    return dict(tag=tag,source=src.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),regions=rows)
if __name__=='__main__':
    old=load()
    new=old[:-1]+[read('local/25')]
    check(old,new,'NJ')
    cases=[('NB43','宁波',[read('宁波/1')]),('NB44','宁波',[read('rerun1/1')]),('NJ-before','南京',old),('NJ-after','南京',new)]
    result=[audit(tag,next(root.glob(city+'*碎拼.dxf')),l) for tag,city,l in cases]
    (root/'audit.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf8')
