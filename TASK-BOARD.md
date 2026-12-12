# Task Board

Last initialized: 2026-12-12. This file is a durable index; GitHub Issues are the operational task records.

| ID | Priority | Task | Status | Owner | Acceptance / evidence |
|---|---|---|---|---|---|
| MIG-001 | P0 | Inventory all project files, source archives, wheels, patches, reports and reference assets | IN PROGRESS | Integration lead | Preliminary report: `migration/LIBRARY-INVENTORY-PRELIMINARY-2026-12-12.md`; full pagination, hashes and archive inspection still required |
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
