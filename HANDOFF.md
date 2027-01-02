2027-01-02T17:58:17.8615282+08:00 Codex · Codex Desktop Windows · G4-104-MIXED-20270102 · PR #103 #85 #100 codex/g4-visual-1224 · G4-104 块内图层、狭长和带孔初始分区、失败定位及异常恢复。三类图和南京25区续做均回读通过。app-final.log 排除fabrication后135通过1跳过14未选，几何15通过。下一步验证复合通道及无历史项目恢复。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-104-MIXED/README.md)

2027-01-02T17:26:16.5488765+08:00 Codex · Codex Desktop Windows · G4-103-SAFE-20270102 · PR #103 #85 #100 codex/g4-visual-1224 · G4-103 修复导出格式与原图保护、独立中断快照、备份校验及旧式二维轮廓。五区局部重生成、带孔曲线、三种缝和故障恢复共8份DXF回读通过。app.log 排除 fabrication 后126通过、1跳过、14未选。下一步覆盖混合块参照及嵌套曲线，提速和G5暂停。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-103-SAFE/README.md)

2027-01-02T13:49:29.2477852+08:00 Codex · Codex Desktop Windows · G4-102-TRIAL-20270102 · PR #103 #85 #100 codex/g4-visual-1224 · v0.3.11-trial 已发布。独立包普通用户启动、凹弧带孔三种缝、双孔编辑、项目迁移与DXF回读通过，6017项复核通过。匿名完整下载216751883字节哈希一致，见development/records/G4-CODEX/G4-102-TRIAL。三区35处告警保留。下一步收集实机试用反馈。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-102-TRIAL/README.md)

2027-01-02T13:35:14.7142811+08:00 Codex · Codex Desktop Windows · G4-102-TRIAL-20270102 · PR #103 #85 #100 codex/g4-visual-1224 · 基线0d98d47f，工作台和使用说明更新为v0.3.11-trial，版本差异已核对。下一步独立包验测，未发布。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-102-TRIAL/README.md)

2027-01-02T03:40:53.7064901+08:00 Codex · Codex Desktop Windows · G4-101-FLOW-20270102 · PR #103 #85 #100 codex/g4-visual-1224 · 修复重复点、组合调缝及DXF显示。五区128板全部生成，53处分缝偏差。编辑保存及回读通过。app.log 排除 fabrication 后121通过1跳过14未选。记录 development/records/G4-CODEX/G4-101-FLOW。下一步扩展曲线组合实际图验证，提速及G5暂停。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-101-FLOW/README.md)

2027-01-01T21:29:04.1667504+08:00 Codex · Codex Desktop Windows · G4-100-CHECK-20270101 · PR #103 #95 codex/g4-visual-1224 · G4-100 复用队列预测几何并避免整板重复哈希。C 29.59→29.12/28.81 秒，E 104.24→104.53 秒，E2 加量对照 105.92 秒，布局一致，8 次回读通过。专项14、回归119通过，未达10秒。下一步分解 C 校核外耗时。详见 development/records/G4-CODEX/G4-100-CHECK。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-100-CHECK/README.md)

2027-01-01T21:16:09.6540244+08:00 Codex · Codex Desktop Windows · G4-99-MEASURE-20270101 · PR #103 #95 codex/g4-visual-1224 · G4-99 相邻整板复用实验以 measure.patch 保存，默认路径未变。C 29.59→32.48/28.75 秒，E 104.24→104.30 秒，布局一致、DXF 双回读通过，专项14和回归119通过，未证实稳定提速。下一步按 Cref/1/phases.log 拆分共享缝校核候选等待及整板计算。见 development/records/G4-CODEX/G4-99-MEASURE。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-99-MEASURE/README.md)

2027-01-01T20:59:50.9388411+08:00 Codex · Codex Desktop Windows · G4-98-RINGS-20270101 · PR #103 #95 codex/g4-visual-1224 · 整板转角复用。120㎡ C 用时29.22及29.33秒，74㎡ E 104.60秒。三次布局逐项相同、6次DXF通过。119项通过1项跳过14项加工排除，另13项独立测试通过。小样本耗时未达到10秒。下一步定位两轮共享缝候选测量的重复开销。未发包。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-98-RINGS/README.md)

2027-01-01T14:07:18.5631405+08:00 Codex · Codex Desktop Windows · G4-97-PRIORITY-20270101 · PR #103 #95 codex/g4-visual-1224 · 主任务优先实验，C均值32.54秒，E107.40秒，未证实提速，保留原默认。六次布局一致，12次DXF通过，独立12项、应用等119项通过，1项跳过，14项加工排除。下一步定位整板校核成本。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-97-PRIORITY/README.md)

2027-01-01T13:51:28.8340662+08:00 Codex · Codex Desktop Windows · G4-96-NEIGHBOR-20270101 · PR #103 #95 codex/g4-visual-1224 · 预测相邻板变更并复用区域进程池。C平均31.46秒，E平均108秒，4次布局一致，8次DXF通过，119+11测试通过。下一步定位主任务和后备任务争用。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-96-NEIGHBOR/README.md)

2027-01-01T12:08:04.1923537+08:00 Codex · Codex Desktop Windows · G4-95-QUEUE-20270101 · PR #103 #95 codex/g4-visual-1224 · 保留已验证候选前缀，失效后继续遍历未测尾部。C 34.50/30.09秒，E 104.76秒，布局一致，6次DXF通过。119+9测试通过。下一步定位相邻板版本失效。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-95-QUEUE/README.md)

2027-01-01T12:02:23.3894397+08:00 Codex · Codex Desktop Windows · G4-95-QUEUE-20270101 · PR #103 #95 codex/g4-visual-1224 · 恢复中断检查点。首阶段未消耗随机数时复用有效预测，队首失效就地复核，保留候选及质量门。C 36.89/35.31 秒，E 116.45 秒，compare.py C C2 E 对照 G4-94 全布局一致，双缝宽 DXF 回读通过，8 项测试通过。下一步处理重复整板校核。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-95-QUEUE/README.md)

2027-01-01T07:39:56.1493681+08:00 Codex · Codex Desktop Windows · G4-94-SEARCH-20270101 · PR #103 #95 #100 codex/g4-visual-1224 · 交点停滞改为完整有效候选进展，E 157.86→113.45秒，C 34.38→35.17秒未提速。布局同基线，四次DXF回读通过。下一步针对C并行候选失效重放。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-94-SEARCH/README.md)

2027-01-01T03:57:02.8341771+08:00 Codex · Codex Desktop Windows · G4-93-REUSE-20270101 · PR #103 #95 #100 codex/g4-visual-1224 · 仅整板复用 E 201.93秒，未达提速目标，两项实验均关闭，结果一致。下一步追踪移动中间态与终检改善计时。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-93-REUSE/README.md)

2027-01-01T03:53:55.9754194+08:00 Codex · Codex Desktop Windows · G4-93-REUSE-20270101 · PR #103 #95 #100 codex/g4-visual-1224 · 整板围合复用，交点缓存实验整图未提速，默认关闭。双孔两种留缝回读通过，下一步核验默认 E 耗时。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-93-REUSE/README.md)

2026-12-31T23:49:19.6771790+08:00 Codex · Codex Desktop Windows · G4-92-JOINT-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 修复复杂圆弧接点受困，主按钮仅改缝宽保留排板。E 最终157.86秒，布局一致，双缝宽回读通过。未发布，下一步扩展带孔图实测。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-92-JOINT/README.md)

2026-12-31T21:48:10.6801817+08:00 Codex · Codex Desktop Windows · G4-91-TRIAL-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · v0.3.10-trial 已公开发布，匿名下载哈希核对成功。构建标签 1ad8b5c。已测普通用户、双目录、连续编辑与中断续做。下一步接收用户实机反馈。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-91-TRIAL/README.md)

2026-12-31T21:45:41.0341219+08:00 Codex · Codex Desktop Windows · G4-91-TRIAL-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 基线 fe2a78d。首包启动复核出现 pyc 改写，构建校验、排板与编辑子进程统一 -B。新包 6016 文件校验通过，ZIP 216738192 字节，SHA-256 c17cb48266e17b864990f1cc18406b181750fa4d332dfd498610d0a2476d1aa9。待完成桌面复测及发行。 Codex 单写，提交为本条所在提交。 [记录](development/records/G4-CODEX/G4-91-TRIAL/README.md)

2026-12-31T21:35:45.3667757+08:00 Codex · Codex Desktop Windows · G4-90-GROUPS-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 修正取消时完成数量表述，排除自动轮换备份及本机最近路径缓存，保留全部实测项目、失败输入和输出。 复核 71db810 远端可取，下一步独立构建验测。Codex 单写。

2026-12-31T21:35:09.6698660+08:00 Codex · Codex Desktop Windows · G4-90-GROUPS-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 区域勾选组、取消后即时迁移修复，南京 25 区连续编辑与独立 DXF 回读通过。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-90-GROUPS/README.md)。

2026-12-31T20:37:20.9899220+08:00 Codex · Codex Desktop Windows · G4-89-RESUME-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 多区域中断后按版本续做，五区锁板、批量调缝、恢复及 DXF 回读通过。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-89-RESUME/README.md)。

2026-12-31T18:36:45.1581261+08:00 Codex · Codex Desktop Windows · G4-88-BATCH-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · P1 五区混合图面积及几何通过，批量改动隔离与失败重试修复。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-88-BATCH/README.md)。

2026-12-31T18:25:38.4950864+08:00 Codex · Codex Desktop Windows · G4-87-AREA-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · P1 荒料约束下的面积分配，15/15 几何、面积与 DXF 通过，BCDE 和 A 标准几何保持。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-87-AREA/README.md)。

2026-12-31T17:08:33.0666973+08:00 Codex · Codex Desktop Windows · G4-86-MATRIX-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · P1 复杂轮廓跨尺度联调，15/15 几何及 DXF 通过，13/15 面积达标，局部重生成保留其他区。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-86-MATRIX/README.md)。

2026-12-31T16:41:48.2380697+08:00 Codex · Codex Desktop Windows · G4-85-CONTACT-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · P1 固定 CAD 跨段转角，双孔 B 小档面积达标，E 标准仍未达标，两个 DXF 回读围合覆盖误差为零。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-85-CONTACT/README.md)。

2026-12-31T14:26:46.6415940+08:00 Codex · Codex Desktop Windows · G4-84-REGIONS-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · P1 复杂单区复核、区域预检、失败定位及单区重试。15 组小样均有 DXF，13 组面积达标，双孔 B 小及 E 标准仍需处理。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-84-REGIONS/README.md)。

2026-12-31T11:45:58.7615569+08:00 Codex · Codex Desktop Windows · G4-83-TRIAL-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · v0.3.9-trial 已发布，标签 c828c6b，匿名下载 SHA-256 一致。待普通用户实机反馈。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-83-TRIAL/README.md)。

2026-12-31T11:18:15.4801061+08:00 Codex · Codex Desktop Windows · G4-83-TRIAL-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · v0.3.9-trial 构建及非管理员迁移验证通过，修正方案计数。待发布核验。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-83-TRIAL/README.md)。

2026-12-31T10:58:19.8960547+08:00 Codex · Codex Desktop Windows · G4-82-RECOVER-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 跨区独立编辑整批提交、逐区指定历史来源、异常编辑恢复及备份。应用 92 通过，新生成及局部重排和恢复、组合 DXF 回读通过。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-82-RECOVER/README.md)。

2026-12-31T10:29:22.8832602+08:00 Codex · Codex Desktop Windows · G4-81-HISTORY-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 多步退回、重做、回到编辑前，连续拆分重合，选区内指定合并及历史恢复。应用 91 通过，五组 DXF 围合及覆盖误差为零。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-81-HISTORY/README.md)。

2026-12-31T05:11:06.1619982+08:00 Codex · Codex Desktop Windows · G4-80-COMPOUND-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 沿采样轮廓连续收口、跨分段变宽缝拆分、重合上次拆分及选组。应用 90 通过，三组 DXF 回读通过，双孔洞仍有 36 条既有偏差。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-80-COMPOUND/README.md)。

2026-12-31T02:59:15.2359898+08:00 Codex · Codex Desktop Windows · G4-79-RIM-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 沿曲线收口、变宽组合缝分段保宽、连续拆分继承宽度。应用 88 通过，三组 DXF 围合和覆盖误差为零。拆后重合仍可能被拒绝。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-79-RIM/README.md)。

2026-12-31T02:40:35.5414106+08:00 Codex · Codex Desktop Windows · G4-78-SHAPE-20261231 · PR #103 #85 #100 codex/g4-visual-1224 · 多选编辑新增轮廓控制点、直边收口、多缝联动、相邻板组合合并、多步拆分及回退。86 通过，五组 DXF 围合和覆盖误差均为零。不等宽缝合并仍有限制。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-78-SHAPE/README.md)。

2026-12-30T22:22:58.5739464+08:00 Codex · Codex Desktop Windows · G4-77-EDIT-20261230 · PR #103 #85 #100 codex/g4-visual-1224 · P1 选板拖动共享节点、指定拆分切口和弓高、同区批量移动内部节点。预览确认/取消、未选与锁板保护、撤销重做、重开、DXF回读通过。下次先用复杂孔洞复核自定义拆分与批量变形，后续按实机反馈处理。v0.3.8未改包。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-77-EDIT/README.md)。

2026-12-30T22:00:25.7838027+08:00 Codex · Codex Desktop Windows · G4-76-BE-20261230 · PR #103 #85 #100 codex/g4-visual-1224 · [v0.3.8-trial](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/download/v0.3.8-trial/Natural-Stone-Studio-v0.3.8-trial-win64.zip) 源提交4b70d2ea2fea2d09a1ceba4411bdb18b428946ad，233602380字节，SHA-256 7308cd7a9377121758618d35cf551025a1dbea5f36a871345c71046307053c1b。匿名下载一致。原图B44/45、E44几何及面积过门，DXF回读通过，仍有分缝偏差。下一步对接实机反馈，继续自由节点和自定义拆分线，不做评分。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-76-BE/README.md)。

2026-12-30T21:58:03.5796613+08:00 Codex · Codex Desktop Windows · G4-76-BE-20261230 · PR #103 #85 #100 codex/g4-visual-1224 · 修复 B/E 板形、抑制连续反弯、选板重排预览。启动校验8580文件通过。最终三份实测和下载核对另记。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-76-BE/README.md)。

2026-12-30T12:02:25.2497858+08:00 Codex · Codex Desktop Windows · G4-75-TRIAL-20261230 · PR #103 #83 #85 #100 codex/g4-visual-1224 · [v0.3.7-trial](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/download/v0.3.7-trial/Natural-Stone-Studio-v0.3.7-trial-win64.zip) 已发布，源提交 d9a92028e3ed58ea6e29aea98a1c9d3b15838ba2，233593952 字节，SHA-256 3cc48f5aeb2aba4fac36b902ad623c2cbc31f53b0ffc3e09821b0494a3534ca1，匿名下载一致。下一步在第二台 Windows 电脑复验迁移并跟进试用反馈。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-75-TRIAL/README.md)。

2026-12-30T12:00:49.2006266+08:00 Codex · Codex Desktop Windows · G4-75-TRIAL-20261230 · PR #103 #83 #85 #100 codex/g4-visual-1224 · v0.3.7-trial 迁移校验修复，双目录三区四版恢复、启动和导出通过。待上传最终 ZIP 并下载复核。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-75-TRIAL/README.md)。

2026-12-30T11:49:39.3472195+08:00 Codex · Codex Desktop Windows · G4-74-BATCH-20261230 · PR #103 #85 #100 codex/g4-visual-1224 · 区域管理支持从共用或指定区按项复制并更新变化区。Shift 多选、框选追加、反选、锁定及解锁。三区实算51板108缝围合误差0，仍有35处分缝偏差，未施工放行。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-74-BATCH/README.md)。

2026-12-30T11:33:51.3272341+08:00 Codex · Codex Desktop Windows · G4-73-PLANS-20261230 · PR #103 #85 #100 codex/g4-visual-1224 · 整图方案保存切换、双版联动及分区组合、框选区域与批量锁定解锁。双区223板4孔DXF围合误差均0，应用回归75通过。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-73-PLANS/README.md)。

2026-12-30T11:25:04.2807264+08:00 Codex · Codex Desktop Windows · G4-72-BATCH-20261230 · PR #103 #85 #100 codex/g4-visual-1224 · 优先整图功能。区域管理新增批量重排、锁定区筛选、失败保留与重试、整批撤销。下一步按用户大功能优先核对整图方案对比和交付操作。停止评分，P5取消，性能及G5暂停。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-72-BATCH/README.md)。

2026-12-30T11:18:28.8276977+08:00 Codex · Codex Desktop Windows · G4-71-REPACK-20261230 · PR #103 #85 #100 codex/g4-visual-1224 · A 曲线锁板、C 120㎡双锁空白重排已通过固定种子44生成与DXF回读。双孔隔断3–8 mm连续实生111→112→111，每轮邻接变化8对，锁板与其他区域不变。下一步复测更多锁板组合，关注C的218条遗留分缝偏差。停止评分，P5取消，性能及G5暂停。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-71-REPACK/README.md)。

2026-12-29T22:49:38.5105124+08:00 Codex · Codex Desktop Windows · G4-70-BLANK-20261229 · PR #103 #85 #100 codex/g4-visual-1224 · 右键保留锁定板从空白重排。双孔隔断不等宽缝连续两次、撤销重开、DXF 与跨区对照通过。两次邻接对相同，另以111/112块不同旧网格回放证明无旧分区约束。下一步处理锁定曲边接点和 C 双锁板形失败。停止评分，P5取消，性能与G5暂停。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-70-BLANK/README.md)。

2026-12-29T18:54:19.8359218+08:00 Codex · Codex Desktop Windows · G4-69-PARTITION-20261229 · PR #103 #85 #100 codex/g4-visual-1224 · 新增锁定后重新分区，保留仅换弧线。双区 C 锁两块，142 块未锁板全部改形，另区不变。带孔 A 不等宽缝自由编辑、拆合与分区通过撤销重做、重开和 DXF 回读。保留多数邻接关系。下一步验证多孔、锁定隔断与连续重排。评分停止，P5取消，性能、G5暂停。 Codex 单写，检查点为本条所在提交。 [证据](development/records/G4-CODEX/G4-69-PARTITION/README.md)。

2026-12-29T18:16:16.6113642+08:00 Codex · Codex Desktop Windows · G4-68-LOCK-20261229 · PR #103 #85 #100 codex/g4-visual-1224 · 右键锁定后重生成本区未锁板弧线、点击处轮廓偏移、拆分与邻板合并。双区撤销重做、保存重开、DXF回读通过。保留节点，非全区重新分块。下一步用含孔洞及不等宽缝样板复测。停止评分，P5取消，性能和G5暂停。 Codex 单写，检查点见本条所在提交。 [证据](development/records/G4-CODEX/G4-68-LOCK/README.md)。

2026-12-29T17:09:09.4076295+08:00 Codex · Codex Desktop Windows · G4-67-EDIT-20261229 · PR #103 #85 #100 codex/g4-visual-1224 [v0.3.6-trial](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/download/v0.3.6-trial/Natural-Stone-Studio-v0.3.6-trial-win64.zip) 已发布，源提交 4b54174b6933d3c22a6b8f4f1bfa9a4543120840 ，233573400 字节，SHA-256 4fbb3e7d81b02a2bf58d2acba20d05bc23ecb077fa341b7b7accdcd3c12301e6，匿名下载复核通过。锁定板保护、改形、只调缝、重开与DXF见 [记录](development/records/G4-CODEX/G4-67-EDIT/README.md)。下一步在具备 ODA 的环境实测 DWG，进一步验证带孔洞区域编辑与锁定区局部重排。G5、性能及评分暂停，P5取消。Codex 单写，已同步检查点。

2026-12-29T17:05:48.9410129+08:00 Codex / Codex Desktop Windows / G4-67-EDIT-20261229 · PR #103 #85 #100 codex/g4-visual-1224 · G4-67 单板编辑、锁定、拖动弧线、图库、只调缝、可选 DWG 转换。用户取消 P5，停止评分开发，暂停 G5 与性能。67测试6子项通过，7份设计DXF回读差0，DWG未实机验证。v0.3.6-trial 包已验证，下一步发布并核对远端。 Codex 单写至同步。 [证据](development/records/G4-CODEX/G4-67-EDIT/README.md)。

2026-12-29T10:18:14.5656527+08:00 Codex / Codex Desktop Windows / G4-66-FIELD-20261229 · PR #103 #100 codex/g4-visual-1224 · P1 同种子120㎡五组通过生成与面积，DXF围合差0。A/B/D近等大相邻占比分别24.19%至23.12%、18.29%至18.14%、26.65%至26.45%，新增偏差0，原有155/143/185处未动。C/E几何完全一致。detail.png 为各自面积变化最大板附近同坐标3.6×3m局部。54项测试28子项通过，38002条既有二维叉积警告。D评分无返回已加超时保护，历史原因未复现。下一步结合全图判断穿插幅度并监测评分超时记录。未施工放行，性能与G5暂停。 Codex 单写至同步。 [证据](development/records/G4-CODEX/G4-66-FIELD/README.md)。

2026-12-29T09:56:27.5524256+08:00 Codex / Codex Desktop Windows / G4-65-ROOM-20261229 · PR #103 #100 codex/g4-visual-1224 · P1 120㎡五组均通过生成与面积，DXF围合差0。E新布局近等大24.10%至23.75%，邻板比1.6626至1.7026，余量7.48至6.19毫米，偏差201至187。A/B/D候选偏差184/146/192，未替换。C逐项一致。50测试28子项通过，10883警告。D评分停滞重跑成功但根因未明。下一步核查分区调整后全场共享弧线变化，未施工放行，性能及G5暂停。 Codex 单写至同步。 [证据](development/records/G4-CODEX/G4-65-ROOM/README.md)。

2026-12-29T09:42:03.1831938+08:00 Codex / Codex Desktop Windows / G4-64-FIELD-20261229 · PR #103 #100 codex/g4-visual-1224 · 120㎡五组生成和面积分级通过，DXF围合差0。仅C采用新分区，近等大相邻31.27%降至27.39%，邻板中位比1.3793至1.4963，目标1.5187，余量15.90至13.43毫米，分缝偏差176至172。A/B/D新候选偏差分别179/154/189，E第122号板未通过，四组保留原布局。47测试28子项通过，73警告。下步按真实整板边数余量限制初始目标交换，不逐条修缝，未施工放行，性能及G5暂停。 Codex 单写至同步。 [证据](development/records/G4-CODEX/G4-64-FIELD/README.md)。

2026-12-29T09:29:22.0937552+08:00 Codex / Codex Desktop Windows / G4-63-MIX-20261229 · PR #103 #100 codex/g4-visual-1224 · P1 南京8区30组生成与面积均通过，10组档位块数均严格递减。A1800偏小、C1800偏大改善，余下28组及120㎡五张大图几何与G4-62一致，五份DXF围合差0，未施工放行。A大图新候选偏差155增至187被拒，下一步从初始邻板目标与弧线可行性联合布局改善大图。45项测试及28子项通过，73警告。G5及性能暂停，无发包。 Codex 单写至同步。 [证据](development/records/G4-CODEX/G4-63-MIX/README.md)。

2026-12-29T09:19:00.8825453+08:00 Codex / Codex Desktop Windows / G4-62-STABILITY-20261229 · PR #103 #100 codex/g4-visual-1224 · P1 同种子共享布局恢复。南京第8区 30 组均生成并通过面积分级，corner 阶段重跑 B 1500 偏小档，两直边角部引入共享边，保持31块。120㎡ 1800×1200 种子43 ABCDE均通过生成及面积复核，DXF围合差0，未施工放行。42项测试和28子项通过，73条警告。下一步核对 C 1800 标准和偏大均12块的尺度区分及最大板余量，保留分缝偏差记录。性能和G5暂停，未发包。 Codex 单写至同步。 [证据](development/records/G4-CODEX/G4-62-STABILITY/README.md)。

2026-12-29T04:20:46.6588326+08:00 Codex / Codex Desktop Windows / G4-61-SCALE-20261229 · PR #103 #100 codex/g4-visual-1224 · P1 D/E 相邻面积分布。120㎡ 1800×1200 标准档 A/C/D/E 生成且面积通过，B 失败，另测 B 1200×1200 方料 306 块、余量 2.68 mm、面积通过、93 处偏差。南京第 8 区 2 种荒料 × 3 档尺度 × 5 风格，种子 43 固定，21/30 生成，16/30 面积通过，9 组拦截。下一步按失败报告复核偏小和偏大档的可行块数与面积分档，保留质量门。性能与 G5 暂停，未发包。 Codex 单写至同步。 [证据](development/records/G4-CODEX/G4-61-SCALE/README.md)。

2026-12-28T22:26:21.0771410+08:00 Codex / Codex Desktop Windows / G4-60-SCALE-20261228 · PR #103 #100 codex/g4-visual-1224 · P1 第一轮。南京第8区标准档五风格面积均通过，荒料余量缩小，A/B/C/E 邻板比更接近原图，D 偏离，偏差合计23→26。单区直线中板44.25%仍不足。下一步先核对 D 的小板邻接比例及整板校核前后变化，避免逐缝调参，性能和 G5 暂停，未发包。 Codex 单写至同步。 [证据](development/records/G4-CODEX/G4-60-SCALE/README.md)。

2026-12-28T22:08:07.0908578+08:00 Codex / Codex Desktop Windows / G4-59-RELEASE-20261228 · PR #103 #83 #85 #100 codex/g4-visual-1224 · [v0.3.5-trial 试用包](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/download/v0.3.5-trial/Natural-Stone-Studio-v0.3.5-trial-win64.zip) 已发布，标签 574e7cb55ba718fe2679de4633dd23540c6cbc68。233532372 字节，SHA-256 f757f766ce3ac8568ea11f6fe945eaad7de9b81509fc957d8aba84cf3263c294，匿名下载逐字节哈希一致。双区未选区哈希不变，71 块 164 缝，围合覆盖误差 0 mm²，仍有 24 处偏差、1 区面积分级未通过，仅供试用。下一步先核对 PR 头及用户实机反馈，性能和 G5 继续暂停。 Codex 单写至同步。 [证据](development/records/G4-CODEX/G4-59-TRIAL/README.md)。

2026-12-28T21:58:14.1360598+08:00 Codex / Codex Desktop Windows / G4-58-PREFLIGHT-2 · PR #103 codex/g4-visual-1224 · Windows 11 → Windows Server 2022 独立构建与迁移、局部重生成及 DXF 回读完成。未选区哈希不变。重生成区跨机坐标非逐点一致，最大位移约 0.0001493 mm。24 处分缝偏差和 1 区比例未达标。下一步复核跨平台数值一致性和普通用户桌面安装路径，暂不发布，性能及 G5 暂停。 Codex 单写至同步。[证据](development/records/G4-CODEX/G4-58-PREFLIGHT/README.md)。

2026-12-28T21:32:24.6578633+08:00 Codex / Codex Desktop Windows / G4-57-TRIAL-20261228 · PR #103 codex/g4-visual-1224 · 独立包启动自测、混合图纸同层点选排除及项目重开。60 测试及 6 子测试通过，12㎡ DXF 围合覆盖误差为零，7 处分缝偏差保留。下一步在第二台干净 Windows 上验证启动和迁移，不发布，性能及 G5 暂停。 Codex 单写至同步。[证据](development/records/G4-CODEX/G4-57-TRIAL/README.md)。

2026-12-28T21:22:38.7482367+08:00 Codex / Codex Desktop Windows / G4-56-TRANSFER-20261228 · PR #103 codex/g4-visual-1224 · 迁移副本与项目引用校验、CAD断口分叉和自交定位、换图隔离和导出待生成提示。三份项目独立进程打开，2份已有布局DXF回读。下一步独立安装环境与跨用户验证，性能与G5暂停。 Codex 单写至同步。[证据](development/records/G4-CODEX/G4-56-TRANSFER/README.md)。

2026-12-28T21:06:18.7962762+08:00 Codex / Codex Desktop Windows / G4-55-RECOVERY-20261228 · PR #103 codex/g4-visual-1224 · 保存、另存、最近与恢复及二维图块、连续凸弧布点。五类DXF回读闭合差0，椭圆仍被拦截。下一步跨端项目与通用导入诊断，暂停性能、G5及单轮廓调参。 Codex 单写至同步。[证据](development/records/G4-CODEX/G4-55-RECOVERY/README.md)。

2026-12-28T20:34:51.3019655+08:00 Codex / Codex Desktop Windows / G4-54-CONTOURS-20261228 · PR #103 codex/g4-visual-1224 · 优先工具完整性和通用适应性，停止针对单轮廓反复调参。多实体轮廓统一闭环，按图层导入，7类识别、2类完整生成及回读、2类拒绝。下一步通用项目恢复与混合图纸选区。暂停性能、G5。 Codex 单写至同步。[证据](development/records/G4-CODEX/G4-54-CONTOURS/README.md)。

2026-12-28T19:44:53.5495071+08:00 Codex / Codex Desktop Windows / G4-53-NB-20261228 · PR #103 codex/g4-visual-1224 · 跨项目方案导入、版本回退及参数范围。宁波故障恢复及三版导出，南京第8区重排其余24区不变，4份DXF围合差0。分缝偏差未清，未施工放行。下步项目另存、异常恢复及跨端重开。暂停性能和G5。 Codex 单写至同步。[证据](development/records/G4-CODEX/G4-53-NB/README.md)。

2026-12-28T19:34:39.9234241+08:00 Codex / Codex Desktop Windows / G4-52-BATCH-20261228 · PR #103 codex/g4-visual-1224 · 区域组合方案、批次失败恢复、落盘缝线逐区围合。南京25区联调，20个未选区与勾选未改的1区不变。1069块2384缝闭合差0，1区面积未过、653处偏差。下一步跨项目及版本回退。暂停局部调参、性能和G5。 Codex 单写至同步。[证据](development/records/G4-CODEX/G4-52-BATCH/README.md)。

2026-12-28T19:09:50.9753543+08:00 Codex / Codex Desktop Windows / G4-51-SWITCH-20261228 · PR #103 codex/g4-visual-1224 · 项目方案库与多区原图摘要修复。南京25区切换不改布局，第8区五风格25组合生成24，面积通过21，B标准穿插失败。下一步跨区域方案批量生成及导出回读。暂停局部调参、性能和G5。 Codex 单写至同步。[证据](development/records/G4-CODEX/G4-51-SWITCH/README.md)。

2026-12-28T18:40:22.5821217+08:00 Codex / Codex Desktop Windows / G4-50-CONTROLS-20261228 · PR #103 codex/g4-visual-1224 · 参数联动与跨项目原图方案。南京25区调缝及还原、DXF回读通过，23区未动。4区偏大失败、自定义三档面积未过，8区组合方案生成16块。下一步跨风格方案稳定性，暂停局部调参、性能和G5。 Codex 单写至同步。[证据](development/records/G4-CODEX/G4-50-CONTROLS/README.md)。

2026-12-28T16:09:25.3656466+08:00 Codex / Codex Desktop Windows / G4-49-WORKBENCH-20261228 · PR #103 codex/g4-visual-1224 · G4-49 区域管理、批量生成、补空白、独立设置和版本命名恢复。双区生成重开、取消与南京既有25区重开、DXF回读通过。南京full有654处偏差，1区面积未过。下步南京多区不同接缝方案联调。暂停局部调参、性能和G5。 Codex 单写至同步。[证据](development/records/G4-CODEX/G4-49-WORKBENCH/README.md)。

2026-12-28T15:57:52.0671008+08:00 Codex / Codex Desktop Windows / G4-48-NJ-20261228 · PR #103 codex/g4-visual-1224 · 南京全图新算 24/25 区面积通过，第25区小板最大连通组 14→7，重生为6。大板仍不足。未选24区不变，两份DXF围合差0，偏差652/656，未放行施工。下步复核宽段中板跨档空间。性能及G5暂停。 Codex 单写至同步。[证据](development/records/G4-CODEX/G4-48-NJ/README.md)。

2026-12-28T11:06:38.0703819+08:00 Codex / Codex Desktop Windows / G4-47-NJ-20261228 · PR #103 codex/g4-visual-1224 · 南京 1800×1200 全图重算，面积 24/25 合格，3 区大板 30.002%。25 区仍偏密，下一步检查窄段 14 对相邻小板的切向跨度。局部重生其余 24 区不变。两份 DXF 1074 面 1 孔围合差 0 mm²。分缝偏差 653/656。施工未放行，性能和 G5 暂停。 Codex 单写至同步。[证据](development/records/G4-CODEX/G4-47-NJ/README.md)。

2026-12-28T10:51:42.0017887+08:00 Codex / Codex Desktop Windows / G4-46-NJ-20261228 · PR #103 codex/g4-visual-1224 · 南京原荒料 25 区新算，分级 23/25。3、25 区未过，6 区小板降至 15.4%。局部重生其余 24 区不变。两份 DXF 1076 面 1 孔围合差均 0 mm²。分缝偏差 657/656，未放行施工。下一步复核 25 区环带内外圈错位及 3 区大板空间。性能及 G5 暂停。 Codex 单写至同步。[证据](development/records/G4-CODEX/G4-46-NJ/README.md)。

2026-12-28T07:57:18.4191250+08:00 Codex / Codex Desktop Windows / G4-45-NJ-20261228 · PR #103 codex/g4-visual-1224 · 南京全图 1800×1200 原荒料 25 区生成，14 区通过。面积分级 19/25，3、4、6、9、21、25 区未过。25 区局部重生其余 24 区完整数据一致。前后 1108 面、2486 缝、1 孔，围合差 0 mm²，全图 P/M/S 32.38% / 49.74% / 17.88%。仍有 648/650 处分缝偏差，未通过正式施工验收。21 区含失败复核用时 659 秒。下一步先处理 3、6、25 区弧边小板过密。性能和 G5 暂停。 Codex 单写至同步。[证据](development/records/G4-CODEX/G4-45-NJ/README.md)。

2026-12-28T07:33:53.1989134+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-44 宁波南京实图与自定义三档。南京14区1800×1200未过，1800×1800补测合图1096面，局部重生24区不变。15组同种子比例通过。仍有分缝偏差，性能及G5暂停。 Codex 单写至同步，下一步核对南京14区原荒料可切性及全图分级偏差。[证据](development/records/G4-CODEX/G4-44-FIELD/README.md)。

2026-12-28T00:16:39.1609180+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-43 画布选区、独立生成与局部重生成、风格保持及自定义线稿。未选区 SHA-256 一致，两份 DXF 各 32 面，仍有 4、3 处分缝偏差。性能及 G5 暂停。 Codex 单写至同步，下一步复核复杂边界局部生成与独立线稿的风格贴合度。[证据](development/records/G4-CODEX/G4-43-REGIONS/README.md)。

2026-12-28T00:08:19.8001678+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-42 暂停提速，补齐并排对比、版本参数恢复、分区方案保存加载，修复单区加载覆盖全图。双区 DXF 31 块 63 缝回读通过。G5 暂停，不发包。 Codex 单写至同步，下一步核对画布选区与参数联动及多区结果定位。[证据](development/records/G4-CODEX/G4-42-VERSIONS/README.md)。

2026-12-28T00:03:05.1802148+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-41 整板复核与候选报告复用，保留窗口 8。C43 整体均值 19.031 秒，未证实整体提速。3461 次整板判断一致，五份 DXF 围合差 0，176 处偏差保持。应用及五专项 71 通过 1 跳过 11 子测通过。G5 暂停。 Codex 单写至同步，下一步区分曲线测量与候选重放耗时，做同机交替对照。[证据](development/records/G4-CODEX/G4-41-OWNER/README.md)。

2026-12-27T23:35:56.9068386+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-40 C43 初始评分复用及候选坐标共享。生成均值 19.443 → 18.901 秒，未达 10 秒。144 面围合差 0，布局及选择历史一致，176 处既有偏差保留。G5 暂停，不发包。 Codex 单写至同步，下一步分析共享缝候选整板复核及等待。[证据](development/records/G4-CODEX/G4-40-SCORE/README.md)。

2026-12-27T23:25:20.9084621+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-39 C43 进程负载与候选判定优化。正常生成 19.844、19.531、18.953 秒，含导出 20.172、19.844、19.266 秒。第三次共享缝 9.125 秒，窄缝 2.266 秒。完整布局及选择历史一致，DXF 144 面围合差 0，176 处既有偏差。未达 10 秒，G5 暂停。 Codex 单写至同步，下一步复核初始两轮分缝评分及候选数据传输成本。[证据](development/records/G4-CODEX/G4-39-LOAD/README.md)。

2026-12-27T19:32:31.9972577+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-38 C43 机械波与预测优化，三次生成 22.250、20.047、19.968 秒，中位数 20.047 秒。完整几何与选择记录一致，DXF 144 面围合差 0，176 处既有偏差。未达 10 秒，G5 暂停。 Codex 单写至同步，下一步测量各进程候选评分负载及队首等待。[证据](development/records/G4-CODEX/G4-38-WAVE/README.md)。

2026-12-27T19:04:11.6088701+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-37 C43 整板校核与曲线测量优化。生成从 25.000 秒降至 21.625、21.781 秒，含导出 21.937、22.109 秒。复测共享缝 11.703 秒，窄缝 2.438 秒。布局及选择历史一致，DXF 144 面围合差 0，176 处既有偏差。未达 10 秒，G5 暂停。 Codex 单写至同步，下一步分离机械波测量与进程等待耗时。[证据](development/records/G4-CODEX/G4-37-FACES/README.md)。

2026-12-27T18:58:05.1933827+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-36 C43 重选评分复用及相邻板并行，生成从 28.953 秒降至 25.000、26.454 秒，含导出 25.328、26.782 秒。复测共享缝 15.391 秒，窄缝 3.125 秒。布局及候选历史一致，DXF 144 面围合差 0，176 处既有偏差。未达 10 秒，G5 暂停。 Codex 单写至同步，下一步按候选族定位等待成本。[证据](development/records/G4-CODEX/G4-36-QUEUE/README.md)。

2026-12-27T18:12:52.1721535+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-35 C43 按石板版本和随机状态复用候选。生成从 37.516 秒降至 30.953、28.953 秒，含导出 31.296、29.281 秒。复测共享缝 15.750 秒，窄缝 5.515 秒。布局及选择记录一致，DXF 144 面围合差 0，176 处既有偏差。未达 10 秒，G5 暂停。 Codex 单写至同步，下一步测量队首等待与重选成本。[证据](development/records/G4-CODEX/G4-35-REUSE/README.md)。

2026-12-27T18:01:25.1450348+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-34 C43 复用整板轮廓和方向角。生成从 42.875 秒降至 38.063、37.516 秒，含导出 38.407、37.860 秒。复测共享缝 21.562 秒，窄缝 8.266 秒。布局及选择记录一致，DXF 144 面围合差 0，176 处既有偏差。未达 10 秒，G5 暂停。 Codex 单写至同步，下一步统计并行预测失效成本。[证据](development/records/G4-CODEX/G4-34-RINGS/README.md)。

2026-12-27T17:49:19.5869988+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-33 C43 复用转角及曲线测量，生成 64.016 → 53.453 → 47.094 秒，独立复测 42.875 秒，含导出 43.203 秒。共享缝 25.969 秒，窄缝 8.969 秒。布局及选择记录一致，DXF 144 面围合差 0，176 处既有偏差。未达 10 秒，G5 暂停。 Codex 单写至同步，下一步复核整板有效边计算。[证据](development/records/G4-CODEX/G4-33-TURNS/README.md)。

2026-12-27T17:35:13.3439031+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-32 C43 生成 147.515 → 64.016 秒，含导出 64.375 秒，共享缝校核约 43.36 秒。布局及候选记录一致，DXF 围合差 0，176 处既有偏差。未达 10 秒，下一步复用方向角计算。G5 暂停。 Codex 单写至同步。[证据](development/records/G4-CODEX/G4-32-PERF/README.md)。

2026-12-27T12:29:43.5612063+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-31 限定评分子进程回收，C1800 种子 43 和双区域通过几何、面积和 DXF，保留偏差。下一步分析共享缝校核重复计算。 G5 暂停。Codex 单写至同步，接续核对远端。[证据](development/records/G4-CODEX/G4-31-EXIT/README.md)。

2026-12-27T11:59:06.5675355+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-30 三份曲线及凹孔样板种子43生成、面积、围合通过，保留失败与分缝偏差。下一步核对 C1800 石板33和失败后进程退出。 G5 暂停。Codex 单写至同步，接续核对远端。[证据](development/records/G4-CODEX/G4-30-CURVES/README.md)。

2026-12-27T11:21:33.2709783+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-29 原流程 C1800/E1500 恢复到44，30 份 DXF 结构回读通过，面积与偏差未全通过。下一步复核凹边带孔共享环折叠。 G5 暂停。Codex 单写至同步，接续核对远端。[证据](development/records/G4-CODEX/G4-29-MATRIX/README.md)。

2026-12-27T11:17:56.2932644+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-29 B43 九组回读通过，新增双向裁切余量和净板核验，保留偏差与失败。下一步汇总 C1800、E1500 原流程恢复和全套回读。 G5 暂停。Codex 单写至同步，接续核对远端。[证据](development/records/G4-CODEX/G4-29-MATRIX/README.md)。

2026-12-26T21:41:27.3780653+08:00 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103 codex/g4-visual-1224 · G4-28 已接入尺度、面积比例、穿插及三类接缝，A 12㎡ 五组回读通过，保留偏差提示。下一步 B 120㎡ 参数复测，G5 暂停。[实测及写入状态](development/records/G4-CODEX/G4-28-CONTROLS/README.md)。

2026-12-26 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · PR #103，codex/g4-visual-1224。用户要求暂停逐缝试验，先看五风格，下一步核查石材尺度、大小比例与接缝控制的实际应用入口。B 已降至 91 条，仍待视觉确认。G5 暂停，单写续接前核对远端。[图和实测](development/records/G4-CODEX/G4-27-REPLAY/README.md)。

2026-12-26 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · 草稿 PR #103，codex/g4-visual-1224。B 局部共享节点保住穿插，实测 125 条偏差，产品路径已恢复，G5 暂停。[证据与续接](development/records/G4-CODEX/G4-26-LOCAL-RING/README.md)。

2026-12-26 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · 草稿 PR #103，codex/g4-visual-1224。B 初始大小位置与整环弧线联合筛选实测仍为 120 偏差，试验源码停用，G5 暂停。[数据与接续](development/records/G4-CODEX/G4-25-RING-INTERLEAVE/README.md)。

2026-12-26 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · 草稿 PR #103，codex/g4-visual-1224。B 大小穿插方案仍有 131 条分缝偏差，独立成组弧线试验仍有 120 条。已归档并恢复基线产品路径。ABCDE 同输入及回读等待 B 达标，G5 暂停。续接前核对单写与远端头。[实测与续接](development/records/G4-CODEX/G4-24-INTERLEAVE/README.md)。

2026-12-26 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · 草稿 PR #103，分支 codex/g4-visual-1224。B 120㎡固定种子 43 实测 120 条偏差，未达标。两版共享节点试验及续接步骤见 [G4-22 记录](development/records/G4-CODEX/G4-22-REAL-ARC-LAYOUT/README.md)。G5 暂停。

2026-12-19 Codex 按用户要求停止写入并交接 WorkBuddy。G5 暂停，优先荒料极限尺度、大小比例、B 生成和接缝控制。未发布新版。详见 [WorkBuddy 接手提示词](development/records/G4-CODEX/STYLE-B-1219/WORKBUDDY.md) 和 PR #100。

2026-12-20 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · G4-15、#95、草稿 PR #102。A 分缝偏差 157→138，DXF 与面积验收通过。BCDE 三荒料实测 11 组围合及面积通过，B 900×600 几何门失败，G5 暂停。[复现与交接](development/records/G4-CODEX/G4-15/HANDOFF.md)。

2026-12-20 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · G4-13、#95、草稿 PR #102。B 两种荒料实测减少 3/2 处分缝偏差，曲线孔洞 DXF 围合通过，ABCDE 三荒料诊断矩阵已留证；尚有质量失败。G5 暂停。[本轮交接](development/records/G4-CODEX/G4-13/HANDOFF.md)。

2026-12-20 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · G4-12、#95 / 草稿 PR #102，基线 11f1ace。恢复固定质量门，P/M/S 用最终面积验收。B 120㎡已完成生成和诊断 DXF 回读，仍有共享缝偏差。跨荒料矩阵待补齐，G5 暂停。[本轮交接及证据](development/records/G4-CODEX/REVIEW102/HANDOFF.md)。

2026-12-19 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · G4 五风格比例与方向修复 · #95、#74、PR #100。分支 codex/g4-style-1219，基线 WorkBuddy 0bd914b，试用源码 d1695c5，已发布 [v0.3.1-trial](https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/tag/v0.3.1-trial)。[实测与失败记录](development/records/G4-CODEX/STYLE-1219/README.md) · [原图和工作台对照](development/records/G4-CODEX/STYLE-1219/COMPARE.md)。五风格各自完成 120㎡ 与南京第 9 区生成和 DXF 回读。面积分布更接近 G0，仍有分缝偏差，10 秒、视觉及施工未放行。技术自复核，未合入主干，原 #96 与 WorkBuddy 分支未改。Codex 完成本轮后停止源码写入，下一端核对 #95 和 PR #100 最新提交后登记单写，先检查 final/B 下 layout.json 中 112 处偏差的直段长度与两侧有效边。

2026-12-19 WorkBuddy / WorkBuddy Desktop Windows / NSS-WB-20261219-G4-SIZE-DISTRIBUTION，分支 work/perf01-g3，基线 2657175。**用户实机反馈试用包「5种风格雷同、大小很均匀、没有意向图的大小分布比例」——反馈属实**。根因：G4-02 引入的「拓扑缺陷优先排序」在收敛后的布局带 1 个缺陷时把整次容量求解丢掉（南京 25 区、应用默认种子 44 有 4 个区丢分布），尺寸分布随之全丢。修法：尺寸是第一判据、拓扑缺陷是同一判据下的次序（冻结 G0 自己的容量求解本就没有这个排序）。修复后五风格 CV 0.370/0.458/0.293/0.269/0.353，风格之间分得开，120 m² 基准面积离散 CV 0.359→0.375（标准 0.391）。**代价如实记录**：120 m² 未解析共享缝 15→25，部分区域需更多种子尝试、生成变慢。**未做**：风格剖面的接缝方向分位（冻结 G0 的 adjust 步骤）与参考路径的再居中循环 —— 这是与已验收样板剩下的主要差距。冻结文件未改、阈值未改、生成门未改、production_released 仍 false。证据 development/records/G4-WORKBUDDY/G4-04-SIZE-DISTRIBUTION-20261219。

2026-12-19 WorkBuddy / WorkBuddy Desktop Windows / NSS-WB-20261219-G3-PARTITION，分支 work/perf01-g3，基线 59a28c2。**Release `v0.3.0-trial` 已发布**：`Natural-Stone-Studio-0.3.0-trial.zip`（212525954 字节，SHA-256 6f9b0f05…54f0），远端重新下载逐字节核对一致；标签指向提交 59a28c26。发布前修掉一个**既有缺陷**：应用项目比 G2 托管资产桥接的必需字段集多一个 `workspace` 字段（UI-02 批次 733cdd7 引入），**应用侧真实生成路径一直在拒绝自己的项目包**（包内自测第 5 步 PROJECT_FIELD_SET_INVALID）；按契约「未知可选元数据保留、只有未知必需字段挡开」处理为已知可选字段。**包内自带解释器实机自测八步全过**（真实引擎 97 面 / 244 缝 / 22.463 m²；导出 DXF 单位 4、图层 0A×2 + OF×244；保存重开 1 区 2 资产）。试用包不是施工放行：production_released 仍 false，视觉验收待用户判定，荒料套裁与 XLSX/PDF 未做。

2026-12-19 WorkBuddy / WorkBuddy Desktop Windows / NSS-WB-20261219-G3-PARTITION，分支 work/perf01-g3，基线 2b69721。**南京客户原图 25 区由 17 通过 → 24 通过**（`application/verify_field.py` 真实实跑）；只剩 14 区（原图左侧尖刺楔形，平均宽约 80 mm，盖它的石块有效宽恒在 80 mm，低于 200 mm 下限；合并到三方后长宽比 6.39 仍超 2.6 —— 原图轮廓性质，需设计侧改边界或核心裁定）。根因：上一步留下的 8 个失败区里有 6 个是**分区节点图非平面**（两条内部缝互相穿过 → 那块石没有闭合面 → `Open or intersecting stone`）；交点优化的两个杠杆都够不着（可滑动接点判据与冻结 `plan_slides` 一致，而这 6 个区每个都有一对交叉缝的四个端点全是内部节点；变体库穷举 12 对 × 25 组合干净组合 0/25）。修法：新增分区守卫（先用冻结变体库尝试修复，仍不可修即**快速失败**，约 13 s，不再烧 900 s 预算）+ **种子恢复**（冻结 G0 自带机制：请求种子不过硬门时试 `seed, seed±1, seed±2`，同一引擎同一阈值，记录 requested/effective/attempts）。**首次即通过的区域输出逐字节不变**（1 区 layout SHA-256 与交接登记值相同）；6 区原「9 边石块 + 长宽比 2.801」是种子相关的，换分区即消失。应用真实生成路径（A3）同步拿到恢复：G1 契约本就有 `seed_execution`（requested/effective/attempts，尝试 ≥ 2 时 schema 强制 `recovery_policy_id`），绑定检查改读结果里的种子。**G5**：A5 两页从占位页变真实页面 —— 编号索引 + 1:1 大样 DXF + 施工图 DXF（0A/OF/0F 契约图层）+ 统计 CSV；轮廓环由缝引用重建且**面积与引擎存档逐块零差**；「相同轮廓 + 加工签名」合并规则成立。测试 `tests/application` 43 项 OK、新增 `test_partition_guard` 8 项 PASS、引擎侧测试全 PASS、governance PASS。证据 development/records/G3-WORKBUDDY/NANJING-PARTITION-RECOVERY-20261219 与 development/records/G5-WORKBUDDY/G5-01-NUMBERING-DETAIL-STATISTICS-20261219。**未改冻结文件、未改几何阈值、未改生成门、未改 production_released=false，施工放行结论不变。** 下一步：荒料套裁与 XLSX/PDF 导出、切分修复（沿原始曲线参数区间切边界边）、G6 发布与用户验收。

## PERF-01 · 深度优化与曲线导出

2026-12-18 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · #95 Draft PR #96 chatgpt/perf01-baseline-instrumentation。用户指定交接 WorkBuddy。Codex 停止开发并释放专项源码写入权，WorkBuddy 为下一位唯一写入人，待登记。基线 cff789a，未发布检查点。先读 development/records/PERF-01/WORKBUDDY.md 和 field-handoff.json，先复现南京 4、6 区，再按 G3、G4、G5、G6 顺序推进。 证据 development/records/PERF-01。已交接，未作施工放行。

## PERF-01 · 深度优化与曲线导出

2026-12-18 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · #95 Draft PR #96 chatgpt/perf01-baseline-instrumentation。源码 51e794f 已通过 CI 50242443085。Release v0.2.4-perf01-51e794f，远端 SHA-256 已核对。120㎡ 三次中位 32.77 秒，独立包 32.86 秒，未达 10 秒。已验证 WorkBuddy 曲线导出及真实样板，凸度和孔洞仍有围合警告。下一步先读 DEEP.md，分析 52128 次候选评分的几何计算与传输。 证据 development/records/PERF-01。Codex 保留本专项写入权，未作施工放行。

## PERF-01 · 深度优化与曲线导出

2026-12-18 Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · #95 Draft PR #96 chatgpt/perf01-baseline-instrumentation。基线 d1afff3，已包含 WorkBuddy 0.2.2 #98。复用候选测量、并行原缝及石材检查、按双方依赖调度。A43 120㎡ deep3 首测 32.67 秒，输出与原版字节相同。下一步复测并验证新包弧线、凸度和孔洞导出。 证据 development/records/PERF-01。Codex 保留本专项写入权，未作施工放行。

## PERF-01 · Windows 实测与试用包

Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99 · 2026-12-18 · #95 Draft PR #96 chatgpt/perf01-baseline-instrumentation，源码 878d351，Release v0.2.3-perf01-878d351。120㎡ A43 原版 685.71 秒，三次中位 64.74 秒，发布包 67.69 秒，输出逐块相同，7 处原有偏差。10 秒和施工放行未通过。测试、失败与下载清单见 development/records/PERF-01/WINDOWS.md。首轮 CI 因测试进程复用失败，已隔离。下一步先核对 #96 最新检查，再分析分缝评分与共享缝协调。Codex 保留专项写入权，未并入 main。

## PERF-01 · #95 PR #96

2026-12-18 Codex Desktop Windows · Codex 01a28436-2ed9-7bc3-9884-557d52154e99 · #95 PR #96 chatgpt/perf01-baseline-instrumentation 基于 1744c17 + main 258da1a。恢复冻结文件，保留完整移动与质量检查，接入空间索引、分缝并行、可取消进度。120㎡ A43 首轮 68.51s，第二轮首测 59.76s，7 处偏差，原版仍在运行，尚未放行。证据 development/records/PERF-01。Codex 持有本专项写入权，下一步比较 base 和 r1 至 r3。

## 2026-12-18 · #97 曲线边界导出（UI-04）· 第二批：发布与合并

WorkBuddy / WorkBuddy Desktop Windows / aac542ab-cc37-4213-a54c-37893209dd12，分支 workbuddy/fix-curved-export-20261218-release，基线 73fd272。**PR #98 已合并到 main（merge commit 73fd272），governance 检查通过。** Release `v0.2.2-trial` 已发布：完整包 `Natural-Stone-Studio-0.2.2-trial.zip`（212462475 字节，SHA-256 efcf0e30f0c713d0d33de6ece5ef4c34db8608780155b6111b874c86d11dd03b）与补丁 `UI04-curved-export-patch.zip`（14432 字节，SHA-256 e5bf57ba4cad62cdc050d21f7956f032ec05a9f7d87d4d96caaa3cd12386a8e6），两件均已从远端重新下载并核对哈希一致；标签已指向合并提交。**下一步：用户实机重试该图纸的导出**；丁字接点提醒来自冻结引擎缝网拓扑，只如实报告未改引擎。

## 2026-12-18 · #97 曲线边界导出（UI-04）

WorkBuddy / WorkBuddy Desktop Windows / aac542ab-cc37-4213-a54c-37893209dd12，分支 workbuddy/fix-curved-export-20261218，基线 11a25ab。用户实机反馈：v0.2.1 上导出报「当前编号导出支持闭合直边轻量多段线。曲线和其他实体仅供预览。」，带圆弧/凸度/圆/样条的图纸完全导不出。**导出改用引擎同一套区域模型**：边界取自生成时实际使用的那批源实体并原样输出（圆弧仍是圆弧、凸度仍是凸度、圆仍是圆），审计改用引擎的精细边界路径；直边图纸保持原来的严格口径，曲线带来的面积差与丁字接点未闭合间隙作为提醒写入导出报告、不阻断导出，结构性错误仍然拒绝导出。三个登记曲线样例用真实引擎生成后导出全部成功（arc 38 块零提醒 / bulge 39 块 / hole 39 块），0.2.2 正式包内用包自带解释器复测同样通过。测试 `tests/application` 30 项 OK（skipped=1）。Release `v0.2.2-trial`：完整包 212462475 字节（SHA-256 efcf0e30…d03b）、补丁 14432 字节（SHA-256 e5bf57ba…8e6）。证据 development/records/UI-04-curved-export。下一步：用户实机重试该图纸的导出；施工放行与加工编号/大样/统计仍属 G5，未触及。

## 2026-12-18 · #91 导出解锁（UI-03）· 第三批：已合并与交付状态

WorkBuddy / WorkBuddy Desktop Windows / aac542ab-cc37-4213-a54c-37893209dd12，分支 workbuddy/fix-export-unlock-20261218-followup，基线 481b259。**PR #92 已合并到 main（merge commit 481b259），governance 检查通过。** Release `v0.2.1-trial` 的标签已从修复前的 914ec7b 改指到 481b259，按标签下载的源码与发布的安装包是同一份代码。交付物：完整包 `Natural-Stone-Studio-0.2.1-trial.zip`（212460804 字节，SHA-256 41a4fbaa…a9bf）与补丁 `UI03-export-unlock-patch.zip`（12825 字节，SHA-256 5862519b…38ee），两件均已远端下载核对一致。**下一步：用户实机试用该导出行为**；导出解锁只解决"能不能导出"，不解决施工放行，加工编号/大样/统计仍属 G5。

## 2026-12-18 · #91 导出解锁（UI-03）· 第二批：发布与证据

WorkBuddy / WorkBuddy Desktop Windows / aac542ab-cc37-4213-a54c-37893209dd12，分支 workbuddy/fix-export-unlock-20261218，基线 f63273b。Release `v0.2.1-trial` 已发布：完整包 `Natural-Stone-Studio-0.2.1-trial.zip`（212460804 字节，SHA-256 41a4fbaa75010b66732ee0ef6d39041fdd8f8dd5ce0b2a614034d18fada6a9bf）与给现有 0.2.0 的补丁 `UI03-export-unlock-patch.zip`（12825 字节，SHA-256 5862519b3dde657ff1f12c28b63e38f29cad283dc357d3d23d7810a5a9fa38ee），两件均已从远端重新下载并核对哈希一致。真实 0.2.0 官方包改前/改后对照见 development/records/UI-03-export-unlock/package-verification.log：改前按钮锁死并抛「分缝仍有偏差，已拦截导出」，覆盖补丁后按钮可用、导出成功并写出 2 处偏差警告。PR #92 待合并，源码 commit f63273b。

## 2026-12-18 · #91 导出解锁（UI-03）

WorkBuddy / WorkBuddy Desktop Windows / aac542ab-cc37-4213-a54c-37893209dd12，分支 workbuddy/fix-export-unlock-20261218，基线 914ec7b。生成铺装存在分缝偏差（未解析共享缝）时，导出 DXF 按钮不再锁死：取消 `setEnabled(..., not errors)` 的硬锁，导出服务不再以「分缝仍有偏差」直接抛错，改为质量提醒 + 导出前确认框，由用户自行决定；结构性错误（区域数量、编号/几何数量、回读不一致、重线断线未闭合、填充区域不一致、编号与围合不匹配、空方案）仍然拒绝导出。未放宽任何几何阈值，未改生成门，施工放行结论不变。测试 `tests/application` 25 项 OK（skipped=1）；带 2 处偏差的真实记录版本实机导入→生成→重开→导出 PASS，证据见 development/records/UI-03-export-unlock。试用包与补丁见 Releases v0.2.1-trial。下一步：用户实机试用该导出行为；视觉与施工功能验收仍按原门进行。

## 2026-12-18 · #88 闭合 CAD 导入

Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99，分支 codex/dxf-import-01a28436，基线 b6080ee。0.2.0 导入补丁和实测见 development/records/UI-02-import88。毫米经确认，两图识别 1/25 区域，保存重开通过。未验证大场生成和带弧编号导出。应用路径推送后释放。下一步执行 python -m unittest tests.application.test_import88，再验证带弧生成。#87 为独立历史交接草稿。

> **当前唯一接续 2026-12-17｜G2技术门PASS→G3**：G0/G1/G2 技术门均 PASS；active_gate=G3。G2 正式技术门由 WorkBuddy 于 2026-12-17 放行（PR #72，merge main 784d830；证据 `development/records/G2-WORKBUDDY/G2-RELEASE-EVALUATION-20261217.md/.json`）：九项生产容差批准为 `NSS-G2-PRECISION-APPROVED` v1.0（值与候选一致，未放宽）；独立 120m² 基准 `G2-BASEMARK-A-16766x7153-SEED23` 真实运行（761面/2177唯一共享缝/119.9272m²，全几何硬门 PASS，新 SHA 非历史 seed23 归档）；用户声明生产参数完整性 PASS，厂家文件字节真实性独立仍 NOT VERIFIED，且不作为通用软件技术放行前置。`g2_release.evaluate_release` decision=PASS、blockers=[]。**G2 软件范围关闭，不再追加 G2 编号。** G3 首个任务 G2-27 已完成有界真实诊断并合并（PR #73，merge e433287）：同一原始多外轮廓 DXF → 两个独立 G1 区域、两次冻结 G0 调用、组合 DXF readback PASS、原始 source digest 保持、production_released=false。当前进行中：G3-28 roadmap Phase 3 边界类别矩阵回归、G3-29 质量报告维度补齐、G3-30 禁止形态族检测门已由 PR #78 合并（merge commit c2c739e；矩阵 24 组真实 120m²×3 种子执行，矩形/曲线/L形/U形/狭长五类全通过且多种子稳定，多凹角/树池孔洞/极端长宽比三类为真实引擎边界并保留失败证据；质量报告补齐空洞检测与失败坐标，九类禁止形态全部有可执行门且阈值全部溯源冻结来源）。**G3 整门仍 NOT VERIFIED；G4 视觉、G5 施工/加工、G6 发布是独立后续门。** 不重测 ABCDE、不重复 G2 已验证内容、不改冻结 G0/G1/APP/容差/质量门槛。生产闭环遗留项仍保留但按用户裁定不阻塞 G3：① seed23 历史来源缺件保留，停止无新线索的重复搜档；② 真实供应商原件与实际荒料参数由用户在使用时输入，不预置、不猜填。


# 当前交接入口

日期2026-12-12；当前Gate和权限以governance/PROJECT-STATE.json及ACCEPTANCE-LOG为准。固定流程START-HERE.md，下一任务development/NEXT-ACTIONS.json，并核查对应Issue所有评论和开放PR。

2026-12-15 接续：已按路线 A 把 `governance` CI 触发范围收敛为 `[pull_request, workflow_dispatch]`，
push 事件不再触发该 workflow，解除 PR #58 的唯一阻塞项。`tools/verify_attribution.py` 规则未改。
若本 PR 合并成功，G0 集成栈进入 main；G1 放行另按 roadmap 与授权执行。


2026-12-15，#56 / branch feature/natural-seam-quality-001（补充裁定后）：内部共享分缝自然曲率公共规则已落地。内部共享分缝自然曲率公共规则已落地。根因是共享缝候选集合含裸弦候选且整形失败会静默退回直线脚手架；修复在共享缝生成与协调层，五风格共用同一检测门，阈值由五张登记原始意向图标定。产品真实生产路径落盘 DXF 纯直线缝 270 → 0、长直段 42 → 0，AutoCAD 2024 实测可读；五风格已验收锁定样本违规 89 → 54，节点审计与分级硬门 15/15 通过，按项目负责人 2026-12-15 裁定：修复只做形状微调（不移动交汇点、不重新分块）。最新一轮把曲率规则落到选形层（删除裸弦候选、肩形两节点间改为切线连续曲线、候选评分计入边数/节点间距/原料验算），生成路径不再移动交汇点：已验收 15 例曲率违规 89→0、节点审计 15/15、分块未变；新建 15 例纯直线/长直段/低于风格弯深全 0、节点审计 15/15、净板 3 块（基线 2 块）。如实记录待裁定：60 条缝掰弯后有效边计数达 9（分级带 5–8，总纲硬性下限 5 条全部满足）、净板阻断 1→4。0.8.6-dev 按裁定放弃，补丁已并入源码树只作存档。证据见 `development/records/NSS-NATURAL-SEAM-QUALITY-001/`。
## 当前材料与已完成项

- 原始A–E、完整总纲、视觉规程、控制手册、署名日志及治理CI已在main。
- 精确0.8.6源码ZIP和wheel已找回并纳入recovery/0.8.6只读恢复区；两包SHA/CRC、223/223源码清单、64/64包文件一致性通过。不依赖其他端私有存储。
- 原先source-import分支只有文档的结论仍成立，但实际恢复包现在已可取得，不能再让下一端重复找包。
- 当前G0技术门已PASS（2026-12-15，见 development/records/G0-CLOSURE/README.md），但恢复候选仍不是V2.0正式基线；正式源码集成、依赖锁、完整构建、GUI及五图最终用户视觉批准尚未完成。

## 新端第一项工作

1. 执行BOOTSTRAP里的标准库核验；用NEXT-ACTIONS选择任务并先查看现有负责人。
2. 优先Issue #5：隔离解包已恢复候选，核验#1各P0条目，记录依赖与实际测试、复用/替换矩阵。不要在包里修产品代码，也不要沿用包内旧规则覆盖根目录总纲。
3. Issue #7剩余项为真实端点接入：main保护已于2026-12-13实测生效（见下方记录与governance/BRANCH-PROTECTION-VERIFICATION.md），不能把同端多clone说成三端通过。
4. 最后#6汇总G0建议交总工/用户审查，未放行不启动后续阶段。

本轮候选测试尝试因缺pytest未执行；原报告67通过不代表本轮通过。包内旧C/D命名素材不是当前批准C/D，视觉一律用仓库根references/originals。

结束会话必须按governance/CONTINUITY-PROTOCOL.md留下可执行快照、署名JSON和已推送分支/PR；没有保存到远端的工作不得声称交接完成。


## 2026-12-12 当前A图已由用户明确替换

A-r2-20261212：references/originals/A/REF-A-original.webp，SHA256 be5fdd0e020b0efdae0ac217a2d3fe7cf11ced568c83d04f2cf8da9cd729cc52，60580字节，1875×839；来源为用户本轮image(10).webp。旧A e3b1ce08d19577bde1c3191cf3148ec1bba0d825c20dbdd7fefa667c17736f32仅供历史，不能继续作为当前对照图。新A的学习/profile/缓存/路由及视觉指标必须重新核验，历史候选报告不代表新A效果。B–E、产品总纲和不可变源码恢复包不变。完整来源与影响见references/A/REFERENCE-CHANGE-20261212.md，Issue #19。


## 2026-12-12 当前B图已由用户明确替换

B-r2-20261212：references/originals/B/REF-B-original.webp，SHA256 b0d1d9787763bc02966dd958c4c178f46a91b864f63fcd876a5af6bdaad20416，31690字节，1254×1254；来源用户本轮image(20261212-154800).webp。旧B 5a900728e55d981626422f03b34c6a27037db29f9d5cad369227a4ca6ef45113仅供历史追溯；新B学习/profile/缓存/路由及视觉指标须重新核验。当前A-r2、C–E、总纲和历史恢复原包不变。完整来源与影响见references/B/REFERENCE-CHANGE-20261212.md（Issue #21）。


## REPO-05 全成果仓库交付

用户要求全部开发成果保存到仓库，已更新固定提示词和存储/交接规则。本地仅临时工作区，无关聊天不用入库，有效需求/决定必须整理。大成果使用同仓库Releases或已批准LFS并提交可获取清单；不得依赖独占本地成果或外部私有包。Issue #23，详见STORAGE-AND-ASSET-POLICY.md。新端仍使用同一START-HERE入口。


## 用户验收职责澄清（#28）

Codex / Codex Cloud / UX-SCOPE-20261212。用户负责视觉效果与软件全部功能、操作流程和使用逻辑的实际试用验收，施工交付属于该范围。技术实现和测试由开发端负责。详见 governance/COST-AND-AUTONOMY.md。下一端按该职责提供可试功能块。文档更新，不代表任何功能已实现或验收。


## 2026-12-13 治理链路修复与 main 保护生效

WorkBuddy / WorkBuddy Windows / NSS-WB-20261213-0047。main 已推进到 21be0295a3e3227d4b4c3fceb87dac62fd5ba39d。

两处新端起步阻断已修复并合入：Windows CRLF 检出导致冻结哈希误报（PR #30）；main 上一份 alias 字段署名日志使 `session_start.py` 崩溃（PR #31）。main 分支保护已配置并做真实拒绝测试（直推 main 被 GH006 拒绝），证据见 governance/BRANCH-PROTECTION-VERIFICATION.md 与 Issue #7。

对下一端的影响：Windows 新克隆执行 `python3 tools/session_start.py --fetch` 现在可直接得到 head/main/gate/待办与最近署名日志；任何更新必须走 PR 且通过 governance 检查，直推 main 会被拒绝；#25 等既有分支基线早于新 main，合并前需同步。

未放行项不变：G0、源码基线、视觉、加工、施工图、三端独立接入均 NOT VERIFIED。


## 2026-12-13 G0-EDGE：A/B 超8有效边修复与主流程接入（PR #39 已入 main）

WorkBuddy / WorkBuddy Windows / NSS-WB-20261213-0047。基线 main 39f138d3485487a8f5a6fde28cef1b9d3f09f4c3。证据 development/records/G0-EDGE/。

一、实测根因（当前 A-r2 / B-r2 真实 6 m² 样例）：A 超8边 6/13、B 11/18；角点来源 87–96% 在共享缝而非域边界；相邻角点间距 60–200 mm 横跨 140 mm 语义合并窗口；缝整形在 A/B 六个幅度全部被拒回退（改整形逻辑两轮结果逐字节相同，已停止该路线）。

二、修复（真实轮廓与共享缝）：阶段一去掉共享缝上真实转角 <18° 的采样残留顶点并从同一缝网重新剖分；阶段二对仍超8边石块逐块定点重试，仅在目标边数严格下降、全体仍在 5..8、闭合零错误、覆盖零缺口时接受。计数规则未放宽，未删采样点伪造通过。DXF 导出前按六位毫米网格节点化共享缝。

三、A/B 技术检查（6 m²）：超8边 A 6→4、B 11→4；少边 0；闭合错误 0；覆盖缺口 0；P/M/S A 38.37/51.63/10.00、B 33.68/54.57/11.75，V2.0 容差全过；小板聚集 0；DXF 导出回读通过且真实漏号仍被拒。B 五块已批准合格小板（G006/G008/G009/G012/RESTORED-S）等级均 S 未变、S 邻接数与邻接集完全一致、面积变化 −2.06%..+0.50%，G009 邻接集前后同为 G004/G005/G006/G011/G012。

四、未通过与未验证：各仍剩 4 块超8边（参数扫描 6×6 组不再产生新证据，已按上限停止；合并重划方法同样无新证据）。生成主流程在 9 m² 有 13–14/17–20 块超8边、36 m² 有 55–56/64–66 块超8边，规模越大缺陷越严重；边数上限硬拒单独启用会阻断生长并产生少边碎块，因此该入口保留为 G1 架构待决项。正式 120 m² 样板运行中，加工/荒料排样/编号索引/大样/统计仍未验证。

下一端第一条可执行操作：按 development/records/G0-EDGE/README.md 复跑 6 m² 技术检查，然后从生成期改变石块轮廓生成方式（而非在既有缝网上再清洗）以消除剩余 4 块超8边；120 m² 运行结果见 development/records/G0-EDGE/120/。



## 2026-12-13 Windows 实机核验结论（#1/#5/#6 重要更正）

WorkBuddy / WorkBuddy Windows / NSS-WB-20261213-0047。证据 development/records/WIN-RUN/。

一、历史夹具在 Windows 可复现，且 #5 报告的"历史 A 摘要 FAIL"已定位为跨版本序列化差异：种子 1022/1021、块数 14/12、闭合错误 0、违规标记与归档完全一致，最大坐标偏差 2e-06 mm，仅 WKB 字节摘要不同（shapely 2.1.2 vs 2.2.0）。基线必须锁 Python/shapely 版本并以容差比较，不能以跨版本字节摘要判候选损坏。

二、当前 A-r2 自定义参考路径在 Windows 不可用：6 m² 边界、seed 1022、240 秒超时无产出；`__main__.py` 单次 CLI 最多执行 4 个完整生成配置（3 种子 + 1 残余面修复）。采样栈见 development/records/WIN-RUN/cli-hang-profile.txt。

三、内置档案输出与参考图在板块尺度与密度上明显不符（previews/ 内对照图），仅证明引擎可运行与当前形态水平，不是当前 A/B 验收。

下一端第一条可执行操作：按 #5 已定方向继续，或裁定"仅内置档案可用"的降级路线；不得把本轮对照图当作视觉验收。




## 用户补充：施工功能验收包含完整软件功能试用（2026-12-13）

用户明确：施工功能验收不是只看施工图或加工文件，而是用户对软件作为实际工作工具的完整试用验收。应覆盖V2.0定义的所有用户可见功能、各功能试验、模块间衔接、操作顺序与使用逻辑，以及完整设计/施工工作流；施工图、编号、大样、统计、加工资料和导出只是其中一部分。

开发端必须先完成全部技术自测与内部放行，再提供可运行版本、代表性CAD/项目样例、简明试用步骤、预期可见结果和覆盖全部功能的验收清单。用户只判断视觉效果、功能是否符合实际工作、操作逻辑是否顺手、施工交付是否可用。用户不承担技术测试、代码/日志检查、程序排错或技术正确性认证。开发端对实现、自动化/人工技术测试、缺陷定位修复、数据正确性、稳定性、兼容性和回归测试负全责。

## 2026-12-13，PR #43 前沿诊断

Codex / Codex Desktop Windows / G0-FRONTIER-01a26cea。最新结果和接续命令见 [前沿诊断与交接](development/records/G0-PIN-CORNERS/frontier/README.md)。旧记录所称运行中样板经 #42 核对为 144 m² 失败档案。正式 120 m² 尚未启动。

## 2026-12-13，PR #43 连续共缝与 B 原位锁板

Codex / Codex Desktop Windows / G0-SEAM-FRONT-01a26cea。最新实际结果、命令及下一步见 [连续共缝与 B 原位锁板](development/records/G0-PIN-CORNERS/frontier/SEAM-CONSTRUCTION.md)，远端 SHA 和写入权见 #6。

## 2026-12-13，PR #43 固定余区与锁板逐段验证

Codex / Codex Desktop Windows / G0-FIXED-FILL-01a26cea。A 最好覆盖 5.3256 m²，B 已量测两块锁板与 G011。下一操作和失败几何见 [固定余区与锁板](development/records/G0-PIN-CORNERS/frontier/FIXED-FILL.md)。远端与写入权见 #6。

## 2026-12-13，PR #43 局部重划与自由缝

Codex / Codex Desktop Windows / G0-LOCAL-JOINT-01a26cea。A 仅回退 P4/M8 时最小未填 0.366819 m²；B G011 降到 11 边，达到尺寸并保持锁板邻接。复现、当前阻塞及接续见 [局部重划与自由缝](development/records/G0-PIN-CORNERS/frontier/LOCAL-JOINTS.md)。写入权和远端头见 #6。

## A/B 已验收视觉路线优先恢复

按用户裁定停通用生成试验。见 [已验收输出、历史入口和取证交接](development/records/AB-VISUAL-RESTORE/README.md)。

PR #43 已收到 A/B 历史源码原包，三张验收图严格同源，包内默认回放尚未精确匹配。参见 [原包与接续证据](development/records/AB-VISUAL-RESTORE/README.md)。

PR #43 已按交付分卷恢复 2026-12-08 原包并校验，排除其中 STYLE_DENSE/STYLE_LARGE 为三张确认图的输出；见 [大型交接包取证](development/records/AB-VISUAL-RESTORE/README.md)。

跨端续接从 [PR #43 A/B 取证入口](development/records/AB-VISUAL-RESTORE/README.md) 获取已验收图、平衡版历史源码及 59 项 12 月 8 日早期 CAD/代码/运行记录。原始后期运行参数和 CAD 仍待追溯。


## 2026-12-16，G2-06 集成回归与异步生命周期完成

ChatGPT / Chat / 会话 `ChatGPT-Chat-G2-20261216-02`，分支 `chatgpt/g2-core-20261216`。首批 `research/g2_chatgpt/test_g2_integrated_regression.py` 10项固定输入集成测试与 `research/g2_chatgpt/job_lifecycle.py` / `test_g2_job_lifecycle.py` 的17项异步生命周期测试均已通过。PR #67 的最终 GitHub Actions Run #49719472091 SUCCESS：G2总回归76/76（G2-06新增27/27）、G1 schema、治理完整性、恢复完整性、治理测试30/30、署名覆盖21份日志/52路径全部通过。运行时长：G2回归22.360秒、治理单测1.588秒。未调用G0生成器、未重生成ABCDE、未修改G0/G1冻结资产。报告：`development/records/G2-CHATGPT/G2-06-INTEGRATED-REGRESSION-REPORT.md`。G2-06 DONE/PASS。G2总体仍NOT VERIFIED：生产精度未批准、120m²原始CAD provenance缺失、真实供应商证明与生产G0→G1 runtime/实际加工未验证；G3继续BLOCKED。下一步应继续处理G2总体生产级缺口，不重复跑已通过的G2-06回归，不重开形态研究。


## 2026-12-16，G2-07 原生 CAD → G1 validate_boundary 本地运行时

报告：`development/records/G2-CHATGPT/G2-NATIVE-BOUNDARY-RUNTIME-REPORT.md`。PR #70（Draft）：https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/pull/70

GitHub Actions Run #49725257405 在 commit `9310e7dc5f6e31875ab8e0a38c5a048ae857f23d` 成功：
- G2 回归 83/83 PASS（26.531s）。
- G1 schema PASS；governance integrity PASS；recovery integrity PASS（CRC、223 source-manifest entries、64 wheel package files）。
- Governance tests 30/30 PASS（1.149s）。
- Named attribution 25 logs / 58 changed paths PASS。

原始 ARC/SPLINE/bulge/hole CAD 的 source SHA 与 G0 geometry.input_sha256 一致；G0 每类38 faces、四岔0。修复后的适配器按每个 G1 normalized ring segment 输出一条 native source mapping，四类分别144/311/237/482条，完整覆盖 source parameter intervals。每个 chord 的 257 点测量误差在原始0.01mm候选界限内。

该 Worker 仅支持 G1 capabilities 与 validate_boundary；generate 明确不支持，不调用 G0 generator。四类样例仍为 diagnostic_only，不替代120m²原始CAD输入，也不代表生产生成/加工通过。

### G2 后续真实生产阻断
1. 九项生产 tolerance 尚未正式批准。
2. 120m² seed23 原始 CAD 输入/provenance 尚未恢复。
3. 真实厂家 stock 规格缺失；G1 evaluate_piece_fit 要求正数 height_mm，禁止虚构厚度/厂家。
4. 生产 G0→G1 generate worker/runtime 尚未实现并验证。

3D切割和批量排样属于G5，不应继续列为G2阻断。G2总体仍NOT VERIFIED，G3继续BLOCKED。


## 2026-12-16，G2 PR 收敛

- 唯一活动 G2 PR：#70（Draft，CI #49725960135 当前头部全通过）。
- 旧 PR #67 与 PR #69 已关闭，均未合并；它们的 G2 工作历史已由 PR #70 分支保留。
- G2-01～07限定工作包均完成；整体 G2 仍 NOT VERIFIED，G3继续 BLOCKED。


## 2026-12-16，G2-08 120m²归档单块二维原料适配复核

报告：`development/records/G2-CHATGPT/G2-08-ARCHIVED-2D-PIECE-FIT-REPORT.md`。  
CI Run #49727002407，commit `ebd86087547f5d75abb5ed5368826eda9f200bc5` SUCCESS：
- G2 89/89 PASS（40.305s）；G2-08新增6/6 PASS。
- G1 schema、治理完整性、恢复完整性 PASS。
- Governance tests 30/30 PASS（2.040s）。
- Attribution 29 logs / 66 changed paths PASS。

761块封存面全部重建并与报告顺序匹配；原料1200×600、历史净尺寸1170×570均761/761通过；200mm有效宽度761/761通过，最小203.394023mm。原始stock fit指标761/761复现，误差≤1e-7。

**边界**：此为封存几何的二维复核，不代表原始CAD来源已恢复；原始120m² CAD input SHA/entities/spans仍缺失。G1 stockSpec要求正数height_mm，归档无厂家厚度/供应商证明，故真实G1 evaluate_piece_fit仍未准备好。G2总体仍NOT VERIFIED，G3继续BLOCKED。


## 2026-12-16，G2-09 原生 CAD → G1 generate 请求绑定

报告：`development/records/G2-CHATGPT/G2-09-NATIVE-GENERATE-REQUEST-BINDING-REPORT.md`。  
CI Run #49729069166，commit `d97af78393b188c74721a35f71ccea6215a911c8` SUCCESS：
- G2 90/90 PASS（59.791s）。
- G1 schema、治理完整性、恢复完整性 PASS。
- Governance tests 30/30 PASS（2.795s）。
- Attribution 34 logs / 72 changed paths PASS。

四类原始CAD均构建完整G1 generate request envelope；source_asset_sha256、source_image_sha256和per-chord mappings（144/311/237/482）绑定正确。修复了G1 style.profile_id必须为UUID的格式问题，使用源图SHA派生稳定UUIDv5；generation-request与engine request envelope启用FormatChecker。

**边界**：本轮只验证generate请求契约，不执行G0 generator。Worker仍仅支持capabilities/validate_boundary，generate明确不支持。无真实供应商stock规格/厚度，不能构造生产加工请求。

### G2-10 下一步
实现冻结G0 generator的只读执行适配器：content-addressed source asset resolver、style profile UUID/source image SHA映射、由G1请求和冻结G0参考数据确定性导出piece count与stock net尺寸、单次固定seed执行、实际G0 geometry/report转G1 generation-result。不得修改G0、不做seed扫描；无法唯一确定的参数必须拒绝，不猜。生产门槛仍包括九项容差批准、120m²原始CAD来源恢复、真实stock height/vendor规格。


## 2026-12-16，G2-10 冻结 G0 执行预检计划器

报告：`development/records/G2-CHATGPT/G2-10-G0-EXECUTION-PREFLIGHT-REPORT.md`。  
CI Run #49730563588，commit `eb5e5115b081eae3de937450e15a9ea2537a0049` SUCCESS：
- G2 100/100 PASS（41.084s），G2-10新测试9/9 PASS。
- G1 schema、治理完整性、恢复完整性 PASS。
- Governance tests 30/30 PASS（2.026s）。
- Attribution 37 logs / 78 changed paths PASS。

预检器现可按原始CAD SHA解析G0 ZIP中的原始DXF并复算SHA；按source_image_sha映射冻结A-E profile并校验UUIDv5；按实际边界面积与冻结G0 A-E基准面积/块数密度派生piece_count；诊断模式仅可用历史net 1170×570；生产模式必须有approved注册容差及真实vendor/spec、height、kerf/allowance、usable rectangle，否则fail-closed。

四个原生A风格样本的派生count为ARC38（归档38）、SPLINE37（归档38）、BULGE39（归档38）、HOLE39（归档38）。该数量政策是确定性候选，尚未通过真实G0生成执行验证；不能把它宣称为生产批准值。

**G2-10 DONE/PASS仅限预检。** 本轮未调用G0 generator。下一步G2-11：固定一个原始CAD样本和固定seed，调用冻结G0 generator一次，检查实际G0 geometry/report，再转换为G1 generation-result并通过schema/语义/单终态验证。禁止seed扫描和修改G0源码。G2总体仍NOT VERIFIED，G3继续BLOCKED。


## 2026-12-16 G2-07 Worker 来源复核硬化

活动分支 `chatgpt/g2-core-20261216-r2` / PR #70。Worker 已从固定 CAD SHA catalogue 重开原始 DXF，并在 Worker 内重新计算 native spans、参数区间、transform、每弦误差和完整 mappings，再以 JCS 比较请求；两个 adversarial tests 检查重新计算外层 request digest 后仍拒绝伪造 chord error/transform。当前 CI 待执行，未提前宣称通过。该修复仅限四份固定诊断 CAD，不代表通用资产解析或生产 generate。


## 2026-12-16 — G2-11 PASS / G2-12 接续

G2-11 固定 ARC 原生 CAD 单次 G0→G1 诊断集成已完成并通过：
- CI #49746629226，commit `b01f3ce479a7c36824ff6cc10e12388df52ee45d` SUCCESS；
- G2 112/112、G1 schema/完整语义/来源映射/JCS请求绑定 PASS；
- G0 单次调用，local gate PASS；38 faces、90 unique two-sided seams；
- 123 source-only request mappings → 144 result boundary segments；
- 29 boundary nodes/edges reconciled，21 shared-seam endpoints updated；最大位移0.009892469947861846mm ≤0.01mm；
- Governance/recovery PASS，governance 30/30，attribution 44 logs / 101 paths PASS。

唯一证据报告：`development/records/G2-CHATGPT/G2-11-FIXED-G0-GENERATION-REPORT.md`；artifact manifest：`G2-11-PASS-RUNS/49746629226/artifact-manifest.json`。这只是固定ARC诊断集成通过，不是生产发布。

### 当前 G2-12 执行状态

四类固定生成覆盖的代码与CI artifact路径已实现，等待本次 PR #70 head CI 实跑：
- ARC/SPLINE/bulge/hole 原始CAD SHA固定，style A、seed43、数量38/37/39/39、1170×570诊断net；
- G2-11仍ARC-only；G2-12任务单独放行四 fixture 白名单；
- 每类仅一次冻结G0调用；每类独立artifact；任一失败保留证据并阻断，不调seed/数量；
- 要求 source-only boundary、boundary reconciliation、G1 schema/semantic/source mapping、topology/area/JCS与唯一terminal全通过。

实施报告：`development/records/G2-CHATGPT/G2-12-MULTI-FIXTURE-GENERATION-REPORT.md`。

### 120m² CAD provenance 追溯结果

从Library的2026-12-08 Codex handoff archive找回M9-07矩形12000×10000mm原始CAD（SHA-256 `58f1e4b856f9778d9f917e8a5b12ad255ce7f325387750c1a96e8f8fe3dff2d0`），其外轮廓与对应冻结基准输出完全相同。但这不是A-120m2-seed23（输出尺寸16766×7153mm）的原始输入；该文件仍NOT RECOVERED。禁止将矩形输入冒充seed23来源。完整证据见 `G2-12-120M2-SOURCE-PROVENANCE-AUDIT.md/.json`。

生产容差未批准、A-120m2-seed23原始CAD仍缺、真实厂家stock/height证据仍缺。G2整体NOT VERIFIED，G3继续BLOCKED。G2仍由ChatGPT/Chat直接执行，不委派Codex或WorkBuddy。


## 2026-12-16 — G2-12 首轮四类诊断实跑与SPLINE修正

CI Run #49751575362，commit `eb3044a7c9756c8c92daf9669074cb53c67c7841`：G0四类全部单次调用且local_pass；G1 ARC/bulge/hole通过；SPLINE在一条source mapping chord-error比较上失败。SPLINE G0实跑37块，四岔/近四岔0、面积误差0、重叠9.31e-10mm²、CAD delta 0；child采样弦差0.00271027210404524mm，parent映射采样最大值0.0027102601509304152mm，差1.1953e-8mm，均低于原0.01mm候选限值。

根因为父映射和子段使用不同相位的257点采样网格，parent sampled max不是保守上界。代码修正给request mapping的报告上界增加最多1e-7mm采样网格余量并封顶原0.01mm；实际child error仍无余量地受原0.01mm限值约束。同步修正G0调用后错误元数据，避免将已发生的一次生成误报为未调用。

四份首轮artifact ID：ARC 16977345921、SPLINE 16977350851、bulge 16976093568、hole 16977325867；ZIP SHA、文件SHA及SPLINE失败明细在 `G2-12-FIRST-RUNS/49751575362/`。G2-12仍未PASS，需新HEAD完整CI复跑。

## 2026-12-16 — G2-12 第二轮发现真实边界近似超限

CI #49752920527（119 tests，6个失败子断言均来自SPLINE）：parent/child 257点弦差比较已通过；ARC/bulge/hole再次G0→G1通过；SPLINE G0通过37块，但G1边界节点23需移动0.0113152654mm，超过原0.01mm限值。G0调用真实发生一次，返回码0；失败证据已如实保留。

第三轮修正不提高容差：原生CAD request ring调用冻结的native Span.samples算法，目标0.005mm（圆弧解析曲率细分、样条控制多边形Bezier误差界），新点直接在原CAD曲线上求值；沿用native自身递归/段数上限失败关闭。实际边界节点协调门槛仍为0.01mm，G0不改。测试核验细分目标、实际最大误差、细分次数和最终G1边界协调。

第二轮artifact IDs：ARC 16976543486、SPLINE 16976803866、bulge 16976977353、hole 16977087023；SHA及SPLINE失败证据在 `G2-12-FIRST-RUNS/49752920527/`。G2-12仍未PASS，第三轮完整CI待跑。

## 2026-12-16 — G2-12优化版四夹具功能诊断通过，剩署名纠正

CI #49755082597：G2 119/119 PASS；G1 schema/semantic/source mapping/JCS PASS；ARC/SPLINE/bulge/hole四类G0单次运行及G1转换全部通过；source mapping chord误差≤0.005mm；最大边界节点位移分别0.004928/0.002331/0.004626/0.002998mm，均小于0.01mm。治理完整性、恢复完整性及30/30治理测试通过。唯一失败是署名审计列出5份历史文件未被之前日志覆盖，已新增Chat-50纠正日志，不改历史日志，待完整CI复跑。四份artifact IDs：16976834822、16978645719、16976884717、16976719879；SHA在 `G2-12-PASS-RUNS/49755082597/`。G2-12功能诊断PASS，整体G2仍NOT VERIFIED，G3 BLOCKED。

## 2026-12-16 G2-12 final full-workflow closure

ChatGPT / Chat，branch `chatgpt/g2-core-20261216-r2`，PR #70 Draft。

Final CI Run #49756121762 on commit `e6690c8f564fd48961105bf8815ac60fbdbf4487` SUCCESS: G2 119/119; four fixed native CAD fixtures each invoked G0 exactly once and completed G1 generation-result schema/semantics/source mapping/JCS/reconciliation; governance integrity and recovery integrity PASS; governance tests 30/30; named attribution 49 logs / 120 changed paths PASS. Exact artifact IDs, sizes and ZIP hashes: `development/records/G2-CHATGPT/G2-12-PASS-RUNS/49756121762/artifact-manifest.json`.

G2-12 DONE/PASS for diagnostic scope only. G2 overall remains NOT VERIFIED. Production blockers: nine tolerance values remain candidate/not approved; A-120m2-seed23 original CAD input/provenance remains NOT RECOVERED; real supplier stock specification/height/usable dimensions remain missing. M9-07 12000×10000 rectangle is not a substitute. G3 remains BLOCKED.

Next: G2-13 production evidence closure. Build a source-backed precision evidence matrix across existing fixed CAD results, preserve candidate status absent formal approval, continue targeted source-provenance search for seed23, and require actual vendor documents rather than inferred dimensions. No G0 edits, no ABCDE regeneration, no visual-shape research.


## 2026-12-16 G2-17 接续检查点（ChatGPT / Chat）

- 会话：`G2-17-CHAT-20261216`；分支：`chatgpt/g2-core-20261216-r2`；起始 HEAD：`d52b2eeb3d65b3e2d0ae49727eb1b404b33490f2`；PR #70 Draft。
- 已复核 START-HERE、V2.0 完整总纲、COST-AND-AUTONOMY、PROJECT-STATE、CURRENT-VERSION、NEXT-ACTIONS、任务板、决策/治理文件、Issue #61 评论及 PR #70 状态。
- G2-16 已通过限定范围；G2-17 是通用 managed DXF 单次 G0 生成与实际 G1 generation-result 转换。现有运行时仍只允许四个固定哈希，不能声称已支持通用生成。
- 当前 HEAD CI #49826918820：G2 生成回归步骤成功，但治理检查因 NEXT-ACTIONS 的 G2-17 条目缺少必填 `inputs` 而失败（`FAIL: 'inputs'`）。本检查点补回该字段。
- 下一步：在隔离 G2 模块/测试内增加 managed source_cad 的通用诊断单次执行路径；固定 G2-11/12 回归不得退化；只允许一个非固定 fixture、A/seed43、按 G0 面积密度派生块数、1170×570 诊断净尺寸、90秒单次、无重试。生产条件不齐时必须零生成调用并失败关闭。
- 当前 G2-17 尚未完成通用生成代码及运行验证，**NOT PASS**；总体 G2 NOT VERIFIED，G3 BLOCKED。生产阻断：seed23 原始 CAD provenance 缺失、真实供应商规格缺失、九项容差未批准。
- 无本地执行证据：当前容器无法解析 github.com，故不得宣称本地运行测试通过；推送后以 Actions 当前 HEAD 结果为准。


## 2026-12-16 G2-17 managed-source runtime — ARC one-shot evidence and HOLE follow-up

- PR #70 branch `chatgpt/g2-core-20261216-r2`, code head `4efb9822033f004900768afcacea6ba00d0f0070`.
- The isolated generic managed-source runtime executed one new-SHA ARC-derived managed DXF through G0 exactly once and converted the actual result to G1 v1.0. CI G2 regression: 173 tests passed (1 optional skip); governance 30/30 passed. Final attribution step failed only because the two new module/test paths were not in the signed log. Do not call the run fully green until this is repaired.
- ARC artifact ZIP ID 17015883819, 423,677 bytes, SHA-256 `49ad17002644a9167c37d93618245d5d5aace734f1e83288315b8208e297cb9f`; artifact link in G2-17 report. Independent audit verified output hashes, G0 38 faces/90 shared seams/four-way 0/area error0/overlap9.3e-10, G1 topology PASS, native chord max0.004945567mm, boundary movement max0.004927760mm. QA remains NOT VERIFIED.
- ARC sample has no hole. The bounded next diagnostic is one distinct managed HOLE-derived source with one contained hole, style A/seed43/count39/net1170×570, one invocation/90s/no retries. Current test has been switched to that one-shot sample; do not rerun ARC.
- Add the missing signed attribution log for `managed_g0_generation_runtime.py` and `test_g2_managed_generation_runtime.py`; this is the sole failure in CI #49834115522.
- Production blockers unchanged; G2 NOT VERIFIED and G3 BLOCKED.


## 2026-12-16 G2-17 diagnostic runtime completed

- G2-17 is DONE for software diagnostic scope. Generic manifest-pinned managed source_cad → frozen G0 single invocation → G1 v1.0 result conversion passed on two distinct managed source hashes: ARC-derived (no hole) and HOLE-derived (one contained hole).
- ARC artifact #17015883819, SHA-256 `49ad17002644a9167c37d93618245d5d5aace734f1e83288315b8208e297cb9f`; HOLE artifact #17017652629, SHA-256 `dff675df6fb37393f8ffc7a668ae2e6110cb7c37e2ea47cfda6dc391952abc26`. Both artifacts were downloaded, extracted, and every run-manifest output hash independently matched.
- HOLE: 39 faces, 87 two-sided seams, four-way0, one contained hole, 650 source mappings, max chord0.0047300295mm, max boundary displacement0.0047218684mm, one G0 call 5.259s; G1 39 faces/728 nodes/87 seams/680 boundary segments; unique face IDs and grade area conservation PASS.
- ARC: 38 faces, 90 two-sided seams, four-way0, 173 mappings, max chord0.0049455667mm, max boundary displacement0.0049277602mm, one G0 call 3.223s; G1 38 faces/247 nodes/90 seams/194 boundary segments.
- Final CI #49835402064 SUCCESS on `28677ef57e6e346c10d60790ce1461e3c46a2c5f`: 173 G2 tests OK (1 optional skip), G1 schema/governance/recovery PASS, governance30/30, attribution66 logs/171 paths PASS.
- Future routine CI disables positive one-shot replay via `NSS_G2_17_RUN_ONE_SHOT=0`; negative fail-closed tests remain active. Do not rerun either ARC or HOLE managed source.
- Production remains NOT VERIFIED: seed23 original CAD provenance, genuine supplier stock/height document and nine approved tolerances are still missing. G3 remains BLOCKED.


## 2026-12-16 G2-18 接续快照（ChatGPT / Chat）

- 任务：通用生成入口生产失败关闭回归加固；Issue #61 / PR #70 Draft。
- 会话：`G2-18-CHAT-20261216`；分支 `chatgpt/g2-core-20261216-r2`；基线 `85344e4e32037498230f741f4968d8dfecf942e0`。
- G2-17 已完成诊断软件范围（ARC 与一个孔洞的 HOLE 两个不同 managed source_cad SHA），当前基线 CI #49836645233 SUCCESS；不要重放两个 one-shot。
- G2-18发现：原候选 tolerance 生产测试未配置 managed resolver，实际可能只触发 resolver 缺失；同时 approved tolerance registry lookup 读取了不存在的 `policy_version`，而冻结 G1 v1.0 字段是 `version`。
- 本轮只修复字段读取并添加两个负向 transport 测试：有效 resolver + candidate policy → `UNAPPROVED_TOLERANCE_POLICY`；有效 resolver + approved但未注册 policy → `TOLERANCE_POLICY_NOT_REGISTERED`。均必须证明 G0调用0。
- 无正向生成、无种子扫描、无G0/G1 schema修改、无生产容差批准。当前尚待远端CI，不得宣称通过。
- 外部生产阻断仍为 seed23 原始 CAD/same-run manifest 缺失、真实厂家荒料/厚度文件缺失、九项生产容差未批准；G2生产 NOT VERIFIED，G3 BLOCKED。


## 2026-12-16 G2-18 CI失败诊断续接

- 当前提交 `b5daf1d813aee5a1ea758d4642c5259257533ece` 的 CI #49838451618（run #854）失败：G1 schema通过，G2测试174项中1项失败、4项可选跳过。唯一失败为候选容差生产拦截 transport test：有效 resolver 条件下 worker 返回 `G0_GENERATION_FAILED`，而不是 `UNAPPROVED_TOLERANCE_POLICY`。G2-11/G2-12历史诊断产物上传成功；后续 governance/recovery/attribution 因测试失败被跳过。
- 不得放宽断言。新诊断提交在相同有效 resolver 上先直接调用 `plan_g0_execution` 并断言精确 G0ExecutionPlanError，再检查 transport terminal，并在断言失败时输出完整 terminal JSON，隔离 planner 与 transport 错误传播。
- 不重跑正向G0生成，不重放 ARC/HOLE，不做种子扫描。待下一轮当前 HEAD CI。
- G2生产仍 NOT VERIFIED，G3 BLOCKED。


## 2026-12-16 G2-18 schema-first错误分类根因与修复

- 已确认冻结 G1 `generation-request.schema.json` 的 if/then 规则：当 `parameters.diagnostic_only=false` 时，`tolerance_policy.status` 必须为 `approved`。候选容差生产请求会先被 G1 Schema 拒绝，早于 `plan_g0_execution` 的 UNAPPROVED 分支；planner直接调用应返回 `SCHEMA_INVALID`。
- 原 worker 将 Schema validator 的普通 ValueError 映射为通用 `G0_GENERATION_FAILED`，这是本轮实际 BUG。修复为 typed `GENERATION_REQUEST_SCHEMA_INVALID` 终态，并明确 `generator_invoked=false` / invocation_count=0。
- 另一个 approved-but-unregistered 请求通过 G1 Schema 后进入 planner，使用 G1 v1.0 `version` 字段查注册表并返回 `TOLERANCE_POLICY_NOT_REGISTERED`。
- 不修改 G1 Schema，不批准任何容差，不运行正向 G0，不重放 G2-17 ARC/HOLE。等待新提交完整 CI。


## 2026-12-16 G2-18 最终接续快照 — DONE

- G2-18（通用生成入口生产失败关闭回归加固）已完成，CI #856 / run #49840376176 SUCCESS，最终代码头 `b30189dae68c7f84c15d03e88f8117065a22974c`，PR #70 仍为 Draft。
- G2回归174项：170通过、4个有意跳过（3项G2-17历史one-shot不重放，1项未随checkout vendoring的immutable G2-12 ZIP审计）。G1 schema、既有G2-11/G2-12固定诊断矩阵与产物上传、G2-17归档证据步骤、governance/recovery、治理30/30、署名70日志/176路径全部PASS。
- G2-18修复：冻结G1 schema的if/then先拒绝 `diagnostic_only=false + candidate tolerance`，worker现返回typed `GENERATION_REQUEST_SCHEMA_INVALID`，并明确G0调用0；approved-but-unregistered通过schema后由planner返回 `TOLERANCE_POLICY_NOT_REGISTERED`，G0调用0。registry读取G1 v1.0字段 `version`，不是不存在的 `policy_version`。无G1 schema修改、无容差批准。
- G2-17仍仅诊断范围PASS（ARC与one-hole HOLE两个不同managed source，每个单次G0）；生产不放行。
- G2总体仍NOT VERIFIED / BLOCKED；G3 BLOCKED。生产缺口：seed23原始CAD/same-run manifest、真实供应商原始规格书/文件bytes、生产host资产库绑定、九项生产容差正式批准。不得用生成输出或synthetic fixture替代。
- 最终矩阵：`development/records/G2-CHATGPT/G2-13F-FINAL-READINESS-MATRIX.md`；G2-18报告：`development/records/G2-CHATGPT/G2-18-PRODUCTION-FAIL-CLOSED-REGRESSION.md`。
- 当前没有可以安全宣称生产PASS的后续G2代码任务；收到真实外部输入并接入生产host资产存储后，才继续定点生产闭环。不要启动G3。


## 2026-12-17 G2-13D archive audit supplement

- Materialized and independently SHA-256/ZIP-tested the 279.5MB Codex handoff archive: SHA `5bfc5a6512542238fbe356b0ebf293cc8803e05e3d44deb2210170b3e0628c2c`, 337 entries, 32 DXFs. Hash matches the prior manifest; prior 32-DXF extent sweep found no seed23 source.
- Materialized and independently checked M9-07 Stage4 archive: 42,123,367 bytes, SHA `0ddc888f790dc851a914b8042ecf9d23f40cdf308150c8bfb305de86ddba6b69`, 167 entries, 14 DXFs; no seed23 or supplier spec filename hits.
- The two specifically named additional Library archives remain inaccessible to raw-byte materialization; do not claim their contents.
- G2 production blockers unchanged: seed23 original CAD/same-run manifest, supplier-issued specification bytes, production host asset binding and nine approved tolerances. G3 remains BLOCKED.
- Supplemental evidence is recorded in `development/records/G2-CHATGPT/G2-13D-SOURCE-AND-SUPPLIER-PROVENANCE-AUDIT.md/.json`.


## 2026-12-17 G2-13D补充档案核验与宿主集成审计

- 新检查两份可物化Library归档：`NSS-native-AB-CAD-recovery-checkpoint.zip`（3,245,879 bytes，SHA-256 fd53a40b4a1ff692ebc07ade937592f67289ee2b55fa4abe6b7974f6c2d099db，117 entries，0个DXF/DWG/PDF；仅提到86.265m²的异形铺装111.dxf）；`NSS-0.8.3-dev-generic-layout-optimizer.zip`（1,750,085 bytes，SHA-256 2ea821ecdcc1768e5eceb68686e0e5549a84178a97d1562242363e4ee988173d，207 entries；唯一DXF为0.7.2生成的实验性120sqm-global-optimizer-draft.dxf；0.8.2 preflight是86.265m²异形铺装111.dxf）。两包全字节扫描未发现seed23或supplier/vendor/thickness/kerf关键词；不构成seed23源文件。
- `NSS-20261208-irregular-evidence-and-derived-CAD.zip` 与 `NSS-AB-historical-source.zip` 再次尝试raw materialization仍被拒绝，继续标记UNINSPECTED，不对内部内容作否定声明。
- 当前GitHub分支没有应用源码目录（src/app/frontend/backend等）；G2只包含research adapter/worker。当前worker从NSS_ASSET_ROOT + NSS_ASSET_MANIFEST_SHA256读取离线resolver配置，不能据此宣称真实桌面应用资产库/host pin已连接。没有真实应用代码时不创建假host registry。
- 新报告：`development/records/G2-CHATGPT/G2-13D-SUPPLEMENTAL-ARCHIVE-AND-HOST-AUDIT-20261217.md`。G2生产仍NOT VERIFIED/BLOCKED，G3 BLOCKED。


## 2026-12-17 G2-20 接续

- G2-19 supplemental audit commit: `83d43319bdc442053cbaa5ecc3808ae2ad9311a4`; Governance CI #859 SUCCESS.
- G2-20 owner: ChatGPT / Chat; issue #61; branch `chatgpt/g2-core-20261216-r2`; no Codex/WorkBuddy delegation.
- APP-01 A1+A2 is verified on separate branch `app/APP-01-a1-a2` @ `815342e25663b4567033a1793e0da497a4ec8002`, PR #66 open/unmerged. The app Engine Port is still a mock. Review #6363903058 blockers remain; no APP branch write in G2.
- G2-20 adds `research/g2_chatgpt/g2_worker_process_adapter.py` and its focused process/lifecycle regression. It is research-only, diagnostic-only, and does not claim live progress/cancel or production readiness. CI result must be read from the latest commit before declaring this work package PASS.


## 2026-12-17 G2-20 closeout / G2-21 start

- G2-20 PASS: process adapter plus six focused tests; CI #861 and #862 success. Latest policy verification #862: 180 tests in 93.124s, 14 skips; G2-11/G2-17 positive one-shots opt-in only; G2-12 diagnostics retained.
- G2-21 owner ChatGPT / Chat. Scope: strict read-only .nssproj package reader, verified CAD/reference asset inventory, temporary manifest-pinned NSSAssetResolver root, frozen A-E deterministic profile mapping, and explicit rejection of unverified supplier/tolerance evidence. Only `research/g2_chatgpt/**` and G2 records may be written; no APP-01 branch writes.
- APP-01 source remains separate branch/PR #66 and mock-only; project asset kinds currently cad/reference; StockSpec does not link supplier evidence. G2-21 will not promote these metadata fields into supplier proof.
- No G0 positive generation, no ABCDE regeneration, no tolerance approval.


## G2-21 closeout / G2-22 start (2026-12-17)

- G2-21 PASS: CI #865 `49942520289`, 195 tests / 114.650s / 14 skips; 15 strict .nssproj package bridge tests all passed; schema, G2-12 native CAD diagnostics, governance, recovery, attribution and uploads passed.
- G2-22 current: deterministic .nssproj→G1 request adapter and G2 worker native-CAD boundary integration. Use G2-21 bundle only; source spans must be derived from original DXF via native_boundary_runtime. Verify validate_boundary and production negative request. No positive G0 generation, no ABCDE, no tolerance approval, no APP-01 writes.


G2-22 implementation submitted: project_g1_request_adapter.py and nine focused tests; CI pending. See development/records/G2-CHATGPT/G2-22-PROJECT-G1-REQUEST-ADAPTER.md. No production release.


G2-23: development/records/G2-CHATGPT/G2-23-MANAGED-GENERATION-ADMISSION.md; CI pending. No production release.


## G2-24 request-driven interface (2026-12-17)

G2-23 scoped CI success: 49946719956. ChatGPT / Chat G2-24-CHAT-20261217 on chatgpt/g2-core-20261216-r2, base 6e2a113276c081417b6c12fb06d9a0cacb58981e, PR #70. User directs implementation rather than more checks. Managed runtime now invokes G0 using resolved A–E style, requested nonnegative seed and selected net, binds actual resulting metadata and retains preview. Historical fixed fixture regression unchanged; production closed. One new B/44/1180×580 managed hole-derived one-shot ≤90s, no retries, pending CI; read latest head/checks and archive artifacts/failure before claiming success. See development/records/G2-CHATGPT/G2-24-REQUEST-DRIVEN-GENERATION.md. No APP-01 writes. Next genuine limitation: implement generation-stage stone limits/multi-region compatibility, not more checks. Writing scope released after push; next ChatGPT uses this branch and #61/#70.

G2-24 closed scoped diagnostic: implementation 705ecc1ea414e3263b9bbb27a75e85debdd05556, CI #869 49947890823 all PASS, actual B/44/1180×580 on managed hole CAD once in 3.995s, 26 faces /55 shared seams, G1 terminal completed. Evidence ZIP development/records/G2-CHATGPT/G2-24-B44-1180x580-evidence.zip, SHA256 507a9ab50fea0802af48ecb3a2d7200d2080f2ee77115e58940a16bc370fd448; manifest development/records/G2-CHATGPT/G2-24-RUN-MANIFEST.json. Grade distribution does not meet product target; not visual or production pass. Next G2-25 generator-stage stone limits; current branch retained #70 Draft. No repeat G2-24 one-shot; written scope released, follow issue #61.

## G2-25 size-aware actual generation (2026-12-17)

ChatGPT / Chat; chatgpt/g2-core-20261216-r2; base c5c088a2c3fa2af49120b9a746c50d1a44c1178f; draft #70; #61. G2-24 current-head CI green. G2-25 implementation submitted: real capacity-controlled piece count, capped layout area targets, requested stock net tightening, both-owner candidate and joint-selection enforcement on actual geometry. No edits to G0/G1 frozen files. New isolated worker tests one B/44 managed hole cap300000mm², net1100×570, width≥200, aspect≤2.6; ≤90s no retry. Next inspect exact CI and archive evidence/failure; no claim until pass. Neck width, multi-region, nonzero joint and production remain not verified. See development/records/G2-CHATGPT/G2-25-GENERATION-STONE-LIMITS.md.

G2-25 scoped DONE. CI #872 49951048986 SUCCESS at 651132879abcf0e930b3eab8aa6164773f5fe828; G2 215 tests, 200 passed/15 skipped, governance 30/30, G1 schema/recovery/attribution passed. One B/44 native invocation 12.045s; 6.097353m² managed hole source; 26 faces, 55 seams; G0/G1 topology, zero area error, overlap and four-way; actual reconciled max area 296966.060 mm², min effective width 312.350 mm, max aspect 2.258044, all 26 fit 1100×570 and no size violations. Original stock 1180×580. 1320 allocation scores, layout_calls=1, joint_layout_gate_calls=1, joint_candidate_scores=0 (joint score hook NOT exercised in this sample; do not assert it was). Grade M 93.537%, S 6.463%, P 0; not target. No neck width, 120m², visual, production or app release. 17 manifest/transport hashes verified. ZIP development/records/G2-CHATGPT/G2-25-B44-size-limits-evidence.zip 800282 bytes SHA-256 024267fe5aed54ca874046c1bdc693e23a2f071b32da3ffb8f80f3a6a0b9a827, Git blob fe6d3de3a6208729a43e4a68249ea7e4bc0844e9.
Next G2-26: real multi-region generation, not new checking-only tasks. Writing lease released after evidence push; resume from latest PR #70 and issue #61. No default-branch merge or APP writes.


## G2-26 independent project region generation

ChatGPT / Chat; G2-26-CHAT-20261217; base dde1ec6a23a04f95d6942c3cf028370225dd66da; main 3843e577d1f578499cb5b7d0bf409ffe37a431a3; issue #61, PR #70. G2-25 evidence checkpoint CI 49951973896 SUCCESS.

G1 v1.0 binds exactly one source digest, transform, style and seed per request/result. Do not fabricate one envelope for independently configured regions. Implement project-level batch entry generate_enabled_project_regions (verified .nssproj) and generate_project_regions (individual G1 requests). Validate all before execution; serial isolated native invocation with actual per-region parameters, separate retained request/result/manifest. Batch rejects duplicate region IDs, differing project revisions, overlap/touch and unsupported multi-outer CAD per child. G0 naturally computes in native-local origin; verify actual native origin and translate a copy to project coordinates before existing source re-evaluation/reconciliation; native output remains unchanged. Combine actual native DXF entities in the project frame, retaining exact translated geometry and layer colors; verify serialization and seam count. Index per-region G1 result envelopes and aggregate counts/area; no synthetic G1 result or production release. Partial failures preserve child evidence and fail closed. Bound 32 independent regions per diagnostic batch; no parallel execution.

Experiment: one two-region batch, same verified managed hole CAD reused with explicit second placement +5000 mm X, A/43 and B/44 independently selected; max two native calls each <=90s, no retry/seed scan. Success requires both original local gates, translated G1 results, disjoint positions, exact composed CAD read-back and matching seam counts. No formal 120m², grade, visual or production approval. Not a demonstration of importing one multi-outer DXF; that is a separate remaining limitation. Local AST four files and local ezdxf primitive copied-entity translation sanity passed. Full CI pending (local shapely/rfc8785 absent).

Next inspect CI and permanently preserve batch evidence or failure. No APP/G0/G1 writes.


G2-26 first attempt and root cause correction: CI #874 / run 49956249220 FAIL at 4c3ffea0b6e65c5fd9c8ad1ca2fa9071700e8afa. 218 tests / 201 pass, 16 skipped, 1 error. First child G0 A/43 did execute once in 2.689s internal report: 39 faces, no overlap/area error/four-way, native unchanged, local_pass true. Conversion failed importing frozen regions/five/field_locked.bootstrap in the shared regression interpreter: "Run in a fresh interpreter". Zero completed G1 region results; second invocation never started; no combined CAD or batch success. No repeat within the predeclared experiment. Archived actual source/native output/preview/failure (12 files) development/records/G2-CHATGPT/G2-26-FIRST-ATTEMPT-failure.zip, 254412 bytes SHA256 a6658b3e1fa911eb8d9fbf083864cd76c733afd5315f72da0e73cfc7e4c70e74, Git blob 1997f2590c27566d54e9383d9fe6c58c071911fa. Root cause fixed by routing every region through existing G2WorkerProcessAdapter fresh isolated process (including conversion), resolver manifest pin and distinct output directory. No frozen changes. Unknown invocation counts on transport failure marked incomplete. AST PASS; fresh actual batch NOT VERIFIED. Next one bounded new batch after isolation fix, no repeated original failure, inspect exact CI before claim.
Write scope released after checkpoint; resume on PR #70, issue #61; G2-26 remains IN PROGRESS. Next explicitly opt into one isolated two-region sample; do not rerun G2-25.


G2-26 R2: Bounded G2-26 recovery sample: existing worker isolation fix at 4db21b0f6317fad91d0bc7b46313c09de7f9999f; one two-region A43/B44 real batch, maximum two invocations each ≤90s, no retries. Existing normal regression run 49956927827 covers same code; this exact-title commit runs only the positive batch plus schema/governance, no duplicate G2 regression. Actual result pending.


G2-26 R2 scoped actual generation and recovered composition evidence PASS; final routine CI pending. R2: normal isolation-fix CI 49956927827 SUCCESS, 218 tests 201 passed/17 skipped, governance 30/30. Targeted positive CI #876 49957245271 failed only at combined DXF serialization: both child isolated worker G1 completed, 39/87 A43 and 26/55 B44 faces/seams; native generator 2.695s and 1.903s; both zero overlap, area error and four-way and local PASS; G1 translated disjoint placement. Source same verified hole asset in two explicit locations. Each child output hash and job-message hash verified (30). 146 DXF entities, 4 native boundary objects (2 outer polylines and 2 circular holes), 142 single shared seams. Root cause: optional DXF default zero elevation and (0,0,1) extrusion omitted during serializer; all 146 canonical entity signatures exactly match with optional=False (nondefault geometry retained). Fixed composition and separated helper; directly ran exact revised composition on archived child outputs, no new generator invocation; actual combined DXF readback PASS, 65 faces, 12.194706m², 142 seams. Local recovery script extracts exact pure composition functions only due missing shapely/rfc8785. Preview drawn from actual result geometry, not formal visual acceptance. Original failing CI archive development/records/G2-CHATGPT/G2-26-R2-actual-children-and-composition-failure.zip, 1861373 bytes SHA256 9a2ce07cab4e6f1f795145c07b0298160cfe5b92af1869967b7dc04d8a7000de; corrected CAD development/records/G2-CHATGPT/G2-26-R2-combined-network.dxf, 131584 bytes SHA256 7053932afa4d844cdcd0628e178cadf1171286a0b7945aaec565c1c7cd2460c8; preview development/records/G2-CHATGPT/G2-26-R2-combined-preview.png, 17904 bytes SHA256 2a54454ee46ea1d5faf4345e97e1aa94bc0eb91b411f5222c3ae9a3fbc6227f7; manifest development/records/G2-CHATGPT/G2-26-R2-batch-manifest.json. Final routine CI pending; no new generation. Grade targets, 120m², visual, installation and production NOT VERIFIED. Current batch capability supported for disjoint placements; one multi-outer CAD import remains unsupported. No G0/G1/APP modifications.
Next check current-head CI; close G2-26 if green then G2-27 actual multi-outer input. Write scope released after checkpoint.
