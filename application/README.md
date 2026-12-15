# Natural Stone Studio — APP-01 独立应用原型（A1 + A2）

本目录是 Issue #62 的**独立应用层原型**，从 `main@260e1203e338d7c08b46dbf0266ff9d30426854b` 切出，遵守 `architecture/G1/WORKBUDDY-APP-HANDOFF.md` 的路径隔离要求。它不是正式产品发布，不包含 Codex G2/G3 核心算法，也不产出真实铺装效果或生产验收结果。

## 已实现（真实可运行）

| 模块 | 功能 | 状态 |
|---|---|---|
| A1 | Windows 桌面壳、左侧工作流导航、项目新建/打开/保存/另存为 | PASS（原型） |
| A1 | `.nssproj` ZIP 项目包：manifest、原始资产 SHA、版本日志、QA/交付目录、原子保存与旧版备份 | PASS（原型） |
| A1 | 自动保存恢复点、异常恢复提示、版本回退、命令化撤销/重做 | PASS（原型） |
| A2 | DXF 导入：单位显式确认（INSUNITS 缺失必须人工选择）、闭合轮廓/孔洞/树池柱体障碍识别、多区域 | PASS（原型，DXF） |
| A2 | 原始 CAD 字节只读与 SHA-256 锁定，归一化边界为派生物，可从原图重建 | PASS（原型） |
| A2 | A/B/C/D/E 精确原图哈希校验导入、用户自有图片导入、版本/标签/归档、每区域绑定一张主意向图 | PASS（原型） |
| A2 | 厂家荒料规格 CRUD（L/W/H、可用尺寸、厚度、锯缝、余量、数量、切割方向、旋转/镜像）、缺参提示 | PASS（原型） |
| A2 | 基础参数：厚度、最大面积、接缝默认 0mm、级配模式 `style_priority`（默认，仅报告比例） | PASS（原型） |
| A3–A6 | 生成、三道 QA、编辑、编号大样、统计导出、真引擎联调与安装包 | NOT VERIFIED / 未实现（界面占位页明确标记） |

Engine Port v1.0 仅实现信封、RFC 8785 请求摘要绑定和 **MOCK-APP-01-NONPRODUCTION** 适配器；其 `generate` 明确返回 `ENGINE_NOT_AVAILABLE_MOCK`，三道门全部 `NOT VERIFIED`。不得把 Mock 输出当作真实铺装或施工交付。

## 环境与启动

需要 Python 3.10+（验证环境 3.13.14）。依赖见 `requirements.txt`：PySide6-Essentials、ezdxf、Pillow、rfc8785。

```bat
REM 仓库根目录
cd application
python -m pip install -r requirements.txt
python -m nss_app
```

Windows 双击启动：`application\run_app.bat`。若本机已有 `.venv-nss-app`（仓库同级目录），启动脚本优先使用它，避免占用 C 盘。

## 可复现操作

1. 打开软件 →「文件 / 新建项目」输入名称并选择源单位 →「保存」到 `.nssproj`。
2. 「导入」→ 选择 `tests/application/fixtures/sample_two_regions.dxf`：识别 2 个区域、1 个孔洞、1 个树池障碍；单位未知时会弹出确认框。
3. 「02 意向图库」选中 A →「将选中原图加入项目」→ 选择区域 →「设为该区域主意向图」。
4. 「03 荒料与加工」新增一个厂家规格（无通用默认值，留空即未填写）→「选择区域荒料…」绑定 → 修改基础参数（接缝默认 0mm）。
5. 「00 项目总览」查看版本日志并测试回退；Ctrl+Z / Ctrl+Y 测试撤销重做；重新打开项目验证资产与修订号。
6. A3–A6 页面仅显示 NOT VERIFIED 占位，不提供伪生成结果。

## 自测与证据

在仓库根目录执行：

```bat
py -3 -m venv ..\.venv-nss-app
..\.venv-nss-app\Scripts\python.exe -m pip install -r application\requirements.txt
..\.venv-nss-app\Scripts\python.exe -m unittest discover -s tests/application -t . -v
..\.venv-nss-app\Scripts\python.exe -m nss_app --smoke development/records/APP-01/screenshots
..\.venv-nss-app\Scripts\python.exe development/records/APP-01/selfcheck.py
```

真实运行截图、项目包、报告与四维自检数据保存在 `development/records/APP-01/`。界面预览由同一运行实例抓取，不修图、不补线。

## 硬门声明

原图只用仓库登记的用户 ABCDE 或用户导入的原图；一次生成只绑定一张；默认接缝 0mm；原始 CAD 外边界不得擅自修改；几何、加工、施工硬门未在应用层降低。核心算法、风格学习、共享缝拓扑和 G1 冻结接口均未改动。正式验收状态见 `development/records/APP-01/A1-A2-RUN.md`。
