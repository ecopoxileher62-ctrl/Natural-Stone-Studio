# WIN-RUN · Windows 10 实机运行与几何一致性核验

执行者：WorkBuddy
开发端：WorkBuddy Windows
会话标识：NSS-WB-20261213-0047
任务：G0 候选在 Windows 的运行证据 + 历史几何摘要差异定位（关联 Issue #1、#5、#6）
分支：feature/windows-runtime-verification
基线 SHA：185a5067cb7deabac97ee0163022207f452a2cd1

本目录只放实测证据。候选源码来自 recovery/0.8.6 只读恢复包（未修改原包；修补仅发生在临时解包副本的 `__main__.py`，补丁来自 Codex #25 的 development/records/CLI-FIX/inspection.patch）。

## 环境

Windows 10 22H2；Python 3.13.14（venv，隔离目录在本地工作区，不入库）；依赖见 requirements-win.txt（numpy 2.2.6、shapely 2.1.2、scipy 1.18.1、ezdxf 1.4.5、Pillow 13.0.0、opencv-python-headless 5.1.0）。恢复包解包后用 `tools/verify_recovery.py --extract` 校验通过才继续。

## 实验与上限

- 假设 A：恢复候选在 Windows 上能复现归档的历史夹具几何。
- 假设 B：当前 A-r2 可在实用时间内走通自定义参考生成路径。
- 上限：历史夹具 240 秒；当前 A 小边界（3000×2000 mm = 6 m²）240 秒，超时即停；不扫 seed、不扫参数、不重试两轮以上。
- 成功标准：种子、块数、拓扑与违规标记与归档一致（假设 A）；当前 A 在小边界内产出可验收布局（假设 B）。

## 结果一：历史夹具在 Windows 可复现，且"摘要不一致"已定位

`scripts/fixture_run.py` 复跑候选内置 STYLE_DENSE（内置旧 A）与 STYLE_LARGE（内置旧 B）夹具，4000×3000 mm：

| 项 | Windows 本轮 | 归档（Codex base.jsonl） | 结论 |
|---|---|---|---|
| STYLE_DENSE seed / 块数 | 1022 / 14 | 1022 / 14 | 一致 |
| STYLE_LARGE seed / 块数 | 1021 / 12 | 1021 / 12 | 一致 |
| 闭合区域错误 | 0 / 0 | 0 / 0 | 一致 |
| 违规标记 | angle_or_aspect 4、concavity_or_waist 3、grazing_boundary_join 1、under_five 2、weak_boundary_stone 4 | 完全相同 | 一致 |
| 几何最大坐标偏差 | 2e-06 mm（STYLE_DENSE）、0.0 mm（STYLE_LARGE） | — | 几何等价 |
| WKB 摘要哈希 | fbf1a57e… / 609ef823… | 28cdabcd… / 382642e7… | 不一致 |

结论（对 #5 的重要更正）：Codex 报告的"历史 A 几何摘要 FAIL"不是几何回归，而是跨环境 WKB 序列化差异。Windows 用 shapely 2.1.2，归档环境用 shapely 2.2.0；两者种子、块数、拓扑、违规标记完全一致，最大坐标偏差 2e-06 mm。逐点对照见 compare-report.json。含义：基线必须锁定 Python 与 shapely 版本，并以容差比较替代跨版本字节摘要；不能用"摘要不等"判为候选损坏。

## 结果二：当前 A-r2 自定义参考路径在 Windows 不可用

命令（在修补后的候选根，边界 3000×2000 mm，seed 1022，`--approve-reference` 仅表示开发端诊断运行，不代表档案或视觉批准）：

```
PYTHONPATH=. python -m natural_stone_studio generate boundary-small.dxf output-A-small \
  --image ./current-A-r2.webp --seed 1022 --approve-reference
```

结果：退出码 124（240 秒超时，无输出、无产出目录），与 Codex 在 Linux 上 120 m²/60 秒超时同向。45 秒 faulthandler 采样栈见 cli-hang-profile.txt：最内层位于 `core/global_graph_generator.py:259` 的 `_triangulated_scaffold` 候选点接受判定，调用链为 `__main__._generate → reference_paving.generate_reference_candidate → engine.generate_global_graph_candidate → global_graph_generator.generate_global_graph`。同时 `__main__.py:188-192` 显示单次 CLI 会跑 3 个随机种子配置再加 1 个 `repair_stranded_pockets` 配置，即最多 4 次完整生成。单独调用 `_triangulated_scaffold`（默认配置、同一小边界）耗时 0.02 秒、238 点，说明瓶颈不在该函数单次执行，而在多候选重复的完整生成链。

定位状态：症状与结构已确认，单次运行的精确热点未逐函数定位（不做无上限重试）。按 #25 的既有方向（growth_shape_score → substantial_notch_count）继续，或改走"仅内置档案可运行"的降级路线，需下一端裁定。

## 结果三：内置档案输出与参考图在尺度与密度上明显不符（视觉证据）

previews/compare-STYLE_DENSE.png、compare-STYLE_LARGE.png 为"候选内置原图（已退役旧 A / 旧 B）｜候选引擎输出"对照。输出仅 14 块 / 12 块，单块尺度远大于参考图中的板块，缺少大中小混排与自然凸凹，与 #1 记录的 A concavity/compactness 不匹配一致。说明：即便在候选自己的内置档案上，输出也达不到 V2.0 视觉门槛；这支持 #5"保留恢复包、暂缓基线晋升"的建议。

注意：本对照使用候选内置的旧 A / 旧 B 原图，仅证明引擎可运行与当前形态水平，**不是当前 A-r2 / B-r2 的视觉验收**，不得计入用户验收。

## 复跑方式

1. `python3 tools/verify_recovery.py --extract <新目录>` 校验并解包恢复候选。
2. 按 requirements-win.txt 建 venv 并安装。
3. 在候选根执行 `python scripts/fixture_run.py`（本目录 scripts 内，需复制到候选根或设置 PYTHONPATH）。
4. 用 scripts/compare_geometry.py 对照任一归档 base.jsonl；用 scripts/render_preview.py 出图。

## 状态

Windows 运行：候选内置档案路径 PASS（历史夹具可复现，几何等价）。当前 A-r2 自定义参考路径：FAIL（超时不可用）。视觉：NOT VERIFIED（本目录对照不是验收基准）。G0 状态不变，仍不晋升基线。
