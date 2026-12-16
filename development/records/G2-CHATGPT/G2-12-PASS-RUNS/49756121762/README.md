# G2-12 final full-workflow PASS — run #49756121762

GitHub Actions [Run #49756121762](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/actions/runs/49756121762) completed **SUCCESS** on commit `e6690c8f564fd48961105bf8815ac60fbdbf4487`.

- G2 regression: **119/119 PASS** (89.111 s).
- Four native CAD fixtures each invoked the frozen G0 generator exactly once using style A, seed 43 and their frozen preflight count; all four G0→G1 result conversions passed.
- G1 generation-result schema, semantic topology, source mapping, request/result JCS binding and request-ring reconciliation: PASS.
- Governance integrity: PASS.
- Recovery integrity: PASS.
- Governance unit tests: **30/30 PASS**.
- Named attribution: **49 update logs / 120 changed paths PASS**.

## Fixed matrix

| Fixture | Count | Original source SHA-256 |
|---|---:|---|
| ARC | 38 | `c70e1f0f650975ea86ce1889e54f1e3fc47b80bfed29128f61f711940ffa8837` |
| SPLINE | 37 | `1bc2532ddcec3a89d3d4721c19a4269d0458fa294f20b0c2f6f70e6e63b1db87` |
| bulge | 39 | `b32bcf447b31c89d9712c3dbb7f4492245cae195c39911d91db94163d3067b61` |
| hole | 39 | `7ed6b68bac0a855be42d5628d6435e1bcd0cdc748848317227728a29d100cd48` |

All use style A, seed 43 and diagnostic net 1170×570 mm. No retry, seed scan, style matrix or G0 source modification.

## Exact artifacts (90-day retention)

| Fixture | Artifact ID | ZIP SHA-256 |
|---|---:|---|
| ARC | 16978792263 | `87c9e8202177e42bcd8ff41f63478771127fc1300ea592b67b6666f4f40a52ad` |
| SPLINE | 16978127969 | `4b7dae6718623b7b6ab39714cb77f78d5d0ebb0a56f50b1703d49a77802bcc92` |
| bulge | 16979471316 | `d21b338dfa39e6e15c5a8cc473299b89c2a503acc0ee59df3a4183ad7fbd55a2` |
| hole | 16979546123 | `f9ec1171de90750d22dbb241a26c619c54993ae1967f0b2608745ee345a53bbd` |
| G2-11 ARC | 16978467146 | `c08a65e5c55ad2b5abe1b787d4af3aa94bc4a818a9508378432a869a33b3edb8` |

See `artifact-manifest.json` for exact URLs, sizes and checksums.

**Disposition:** G2-12 is DONE/PASS for its fixed four-fixture diagnostic scope. Overall G2 remains NOT VERIFIED. Nine production tolerance values remain candidate/not approved; the original A-120m2-seed23 CAD remains NOT RECOVERED; actual vendor stock specification/height proof remains missing; production design/fabrication/delivery QA remain NOT VERIFIED. G3 remains BLOCKED. Do not promote diagnostic fixtures to production acceptance.
