"""Audit the DXF from disk, including runs started before the net-board audit."""
from summary import read,root,planar
from extended import cases
import ezdxf
sources={c[-1].name:c[-1] for c in cases}
for f in sorted(root.glob('*/result.json')):
    r=read(f)
    if 'failure' in r:
        print(f.parent.name,'blocked',r['failure'].splitlines()[-1],flush=True)
        continue
    source=sources[r['source']]
    regions=planar.inspect(source.read_bytes())
    handles={h for region in regions for h in region['entity_handles']}
    boundary=[e for e in ezdxf.readfile(source).modelspace() if e.dxf.handle in handles]
    layouts=[read(f.parent/str(i+1)/'layout.json') for i in range(len(regions))]
    drawing=ezdxf.readfile(f.parent/'plan.dxf')
    planar._audit_export(drawing,boundary,regions,layouts,planar._has_curves(boundary))
    print(f.parent.name,'readback OK',r['export']['faces'],r['export']['seams'],flush=True)
