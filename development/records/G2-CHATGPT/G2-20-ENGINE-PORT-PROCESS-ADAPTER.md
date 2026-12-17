# G2-20 — G1 Engine Port worker process adapter and APP-01 branch cross-audit

Date: 2026-12-17  
Owner: ChatGPT / Chat  
Issue: #61  
Branch: `chatgpt/g2-core-20261216-r2`  
Starting head: `83d43319bdc442053cbaa5ecc3808ae2ad9311a4`  
Scope: G1 NDJSON process bridge; read-only APP-01 branch integration audit  
Status: **G2-20 PASS** — worker process adapter and routine CI one-shot policy verified by CI #862

## 1. Why this package exists

G2 already has a local worker that accepts one G1 request envelope over NDJSON and emits a job-accepted message, job events and one terminal result/error envelope. The application A1+A2 prototype has a frozen G1 Engine Port surface, but its active adapter is still `MockEngineAdapter`. A reusable process client is needed so a future application A3 integration can invoke the real G2 worker without treating the mock capability list as real or bypassing G1 job lifecycle checks.

This package is deliberately confined to `research/g2_chatgpt/`. It does not modify APP-01, G0, G1 schemas or product geometry.

## 2. APP-01 branch correction

A prior G2-19 report incorrectly stated that no application source roots existed in the repository. The checked scope was only `main` and the G2 branch. The correct evidence is:

- APP-01 source branch: `app/APP-01-a1-a2` @ `815342e25663b4567033a1793e0da497a4ec8002`.
- PR #66 is open/unmerged, based on `main@260e1203e338d7c08b46dbf0266ff9d30426854b`.
- The branch contains the A1+A2 PySide desktop prototype, project persistence, CAD/style/stock modules, tests and a recorded 14/14 application test run.
- `application/nss_app/domain/engine_port.py` implements G1 envelope/JCS helpers and `MockEngineAdapter`; `application/nss_app/ui/main_window.py` instantiates the mock. It does not yet call the G2 worker or connect the managed asset resolver.
- APP-01 review #6363903058 records an atomic-save fault-injection failure, autosave recovery omitting newly imported asset bytes, and incomplete project/manifest integrity checks. These remain blockers on PR #66. This G2 task does not write or claim to repair APP-01.

Correct status: an application prototype exists on an unmerged branch; actual G2 application/asset-store integration remains NOT CONNECTED / NOT VERIFIED.

## 3. Implementation

Added:

- `research/g2_chatgpt/g2_worker_process_adapter.py`
- `research/g2_chatgpt/test_g2_worker_process_adapter.py`

The adapter:

1. Validates the G1 request envelope and RFC 8785 JCS digest locally before process launch.
2. Launches the existing `native_boundary_runtime.py` worker with a single NDJSON request, no shell and a bounded process deadline.
3. Requires the worker's actual accepted → started/events → exactly-one terminal sequence.
4. Reuses `EngineJobLifecycle` for schema, request ID, operation, digest and job ID correlation; additionally requires exactly one `job.started` as the first event.
5. Returns only capabilities actually advertised by the worker (capabilities, validate_boundary, generate); it does not copy the app mock's wider operation list.
6. Requires paired `NSS_ASSET_ROOT` and `NSS_ASSET_MANIFEST_SHA256` host settings; the pin is not accepted from the request. This is only a host configuration seam, not proof that APP-01 has connected its project asset store.
7. Fails closed on invalid request, partial host configuration, process start/timeout/nonzero exit, malformed stdout, missing lifecycle messages, wrong correlation or unsupported operation. No mock or G0 fallback is added.
8. Labels itself diagnostic-only. It does not claim live progress streaming or cancellation: the current worker returns its event list after request handling completes.

## 4. Focused regression coverage

Six tests were added:

- Real worker subprocess capabilities reflect the narrow diagnostic feature set and production disabled.
- Candidate tolerance sent as a production request returns `GENERATION_REQUEST_SCHEMA_INVALID` with `generator_invoked=false` and invocation count 0.
- Unsupported `analyze_reference` is explicitly failed with `OPERATION_NOT_SUPPORTED`; no mock or generator fallback.
- Invalid JCS digest is rejected before subprocess launch.
- Partial host asset configuration is rejected before subprocess launch.
- Malformed worker stdout is rejected.

The production negative test uses the existing archived ARC generate request and flips only the request's diagnostic flag; that test itself does not call G0. The standard Governance workflow also runs the pre-existing fixed G2-11 ARC/style-A/seed-43 diagnostic one-shot: CI #861 invoked G0 exactly once, return code 0, 38 pieces, local PASS, `diagnostic_only=true`, `production_released=false`. This is the established fixed-case regression, not a new exploratory run. Its PASS evidence is already archived in `development/records/G2-CHATGPT/G2-11-PASS-RUNS/49746629226/`. G2-17 managed-source positive one-shot remained disabled; no ABCDE regeneration occurred.

## 5. Explicit limits

- The adapter remains under the G2 research path; it is not yet installed in the APP-01 application.
- APP-01 A1+A2 PR #66 remains unmerged and has the review blockers listed above.
- The current worker is diagnostic-only. It cannot certify production tolerance, supplier authenticity, fabrication, or visual acceptance.
- Current worker events are post-operation messages, not live progress. Cancel is not implemented.
- Exact seed23 original source CAD/same-run manifest, genuine supplier-issued stock specification, trusted production asset-store binding and approval of all nine production tolerance values remain unresolved.

## 6. Verification

CI run #860 (`49938537333`) result: the G2 bridge regression plus G2-11/G2-12 fixed diagnostic step **PASS**, all six diagnostic evidence uploads **PASS**, and G1 schema validation **PASS**. The workflow then failed at `tools/verify_governance.py` because two `NEXT-ACTIONS.json` task inputs pointed to files that exist only on the separate APP-01 branch, not in this G2 branch checkout. This was a control-index path error, not a test/code failure. Those cross-branch paths have been removed from the local `inputs` array; their exact branch/commit/file evidence remains documented in this report and owner note. Follow-up current-head CI is pending. Do not mark G2-20 PASS until Governance, recovery, governance unit tests and attribution all complete successfully.

No new G0 invocation, no ABCDE regeneration, no G1 schema modification, no production tolerance approval, and no APP-01 branch write occurred.

## 7. Gate decision

G2-20 is **PASS as a worker process adapter milestone**, not production readiness. The adapter is research-side only and has not been installed in APP-01. Overall G2 production remains **NOT VERIFIED / BLOCKED**. G3 remains **BLOCKED**. Next G2 task is G2-21: strict .nssproj-to-managed-asset bridge, without writing the separate APP-01 branch.


## 8. Routine CI cost control

The fixed G2-11 positive diagnostic one-shot has already been permanently evidenced under `development/records/G2-CHATGPT/G2-11-PASS-RUNS/49746629226/`. Re-running it on every documentation/adapter commit is unnecessary and repeatedly invokes the frozen G0 generator. The test class is now guarded by `NSS_G2_11_RUN_ONE_SHOT=1`; the Governance workflow sets it to `0` by default and changes the G2-11 artifact upload to ignore missing output. G2-17 remains opt-in-only. The four G2-12 native-CAD boundary fixtures remain in routine CI because they validate boundary/source-mapping behavior without a positive G0 generation. CI #862 (`49940089644`, head `45e45d1505613472617e37dbbe0f2c277915d1be`) verified this policy: **SUCCESS**, 180 tests in 93.124s, 14 skips. All nine G2-11 positive one-shot class tests were skipped with the explicit opt-in message; G2-17 remained opt-in; G2-12 diagnostics and all G2-20 tests passed.
