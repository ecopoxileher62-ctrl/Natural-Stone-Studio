# G2-13F — G2 final readiness matrix and external blocker snapshot

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Issue: #61 · Draft PR: #70  
Branch: `chatgpt/g2-core-20261216-r2`  
Code/test CI head: `db4fcc862da51616ecae8ac5b0da800c18160380`  
CI: **PASS** — GitHub Actions run #49771765715

## 1. Verified software baseline

| Gate | Status | Evidence / limit |
|---|---|---|
| G0 | PASS · frozen | Existing accepted G0 baseline remains unchanged |
| G1 | PASS · frozen | Engine Port v1.0 remains the only current interface contract; no G1 schema modification in G2-13E |
| G2-01～12 fixed diagnostic integration | PASS | G2-11/G2-12 fixed native-CAD diagnostic matrix, schema/semantic/topology/JCS/source mapping tests |
| G2-13A/C precision evidence | DIAGNOSTIC PASS | Four fixed G2-12 artifact packages; 153 faces within 5–8 genuine edges, 357 unique two-sided seams, endpoint residual 0mm. Nine production tolerances remain candidate_not_approved. Chord-error and boundary-node movement figures are hash-verified run-manifest values, not independently recomputed by G2-13C |
| G2-13B/D supplier/source inventory | NOT RECOVERED | No exact seed23 original CAD/same-run manifest and no genuine supplier-issued stock specification; two extra Library archives remain uninspected due raw-byte access restriction |
| G2-13E fail-closed + supplier bytes | PASS · software side | Exact vendor document bytes required and SHA recomputed; metadata-only or mismatched bytes remain NOT VERIFIED; source/tolerance/vendor cross-gates covered by tests |
| Trusted vendor asset resolver | NOT IMPLEMENTED | No verified resolver currently binds nss-asset URI to genuine supplier document bytes |
| Production G0→G1 runtime and fabrication | NOT VERIFIED | Fixed diagnostic integration only; no production release or fabrication certification |

## 2. CI evidence

Run: https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49771765715  
Tested code head: `db4fcc862da51616ecae8ac5b0da800c18160380`

- G2 bridge + fixed G2-11/G2-12 diagnostic suite: 127 tests, 126 passed, 1 skipped.
- The one skip is the optional exact ZIP regression requiring the four immutable Actions ZIPs to be present in the checkout; those exact ZIPs were separately audited in the working Python runtime and their IDs/SHA-256 are recorded in G2-13C.
- Governance suite: 30/30 passed.
- G1 schema validation: PASS.
- Recovery verification: PASS.
- Governance integrity: PASS.
- Attribution: 56 named update logs cover 145 changed paths.
- CI's existing fixed diagnostic workflow ran; no new seed sweep, ABCDE regeneration, or formal 120m² visual acceptance was performed.

## 3. Production blockers that software cannot invent away

1. **Original seed23 CAD** — the available seed23 geometry, report, construction/network DXF and AutoCAD readback are generated outputs. The readback input is the generated construction DXF. The exact original boundary CAD and same-run manifest remain NOT RECOVERED.
2. **Supplier stock specification** — no traceable supplier-issued document was found for supplier/specification identity, raw stock L/W/H, finished thickness, kerf, trim/processing allowance, usable L/W/H or cutting directions.
3. **Trusted supplier document resolver** — G2 now checks supplied bytes against the declared SHA-256, but the trusted asset resolver that retrieves bytes from the nss-asset URI is not implemented. Hash equality proves byte identity, not supplier authenticity.
4. **Production tolerances** — all nine precision values remain candidate_not_approved; the approved policy registry is empty.

Do not substitute seed1022 same-extents report, M9-07 12,000×10,000 or 15,000×8,000 rectangles, generated construction DXF, or historic 1200×600 / 1170×570 diagnostic dimensions.

## 4. Final gate decision

- G0: PASS.
- G1: PASS.
- G2 software-side fail-closed and evidence-binding work: PASS.
- **G2 production readiness: NOT VERIFIED / BLOCKED.**
- **G3: BLOCKED.**

No visual acceptance or construction-use acceptance is claimed by this technical gate. Those remain user acceptance stages after a usable product build and verified real inputs are available.

## 5. Exact resume condition

Resume G2 production closure only after receiving:
- exact A-120m2-seed23 original input CAD or a verifiable same-run source archive/manifest;
- a genuine supplier-issued stock/processing specification and its original bytes;
- a trusted asset resolver binding the supplier evidence URI to those bytes;
- evidence-backed approval of all nine production tolerance values.

Then run targeted source provenance, supplier byte binding, tolerance registry and production preflight checks. Do not regenerate G0, rerun ABCDE, or start G3 while these inputs are absent.
