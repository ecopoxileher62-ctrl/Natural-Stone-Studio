# Development checkpoint

- Canonical repository: `ecopoxileher62-ctrl/Natural-Stone-Studio`
- Last reported development candidate: `0.8.5-dev`
- Baseline archive expected: `NSS-0.8.5-dev-full-source.zip`
- Repository source import remains pending; the complete source archive bytes have not yet been imported.
- **Visual rejection (user feedback, 2026-12-12):** the newly generated 0.8.5-dev paving result does not meet visual acceptance and is worse than the previous A/B frozen visual results.
- 0.8.5-dev is therefore a geometry experiment only. It must not replace, overwrite, or be described as visually accepted relative to the A/B frozen baselines. Its mechanical/straight-edged output is not an approved production style.
- Preserve A and B as separate frozen visual reference baselines. Never merge their styles into one profile, and never use generated or web imagery in place of the user's original reference images.
- Formal visual evaluation remains 120 m², with full-layout and close-up comparisons against the corresponding original user reference. Geometry hard-gate success cannot compensate for visual failure.
- Next development direction: return to the A/B baseline generation chain and identify the architectural change responsible for visual regression. Do not continue tuning the 0.8.5 experimental dual-graph output as the production path. Any alternative algorithm must first reproduce or exceed the A/B frozen visual quality while retaining the project's geometric and CAD hard gates.
- Import must preserve the complete source tree, tests, benchmark evidence, manifests, packaging metadata, release/checkpoint documents, and the A/B frozen baseline assets with their hashes.
- After import, verify repository tree paths/count, compare source checksums, run focused tests and A/B 120 m² regression, then tag the imported baseline.
- Future work: branch from the latest canonical main; commit changes; run tests; open PR; review and merge; all other environments pull the merged commit before continuing.
