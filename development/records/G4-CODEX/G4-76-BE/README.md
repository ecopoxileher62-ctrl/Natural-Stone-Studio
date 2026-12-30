# G4-76 B/E 实机失败与选择重排
基线 dc0ec441173263d5db79d3d49ee0b67510f8ab12。问题来自用户 v0.3.7 截图及本机项目的生成记录。74.087394㎡曲线单区，1200×900，偏小，密拼。E 请求44在五个候选均未过，B 请求44首轮边数和长宽比超限，恢复到45曾成功，另次45在读边界阶段被终止，终止来源无法判定。B、E 目录的 before.json、baseline.json 为原始报告，其余为开发中间复测。oldB45 为旧版实际铺装。
## 修正
保留原图、冻结几何门、候选和外轮廓。E 小尺度约束初始板形，B 和 E 小尺度启用已有的共享节点面积协调。整板不合格时尝试联合移动三岔点、调整邻接弧线或沿同一原 CAD 段移动接触点。候选经共享缝、整板、节点、几何、CAD 复核。额外检查多次跨弦或强反弯，用同风格单弧候选替换，同时保护相邻板及已达标的面积分布。依然有受几何限制无法平顺的曲线，未承诺消除全部分缝偏差。不新增评分。P5取消，性能、G5暂停。
新增多选直接重排，操作中临时固定未选中板，全部验证后恢复原锁定集合，预览确认才建立版本。pick.py 用 G4-70 双孔3–8 mm样板，111→112板，未选板不变，撤销、重做、重开及DXF围合通过。test_selection.py 覆盖跨区失败不提交，screens.py 检查预览取消。仅少量板或分离选区可能无合法解。自由节点拖动、自画拆分线、多缝编辑、自定义图解析等截图其余项待续。
## 复验
从仓库根目录加入 application、src、research/g2_chatgpt 到 PYTHONPATH，Windows Python 3.12，OPENBLAS_NUM_THREADS=1，NSS_FIXED_SEED_TEST=1。将对应目录中的 source.dxf 和 request.json 复制至全新目录，再运行 python research/g2_chatgpt/planar_worker.py 新目录。应用测试 python -m pytest 本目录/test_selection.py tests/application -k "not fabrication" -q -rs，77通过，1跳过，14排除，6子测试通过。实际生成单独运行。
B、E、B44、B45、E44、finalB、finalB44、finalE、B44area、B45area 均为中间试验。B45area 平顺后大板份额跌至0.299895，未通过，故增加面积保护并重建。build.log、pack.log、initial-manifest.json.gz 为未发布中间构建。正式以 release-* 日志和 manifest.json.gz 为准。打包使用 application/build_windows_trial.py 新目录 --venv 指向 v0.3.7 已验证 runtime，再用 pack.py 与 launch.py 压缩和复核。
2026-12-30T21:58:03.5796613+08:00 Codex · Codex Desktop Windows · G4-76-BE-20261230 · PR #103 #85 #100 codex/g4-visual-1224 · 修复 B/E 板形、抑制连续反弯、选板重排预览。启动校验8580文件通过。最终三份实测和下载核对另记。 Codex 单写，检查点为本条所在提交。

## 最终证据
runB44、runB45、runE44 为最终三次固定种子原图实测。解压包自带解释器 -B readback.py runB44 runB45 runE44，结果见 result.log 及各目录 readback.json、export.dxf。最初读取时 E 未完成，等待编号完成后已重跑全部。原始外轮廓保持，三区次围合及覆盖误差均为0，B 303板，E 292板。面积占比全部通过，B45大板仅30.00053%，未四舍五入放行。仍有30、31、61处分缝偏差，只供二维试用。compare.py 按用户红箭头相对坐标检查，B45 第256号索引连续反向转角余量由229.6度降至0。其余潜在反弯仍有9、11、10条。最大板包络见各 readback.json，尚未完全贴满荒料。screens.py、detail.py 用软件画布绘制原始真实几何，见 comparison.png、各目录 line.png、grade.png，ui.log 含预览取消验证。B45进程终止原因未确认，不能据本次通过推断所有案件已解决。
2026-12-30T22:00:25.7838027+08:00 Codex · Codex Desktop Windows · G4-76-BE-20261230 · PR #103 #85 #100 codex/g4-visual-1224 · [v0.3.8-trial](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/download/v0.3.8-trial/Natural-Stone-Studio-v0.3.8-trial-win64.zip) 源提交4b70d2ea2fea2d09a1ceba4411bdb18b428946ad，233602380字节，SHA-256 7308cd7a9377121758618d35cf551025a1dbea5f36a871345c71046307053c1b。匿名下载一致。原图B44/45、E44几何及面积过门，DXF回读通过，仍有分缝偏差。下一步对接实机反馈，继续自由节点和自定义拆分线，不做评分。 Codex 单写，检查点为本条所在提交。
