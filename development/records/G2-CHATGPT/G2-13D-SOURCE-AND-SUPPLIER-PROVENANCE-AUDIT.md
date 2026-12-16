# G2-13D — seed23 provenance and supplier-document inventory

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Issue: #61 · Draft integration PR: #70  
Branch: `chatgpt/g2-core-20261216-r2`  
Status: **SOURCE NOT RECOVERED · SUPPLIER SPECIFICATION NOT RECOVERED · G2 NOT VERIFIED**

## 1. Scope and bounded search

This is a provenance/document inventory only. No generator was run, no CAD was relabelled, no tolerance value was promoted, and no supplier values were inferred.

Search budget:
- One recursive GitHub repository tree inventory (1,374 entries; not truncated), filtered for seed23/120m²/original CAD/source CAD/vendor/stock specification paths.
- Exact and semantic Files search for `A-120m2-seed23`, `seed23 original input CAD`, `original_input_dxf`, source entities/spans/manifest, and supplier-issued stock/kerf/thickness/usable-dimension evidence across Library and current conversation files.
- Targeted Library folder listing for `/碎拼软件开发/05_测试与结果/测试输入与CAD样本`, `02_开发检查点`, `02_开发检查点/候选开发包`, `03_规格与验收`, and `03_规格与验收/历史原始规格转录`.
- Reused the previous G2-12 full archive sweep rather than reassembling/re-scanning the same 279.5 MB handoff archive.

## 2. Seed23 repository evidence: generated outputs, not original source

The repository path `development/records/G0-FIVE-JUNCTIONS/large/` contains the following seed23 items:
- `A-120m2-seed23-geometry.json` (1,355,626 bytes)
- `A-120m2-seed23-report.json` (361,411 bytes)
- `A-120m2-seed23-construction.dxf` (1,884,307 bytes)
- `A-120m2-seed23-network.dxf` (1,728,691 bytes)
- `A-120m2-seed23-autocad-readback.json` (757 bytes)
- `A-120m2-seed23-dxf-audit.json` (682 bytes)
- AutoCAD entity/layer/label text dumps and a sample PNG.

The AutoCAD readback explicitly identifies its input as **`A-120m2-seed23-construction.dxf`**, SHA-256 `0f9cc88b448a8c6f302888fa2ae4e7f4953faff8049db0c33b4b42dea733f531`. That is the generated construction output, not the original boundary CAD. The available geometry/report do not provide the original input DXF hash, native source entities/spans, or same-run source manifest. Therefore none of these files is accepted as the missing original input.

A recursive tree inventory found no separate seed23 original-input CAD or same-run input manifest in the repository. The only 120m²-labelled DXF under `development/records/G0-EDGE/120/` is a different 144m² run: its report says area 144.0 m², square side 12,000 mm, seed 1022, and `engine_accepted=false`. It is explicitly rejected as a substitute.

## 3. Library candidates and non-substitutions

| Candidate | Evidence | Disposition |
|---|---|---|
| `A-120m2-seed1022-report.json` | 42,096 bytes; report says style A, seed 1022, bounds 16,766 × 7,153 mm | Same reported extents do not make it seed23; report only, not original CAD or same-run source package |
| M9-07 `m9_07_120sqm_outline.dxf` | SHA-256 `58f1e4b856f9778d9f917e8a5b12ad255ce7f325387750c1a96e8f8fe3dff2d0`; 12,000 × 10,000 mm, 120m² | Recovered exact source for the separate M9-07 rectangular baseline only; not seed23 |
| M9-07 alternate rectangle | 15,000 × 8,000 mm | Separate input; not seed23 |
| `NSS-A-120sqm-frozen-baseline.zip` | 5,080,660 bytes; source boundary match belongs to M9-07 rectangle | Not seed23; conflicting visual-approval metadata already documented in G2-12 |
| `宁波碎拼.dxf` | Only file listed in the Library CAD sample folder | Unrelated named test input; no evidence tying it to seed23 |

The Library's `NSS-Handoff-manifest.json` lists 14 parts totaling 279,512,487 bytes and the exact SHA-256 `5bfc5a6512542238fbe356b0ebf293cc8803e05e3d44deb2210170b3e0628c2c` for `Natural-Stone-Studio-Codex-Handoff-20261208.zip`. G2-12 already verified this archive's bytes and enumerated all 32 DXF members (26,925,353 bytes total); no matching/near source CAD was found within the documented ±1,500 mm extent sweep. The split parts are the same archive, not a new source.

Two other Library archives were visible but could not be byte-inspected in this session because Files returned `This Project file does not have an authorized raw-byte materialization path`:
- `NSS-20261208-irregular-evidence-and-derived-CAD.zip` (6,696,613 bytes)
- `NSS-AB-historical-source.zip` (1,019,000 bytes)

File-scoped semantic searches against those archive references returned no matching seed23 source excerpt. Because their bytes were inaccessible, their internal contents are **UNINSPECTED**, not declared empty. This is the remaining archive-access limitation.

## 4. Supplier specification inventory

The targeted Library searches and the historical requirements-transcript folder returned product requirements and implementation notes, not supplier-issued source documents.

No verified source exists for any of:
- supplier legal/name identity or specification code/revision;
- raw block length, width and positive height;
- finished stone thickness;
- kerf and trim/processing/safety allowance;
- actual usable L/W/H;
- machining process and permitted cutting directions;
- original source document SHA-256, issue date or supplier verification trace.

The requirements transcript describes these fields as mandatory inputs; it does not provide real values or prove a supplier. Historical 1200 × 600 mm 2D fit checks and 1170 × 570 mm diagnostic net remain test/legacy evidence only. Neither can be promoted to a vendor specification, and stock height cannot be inferred from a 2D plan envelope or assumed finished thickness.

## 5. Machine disposition

- `A-120m2-seed23` original input CAD: **NOT RECOVERED**.
- Same-run source manifest / original input SHA / native source entities and spans: **NOT RECOVERED**.
- M9-07 rectangular source: recovered, but explicitly **NOT A SUBSTITUTE**.
- Seed1022 same-extents report: located, but explicitly **NOT A SUBSTITUTE**.
- Two additional Library archives: **UNINSPECTED** due raw-byte access restriction.
- Genuine supplier-issued stock specification: **NOT RECOVERED**.
- Vendor identity/specification code/stock LWH/thickness/kerf/allowance/usable LWH/cutting directions: all **NOT VERIFIED**.
- No source or vendor data was invented, inferred, or backfilled.

## 6. G2 consequence and next executable work

This is an external evidence blocker, not a reason to alter G0 or invent G1 production inputs. Keep the production source resolver and fabrication gate fail-closed. G2 may continue closing software-side adapter and failure semantics that do not require these missing documents, but it cannot be declared production-ready and G3 remains BLOCKED until:
1. the exact seed23 original CAD or a verifiable same-run source package is recovered; and
2. a genuine supplier-issued stock specification is available and independently hash-verified; and
3. the nine production tolerance values have an authorized, evidence-backed approved policy.

The two uninspected Library archives are the only newly identified archive leads from this bounded inventory; their raw bytes were not accessible. No additional scan, seed search, G0 generation, ABCDE rerun, or G3 implementation is authorized by this work package.


## 7. Supplemental archive verification — 2026-12-17

Two other Library archives that were already available through authorized raw-byte materialization were independently downloaded and checked in the current working runtime. This supplements, but does not replace, the two inaccessible archives listed in §3.

| Archive | Bytes | SHA-256 | ZIP integrity | Entries | DXF members | Seed23/vendor filename hits |
|---|---:|---|---|---:|---:|---|
| `Natural-Stone-Studio-Codex-Handoff-20261208.zip` | 279,512,487 | `5bfc5a6512542238fbe356b0ebf293cc8803e05e3d44deb2210170b3e0628c2c` | PASS | 337 | 32 | none |
| `natural_stone_studio_m9_07_stage4.zip` | 42,123,367 | `0ddc888f790dc851a914b8042ecf9d23f40cdf308150c8bfb305de86ddba6b69` | PASS | 167 | 14 | none |

The Codex handoff archive SHA-256 matches the prior G2-13D manifest entry exactly. Its 32 DXF members were already included in the previous extent sweep; no matching/near seed23 source was found. The M9-07 Stage 4 archive contains 14 DXFs, including M9-07 outlines and Stage 4 generated review candidates; it contains no seed23-named file and no supplier/vendor specification document. Neither archive provides the missing seed23 original boundary CAD or a genuine supplier stock specification.

The two other archives `NSS-20261208-irregular-evidence-and-derived-CAD.zip` (6,696,613 bytes) and `NSS-AB-historical-source.zip` (1,019,000 bytes) remain **UNINSPECTED**: their exact Library file IDs were resolved, but raw-byte materialization again returned `This Project file does not have an authorized raw-byte materialization path`. No contents claim is made for those two archives.

Result: this supplemental check strengthens the negative inventory for the two accessible archives, but the external production blockers are unchanged. No generator, no source relabeling, no tolerance approval, no G3 work.
