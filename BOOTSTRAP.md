> 2026-12-15 G1 接续：当前技术研究线为 main 中 PR #58/#59 的五风格候选引擎，0.8.6-dev 仅归档，不再恢复安装。G1 契约检查使用隔离 Python 环境：python -m pip install jsonschema==4.24.0 rfc8785==0.1.4 shapely==2.1.2；python tools/validate_g1_schemas.py。G2 #61 / APP-01 #62 按各自新分支和契约运行，正式应用依赖锁、安装与真实运行后续验证。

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
