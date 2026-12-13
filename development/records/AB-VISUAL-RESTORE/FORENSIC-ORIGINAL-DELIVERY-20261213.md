# 2026-12-08 A/B historical generation provenance — source-time and irregular snapshots
**Executor:** ChatGPT / Chat / AB-FORENSIC-20261213. **PR:** #43 (draft). Evidence-only; no generation rerun, visual approval renewal, product changes, or formal gate release.

## High-confidence original timestamps (UTC)
Original Project Library metadata, not ZIP member timestamps:
| Original Library artifact | Created UTC | Bytes | SHA-256 |
|---|---|---:|---|
| A-balanced.png | 2026-12-08 12:45:15 | 202114 | `49a18a1d49cbe669dd9b7d6663df8f64d8f192f7397e590660202549edca5325` |
| B-balanced.png | 2026-12-08 12:45:17 | 185056 | `586ed56b4a1bf625eaa511c3608cbc0a391b2108aa3e0f0bb7b5dca5fb6ccbac` |
| balanced_stone_review.py | 2026-12-08 12:45:17 | 10175 | `84c38c7adeea0c4244710761d98169ca0eb9c20a53ee38d7e1420ed78ac25ba0` |
| balanced_stone_geometry.py | 2026-12-08 12:45:18 | 7379 | `9c626551388aa8973102666afe4f4becee3be5e2c14658aa62d9164a93b960ea` |
| detail_stone_review.py | 2026-12-08 12:50:08 | 10954 | `99eecb0f7b563a707541ad213fd4e97382b15e88bbdedc75938110e08ac0dfa4` |
| stone-irregular-review.png | 2026-12-08 13:07:34 | 239894 | `20658cd017650c9f5f98f2f3c7d9cc6e6a174ad91887a91033c2d55056389367` |

Both balanced scripts were saved within 3 seconds of the corresponding PNGs. They are contemporaneous same-batch evidence, **not proof of exact runtime arguments**. Later detail scripts must not be substituted silently. The balanced review source iterates candidate seeds `999+i`, where `i` ranges over an argument-controlled number of trials, and selects a result by score; it **does not log selected seed, persist candidate rankings, save NPZ, or export CAD/DXF**. Original actual --trials, winning seeds, terminal logs and A/B original CAD are not recovered. Do not attribute historical defaults or seeds from later releases to these PNGs.

## Irregular four-panel: original parameters AND geometries recovered
Project Library paths:
- `/碎拼软件开发/06_历史版本归档/阶段实验包_待核验/stone-visual-baseline-and-irregular.zip`, 4139482 bytes, SHA-256 `8e435b7ba5f056f2da994a7d1c1d0b8056136b08f42253645e4e06fd2d74130a`
- `/碎拼软件开发/06_历史版本归档/阶段实验包_待核验/stone-irregular-recheck.zip`, 6880300 bytes, SHA-256 `66c9352dbf1a9d1d35baed00a17fdc4bb30faef2211c89ab8d39e1ad2f96bb68`.

The former ZIP contains `experiment/irregular_paving.py` (ZIP local timestamp Dec 8 21:06:48, consistent with UTC+08:00 / 13:06:48 UTC), each of four case JSON/NPZ/PNG written at local 21:07:04–21:07:18, and `runtime.txt`. The approved collage was created at 13:07:34 UTC. The four stored PNGs align with the collage quadrants at normalized template correlations **0.99545, 0.99551, 0.99590, 0.99582**, respectively; these are montage comparisons (not pixel-exact full collage).

| Quadrant | Original files under experiment/ | Selected seed in ORIGINAL JSON | Original seam objects | Original face count | Pixel differences on replay from original NPZ |
|---|---|---:|---:|---:|---:|
| upper-left A L-shaped | A-L.{json,npz,png} | 1024 | 356 | 120 | 0 |
| upper-right B L-shaped | B-L.{json,npz,png} | 1021 | 304 | 109 | 0 |
| lower-left A angled | A-angled.{json,npz,png} | 1027 | 347 | 117 | 0 |
| lower-right B angled | B-angled.{json,npz,png} | 1023 | 285 | 97 | 0 |

The scripts and snapshots are authentic pre-existing saved assets: each `.npz` stores sampled shared-seam points, and each JSON stores `generated_seeds`, `seed`, `boundary_vertices_mm`, `area_m2`, and geometric diagnostics. Read-only replay loaded the original NPZ and called the archived `irregular_paving.render` with archived `detail_stone_review.graph`; all four outputs matched the corresponding original standalone PNGs at **zero pixels difference**. This is precise geometry-to-image replay **without running any generator or searching seeds**.

The archived JSONs report ~120m² per irregular outline with 0 bad shared-edge ownership and 0 four-way nodes, but some shape and effective-edge *screening failures* remain. These are not formal construction-acceptance results.

A separate `NSS-20261208-irregular-evidence-and-derived-CAD.zip` delivery was created locally: original scripts, original four NPZ/JSON/PNGs, four newly exported DXF with boundary layer `0A-景观主线` color 4 and original single shared seams layer `OF-填充` color 251, plus empty numbering layer `0F-铺装编号` color 7. **DXFs are newly derived from the immutable NPZ and explicitly NOT historical original CAD; they do not confer production compliance.** Delivery ZIP: 6696613 bytes SHA-256 `ab564e51ce416f104215c5c2908dbfc4ecfb8c0a6445693df0c6190ec7518d4c`. The original ZIPs remain in the Project Library and must be preserved unchanged. The conversation artifact is available to the user for Codex transfer; the binary ZIP has not yet been committed to GitHub.

## Remaining blocker and gate
- A-balanced / B-balanced actual winning seeds, trial count, runtime logs, and original CAD remain **NOT RECOVERED**. Code review suggests the contemporary renderer may not have created any CAD files at all; do not imply existence of an original CAD without evidence.
- For the irregular collage, all four original seeds, candidate lists, complete JSON status, original source, and original coordinate snapshots **ARE RECOVERED**; terminal stdout outside JSON remains unknown.
- Do not re-run default seed searches or modify approved geometry. To recover the original A/B rectangular geometry, investigate the precise 12:45 runtime execution or another saved snapshot and prove equivalence against locked PNGs before any reproduction.
- Construction hard-gate repair follows exact A/B recovery and full A/B technical checks, **then** formal 120m² generation. Avoid user reapproval of already locked visual references.
