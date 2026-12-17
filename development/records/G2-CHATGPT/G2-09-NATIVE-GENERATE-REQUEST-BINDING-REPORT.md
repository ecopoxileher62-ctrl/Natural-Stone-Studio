# G2-09 — Native CAD → G1 Generate-Request Contract Binding

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Issue: #61  
PR: [#70](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/pull/70)  
CI: [Run #49729069166](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49729069166)  
Commit: `d97af78393b188c74721a35f71ccea6215a911c8`

Status: **G2-09 DONE / PASS (G1 generate-request contract only). Overall G2 remains NOT VERIFIED; G3 remains BLOCKED.**

## 1. Purpose

G2-07 already validated four original native CAD boundaries through the local G1 `validate_boundary` worker. G2-09 closes the next request-contract gap: the same verified native CAD sources must also form complete, schema-valid G1 `generate` request envelopes.

This is request construction and validation only. It does not execute the G0 generator or claim a production generate worker exists.

## 2. Contract defect found and corrected

The G1 `generation-request.schema.json` requires `style.profile_id` to be a UUID. The previous G0 diagnostic adapter copied the human-readable style key (for example `A`) into that field. Earlier dynamic-request tests used `Draft202012Validator` without `FormatChecker`, so the invalid UUID format was not detected.

Correction:
- Derive a deterministic UUIDv5 profile ID from the verified original `source_image_sha256`.
- Preserve the actual image SHA-256 in the dedicated `style.source_image_sha256` field.
- Validate dynamic generation-request payloads and engine request envelopes with JSON Schema `FormatChecker`.
- Validate G1 generation results with `FormatChecker` as well.

No G1 schema was changed.

## 3. Four original native CAD requests

For ARC, SPLINE, bulge and hole fixtures, the adapter:
1. Re-resolves the original CAD bytes from the archived source ZIP and verifies their SHA-256.
2. Reuses original source entity handles/types/layers and source parameter spans.
3. Reuses the exact per-chord native source mappings produced by G2-07.
4. Builds a complete G1 `generate` operation payload with `diagnostic_only=true`.
5. Binds `boundary.source_asset_sha256` to the original CAD SHA and `style.source_image_sha256` to the verified G0 style-image SHA.
6. Builds the RFC 8785 request digest and validates the outer G1 engine request envelope.
7. Validates both the operation payload and envelope with `FormatChecker`.

All four cases pass. The source mapping counts remain ARC 144, SPLINE 311, bulge 237 and hole 482. No synthetic boundary is used for these four requests.

## 4. Runtime boundary

The local worker still advertises only `capabilities` and `validate_boundary`. It explicitly rejects a `generate` execution request with `OPERATION_NOT_SUPPORTED`. This is deliberate: a schema-valid request is not proof of an implemented production generator runtime.

The diagnostic requests contain no verified supplier stock specification. The worker does not invent stock height, vendor identity, usable stock dimensions or kerf/allowance. No G0 generator was invoked and no generated layout/result was fabricated.

The G1 generation-result contract remains separately exercised by the 120m² diagnostic adapter, with synthetic provenance explicitly marked and all production QA gates NOT VERIFIED.

## 5. CI verification

GitHub Actions Run #49729069166 — **SUCCESS**:
- G2 regression suite: **90/90 PASS** in 59.791 seconds.
- G1 schema validation: PASS.
- Governance integrity: PASS.
- Recovery integrity: PASS (CRC; 223 source-manifest entries; 64 wheel package files).
- Governance unit tests: **30/30 PASS** in 2.795 seconds.
- Named attribution: **34 update logs / 72 changed paths PASS**.

The run includes the strict UUID/source-image binding regression and the four native CAD generate-request envelope validations.

## 6. Disposition

- **G2-09: DONE / PASS** for native CAD → G1 generate-request contract binding.
- **Production G1 generate runtime: NOT VERIFIED / NOT IMPLEMENTED.**
- **G2 overall: NOT VERIFIED.**
- **G3: BLOCKED.**

Next G2 work must implement a real G0 execution adapter with content-addressed source asset resolution, deterministic count/stock mapping and G1 generation-result conversion. It must use the frozen G0 generator without modifying it, and it must fail closed when original source assets, approved tolerance policy or real stock specifications are absent.
