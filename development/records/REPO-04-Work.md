# REPO-04 / ChatGPT Work / Work / REPO-04-Work-20261212

Issue #17，基线7374e1ed3021b37ce9122888b1c604dac3547651，分支governance/universal-onboarding。用户授权全新端点独立接续与固定提示词。

找到根目录精确0.8.6包并恢复完整原字节；SHA/CRC、223/223清单和64/64文件一致性复现通过，见migration/SOURCE-RECOVERY-2026-12-12.md。只读审计归档不是活动源码基线。未安装/修改产品、原图、总纲。

固定提示词不再硬编码G0或版本；动态状态/任务选择，起步依赖说明，无终端端点读取路径、会话中断/WIP提交和交接快照已补齐。下一端优先Issue #5的源码审计，可独立做#7接入。

本轮执行尝试候选pytest测试因No module named pytest未运行。治理/恢复检查、接手模拟和远端CI结果记录于关联PR。不可声称整套软件已可用或G0通过。

回滚：revert本PR，并按署名要求新建更正日志；不改其他端任务分支。

实际本地检查：verify_governance PASS；verify_recovery PASS（223/223，64/64）；全部治理测试22/22 PASS；session_start从无会话记忆读取最新状态并识别下一任务Issue #5；diff --check PASS。署名JSON覆盖全部本批次路径。

会话交接：已完成固定入口、恢复归档及标准库检查；未完成G0功能审计/正式基线/依赖锁/真实跨端和main保护。下一端先按BOOTSTRAP核验并在Issue #5领取源码审计，第一条操作python3 tools/verify_recovery.py。环境Python3.12，本轮缺pytest；失败原因已记录，不能冒充通过。最终候选SHA和远端CI见关联PR。本任务合并后释放REPO-04写入权，其他任务尚未被本会话领取；无必须依赖本地的未上传交接材料。

公开发布授权：自动审批首次拒绝把恢复ZIP/wheel挂入公开仓库，理由是缺少明确公开授权；随后已向用户说明仓库公开及两文件可被任何访问者下载，用户明确回复“同意，将这两份文件发布到当前公开仓库”。本次公开原包以该明确授权为依据。
