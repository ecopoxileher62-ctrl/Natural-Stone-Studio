# G2-15 — Managed source-CAD exact-SHA resolution and G0 preflight binding

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Issue: #61 · Draft PR: #70  
Branch: `chatgpt/g2-core-20261216-r2`  
Code/test head: `ecf935db84220eb614f418e4be511fc0d7af3109`  
CI: **PASS** — run #49789643718

## 1. Delivered

Extended `NSSAssetResolver` with exact-SHA lookup constrained by an explicit asset kind:

- `resolve_asset_by_sha256(expected_sha256, expected_asset_kind="source_cad")`
- `resolve_bytes_by_sha256(...)`

The lookup requires exactly one registered URI with the requested digest and asset kind. Unknown digests, wrong asset kinds and ambiguous same-digest entries are rejected. The returned bytes are still re-read and SHA-256 checked against the pinned manifest entry and requested digest.

Integrated the managed resolver into `g0_execution_plan.py`:

- `resolve_source_asset(..., asset_resolver=...)`
- `read_source_asset_bytes(..., asset_resolver=...)`
- `plan_g0_execution(..., source_asset_resolver=...)`

When a managed resolver is supplied, it is authoritative. A missing or invalid source does **not** fall back to the frozen G0 fixture archives. When no resolver is supplied, the existing frozen-archive behavior remains unchanged.

## 2. Tests and CI

Added 3 resolver tests and 4 G0 preflight tests covering:
- exact source SHA and `source_cad` asset-kind binding;
- wrong asset-kind rejection;
- ambiguous same-SHA rejection;
- exact original-byte read and SHA recheck;
- G0 preflight use of the managed asset reference;
- no fallback to frozen fixture archives when a managed resolver is supplied.

Final CI: https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49789643718

- G2 suite: 150 tests, 149 passed, 1 optional immutable-artifact test skipped.
- Governance suite: 30/30 passed.
- G1 schema validation: PASS.
- Governance integrity: PASS.
- Recovery verification: PASS.
- Attribution: 60 named update logs cover 157 changed paths.

CI re-executed the existing fixed G2-11/G2-12 diagnostic generation matrix. G2-15 itself did not invoke the G0 generator, regenerate ABCDE or run a new seed sweep.

## 3. Explicit limits

This work package verifies source-byte identity and G0 preflight source binding only. It does **not** implement arbitrary DXF entity parsing, reconstruct generic G1 boundaries, or generate paving for arbitrary CAD. The native worker still independently verifies only the four immutable ARC/SPLINE/bulge/hole fixtures.

No G0 generator, G1 v1.0 schema, or frozen diagnostic fixture was changed. G2 production remains **NOT VERIFIED / BLOCKED**; G3 remains **BLOCKED**.

## 4. Remaining production blockers

- Exact A-120m2-seed23 original input CAD and same-run manifest: NOT RECOVERED.
- Genuine supplier-issued stock specification and original bytes: NOT RECOVERED.
- Live application-managed asset root and trusted host manifest pin: NOT CONNECTED.
- Nine production precision tolerances: `candidate_not_approved`.

Two Library ZIPs remain inaccessible to raw-byte reading:
- `NSS-20261208-irregular-evidence-and-derived-CAD.zip` — 6,696,613 bytes.
- `NSS-AB-historical-source.zip` — 1,019,000 bytes.

## 5. Next task: G2-16

Build general native DXF ingestion and G1 source mapping for managed `source_cad` assets. Support source entities/parameter domains, closed outer rings, holes and normalized segment mappings for supported DXF entity types; independently re-open and hash-check original bytes; reject open, self-intersecting, duplicate, ambiguous or unsupported topology. Keep the frozen G0 generator, four fixed diagnostic fixtures and G1 v1.0 schemas unchanged. Validation/mapping only; no generator invocation or production tolerance promotion.
