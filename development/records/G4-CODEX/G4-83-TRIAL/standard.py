import sys,os,ctypes,tempfile,traceback
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QStandardPaths
from nss_app.ui.workbench import Workbench
from nss_app.ui.main_window import install_chinese_font
log=Path(sys.argv[1])
def note(*args):
    with log.open("a",encoding="utf8") as stream:
        print(*args,file=stream)
try:
    admin=ctypes.windll.shell32.IsUserAnAdmin()
    note("admin",admin,sys.flags.isolated)
    assert not admin and sys.flags.isolated
    app=QApplication([])
    install_chinese_font(app)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        bad=root/"blocked"
        bad.write_text("unavailable")
        paths={QStandardPaths.DocumentsLocation:str(bad),QStandardPaths.GenericDataLocation:str(root)}
        original=QStandardPaths.writableLocation
        with patch.object(QStandardPaths,"writableLocation",side_effect=lambda k:paths.get(k,original(k))):
            w=Workbench()
        assert w.root==root/"Natural Stone Studio"/"Projects"
        from PySide6.QtCore import Qt
        w.setAttribute(Qt.WA_DontShowOnScreen)
        w.show()
        app.processEvents()
        w.import_path(Path(sys.executable).parents[1]/"repo/application/fixtures/two_small_regions.dxf")
        assert len(w.boundaries)==2 and w.persist(),w.status.text()
        saved=w.path
        assert saved.is_relative_to(w.root)
        w.new()
        assert w.open_path(saved) and len(w.boundaries)==2
        w.close()
        note("Windows desktop, unavailable documents, fallback save and reopen PASS")
except BaseException:
    note(traceback.format_exc())
    raise
