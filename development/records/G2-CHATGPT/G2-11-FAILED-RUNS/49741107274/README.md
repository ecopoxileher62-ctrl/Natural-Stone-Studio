# G2-11 failed CI attempt — Run 49741107274

This is preserved failure evidence, not a G0 generator failure. The worker returned a correlated failed terminal before generator invocation because the generic operation-schema selector looked for a missing `generateRequest` definition. G1 v1.0 uses the dedicated generation request/result schemas.

- Generator invoked: **false**
- G0 output produced: **none**
- Root cause: generate schema routing, corrected in commit `0adbc552fe230c58b6aeb43f1d01ecf220bf8234`.
- Original Actions artifact ID: `16972955300`.
- Original ZIP SHA-256: `787a537f48972883bfd5976e1e6db94fc6421dd01826fde9479f92660d89241c`.

Files:
- `ci-artifact.zip`: exact downloaded CI artifact bytes.
- `failure.json`: extracted worker failure and generator_invoked=false evidence.
- `job-messages.jsonl`: exact accepted/start/failed NDJSON transcript.
- `artifact-manifest.json`: artifact identity, size and SHA-256 values.
