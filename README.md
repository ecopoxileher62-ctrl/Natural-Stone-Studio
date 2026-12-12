# Natural Stone Studio

Canonical public repository for the Natural Stone Studio software.

## Start here — mandatory

1. Read the complete [Product Requirements & Technical Control Master V2.0](docs/master-spec/NSS_Product_Requirements_Technical_Control_Master_V2.0.md).
2. Read [AGENTS.md](AGENTS.md), [DECISIONS.md](DECISIONS.md), [Development Roadmap & Acceptance Gates](governance/DEVELOPMENT-ROADMAP-AND-ACCEPTANCE-GATES.md), [Acceptance Log](governance/ACCEPTANCE-LOG.md), [Current Checkpoint](DEVELOPMENT-CHECKPOINT.md), [Current Version](CURRENT-VERSION.json), [Task Board](TASK-BOARD.md), [Sync Protocol](SYNC-PROTOCOL.md), and [ABCDE Original Image Register](references/ABCDE-ORIGINAL-IMAGE-REGISTER.md).
3. Check the active Issue and gate before making changes.

## Current status — 2026-12-12

- Current reported development checkpoint: **0.8.6-dev**.
- 0.8.6-dev archive and wheel hashes are recorded in DEVELOPMENT-CHECKPOINT.md; their contents still require independent recovery/reproduction and baseline review.
- Last visually reviewed candidate: 0.8.5-dev, explicitly **NOT ACCEPTED**. The 0.8.6-dev formal visual acceptance is also **NOT VERIFIED**.
- The complete application source tree, tests and reproducible build workflow are **not yet present on main**. This repository is not currently a verified buildable software checkout.
- The only active development phase is **G0 — historical recovery and authoritative baseline selection**. See [Issue #6](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/issues/6).
- G1–G6 are blocked until sequential chief technical acceptance and owner approvals.
- A/B image hashes are recorded in checkpoint evidence; standalone original upload provenance remains to be verified. C/D/E original binary migration is pending.
- No formal software release is declared.

## Product summary

The product follows V2.0: arbitrary CAD/DWG space boundaries, single-reference style learning, natural stone layout, generation-time stock constraints, three quality gates, manual editing, numbering, detailed shop drawings, batch stock nesting, engineering statistics and DXF output.

V2.0 explicitly cancels seamless base-unit generation/repetition/export. Do not reintroduce it without a new owner-approved specification revision.

## Collaboration

GitHub is the single source of truth for active code and task state. ChatGPT conversation, Work and Codex must use separate Issue branches and PRs, synchronize latest main SHA at session start and before submission, and follow the single-writer handoff protocol. No endpoint may assume instant synchronization.

Repository: https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio
