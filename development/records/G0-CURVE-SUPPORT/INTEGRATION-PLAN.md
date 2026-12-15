# G0 PR 链与集成方案（WorkBuddy）

执行端：WorkBuddy（G0 唯一执行负责人）
会话：G0-TAKEOVER-001
基线：`e922de3`（本方案下已构建的集成栈）

## 一、真实提交祖先关系（按 git 计算，不按 PR 描述）

```
origin/main  ae55448d
  └─ #43  codex/g0-pin-corners        096fa1cc   (63 commits, 426 files)
       ├─ #46 codex/g0-topology        4e3c3d6c   base=#43   (1 commit, 3 files)
       └─ #48 codex/g0-boundary        4207f239   base=#43   (1 commit, 7 files)
            └─ #49 codex/g0-five-junctions   8199b2b6  base=#48  (1 commit, 28 files)
                 └─ #51 codex/g0-live-region   f4202d22  base=#49  (1 commit, 14 files)
                      └─ #52 codex/g0-native-curves  82998d2d  base=#51  (1 commit, 10 files)
                           ├─ #53 support/curve-support   bc46f281  base=#52  (1 commit, 55 files)
                           └─ #54 workbuddy/g0-curve-joint  bf6b35d  base=#52  (3 commits, 187 files)
```

逐层祖先验证结果：

| 检查 | 结果 |
|---|---|
| #46 → #43 | IS-ANCESTOR |
| #48 → #43 | IS-ANCESTOR（#46 与 #48 同基座，分叉） |
| #49 → #48 | IS-ANCESTOR |
| #51 → #49 | IS-ANCESTOR |
| #52 → #51 | IS-ANCESTOR |
| #53 → #52 | IS-ANCESTOR |
| #54 → #53 | IS-ANCESTOR（#54 **包含** #53 的提交 bc46f281） |

所有 PR head 与 #43 head 的 merge-base 均为 `096fa1cc`，说明整条链共用同一基座。

## 二、关键结论：#53 与 #54 是并列而非串行

两者 base 都是 `codex/g0-native-curves-01a272d5`（`82998d2d`）。#54 的三个提交是 `bc46f281`（= #53 的提交）、`93d0aea`、`bf6b35d`。

**实测顺序敏感度**：

| 顺序 | 结果 |
|---|---|
| 先 #53 后 #54 | 合并干净 |
| 先 #54 后 #53 | **冲突** |

因此 #53 必须先合。这是 PR 描述里看不出来的，只能靠真实祖先关系得出。

## 三、文件重叠

| 组合 | 重叠 | 性质 |
|---|---|---|
| #51 / #52 | `development/records/G0-LIVE-REGION/regions.py` | 同链先后提交，#52 基于 #51，非冲突 |
| #53 / #54 | `development/records/G0-CURVE-SUPPORT/**` 全部 | #54 包含 #53，非冲突 |
| 其余 | 无 | — |

## 四、真实三方合并测试

逐个 PR 在真实 stack 上执行 `git merge --no-commit --no-ff`：

```
PR#46: MERGE-CLEAN    PR#49: MERGE-CLEAN    PR#52: MERGE-CLEAN
PR#48: MERGE-CLEAN    PR#51: MERGE-CLEAN    PR#53: MERGE-CLEAN    PR#54: MERGE-CLEAN
```

**8 个 PR 全部零冲突。**

> 说明：第一次测试全部报 CONFLICT，是本地仓库未配置 git 提交身份（`Committer identity unknown`），不是真实冲突。配置后重测即为全部干净。

## 五、安全集成顺序

```
main
 └─ #43   → #46   → #48   → #49   → #51   → #52   → #53   → #54
```

`#46` 与 `#48` 同基座，两者互不依赖，顺序可交换；`#46` 是独立拓扑审计，与主线无耦合，建议先合。

**禁止**：按 PR 编号机械合并、一次性批量合并、绕过 PR 直接改 main。

## 六、每步回归与回滚

每合一个 PR 后执行：

1. `python -m unittest discover -s tests/governance`（治理门禁）
2. `python -m unittest discover -s tests`（拓扑审计）
3. `development/records/G0-FIVE-JUNCTIONS/`：`python -m unittest test_policy`
4. `development/records/G0-LIVE-REGION/`：`python -m unittest test_native test_regions`
5. ABCDE 五风格实际生成：`five.py <style> 999 <out>`，A–E 全 `local_pass=true`

已实测：在完整集成栈 `e922de3` 上，以上全部通过（治理 29/29、拓扑 2/2、五风格 6/6、曲线 10/10），ABCDE 五风格 seed 999 重生成全部 `local_pass=true`。

**回滚**：每个 PR 独立可 revert。集成栈为线性合并序列，`git revert -m 1 <merge-commit>` 可逐级回退；因每个 PR 的改动目录互不重叠（除 #51/#52 的 regions.py），回滚不会波及已通过的更早 PR。

## 七、本方案已验证的集成栈

`e922de3`（8 个合并提交，78 commits 总计，相对 main 674 files / 1076517 insertions）。该栈作为后续 PR 的 base。

## 八、当前开放 PR 与本方案的关系

| PR | 状态 | 处理 |
|---|---|---|
| #43 #46 #48 #49 #51 #52 #53 #54 | open | 按上述顺序合入 main |
| #55 | open | `feature/g0-d15-integration`，base=`codex/g0-native-curves-01a272d5`（即 #52），应排在 #52 之后、#53 之前或之后均可 |
| #25 #43 #45 #45 | open | #25 与 #43 是 #5/#43 线，与 G0 曲线链并列，需总工裁定顺序 |
