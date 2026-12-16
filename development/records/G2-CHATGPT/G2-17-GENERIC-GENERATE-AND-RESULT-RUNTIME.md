# G2-17 — Generic managed CAD → frozen G0 → G1 result runtime

Date: 2026-12-16 (UTC)
Owner: ChatGPT / Chat
Session: `G2-17-CHAT-20261216`
Issue: #61
PR: #70 (Draft)
Branch: `chatgpt/g2-core-20261216-r2`
Base HEAD: `d52b2eeb3d65b3e2d0ae49727eb1b404b33490f2`

## Scope

Continue G2-17 only. Do not reopen morphology research, regenerate ABCDE, modify the frozen G0 generator, or change G1 v1.0 schemas.

Target path:
1. Resolve exact SHA-pinned managed `source_cad` bytes through the trusted host-configured manifest resolver.
2. Independently rebuild the source-only G1 boundary from the original native DXF and verify complete native entity/span/segment mapping.
3. Bind one explicit G0 A–E style profile by its original image SHA and UUIDv5 profile ID.
4. Derive piece count deterministically from the frozen G0 A–E area-density table; never accept a caller-supplied count as authoritative.
5. Invoke the frozen G0 generator exactly once and preserve stdout/stderr, geometry, report, DXF and source bytes.
6. Convert the actual G0 output into G1 v1.0 generation-result and verify schema, semantics, topology, unique shared seams, area conservation, boundary mapping coverage, RFC 8785 request/result binding and correlated terminal lifecycle.

## Bounded diagnostic experiment

- One supported managed DXF outside the four historical fixture hashes.
- Style A; seed 43.
- One deterministic piece count from the frozen G0 density planner.
- Historical 1170×570 mm net only for diagnostic mode.
- Exactly one G0 invocation; 90-second timeout; no retries, seed sweep or parameter scan.
- Candidate precision values may be exercised only in diagnostic mode and remain unapproved.
- Production requests must fail closed before generator invocation unless the original 120 m² CAD provenance, genuine supplier stock specification and all nine approved tolerance values are present.

## Verified starting facts

- G2-16 generic source CAD ingestion and worker-side source re-evaluation passed its stated scope on CI #49793181191.
- The existing G0→G1 generator runtime is still restricted to four immutable diagnostic source hashes and fixed A/43/count/net combinations. It is not yet a generic managed-CAD generation path.
- Existing G2-11/G2-12 fixed-fixture generation tests remain the regression baseline; preserve them.
- Current-head CI #49826918820 ran the G2 generation regressions successfully, but failed later in `tools/verify_governance.py` with `FAIL: 'inputs'` because the G2-17 action record omitted its required `inputs` field. This checkpoint adds that missing field.

## Current status

**G2-17 IN PROGRESS — NOT PASS.** At this checkpoint no arbitrary managed DXF has been passed through G0 and no generic G1 result has been verified. No claim of production readiness is made.

## Immediate next implementation

Add a separate generic diagnostic execution path (or safely generalize the existing runtime without weakening the fixed-fixture allowlist). Pass the configured managed resolver into preflight and exact byte resolution. Use the generic G1 source mapping as the immutable boundary; reopen/recompute it in the worker. Preserve the fixed-fixture path unchanged. Add one synthetic-but-real DXF source asset in a test-local manifest store and one positive end-to-end case, plus negative tests for absent resolver, unknown/ambiguous SHA, wrong asset kind, changed bytes, unapproved production tolerance, missing vendor stock evidence, invalid geometry, generator failure and tampered result mapping. Every negative production gate must prove zero G0 invocation.

## Known blockers beyond this diagnostic task

- Exact original CAD/source provenance for A-120m²-seed23 remains NOT RECOVERED.
- No genuine supplier-issued stock specification / verified height evidence is registered.
- All nine production precision/tolerance values remain candidate_not_approved.
- Consequently overall G2 remains NOT VERIFIED and G3 remains BLOCKED.

## Validation status

- No new local execution claimed: this endpoint's container could not resolve GitHub for a full clone, so repository test execution must be evidenced by GitHub Actions on the pushed commit.
- Current-head governance failure root cause is identified precisely and the missing action inputs are being restored.
- Technical self-review only; no independent second developer review.
