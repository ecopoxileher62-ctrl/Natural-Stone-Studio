# Multi-agent GitHub Sync Protocol

## Repository
`ecopoxileher62-ctrl/Natural-Stone-Studio` — public repository. Public visibility permits anyone to read and clone; write access remains permission-controlled.

## Session start
1. Fetch latest `main`.
2. Read the required control documents listed in `AGENTS.md`.
3. Inspect open Issues, PRs, and active branches.
4. Confirm the task is unclaimed or coordinate with its current owner.
5. Branch from the latest main commit.

## Task isolation
- One Issue = one accountable task owner.
- Separate branches per task and contributor.
- Avoid concurrent edits to the same core modules.
- If overlap is unavoidable, coordinate before editing and nominate one integration owner.
- Record branch, base SHA, and changed paths in the Issue.

## Delivery
A PR must include scope, changed files, tests actually run, results, benchmark data when relevant, known limitations, and next steps. Link the Issue and update project control files. Attach large binaries as GitHub Release assets or another approved artifact store; keep manifests and SHA-256 checksums in Git.

## Integration
- Required checks and review must pass before merge.
- Rebase/merge only after fetching current main and reviewing conflicts.
- Never force-push main.
- After merge, every active agent fetches main before continuing.

## Notifications and freshness
Use GitHub Issues, PR subscriptions, repository Watch notifications, and commit history to detect changes. Notifications are hints, not proof of synchronization: always fetch and compare the latest main SHA.

## Recovery
If an agent finds unexpected commits, a changed baseline, missing files, or contradictory requirements, stop edits, preserve local work on its branch, and report exact SHAs and paths. Never resolve by deleting or overwriting unknown work.
