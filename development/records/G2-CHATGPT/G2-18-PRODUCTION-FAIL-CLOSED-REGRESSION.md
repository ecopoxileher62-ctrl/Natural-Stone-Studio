# G2-18 — Production fail-closed regression hardening

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Session: `G2-18-CHAT-20261216`  
Issue: #61 · Draft PR: #70  
Branch: `chatgpt/g2-core-20261216-r2`  
Final commit: `b30189dae68c7f84c15d03e88f8117065a22974c`

## 1. Scope

Harden the generic managed CAD generation entry so unsafe production requests are rejected with precise, contract-aligned terminal errors before the frozen G0 generator is invoked. Preserve G0 baseline and G1 v1.0 schemas. Do not repeat the G2-17 one-shot ARC/HOLE runs, perform seed scans, or reopen ABCDE morphology.

## 2. Findings and root cause

1. The original G2-17 candidate-tolerance negative test did not configure a valid managed resolver. It proved rejection, but did not prove which production gate rejected the request.
2. Frozen G1 v1.0 `generation-request.schema.json` contains an `if/then` rule: when `parameters.diagnostic_only=false`, `tolerance_policy.status` must be `approved`. Therefore a candidate-policy production request is rejected by G1 schema validation before the planner's later `UNAPPROVED_TOLERANCE_POLICY` branch. A direct planner call reports `SCHEMA_INVALID`.
3. The worker's schema validator raised a plain `ValueError`; the transport fallback mislabeled it `G0_GENERATION_FAILED`. This was the actual runtime error-classification defect.
4. The approved-policy registry lookup used nonexistent `policy_version`; the frozen G1 v1.0 field is `version`. This would otherwise prevent the approved-but-unregistered branch from returning its intended explicit error.

## 3. Implemented correction

- `g0_execution_plan.py`: registry key now uses G1 v1.0 `policy_id` + `version`.
- `native_boundary_runtime.py`: generation-request schema rejection is wrapped as typed `GENERATION_REQUEST_SCHEMA_INVALID`, with `validation_stage=g1-generation-request-schema`, `generator_invoked=false`, and `generator_invocation_count=0`.
- `test_g2_managed_generation_runtime.py`: two negative transport tests use a valid host-pinned resolver:
  - Candidate + production: direct planner `SCHEMA_INVALID`; worker terminal `GENERATION_REQUEST_SCHEMA_INVALID`; G0 invocation count 0.
  - Approved but unregistered + production: direct planner and worker terminal `TOLERANCE_POLICY_NOT_REGISTERED`; G0 invocation count 0.
- No G1 schema change, no production tolerance approval, no G0 source edit.

## 4. CI history

- CI #854 / run #49838451618: initial test expectation was incorrect; the worker returned generic `G0_GENERATION_FAILED` for the schema-first rejection. G1 schema validation passed; 174 G2 tests ran, 1 failed and 4 skipped. Existing fixed G2-11/G2-12 artifacts uploaded; downstream governance/recovery/attribution skipped.
- CI #855 / run #49839793336: direct planner check exposed the schema-first rule and correctly returned `SCHEMA_INVALID`, not `UNAPPROVED_TOLERANCE_POLICY`. This was a test expectation correction, not a weakening of the gate.
- **Final CI #856 / run #49840376176: SUCCESS.**
  - G2 suite: 174 tests; 170 passed, 4 intentional skips.
  - The two G2-18 negative tests both passed.
  - Three skips are the archived G2-17 one-shot tests (do not replay an already archived input); one skip is the optional immutable G2-12 ZIP audit when those exact ZIPs are not vendored in the checkout.
  - G1 schema validation PASS.
  - Existing fixed G2-11/G2-12 diagnostic regression and all corresponding artifact uploads PASS.
  - G2-17 archived managed-source evidence step PASS; the one-shot was not replayed.
  - Governance integrity and recovery integrity PASS.
  - Governance tests 30/30 PASS.
  - Attribution PASS: 70 named update logs cover 176 changed paths.

CI: https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49840376176

## 5. Invocation and experiment boundary

The two G2-18 negative transport requests each prove `generator_invoked=false` and `generator_invocation_count=0`. The normal CI workflow still runs the pre-existing fixed G2-11/G2-12 diagnostic regression matrix and uploads those artifacts; that is not a new ABCDE experiment or a new G2-18 positive generation. The archived G2-17 one-shot integration tests are intentionally skipped and were not replayed.

No seed scan, no ABCDE regeneration, no morphology research, no G0 baseline edits, no G1 schema edits, and no production tolerance promotion.

## 6. Final status

<badge>G2-18 DONE / SOFTWARE DIAGNOSTIC PASS</badge>

This closes only the G2-18 regression-hardening work package. It does **not** promote overall G2 production readiness.

Still unresolved:
- exact A-120m2-seed23 original input CAD and same-run manifest;
- genuine supplier-issued stock/processing specification and original document bytes;
- production host asset-store / trusted manifest binding;
- formal evidence-backed approval of all nine production tolerances.

**G2 overall: NOT VERIFIED / BLOCKED. G3: BLOCKED.** Do not substitute generated outputs or synthetic fixtures for missing production evidence.
