# GOV-CRLF / Windows 冻结身份校验修复记录

执行者：WorkBuddy
开发端：WorkBuddy Windows
会话标识：NSS-WB-20261213-0047
任务：治理起步校验在 Windows CRLF 工作树下误报冻结身份锁变更（关联 Issue #7）
分支：governance/crlf-checkout-hash
基线 SHA：343826ae0ba922a2c630ae04dda2e2789ea05528

## 现象

在 Windows 10、`core.autocrlf=true` 的新克隆中执行：

- `python3 tools/session_start.py --fetch`
- `python3 -m unittest discover -s tests/governance -v`

均失败：`Frozen identity lock changed; requires explicit reference/spec review`。Linux CI 与 GitHub blob 校验正常，但 Windows 新端起步检查恒失败，阻碍跨端接续。

## 根因

`tools/verify_governance.py` 直接对冻结文本文件的原始工作树字节求 SHA-256。仓库 blob 为 LF，Windows 检出为 CRLF：

| 文件 | Git blob SHA-256 | Windows 工作树 SHA-256 | CRLF |
|---|---|---|---:|
| governance/BASELINE-IDENTITIES.json | b04d5cee552e72e362f273508b5dfb8b9eec7e2467fe73ecdbbdd68f97c4417e | 6d21d354d9cf8c9ac01887836d5dbc9612fc2dadf229e6740c57da0f0ea560d7 | 76/76 |
| docs/master-spec/NSS_Product_Requirements_Technical_Control_Master_V2.0.md | 62f2c5678aa81c34171902ed73bed31254a315ae4b8925f0c16652091f1f1638 | 75056746643ca12300231041b756f05e8a3fe3eeff9f86d5bafc61303696bba5 | 1062/1062 |

这不是原图或冻结内容被改动，而是换行符归一化缺失。A/B 用户授权替换后常量已同步更新；本问题是校验脚本的跨平台缺陷。

## 改动

1. `tools/verify_governance.py` 新增 `canonical_sha256(path)`：仅将 CRLF 归一化为 LF 后求哈希；用于冻结身份锁和总纲哈希校验。真实内容变化仍会失败。
2. `tests/governance/test_integrity.py` 新增：
   - `test_windows_crlf_checkout`：模拟 `core.autocrlf=true` 检出，仍应 PASS；
   - `test_crlf_does_not_hide_lock_change`：CRLF 下篡改锁内容仍应 FAIL。
3. 未修改原图、冻结锁内容、总纲、Gate 状态、恢复包、产品源码或任务状态。

## 实际验证

- `python3 tools/verify_governance.py`：PASS。
- `python3 tools/verify_recovery.py`：PASS（源文件 223/223、wheel 64/64、CRC PASS；仅为恢复候选证据，不是 G0 放行）。
- `python3 -m unittest discover -s tests/governance -v`：24/24 PASS（含两项新增回归）。
- `python3 tools/session_start.py --fetch --json`：head=main=343826ae…，governance=PASS，recovery=PASS，gate=G0。

## 状态与回滚

治理起步校验修复：PASS（同端自审）。G0、视觉、加工、施工图、正式软件运行均 NOT VERIFIED；本修复不晋升任何源码基线。回滚方式：revert 本分支提交或关闭对应 PR，不改其它端工作。下一端在 Windows 新克隆重跑 `python3 tools/session_start.py --fetch` 即可复核。
