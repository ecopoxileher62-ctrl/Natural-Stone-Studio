# G2-11 PASS — fixed ARC diagnostic G0→G1 generation

GitHub Actions [Run #49746629226](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49746629226) completed SUCCESS on commit `b01f3ce479a7c36824ff6cc10e12388df52ee45d`.

- G0 invoked exactly once for the original ARC CAD source, style A, seed 43, 38 pieces and 1170×570 mm diagnostic net; generator return code 0 and G0 local gate PASS.
- G1 request boundary rebuilt from original native CAD only; 123 request source mappings were covered by 144 result boundary segments.
- G1 result schema, full semantic/topology checks, source-mapping interval coverage and request-envelope digest binding all PASS.
- 38 faces, 90 unique two-sided shared seams, 29 boundary edges, 29 boundary nodes; 21 shared-seam endpoints updated by canonical node ID.
- Maximum boundary-node movement 0.009892469947861846 mm, below the 0.01 mm candidate chord-error bound.
- G2 regression 112/112 PASS; G1 schema PASS; governance/recovery integrity PASS; governance tests 30/30 PASS; named attribution 44 logs / 101 paths PASS.

The exact GitHub Actions artifact is retained at [artifact 16974357412](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49746629226/artifacts/16974357412) for 90 days. ZIP SHA-256: `5b85c472ceeb6fa181283eaae47a1e6f4270439b9593071bc418479efeebcc78`.

Original G0 geometry/report/DXF and the separately reconciled G1 geometry/request/result/envelope are included in the artifact. The per-file SHA-256 index is in `artifact-manifest.json`.

**Scope limit:** G2-11 is PASS only for this fixed ARC diagnostic case. It does not establish arbitrary customer CAD generation, production tolerance approval, vendor stock certification, visual acceptance or production release. Overall G2 remains NOT VERIFIED.
