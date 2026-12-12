# Storage and Asset Policy

Updated: 2026-12-12

## Repository capacity assessment

The GitHub repository API currently reports `size: 13` (GitHub repository-size field, in KB), for the current repository state. This is a very small repository and is nowhere near GitHub's recommended repository-size guidance. This measurement describes the current Git repository storage, not the user's entire Library, local working copies, Git LFS usage, or future release assets.

GitHub's current documentation recommends repositories ideally remain below 1 GB and strongly recommends staying below 5 GB. GitHub enforces a 100 MiB maximum for a normal Git object/file, a 2 GiB maximum for one push, and recommends Git LFS or Releases for large binary files. Git LFS quota and billing are separate from ordinary Git repository size.

## Two-part project delivery model

### Part A — GitHub software repository (continuously synchronized)
Keep this repository focused on material required to build, test, review, and release the software:
- application source code and small text configuration;
- unit, integration, geometry, and regression tests;
- build/package metadata and dependency lock files;
- master product specification and concise technical architecture/decision records;
- current development checkpoint, task board, changelog, handoff, and synchronization rules;
- small reproducible test fixtures only when licensing and provenance permit;
- manifests, SHA-256 checksums, and links/identifiers for external evidence packages.

Do not commit:
- full raw conversation dumps;
- duplicate historical source archives and wheel collections;
- generated previews, 120 m² result dumps, large DXF/PDF/PNG batches;
- full historical ZIP checkpoints;
- large original image collections unless specifically needed as small, versioned test fixtures.

### Part B — Owner-held history and reference handoff package
Prepare separate downloadable packages for the owner to distribute to other development endpoints:
1. `NSS-HISTORY-HANDOFF-YYYYMMDD.zip`: original conversation exports, milestone reports, handoff reports, rejected/accepted decisions, failure analyses, and chronological index.
2. `NSS-REFERENCE-ASSETS-YYYYMMDD.zip`: exact user-provided original images, A/B reference originals, source/provenance index, SHA-256 manifest, and separate derivative/preview index. Never substitute generated or web images for user originals.
3. `NSS-ARCHIVE-CANDIDATES-YYYYMMDD.zip` (optional): historical source checkpoints, wheels, patches, and experiment packages, each with provenance and checksum. Do not mix these with the selected production source tree.

The owner packages are delivered as downloadable artifacts and are not automatically synchronized by GitHub. Every package must include a README, manifest, file sizes, SHA-256, provenance, date, and explicit NOT VERIFIED markers.

## Large files and releases

- Normal Git: source, tests, docs, manifests, and small fixtures.
- GitHub Releases: versioned software installers and distributable build artifacts, where each file is within applicable limits.
- Git LFS: only for assets that must be versioned and actively shared through Git; verify account quota, bandwidth, and billing first.
- External owner-held package: large historical archives, raw conversations, bulk images, and large generated evidence. GitHub stores only a manifest, package name, checksum, and delivery instructions.

Avoid committing ZIPs containing repeated snapshots to normal Git history. Removing a large file in a later commit does not remove its historical storage; use the correct storage method before first commit.

## Integrity requirements

- SHA-256 every delivered package and every original reference image.
- Preserve original filenames and original bytes.
- Record source Library path, source file ID when available, byte size, retrieval date, and package path.
- Duplicate names/sizes are not proof of duplicate content; compare hashes.
- No archive is treated as the authoritative source baseline until its internal source tree, manifest, tests, and provenance are compared and the owner approves the baseline.
- Never include credentials, tokens, passwords, private account data, or unrelated personal information.

## Sync contract

GitHub is the source of truth for active software code and active task status. Owner-held history/reference packages are immutable evidence bundles, identified by version and SHA-256. Every endpoint must:
1. fetch latest main;
2. read AGENTS.md, SYNC-PROTOCOL.md, DEVELOPMENT-CHECKPOINT.md, TASK-BOARD.md, and HANDOFF.md;
3. verify the current commit SHA and active Issue/PR;
4. work on an isolated branch;
5. submit a PR with tests and evidence;
6. update task/checkpoint/changelog/handoff;
7. after merge, fetch main again.

A package distributed to an endpoint is a read-only historical/reference handoff unless a specific Issue authorizes changes. Any corrected or augmented package receives a new version and checksum; never silently replace an earlier package.

## Current migration status

- Current GitHub repo API size: 13 KB (current state only).
- Full application source migration: NOT VERIFIED.
- Complete conversation-history package: NOT CREATED.
- Complete original-image package: NOT CREATED.
- A/B image hashes inside 0.6.15 and 0.6.16 checkpoint archives were independently matched to approved hashes in the round-1 audit; standalone user-upload files still require source-level identity matching.
- Historical candidate archives have only been partially inventoried and hashed.


## ABCDE image asset update — 2026-12-12
- A/B exact bytes verified from the 0.6.15 checkpoint archive; C/D/E exact user-upload originals recovered from `04_意向图资产/CDE原始意向图/NSS_CDE_original_reference_assets.zip`.
- CDE package SHA-256: `5685cd06551b6bf1d446dbc05e4ae58a47a2392134ee13aea4c890cc01bb3054`; ZIP integrity PASS.
- All five image bytes still require migration to GitHub and clean-clone SHA-256 verification. Keep originals in the Library as immutable evidence.
- The 0.8.6-dev source archive/wheel are absent from the project Library folders inspected and must be recovered from the original development workspace or owner upload.


## Combined five-image handoff ZIP — independently re-verified 2026-12-12
- Library path: `/碎拼软件开发/04_意向图资产/NSS-ABCDE-ORIGINAL-REFERENCES-COMPLETE-20261212.zip`
- Size: 684,702 bytes
- SHA-256: `575f8d5fd946a5b9132595ca2765997eed6bf000107c3d4bb9cb62117d91d740`
- ZIP integrity: PASS, 7 entries.
- Extracted all five images; dimensions and SHA-256 exactly match the register above.
- This is a complete owner handoff package in the Library. The five individual binaries are still not committed to GitHub.
