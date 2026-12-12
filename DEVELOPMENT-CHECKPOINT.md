# Development checkpoint — 0.8.6-dev

## User image-source rule
- Only user-supplied original reference images or images explicitly approved by the user may be used as reference assets.
- No generated substitute images, no network images, and no derived contour preview images are saved or used as reference assets.
- A and B are immutable, separate style identities resolved by exact original-image SHA-256.

## P0 source fixes in 0.8.6-dev
- Exact A/B image bytes resolve to their corresponding frozen built-in profiles/configurations regardless of preset name, filename or mutable style ID.
- A/B cannot silently fall through to the generic custom-reference generator.
- All custom image/preset paths pass a common resolver. Unapproved profiles are rejected unless the user explicitly approves the custom reference for the current run.
- The custom profile source digest must exactly match the original image bytes.
- Reference-library bindings verify original-image bytes, profile bytes and image/profile identity together.
- Desktop approval occurs after displaying the original user image and analysis statistics. Derived contour overlays are not saved or displayed as reference assets.
- CLI adds explicit per-run `--approve-reference`.
- Candidate ranking includes reference morphology, orientation and neighbor-adjacency similarity after geometry hard gates.
- Reference-learning neighbor histograms include border-truncated components and use image-resolution-adaptive dilation.
- Candidate morphology corner counts use the same relative contour simplification scale as reference-image contours.
- A receives a wider concavity envelope (30% hull deficit vs B's 16%) for layouts with at least 40 stones; this rule is propagated into optional stock reallocation. It remains a partial correction, not a full A-style shape solution.
- Large-layout contact refinement now has a bounded candidate-rebuild budget; small frozen A/B fixtures retain their historical search path.
- The historical A/B ranking adapter remains unchanged; geometry-derived semantic-edge checks remain independent.

## 120 m² A/B fixed-boundary diagnostic
Boundary: 12,000 × 10,000 mm; 120 m²; A/B separate; requested seeds A=1022, B=1020; original A/B image hashes verified.

| Metric | A | B |
|---|---:|---:|
| Runtime | 28.41 s | 24.98 s |
| Selected seed | 1025 | 1022 |
| Stones | 111 | 104 |
| Shared seams | 376 | 329 |
| Topology errors | 0 | 0 |
| Closed-region errors | 0 | 0 |
| Four-way+ junctions | 0 | 0 |
| Minimum canonical semantic turns | 17 | 13 |
| Median simplified visual corners | 6 | 5 |
| Morphology similarity diagnostic | 37.04 | 44.78 |
| Orientation similarity | 96.66 | 88.43 |
| Neighbor similarity | 56.39 | 81.90 |
| Structural similarity diagnostic | 50.96 | 57.22 |

These are machine diagnostics, not human visual similarity percentages. They remain below the user's 70–80% target. A still has a pronounced concavity/compactness mismatch. Neither A nor B is visually accepted or production-approved.

## Verification and package
- Original 0.8.5 source archive SHA-256: `af1dd0e3ac98b36402b561e92de7358c3d86ae9bcdfaf0c5a1fa55529ed4d1b1`.
- Original archive CRC passed; 216/216 original manifest entries matched.
- Original 0.8.5 wheel: 64/64 package files matched the original source archive.
- 67 focused regression tests passed; compileall passed.
- Full unfiltered suite exceeded the 300-second execution window; not claimed as passed.
- PySide6 desktop runtime unavailable; not verified.
- 0.8.6-dev source archive: `NSS-0.8.6-dev-reference-routing-fix.zip`, SHA-256 `c1eceddf83c66579d54ba569480834c3542652e19a7ae68ea16c31da8ff677c6`; manifest 223/223; ZIP CRC passed.
- Wheel: `natural_stone_studio-0.8.6.dev0-py3-none-any.whl`, SHA-256 `6b6748fbd28edf5f9fb272350eb8c68c0ae324ce7b8fbba00761105a193bb762`; 64/64 package files byte-identical to the source tree.
- Generated preview PNG/SVG and derived contour overlays are excluded from the 0.8.6-dev source package. Only original reference assets remain.

## Remaining P0 work
1. Correct A-style concavity/compactness generation at the shared-seam geometry level.
2. Improve A adjacency fit and reference profile confidence.
3. Re-run A and B separately on fixed 120 m² and compare only against the original A/B images.
4. Do not promote the geometry-only global dual optimizer or claim final acceptance until the user approves visual results.

## Repository note
The source package is built and validated in the working environment. The GitHub repository still holds governance/audit files rather than the full source tree; the package is supplied separately in this conversation.


## 2026-12-12 原图与协同控制补齐

A–E原始二进制、SHA清单、唯一视觉基准规程、控制手册、记录/Issue/PR模板、治理CI已添加。MIG-004原图迁移待远端干净clone复核后记PASS；G0及软件验收不变。详细证据见development/records/REPO-20261212-Work.md。

## 2026-12-12 G0-CX 审计更新

Codex / Codex Cloud / G0-CX-297682a3，#5 只读审计（关联 #1、#6）。两环境各 50/51 通过，历史 A 几何摘要 FAIL；另复现 CLI 检查函数 style_id 未定义。当前 A-r2、B-r2 无内置匹配，未审批被拒。G0 NOT VERIFIED，未修产品。

此前缺 pytest 为旧环境记录。先查看 #5 最新交接、PR 和[审计证据](development/records/G0-CX/README.md)，再执行 `bash development/records/G0-CX/run.sh` 复现失败。历史原包比较仍依赖 #3。


## 2026-12-12 固定环境追加验证

Codex / Codex Cloud / G0-CX-verified-20261212，#5 / PR #25。NumPy 2.2.6 固定审计环境重点51项及追加入口/形态测试通过，详见 development/records/G0-CX-verified。旧失败记录保留，CLI 未定义 style_id 独立异常未修复。G0未放行，下一步 #6 总工复核恢复与复用边界。


## 2026-12-12 固定环境追加验证

Codex / Codex Cloud / G0-CX-verified-20261212，#5 / #6 / PR #25。固定 NumPy 2.2.6，其他依赖沿用 G0-CX/requirements.txt。['============================= 51 passed in 12.29s ==============================', '============================== 13 passed in 1.00s ==============================']。实际日志本目录，恢复原包未改。CLI 的 _inspect_candidate 引用未定义 style_id 仍未修复，完整CLI生成未验收。建议放行后显式传递解析身份，修改两调用点并回归40块边界。G0仍 NOT VERIFIED。下一步 #6 复核恢复检查点及复用边界，#3历史原件和#7真实多端保护仍缺证据。写入权释放、最终提交及远端获取见#5。回滚通过新署名更正。 证据 development/records/G0-CX-verified。
