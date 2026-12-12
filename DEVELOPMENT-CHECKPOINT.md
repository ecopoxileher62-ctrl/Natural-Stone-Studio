# Development checkpoint

## Canonical repository
- `ecopoxileher62-ctrl/Natural-Stone-Studio`
- Default branch: `main`
- P0 tracking issue: #2 — Generator visual regression and A/B reference routing bugs.

## Binding user instruction — image provenance
- Use only original images supplied by the user or images explicitly approved by the user.
- Never generate substitute images, never search the web for reference/benchmark images, and never use generated imagery in comparison or acceptance artifacts.
- If the approved originals are unavailable or their identity/hash cannot be verified, stop visual comparison and restore/request the originals. Do not substitute.
- A and B are separate immutable style baselines; one generation uses only the selected style's approved original/profile.

## Current visual regression finding
- User rejected the new output: its stone interlock/adjacency and stone shapes differ substantially from the supplied references and are worse than the previous A/B frozen visual results.
- 0.8.5 global dual-graph optimizer output is a geometry experiment, not a production A/B generation result. Keep it opt-in only; it must not be default, fallback, or promoted over A/B.
- The 0.8.5 benchmark's geometry hard-gate success does not imply visual acceptance. The preview was explicitly recorded as NOT_ACCEPTED.

## Confirmed generator defects from the source audit report
1. Preview route used `optimize_global_dual_partition`, which does not consume A/B reference images/profiles, reference seam network, adjacency constraints, or the A/B seam-shaping recipe.
2. `core/candidate_portfolio.py::candidate_hard_gate_key` omits reference morphology, orientation, adjacency/neighbour degree, and seam rhythm; a visually unrelated but geometrically clean candidate can rank first.
3. `__main__._generate` dispatches to `visual_baseline.generate` only when both built-in A/B style ID and image bytes match. A known A/B original under a custom style ID can fall through to `generate_reference_candidate`.
4. Custom reference approval can be bypassed through CLI `--image` and `--preset`; every generation entry point must use one approval-binding gate and reject unapproved inputs.
5. Preserve the 0.6.94 historical A/B ranking adapter (`semantic_edges=False`) while keeping semantic-edge geometry checks as independent hard gates.

## Additional known defects / limits
- 0.6.37 A/B density scan did not find a common density satisfying all geometry/shape constraints.
- Effective width `area / major_length` fell below 200 mm on some A/B stones even where rotated-rectangle short side passed.
- Local seam deletion fixed some narrow faces but created many aspect-ratio >2.6 violations; local node movement did not reduce the count of aspect-ratio violations.
- 0.6.37 face-first was unacceptable (unclassified faces, stock violations, S=0%) and supports only a single Polygon without holes.
- `layout_scale.py::shrink_sample` scales the user's CAD boundary along with the sample and is not valid for production CAD dimension adjustment.

## Required next actions
1. Freeze the A/B production route; keep the geometry-only optimizer experimental/opt-in.
2. Fix immutable SHA-256 based A/B dispatch, independent of mutable style ID or display name.
3. Enforce reference approval on CLI image, preset, UI, and API/programmatic entry points.
4. Restore visual ranking/adjacency/seam-rhythm constraints without weakening geometry hard gates.
5. Add regression tests for A/B custom-ID dispatch, unapproved reference rejection, stable A/B fixture digest, adjacency/seam-rhythm regression, and independent geometry hard gates.
6. Run A and B separately on the formal 120 m² boundary and fixed seeds, using only the user's original approved images; report full layout, close-ups, machine checks, and human visual decision.
7. Do not claim source fixes until the full exact source tree is imported, modified, tested, and committed.

## Source import status
- This repository currently contains governance/audit documents only; the production source tree is not imported.
- The earlier 0.8.5 archive audit report records a source archive SHA-256 and 216/216 manifest checks, but that archive still needs to be imported into this repository and its source files reviewed/changed here.
- The older Library project control documents identify 0.6.15 as the handoff anchor, while later 0.6.72 and other candidate artifacts exist. No version is promoted solely by its number; establish the exact source lineage before code edits.
- No production source change has been made in this repository yet.
