"""Reopen each saved plan and reconstruct native rings from DXF entities."""
from pathlib import Path
import sys,json,hashlib
from shapely.geometry import LineString
from shapely.ops import polygonize_full,unary_union
import ezdxf
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'G4-29-MATRIX'))
from extended import cases, base
from summary import check,read,planar
sources={case[-1].name:case[-1] for case in cases}
sources[base.name]=base

def audit(folder):
    result=read(folder/'result.json')
    source=sources[result['source']]
    raw=source.read_bytes()
    record=dict(path=folder.relative_to(here).as_posix(),seconds=result['total'],
                source=result['source'],sha256=hashlib.sha256(raw).hexdigest())
    if 'failure' in result:
        return dict(record,blocked=result['failure'].splitlines()[-1])
    regions=planar.inspect(raw)
    layouts=[read(folder/str(i+1)/'layout.json') for i in range(len(regions))]
    rows=check(folder)
    wanted={h for r in regions for h in r['entity_handles']}
    original=[e for e in ezdxf.readfile(source).modelspace() if e.dxf.handle in wanted]
    output=ezdxf.readfile(folder/'plan.dxf')
    planar._audit_export(output,original,regions,layouts,planar._has_curves(original))
    boundary=[e for e in output.modelspace() if e.dxf.layer==planar.OUTLINE]
    seams=iter(e for e in output.modelspace() if e.dxf.layer==planar.JOINT)
    for i,(region,layout,row) in enumerate(zip(regions,layouts,rows,strict=True)):
        row["seed"]=layout.get("effective_seed", layout["request"]["seed"])
        walls=[e for e in boundary if e.dxf.handle in region['entity_handles']]
        domain=planar._readback_domain(walls,layout,region)
        lines=[LineString(ring.coords) for ring in [domain.exterior,*domain.interiors]]
        lines.extend(LineString(next(seams).get_points('xy')) for _ in layout['seams'])
        faces,*issues=polygonize_full(unary_union(lines))
        tiles=[p for p in faces.geoms if domain.contains(p.representative_point())]
        delta=unary_union(tiles).symmetric_difference(domain).area
        r=read(folder/str(i+1)/'actual/report.json')
        row.update(holes=len(domain.interiors),cells=len(tiles),delta_mm2=delta,
            defects=[len(g.geoms) for g in issues],native=r['native_unchanged'],
            local_pass=r['local_pass'],cad_fragments=r['cad_fragments'],
            junctions=r['junctions']['ok'],grade_count={k:sum(t['grade']==k for t in layout['faces']) for k in 'PMS'})
        assert row['native'] and row['local_pass'] and row['junctions']
        assert not any(row['defects']) and delta<=1e-5 and row['cells']==row['count']
    return dict(record,regions=rows)

if __name__=='__main__':
    data=[audit(f.parent) for f in sorted(here.glob('*/*/result.json'))]
    (here/'audit.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')
