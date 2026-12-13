"""Generate the requested sample and apply the real-contour repair.

This produces the formal 120 m2 sample geometry and its technical report.
Whether it counts as the formal acceptance sample is decided by the gate
results in the report, not by the run itself.
"""
import json, sys, time
from sample_contract import grade_areas, parse_run_args

args = parse_run_args()
sys.path.insert(0, str(args.candidate_root.resolve()))
from natural_stone_studio.core import semantic_geometry, style_preset
from natural_stone_studio.core.engine import EngineInput, PavingEngine
from natural_stone_studio.core.grading import GradeClassifier
from natural_stone_studio.core.topology import build_shared_seam_topology, validate_closed_regions
from natural_stone_studio.io_dxf import assign_construction_numbers, audit_paving_dxf, export_paving_dxf
from natural_stone_studio.paving_review import read_paving_review
from natural_stone_studio.reference_paving import generate_reference_candidate, write_preview
from shapely.geometry import box
from shapely.ops import unary_union
from real_contour_repair import repair_layout

root = args.repository_root
style = args.style
width, height = args.dimensions_mm
out = args.output
out.mkdir(parents=True, exist_ok=True)
records = json.loads((root/'governance/BASELINE-IDENTITIES.json').read_text(encoding='utf-8'))['images']
row = next(i for i in records if i['style_id']==style)
image_path = root/row['repository_path']
results = json.loads((root/'development/records/G0-REF-PROBE/result.json').read_text(encoding='utf-8'))
profile = next(i['profile'] for i in results if i['requested_mode']=='auto' and i['profile']['style_id']==style)
seed = {'A':1022,'B':1020}[style]
config = style_preset.GlobalGraphConfig(random_seed=seed)
preset = style_preset.PavingStylePreset(style, image_path.name, image_path.read_bytes(), profile, config)
preset = style_preset.resolve_generation_preset(preset, approve_custom_reference=True)
boundary = box(0,0,width,height)
t0=time.perf_counter()
generated, shaped, topology, result = generate_reference_candidate(boundary, preset.profile, config=preset.config)
gen_t=time.perf_counter()-t0
raw_counts={k: semantic_geometry.semantic_edge_count(v) for k,v in shaped.stones.items()}
t1=time.perf_counter()
repaired, log = repair_layout(boundary, shaped.stones, topology, min_turn_deg=18.0, retry_turn_deg=30.0)
rep_t=time.perf_counter()-t1
counts={k: semantic_geometry.semantic_edge_count(v) for k,v in repaired.items()}
topo2 = build_shared_seam_topology(boundary, repaired)
closed=list(validate_closed_regions(boundary, repaired, topo2))
adjacency = tuple(sorted({tuple(sorted(use.stone_id for use in seam.uses))
                          for seam in topo2.seams.values() if not seam.is_boundary and len(seam.uses) == 2}))
checked = PavingEngine().validate_and_commit(EngineInput(boundary, repaired, topology=topo2, adjacency=adjacency))
u=unary_union(list(repaired.values()))
grade_report = grade_areas(boundary, repaired, GradeClassifier().classify)
ids = assign_construction_numbers(repaired, topo2)
dxf_path = out/f'{style}-120m2.dxf'
export_paving_dxf(boundary, repaired, dxf_path, topology=topo2, construction_ids=ids)
audit = audit_paving_dxf(dxf_path)
rb = read_paving_review(dxf_path)
write_preview(boundary, topo2, out/f'{style}-120m2.svg')
geometry={'boundary_wkb':boundary.wkb_hex,'stones':{k:v.wkb_hex for k,v in sorted(repaired.items())}}
(out/f'{style}-120m2-geometry.json').write_text(json.dumps(geometry, ensure_ascii=False, sort_keys=True)+'\n', encoding='utf-8')
report={'style':style,'area_m2':boundary.area/1e6,'dimensions_mm':[width,height],'seed':generated.seed,
 'gen_s':round(gen_t,1),'repair_s':round(rep_t,1),'stone_count':len(repaired),
 'over8_raw':sum(1 for v in raw_counts.values() if v>8),'over8_after':sum(1 for v in counts.values() if v>8),
 'under5_after':sum(1 for v in counts.values() if v<5),
 'edge_histogram':{str(k):sum(1 for v in counts.values() if v==k) for k in sorted(set(counts.values()))},
 'closed_errors':len(closed),'gap_mm2':round(u.symmetric_difference(boundary).area,6),
 **grade_report,
 'dxf_audit':audit,'dxf_readback_stones':len(rb.stones),'dxf_readback_numbers':len(rb.numbers),
 'dxf_bytes':dxf_path.stat().st_size,'pre_repair_engine_accepted':result.accepted,
 'engine_accepted':checked.accepted, 'engine_issues':[i.code for i in checked.report.issues],
 'formal_120m2_gate_cleared':False}
(out/f'{style}-120m2-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8', newline='\n')
print(json.dumps(report, ensure_ascii=False))
