# Balanced A/B original-source I/O forensics — 2026-12-13
**Author:** ChatGPT / Chat. **PR:** #43. **Input:** exact original Library scripts, not the later 0.8.6 variants.

Original scripts and frozen hashes:
- `balanced_stone_review.py`: SHA-256 `84c38c7adeea0c4244710761d98169ca0eb9c20a53ee38d7e1420ed78ac25ba0`, 10,175 bytes, created UTC 2026-12-08 12:45:17.
- `balanced_stone_geometry.py`: SHA-256 `9c626551388aa8973102666afe4f4becee3be5e2c14658aa62d9164a93b960ea`, 7,379 bytes, created UTC 2026-12-08 12:45:18.
- `A-balanced.png`: created 12:45:15, SHA-256 `49a18a1d49cbe669dd9b7d6663df8f64d8f192f7397e590660202549edca5325`.
- `B-balanced.png`: created 12:45:17, SHA-256 `586ed56b4a1bf625eaa511c3608cbc0a391b2108aa3e0f0bb7b5dca5fb6ccbac`.

## AST and explicit write operations
AST read of these exact two files finds **no `ezdxf` import, DXF writer, `np.save/np.savez`, `json.dump`, or other geometry-save call**. These are the explicit output operations:
- `balanced_stone_review.py:251`: `im.resize((1830,1530),Image.Resampling.LANCZOS).save(a.output)`
- `balanced_stone_review.py:252`: `print(a.style,...,counts,...,round(chain))`
- `balanced_stone_geometry.py:164`: `im.resize(tuple(size),Image.Resampling.LANCZOS).save(a.output)`

The review script `main` runs `produce(a.style,999+i,101 if A else 80)` for `i` in `range(a.trials)`, where `--trials` has a 12 default, then selects `min(results,key=...)` and discards the candidate seed identifiers. **The winner's seed cannot be inferred solely from the final PNG, and these scripts do not persist the final shared-seam coordinates.** Later 0.8.6 embedded seeds A=1022 and B=1020 are NOT proof for these earlier PNGs.

## Consequence
The phrase **"original CAD" is not a documented output of this exact historical balanced script**. It *may never have been created*. It remains possible that a separate contemporaneous wrapper, terminal session, or later export produced geometry, but none has yet been evidenced. Hence searching only for an "original DXF" risks a false negative; prefer identifying the original terminal session and untruncated output / any separately retained `seams` in a surviving process artifact. Provenance must be verified before geometry reconstruction. **Do not rerun candidate seed sweep** unless separately justified by new evidence and user authorization.

Read-only scan of eight accessible Library history ZIPs—`natural-stone-cad-preview.zip`, `stone-boxy-review.zip`, `stone-visual-baseline-and-irregular.zip`, `NSS-development-checkpoint-0.6.13.zip`, `nss-project-workflow.zip`, `stone-irregular-recheck.zip`, `NSS-development-checkpoint-0.6.14.zip`, `Natural-Stone-Studio-0.6.4-review.zip`—did not contain binary SHA-256 matches for any of the three locked PNGs. This excludes the scanned archive entries, not the wider personal Library or hidden execution session.

## Portable irregular exact replay
The PR also contains [`replay_irregular_original.py`](replay_irregular_original.py), which reads the original `stone-visual-baseline-and-irregular.zip` NPZ/JSON and historical scripts, paints the four standalone PNGs from original data, and optionally exports clearly marked **derived**, not original, DXFs. No generator, no seed search. The archived originals in the Project Library remain the source of truth. Derived CAD is not a construction certificate.

**Status:** A/B exact historical winning seeds, full original stdout and any independent original CAD remain **NOT RECOVERED**; full A/B construction checks and formal 120m² remain blocked. The four irregular snapshots are precisely replayable with archived source. Old visual approvals are locked and not resubmitted to the user.
