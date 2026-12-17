# Recovery evidence only. Usage: python G2-26-R2-recompose.py <extracted original CI ZIP directory> <patched project_region_generation.py>. No generator invocation.
import ast,json,hashlib,sys
from pathlib import Path
import ezdxf
from hashlib import sha256
from PIL import Image,ImageDraw
p=Path(sys.argv[1]);source=ast.parse(Path(sys.argv[2]).read_text())
selected=[n for n in source.body if isinstance(n,ast.FunctionDef) and n.name in ('_hash','_combined_dxf','_compose_completed_children')]
def _write_json(path,obj):
 path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')
ns=dict(ezdxf=ezdxf,sha256=sha256,OUTER="0A-景观主线",JOINT="OF-填充",_write_json=_write_json)
exec(compile(ast.Module(body=selected,type_ignores=[]),'project_region_generation.py','exec'),ns)
requests=json.loads((p/'batch-requests.json').read_text())
children=[];verified=0
for i,r in enumerate(requests,1):
 q=p/f'region-{i:03}';m=json.loads((q/'run-manifest.json').read_text())
 assert m['status']=='PASS_DIAGNOSTIC_SCOPE' and m['transport_terminal_status']=='completed' and m['generator_invocation_count']==1
 assert m['g0_local_pass'] and not m['g0_four_way_junctions'] and m['g0_overlap_mm2']==0 and m['g0_area_error_mm2']==0
 for k,v in m['output_hashes'].items():
  b=(q/k).read_bytes();assert len(b)==v['bytes'] and sha256(b).hexdigest()==v['sha256'];verified+=1
 assert sha256((q/'job-messages.jsonl').read_bytes()).hexdigest()==m['transport_log_sha256'];verified+=1
 assert json.loads((q/'g1-generation-request.json').read_text())==r
 result=json.loads((q/'g1-generation-result.json').read_text());env=json.loads((q/'g1-result-envelope.json').read_text())
 assert result['input_binding']['request_sha256']==r['request_sha256'] and env['payload']==result and env['request_sha256']==r['request_sha256']
 assert all(f['region_id']==r['payload']['boundary']['regions'][0]['id'] for f in result['geometry']['faces'])
 children.append((r,q,result))
assert max(n['x_mm'] for n in children[0][2]['geometry']['nodes'])<min(n['x_mm'] for n in children[1][2]['geometry']['nodes'])
manifest=ns['_compose_completed_children'](p,children,2)
regions=[r['geometry'] for _,_,r in children]
coords=[(n['x_mm'],n['y_mm']) for r in regions for n in r['nodes']]
xmin,ymin=min(x for x,y in coords),min(y for x,y in coords);xmax,ymax=max(x for x,y in coords),max(y for x,y in coords)
w=1600;pad=40;s=(w-2*pad)/(xmax-xmin);h=round((ymax-ymin)*s)+pad*2
img=Image.new('RGB',(w,h),'white');dr=ImageDraw.Draw(img)
def px(pt):return (pad+(pt[0]-xmin)*s,pad+(ymax-pt[1])*s)
for r in regions:
 for e in r['seams']:dr.line([px(pt) for pt in e['coordinates']],fill='#434343',width=2)
 for e in r['boundary_segments']:dr.line([px(pt) for pt in e['coordinates']],fill='#161616',width=2)
img.save(p/'combined-preview.png')
manifest['composition_recovery']={'source_workflow_run':49957245271,'source_artifact_id':17072657053,'verified_child_file_hashes':verified,'new_generator_invocations':0,'method':'canonical DXF tags, exact entity read-back','combined_preview':ns['_hash'](p/'combined-preview.png')}
_write_json(p/'batch-manifest.json',manifest)
print(json.dumps(manifest,ensure_ascii=False,indent=2))
