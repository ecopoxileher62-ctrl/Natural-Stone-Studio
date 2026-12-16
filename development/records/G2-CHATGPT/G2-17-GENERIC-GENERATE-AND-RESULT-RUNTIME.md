# G2-17 — Generic managed CAD → frozen G0 → G1 result runtime

Date: 2026-12-16 (UTC)
Owner: ChatGPT / Chat
Session: `G2-17-CHAT-20261216`
Issue: #61
PR: #70 (Draft)
Branch: `chatgpt/g2-core-20261216-r2`
Implementation head: `28677ef57e6e346c10d60790ce1461e3c46a2c5f`

## Result

<badge>DONE — diagnostic software scope</badge>

The generic managed-source runtime now resolves exact manifest-pinned `source_cad` bytes, independently reopens and validates native entities/spans/parameter intervals/chord bounds, checks frozen G0 parser compatibility, derives piece count from frozen G0 style density, invokes G0 exactly once, converts the actual geometry/report to G1 v1.0, and verifies schema, topology, unique seams, area/grade conservation and request/result correlation.

The immutable G2-11/G2-12 fixed-fixture path remains separate. No G0 source or G1 v1.0 schema was changed. Generic requests cannot fall back to frozen fixture archives. Production remains fail-closed.

## Managed one-shot A — ARC-derived asset

CI: [Run #49834115522](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49834115522)  
Artifact: [G2-17 ARC managed-source ZIP](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49834115522/artifacts/17015883819)

- Artifact ID 17015883819; 423,677 bytes; ZIP SHA-256 `49ad17002644a9167c37d93618245d5d5aace734f1e83288315b8208e297cb9f`.
- Managed source SHA-256: `b8349f7bd1ea743eeef0f4ea05ee15a9cd36ee803fca2a6beab4c10e85fcc380`.
- Pinned asset manifest SHA-256: `9f6ed915d9356d42f4bd26aa9a7753eeb62b3a0007707161d2e2430155aeb79e`.
- One G0 invocation, 3.223s; style A, seed43, frozen-density count38, diagnostic net1170×570.
- G0: 38 faces, 119 edges, 90 shared seams, 29 boundary edges, four-way 0, area error 0 mm², overlap (9.313225746154785	imes10^{-10}) mm².
- G1: 38 faces, 247 nodes, 90 unique two-sided seams, 194 boundary segments; semantic topology and grade-area conservation PASS.
- Source mapping: 173 mappings, span/mapping coverage PASS; maximum native chord error 0.004945566673mm (limit 0.005mm); endpoint error (2.05	imes10^{-12})mm.
- Boundary reconciliation: 29 nodes adjusted; maximum movement 0.004927760179mm (limit 0.005mm).
- G1 face IDs are unique. Design/fabrication/delivery QA correctly remain NOT VERIFIED.
- Independent artifact audit verified every hash listed in the run manifest.

The first ARC run's Actions workflow ended with an attribution-only failure because the two new source/test paths were not yet in a signed update log. Its G2 tests and 30 governance tests had passed; this governance defect was repaired in the following successful run.

## Managed one-shot B — HOLE-derived asset with one contained hole

CI: [Run #49835402064 — SUCCESS](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49835402064)  
Artifact: [G2-17 managed HOLE ZIP](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49835402064/artifacts/17017652629)

- Artifact ID 17017652629; 742,670 bytes; ZIP SHA-256 `dff675df6fb37393f8ffc7a668ae2e6110cb7c37e2ea47cfda6dc391952abc26`.
- Managed source SHA-256: `8f42424acaf13a48d1ac645342bc7eaa7be62ad2ffca16486e5a549ac947d20b`.
- Pinned asset manifest SHA-256: `6cb22d37be69d0fbfe7ac2461d35dddfdb90a0046fc1fc841e26f4afe63da355`.
- Source: exactly one connected region and one contained hole; source entity count 2, native span count 5.
- One G0 invocation, 5.259s; style A, seed43, frozen-density count39, diagnostic net1170×570.
- G0: 39 faces, 140 edges, 87 shared seams, 53 boundary edges, four-way 0, area error 0 mm², overlap 0 mm².
- G1: 39 faces, 728 nodes, 87 unique two-sided seams, 680 boundary segments; semantic topology and grade-area conservation PASS.
- Source mapping: 650 mappings, source span/mapping coverage PASS; maximum native chord error 0.004730029498mm (limit 0.005mm); endpoint error (3.22	imes10^{-13})mm.
- Boundary reconciliation: 53 nodes adjusted; maximum movement 0.004721868387mm (limit 0.005mm).
- All 39 face IDs are unique; G1 `number_class` fields are W/M/S (30/7/2). This is engine-result identity/classification, not final printed CAD label layout.
- Design/fabrication/delivery QA correctly remain NOT VERIFIED.
- Independent artifact audit verified every hash listed in the run manifest, the managed source bytes, result payload digest and correlated completed terminal.

## CI and governance

Run #49835402064 completed SUCCESS on head `28677ef57e6e346c10d60790ce1461e3c46a2c5f`:

- G2 suite: 173 tests OK (1 optional immutable-artifact skip), 166.638s.
- All seven G2-17 tests passed, including the one-hole managed G0→G1 run and four fail-closed cases.
- G1 schema validation PASS.
- Governance integrity PASS.
- Recovery integrity PASS.
- Governance tests: 30/30 PASS.
- Attribution: 66 named update logs / 171 changed paths PASS.
- Managed-source evidence artifact uploaded successfully.

Routine CI must not replay either managed one-shot. The workflow now sets `NSS_G2_17_RUN_ONE_SHOT=0`; the three positive one-shot assertions are skipped on future routine runs while the four negative/fail-closed tests remain active. The two successful artifacts are retained in GitHub Actions.

## Scope boundary and remaining blockers

G2-17 is complete for the supported diagnostic runtime: one connected region with optional contained holes, supported native 2D DXF entities, millimetre source coordinates, complete native source mappings, and one-shot G0→G1 conversion. The two tests use metadata-only reserialized copies of archived ARC and HOLE diagnostic sources, not a broad visual generality test over arbitrary CAD shapes. Disjoint multi-region and 3D entities remain explicitly unsupported and fail closed.

Production remains NOT VERIFIED because:
1. Exact original A-120m²-seed23 CAD input/provenance is still missing.
2. Genuine supplier-issued stock specification including height is still missing.
3. Nine production tolerance values remain candidate/not approved.

Therefore overall G2 remains NOT VERIFIED and G3 remains BLOCKED. No user visual or construction-function acceptance is being claimed from these engine diagnostic tests.
