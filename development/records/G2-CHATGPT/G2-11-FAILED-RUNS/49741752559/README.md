# G2-11 failed integration run — 49741752559

This is the exact evidence record for the third G2-11 integration attempt. It is a failure of the old archived-segmentation adapter path, not a G0 generator failure.

- Tested commit: `f1d5952d8af364a60a04f3c14863ca02eea762f0`
- G0 generator: invoked exactly once; return code 0.
- G0 local quality gate: PASS.
- G1 conversion: correctly rejected with `G1_REQUEST_RESULT_BOUNDARY_MISMATCH` (request mappings 144; fresh G0 mappings 142).
- The source-only request boundary and exact ring reconciliation were not present in the tested commit. This run therefore does not test the subsequent correction.

The exact GitHub Actions artifact is retained at [artifact 16972922122](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49741752559/artifacts/16972922122) for 90 days. ZIP SHA-256: `9c394e096dffca65825c9f85fc17e7528cf04b560d7e644537440d6529a9caf4`.

The original artifact includes the source DXF, G0 geometry/report/DXF, worker failure, NDJSON transcript and generated preview. The preview is diagnostic-only and must not be used as a visual acceptance reference. Exact extracted failure and job messages, plus the per-file SHA-256 manifest, are retained in this directory.
