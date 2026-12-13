# 用户已确认的 A/B 铺装输出基线

Codex / Codex Desktop Windows / AB-RESTORE-01a26cea。关联 Issue #6、#3、draft PR #43，分支 codex/g0-pin-corners，起点 90c8de3fe01fa557c027529170a0b4984dfef50a。

用户明确停用 PR #43 反复运行的通用生成路线。三张原始 PNG 来自用户交付的 AB_visual_images.zip，原样锁为已验收的输出基线，不要求重复验收。仓库登记的意向原图仍用于输入。文件哈希、大小、来源以及复现结果见 [manifest.json](manifest.json)。

已核对恢复包 0.8.6 中 visual_baseline/detail_stone_review.py。该历史脚本输出尺寸、边距和两种风格均与验收材料特征吻合，是待确认候选。按默认设置真实执行了 A/B 各一轮，每轮 12 个原脚本候选、120 秒上限，未做额外参数搜索。Python 3.12、已有 NumPy/Pillow/Shapely 与隔离安装的免费 SciPy 1.15.3。命令在已核验解压根且 PATH/PYTHONPATH 可导入同包的环境执行：

    python -m natural_stone_studio.visual_baseline.detail_stone_review --style A --output A-replay.png
    python -m natural_stone_studio.visual_baseline.detail_stone_review --style B --output B-replay.png

两次均完成。与同尺寸验收 PNG 比较，A 有 295,003 个灰度像素不同，B 有 273,991 个。验收图在三个灰度阈值下的连通区域计数稳定为 A 114 块、B 102 块，同目录 120sqm-stones.geojson 有 199 个面，实测 120 m²，不对应验收布局。回放是历史入口排查证据。

精确源码版本、原生成参数、对应原生 CAD 和同版几何仍未找到。旧 Library 清单里的开发检查点仍是线索；本端没有已验证的 Library 枚举入口。下一动作是由能读取历史项目 Library 的接续端定点找同名 A/B 输出和相邻的 CAD、参数、源包或运行日志，以 SHA-256 或同一排布几何对证。精确复现后，才在这条原版路径修施工硬门。完整技术检查和正式 120 m² 仍未启动。
