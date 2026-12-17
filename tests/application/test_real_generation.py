"""One opt-in actual desktop diagnostic; no seed scan or retry."""
import os
import time
import unittest
import json
from pathlib import Path

from ._bootstrap import REPO_ROOT
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from nss_app.ui.main_window import MainWindow
from nss_app.services.generation import engine_path


@unittest.skipUnless(os.getenv("NSS_G2_APP_REAL_ONE_SHOT") == "1",
                     "real generation is a bounded, explicit experiment")
class RealGenerationTests(unittest.TestCase):
    def test_project_to_actual_cad(self):
        engine_path()
        from test_g2_managed_generation_runtime import _source
        import ezdxf

        folder = Path(os.environ["NSS_G2_APP_OUTPUT_DIR"])
        folder.mkdir(parents=True, exist_ok=True)
        source = folder / "managed-hole.dxf"
        source.write_bytes(_source())
        app = QApplication.instance() or QApplication([])
        window = MainWindow()
        try:
            window.show()
            window.create_project("G2 desktop diagnostic", "mm")
            self.assertTrue(window.cad._parse_and_import_for_smoke(source, "mm"))
            self.assertEqual(len(window.project.regions), 1)
            window.style._add_builtin_for_smoke("B")
            window.stock._add_stock_for_smoke({
                "vendor": "diagnostic-only", "code": "G2-B",
                "raw_l_mm":1200, "raw_w_mm":600, "raw_h_mm":40,
                "usable_l_mm":1180, "usable_w_mm":580, "usable_h_mm":35,
                "finished_thickness_mm":30, "kerf_mm":3, "allowance_mm":10, "quantity":100,
            })
            window._assign_smoke()
            window.nav.setCurrentRow(4)
            self.assertTrue(window.generation.start_generation(folder, seed=44))
            deadline = time.monotonic() + 125
            while window.generation.busy() and time.monotonic() < deadline:
                app.processEvents()
                time.sleep(0.02)
            app.processEvents()
            self.assertTrue(window.grab().save(str(folder / "actual-workspace.png")))
            self.assertFalse(window.generation.busy(), "desktop worker did not terminate in bounded time")
            result = window.generation.result
            self.assertIsNotNone(result, window.generation.generation_error)
            m = result["manifest"]
            self.assertEqual(m["generator_invocation_count"], 1)
            self.assertGreater(m["faces"], 0)
            self.assertFalse(m["production_released"])
            self.assertTrue(Path(result["snapshot"]).is_file())
            doc = ezdxf.readfile(result["cad"])
            self.assertEqual(doc.units, 4)
            self.assertEqual(sum(e.dxf.layer == "OF-填充" for e in doc.modelspace()), m["seams"])
            self.assertTrue(window.generation.export_button.isEnabled())
        finally:
            # The worker's own bounded deadline runs in the subprocess adapter.
            # Avoid destroying a live Qt thread on failure.
            if window.generation.busy():
                window.generation.job.wait(15000)
                app.processEvents()
            window.close()
