# #75 补充交接 · 真实 CAD 直缝漏检与修复

ChatGPT Work / Work / G3-AUDIT-4f0dd0250b03 · 2026-12-17 17:12 +08:00
分支 work/g3-audit-4f0dd0250b03，上批 717fbb0d6121eb442e443bc6ed9cd3936af5082d，PR #76。补充 HANDOFF.md，末次远端核对及候选 SHA 随 #75。未改历史样板、冻结 G0/G1、#56 阈值、#74 的矩阵或公共状态文件。

## 定位

#72 的结构回读未检查缝形；#73 受管生成实际路径在 joint_selection 后直接输出，未调用 #56 的曲率协调。只读取 OF-填充，排除 0A 原生轮廓。用仓库锁定环境在 development/records/NSS-NATURAL-SEAM-QUALITY-001 下运行 PYTHONPATH=. python3 ../G3-AUDIT/scan_originals.py。original-seams.jsonl 保存两个原始 DXF 的结果和首个违规坐标。指标可重叠。

|归档|内缝|纯直|长直段|弯深不足|
|---|---:|---:|---:|---:|
|#72 A23 施工图|2177|41|78|64|
|#73 A43/44 双区|145|0|8|0|
|本批双区重放|145|0|0|0|

#72 历史样本只做负回归，无替换或重新放行。G2 技术集成与产品分开记录，evaluate_release 返回 scope、shared_seam_readback、product_blockers 和 production_released=false。即使集成 PASS 也不能据此交付历史 CAD。G3 后续大样必须走真实受管路径，外部单独使用冻结 G0 时不会自动获得本修复。

## 修改与实证

用户要求审计并修复。按 #75 限定，先重放原始几何。first/region-001 保留首次成功，replay-first-failure.log 记录第二区边 56 的失败，局部坐标 (718.230287, 892.107936) mm，两侧 7、23。原链连续直段 213.539 mm，既有候选未能同时满足曲率和两侧条件。修订后沿弧长重新分配自身弯深，保留原曲线特征与两端精确坐标，必要时用既有风格候选。单条最多 31 个候选、无换种，双方同时检查，无法通过则拒绝生成。统一在受管子进程写出前处理，同一共享缝只改一次，落盘后重新检查曲率与原有几何硬门。

- 在项目根目录用锁定依赖运行 python3 development/records/G3-AUDIT/replay_seams.py 新空目录。两区分别修复 3 和 5 条，38/26 面，90/55 缝，轮廓未变，CAD 碎片 0，覆盖误差 0。replay/region-001 和 region-002 含实际 network.dxf 与 readback.json。它们是分区 CAD，不能冒充新的整场施工图。
- 另用 python3 development/records/G3-AUDIT/run_managed.py 不存在的目录，在 120 秒上限内仅实跑同一 A43 第一区一次，验证真实入口接入修复。未调参或复跑，38 面、90 条共享缝、修正 3 条，曲率违规 0、四岔 0、重叠 0、面积误差 0。managed-A43.zip 为本批提交的实际输出，442277 字节，SHA-256 f82250b1084c6138d8946f106c307132d0185446be63d82e554e70da007dd9c1。含原始输入、预览、DXF、请求、G1 结果、原生结果和运行清单。仅作内部算法验证，不代表全矩阵、视觉或施工验收。
- seam-tests.log 记录回归。未新开计费资源，实际积分与费用不可见。写入权在 #75 远端核对后释放。#74 下一步须核对预算衔接和真实多种子曲率结果，不能继承原先的 local_pass 作为此项证据。回退仅回退 #76。
