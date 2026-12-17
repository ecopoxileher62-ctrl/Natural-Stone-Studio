# G2-11 first source-only reconciliation run — 49745858603

This run proved that the fixed G0 generator can execute once, produce a schema-valid G1 result, reconcile all external boundary edges to the source-only request ring and preserve shared seam topology. It failed two full-suite assertions because three straight LINE mappings produced picometre-scale floating-point distance noise against an exact zero mapping bound.

The geometry itself was independently reconstructed from the exact artifact: all 38 face polygons valid, zero face-area readback mismatches, zero overlap/gap/outside area, and total face area equal to the request region within 1e-9 mm². This independent check does not convert the failed CI run into a pass.

The correction in the next commit normalizes only measured chord errors ≤1e-10 mm to exact zero. No geometric tolerance, candidate policy, schema or geometry is changed.

Exact GitHub Actions artifact: [artifact 16975225155](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49745858603/artifacts/16975225155)  
ZIP SHA-256: `6f44e2a6306bed673d421d967a77b8094e79295708631785af884764e8ec3135`  
Artifact size: 387,064 bytes (90-day Actions retention).

Files in this repository directory preserve the failure summary and exact artifact/file hash manifest. The complete G0/G1 inputs, outputs, reconciled geometry, result envelope, transport transcript and run manifest are available from the linked CI artifact.
