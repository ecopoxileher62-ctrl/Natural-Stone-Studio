# P09 五件加工余量与固定邻区试算

2026-12-14 · Codex · Codex Desktop Windows · AB-P09-ALLOWANCE-01a26cea
任务 AB-P09-ALLOWANCE · Issue #6 · PR #43 · codex/g0-pin-corners · 基线 dae9f607cc3e38863a87adcb3194996fcb292df8。写入登记见 #6 的 7682536914、7682594215、7682632306，提交和远端核验后在同一 Issue 交接释放。

[离线试算页](p09-loss/P09-check.html)下载后用浏览器打开。[相邻实图对照](p09-loss/P09-comparison.png)来自实际 CAD。[五件明细](p09-loss/P09-net.csv)与 [毛板定位](p09-loss/P09-blank-check.dxf)、[相邻闭合件](p09-loss/A-pair-check.dxf)、[独立加工缝](p09-loss/P09-cuts-only.dxf)均仅供验证。

## 原料约束

沿用总纲 5.1–5.5 和 DECISIONS.md 的待定加工输入。仓库无已核实的供应商锯缝、修边与方向限制。0.8.6 的 fabrication.Stock.usable 对长宽各扣两倍单侧锯缝与修边之和。按每件一张 1200×600 mm 毛板、可自由旋转、四边等扣计算。旧 R05 占宽 597.64272 mm，短向总余量 2.35728 mm，每侧最多约 1.17864 mm。每侧 1.178 可放、1.179 越界。不能据此确认现场可加工。

沿用 0.8.6 tests/test_cutting_export_destination.py 中的试算输入，每侧锯缝 5 mm 加修边 10 mm，净区 1170×570 mm。新 R05 占宽约 568 mm，每侧上限约 16 mm，试算剩 1 mm。P09 五件可放。A/B 30 件中，旧案超限 P09-R05、P05-02，新案仍超限 P05-02，按要求保持 P05。旧版 cutting_manifest 按最小面积矩形判断，对新 R05 和 B P49-01 与连续旋转结果不一致。未修改历史程序，页面同时提示旧版结果。未证明批量套裁、工艺公差或现场加工能力。

## 变更及证据

只调整 P09 新增加工分区。保留五件编号、邻接、P05 和冻结原共缝。先用支撑方向求净宽，右侧候选受 R04 边数阻断，左侧落在已有顶点 585，调整内部加工交点。首次面积回补使 R02 超边，改为切向回补，再对两段加工线各作一次缓弯比较。未换种子。两类支撑各限六次、每类 30 秒，末轮两条曲线共限 20 秒。失败与入选样本按顺序保存在 p09-loss 下的 baseline、support、left、balanced、transfer、curved JSON。

- [回读记录](p09-loss/verified.json)含位姿、原坐标、摘要和整网检查。五件有效边 8、8、8、7、8。固定邻区 11 个闭合编号，A 整网叠加 132 面。A 15 件双向共 4546 个环起点，毛板放置逆变换核对 985 个顶点。B 复用原回读数据并核对哈希。
- 相对[上一版](P09-FIVE-PIECES.md)，5° 口径最长近直段从 540.77 降至 511.72 mm，加工线总长从 2934.37 降至 2909.76 mm。局部放射状直段和接近处仍需改善。没有视觉放行。
- 6 项单测通过。Edge 离线桌面及手机宽度核验切换、无效输入、临界值与超限提示，见[截图](p09-loss/browser-check.png)。完整 A/B 的细颈、尖楔、级配、加工和软件流程仍未放行。未执行正式 120 m²。

## 复核与接续

在本目录按前批环境设置 PYTHONPATH，包含仓库根、只读 0.8.6 源码及 CAD 依赖。使用 Python 3.12 普通模式，保留断言。以下命令只读。取得工厂参数时用实际单侧毫米数替换示例。优先核对 P05-02 的可用余量及旧版清单与实际旋转定位差异，保留现有几何。后续按相邻实图处理剩余直段，再查完整 A/B。

```text
python -m unittest -v test_p09_loss test_p09
python p09_stock_loss.py --revised --kerf 5 --trim 10
```

如需重建，在没有 p09-loss 输出目录的临时副本中依次运行。保留上批 p09-repartition 和冻结输入。浏览器检查使用已安装的 Edge 与 Playwright，需让 Node 能解析 playwright。

```text
python p09_stock_loss.py --baseline
python p09_support.py
python p09_net_support.py
python p09_balance_loss.py
python p09_transfer.py
python p09_loss_curves.py
python export_p09_loss.py
python plot_p09_loss.py
python p09_loss_view.py
node check_p09_view.cjs
```
