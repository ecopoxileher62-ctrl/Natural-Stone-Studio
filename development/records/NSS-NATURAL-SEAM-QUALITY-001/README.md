# NSS-NATURAL-SEAM-QUALITY-001 · 内部共享分缝自然曲率统一质量规则

2026-12-15，WorkBuddy 执行。分支 `feature/natural-seam-quality-001`。
任务来源：项目负责人 2026-12-15 下达的《Natural Stone Studio｜内部共享分缝自然曲率
缺陷统一修复令》。

## 目录

| 文件 | 内容 |
|---|---|
| `ROOT-CAUSE.md` | 真实代码根因、测量证据、阈值标定来源、修复位置 |
| `CURVATURE-GATE-SPEC.md` | 公共共享接缝曲率质量检测规范 |
| `FIVE-STYLE-REGRESSION.md` | ABCDE 五风格固定回归与生成路径证据 |
| `DXF-VERIFICATION.md` | 落盘 DXF 回读与 AutoCAD 实测 |
| `seam_quality.py` | 公共曲率质量门（五风格共用） |
| `seam_curvature.py` | 共享接缝曲率协调层（修复） |
| `calibrate.py` | 从原始意向图标定阈值，产出 `thresholds.json` |
| `thresholds.json` | 标定结果 |
| `five_curved.py` | 五风格生成路径（规则内置在共享缝选择前） |
| `apply_rule.py` | 对已验收锁定样本执行公共规则 |
| `run_regression.py` | 五风格固定回归与前后对照页 |
| `style_metrics.py` | 风格身份指标（相邻面积比、面积分位、弯深弦长比、反向弯折比例） |
| `probe_seam.py` | 单缝诊断工具 |
| `test_seam_quality.py` | 自动化测试（12 项） |
| `product-patch/` | 0.8.6-dev 产品包补丁（diff）与新增公共质量门模块 |
| `product-source/` | 补丁并入后的真实产品源码（该产品线已按裁定放弃，不再往下做） |
| `evidence/` | 回归数据、前后对照页、AutoCAD 回读、产品前后报告 |

## 复现

```text
cd development/records/NSS-NATURAL-SEAM-QUALITY-001
python calibrate.py                 # 阈值标定
python -m unittest test_seam_quality # 自动化测试
python run_regression.py <已验收样本解包目录> <输出目录>
python five_curved.py A 43 <新目录>  # 生成路径
```

依赖与锁定一致：Python 3.12、numpy 2.2.6、scipy 1.15.3、shapely 2.1.2、
Pillow 13.0.0、ezdxf 1.4.5。原始意向图取自仓库 `references/originals/`，未使用任何
生成图或网络图。

## 项目负责人裁定（2026-12-15）

1. 产品侧补丁并入源码树（`product-source/`），0.8.6-dev **直接放弃**，主线只保留五风格
   候选引擎。
2. **不重新分配砖块**：只把直线的曲率按意向图的曲率微调。协调层里的"移动交汇点"
   手段已整体删除，修复只改共享缝形状。
3. 曲率取自各风格自己的意向图弯深分布。

## 结论摘要

- 产品真实生产路径（0.8.6-dev 参考风格，落盘 DXF）：纯直线缝 270 → 0，明显长直段
  42 → 0，图层与颜色合同不变，AutoCAD 2024 实测可读。
- 五风格生成路径新建 15 例：纯直线、长直段、弯深低于风格范围全部为 0。
- 五风格已验收锁定样本执行公共规则：内部纯直线缝 16 → **0**，明显长直段 64 → **0**，
  弯深低于风格范围 16 → **0**，15/15 例节点审计通过、分块与布局未变。
- 代价：60 条缝在掰弯后让对应石材的有效边计数达到 9（分级门槛 5–8），4 例各有
  1–2 块不再满足历史净板 1170×570 试算值；均如实记录，待项目负责人裁定口径。
- 风格身份指标（弯深弦长比、反向弯折比例、相邻面积比）修复前后保持在已验收
  五风格复核表允许的区间内。
