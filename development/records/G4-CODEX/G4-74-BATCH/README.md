# G4-74 多区与多板编辑
2026-12-30T11:49:39.3472195+08:00 Codex · Codex Desktop Windows · G4-74-BATCH-20261230 · PR #103 #85 #100 codex/g4-visual-1224 · 区域管理支持从共用或指定区按项复制并更新变化区。Shift 多选、框选追加、反选、锁定及解锁。三区实算51板108缝围合误差0，仍有35处分缝偏差，未施工放行。 Codex 单写，检查点为本条所在提交。

基线 23333a3de5384ff8e7f47b2900f70b4144792a14。修改 application/nss_app/ui/workbench.py，避免整套覆盖各区意向、尺寸等独立参数。选择来源后可复制意向、荒料、尺度、比例、分布、保持或接缝。应用变化包含目标区域所有待应用参数，锁定冲突在写参数前拦截。编辑石板中 Shift 点选，Ctrl 框选追加，支持已选区域内反选及锁定其余板。几何变形仍为单板操作。

Windows Python 3.12，Qt offscreen，1366×768。仓库根目录运行 python development/records/G4-CODEX/G4-74-BATCH/flow.py，PYTHONPATH 包含仓库根目录、src、application、research/g2_chatgpt 及 development/records 下 G0-LIVE-REGION、G0-FIVE-JUNCTIONS、AB-VISUAL-RESTORE、NSS-NATURAL-SEAM-QUALITY-001。首次用共用参数作来源，未选区铺装不变但共用设置会显示待生成，见 first.log。增加来源选择后复测见 flow.log、batch.png、multi.png。three.dxf 三个12㎡矩形，1800×1200，C/A/C。original.json 初生成30处偏差；按第二区仅套接缝后4/4/0 mm，原分缝不变；重生成前两区，第三区完整相等。跨区多选锁定、冲突回退、撤销重做、保存重开通过。final.json、out.dxf、report.json 为终态及真实回读。35处偏差保留警告。未调整质量门。
python -m pytest tests/application -k "not fabrication" -q -rs 见 tests.log，75通过、1跳过、14排除、6子测试通过。真实生成另由 flow.py 执行。
下一步用独立 Windows 试用环境复验启动、原生对话框、框选追加和跨机项目重开。未打包，P5取消，不做评分，性能与G5暂停。
