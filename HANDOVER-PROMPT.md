# 交接提示词（复制给接续端即可开工）

> 你接手 Natural Stone Studio（碎拼自然石材铺装生成器）的 G0 收尾工作。仓库
> `ecopoxileher62-ctrl/Natural-Stone-Studio`，本地路径
> `D:/02Working software/CHATGPT/碎拼开发工作/NSS-support-work`。
>
> **先读这三份文件再动手**：`HANDOVER-20261215.md`（交接总说明，含当前状态、待办、
> 纪律边界、复现命令）、`development/records/G0-CLOSURE/README.md`（G0 11 项完成标准的
> 逐项证据）、`development/records/G0-CURVE-SUPPORT/G0-SUMMARY.md`（G0 阶段总结）。
> 另外 `AGENTS.md` 是仓库的工作纪律，`TASK-BOARD.md` 是任务状态。
>
> **当前状态**：G0 的 11 项完成标准全部 PASS，项目负责人视觉验收已通过，全部成果已推送到
> GitHub。**唯一未完成的动作是把 G0 集成栈合入 main**：PR #58
> （`feature/g0-attribution-fix` → `main`）在 pull_request 事件下 CI 全绿，但 main 的分支
> 保护要求 `governance` context 全部成功，而该 workflow 在 push 事件下那一遍以
> `github.event.before` 为基准，会把「已存在的署名日志被修改」判为失败。根因与两条处理
> 路线见 `HANDOVER-20261215.md` 第四节（路线 A 改 CI 触发范围，推荐；路线 B 改写历史，
> 风险高）。
>
> **纪律（项目负责人裁定，不可违反）**：
> 1. 现有的铺装分块形态已验收，修复只允许改共享缝自身的形状——不得移动交汇点、不得重新
>    分配砖块、不得改动石材数量与布局。生成路径里的「移动交汇点」与「分级交汇点修复」两段
>    已删除，不要加回来。
> 2. 锁定的五风格目录 26 个文件、A-field 1.0、源 DXF、分级阈值（140 mm / 0.15°）、
>    原始意向图由 hash 锁定，不要改。
> 3. 0.8.6-dev 产品线已按裁定放弃，补丁并入 `product-source/` 只作存档，不再投入工作量。
> 4. 阈值不得编造：曲率阈值全部由 `references/originals` 五张登记原图标定。
> 5. 没有实际测过的项目必须标 NOT VERIFIED，不得提前宣称通过。
> 6. 用户只做视觉与施工功能验收，其余技术检查由你自行完成；不要把技术裁定退回给用户。
> 7. 每批改动必须新增一份 `development/updates/*.json` 署名日志（字段 `author_name` /
>    `endpoint` / `session_id` / `timestamp` / `task` / `issue` / `branch` / `base_sha` /
>    `summary` / `files`（逐个路径，不能写目录）/ `validation`）；**已存在的日志不可修改，
>    只能新增**。校验：`python tools/verify_attribution.py --base <base-sha>`。
> 8. 改动后必须跑：`python tools/verify_governance.py`、`python -m unittest discover -s
>    tests/governance`，以及各记录目录下的单测（命令清单见 `HANDOVER-20261215.md` 第八节）。
>
> **待项目负责人裁定两项（不是技术阻塞，不要自行放宽门槛）**：60 条缝掰弯后有效边计数达 9
> （既有分级带 5–8，总纲 6.3.1 的口径是「不得为保住计数而放弃掰弯，也不得擅自放宽既有
> 门槛」，所以本轮按总纲执行并如实记录）；已验收样本净板阻断 1 → 4（1170×570 是历史压力
> 试算值，总纲荒料规格须由用户或厂家模板确定）。
>
> **G0 合入 main 之后**：按 `governance/DEVELOPMENT-ROADMAP-AND-ACCEPTANCE-GATES.md` 开 G1
> （Issue #44 已存在，`architecture/g1-contracts` 分支已在），并把
> `governance/PROJECT-STATE.json` 的 `active_gate` 从 `G0` 推进。
>
> 汇报要求：说事实、给数字、如实标注 NOT VERIFIED，不要用「基本完成」这类模糊表述。
