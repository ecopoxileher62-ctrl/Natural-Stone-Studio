"""Transfer through a clean directory to a second Qt process, no adjacent CAD/assets."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from hashlib import sha256
import json,sys,subprocess,shutil
from PySide6.QtWidgets import QApplication,QFileDialog,QMessageBox
from nss_app.ui.workbench import Workbench
from nss_app.ui.main_window import install_chinese_font
from nss_app.services import planar,project_store
root=Path(__file__).resolve().parent
inputs=root.parent/"G4-54-CONTOURS"
app=QApplication([])
app.setStyle("Fusion")
install_chinese_font(app)
w=Workbench()
w.resize(1366,720)
w.show()
def fingerprint():
    ws=w.project.workspace
    return dict(assets={k:sha256(w.assets[k]).hexdigest() for k in w.project.source_assets},
                workspace=sha256(json.dumps(ws,sort_keys=True).encode()).hexdigest(),
                regions=len(w.boundaries),versions=len(ws["versions"]),presets=len(ws.get("presets",{})))
def compare(data):
    assert fingerprint()==data
    for i in range(1,w.history.count()):
        w.history.setCurrentIndex(i)
        assert w.layouts
with TemporaryDirectory() as tmp:
    w.root=Path(tmp)/"新用户"
    if len(sys.argv)>1:
        file=Path(sys.argv[1])
        assert list(file.parent.iterdir())==[file]
        assert w.open_path(file),w.status.text()
        compare(json.loads(sys.argv[2]))
        print("reopened",file.name,w.history.count()-1,"versions",len(w.boundaries),"regions")
        if w.layouts:
            result=planar.export_plan(w.raw,w.layouts,root/(file.stem+".dxf"))
            assert all(r["closure_error_mm2"]<=1e-5 for r in result["regions"])
            print("readback",result["faces"],result["seams"],result["deviations"])
        if file.stem=="图层":
            assert len(w.boundaries)==2 and w.project.workspace["cad_layers"]
        if file.stem=="图块":
            assert w.pending_count()==1
            with patch.object(QMessageBox,"question",return_value=QMessageBox.No) as prompt:
                w.export_file()
                assert "尚未生成" in prompt.call_args.args[2]
            app.processEvents()
            w.fit_views()
            w.grab().save(str(root/"desktop.png"))
        if file.stem=="多版":
            assert w.library.count()==2
            w.history.setCurrentIndex(1)
            w.rollback.click()
            assert w.history.count()==6
        w.close()
    else:
        report={}
        for label,relative in [("图层","G4-54-CONTOURS/layers.nssproj"),("图块","G4-55-RECOVERY/restored.nssproj"),("多版","G4-53-NB/ningbo.nssproj")]:
            folder=Path(tmp)/"来源"
            folder.mkdir(exist_ok=True)
            source=folder/(label+".nssproj")
            shutil.copy2(root.parent/relative,source)
            assert w.open_path(source),w.status.text()
            expected=fingerprint()
            prior=source.read_bytes()
            dest=root/(label+".nssproj")
            with patch.object(QFileDialog,"getSaveFileName",return_value=(str(dest),"")):
                w.transfer_copy()
            print(w.status.text(),flush=True)
            assert dest.exists() and w.path==source and prior==source.read_bytes()
            report[label]=dict(expected,sha256=sha256(dest.read_bytes()).hexdigest(),size=dest.stat().st_size)
            target=Path(tmp)/("电脑 B "+label)/dest.name
            target.parent.mkdir()
            shutil.copyfile(dest,target)
            source.rename(source.with_suffix(".offline"))
            subprocess.run([sys.executable,str(Path(__file__).resolve()),str(target),json.dumps(expected)],check=True)
        (root/"checksums.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
        previous=w.project.project_id
        w.import_path(inputs/"gap.dxf")
        print(w.status.text())
        assert w.project.project_id==previous
        w.import_path(inputs/"selfcross.dxf")
        print(w.status.text())
        assert w.project.project_id==previous
        w.import_path(inputs/"bulge.dxf")
        assert w.project.project_id!=previous and not w.layouts
        assert w.library.count()==2 and len(w.project.workspace["presets"])==3
        print("safe switch",w.status.text())
        w.close()
