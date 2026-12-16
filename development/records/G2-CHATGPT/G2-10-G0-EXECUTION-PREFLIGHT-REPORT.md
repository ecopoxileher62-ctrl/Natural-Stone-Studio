# G2-10 — Frozen G0 Execution Preflight Planner

Date: 2026-12-16  
Owner: ChatGPT / Chat  
Issue: #61  
PR: [#70](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/pull/70)  
CI: [Run #49730563588](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49730563588)  
Commit: `eb5e5115b081eae3de937450e15a9ea2537a0049`

Status: **G2-10 DONE / PASS (deterministic preflight only; generator not invoked). Overall G2 remains NOT VERIFIED; G3 remains BLOCKED.**

## 1. Implemented

New files:
- `research/g2_chatgpt/g0_execution_plan.py`
- `research/g2_chatgpt/test_g0_execution_plan.py`

The planner validates a complete G1 generate request envelope and produces a deterministic, fail-closed execution plan for the frozen G0 native-CAD generator. It does not import or execute the generator.

## 2. Verified source and style binding

- Reads the frozen `curve-members.json` and original G0 ZIP archives.
- Resolves `boundary.source_asset_sha256` to one exact DXF member and independently recomputes SHA-256 over the original bytes.
- Resolves `style.source_image_sha256` to exactly one frozen G0 A-E profile.
- Verifies the deterministic UUIDv5 `style.profile_id` using the same fixed namespace as the G0 bridge.
- Unknown source SHA, ambiguous style SHA, mismatched UUID or tampered request digest fail closed.

## 3. Deterministic piece-count derivation

The frozen G1 generation request has no `target_piece_count` field. G2 therefore derives a candidate count from actual boundary polygon area and the frozen G0 A-E reference area/count table in `five.py`:

`piece_count = round(boundary_area × baseline_piece_count / baseline_area)`

For the four original style-A native CAD fixtures:

| Case | Boundary area (mm²) | Derived count | Archived G0 faces |
|---|---:|---:|---:|
| ARC | 5,985,495.57 | 38 | 38 |
| SPLINE | 5,832,598.94 | 37 | 38 |
| BULGE | 6,165,606.93 | 39 | 38 |
| HOLE | 6,097,360.98 | 39 | 38 |

This proves the policy is deterministic and scales with actual boundary area. It is **not yet a production-approved count policy**: three archived fixed-count samples differ by one piece. The G0 generator has not been called with the derived counts, so output quality and count behavior remain to be verified in G2-11. No arbitrary target count is invented or accepted from an unrecognized request field.

## 4. Stock-net and tolerance fail-closed rules

- A diagnostic-only request with no stock specification may use the explicitly labeled historical G0 fixture net **1170×570 mm**.
- A production request requires a stock specification with vendor, specification code, positive height, explicit kerf/allowance and a usable rectangular net.
- Production tolerance policy must be `approved` and present in the approved policy registry. The registry currently has no approved production entries.
- The planner always reports `production_ready=false` and `generator_invoked=false`; vendor source documents are not verified.

No supplier dimensions, height, kerf or allowance are invented.

## 5. CI verification

GitHub Actions Run #49730563588 — **SUCCESS**:
- G2 regression suite: **100/100 PASS** in 41.084 seconds.
- G2-10 preflight tests: **9/9 PASS**.
- G1 schema validation: PASS.
- Governance integrity: PASS.
- Recovery integrity: PASS (CRC; 223 source-manifest entries; 64 wheel package files).
- Governance unit tests: **30/30 PASS** in 2.026 seconds.
- Named attribution: **37 update logs / 78 changed paths PASS**.

## 6. Disposition

- **G2-10: DONE / PASS** for source/style/count/net preflight and fail-closed rules.
- **G0 generator execution: NOT YET VERIFIED.**
- **G1 generation-result conversion from a fresh G0 run: NOT YET VERIFIED.**
- **G2 overall: NOT VERIFIED.**
- **G3: BLOCKED.**

Next G2-11: use one fixed original native CAD source, the deterministic plan and one fixed seed to call the frozen G0 generator exactly once in diagnostic mode; do not seed-scan or modify G0. Convert the actual generated geometry/report into a schema-valid G1 generation result and verify one terminal. If the derived count does not satisfy the locked G0 constraints, fail with evidence rather than adjust the seed or silently change count. Production remains blocked until original 120m² CAD provenance, approved tolerances and real vendor stock documents are supplied.
