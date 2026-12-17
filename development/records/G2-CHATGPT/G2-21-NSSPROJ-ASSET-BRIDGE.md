# G2-21 — APP-01 .nssproj to G2 manifest-pinned managed asset bundle

Date: 2026-12-17  
Owner: ChatGPT / Chat  
Issue: #61  
Branch: `chatgpt/g2-core-20261216-r2`  
Starting head: `0ab2ae79f1389d756e74d1ea09b9859f48dac0e8`  
Status: **PASS — CI #865 SUCCESS**

## 1. Why this package exists

G2-20 provides a real local-worker process adapter, but the desktop application A1+A2 branch is separate and still uses MockEngineAdapter. G2 needs a safe bridge from the actual APP-01 project package to the existing manifest-pinned offline `NSSAssetResolver`, without trusting project QA claims or request-supplied paths/pins.

Read-only APP-01 source audit is against `app/APP-01-a1-a2` @ `815342e25663b4567033a1793e0da497a4ec8002` (PR #66, open/unmerged). Its current `.nssproj` ZIP profile contains `manifest.json`, `project.json`, `history/journal.jsonl`, and immutable source assets under `source/cad/` and `source/references/`. Its `SourceAsset.kind` values are only `cad` and `reference`. Stock specifications are JSON metadata and have no linked supplier-document asset ID.

## 2. Implementation

Added:

- `research/g2_chatgpt/nssproj_asset_bundle.py`
- `research/g2_chatgpt/test_nssproj_asset_bundle.py`

`NSSProjectAssetBundle` is a context-managed, read-only parser for the current APP-01 package v1.0. It does not import APP-01 code and does not write to the APP-01 branch.

### Package integrity gates

- Requires a regular `.nssproj` file; rejects a symlink input path.
- Validates ZIP CRC, duplicate member names, normalized path collisions, path traversal, absolute/backslash paths, symlinks, special files, unexpected members/directories, compression-ratio abuse and bounded uncompressed/asset sizes.
- Parses `manifest.json`, `project.json` and JSONL journal with duplicate-key rejection.
- Requires the exact current APP-01 project/manifest v1.0 field sets and directory contract.
- Requires project/manifest identity, revision, units and timestamps to agree.
- Requires manifest asset inventory to exactly equal `project.source_assets`; rejects duplicate IDs/paths and unlisted source files.
- Verifies every asset's immutable flag, kind, path, media type, byte size and SHA-256 against actual ZIP bytes.
- Verifies every boundary references a CAD asset; every style entry references a reference asset with matching SHA; every region references existing boundary/style/stock IDs; and the journal file equals the project snapshot journal.
- Accepts DXF only for G2 native CAD; DWG is rejected rather than silently converted.

### G2 managed resolver bridge

- Copies verified bytes into a context-scoped temporary content-addressed root.
- Maps verified CAD assets to `source_cad`; image references attached to style entries to `style_image`; other references to `unclassified_reference`.
- Deduplicates identical content by `(asset_kind, sha256)`.
- Writes deterministic `asset-manifest.json` and computes its SHA-256 inside the host-side bridge. The resulting root and pin can be passed to `G2WorkerProcessAdapter(asset_root=..., asset_manifest_sha256=...)`. The request cannot supply or override the pin.
- The temporary root is removed when the context manager exits.

### Style and supplier evidence

- APP-01's random/unlearned style profile ID is not trusted or reused.
- A style entry maps to a G0 frozen profile only if its verified source image SHA matches the frozen A-E profile registry and its profile ID is the deterministic UUIDv5 derived from that SHA.
- The profile version is fingerprinted from the exact frozen `profiles.json` bytes.
- Custom/unlearned images fail closed with `STYLE_PROFILE_NOT_FOUND`; no new style learning is claimed.
- A non-image reference is not treated as a style image.
- APP-01 StockSpec fields are returned only as metadata. The bridge does not infer supplier authenticity or link an unassociated PDF to a stock spec. Each stock row remains `SUPPLIER_DOCUMENT_NOT_VERIFIED`.
- Package QA and engine-port claims are explicitly returned as `UNTRUSTED_METADATA`; production generation remains BLOCKED.

## 3. Focused tests

15 tests cover:
1. Valid .nssproj package builds a pinned resolver root and resolves exact CAD bytes.
2. Exact repository A reference image maps to frozen G0 style A, not the APP random profile ID.
3. Custom/unlearned style image fails closed.
4. Asset-byte SHA mismatch rejection.
5. Manifest/project asset inventory mismatch rejection.
6. Duplicate ZIP member rejection.
7. Path traversal rejection.
8. ZIP symlink rejection.
9. Unlisted source member rejection.
10. Normalized path collision rejection.
11. Unsupported source asset kind rejection.
12. Package QA/Mock engine claims remain untrusted.
13. Journal/project snapshot mismatch rejection.
14. Temporary asset root is removed after context exit.
15. A PNG whose declared media type incorrectly says WebP is rejected.

The CAD bytes are a minimal package-integrity fixture, not a production geometry sample. The style image used in the positive mapping test is the exact repository A original. No geometry generation is run.

## 4. Explicit limits

- This is a G2-side package/asset bridge, not an APP-01 UI integration. APP-01 PR #66 remains open/unmerged; no APP-01 files were changed.
- The current APP package supports only `cad` and `reference`; it does not have a typed supplier-spec or tolerance-evidence source asset. Hash verification proves byte identity, not supplier authenticity.
- The bridge does not create a production tolerance policy or approve any of the nine production tolerance values.
- It does not learn arbitrary user styles; only frozen G0 A-E hashes are accepted.
- Exact A-120m2-seed23 original source CAD/same-run manifest and genuine supplier-issued source documents remain unresolved.
- No G0 generation, no ABCDE regeneration, no G1 schema change, no APP-01 branch write, no tolerance approval.

## 5. Verification

Focused tests and current-head Governance CI are pending. Do not mark G2-21 PASS until package tests, G2 suite, schema, governance, recovery and attribution checks pass.

Overall G2 production remains **NOT VERIFIED / BLOCKED**; G3 remains **BLOCKED**.


## 6. CI fixture correction

First CI attempt #864 (`49941940236`) stopped in the G2 test step. The custom-style negative test supplied PNG bytes but the fixture metadata declared `image/webp`; the bridge correctly rejected the inconsistent file signature/media type with `ASSET_MEDIA_TYPE_MISMATCH` before reaching the expected unlearned-style profile check. This was a test fixture defect, not a package reader defect. The fixture now creates a real 1×1 PNG and declares `image/png`; an additional dedicated negative test preserves the media-type mismatch hard gate. Focused test count is now 15. Follow-up CI is pending.


## 7. CI verification

CI #865 (`49942520289`, commit `fe72c1171b4a8baced4b511d2b0217d52092c961`) **SUCCESS**. G2 suite: 195 tests in 114.650s, 14 intentional skips; all 15 `NSSProjectAssetBundleTests` passed. G1 schema validation, G2-12 ARC/SPLINE/bulge/hole native-CAD diagnostics, Governance integrity, Recovery integrity, 30 governance tests, attribution and all configured artifact uploads passed. G2-11/G2-17 positive one-shots remained opt-in and were not run.

G2-21 is closed as a strict package/asset bridge milestone. It does not complete APP-01 UI integration, supplier provenance, production tolerance approval or overall G2 production readiness. Next: G2-22 project-to-G1 request adapter.
