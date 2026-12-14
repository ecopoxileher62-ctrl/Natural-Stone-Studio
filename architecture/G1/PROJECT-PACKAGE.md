# G1 Project Package, Revision and Recovery Contract

## 1. Project package
Proposed native extension: .nssproj. A project is a versioned package with a readable manifest and managed immutable assets. The working project may be directory-backed for incremental saves; portable .nssproj is a packaged snapshot. The exact container implementation is an adapter choice, but the internal logical structure is fixed:

- manifest.json: project ID, schema version, revision, units, coordinate frame, created/updated timestamps, application version.
- source/cad/: original CAD files, immutable and SHA-256 indexed.
- source/references/: original user images, immutable and SHA-256 indexed.
- config/styles/: immutable StyleProfile snapshots pinned by the project, including source image SHA, feature-model version and descriptor payload. The reusable user-level Style Library is managed outside individual project packages; each project retains a self-contained snapshot/reference so later library edits or archive operations cannot silently change an existing run.
- config/regions/: per-region style, stock, parameters and boundary revision.
- model/: normalized regions, canonical nodes/seams/faces/adjacency and edit revisions.
- runs/<run-id>/: exact request, response, engine build, seed, dependency/tolerance versions, diagnostics and result hashes.
- history/: append-only command journal and revision index.
- qa/: design/fabrication/delivery reports with rule versions and evidence hashes.
- delivery/: numbering registry, detail registry, nesting plans, statistics and export manifests.
- autosave/: recoverable snapshots, separate from committed project revisions.

Paths are relative to package root. Every binary/source asset has size and SHA-256. No credentials, external absolute paths or private account data are stored.

## 2. Revision model
A project revision is immutable after commit. Commands create a new revision with parent revision, command ID, actor, timestamp, affected entity IDs and before/after hashes. Generation runs bind to exact project, boundary, style profile, fabrication spec and parameter revisions.

A project save writes to a temporary package, validates manifest and referenced hashes, flushes data, then atomically replaces the target. Keep a recoverable previous snapshot until the new package is verified. Never overwrite the only valid project copy.

## 3. Undo/redo
All user edits are commands, not direct widget mutations. A command stores its inverse or sufficient before-state to reverse safely. Undo creates a new revision that points to the prior state; it does not erase history. Redo reapplies the command only if its expected revision and dependencies still match. A conflicting edit is rejected with a recoverable conflict message.

A shared seam edit is one transaction updating the seam and every incident face. It cannot partially update only one side.

## 4. Autosave and crash recovery
Autosave stores a recoverable journal/snapshot at a configurable interval and after major operations. On crash/restart, verify journal sequence and hashes, offer recovery of the latest valid state, and preserve the last committed project. Failed recovery must not corrupt the source package.

## 5. Dependency invalidation graph
- Original CAD/source units/transform changed → re-import, boundary validation, all region runs and downstream outputs stale.
- Boundary geometry changed → boundary validation, generation, design QA, fabrication QA, numbering where affected, details, nesting, stats and exports stale.
- Reference original/profile changed → generation and all downstream outputs stale for that region.
- Stock/process/kerf/allowance/thickness/quantity changed → generation constraints and fabrication checks stale; geometry may need regeneration; nesting and downstream delivery stale.
- Generation parameters/seed changed → generation and all downstream outputs stale.
- Interior geometry edit/shared seam edit → topology, design QA, fabrication, affected numbering/details/nesting/stats/exports stale.
- Numbering policy changed → numbering labels, indexes, drawings and reports stale; geometry remains valid.
- Detail grouping/dimension policy changed → details and sheet outputs stale; geometry and fabrication results remain valid unless a fabrication parameter changed.
- Sheet layout/export settings changed → delivery files stale; geometry remains valid.

The app must display stale state and block export of stale derived data as current.

## 6. Background jobs and concurrency
Only one mutating command may commit to a given project revision at a time. Background generation/nesting/exports run against immutable snapshots. A job result is promoted only if all input revisions still match. If inputs changed while it ran, retain the result as historical and mark it stale. Cancel is cooperative and preserves a checkpoint/diagnostic trail.

## 7. Integrity and migration
On open, validate schema version, required assets, SHA-256, revision chain and referential integrity. Missing assets are reported with exact paths and recovery options. Migrations are explicit, versioned, tested on a copy and reversible where feasible. Unknown optional metadata is preserved; unknown required schema fields block unsafe open/write.
