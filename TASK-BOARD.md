# Task Board

Last updated: 2026-12-12. GitHub Issues are the operational task records.

| ID | Priority | Task | Status | Owner | Acceptance / evidence |
|---|---|---|---|---|---|
| MIG-001 | P0 | Full Library and project asset inventory | OPEN — AWAITING ENDPOINT CLAIM | One nominated inventory owner | [Issue #3](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/issues/3) |
| MIG-002 | P0 | Compare candidate source archives and verify Issue #1 P0 fixes | BLOCKED BY MIG-001 | One nominated comparison owner | [Issue #5](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/issues/5); reproducible source diff, manifests, tests |
| G0 | P0 | Umbrella baseline recovery, integration and acceptance gate | OPEN — COORDINATES MIG-001/002/004/006 | ChatGPT + owner | [Issue #6](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/issues/6); G0 PASS and written owner approval |
| MIG-004 | P0 | Verify/package ABCDE original user image bytes and provenance; complete GitHub binary migration | PASS — main入库及独立clone五图哈希5/5通过 | Asset curator | Combined package SHA-256 `575f8d5fd946a5b9132595ca2765997eed6bf000107c3d4bb9cb62117d91d740`; five image hashes in reference register |
| MIG-005 | P0 | Import approved source tree, tests and reproducible build configuration | BLOCKED BY MIG-003 | Integration owner | Clean checkout build and test evidence |
| MIG-006 | P0 | Protect main, add governance CI and prove three-endpoint sync | OPEN / REQUIRED BEFORE PARALLEL CODE WRITES | Repository owner + integration lead | [Issue #7](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/issues/7); branch protection, CI and independent clone evidence |
| G1 | P1 | Product/technical architecture and data contracts | BLOCKED BY G0 + MIG-006 | ChatGPT + execution owner | Architecture package and explicit PASS |
| G2 | P1 | Mathematical model, algorithm comparison and feasibility prototypes | BLOCKED BY G1 | Execution owner | Reproducible prototypes and explicit PASS |
| G3 | P1 | General-purpose generation engine and geometry gates | BLOCKED BY G2 | Execution owner | 120 m² geometry tests and explicit PASS |
| G4 | P1 | Independent ABCDE style learning and visual acceptance | BLOCKED BY G3 + original image recovery | Execution owner + owner | Five separate style reports; user visual approval |
| G5 | P1 | Stock fabrication, manual editing, numbering, details, DXF and statistics | BLOCKED BY G4 | Execution owner | Three quality gates and CAD verification |
| G6 | P1 | Complete product integration, stability and release | BLOCKED BY G5 | Execution owner | Clean install, full regression, cross-endpoint sync, chief PASS + owner release approval |

## Status definitions

- NOT STARTED: no work begun.
- IN PROGRESS: active with a named owner.
- BLOCKED: dependency/gate not passed.
- REVIEW: submitted for review.
- DONE: acceptance evidence complete and required approver has recorded PASS.

Do not mark a task DONE from narrative claims alone. Link all tasks to GitHub Issues. The only currently open product execution gate is G0; G1–G6 are blocked. MIG-001 and MIG-002 may proceed as separate read-only subtasks; exact ABCDE binary migration may occur on a dedicated branch. Product source-code writing must wait for MIG-006 and G0 approval.


## 2026-12-12 原图与协同控制补齐

A–E原始二进制、SHA清单、唯一视觉基准规程、控制手册、记录/Issue/PR模板、治理CI已添加。MIG-004原图迁移待远端干净clone复核后记PASS；G0及软件验收不变。详细证据见development/records/REPO-20261212-Work.md。

最终复核：main 5e16940545aa5ad86de33493e4c479272af2959d；PR #11治理CI通过。详见Issue #10最终集成记录。G0、MIG-006仍未完成。
