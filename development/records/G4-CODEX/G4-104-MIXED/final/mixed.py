from pathlib import Path
from nss_app.services import planar
import ezdxf,json
root=Path(__file__).resolve().parent
src=ezdxf.readfile(root.parent.parent/'G4-101-FLOW/mixed.dxf')
doc=ezdxf.new(units=4)
for name in ('paving','aux','container'):
    doc.layers.add(name)
leaf=doc.blocks.new('boundaries')
for i,e in enumerate(src.modelspace()):
    if i in (0,1,2,4,5):
        leaf.add_lwpolyline(e.get_points('xyb'),format='xyb',close=True,dxfattribs={'layer':'paving'})
leaf.add_line((300,100),(1400,1300),dxfattribs={'layer':'aux'})
leaf.add_text('ignore',dxfattribs={'layer':'aux'})
parent=doc.blocks.new('site')
parent.add_blockref('boundaries',(250,500))
doc.modelspace().add_blockref('site',(500,100),dxfattribs={'layer':'container'})
doc.modelspace().add_line((0,0),(1,1))
doc.saveas(root/'mixed.dxf')
original=(root/'mixed.dxf').read_bytes()
key=planar.BLOCK_LAYER+'paving'
print(planar.drawing_layers(original))
raw=planar.calculation_view(original,layers=[key])
(root/'view.dxf').write_bytes(raw)
regions=planar.inspect(raw)
assert len(regions)==3 and sum(len(r['paths'])-1 for r in regions)==2
cfg={'all':dict(style='A',size=[1800,1200]),'2':dict(style='C',stone_scale='large',size=[1800,1200],joint_mode='equal',joint_mm=4,joint_max_mm=4),'3':dict(style='D',size=[1500,1000],joint_mode='variable',joint_mm=3,joint_max_mm=8)}
errors={}
rows=planar.generate(raw,cfg,root/'generated',43,print,failures=errors)
(root/'results.json').write_text(json.dumps(dict(rows=rows,errors=errors)))
assert len(rows)==3 and not errors,errors
report=planar.export_plan(raw,rows,root/'mixed-plan.dxf')
(root/'report.json').write_text(json.dumps(report,indent=2))
print(report)
assert all(r['coverage_error_mm2']==r['closure_error_mm2']==0 for r in report['regions'])
print('PASS')

