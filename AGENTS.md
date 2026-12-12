# AGENTS.md — Natural Stone Studio

This file is mandatory for every human and AI contributor.

## Source of truth
- Highest-priority product authority: `docs/master-spec/NSS_Product_Requirements_Technical_Control_Master_V2.0.md`. All endpoints must read it in full before planning or implementing. Older V1.0 documents and summaries are historical/secondary and cannot override V2.0.
- Five style reference register: `references/ABCDE-ORIGINAL-IMAGE-REGISTER.md`. Each task binds exactly one original style image; no generated/web substitute is allowed.

- Repository: https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio
- `main` is the integrated baseline.
- Read `README.md`, `DEVELOPMENT-CHECKPOINT.md`, `CURRENT-VERSION.json`, `TASK-BOARD.md`, `DECISIONS.md`, and `SYNC-PROTOCOL.md` before work.
- Never assume a newer version number means a more trusted baseline.

## Before editing
1. Fetch the latest `main` and inspect its commit SHA.
2. Check Issues, open PRs, branches, and the task board for conflicting work.
3. Claim or create a GitHub Issue.
4. Create a task-specific branch from the latest `main`.
5. Restrict changes to the issue scope.

## During and after work
- Never force-push or overwrite another contributor's work.
- Do not commit secrets, tokens, credentials, private user data, or unrelated files.
- Preserve original user reference images byte-for-byte; verify SHA-256.
- Add/update tests for behavior changes.
- Record commands actually run and exact pass/fail results.
- Update the checkpoint, task board, changelog, and handoff when applicable.
- Submit a PR; do not directly push to `main` unless the repository owner explicitly authorizes a narrowly scoped exception.
- Do not merge your own PR unless explicitly authorized.

## Truthful status
Use only PASS, FAIL, or NOT VERIFIED. A report, test script, or verbal claim is not proof that a test ran. Distinguish geometry validation from visual acceptance and production readiness.

## Product hard constraints
Follow the latest owner-approved master specification. Existing known constraints include: arbitrary closed CAD boundaries; default joint width 0 mm; at least five genuine semantic edges per stone; no triangles/four-sided stones/four-way junctions/cross-junctions/long continuous seams; natural faceted-organic outlines; P/M/S area targets and ranges from the approved specification; 120 m² formal visual evaluation; DXF layers `0A-景观主线` ACI 4, `OF-填充` ACI 251, `0F-铺装编号` ACI 7. If sources conflict, stop and record the conflict rather than guessing.

## Public repository warning
This repository is public. Never upload API keys, access tokens, passwords, private credentials, confidential third-party data, or personal information unrelated to the project. User-approved project references may be public only under the owner's explicit direction.

## Mandatory development roadmap and acceptance holds
- Follow `governance/DEVELOPMENT-ROADMAP-AND-ACCEPTANCE-GATES.md` for all work.
- G0, G1, G2, G3, G4, and G5 are mandatory HOLD points. Stop at each gate and request whole-stage review by the ChatGPT chief technical lead. Do not proceed to the next phase until an explicit PASS and release instruction is recorded in `governance/ACCEPTANCE-LOG.md`.
- Developer self-tests or another endpoint's approval do not constitute chief technical acceptance.
- Routine fixes within an approved phase may proceed autonomously; changes to core architecture, generator route, hard constraints, reference images, visual standards, fabrication rules, or gate sequence require prior review.
- At a HOLD point, submit the exact candidate commit SHA, reproducible commands, full logs, metrics, raw outputs, failure cases, regression comparison, and known limitations. Missing evidence = NOT VERIFIED, not PASS.
- Never start large-scale core-engine rewrite while G0 baseline selection is unresolved. The reported 0.8.6-dev state must be recovered from actual source artifacts and verified, not inferred from conversation/version labels.
