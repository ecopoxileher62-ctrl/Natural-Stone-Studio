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
SKIP_SITE_DIRS = {"PySide6": ("qml",)}
SKIP_BASE = ("Lib/site-packages", "Scripts", "Doc", "NEWS.txt", "include", "share",
             "tcl/tcl8.6", "tcl/tk8.6", "tcl/tk8.6")

LAUNCHER_VBS = r'''Option Explicit
Dim shell, fso, here, command, checking, code
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
here = fso.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = here
checking = False
If WScript.Arguments.Count = 1 Then checking = (WScript.Arguments(0) = "--check")
command = "python\pythonw.exe -B -m trial_start"
If checking Then command = command & " --workbench-check"
On Error Resume Next
code = shell.Run(command, 0, True)
If Err.Number <> 0 Then code = 1
On Error GoTo 0
If code <> 0 And Not checking Then
    MsgBox "软件未正常运行。请先完整解压到新目录，再用「启动软件_带控制台.bat」重试。" & vbCrLf & "启动日志目录：" & shell.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Natural Stone Studio", 48, "Natural Stone Studio"
End If
WScript.Quit code
'''

LAUNCHER_BAT = r'''@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
"python\python.exe" -B -m trial_start %*
set "result=%errorlevel%"
popd
if not "%result%"=="0" (
    echo 请完整解压压缩包后重试。启动日志位于 "%LOCALAPPDATA%\Natural Stone Studio\startup.log"
    if not "%~1"=="--workbench-check" pause
)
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
            copied += _copy_tree(item, target / item.name,
                                 skip_dirs=SKIP_SITE_DIRS.get(item.name, ()))
        else:
            shutil.copy2(item, target / item.name)
            copied += 1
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
        "sys.path.insert(0, %r)\n"
        "sys.path.insert(0, %r)\n"
        "import regions\n"
        "import curve_trial\n"
        "from fit import source\n"
        "for key in ('A','B','C','D','E'):\n"
        "    source(key)\n"
        "print('FROZEN_LOCK_OK')\n"
        % (str(repo / "development" / "records" / "G0-FIVE-JUNCTIONS"),
           str(repo / "development" / "records" / "G0-LIVE-REGION"))
    )
    completed = subprocess.run([str(python), "-B", "-c", script], cwd=str(repo),
                               capture_output=True, text=True, timeout=600)
    if completed.returncode == 0:
        subprocess.run([str(python), "-B", "-m", "nss_app", "--workbench-check"],
                       cwd=package, check=True, timeout=90)
        subprocess.run(["cscript.exe", "//nologo", str(package / "启动软件.vbs"), "--check"],
                       cwd=package, check=True, timeout=90)
    passed = completed.returncode == 0 and "FROZEN_LOCK_OK" in completed.stdout
    return {
        "passed": passed,
        "check": "the package's own interpreter imports the frozen engine and the "
                 "five registered original images under the A-1.0 lock",
        "workbench_and_vbs": passed,
        "returncode": completed.returncode,
        "stdout_tail": completed.stdout[-800:],
        "stderr_tail": completed.stderr[-2000:],
    }


def build(output: Path, base_python: Path, venv: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    package = output / "Natural-Stone-Studio"
    if package.exists():
        raise FileExistsError(f"目标已存在，请选择新的输出目录以保留旧版本：{package}")
    if not (base_python / "python312.dll").is_file():
        raise ValueError("需要 Windows Python 3.12，请检查 --base-python")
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
    (package / "启动软件.vbs").write_text(LAUNCHER_VBS, encoding="utf-16")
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


USAGE = """Natural Stone Studio v0.3.10-trial  ·  Windows x64 二维设计试用版
完整解压到本机短路径，例如 D:\\NSS310。请勿在压缩包内启动或覆盖旧版。
无需安装 Python 或管理员权限。双击「启动软件.vbs」，若系统禁用脚本可用「启动软件_带控制台.bat」。
启动异常请检查 %LOCALAPPDATA%\\Natural Stone Studio\\startup.log。重新解压到新目录，打开「最近与恢复」找回已保存项目。
多选石板后按区编辑，可保留步骤、退回、重做。异常退出后从「最近与恢复」打开编辑恢复副本。
整图方案中可逐区指定历史来源，锁定冲突将阻止组合。
拖入毫米 DXF，或导入 repo/application/fixtures/two_small_regions.dxf。
样例选 A，保留默认尺寸，密拼 0 mm，点击生成铺装。项目实际尺寸请按工程输入。
Ctrl 拖框选择区域，在区域管理中选择参数来源及要复制的项目。整图方案可保存、对比和组合版本。注意组合前先保存项目。
编辑石板时 Shift 点选，Ctrl 框选追加，点击多选锁定、解锁或仅重排已选石板。局部重排预览左侧为原图，右侧为新图，确认后才保存。锁定后可保留锁定板重排，失败时保留原版。
左键平移，滚轮缩放。版本下拉框切换历史。P 青绿、M 沙色、S 棕色，w 标记围边。
保存 Ctrl+S，另存为 Ctrl+Shift+S。最近与恢复可打开自动保存的项目或独立恢复副本。
区域管理中可保存勾选组、排除锁定区。批量生成中断后可继续上次生成，未完成的单区从头计算。新任务会替换同版本的中断记录。
换电脑请创建迁移副本，把 .nssproj 文件复制到装有相同版本软件的电脑再打开。
混合图纸可按图层导入，勾选完整边界及孔洞。检查无误再导入。
导出铺装平面图 DXF 使用所选版本和全部区域，显示开关仅影响预览。
导出支持曲线边界（圆弧、凸度多段线、圆、样条）与孔洞，边界按原图几何输出。
存在未解析共享缝时导出会先提示，输出仅供二维试用，不作施工依据。
旧项目保留历史布局。修改参数后需生成才能更新主版。
点击区域单独生成，保留主版其他区域，补齐后可导出。
自定义图支持白底深色闭合线稿，提取面积及曲线统计，所选字母用于标定。风格保持调整面积目标贴合程度。尺度、面积比例、分布和密拼、等宽缝、不等宽缝可分区设置。
选全部区域保存分区方案，回到原图加载。单区方案可跨图使用。
选择对比版本可并排查看，导出仅使用主版。套用主版参数后再生成会使用新种子。
右键点石板可锁定、解锁、调整大小、局部换形或调整最近共享弧线。金色轮廓表示锁定。
勾选编辑石板后可在板内靠近共享弧线拖动，放大后更方便。调整量为弧线中部的偏移毫米数。
锁定板所在区域不能整区重排或只调缝，请先解锁。其他区域可以独立生成。
只调缝保留共享线和编号，更新净板。图库支持重命名、移除和恢复自定义线稿。
DWG 需本机另有 ODA File Converter，未在本版验证，建议直接使用 DXF。
复杂边界、大场地可能失败。二维尺寸检查不代表三维加工、排样、正式施工放行。
"""
def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--base-python", type=Path,
                        default=Path(sys.base_prefix))
    parser.add_argument("--venv", type=Path,
                        default=REPO.parent / ".venv-nss-app")
    args = parser.parse_args()
    result = build(args.output.resolve(), args.base_python.resolve(), args.venv.resolve())
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
