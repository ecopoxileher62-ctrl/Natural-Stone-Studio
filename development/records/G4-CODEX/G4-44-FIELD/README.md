# G4-44 实图和自定义风格复测

Codex · Codex Desktop Windows · 2026-12-28 · 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 · codex/g4-visual-1224 · 基线 529d9bcb20f81d9b4130c278ad787ba0db24e1bb

针对弧形带孔、尖端和狭窄区域生成失败，按边界约束分配初始点，保护内外圈与转角间距，调整尖端共享节点。自定义图小样在几何合格但分级失败且目标块数不超过 40 时增加一次同种子整板求解，复核几何和面积份额后才替换，保留 before-refit。未降低门槛。应用入口见 planar.py，引擎及测试见 research/g2_chatgpt。

## 实图

原件宁波碎拼.dxf、南京大区碎拼.dxf 见本目录。A 风格，默认 1800×1200 mm。宁波单区无孔，种子 43、44 各 127 面，分缝偏差 112、101。南京 25 区，第 14 区尖端在原尺寸未通过，单独指定 1800×1800 补测，软件不会自动改尺寸。复用首轮 19 区，另生成 3、5、6、8、14、25 区合图。仅重生带一个孔的第 25 区，种子 43 改为 44。NJ-hashes.json 记录其余 24 区完整数据一致。前后各 1096 面，分缝偏差 626、628。四份 DXF 原轮廓、孔洞及围合回读面积差均为 0 mm²，详见 audit.json。南京仅 10 区通过面积分级。未验证原荒料全图一次生成，不能签发施工合格结论。

## 自定义图

使用 G4-28-CONTROLS/small/input.dxf 12㎡、1200×1200、固定种子 43，五张登记原图逐张通过自定义入口。首轮 styles.log 面积通过 6/15，最终 verified.json 通过 15/15，15 份 DXF 围合面积差均为零。各风格三档分缝数据互异。仍有分缝偏差，未做 120㎡ 正式视觉验收。对比见 ABCDE.png、field.png。tests.log 为 73 通过、1 跳过、11 子测试通过、8411 警告。

## 复核

复制证据目录到同级新目录运行，避免覆盖。仓库根目录设置 PYTHONPATH 包含根、src、application、development/records 下 G0-LIVE-REGION、G0-FIVE-JUNCTIONS、AB-VISUAL-RESTORE、NSS-NATURAL-SEAM-QUALITY-001 及 research/g2_chatgpt。OPENBLAS_NUM_THREADS=1，PYTHONUTF8=1。直接运行 audit.py 和 visual.py 复核保存结果。初轮 field.py、rest.py 的成功数据已保留。固定 NSS_FIXED_SEED_TEST=1 运行 final.py，恢复普通环境运行 check.py、exports.py、audit.py。固定种子模式运行 verified.py、compare_final.py、visual.py。其余 patch、日志和探索脚本为中间实验与失败记录，不应用到当前代码。

下一步先解决南京 14 区原尺寸排布，再复核全图分级。性能及 G5 暂停，不发包。
