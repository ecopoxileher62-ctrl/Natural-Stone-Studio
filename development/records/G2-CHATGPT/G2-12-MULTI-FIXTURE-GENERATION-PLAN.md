# G2-12 — four-fixture native CAD G0→G1 diagnostic generation

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Issue: #61  
PR: #70  
Branch: `chatgpt/g2-core-20261216-r2`  
Depends on: G2-11 PASS (fixed ARC diagnostic generation/result conversion)

## 1. Goal

Extend the G2-11 fixed diagnostic generation path from ARC only to the four existing immutable G0-LIVE-REGION native CAD fixtures:

- ARC
- SPLINE
- bulge
- hole

This is a bounded runtime-coverage task. It is **not** a new paving algorithm, a style comparison, an ABCDE regeneration, a visual acceptance exercise or a production release.

## 2. Frozen execution matrix

All cases use the same fixed diagnostic style and seed. No case may retry or search for another seed.

| Fixture | Original CAD SHA-256 | Style | Seed | G2-10 preflight piece count | Diagnostic net |
|---|---|---|---:|---:|---|
| ARC | `c70e1f0f650975ea86ce1889e54f1e3fc47b80bfed29128f61f711940ffa8837` | A | 43 | 38 | 1170×570 mm |
| SPLINE | `1bc2532ddcec3a89d3d4721c19a4269d0458fa294f20b0c2f6f70e6e63b1db87` | A | 43 | 37 | 1170×570 mm |
| bulge | `b32bcf447b31c89d9712c3dbb7f4492245cae195c39911d91db94163d3067b61` | A | 43 | 39 | 1170×570 mm |
| hole | `7ed6b68bac0a855be42d5628d6435e1bcd0cdc748848317227728a29d100cd48` | A | 43 | 39 | 1170×570 mm |

The counts are deterministic G2-10 preflight candidates, not approved production count policy. They must be used exactly as listed for this diagnostic run. If a local G0 gate fails, record the failure; do not silently alter count, net, profile or seed.

## 3. Execution rules

1. Resolve each original CAD input by exact SHA-256 from the frozen G0 archive and reopen it inside the worker.
2. Independently rebuild the source-only G1 request boundary, transform, native spans and per-chord mappings.
3. Invoke the frozen G0 `curve_trial.py --worker` entry exactly once for each fixture.
4. Require G0 local report pass, zero four-way/near-four-way junctions, zero material overlap and area conservation.
5. Map fresh G0 boundary intervals onto immutable G1 request mappings; each request interval must be covered exactly once.
6. Reconcile the G1 result geometry to the exact request ring through canonical boundary node IDs, updating every incident shared-seam endpoint.
7. Require the boundary-node movement to stay within the request chord-error bound.
8. Validate the G1 generation-result schema, source mappings, face cycles, shared seams, area/coverage/overlap, request digest and exactly-one terminal job lifecycle.
9. Upload a separate complete evidence artifact for each fixture and preserve all failure outputs.

## 4. Prohibited

- No seed scan, retry, recovery seed or random fallback.
- No ABCDE regeneration, style matrix or visual comparison.
- No edits to frozen G0 generator source, G0 profiles, original style images or historical G0 output.
- No use of the M9-07 rectangular 120sqm CAD as a substitute for the missing A-120m2-seed23 source.
- No promotion of candidate tolerances or the 1170×570 historical net to production values.
- No vendor stock height, thickness, kerf or allowance may be invented.
- No G3 implementation or production release declaration.

## 5. Acceptance

G2-12 is DONE/PASS only when all four fixture cases:
- invoke G0 exactly once with the exact frozen SHA/style/seed/count/net;
- pass G0 local quality gates;
- produce a G1 result that passes frozen JSON Schema and full semantic/source-mapping validation;
- pass request-ring boundary reconciliation, face closure, unique two-sided seams, single-owner boundary segments and area/coverage/overlap checks;
- bind result envelope to the actual RFC 8785 request digest and exactly one terminal job event;
- preserve original G0 files separately from the reconciled G1 geometry;
- have retrievable CI artifacts with per-file SHA-256 manifests;
- pass the full G2 regression, G1 schema, governance, recovery and attribution workflows.

Any fixture failure remains visible and blocks G2-12 completion. No result from this task changes production readiness.

## 6. Known independent blockers

- The original CAD input for archived `A-120m2-seed23` (16,766×7,153 mm output dimensions) is still NOT RECOVERED. A separate 12,000×10,000 mm M9-07 rectangular source was found in the 2026-12-08 handoff archive; it is not a substitute.
- Nine production tolerance fields remain candidate/not approved.
- Real vendor stock specification and positive `height_mm` evidence remain missing.
- Production design/fabrication/delivery QA remain NOT VERIFIED.

G2-12 only expands diagnostic generation coverage. Overall G2 remains NOT VERIFIED and G3 remains BLOCKED until all stage gates are independently closed.
