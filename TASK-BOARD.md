# Task Board

Last initialized: 2026-12-12. This file is a durable index; GitHub Issues are the operational task records.

| ID | Priority | Task | Status | Owner | Acceptance / evidence |
|---|---|---|---|---|---|
| MIG-001 | P0 | Inventory all project files, source archives, wheels, patches, reports and reference assets | IN PROGRESS | Integration lead | [G0 Issue #6](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/issues/6); full pagination, hashes and archive inspection still required |
| MIG-002 | P0 | Establish authoritative source baseline from all candidate checkpoints | BLOCKED | Integration lead | Reproducible comparison; owner-approved baseline decision |
| MIG-003 | P0 | Import verified source tree and build metadata | BLOCKED | Integration lead | Clean checkout builds; source/wheel correspondence verified |
| MIG-004 | P0 | Recover and archive approved original A/B reference images | BLOCKED | Asset curator | Original bytes independently matched to approved SHA-256 |
| MIG-005 | P1 | Migrate master specification, acceptance rules and decision history | IN PROGRESS | Documentation lead | Traceable source references and conflict register |
| MIG-006 | P1 | Archive conversation history and technical handoffs | NOT STARTED | Documentation lead | Dated transcripts; missing ranges explicitly marked |
| MIG-007 | P1 | Configure branch protection and required checks | NOT STARTED | Repository admin | Settings verified on GitHub |
| MIG-008 | P1 | Cross-agent sync smoke test | NOT STARTED | Integration lead | Two independent clones, branch/PR/review/merge/pull verified |
| MIG-009 | P1 | Reconcile current development checkpoint and latest candidate status | IN PROGRESS | Integration lead | Checkpoint matches actual repo tree and evidence |

## Status definitions
- NOT STARTED: no work begun.
- IN PROGRESS: active work with a named owner.
- BLOCKED: cannot proceed until a dependency or authority decision is resolved.
- REVIEW: submitted for review.
- DONE: evidence and acceptance criteria satisfied.

Do not mark a task DONE based only on a narrative claim. Create/link a GitHub Issue for each active task and update this board when state changes.


## V2.0 Roadmap / mandatory acceptance gates

See `governance/DEVELOPMENT-ROADMAP-AND-ACCEPTANCE-GATES.md` (authoritative execution sequence and gate definitions).

| Gate | Phase | Status | Mandatory next action |
|---|---|---|---|
| G0 | Historical recovery and authoritative baseline | NOT STARTED / HOLD | Verify 0.8.6-dev artifacts, all candidate source ancestry, A/B/C/D/E original assets; submit baseline recommendation |
| G1 | Core geometry architecture | BLOCKED BY G0 | Submit architecture decision, invariants, interfaces, prototype evidence; await chief technical PASS |
| G2 | General-purpose generation and geometry hard gates | BLOCKED BY G1 | 120 m² geometry test and boundary stress suite; await chief technical PASS |
| G3 | Independent ABCDE style learning and visual acceptance | BLOCKED BY G2 + original-image recovery | Five independent style reports and 120 m² comparisons; user visual approval required |
| G4 | Fabrication, numbering, DXF and shop drawings | BLOCKED BY G3 | Manufacturing constraints, DXF/CAD verification, schedules and shop drawings; await chief technical PASS |
| G5 | Product integration and formal release | BLOCKED BY G4 | Clean install, full regression, performance, recovery, cross-endpoint sync; chief technical PASS + owner release approval |

**Current stop point: G0.** No large-scale generator rewrite or promotion of a source baseline until G0 is passed. The reported 0.8.6-dev is a recovery target, not yet a verified repository baseline.
