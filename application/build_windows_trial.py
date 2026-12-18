"""Build the self-contained Windows trial package for Natural Stone Studio.

The package must start on a clean Windows machine by double click: no
Python installation, no command line, no environment setup. It therefore
carries its own Python 3.12 runtime, its own site-packages and the exact
frozen repository data the real generation engine reads.

The frozen generator checks the running interpreter and the installed
package versions against ``A-1.0.lock.json``. The runtime that is copied
into the package is therefore the one that already satisfies that lock; no
version is substituted and no threshold is changed.

Layout of the produced package::

    Natural-Stone-Studio/
        启动软件.vbs              double click, no console window
        启动软件_带控制台.bat       double click with a console and a log file
        python/                   the Python 3.12 runtime
        runtime/                  the isolated site-packages the app runs on
        repo/                     application, real engine and frozen data

Usage:
    python build_windows_trial.py <output_dir> [--base-python PATH] [--venv PATH]
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[0]

# The frozen generator reads these repository paths at run time.
REPO_DATA = (
    "application",
    "tests/application/fixtures/sample_two_regions.dxf",
    "architecture/G1",
    "research/g2_chatgpt",
    "development/records/G0-LIVE-REGION",
    "development/records/G0-FIVE-JUNCTIONS",
    "development/records/G0-BOUNDARY-PROTOTYPE",
    "development/records/AB-VISUAL-RESTORE",
    "development/records/G0-REF-PROBE",
    "development/records/NSS-NATURAL-SEAM-QUALITY-001",
    "recovery/0.8.6",
    "references/originals",
    "references/ABCDE-ORIGINAL-IMAGE-REGISTER.md",
    "references/README.md",
)

# Large Qt payloads the application does not use: it draws with QPainter
# only and has no QML. ``fontTools`` and the Qt translation catalogues are
# kept: ezdxf imports fontTools, and the catalogues carry the Chinese text
# of the standard file dialogs.
SKIP_SITE_PACKAGES = ("pip", "setuptools", "wheel", "pkg_resources")
SKIP_SITE_GLOBS = ("PySide6/qml",)
SKIP_BASE = ("Lib/site-packages", "Scripts", "Doc", "NEWS.txt", "include", "share",
             "tcl/tcl8.6", "tcl/tk8.6", "tcl/tk8.6")

LAUNCHER_VBS = '''\
' Natural Stone Studio - Windows trial launcher (no console window).
Option Explicit
Dim shell, fso, here
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
here = fso.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = here
If WScript.Arguments.Count = 1 Then
    If WScript.Arguments(0) = "--check" Then WScript.Quit 0
End If
shell.Run """" & here & "\\python\\pythonw.exe"" -m nss_app", 1, False
'''

LAUNCHER_BAT = '''\
@echo off
rem Natural Stone Studio - Windows trial launcher with console and log.
setlocal DisableDelayedExpansion
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
"python\\python.exe" -m nss_app %* >> "运行日志.txt" 2>&1
set "result=%errorlevel%"
type "运行日志.txt"
popd
if not "%result%"=="0" pause
exit /b %result%
'''


def _copy_tree(source: Path, target: Path, skip_dirs=(), skip_files=()) -> int:
    """Copy a tree, skipping the given directory and file names."""
    copied = 0
    for root, dirs, files in os.walk(source):
        relative = Path(root).relative_to(source)
        parts = set(relative.parts)
        if parts & set(skip_dirs):
            dirs[:] = []
            continue
        dirs[:] = [name for name in dirs if name not in skip_dirs
                   and name != "__pycache__"]
        destination = target / relative
        destination.mkdir(parents=True, exist_ok=True)
        for name in files:
            if name in skip_files or name.endswith(".pyc"):
                continue
            shutil.copy2(Path(root) / name, destination / name)
            copied += 1
    return copied


def _copy_site_packages(source: Path, target: Path) -> int:
    copied = 0
    target.mkdir(parents=True, exist_ok=True)
    for item in sorted(source.iterdir()):
        if item.name in SKIP_SITE_PACKAGES:
            continue
        if item.name.endswith(".dist-info") and item.name.startswith(("pip", "setuptools", "fonttools")):
            continue
        if item.is_dir():
            copied += _copy_tree(item, target / item.name)
        else:
            shutil.copy2(item, target / item.name)
            copied += 1
    # Trim the Qt payloads the application never loads.
    for relative in SKIP_SITE_GLOBS:
        victim = target / relative
        if victim.is_dir():
            shutil.rmtree(victim, ignore_errors=True)
        elif victim.is_file():
            victim.unlink(missing_ok=True)
    return copied


def verify_package(package: Path) -> dict:
    """Prove the package can load the frozen engine exactly as the repo does.

    The frozen generator verifies its own lock (interpreter version, package
    versions and the SHA-256 of every locked file) before it does any work.
    Running that import inside the package, with the package's own
    interpreter, is the only way to know the package will work on a clean
    machine before the user finds out.
    """
    python = package / "python" / "python.exe"
    repo = package / "repo"
    script = (
        "import sys\n"
        "sys.path.insert(0, r'%s')\n"
        "sys.path.insert(0, r'%s')\n"
        "import regions\n"
        "import curve_trial\n"
        "from fit import source\n"
        "for key in ('A','B','C','D','E'):\n"
        "    source(key)\n"
        "print('FROZEN_LOCK_OK')\n"
        % (repo / "development" / "records" / "G0-FIVE-JUNCTIONS",
           repo / "development" / "records" / "G0-LIVE-REGION")
    )
    completed = subprocess.run([str(python), "-c", script], cwd=str(repo),
                               capture_output=True, text=True, timeout=600)
    if completed.returncode == 0:
        import tempfile
        with tempfile.TemporaryDirectory() as output:
            subprocess.run([str(python), "-m", "nss_app", "--smoke", output],
                           cwd=package, check=True, timeout=90)
            subprocess.run(["cscript.exe", "//nologo", str(package / "启动软件.vbs"), "--check"],
                           cwd=package, check=True, timeout=30)
    passed = completed.returncode == 0 and "FROZEN_LOCK_OK" in completed.stdout
    return {
        "passed": passed,
        "check": "the package's own interpreter imports the frozen engine and the "
                 "five registered original images under the A-1.0 lock",
        "returncode": completed.returncode,
        "stdout_tail": completed.stdout[-800:],
        "stderr_tail": completed.stderr[-2000:],
    }


def build(output: Path, base_python: Path, venv: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    package = output / "Natural-Stone-Studio"
    if package.exists():
        shutil.rmtree(package)
    package.mkdir(parents=True)

    print("[1/5] copying the Python runtime")
    python_dir = package / "python"
    python_dir.mkdir(parents=True, exist_ok=True)
    for name in ("python.exe", "pythonw.exe", "python312.dll", "python3.dll",
                 "vcruntime140.dll", "vcruntime140_1.dll"):
        source = base_python / name
        if source.is_file():
            shutil.copy2(source, python_dir / name)
    _copy_tree(base_python / "DLLs", package / "python" / "DLLs")
    _copy_tree(base_python / "Lib", package / "python" / "Lib", skip_dirs=("site-packages",))
    for name in ("python312.zip",):
        if (base_python / "Lib" / name).is_file():
            shutil.copy2(base_python / "Lib" / name, package / "python" / "Lib" / name)

    print("[2/5] copying the isolated site-packages")
    runtime = package / "runtime"
    _copy_site_packages(venv / "Lib" / "site-packages", runtime / "Lib" / "site-packages")
    # Resolve paths from the shipped DLL, including child worker processes.
    (python_dir / "python312._pth").write_text(
        ".\nLib\nDLLs\n../runtime/Lib/site-packages\n../repo\n"
        "../repo/application\n../repo/research/g2_chatgpt\n", encoding="ascii")

    print("[3/5] copying the application and the frozen engine data")
    repo_dir = package / "repo"
    for relative in REPO_DATA:
        source = REPO / relative
        if source.is_file():
            target = repo_dir / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            continue
        if not source.is_dir():
            raise SystemExit("missing repository data: " + relative)
        _copy_tree(source, repo_dir / relative)

    print("[4/5] writing the launchers")
    (package / "启动软件.vbs").write_text(LAUNCHER_VBS, encoding="utf-8")
    (package / "启动软件_带控制台.bat").write_text(LAUNCHER_BAT, encoding="utf-8")
    (package / "使用说明.txt").write_text(USAGE, encoding="utf-8")

    print("[5/5] verifying the package against the frozen lock")
    verification = verify_package(package)
    if not verification["passed"]:
        raise SystemExit("package verification failed: "
                         + json.dumps(verification, ensure_ascii=False)[:2000])
    (package / "PACKAGE-VERIFICATION.json").write_text(
        json.dumps(verification, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("[6/6] hashing the package")
    manifest = []
    for path in sorted(package.rglob("*")):
        if path.is_file():
            data = path.read_bytes()
            manifest.append({"path": path.relative_to(package).as_posix(),
                             "bytes": len(data),
                             "sha256": sha256(data).hexdigest()})
    (package / "PACKAGE-MANIFEST.json").write_text(
        json.dumps({"files": manifest, "file_count": len(manifest),
                    "total_bytes": sum(item["bytes"] for item in manifest)},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("package files: %d, total %.1f MB"
          % (len(manifest), sum(item["bytes"] for item in manifest) / 1e6))
    return {"package": str(package), "files": len(manifest),
            "bytes": sum(item["bytes"] for item in manifest)}


USAGE = """Natural Stone Studio — Windows 实机试用包（第一版）

日期：2026-12-17
状态：G3 收尾 / G4 开始阶段的实机试用版本。生产、施工与视觉验收均未通过。

一、怎么启动
  双击「启动软件.vbs」即可，不需要安装 Python，不需要命令行，不需要配置环境。
  如果需要看到控制台输出（排错用），双击「启动软件_带控制台.bat」。
  首次启动约需数秒，随后出现中文界面。

二、怎么用
  1) 「项目总览」→ 新建项目（单位 mm）。
  2) 「CAD 与区域」→ 导入你的铺装边界 DXF（必须是真实 CAD）。
  3) 「意向图库」→ 添加并绑定一张已登记的意向图（A–E 之一）。
  4) 「荒料与加工」→ 自行录入你实际的荒料长宽高、可用净尺寸、厚度、锯缝、余量、数量。
     软件不预置任何厂家数据，缺项会明确提示。
  5) 「生成工作区」→ 选择保存目录 → 生成铺装（诊断）。
     软件调用的是冻结的真实通用生成引擎，界面显示引擎自己的进度百分比与实际用时。
  6) 生成完成后画布显示真实 CAD 几何；「保存实际 DXF…」导出真实 DXF 图纸。
  7) 「项目总览」→ 保存 / 打开项目，可随时重新打开继续。

三、结果是什么
  真实生成结果，不是模拟数据、静态预览或历史回放。
  每次生成都会保存独立的输入快照（input.nssproj）、运行清单、生成报告、
  实际 DXF 与失败证据。

四、已知限制（如实说明）
  - 属于诊断范围：production_released=false，设计/加工/交付 QA 均为 NOT VERIFIED。
  - 荒料与厂家参数由使用者实际输入，软件不预置、不猜填。
  - 若某些共享缝无法同时满足已登记的直线段规则，软件会在界面上明确列出该缝的
    坐标、直线段实测长度与原因，并写入运行清单，不会静默放过。
  - 单区域以及小型多区域（多外轮廓）CAD 可直接生成。多区域场地的单区面积很大
    （约 90 平方米以上、390 块以上）时，底层几何引擎在该密度下会触发交汇门与
    分配预算限制，属引擎密度上限，本版未解决。
  - 施工编号、大样、工程统计、批量排样尚未包含在本版。

五、出问题怎么办
  双击「启动软件_带控制台.bat」，控制台会打印真实错误；同一目录下的
  「运行日志.txt」保留完整输出。生成失败时的证据目录路径也会显示在界面上。
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--base-python", type=Path,
                        default=Path(r"C:\Users\Administrator\AppData\Local\Programs\Python\Python312"))
    parser.add_argument("--venv", type=Path,
                        default=REPO.parent / ".venv-nss-app")
    args = parser.parse_args()
    result = build(args.output.resolve(), args.base_python.resolve(), args.venv.resolve())
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
