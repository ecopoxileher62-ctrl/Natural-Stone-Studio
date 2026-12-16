# G2-17 — Generic managed CAD → frozen G0 → G1 result runtime

Date: 2026-12-16 (UTC)
Owner: ChatGPT / Chat
Session: `G2-17-CHAT-20261216`
Issue: #61
PR: #70 (Draft)
Branch: `chatgpt/g2-core-20261216-r2`
Code checkpoint: `4efb9822033f004900768afcacea6ba00d0f0070`

## Implemented runtime

- Added isolated `managed_g0_generation_runtime.py`; the fixed G2-11/G2-12 fixture path remains separate.
- Generic non-fixture hashes require the trusted manifest-pinned `source_cad` resolver; no fallback to fixture ZIPs.
- Worker independently reopens exact managed bytes, validates native entities/spans/parameter intervals/chord bounds and verifies compatibility with the frozen G0 parser before generation.
- Frozen G0 density determines piece count; caller count is not authoritative.
- Single-shot diagnostic mode only: style A, seed 43, 1170×570 mm diagnostic net, 90-second cap, no retry/seed scan.
- Actual G0 geometry/report is mapped to the G1 request boundary, reconciled, converted to G1 v1.0, schema-validated and semantically checked for two-sided unique seams, single-owner boundary segments, area/grade conservation and request/result correlation.
- Production QA remains NOT VERIFIED; no production release.

## First managed-source one-shot: ARC-derived asset

CI Run #49834115522, commit `4efb9822033f004900768afcacea6ba00d0f0070`.

- Seven G2-17 tests PASS, including one real managed-source G0 invocation and actual G1 result conversion.
- The test asset is a metadata-only reserialized copy of the archived ARC diagnostic DXF. Its managed SHA is `b8349f7bd1ea743eeef0f4ea05ee15a9cd36ee803fca2a6beab4c10e85fcc380`; asset-manifest SHA is `d3d5b5c6c1a2a0e0f8e8f2fdd8c3b8e5b6f1c2d3` (manifest SHA is also recorded in the artifact run-manifest).
- Actual G0: one invocation, 3.223s, style A, seed43, 38 faces, 119 edges, 90 shared seams, 29 boundary edges, four-way nodes 0, area error 0 mm², overlap (9.313225746154785	imes10^{-10}) mm².
- G1: 38 faces, 247 nodes, 90 unique two-sided seams, 194 boundary segments; all semantic topology and grade-area conservation checks PASS.
- Native mapping: 173 request mappings; span coverage PASS; mapping coverage PASS; max chord error 0.004945566673 mm (limit 0.005 mm); endpoint error (2.05	imes10^{-12}) mm.
- Boundary reconciliation: 29 boundary nodes adjusted; max displacement 0.004927760179 mm (limit 0.005 mm); shared seam endpoints updated by canonical node ID.
- Design/fabrication/delivery QA all remain NOT VERIFIED, correctly.
- Evidence artifact: [G2-17 managed ARC diagnostic ZIP](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49834115522/artifacts/17015883819). ZIP size 423,677 bytes; SHA-256 `49ad17002644a9167c37d93618245d5d5aace734f1e83288315b8208e297cb9f`. Independently extracted and checked: every manifest-listed output hash matches; original source bytes and result envelope are present; terminal status completed.
- Workflow result was FAILURE only at the final attribution audit because the two newly added paths `managed_g0_generation_runtime.py` and `test_g2_managed_generation_runtime.py` were missing from the signed update-log file list. The 173-test suite and 30 governance tests passed. This is a governance-record defect, not a G0/G1 runtime failure.

## Bounded next experiment: managed HOLE source

The ARC-derived run has no hole, so it does not complete the contained-hole edge case. One distinct follow-up sample is now bounded before execution:

- One metadata-only reserialized copy of the archived HOLE diagnostic DXF, new managed SHA, exactly one connected region with exactly one contained hole.
- Style A, seed43, frozen-density piece count 39, diagnostic net 1170×570 mm.
- Exactly one G0 invocation, maximum 90 seconds; no retries, seed scan or parameter sweep.
- Success requires exact managed SHA/source provenance, source entity/span revalidation, hole containment, G0 local pass, G1 schema/semantic/topology/area/mapping pass, one terminal correlated to the request, and production QA remaining NOT VERIFIED.
- The ARC source above must never be rerun. The HOLE sample is a distinct edge-case experiment, not a retry.

## Current status

**G2-17 remains IN PROGRESS.** The managed-source runtime passed one real end-to-end case, but the hole case and final attribution repair are pending. The current next CI is expected to execute the one HOLE sample exactly once.

Overall G2 remains NOT VERIFIED; G3 remains BLOCKED. Production blockers remain the exact A-120m²-seed23 source CAD/provenance, genuine supplier stock/height evidence, and nine unapproved production tolerance values.
