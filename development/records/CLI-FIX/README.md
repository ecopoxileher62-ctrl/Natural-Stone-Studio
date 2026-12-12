# CLI 检查参数修复

Codex / Codex Cloud / CLI-FIX-20261212，#1/#5，PR #25。按最新技术自治规则同端审查，范围仅隔离恢复候选的已定位异常，不晋升正式引擎。

运行 python3 tools/prepare_candidate.py <不存在的新目录>，先核验恢复原包，再解包并显式传递 style_id，修复两处调用。原包保持不变，修改补丁见 inspection.patch。按 G0-CX-verified/requirements.txt 准备环境，在候选根执行本目录 test_inspection.py 与候选 test_reference_generation_dispatch.py。tests.txt 保存实际结果。测试覆盖39/40块、A/B及自定义风格、两调用点、历史身份与审批。

实验上限为一组11项回归、单轮30秒内，成功标准为检查到达且档案/审批用例保持通过。未执行全CLI生成、120m²当前图视觉、GUI或施工验收，均NOT VERIFIED。下一端先同步main的自治规则和本PR，再执行prepare工具建立可运行候选并验证当前图完整生成路径。新产物必须入库。修复来源为#1关联的0.8.6 NameError，最初引入提交未定位。回滚删除隔离目录即可重建，仓库中保留恢复原包和日志。最终提交/远端核验及写入权见#5评论。
