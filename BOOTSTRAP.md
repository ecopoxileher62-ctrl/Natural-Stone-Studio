# 环境与材料起步

## 治理、恢复核验

仅需Git及Python 3.12标准库；不用先安装CAD、GUI、pytest或云服务。

```bash
python3 tools/session_start.py --fetch
python3 tools/verify_recovery.py
python3 -m unittest discover -s tests/governance -v
```

原始A–E在references/originals；精确0.8.6恢复候选ZIP和wheel在recovery/0.8.6。执行端只连接GitHub即可取得本轮接手的关键材料，不需要私有文件空间、旧聊天或其他端本机路径。

## 只读源码审计候选

先核验再解包到新的临时目录，不能覆盖已有工程：

```bash
python3 tools/verify_recovery.py --extract /tmp/nss-086-audit
```

Windows使用新的可写临时目录替换路径。展开后的NaturalStoneStudio-0.8.6-dev目录包含pyproject.toml、natural_stone_studio、tests及历史报告。它是恢复候选，未批准为V2.0活动源码；G0完成后需明确批准导入位置，不直接在归档中修改或运行其安装脚本。

只读检查无需安装依赖。需要复跑候选测试时，在隔离虚拟环境按其pyproject.toml配置准备Python>=3.12，依赖shapely、numpy、ezdxf、scipy、Pillow，测试用pytest，可选图像分析opencv、GUI PySide6。精确依赖锁仍待G0/G1形成，不能宣称跨端已可复现构建。下载不可用或模块缺失时记录具体缺件；不得把未运行当测试通过。

本轮当前执行环境缺pytest，候选功能测试未运行；原报告67测试通过仅是历史记录。Windows GUI、完整回归、120m²视觉均未在本轮通过。

正式活动源码、版本、安装与测试命令将由源码集成PR更新本文件和CURRENT-VERSION；新端仍按同一START-HERE入口读取。

## 2026-12-12 G0-CX 审计更新

Codex / Codex Cloud / G0-CX-297682a3，#5 只读审计（关联 #1、#6）。两环境各 50/51 通过，历史 A 几何摘要 FAIL；另复现 CLI 检查函数 style_id 未定义。当前 A-r2、B-r2 无内置匹配，未审批被拒。G0 NOT VERIFIED，未修产品。

此前缺 pytest 为旧环境记录。先查看 #5 最新交接、PR 和[审计证据](development/records/G0-CX/README.md)，再执行 `bash development/records/G0-CX/run.sh` 复现失败。历史原包比较仍依赖 #3。
