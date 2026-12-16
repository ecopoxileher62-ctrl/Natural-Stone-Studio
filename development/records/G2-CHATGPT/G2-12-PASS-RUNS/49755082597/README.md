# G2-12 optimized native-sampler run — 49755082597

Run [#49755082597](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49755082597) tested commit `00e8a2f788a1f9e3cd4b1a374514a9600647d08b`.

**G2 regression: 119/119 PASS.** G1 schemas, full result semantics, source mapping coverage, request/result digest binding, source-only boundary reconstruction and boundary reconciliation passed for ARC, SPLINE, bulge and hole. Governance integrity and recovery integrity passed. Governance tests passed 30/30. The G2-12 generation tests, G1 validation, governance and recovery steps passed, but the workflow failed only at the attribution audit because five historical evidence files were missing from prior update-log file lists. This run is retained as a superseded pre-correction CI record; the correction was validated by the later complete SUCCESS run #49756121762.

All four G0 generators ran exactly once, returned code 0 and passed local gates. All four G1 results passed:
- ARC: 38 faces; 90 seams; 29 boundary edges; 173 request mappings → 194 result segments; max source chord error 0.00494557 mm; max boundary-node movement 0.00492776 mm.
- SPLINE: 37 faces; 87 seams; 37 boundary edges; 393 mappings → 414 segments; max source chord error 0.00373551 mm; max boundary-node movement 0.00233079 mm.
- bulge: 39 faces; 93 seams; 32 boundary edges; 308 mappings → 329 segments; max source chord error 0.00494557 mm; max boundary-node movement 0.00462637 mm.
- hole: 39 faces; 87 seams; 53 boundary edges; 650 mappings → 680 segments; max source chord error 0.00473003 mm; max boundary-node movement 0.00299805 mm.

All values are below the unchanged 0.01 mm boundary movement/chord policy. Every result has unique two-sided shared seams, single-owner boundary segments, conserved face area, full native source-span coverage, and request-ring equality. The 0.005 mm source-only request target is met. All design/fabrication/delivery QA remain NOT VERIFIED; no fixture is production-ready or released.

The four exact CI artifacts and run-manifest hashes for this pre-correction run are indexed in `artifact-manifest.json`. The attribution correction and final full workflow passed in Run #49756121762; see `../49756121762/README.md`. Overall G2 remains NOT VERIFIED and G3 remains BLOCKED.
