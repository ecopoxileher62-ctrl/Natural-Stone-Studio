# G2-13D Supplemental Archive and Host Integration Audit

Date: 2026-12-17  
Owner: ChatGPT / Chat  
Scope: Targeted Library archive verification after G2-18 closeout  
Purpose: Search for the exact A-120m2-seed23 original input CAD/same-run manifest and genuine supplier stock/processing evidence without substituting generated geometry.

## 1. Newly materialized archives

### 1.1 NSS-native-AB-CAD-recovery-checkpoint.zip

- Library path: `/碎拼软件开发/NSS-native-AB-CAD-recovery-checkpoint.zip`
- Size: 3,245,879 bytes
- SHA-256: `fd53a40b4a1ff692ebc07ade937592f67289ee2b55fa4abe6b7974f6c2d099db`
- ZIP entries: 117
- CAD/document extensions: zero DXF, DWG or PDF files.
- `NATIVE-CAD-RECOVERY.md` identifies the case `异形铺装111.dxf`, layer `0C-景观投影线`, area 86.265m². It describes a historical 0.6.59 CDE recovery checkpoint, not the 120m² A-120m2-seed23 source.
- Archive-wide byte scan found no `seed23`, `A-120m2-seed23`, supplier/vendor, thickness or kerf references.

Conclusion: no seed23 original CAD or supplier stock document in this archive.

### 1.2 NSS-0.8.3-dev-generic-layout-optimizer.zip

- Library path: `/碎拼软件开发/NSS-0.8.3-dev-generic-layout-optimizer.zip`
- Size: 1,750,085 bytes
- SHA-256: `2ea821ecdcc1768e5eceb68686e0e5549a84178a97d1562242363e4ee988173d`
- ZIP entries: 207
- Only DXF: `NaturalStoneStudio-0.8.3-dev/evidence/0.7.2/120sqm-global-optimizer-draft.dxf`, an experimental generated output, not an original input boundary.
- `evidence/0.8.2/real-cad-preflight.json` records source `../../intake/异形铺装111.dxf`, area 86.265416846m², unitless drawing units interpreted as millimetres. This is not the 120m² seed23 case.
- Archive-wide byte scan found no `seed23`, `A-120m2-seed23`, supplier/vendor, thickness or kerf references.
- `evidence/0.8.3/generic-layout-benchmark.json` records benchmark runs whose `all_pass` is false; these are historical experimental benchmarks, not G2 production evidence.

Conclusion: contains a generated 120m² experimental DXF and a different 86.265m² real-CAD intake record; neither can substitute for seed23 original source.

## 2. Previously identified inaccessible archives

The following Library files are still present:
- `NSS-20261208-irregular-evidence-and-derived-CAD.zip` (6,696,613 bytes)
- `NSS-AB-historical-source.zip` (1,019,000 bytes)

Raw-byte materialization was attempted again on 2026-12-17 and denied by the file service for both. They remain UNINSPECTED. No claim about their internal contents is made.

## 3. Application host integration audit

The active GitHub branch `chatgpt/g2-core-20261216-r2` contains G2 research/runtime code under `research/g2_chatgpt/`, but the full recursive tree has no application source roots such as `src/`, `app/`, `frontend/`, `backend/` or `natural_stone_studio/`. The native worker currently configures the offline resolver only from paired `NSS_ASSET_ROOT` and `NSS_ASSET_MANIFEST_SHA256` environment values. These are a worker-level integration seam, not proof that the actual desktop/application asset store or trusted host manifest pin has been connected.

Therefore the real production host asset-store binding is not implementable or verifiable in this repository snapshot. Creating a synthetic host registry would only produce another mock and is explicitly rejected.

## 4. Updated G2 evidence status

| Required evidence | New result | Status |
|---|---|---|
| A-120m2-seed23 original input CAD | Not present in either newly inspected archive | NOT RECOVERED |
| Same-run seed23 manifest | Not present | NOT RECOVERED |
| Genuine supplier stock/processing document | No document or matching content found | NOT RECOVERED |
| NSS production host asset-store binding | Application source absent from active repository tree | NOT CONNECTED / NOT VERIFIABLE |
| Two earlier archives | Raw-byte materialization denied | UNINSPECTED |

## 5. Gate decision

This is a bounded evidence search, not a generator experiment. No G0 invocation, no ABCDE regeneration, no seed sweep, no G1 schema modification, and no tolerance approval occurred.

G2-18 remains DONE / SOFTWARE DIAGNOSTIC PASS. Overall G2 production remains **NOT VERIFIED / BLOCKED**. G3 remains **BLOCKED**.

Resume only when the exact seed23 source/same-run package, genuine supplier document bytes, actual application host integration source/configuration, and evidence-backed approval of all nine production tolerance values are available.


## 6. Correction — APP-01 application source is on a separate branch

The earlier §3/§4 statement that the repository contained no application source roots was too broad. The checked scope was only `main` and the G2 branch. It did not inspect the separate APP-01 branch.

Verified repository evidence:
- APP-01 source branch: `app/APP-01-a1-a2` @ `815342e25663b4567033a1793e0da497a4ec8002`.
- PR #66 is open/unmerged, based on `main@260e1203e338d7c08b46dbf0266ff9d30426854b`.
- The branch contains the A1+A2 PySide desktop prototype, project persistence, CAD/style/stock modules, tests and a recorded 14/14 application test run.
- `application/nss_app/domain/engine_port.py` implements G1 envelope/JCS helpers and `MockEngineAdapter`; `application/nss_app/ui/main_window.py` instantiates the mock. It does not yet call the G2 worker or connect the managed asset resolver.
- APP-01 review #6363903058 records an atomic-save fault-injection failure, autosave recovery omitting newly imported asset bytes, and incomplete project/manifest integrity checks. These remain blockers on PR #66. This G2 task does not write or claim to repair APP-01.

Corrected status: **an application prototype exists on an unmerged branch; actual G2 application/asset-store integration remains NOT CONNECTED / NOT VERIFIED.** The prior conclusion about missing host integration remains; the reason is not absence of application source from the repository.
