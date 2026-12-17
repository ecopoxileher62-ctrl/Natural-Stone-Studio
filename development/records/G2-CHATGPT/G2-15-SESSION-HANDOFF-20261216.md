# G2-15 session handoff — 2026-12-16

- Repository: `ecopoxileher62-ctrl/Natural-Stone-Studio`
- Issue #61 · Draft PR #70
- Branch: `chatgpt/g2-core-20261216-r2`
- Code/test head: `ecf935db84220eb614f418e4be511fc0d7af3109`
- CI: #49789643718 SUCCESS
- Owner: ChatGPT / Chat
- Session: `G2-15-CHAT-20261216`

## Verified

- Managed asset resolver supports exact-SHA lookup restricted to `asset_kind=source_cad`.
- Unknown digest, wrong asset kind and ambiguous same-SHA entries fail closed.
- G0 preflight and exact source-byte read accept an explicit managed resolver.
- When a managed resolver is supplied, it is authoritative and never falls back to frozen G0 fixture archives.
- 7 new tests; full CI 150 G2 tests (149 pass, 1 optional immutable artifact skip), governance 30/30, schema/recovery/governance pass, attribution 60 logs / 157 paths.

## Boundary

This is byte identity and preflight binding only. No arbitrary DXF parsing, generic G1 boundary reconstruction or arbitrary CAD generation. No G0/G1 frozen assets or schemas changed. G2 production remains NOT VERIFIED; G3 BLOCKED.

## External inputs still missing

1. Exact A-120m2-seed23 original CAD and same-run manifest.
2. Genuine supplier-issued stock specification and original bytes.
3. Live app-managed asset store and trusted host manifest pin.
4. Evidence-backed approval for all nine production tolerances.

Two Library archives remain inaccessible to raw-byte materialization/read:
- `NSS-20261208-irregular-evidence-and-derived-CAD.zip` (6,696,613 bytes)
- `NSS-AB-historical-source.zip` (1,019,000 bytes)

## Next

G2-16: general native DXF ingestion, G1 source entity/span/ring/hole mapping and fail-closed topology validation. Keep the G0 generator, four fixed fixtures and G1 v1.0 unchanged. No generator invocation.
