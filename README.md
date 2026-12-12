# Natural Stone Studio

Natural Stone Studio is the canonical source repository for the natural-stone paving design and CAD generation software.

## Source of truth

- The default branch is the authoritative integration baseline.
- Every development session must begin by fetching the latest default branch and reading `DEVELOPMENT-CHECKPOINT.md`, `VERSION`, and the relevant release notes.
- Work must be committed to a dedicated feature branch. Do not overwrite the default branch with an older local snapshot.
- Before integrating, run the focused regression suite, compile/package checks, and the relevant geometry benchmark. Record unverified checks honestly.
- Merge completed work back through a pull request or an explicitly reviewed commit.
- After integration, all other workspaces must pull the latest commit before making further changes.

## Product constraints

The product is a general-purpose natural-stone paving generator, not a one-off drawing or a fixed-shape template.

- Support arbitrary closed CAD boundaries, including concavities and holes.
- Preserve shared seam ownership and reconstruct closed stone regions without duplicate seams.
- Every stone must have at least five real semantic edges; no triangles, four-sided stones, four-way junctions, long continuous seams, or cross-junctions.
- Natural outlines should combine organic curves, controlled facets, and local straight segments; avoid pebble-like smoothing and mechanical Voronoi appearance.
- Default joint width is 0 mm.
- DXF layers: `0A-景观主线` (ACI 4), `OF-填充` (ACI 251), `0F-铺装编号` (ACI 7).
- The 120 m² benchmark is the formal visual evaluation area. Geometry passing does not imply visual acceptance; compare only with the user's original reference images.

## Current handoff

- Current development baseline: **0.8.5-dev**.
- The 120 m² rectangular geometry benchmark passed its reported geometry hard gates, but its visual result is **not accepted**: the output remains too mechanical and has not demonstrated the required reference similarity.
- Next focus: morphology-aware natural edge synthesis while preserving topology, exact coverage, and unique shared seams.
- Windows GUI runtime and full unfiltered test-suite status must be reported separately when verified.

## Development handoff protocol

Every commit that changes behavior must update the relevant tests and one concise checkpoint containing:
1. version and commit scope;
2. files/modules changed;
3. tests and commands actually run, with pass/fail counts;
4. geometry benchmark inputs and measured outputs;
5. visual acceptance status;
6. known limitations and the next task.

Never claim that a test, visual review, upload, or release passed unless it was actually performed.
