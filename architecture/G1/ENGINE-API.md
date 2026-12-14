# G1 Engine Port API (Draft v1.0)
Transport is versioned JSON behind a replaceable local worker/in-process adapter. Desktop offline operation is default. UI never imports engine implementation modules.

Operations: capabilities; analyze_reference; validate_boundary; generate; edit; validate_design; validate_fabrication; nest_stock; replay.

## Generation request
```json
{
 "schema_version":"1.0","operation":"generate","request_id":"UUID",
 "project":{"id":"UUID","revision":12,"units":"mm","coordinate_frame":"project-local-xy"},
 "boundary":{"regions":[],"source_asset_sha256":"64-hex"},
 "style":{"profile_id":"UUID","profile_version":"1.0","source_image_sha256":"64-hex"},
 "fabrication":{"spec_id":null,"stock_specs":[],"finished_thickness_mm":null,"kerf_mm":null,"allowance_mm":null,"minimum_effective_width_mm":null},
 "parameters":{"joint_width_mm":0,"grade_area_targets":{"P":0.35,"M":0.50,"S":0.15},"seed":43},
 "constraints":{"min_genuine_edges":5,"forbid_four_way_junctions":true,"forbid_triangles":true,"forbid_regular_quadrilaterals":true},
 "execution":{"deadline_seconds":600,"diagnostic_level":"standard"}
}
```
Null fabrication values mean unknown, never guessed. Geometry-only diagnostics must be labelled and cannot imply fabrication PASS.

## Result envelope
```json
{
 "schema_version":"1.0","request_id":"UUID","run_id":"UUID","status":"completed",
 "engine":{"name":"natural-stone-engine","version":"0.1.0","build_sha":"..."},
 "input_binding":{"project_revision":12,"request_sha256":"...","source_image_sha256":"...","style_profile_version":"1.0","seed":43},
 "geometry":{"units":"mm","coordinate_frame":"project-local-xy","nodes":[],"seams":[],"faces":[],"adjacency":[]},
 "qa":{"design":{"result":"NOT VERIFIED","issues":[]},"fabrication":{"result":"NOT VERIFIED","issues":[]},"delivery":{"result":"NOT VERIFIED","issues":[]}},
 "diagnostics":{"warnings":[],"failures":[],"metrics":{}},"artifacts":[]
}
```
Job status: queued/running/completed/failed/cancelled. Gate status: PASS/FAIL/NOT VERIFIED. Errors include stable code, message, severity, affected IDs, retryability and diagnostic URI. Failed/cancelled jobs cannot be represented as completed accepted results. Every result echoes request hash, engine build, profile hash/version, seed, precision policy and dependency versions.

Engine owns canonical geometry/topology/adjacency and geometry/fabrication diagnostics. Application owns persistence, UI, numbering registry/presentation, detail layout, statistics, CAD layer mapping and export orchestration. Capabilities negotiation precedes generation. Breaking API changes increment major version.
