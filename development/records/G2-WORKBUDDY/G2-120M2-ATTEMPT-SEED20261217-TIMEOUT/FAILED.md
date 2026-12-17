# G2 独立基准尝试：seed=20261217，执行超时（失败样本，已保留）

日期：2026-12-17。执行端：WorkBuddy / WorkBuddy Windows。

- 意图：用冻结 G0 五风格引擎，单 seed 单次生成独立 120m² 基准（不冒充历史 seed23）。
- 参数：A / seed=20261217 / 16766×7153mm / budget=82s（large_sample.py 默认值）。
- 结果：`TimeoutError("shape budget")`，执行 1m36s 后触发冻结引擎内置超时保护。

根因：`large_sample.generate()` 默认 `budget=82.0` 是该引擎内置的执行超时上限，不是几何/阈值/风格参数。历史 120m² 达标样本 A-120m2-seed23 的 report 记录 `seconds=267.86`，A-120m2-seed1022=199.97，均远超 82s。因此 82s 对 120m² 规模不适用，与 seed 无关。

处置：按纪律不 seed scan、不换 seed、不放宽任何几何阈值；仅将冻结引擎的执行超时上限提高到足够值后重新运行（超时上限不影响几何决策）。本次失败样本原状保留，未生成任何伪造产物。
