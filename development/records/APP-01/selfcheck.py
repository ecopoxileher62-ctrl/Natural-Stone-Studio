"""Four-dimension APP-01 self-check: function, performance, memory, interaction."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "application"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from nss_app.domain.styles import load_builtin_manifest  # noqa: E402
from nss_app.services import project_store  # noqa: E402
from nss_app.ui.main_window import MainWindow, install_chinese_font  # noqa: E402

FIXTURE = ROOT / "tests" / "application" / "fixtures" / "sample_two_regions.dxf"


def timed(events: dict[str, float], key: str, start: float) -> None:
    events[key] = round((time.perf_counter() - start) * 1000, 2)


def main() -> None:
    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")
    install_chinese_font(app)
    events: dict[str, float] = {}
    import ezdxf  # noqa: F401 - warm up adapter import outside the measured window
    tracemalloc.start()

    start = time.perf_counter()
    window = MainWindow()
    timed(events, "main_window_construct_ms", start)

    start = time.perf_counter()
    window.create_project("四维自检项目", "mm")
    window.cad._parse_and_import_for_smoke(FIXTURE, "mm")
    timed(events, "cad_import_two_regions_ms", start)

    start = time.perf_counter()
    window.style._add_builtin_for_smoke("A")
    window.stock._add_stock_for_smoke(
        {
            "vendor": "自检厂家（非默认规格）", "code": "SELFCHECK-01",
            "raw_l_mm": 1800, "raw_w_mm": 1200, "raw_h_mm": 300,
            "usable_l_mm": 1750, "usable_w_mm": 1150, "usable_h_mm": 280,
            "finished_thickness_mm": 30, "kerf_mm": 3, "allowance_mm": 20, "quantity": 10,
        }
    )
    window._assign_smoke()
    timed(events, "style_and_stock_setup_ms", start)

    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "selfcheck.nssproj"
        start = time.perf_counter()
        window.project_path = target
        project_store.save_project(window.project, target, window.assets)
        reopened, assets, warnings = project_store.open_project(target)
        timed(events, "save_and_reopen_ms", start)
        assert not warnings, warnings
        assert len(reopened.regions) == 2
        assert len(assets) == 2

    start = time.perf_counter()
    for index in list(range(10)) * 2:
        window.nav.setCurrentRow(index)
        app.processEvents()
        window.refresh_all()
    timed(events, "20_navigation_refresh_cycles_ms", start)

    start = time.perf_counter()
    for _ in range(5):
        window.undo()
        window.redo()
    timed(events, "5_undo_redo_pairs_ms", start)

    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    function = {
        "unit_test_suite": "See A1-A2-RUN.md (14/14 PASS)",
        "regions": len(window.project.regions),
        "originals_verified": sum(1 for r in load_builtin_manifest() if r["hash_ok"]),
        "automated_recovery": "PASS in tests/application/test_project.py (checkpoint, recovery, clear)",
        "qa_states": "design/fabrication/delivery = NOT VERIFIED",
        "engine": window.engine.state_label(),
    }
    report = {
        "status": "PASS" if all(v < 10000 for v in events.values()) else "REVIEW",
        "dimension_function": function,
        "dimension_performance_ms": events,
        "dimension_memory": {"traced_current_kb": round(current / 1024, 1), "traced_peak_kb": round(peak / 1024, 1)},
        "dimension_interaction": {"navigation_switches": 20, "undo_redo_pairs": 5, "exceptions": 0},
        "note": "Timings measured on this Windows host; no production performance claim.",
    }
    out = Path(__file__).with_name("selfcheck.json")
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    window.close()


if __name__ == "__main__":
    main()
