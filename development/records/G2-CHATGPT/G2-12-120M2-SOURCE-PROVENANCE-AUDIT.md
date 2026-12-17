# G2-12 — 120m² source provenance recovery audit

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Issue: #61  
Status: **PARTIAL RECOVERY — A-120m2-seed23 ORIGINAL INPUT STILL NOT RECOVERED**

## 1. Recovered separate rectangular 120m² source

The Library archive `/碎拼软件开发/02_开发检查点/候选开发包/Natural-Stone-Studio-Codex-Handoff-20261208.zip` (279,512,487 bytes; SHA-256 `5bfc5a6512542238fbe356b0ebf293cc8803e05e3d44deb2210170b3e0628c2c`) contains:

`Natural-Stone-Studio-Codex-Handoff/source/examples/m9_07_120sqm_outline.dxf`

- File size 15,456 bytes; SHA-256 `58f1e4b856f9778d9f917e8a5b12ad255ce7f325387750c1a96e8f8fe3dff2d0`.
- DXF units: millimetres.
- One closed LWPOLYLINE on layer `0`, four vertices.
- Bounds: 0–12,000 × 0–10,000 mm; area 120,000,000 mm².

This source boundary was independently compared with `review-candidate.dxf` in Library archive `/碎拼软件开发/NSS-A-120sqm-frozen-baseline.zip` (5,080,660 bytes; SHA-256 `0e60f0f40c03dba9fc8e4790396c3cf06749fce475aecb4fc7200e1df5888b8a`). The output DXF is 3,156,637 bytes (SHA-256 `02bf314df76709f1fa7830d88e944e51ec2772354579f1869224b22e3528c831`); its `0A-景观主线` closed polyline is geometrically equal to the source polygon, symmetric-difference area 0 mm².

This recovers provenance for the **M9-07 rectangular 120m² baseline only**. The baseline package's metadata is internally inconsistent: `frozen-baseline.json` describes a frozen A baseline, while `report.json` still says `visual_approval_status=pending_manual_review` and `automatic_quality_passed=false`. This audit does not declare visual or production acceptance.

## 2. A-120m2-seed23 remains unresolved

The archived G0-FIVE-JUNCTIONS output is a different case with reported dimensions 16,766 × 7,153 mm. Available files are generated geometry/report, construction/network DXF and AutoCAD readback. The readback identifies the generated `construction.dxf`; the available geometry/report do not provide the original input DXF SHA, native source entities/spans or original run manifest.

Repository tree inspection, Library semantic/title searches for A-120m2/seed23/16766/7153/original CAD, and inspection of the full 2026-12-08 handoff archive did not find a matching 16,766 × 7,153 mm source CAD. The M9-07 rectangle is not a substitute and must not be relabelled as the seed23 input.

## 3. Disposition

- M9-07 rectangular source: recovered, hash-identified, boundary match proven.
- A-120m2-seed23 original CAD: **NOT RECOVERED**.
- Do not reconstruct a supposed original source by extracting the generated construction DXF's external outline.
- Keep production source provenance fail-closed until the exact original input or a verifiable same-run source package is recovered.

Structured hashes and search scope: `G2-12-120M2-SOURCE-PROVENANCE-AUDIT.json`.


## 4. Final disposition after G2-12 full CI

The final G2-12 full workflow (Run #49756121762) confirms the four diagnostic native CAD fixtures and governance checks only. It does not supply the missing A-120m2-seed23 original source. The provenance status above remains **NOT RECOVERED**; no substitute source was introduced.


## 5. Expanded archive CAD sweep

After the initial audit, the entire 2026-12-08 handoff ZIP was enumerated for CAD sources. It contains 32 DXF members (26,925,353 bytes total). Their entity extents were read programmatically; no source DXF was found with an external extent matching or close to the seed23 generated output bounds 16,766×7,153 mm (within 1,500 mm on either axis). The two M9-07 rectangle candidates are distinct:
- `m9_07_120sqm_outline.dxf`: 12,000×10,000 mm;
- `m9_07_120sqm_alternate_outline.dxf`: 15,000×8,000 mm.

The handoff archive also contains M9-03/M9-04/M9-05 120m² candidate *outputs* and reports, but no same-run source provenance for the G0-FIVE-JUNCTIONS A seed23 record. This wider sweep strengthens the NOT RECOVERED finding; it does not prove that no copy exists in any other user archive or local CAD workstation. Do not infer the missing source from output geometry.
