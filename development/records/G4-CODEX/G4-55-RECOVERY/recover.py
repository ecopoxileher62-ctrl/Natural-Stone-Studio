"""Run with the test project directory isolated from the user's recent files."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QFileDialog
from nss_app.ui.workbench import Workbench,RecentProjects
from nss_app.ui.main_window import install_chinese_font
from nss_app.services import project_store
from hashlib import sha256
import json,shutil
root=Path(__file__).resolve().parent
app=QApplication([])
app.setStyle("Fusion")
install_chinese_font(app)
w=Workbench()
w.resize(1366,720)
w.show()
base=json.loads((root/"nested/1/layout.json").read_bytes())
with TemporaryDirectory() as folder:
    tmp=Path(folder)
    w.root=tmp/"recent"
    w.path=tmp/"drawing.nssproj"
    w.import_path(root/"nested.dxf")
    w.accept_layout([base])
    w.reuse_version()
    assert w.persist()
    initial=w.path
    name=w.project.name
    blocker=tmp/"blocked"
    blocker.write_text("io fault")
    with patch.object(QFileDialog,"getSaveFileName",return_value=(str(blocker/"invalid.nssproj"),"")):
        w.save_file()
    print("save-as failure",w.path==initial,w.project.name==name)
    assert w.path==initial and w.project.name==name
    with patch.object(QFileDialog,"getSaveFileName",return_value=(str(tmp/"copy"),"")):
        w.save_file()
    target=w.path
    assert target==tmp/"copy.nssproj" and w.project.name=="copy"
    w.cards["B"].click()
    assert w.persist()
    backup=Path(str(target)+".bak")
    assert backup.exists()
    saved=backup.read_bytes()
    staged=Path(str(target)+".writing.zip")
    shutil.copy2(target,staged)
    target.write_bytes(b"truncated")
    assert not w.open_path(target)
    assert w.layouts==[base]
    d=RecentProjects(w)
    d.show()
    app.processEvents()
    d.grab().save(str(root/"recent.png"))
    d.activate(d.entries.index((backup,True)))
    assert w.path!=target and w.path!=backup and w.layouts==[base]
    assert w.settings()["all"]["style"]=="A"
    assert backup.read_bytes()==saved and target.read_bytes()==b"truncated"
    print("backup restored A, drawing and damaged file unchanged")
    assert w.open_path(staged,True)
    assert w.settings()["all"]["style"]=="B" and w.layouts==[base]
    print("interrupted snapshot restored B with original A layout")
    assert w.persist(root/"restored.nssproj")
    w.new()
    assert w.open_path(root/"restored.nssproj")
    assert w.layouts==[base] and w.assets[w.project.workspace["cad"]]==(root/"nested.dxf").read_bytes()
    app.processEvents()
    w.fit_views()
    w.grab().save(str(root/"workspace.png"))
    print("project reopened",w.size(),len(w.layouts[0]["faces"]),sha256(w.assets[w.project.workspace["cad"]]).hexdigest())
    w.close()
