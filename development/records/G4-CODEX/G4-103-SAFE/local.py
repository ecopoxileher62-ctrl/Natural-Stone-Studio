from pathlib import Path
from nss_app.services import planar
import json,ezdxf,hashlib
root=Path(__file__).resolve().parent
old=root.parent/'G4-101-FLOW'
source=old/'mixed.dxf'
base=json.loads((old/'batch.json').read_bytes())['layouts']
doc=ezdxf.readfile(source)
space=doc.modelspace()
# Replace only the last slanted contour, preserving region ordering.
oldedge=list(space)[-1]
pts=list(oldedge.get_points("xy"))
space.delete_entity(oldedge)
legacy=space.add_polyline2d([pts[0],pts[1],pts[1],*pts[2:],pts[0]])
doc.saveas(root/'input.dxf')
original=(root/'input.dxf').read_bytes()
raw=planar.calculation_view(original)
(root/'normalized.dxf').write_bytes(raw)
assert raw==planar.calculation_view(raw)
assert len(planar.inspect(raw))==5
base[0]['locked_stones']=[base[0]['faces'][0]['number']]
settings={str(i+1):dict(row['request']) for i,row in enumerate(base)}
settings['all']=settings['1'].copy()
settings['5'].update(joint_mode='variable',joint_mm=3,joint_max_mm=8)
rows=planar.generate(raw,settings,root/'local',44,print,previous=base,region_ids=[5])
assert rows[:4]==base[:4] and rows[4]['seams']!=base[4]['seams']
for mode,lo,hi in [('variable',3,8),('equal',4,4),('tight',0,0)]:
    if mode!='variable':
        settings['5'].update(joint_mode=mode,joint_mm=lo,joint_max_mm=hi)
        changed=planar.generate(raw,settings,root/mode,45,print,previous=rows,region_ids=[5],changed_only=True)
        assert changed[:4]==base[:4] and changed[4]['seams']==rows[4]['seams']
        rows=changed
    result=planar.export_plan(raw,rows,root/mode)
    assert (root/(mode+'.dxf')).is_file()
    assert all(r['closure_error_mm2']==r['coverage_error_mm2']==0 for r in result['regions'])
    (root/(mode+'.json')).write_text(json.dumps(dict(rows=rows,result=result)))
    print(mode,result)
assert original==(root/'input.dxf').read_bytes()
print('PASS')
