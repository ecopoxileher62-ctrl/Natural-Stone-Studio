# R5 / R6 回归 fixture 交付报告（WorkBuddy）

## 结论
R5（原生 ELLIPSE 弧）与 R6（凹边界 + 孔洞）fixture 已生成，端到端跑通并通过**独立审计**。PR #53 留下的两项 fixture 缺口（`regression_cases.json` 中 R5/R6 的 `status: fixture pending`）已关闭。

## 产物
| 文件 | 说明 |
|---|---|
| `work/curve-inputs/ellipse.dxf` | R5 输入：1200×600mm 椭圆弧嵌入直线边界 |
| `work/curve-inputs/concave_hole.dxf` | R6 输入：L 形 3000×2200 边界 + ⌀600 圆孔 |
| `work/fixtures/ellipse/` | R5 正式结果（seed 43） |
| `work/fixtures/concave_hole/` | R6 正式结果（seed 3） |
| `work/fixtures/ellipse_seed{7,11,59}_pass/` | R5 其余通过种子 |
| `work/fixtures/ellipse_seed23_violation/` | R5 失败证据（2 块 aspect>2.6） |
| `work/fixtures/concave_seed{13,31,41}_violation/` | R6 失败证据（窄砖） |
| `work/fixtures/concave_seed47_crash/` | R6 崩溃证据（生成器异常） |
| `solve/make_fixtures.py` | fixture 生成器 |
| `solve/audit_fixtures.py` | 独立审计脚本 |
| `solve/fixture_audit.json` | 独立审计结果 |
| `solve/probe_ellipse.py` / `ellipse_probe.json` | 椭圆几何参数可行性扫描 |
| `solve/solve_case.py` | 通用联合选形求解器（任意 case） |

## 独立审计结果（不采信生成器自报）
| 门禁 | R5 ellipse | R6 concave_hole |
|---|---|---|
| 原生实体逐字节一致 | true | true |
| 边界覆盖差 | 0.0 mm² | 0.0 mm² |
| CAD 面数 | 38/38 | 38/38 |
| 重叠 | 9.31e-10 mm² | 9.31e-10 mm² |
| 孔洞 | 0 | 0（域含孔但铺装无内孔） |
| 悬线/切割 | 无 | 无 |
| 缝端误差 | 0.0 mm | 0.0 mm |
| 弦差 | 0.0 mm | 1.14e-13 mm |
| 双计数超 8 | 无 | 无 |
| 四岔/近四岔/交叉 | 0/0/0 | 0/0/0 |
| 最小缝间距 | 0.4573 | 0.4606 |
| 分级/净板违规 | 0 | 0 |

## 重要发现：junction unit 口径
`junctions.audit` 的近四岔判定以 `sqrt(domain_area / stone_count)` 为单位。**`domain_area` 必须是真实轮廓域面积，不是 `width × height` 包围盒**。曲边或带孔域与包围盒差距很大：

| case | 包围盒 unit | 真实域 unit | 包围盒口径 near | 真实域口径 near |
|---|---|---|---|---|
| ellipse | 444.26 | 405.85 | 4（误报） | 0 |
| concave_hole | 416.75 | 356.31 | 12（误报） | 0 |

用包围盒会把通过的结果误判为失败。生成器与 PR #53 的审计脚本本身用的就是真实域面积（`audit_curves.py:129` 的 `math.sqrt(domain.area / expected_faces)`），本轮新写的 `audit_fixtures.py` 起初误用了包围盒，已修正。

## 椭圆 fixture 的设计约束（踩坑记录）
`native.collect` 对 ELLIPSE 按 `radius = max(|major|, |minor|)` 计算粗弦数，因此：

- 宽扁椭圆（a=1500, b=260）→ 18 段，端点转角 30°、中间 1.7–4° → 端点大转角 + 密集段必然把一条边界边切碎成多个语义角 → 石头 9/9 越界。
- 已验收的 `arc.dxf` → 5 段，转角全 4.34° 均匀 → 角簇规则可合并为一条语义边。

R5 fixture 复现 arc.dxf 的区间：椭圆宽 1200mm、高 600mm，弧替换顶边中段、两端与直线精确相接 → **12 段，转角全 15° 均匀**。种子 43/7/11/59 全部通过，seed 23 仍有 2 块 aspect>2.6。

## 失败方向如实记录
- R5 旧构型（内向弧 / 半椭圆 / 换半径）：全部 bind 失败或 9/9，见 `solve/ellipse_probe.json`。
- R5 seed 23：2 块砖 aspect 3.14 / 3.28，超分级上限 2.6。
- R6 seed 43/13/31/41：凹角内角处出窄砖，有效宽度 145–190mm，低于分级下限 200mm；不随净板尺寸（1000×500 / 800×400 / 700×350）变化，属凹角几何固有限制。
- R6 seed 47：生成器抛 `Unmapped or collapsed boundary edge`。
- 求解器尝试：纯缝形重选（基线）无效；接触点位移对 R6 窄砖无效（窄砖源于凹角顶点，两侧砖共享该点）；缝形重选还会把 near 从 0 推到 20。

## 边界
本端只交付 fixture、证据与独立审计，不改核心生成算法、不改阈值、不改锁定样本、不整合 main、不放行、不跑 120 m²。R6 凹角窄砖与 seed 47 崩溃属核心算法层遗留，需 Codex/总工裁定。
