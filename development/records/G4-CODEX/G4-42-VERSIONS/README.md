# G4-42 桌面版本与分区参数

Codex · Windows Desktop · 2026-12-28 · PR #103 · 基线 6892119。任务与署名见 development/updates/G4-Codex-20261228-versions.json。

按用户最新要求暂停性能工作。检查工作台发现 load_preset 总是重置全部区域。现在单区只更新本区，保存全部区域时保留各区覆盖并绑定计算图纸摘要，阻止其他图纸按编号误用。单套参数兼容原 JSON。主版与另一历史版本并列，图层共用，缩放、平移独立。标题按实际净轮廓面积汇总，区别于引擎分档验收口径。套用主版恢复各区参数，可撤销，保留下一种子。仅主版用于 DXF。未改动生成器、质量门及 G5。自定义图仍仅存档，风格保持强度未开放。

沿用 G4-40 的 Python 环境和路径。将 desktop.py 和 check_regions.py 复制到同级空目录运行 python desktop.py，使用 G4-28-CONTROLS 的两份真实历史布局及 application/fixtures/two_small_regions.dxf。Qt 离屏 1366×700 见 compare.png、desktop2.log、versions.nssproj。主版 28 块、对比 35 块，main.dxf 回读通过但有 6 处既有偏差，仅供设计试用。

双区真实生成见 actual、regions.log、regions.nssproj、regional.json、regions.dxf。A 风格 1200×1200 种子 43，两区各 6㎡。偏大等宽 5 mm 得 14 块，偏小穿插 3–8 mm 实际 3.36–7.93 mm 得 17 块。两区面积分布检查通过，合图回读 31 块、63 缝、0 分缝偏差。脚本第一次调用了不存在的 load_project，改用 open_project 后通过。首次日志保留。python -m pytest tests/application -q 见 final.log，51 通过 1 跳过 6 子测通过。未验收其他风格及复杂边界。Codex 单写至同步，下一步画布选区与参数联动。
