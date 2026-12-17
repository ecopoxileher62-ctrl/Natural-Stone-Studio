# G2 Final Readiness Matrix — updated after G2-18

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Issue: #61 · Draft PR: #70  
Branch: `chatgpt/g2-core-20261216-r2`  
Latest verified code/test head: `b30189dae68c7f84c15d03e88f8117065a22974c`  
Latest CI: **PASS — GitHub Actions run #49840376176 / #856**

## 1. Verified software baseline

| Gate | Status | Evidence / limit |
|---|---|---|
| G0 | PASS · frozen | Existing accepted G0 baseline remains unchanged |
| G1 | PASS · frozen | Engine Port v1.0 remains the only current interface contract; no G1 schema changes in G2-14～18 |
| G2-01～12 fixed diagnostic integration | PASS | Fixed ARC/SPLINE/bulge/hole native CAD matrix; schema, semantic topology, source mapping, JCS binding and artifact checks |
| G2-13A/C precision evidence | DIAGNOSTIC PASS | Four fixed G2-12 artifact packages; 153 faces within 5–8 genuine edges, 357 unique two-sided seams, endpoint residual 0mm; nine production tolerances remain candidate_not_approved |
| G2-13B/D supplier/source inventory | NOT RECOVERED | Exact seed23 original CAD/same-run manifest and genuine supplier-issued stock specification not found; two additional Library archives remain uninspected because raw-byte materialization was denied |
| G2-13E fail-closed + supplier bytes | PASS · software side | Exact nonempty vendor document bytes and recomputed SHA required; metadata-only or mismatched bytes remain NOT VERIFIED |
| G2-14 manifest-pinned resolver core | PASS · offline core | Exact `nss-asset://` URI, trusted manifest pin, asset kind, safe path and actual SHA checks; production application asset registry/host pin not connected |
| G2-15 generic source CAD resolution | PASS · diagnostic | Exact SHA + `source_cad` kind resolution and fail-closed preflight; no archive fallback when a managed resolver is supplied |
| G2-16 generic native CAD ingestion | PASS · diagnostic | Native LINE/ARC/CIRCLE/ELLIPSE/SPLINE and 2D POLYLINE/LWPOLYLINE bulge ingestion; one connected outer region with optional holes; unsupported/multiple disjoint regions fail closed |
| G2-17 generic managed generation/result runtime | PASS · diagnostic only | Two distinct managed source assets (ARC and one-hole HOLE) each invoked frozen G0 once and converted actual geometry/report to G1 v1.0; artifacts SHA-audited; production remains disabled |
| G2-18 production fail-closed regression | PASS · software diagnostic | Candidate production request rejected at G1 schema and returned as typed `GENERATION_REQUEST_SCHEMA_INVALID`; approved-but-unregistered request rejected by planner as `TOLERANCE_POLICY_NOT_REGISTERED`; both prove G0 invocation count 0 |
| Production G0→G1 runtime and fabrication | NOT VERIFIED | Only fixed diagnostic runtime is verified. Production requires original source provenance, real vendor data, host asset binding and approved tolerances. 3D cutting/nesting belongs to G5. |

## 2. Latest CI evidence

Run: https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49840376176  
Tested code head: `b30189dae68c7f84c15d03e88f8117065a22974c`

- G2 bridge/fixed diagnostic suite: 174 tests; 170 passed, 4 intentional skips.
- G2-18 candidate and approved-but-unregistered negative transport tests: both PASS.
- G1 schema validation: PASS.
- Existing fixed G2-11/G2-12 diagnostic matrix and six artifact upload steps: PASS.
- G2-17 archived one-shot evidence step: PASS; its three one-shot tests were skipped to prevent replay.
- Optional immutable G2-12 ZIP audit test: skipped because exact Actions ZIPs are not vendored in the checkout; independent artifact audit remains recorded in G2-13C.
- Governance integrity: PASS.
- Recovery integrity: PASS.
- Governance suite: 30/30 PASS.
- Attribution: 70 named update logs cover 176 changed paths.

No new ABCDE generation, seed sweep or formal 120m² visual acceptance was performed. The CI's fixed G2-11/G2-12 diagnostic regression matrix is existing regression coverage.

## 3. Production blockers that software cannot invent away

1. **Original seed23 CAD** — available seed23 geometry, report, construction/network DXF and AutoCAD readback are generated outputs. The exact original boundary CAD and same-run manifest remain NOT RECOVERED.
2. **Supplier stock specification** — no traceable supplier-issued document was found for supplier/specification identity, raw stock L/W/H, finished thickness, kerf, trim/processing allowance, usable L/W/H or cutting directions.
3. **Production host asset binding** — the offline manifest-pinned resolver core exists, but the real application-managed asset store/manifest pin and supplier document retrieval are not connected. SHA equality proves byte identity, not supplier authenticity.
4. **Production tolerances** — all nine precision values remain candidate_not_approved; the approved policy registry is empty.

Do not substitute seed1022 same-extents report, M9-07 12,000×10,000 or 15,000×8,000 rectangles, generated construction DXF, synthetic vendor bytes, or historical 1200×600 / 1170×570 diagnostic dimensions.

## 4. Final gate decision

- G0: PASS.
- G1: PASS.
- G2 software-side adapter, source ingestion, diagnostic runtime, provenance binding and fail-closed regression: PASS within the stated diagnostic scope.
- **G2 production readiness: NOT VERIFIED / BLOCKED.**
- **G3: BLOCKED.**

No visual acceptance or construction-use acceptance is claimed by this technical gate. Those remain user acceptance stages after a usable product build and verified real inputs are available.

## 5. 2026-12-17 supplemental archive and host-integration audit

Two additional accessible Library archives were materialized and inspected:

- `NSS-native-AB-CAD-recovery-checkpoint.zip`: 3,245,879 bytes; SHA-256 `fd53a40b4a1ff692ebc07ade937592f67289ee2b55fa4abe6b7974f6c2d099db`; 117 entries; zero DXF/DWG/PDF files. Its `NATIVE-CAD-RECOVERY.md` identifies only `异形铺装111.dxf` at 86.265m²; not the A-120m2-seed23 source.
- `NSS-0.8.3-dev-generic-layout-optimizer.zip`: 1,750,085 bytes; SHA-256 `2ea821ecdcc1768e5eceb68686e0e5549a84178a97d1562242363e4ee988173d`; 207 entries. Its only DXF is the generated experimental `evidence/0.7.2/120sqm-global-optimizer-draft.dxf`; the 0.8.2 preflight references `异形铺装111.dxf`, 86.265m², unitless. Archive-wide byte scan found no seed23, supplier/vendor, thickness or kerf references.
- The two named archives `NSS-20261208-irregular-evidence-and-derived-CAD.zip` and `NSS-AB-historical-source.zip` remain present in Library, but raw-byte materialization is denied. Their contents remain UNINSPECTED; no negative content claim is made.
- **Correction to the previous sentence:** application source is present on the separate, unmerged branch `app/APP-01-a1-a2` at `815342e25663b4567033a1793e0da497a4ec8002`, tracked by open PR #66 (base `main@260e1203e338d7c08b46dbf0266ff9d30426854b`). The branch contains the A1+A2 PySide desktop prototype, project/CAD/style/stock modules and 14-test evidence. It is absent from `main` and from the G2 research branch, not absent from the repository.
- The APP-01 `application/nss_app/domain/engine_port.py` still exposes only request-envelope/JCS helpers and `MockEngineAdapter`; `MainWindow` instantiates that mock. The app does not yet call the G2 worker or provide a trusted host asset-store/manifest pin.
- PR #66 review `6363903058` records a reproducible atomic-save failure (second replace failure leaves the project target missing), autosave does not include newly imported asset bytes, and project asset/manifest/recovery integrity checks are incomplete. PR #66 remains open/unmerged; no APP-01 source writes are made by this G2 task.
- Therefore the correct status is **application prototype exists; real G2 application/asset-store integration is NOT CONNECTED / NOT VERIFIED**. Do not create a synthetic host registry or claim deployment integration.

This audit narrows accessible archive scope but does not recover the exact seed23 input or supplier document. G2 production remains NOT VERIFIED / BLOCKED; G3 remains BLOCKED.

## 6. Exact resume condition

Resume production closure only after receiving:
- exact A-120m2-seed23 original input CAD or a verifiable same-run source archive/manifest;
- a genuine supplier-issued stock/processing specification and its original bytes;
- a trusted production host asset resolver binding the supplier evidence URI to those bytes;
- evidence-backed approval of all nine production tolerance values.

Then run targeted source provenance, supplier byte binding, tolerance registry and production preflight checks. Do not regenerate G0, rerun ABCDE, or start G3 while these inputs are absent.


## 7. 2026-12-17 G2-20 Engine Port process bridge (implementation submitted; CI pending)

The G2 worker already serves one G1 request per NDJSON input line and returns an accepted message, job events and one terminal envelope. The APP-01 branch is a separate unmerged A1+A2 prototype whose Engine Port remains Mock. G2-20 adds a research-only `G2WorkerProcessAdapter` so a future APP A3 integration can call the real local worker without copying mock capabilities or bypassing G1 lifecycle validation.

New files: `research/g2_chatgpt/g2_worker_process_adapter.py` and `research/g2_chatgpt/test_g2_worker_process_adapter.py`. The adapter validates request schema/JCS before spawning, passes only paired host asset-root/manifest-pin settings, validates accepted/event/terminal correlation and order, exposes actual capabilities (three operations only), and fails closed on process timeout/start failure/malformed output/unsupported operation. It explicitly labels itself diagnostic-only. The current worker emits its event list after request handling; live progress streaming and cancellation are not claimed.

CI run #861 (`49939282642`, head `e5055ec730419f8ac068ec13a2e03bceb3689b97`) **SUCCESS**: 180 tests in 124.392s, 4 intentional skips; G1 schema, Governance integrity, Recovery integrity, governance unit tests 30/30, attribution and diagnostic uploads PASS. The six G2-20 process-adapter tests passed. CI #861 also ran the existing G2-11 fixed ARC/style-A/seed-43 diagnostic one-shot exactly once (G0 return code 0, 38 pieces, local PASS, diagnostic_only=true, production_released=false); its canonical PASS evidence is already archived in G2-11-PASS-RUNS/49746629226. G2-17 managed-source positive one-shot remained disabled. No ABCDE regeneration, G1 schema change or tolerance approval occurred. CI #862 (`49940089644`, head `45e45d1505613472617e37dbbe0f2c277915d1be`) **SUCCESS** verified the routine one-shot policy: 180 tests in 93.124s, 14 skips; all nine G2-11 positive one-shot tests skipped by default; G2-17 remained opt-in; G2-12 boundary/source-mapping diagnostics and six G2-20 adapter tests passed. G2-20 is DONE/PASS as a process adapter milestone only. Overall G2 production remains NOT VERIFIED/BLOCKED.


## 8. G2-21 next — strict APP-01 project package to managed asset bridge

Read-only APP-01 audit confirms the separate branch `app/APP-01-a1-a2` stores .nssproj ZIP snapshots with `manifest.json`, `project.json` and immutable assets. Its `SourceAsset.kind` currently supports only `cad` and `reference`; stock specs are project JSON metadata without linked supplier-evidence assets. G2-21 will implement a strict reader in the G2 research path only, translate verified CAD bytes to `source_cad` resolver entries, preserve reference images as `style_image`, and map styles only when source SHA matches frozen G0 A-E plus deterministic UUIDv5 profile identity. Custom unlearned styles fail closed. No supplier proof is inferred from StockSpec fields; production remains blocked until genuine supplier documents and approved tolerance policies exist. No APP-01 branch writes and no G0 generation.


## 9. G2-21 initial implementation submitted (CI pending)

New G2 research-only files: `research/g2_chatgpt/nssproj_asset_bundle.py` and `research/g2_chatgpt/test_nssproj_asset_bundle.py` (15 tests). The reader accepts the current APP-01 .nssproj v1.0 ZIP profile, strictly verifies ZIP CRC/member inventory/path/type, project/manifest field sets and matching metadata, exact manifest↔project asset inventory, asset byte size/SHA, boundary/style/region references and journal equality. It builds a temporary content-addressed root with a host-computed `asset-manifest.json` SHA, compatible with `NSSAssetResolver`. Only DXF CAD is exposed as `source_cad`; style images are exposed only as `style_image`; non-image references are `unclassified_reference`. Built-in A-E style mapping verifies the original image SHA and deterministic G0 UUIDv5 identity; custom/unlearned style fails closed. APP-01 StockSpec has no linked supplier evidence asset; bridge reports `SUPPLIER_DOCUMENT_NOT_VERIFIED` and always leaves production blocked. Tests use a small synthetic DXF package fixture plus the exact repository A reference image; no G0 generation, ABCDE regeneration, APP-01 source write or tolerance approval occurred. CI #865 SUCCESS: 195 tests in 114.650s, 14 skips; all 15 G2-21 package bridge tests passed; G1 schema, G2-12 diagnostics, Governance, Recovery, 30 governance tests, attribution and uploads passed. G2-21 is DONE as a package/asset bridge milestone only.


CI #864 (`49941940236`) stopped at the G2 test step because the custom-style test fixture labeled PNG bytes as `image/webp`. The bridge correctly failed closed with `ASSET_MEDIA_TYPE_MISMATCH`; this was a fixture expectation error, not a production code defect. The fixture now creates a valid PNG with `image/png`, and a separate 15th test explicitly verifies that mismatched media types are rejected. Follow-up CI pending.


## 10. G2-22 next — project-to-G1 request adapter

Use the G2-21 verified bundle to build a strict schema-valid G1 generation request from APP-01 project metadata. Derive CAD asset SHA only from the bundle; derive native source entities/spans from original DXF bytes via `native_boundary_runtime`, not from unverified ring metadata. Map project/boundary/region IDs deterministically and preserve explicit units/transforms. Map frozen A-E styles only; map stock dimensions only as unverified diagnostic metadata. Verify `validate_boundary` through the worker process adapter and verify production generate is rejected before G0 while supplier evidence/tolerance blockers remain. No positive G0 generation, no ABCDE, no tolerance approval, no APP-01 branch writes.


G2-22 implementation submitted, CI pending. See development/records/G2-CHATGPT/G2-22-PROJECT-G1-REQUEST-ADAPTER.md.
