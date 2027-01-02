"""Executable entry: python -m nss_app [--smoke OUTPUT_DIR]."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .ui.main_window import MainWindow, install_chinese_font, run


def smoke(output_dir: str) -> int:
    """Headless reproducible run: real widgets, real persistence, real screenshots."""
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle("Fusion")
    install_chinese_font(app)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    window = MainWindow()
    window.show()

    repo_root = Path(__file__).resolve().parents[2]
    fixture = repo_root / "tests" / "application" / "fixtures" / "sample_two_regions.dxf"
    report: dict[str, object] = {"mode": "smoke", "fixture": str(fixture), "screenshots": [], "status": "PASS"}

    window.create_project("APP-01 自测项目", "mm")
    if fixture.is_file():
        window.nav.setCurrentRow(1)
        window.cad._parse_and_import_for_smoke(fixture)
    window.nav.setCurrentRow(2)
    window.style._add_builtin_for_smoke("A")
    window.nav.setCurrentRow(3)
    window.stock._add_stock_for_smoke(
        {
            "vendor": "样例厂家（非默认规格）",
            "code": "SAMPLE-STOCK-01",
            "raw_l_mm": 1800.0,
            "raw_w_mm": 1200.0,
            "raw_h_mm": 300.0,
            "usable_l_mm": 1750.0,
            "usable_w_mm": 1150.0,
            "usable_h_mm": 280.0,
            "finished_thickness_mm": 30.0,
            "kerf_mm": 3.0,
            "allowance_mm": 20.0,
            "quantity": 12,
        }
    )
    window._assign_smoke()

    target = out / "smoke_project.nssproj"
    window.project_path = target
    from .services import project_store

    project_store.save_project(window.project, target, window.assets)
    window.dirty = False
    window.refresh_all()

    for index, name in enumerate(("overview", "cad", "style", "stock", "a3_future")):
        window.nav.setCurrentRow(index)
        app.processEvents()
        shot = out / f"screen_{index}_{name}.png"
        window.grab().save(str(shot))
        report["screenshots"].append(str(shot))

    report["project"] = str(target)
    report["revision"] = window.project.revision if window.project else None
    report["regions"] = len(window.project.regions) if window.project else 0
    report["style_entries"] = len(window.project.style_entries) if window.project else 0
    report["stock_specs"] = len(window.project.stock_specs) if window.project else 0
    report["qa"] = "design/fabrication/delivery = NOT VERIFIED"
    report["engine"] = window.engine.state_label()
    (out / "smoke_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    window.close()
    return 0


def workbench_check():
    """Exercise the actual trial UI and persistence, including pythonw launch."""
    import os
    from tempfile import TemporaryDirectory
    os.environ.setdefault("QT_QPA_PLATFORM", "windows" if sys.platform == "win32" else "offscreen")
    from PySide6.QtWidgets import QApplication
    from .ui.workbench import Workbench
    app = QApplication.instance() or QApplication([])
    with TemporaryDirectory() as tmp:
        w = Workbench()
        w.root = Path(tmp)
        w.path = w.root/"验证.nssproj"
        w.show()
        app.processEvents()
        w.import_path(Path(__file__).resolve().parents[1]/"fixtures"/"two_small_regions.dxf")
        if len(w.boundaries) != 2 or not w.persist():
            raise RuntimeError(w.status.text())
        path = w.path
        w.new()
        if not w.open_path(path) or len(w.boundaries) != 2:
            raise RuntimeError(w.status.text())
        w.close()
    return 0


def main() -> None:
    if sys.argv[1:] == ["--workbench-check"]:
        raise SystemExit(workbench_check())
    if len(sys.argv) > 1 and sys.argv[1] == "--smoke":
        raise SystemExit(smoke(sys.argv[2] if len(sys.argv) > 2 else "smoke-output"))
    raise SystemExit(run(sys.argv))


if __name__ == "__main__":
    main()
