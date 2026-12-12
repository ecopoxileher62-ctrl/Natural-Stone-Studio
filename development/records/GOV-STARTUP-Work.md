# GOV-STARTUP / 起步脚本被不合规署名日志阻断

执行者：WorkBuddy
开发端：WorkBuddy Windows
会话标识：NSS-WB-20261213-0047
任务：修复新端起步检查因署名日志字段不合规而崩溃（关联 Issue #7）
分支：governance/startup-log-robustness
基线 SHA：18b1f9ba9650c2c421fa12e2e784d8e3a07c7c2b

## 现象

main（18b1f9ba）新克隆后执行 `python3 tools/session_start.py --json` 直接崩溃：

```
KeyError: 'author_name'
  tools/session_start.py:26  logs.append({'author':d['author_name'], ...})
```

来源：`development/updates/UX-SCOPE-20261213-ChatGPT-01.json`（由 7dede0d 引入，PR #29 合并带入）使用 `actor` / `session_instance` 而非约定的 `author_name` / `session_id`，且 `issue` 为字符串 `"#28"`、`validation` 字段缺失。该日志自身已声明"三次更新直接写入 main、未走分支/PR"，属流程偏差记录。

影响：任何新端执行起步检查都会失败，跨端接续被阻断；`verify_attribution.py --base` 对该提交范围同样 FAIL。GitHub CI 在该次提交上未拦住（main 当时无保护，见 Issue #7）。

## 根因

起步脚本把"读取署名日志"当作必然成功的强断言，一份历史日志的字段命名偏差即可中断整个会话入口；署名校验器又把字段名写死为单一别名。两处都是工具侧脆弱设计，而非产品缺陷。

## 改动

1. `tools/session_start.py`：新增 `read_update_logs()`，按 `author_name/actor`、`session_id/session_instance` 兼容别名读取；无法解析或字段缺失的日志进入 `malformed_update_logs` 列表，不再抛出异常中断起步；状态文件读取显式指定 UTF-8。
2. `tools/verify_attribution.py`：`field()` 统一按别名取值，占位符（AI/unknown/tbd/todo/开发端/填写）仍被拒绝；`issue` 允许整数或 `#28` 形式字符串并规范化为整数；缺 `validation` 仍报错。
3. 新增 `tests/governance/test_startup.py`：别名日志可用、坏 JSON 只记录不致命、字段缺失只记录三项回归。
4. `tests/governance/test_attribution.py`：新增别名键可通过、占位符别名仍被拒两项回归。
5. 未修改任何历史署名日志（只追加、不覆盖），未改原图、冻结锁、总纲、Gate、恢复包与产品源码。

## 实际验证

- 复现（合并前 main 独立克隆 `_verify_clone` @18b1f9ba）：`session_start.py` KeyError 崩溃，已记录原始堆栈。
- 修复后本分支：`python3 tools/session_start.py --json` 正常输出，governance PASS、recovery PASS、malformed_update_logs=[]、recent_signed_logs=5 条（含别名日志）。
- `python3 -m unittest discover -s tests/governance -v`：29/29 PASS（新增 5 项）。
- `python3 tools/verify_governance.py`、`python3 tools/verify_recovery.py`：PASS。
- `python3 tools/verify_attribution.py --base 18b1f9ba9650c2c421fa12e2e784d8e3a07c7c2b`：PASS（署名覆盖 6 条变更路径）。

## 状态与回滚

治理起步链路修复：PASS（同端自审）。G0、视觉、加工、施工图、正式运行仍 NOT VERIFIED；不晋升任何源码基线。回滚：revert 本 PR。后续端建议在 Windows 新克隆重跑 `python3 tools/session_start.py --fetch` 复核。
