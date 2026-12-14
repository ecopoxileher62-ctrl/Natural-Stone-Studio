# 原始 A · 三组独立生成小样

2026-12-14 · Codex · Codex Desktop Windows · AB-A-FIELD-01a26cea · 任务 AB-A-FIELD · #6 / PR #43 · codex/g0-pin-corners · 基线 c116b9a866401e898d0910bcaa4f57d1a233a1e3。登记及试验限额见 #6 的 7684196886 和 7684264073，推送回读后在同一 Issue 释放。

用户否决 P09 错位五件的砖形与咬合，要求从生成算法重来、先看小样。保留之前冻结文件及 P05，暂停 P09 分切。此次独立试验针对 A 的整片风格，未改已归档软件、默认生成入口及历史 CAD。**仅待视觉确认，未放行施工，暂停后续和正式 120 m²。**

[下载后离线对照](a-field/review.html) · [原图](../../../references/originals/A/REF-A-original.webp) · [小样 1](a-field/joint/43/sample.png) · [小样 2](a-field/joint/44/sample.png) · [小样 3](a-field/joint/45/sample.png)。页面点选编号从 1 开始，对应 geometry.json 的 owners 索引加 1，浅绿表示实际共缝邻居。编号只作视觉定位。

## 生成与证据

- field_style.py 对当前 A 核 SHA，复用 G0-REF-PROBE 的 216 个邻近对。89 个封闭区中仅 58 个未触边的区域提供面积分位数，165 个弦样本提供法向偏移二阶矩。原图局部重复，观测不可视为独立样本。[生成输入](a-field/style.json)不含任何原始坐标、轮廓、接缝链或拼贴单元。
- field_generator.py 重新布置带面积权重的站点，按面积分位数分配目标，初始小块避邻，求共享顶点并匹配方向分位数。field_balance.py 对全网共同约束材料宽度、横纵比、交点间距和夹角。field_joint.py 按两侧偏移统计配置缓弯，先对候选缝两侧计数和验尺寸，再统一写入唯一共缝。固定每缝 5 种、两次遍历，未逐件手调。join 前的初稿仍在 v1/43、v2/43 原位，前者曲线起伏过密，后者双侧起伏仅 8/90。
- field_sample.py 直接输出零宽逻辑缝和边界 CAD。回读对比每条线的全部坐标，验证每一块两侧归属、全网覆盖及拓扑。PNG 只从 DXF 回读线条绘制，未编辑。每组目录含 geometry.json、network.dxf、sample.png、audit.json。所有目标与归属按生成顺序记录。
- [验证](a-field/verification.json)含环境、文件 SHA-256、边数分布、邻接及试算超限项。固定输入无换种。首样重算一次，所有共缝坐标、节点和归属完全一致。跨机浮点一致性未证。离线 Edge 1280 和 390 宽度均通过三图切换、选砖、邻接与清除测试。

|小样|边界 mm|seed|砖数|共缝|双侧起伏|每侧扣 15 mm 超限|
|---|---|---|---|---|---|---|
|[1](a-field/joint/43/network.dxf)|3750×1600|43|38|90|17/90|0|
|[2](a-field/joint/44/network.dxf)|3750×1600|44|38|92|17/92|0|
|[3](a-field/joint/45/network.dxf)|3000×2000|45|38|94|16/94|第 12 块|

双侧起伏按 7 个等距位置两侧偏移均超过弦长 1% 统计。原图 33/165，不能替代视觉判断。三组闭合、面积、无四岔、两种 5–8 边计数、有效宽和长宽比通过，仅为本批回读口径。仍有边角接近三角形、局部比原图规整，未验证所有环起点、尖楔、细颈、通长缝或任意边界。按现有 GRADER 三组均无 P 级，S 面积约 23%、36%、41%，级配未通过。面积最小的约五分之一仍有 2、3、3 对相邻。试算净板 1170×570 mm 沿用历史测试值，厂家输入未知。不能用样本统计宣称跨项目稳定。

## 复现

依赖与 P09-LOSS.md 相同，环境版本见验证文件。仅在缺少输出目录的临时副本执行下面命令。保留原始 A 和 G0-REF-PROBE。生成阶段有 style.json 即可，不读取图像。初稿可选运行 field_sample.py 0 v1 和 0 v2。Node 需能解析已安装的 playwright。

```text
python field_style.py
python field_sample.py 0 joint
python field_sample.py 1 joint
python field_sample.py 2 joint
python field_verify.py
python field_review.py
node check_field_review.cjs
```

接续先读用户对小样的反馈。未确认前不外推 B、产品或正式大样。确认后继续处理形态风险、面积级配、净板等施工限制。
