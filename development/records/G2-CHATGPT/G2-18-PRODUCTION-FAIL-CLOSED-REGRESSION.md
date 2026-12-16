# G2-18 — Production fail-closed regression hardening

Date: 2026-12-16 (UTC)
Owner: ChatGPT / Chat
Session: `G2-18-CHAT-20261216`
Issue: #61 · PR: #70 (Draft)
Branch: `chatgpt/g2-core-20261216-r2`
Base HEAD: `85344e4e32037498230f741f4968d8dfecf942e0`

## Trigger and audit finding

G2-17 diagnostic runtime is complete for its stated scope. Current head CI #49836645233 succeeded. A focused test review found that `test_candidate_tolerance_cannot_run_as_production` launched the worker without `NSS_ASSET_ROOT` / `NSS_ASSET_MANIFEST_SHA256`. Because the managed runtime rejects a missing resolver before preflight, that test did not prove the candidate-tolerance production gate itself.

A second latent contract mismatch was found in `g0_execution_plan.py`: frozen G1 v1.0 `tolerancePolicy` requires `policy_id`, `version`, `status`, `values`; the approved-policy lookup read `policy_version`, which is not a G1 v1.0 field. An approved request could therefore raise `KeyError` rather than the intended explicit registry rejection.

## Bounded change

1. Use the exact G1 v1.0 `version` field when forming the approved tolerance registry key. No schema changes and no policy approvals.
2. Correct the candidate-policy negative test to configure a valid, manifest-pinned `source_cad` resolver and assert the exact `UNAPPROVED_TOLERANCE_POLICY` error.
3. Add a second negative transport test with `status=approved` but no registered policy, asserting `TOLERANCE_POLICY_NOT_REGISTERED`.
4. Both tests assert `generator_invoked=false` and `generator_invocation_count=0`.

## Experiment limits

- Exactly two negative tests; one full-head CI run.
- No G0 generator invocation.
- No positive one-shot replay of ARC or HOLE.
- No seed scan, no ABCDE regeneration, no morphology work.
- No G0 source, G1 schema, original reference image or tolerance approval changes.

## Production boundary

These tests only verify that the generic runtime rejects unsafe production admission. They do not make a tolerance policy approved and do not provide missing seed23 source provenance or supplier documents. G2 production remains NOT VERIFIED; G3 remains BLOCKED.

## Validation status

Awaiting GitHub Actions on the pushed head. This endpoint has no verified local clone/test execution; no local test pass is claimed.
