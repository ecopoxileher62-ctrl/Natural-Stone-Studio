# REPO-02仓库治理加固

Issue #13，执行端Work，分支governance/hardening-round2；基线c19ec2834615d8a143d7dcb760f62d424682b806。用户授权继续完善；不修改产品源码、原图或完整V2.0。

只读核验source-import分支6d280abe2999eca51bc5c19a525b4d4b17300282：git ls-tree -r仅3个文档，无源码。修正当前状态及不存在MIG-003任务依赖；历史审计快照保留。增加固定原图/总纲身份锁、链接与门禁状态检查、负向验证测试、只读会话起步工具、接入登记及可复制接续指令。W与PMS统计口径/编号默认位数仍待裁定，不自行实现。

实际验证：python3 tools/verify_governance.py通过；python3 -m unittest discover -s tests/governance -v为10/10通过；python3 tools/session_start.py通过并显示本地修改，不切换分支；git diff --check通过。首次测试发现测试根目录多上溯一级，已修正后重跑全10项通过。治理检查无法替代main保护、独立评审或三端实测。G0仍未通过。

回滚：revert本PR，保留Issue和证据；其他分支及源码包不动。
