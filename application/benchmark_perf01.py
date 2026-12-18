"""Click-to-render benchmark using the real desktop and packaged interpreter."""
import time
start = time.perf_counter()
import hashlib, json, os, platform, sys
from pathlib import Path
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtWidgets import QApplication
from nss_app.ui.workbench import Workbench
from nss_app.services import planar
import numpy, shapely, scipy, ezdxf, PySide6

output, source = map(lambda s: Path(s).resolve(), sys.argv[1:3])
output.mkdir(parents=True)
app = QApplication([])
w = Workbench()
w.resize(1280, 680)
w.show()
app.processEvents()
w.path = output / "perf.nssproj"
t = time.perf_counter()
w.import_path(source)
assert w.boundaries, w.status.text()
if len(sys.argv) not in (3,5):
    raise ValueError("Expected output directory, CAD file and optional length width")
size = (1200,600) if len(sys.argv) == 3 else tuple(map(float,sys.argv[3:5]))
w.sizes[0].setValue(size[0])
w.sizes[1].setValue(size[1])
style = os.environ.get("NSS_BENCH_STYLE","A")
w.cards[style].click()
if os.environ.get("NSS_BENCH_LAYOUT") == "legacy":
    w.distribution.setCurrentIndex(1)
if "NSS_BENCH_SEED" in os.environ:
    w.project.workspace["next_seed"] = int(os.environ["NSS_BENCH_SEED"])
app.processEvents()
clicked = time.perf_counter()
w.generate.click()
while w.busy():
    app.processEvents()
    time.sleep(.01)
app.processEvents()
w.repaint()
app.processEvents()
end = time.perf_counter()
data = dict(python=sys.version, platform=platform.platform(), cpu=platform.processor(),
            packages={m.__name__:m.__version__ for m in (numpy, shapely, scipy, ezdxf, PySide6)},
            input_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
            startup=t-start, setup=clicked-t, click_to_render=end-clicked,
            status=w.status.text(), summary=w.result.text(), success=bool(w.layouts))
w.grab().save(str(output / "workspace.png"))
try:
    if w.layouts:
        w.persist()
        t = time.perf_counter()
        data["export"] = planar.export_plan(w.raw, w.layouts, output / "plan.dxf")
        data["export_seconds"] = time.perf_counter()-t
finally:
    (output/"result.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    print(data)
    w.close()
