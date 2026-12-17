# G2-13E — integrated production fail-closed and supplier-document byte verification

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Issue: #61 · Draft PR: #70  
Branch: `chatgpt/g2-core-20261216-r2`  
Status: **IMPLEMENTED · CI PASS · PRODUCTION NOT VERIFIED**

## 1. Scope

This work package audits and hardens the existing G2 production preflight. It does not change G0 generation, G1 v1.0 schemas, tolerance values, seed selection, or the four fixed G2-12 CAD fixtures. No generator was invoked and no ABCDE sample was regenerated.

## 2. Existing independent hard gates confirmed

| Gate | Existing enforcement | Current state |
|---|---|---|
| Exact source provenance | `build_g1_boundary` raises `MissingProvenanceError` when the archived 120m² seed23 geometry lacks original source entities/spans/hash; the execution resolver rejects unknown source SHA | seed23 source NOT RECOVERED |
| Production precision | `APPROVED_TOLERANCE_POLICIES` is empty; non-diagnostic plans require status=approved and a registered policy_id/version; candidate policy is not production-eligible | all nine candidate_not_approved |
| Supplier stock | production stock requires vendor/spec identity, positive height, explicit kerf/allowance and usable net; execution plan always includes `SUPPLIER_DOCUMENT_NOT_VERIFIED` and `production_ready=false` | real supplier document NOT RECOVERED |
| Fabrication result | overall fabrication PASS is rejected when required vendor-data status is not PASS; diagnostic/candidate requests cannot be promoted | existing regression retained |

The plan also returns `generator_invoked=false` and keeps diagnostic blockers visible. This is a preflight/adapter contract, not a production G0→G1 generation runtime.

## 3. G2-05 vendor evidence trust-boundary defect found and fixed

Previous `_vendor_evidence_valid` accepted a syntactically valid 64-character SHA-256 and an `nss-asset://` URI without seeing the source document bytes. That was only metadata validation; it did not prove the referenced bytes existed or matched the declared digest.

The G2 adapter now requires the caller to resolve the original supplier document through a trusted asset/file store and pass its exact bytes via `vendor_document_bytes_by_stock`. The adapter:
- rejects missing or empty bytes;
- independently recomputes SHA-256 over the supplied bytes;
- requires exact equality with `source_document_sha256`;
- rejects a mismatched byte payload;
- records the computed document digest separately from the JCS metadata digest;
- passes the byte mapping through generation-fabrication binding.

A URI or hash string alone can no longer produce vendor-data PASS. This is still not proof that a document was genuinely issued by the named supplier: supplier identity and document authenticity require a real source document and trusted human/organizational verification. No such document is currently available. The trusted `nss-asset://` byte resolver itself is not implemented in this diagnostic adapter; production remains blocked until a real resolver supplies the exact bytes.

## 4. New regression coverage

Added `research/g2_chatgpt/test_g2_13e_fail_closed.py` with four cross-gate tests:
1. seed23 geometry without original CAD provenance cannot build a G1 boundary;
2. an unknown original source SHA fails execution preflight;
3. candidate tolerance, empty approved registry and missing supplier document keep production blocked and do not invoke G0;
4. missing stock documents/stock specs/stone limits remain NOT VERIFIED.

Extended `test_fabrication_binding.py`:
- complete synthetic test fixture can pass only when exact synthetic document bytes match its SHA;
- metadata without original document bytes remains NOT VERIFIED;
- modified document bytes fail the SHA check;
- missing vendor identity remains NOT VERIFIED.

The synthetic document is explicitly a unit-test fixture, not a real supplier specification or production proof.

## 5. Commands and verification status

Focused command:
```bash
python -m unittest research.g2_chatgpt.test_g2_13e_fail_closed research.g2_chatgpt.test_fabrication_binding -v
```

GitHub Actions Governance CI **PASS**: run #49771765715 on code/test head `db4fcc862da51616ecae8ac5b0da800c18160380`. The G2 bridge + fixed G2-11/G2-12 diagnostic suite ran 127 tests (126 passed, 1 skipped); governance suite ran 30 tests (all passed); G1 schema validation, recovery verification and governance integrity checks passed. Attribution check passed: 56 named update logs cover all 145 changed paths. The single skip is the optional local artifact ZIP regression because the four immutable ZIPs are not vendored in the repository; those exact ZIPs were independently audited in the working Python runtime.

## 6. Remaining hard blockers

- Exact A-120m2-seed23 original input CAD and same-run manifest: NOT RECOVERED.
- Real supplier-issued specification and original document bytes: NOT RECOVERED.
- Trusted asset resolver binding supplier URI to source bytes: NOT IMPLEMENTED.
- Nine production tolerances: candidate_not_approved; approved registry empty.
- General production G0→G1 generate runtime: NOT VERIFIED.

**Conclusion:** G2-13E hardens the supplier evidence byte check and confirms the existing fail-closed gates. It does not close the external source/vendor dependencies or authorize production. G2 remains NOT VERIFIED; G3 remains BLOCKED.
