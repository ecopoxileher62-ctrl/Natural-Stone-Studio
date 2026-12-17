"""Real-machine self test of the Windows trial package.

Runs the eight functions the trial package must support, against the real
frozen generation engine, and writes a verifiable report:

    1. create a project
    2. import a real CAD boundary
    3. bind a registered intent image
    4. enter the stock and process parameters by hand
    5. run the real generation engine
    6. read the actual paving result
    7. export a real DXF and reopen the project
    8. report the real engine progress and any seam rule deviation

Nothing here is simulated: the generation call is the same call the user
button makes.

Usage:
    python verify_trial_package.py <output_dir>
"""
from __future__ import annotations

from pathlib import Path
import json
import os
import sys
import time

HERE = Path(__file__).resolve().parent
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

sys.path.insert(0, str(HERE))

# The console code page on a Chinese Windows installation is GBK; the report
# prints Chinese and unit symbols.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError, OSError):
        pass

from PySide6.QtWidgets import QApplication  # noqa: E402

from nss_app.ui.main_window import MainWindow, install_chinese_font  # noqa: E402
from nss_app.services import project_store  # noqa: E402


def main() -> int:
    output = Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "trial-selftest")
    output.mkdir(parents=True, exist_ok=True)
    fixture = HERE / "fixtures" / (sys.argv[2] if len(sys.argv) > 2 else "single_region_with_hole.dxf")

    steps = []
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle("Fusion")
    install_chinese_font(app)
    window = MainWindow()
    window.show()

    def record(name, ok, detail):
        steps.append({"step": name, "ok": bool(ok), "detail": detail})
        print("%-34s %s  %s" % (name, "PASS" if ok else "FAIL", detail), flush=True)
        return ok

    try:
        window.create_project("Windows 实机试用自测", "mm")
        record("1 新建项目", window.project is not None,
               f"project_id={window.project.project_id if window.project else None}")

        imported = window.cad._parse_and_import_for_smoke(fixture, "mm")
        regions = len(window.project.regions) if window.project else 0
        record("2 导入真实 CAD 边界", imported and regions > 0,
               f"区域数={regions}，源文件={fixture.name}")

        window.style._add_builtin_for_smoke("B")
        window.stock._add_stock_for_smoke({
            "vendor": "实机试用自检（非厂家样例）", "code": "TRIAL-B",
            "raw_l_mm": 1200.0, "raw_w_mm": 600.0, "raw_h_mm": 40.0,
            "usable_l_mm": 1180.0, "usable_w_mm": 580.0, "usable_h_mm": 35.0,
            "finished_thickness_mm": 30.0, "kerf_mm": 3.0, "allowance_mm": 10.0,
            "quantity": 100,
        })
        window._assign_smoke()
        record("3 绑定已登记意向图",
               bool(window.project.style_entries),
               f"意向图条目={len(window.project.style_entries)}")
        record("4 用户自行录入荒料与加工参数",
               bool(window.project.stock_specs),
               f"荒料规格={len(window.project.stock_specs)}")

        window.nav.setCurrentRow(4)
        started = window.generation.start_generation(output, seed=44)
        deadline = time.monotonic() + 600
        while window.generation.busy() and time.monotonic() < deadline:
            app.processEvents()
            time.sleep(0.02)
        app.processEvents()
        result = window.generation.result
        if not result:
            record("5 调用真实生成引擎", False,
                   f"失败：{window.generation.generation_error}")
            return 1
        manifest = result["manifest"]
        record("5 调用真实生成引擎", True,
               f"面数={manifest['faces']}，缝数={manifest['seams']}，"
               f"面积={manifest['area_mm2']/1e6:.3f} m²，"
               f"引擎调用次数={manifest.get('generator_invocation_count')}")

        geometry = result["paths"]
        record("6 查看实际铺装效果", len(geometry) > 0,
               f"实际 CAD 折线数={len(geometry)}")

        exported = output / "trial-export.dxf"
        import shutil
        shutil.copy2(result["cad"], exported)
        import ezdxf
        document = ezdxf.readfile(exported)
        layers = {}
        for entity in document.modelspace():
            layers[entity.dxf.layer] = layers.get(entity.dxf.layer, 0) + 1
        record("7 导出真实 DXF 图纸",
               document.units == 4 and bool(layers),
               f"单位={document.units}，图层={layers}，"
               f"字节={exported.stat().st_size}")

        project_file = output / "trial-project.nssproj"
        project_store.save_project(window.project, project_file, dict(window.assets))
        reopened, reopened_assets, _notes = project_store.open_project(project_file)
        record("8 保存并重新打开项目",
               reopened is not None and len(reopened.regions) == regions,
               f"重新打开后区域数={len(reopened.regions) if reopened else 0}，"
               f"资产数={len(reopened_assets)}")

        progress = result.get("progress") or []
        deviations = result.get("seam_deviations") or []
        report = {
            "package": str(HERE.parent),
            "status": "PASS" if all(item["ok"] for item in steps) else "FAIL",
            "steps": steps,
            "engine": window.engine.state_label(),
            "engine_progress": progress,
            "shared_seam_deviations": deviations,
            "production_released": manifest.get("production_released"),
            "qa": "design/fabrication/delivery = NOT VERIFIED",
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }
        (output / "trial-selftest-report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for index, name in enumerate(("overview", "cad", "style", "stock", "generation")):
            window.nav.setCurrentRow(index)
            app.processEvents()
            window.grab().save(str(output / ("screen_%d_%s.png" % (index, name))))
        print("\nOVERALL: %s" % report["status"])
        return 0 if report["status"] == "PASS" else 1
    finally:
        if window.generation.busy():
            window.generation.job.wait(20000)
            app.processEvents()
        window.close()


if __name__ == "__main__":
    raise SystemExit(main())
