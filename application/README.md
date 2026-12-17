# Natural Stone Studio — G2 桌面诊断集成候选

复用 WorkBuddy APP-01 A1/A2 源码（PR #66，815342e25663b4567033a1793e0da497a4ec8002），仅在独立集成分支接入 G2 的实际生成工作区。原 APP 分支与冻结 G0/G1 不改动。非正式发布，施工、视觉及生产验收均 NOT VERIFIED。

## 运行

完整克隆本集成分支，使用 Python 3.12，在仓库根目录执行：

```bat
python -m pip install -r application/requirements.txt
cd application
python -m nss_app
```

创建项目 → 导入 CAD（当前真实生成支持单外轮廓及孔洞）→ 在意向图库添加并绑定一个已支持的登记原图 → 在荒料与加工录入并绑定一个实际库存规格 → 生成工作区 → 选择保存目录 → 生成。默认 0mm 密拼。输入不符合 G2 支持范围时明确返回失败；不能将预览导入成功理解为生产就绪。真实结果显示 CAD 线稿，可保存实际 DXF，同时保留独立 input.nssproj/结果或失败。多外轮廓原始 CAD、非零缝、施工编号/大样/正式统计、任意新图学习、120m² 正式样板与 Windows 安装包并未完成验收。

保存/恢复：正式项目保留上次文件及完整独立恢复包（含新导入的原始资产）；旧版 JSON 恢复点不自动导入、不删除。自测 `python -m unittest discover -s tests/application -t . -v`；真实生成仅在指定一次性实验开关下执行，不默认重放。

详细历史见原作者 PR #66 和 G2 #70；本次集成的可恢复记录见 development/records/G2-CHATGPT/G2-CLOSE-APP.md。
