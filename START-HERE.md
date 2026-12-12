> 用户最新要求：只验收视觉和软件功能与使用，技术决策由当前开发/集成端负责。先读governance/COST-AND-AUTONOMY.md；节约额度，避免重复研究/反复扩写治理文档，优先交付可运行成果。

# 唯一开发入口：每个开发端从这里开始

本文件负责流程，不保存会过期的版本号、阶段或任务指令。当前事实从下表文件和GitHub最新记录读取。复制提示词见[固定启动提示词](docs/UNIVERSAL-START-PROMPT.md)，今后切换开发端复用同一份即可。

## 先定位，再动手

| 要知道什么 | 读取哪里 |
|---|---|
| 当前HEAD和最新main | Git fetch或连接器读取默认分支完整SHA；检查开放PR |
| 当前产品阶段与权限 | governance/PROJECT-STATE.json、CURRENT-VERSION.json、governance/ACCEPTANCE-LOG.md |
| 软件要做成什么 | 完整V2.0、DECISIONS.md、AGENTS.md |
| 下一项可做工作 | HANDOFF.md、development/NEXT-ACTIONS.json、TASK-BOARD.md及对应Issue全部评论 |
| 上一端实际改了什么 | git log、CHANGELOG.md、development/updates/新增署名JSON、关联PR和development/records证据 |
| 哪里有源码和依赖 | BOOTSTRAP.md、recovery/README.md、CURRENT-VERSION.json；候选不自动等于正式源码 |
| 原图与视觉标准 | references/README.md、原图身份清单、governance/VISUAL-ACCEPTANCE.md |
| 怎么分工、提交和交接 | SYNC-PROTOCOL.md、governance/CONTINUITY-PROTOCOL.md、署名日志规则 |

不需要先读全部历史聊天。完整总纲必须读；历史报告只按当前任务引用追查，报告中的旧状态不覆盖当前状态。

## 本地具备终端时

从仓库根目录，Python 3.12：

```bash
python3 tools/session_start.py --fetch
python3 -m unittest discover -s tests/governance -v
```

Windows可用 `py -3.12` 替换 `python3`。工具不切换分支、不覆盖文件、不自动领取任务。若HEAD不是最新main或存在本地修改，先保全并检查差异，再建任务分支；不能reset覆盖前端工作。起步检查只证明材料一致，不授权越关。

只有GitHub连接器时，逐份读取以上文件、Issue/PR和最新署名日志；程序未运行明确写NOT VERIFIED。需要执行而端点没有运行能力时，先完成能做的证据/文档审查，再将执行子任务通过Issue交接，不伪造测试。只有读权限时不宣称更新已同步，明确缺少写权限。

## 选择任务

优先检查未合并PR和前一端交接。如果已有写入负责人，先核查是否释放或由负责人/集成者移交，不抢写。否则按NEXT-ACTIONS优先级筛选当前Gate、依赖满足、Issue未被领取的任务。表和Issue不同步时以可核验的最新Issue/PR及验收证据为准，先修正对应快照并署名。没有合格任务就记录具体阻塞，不自开下一阶段实现。

开始前在Issue写名字、端点、实例、base SHA、分支和路径范围。接手后先复现上一端结论，检查具体代码/文件，避免重复修复。每次交付必须留下署名日志、证据、PR和接手快照；具体要求见[连续交接协议](governance/CONTINUITY-PROTOCOL.md)。

此流程未来阶段不变；放行阶段、下一任务、源码入口和检查命令由执行端在仓库维护，用户无需反复改提示词。


## 全部开发成果仓库交付（用户2026-12-12新增）

所有开发成果必须以本GitHub仓库作为可获取的交付与同步位置，不能只保存在本机、聊天附件、个人网盘或其他端无权访问的位置。包括源码、脚本、配置、依赖、测试、输入样例、原始参考资产、几何/CAD输出、预览、报告、有效运行日志、失败样本、统计、构建/安装包、技术决策和交接材料。聊天中的有效要求和裁定须整理入仓库；无关聊天不用上传。

本地仅为临时克隆、运行与处理区，不是成果唯一保存位置；不得在远端保存确认前清理唯一副本。已完成成果通过任务分支/PR集成，未完成工作也持续推送可恢复检查点和draft PR。

普通文件用Git；大成果通过同一仓库的Releases或已批准LFS保存，并在仓库中保留版本、关联commit、实际获取位置、大小和SHA256清单。不得用单独外部存储、临时CI日志链接或本机路径冒充交付。LFS须验证真实对象可下载，Releases须验证附件；Git LFS指针或文件名不等于文件已同步。

交接者必须从远端核实成果可取得，署名记录中列出成果路径、版本与验证情况。同步失败或权限不足要标明缺件和恢复方式，不能声称完成。原始参考图的替换仍需用户明确批准；仓库既有凭据与隐私规则不变。
