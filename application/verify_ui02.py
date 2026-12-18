"""Run the actual UI-02 workflow with the packaged interpreter."""
import json
import os
from pathlib import Path
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from nss_app.ui.main_window import install_chinese_font
from nss_app.ui.workbench import Workbench
from nss_app.services import planar, project_store


def main(output):
    app = QApplication([])
    install_chinese_font(app)
    window = Workbench()
    window.resize(1280, 680)
    window.show()
    app.processEvents()
    output.mkdir(exist_ok=True, parents=True)
    window.path = output / "UI02.nssproj"
    window.import_path(Path(__file__).parent / "fixtures/two_small_regions.dxf")
    assert len(window.boundaries) == 2, window.status.text()
    window.sizes[0].setValue(1170)
    window.sizes[1].setValue(570)
    window.cards["B"].click()
    window.restore(window.commands.undo)
    assert window.cards["A"].isChecked()
    window.restore(window.commands.redo)
    assert window.cards["B"].isChecked()
    window.cards["A"].click()
    app.processEvents()
    window.grab().save(str(output / "input.png"))
    if len(sys.argv) > 2:
        window.accept_layout([json.loads((Path(sys.argv[2]) / str(i) / "layout.json").read_bytes())
                              for i in (1, 2)])
    else:
        window.generate.click()
        while window.busy():
            app.processEvents()
            time.sleep(.05)
    app.processEvents()
    assert window.layouts, window.status.text()
    assert window.persist()
    project, assets, warnings = project_store.open_project(window.path)
    assert not warnings
    window.reset(project, assets, window.path)
    app.processEvents()
    assert window.export.isEnabled(), window.result.text()
    assert window.width() <= 1366 and window.height() <= 720
    window.grab().save(str(output / "workspace.png"))
    for control in window.layers:
        control.click()
    planar.export_plan(window.raw, window.layouts, output / "plan.dxf")
    print(window.size(), window.result.text(), "DXF readback PASS")
    window.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
