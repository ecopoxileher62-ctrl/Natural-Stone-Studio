# G2-14 — Manifest-pinned nss-asset resolver core

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Issue: #61 · Draft PR: #70  
Branch: `chatgpt/g2-core-20261216-r2`  
Code/test head: `2c6db1af6d826036a4cfb52a8a893ecc0118ac28`  
CI: **PASS** — run #49788069204

## 1. Scope and decision

Implemented an offline, manifest-pinned managed asset resolver and connected it to the G2 fabrication input gate. This closes the **resolver-core software gap**, not the production asset-store integration or supplier verification gate.

## 2. Resolver security contract

Module: `research/g2_chatgpt/vendor_asset_resolver.py`

- Requires a 64-hex manifest SHA-256 pin supplied by trusted host configuration; a request cannot choose its own trust anchor.
- Reads a strict v1.0 JSON manifest with duplicate-key rejection and unique URI/path entries.
- Accepts only canonical `nss-asset://` URIs; rejects HTTP(S), file URI, credentials, ports, query, fragment, percent encoding, malformed authorities and traversal segments.
- Manifest paths must be canonical relative POSIX paths; absolute paths, drive paths, backslashes, dot segments and symlinks are rejected.
- Resolves only registered asset URIs and enforces expected asset kind.
- Opens only regular, non-empty files under the configured root, with a 50 MiB default size cap.
- Recomputes the asset SHA-256 from the exact bytes and compares it to both the pinned manifest entry and caller's expected digest.
- No network fetch, shell invocation or arbitrary path lookup exists.

Manifest entry fields: `uri`, `relative_path`, `sha256`, `media_type`, `asset_kind`. Vendor evidence uses `asset_kind=supplier_stock_specification`.

## 3. Fabrication-gate integration

`assess_fabrication_request` now accepts a configured `vendor_asset_resolver`, resolves the exact document bytes for each stock evidence URI and passes those bytes through the existing independent SHA-256 check. Resolver failures are retained as `vendor_source_asset_resolution_failed` and the stock/vendor gate remains **NOT VERIFIED**. Raw-byte injection and resolver use cannot be mixed in one call.

The resolver does not certify supplier authenticity. A matching hash proves byte identity only. `verification_status`, supplier identity, specification code and approval must still be verified by the responsible organization against the real document.

## 4. Tests and CI

- Resolver security tests: 13.
- Fabrication integration tests: 3 new tests.
- Full G2 suite: 143 tests, 142 passed, 1 skipped.
- The single skip is the optional exact archived-Actions-ZIP regression because the immutable four ZIPs are not vendored in the repository; their IDs and SHA-256 remain recorded in G2-13C.
- Governance suite: 30/30 passed.
- G1 schema validation: PASS.
- Governance integrity: PASS.
- Recovery verification: PASS.
- Attribution: 58 named update logs cover 152 changed paths.
- GitHub Actions run: https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49788069204

First run #49787350973 executed all 143 G2 tests successfully (142 pass, 1 optional skip) and all governance/schema/recovery checks passed, but attribution failed because the two newly added resolver source paths had no named update log. A new log was appended without editing historical logs. The complete current-head workflow #49788069204 then passed.

## 5. Explicit non-claims and remaining blockers

- No real application-managed asset store or host configuration is connected yet. The host must supply a trusted manifest SHA pin and managed root.
- No genuine supplier-issued stock specification or original document bytes have been obtained. The resolver cannot prove supplier authenticity or that a document's dimensions are correct.
- Exact A-120m2-seed23 original input CAD and same-run manifest remain NOT RECOVERED.
- Nine production precision tolerances remain `candidate_not_approved`.
- G2 production readiness remains **NOT VERIFIED / BLOCKED**; G3 remains **BLOCKED**.

Two additional Library archives remain inaccessible to raw-byte reading:
- `NSS-20261208-irregular-evidence-and-derived-CAD.zip` — 6,696,613 bytes.
- `NSS-AB-historical-source.zip` — 1,019,000 bytes.

The Files service denied raw-byte materialization and full read for those archives. Their contents have not been inferred or marked inspected.

## 6. Next G2 task

G2-15: extend the same manifest-pinned asset mechanism to `asset_kind=source_cad`, resolve arbitrary original user CAD by exact SHA and bind it to G0 execution preflight. Preserve the four immutable ARC/SPLINE/bulge/hole diagnostic fixtures, frozen G0 generator and G1 v1.0 schemas. Do not run new ABCDE or seed sweeps.

Production closure still requires the original seed23 CAD/same-run manifest, a genuine supplier specification and its bytes, actual app asset-store configuration, and evidence-backed approval of all nine production tolerances.
