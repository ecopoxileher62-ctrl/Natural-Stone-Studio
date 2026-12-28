from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QFileDialog
from PySide6.QtCore import Qt,QPointF
from nss_app.ui.workbench import Workbench,LayerPicker
from nss_app.ui.main_window import install_chinese_font
from nss_app.services import planar
import ezdxf,json
root=Path(__file__).resolve().parent
app=QApplication([])
app.setStyle("Fusion")
install_chinese_font(app)
w=Workbench()
w.resize(1366,720)
w.show()
w.path=root/"layers.nssproj"
doc=ezdxf.readfile(root/"island.dxf")
m=doc.modelspace()
for name in ("外轮廓","孔洞","辅助线","标注"):
    doc.layers.add(name)
for entity in m:
    entity.dxf.layer="孔洞" if entity.dxftype()=="CIRCLE" else "外轮廓"
m.add_line((-200,0),(9700,8300),dxfattribs={"layer":"辅助线"})
m.add_text("note",dxfattribs={"layer":"标注"})
path=root/"layers.dxf"
doc.saveas(path)
raw=path.read_bytes()
d=LayerPicker(w,raw)
for i in range(d.table.rowCount()):
    item=d.table.item(i,0)
    item.setCheckState(Qt.Checked)
d.check()
assert not d.confirm.isEnabled()
print("construction line rejected",d.note.text())
for i in range(d.table.rowCount()):
    item=d.table.item(i,0)
    if item.text() not in ("外轮廓","孔洞"):
        item.setCheckState(Qt.Unchecked)
d.check()
print(d.note.text())
assert d.confirm.isEnabled()
d.show()
app.processEvents()
d.grab().save(str(root/"picker.png"))
d.confirm.click()
w.import_path(path,layers=d.selected())
assert len(w.boundaries)==2
assert w.assets[w.project.workspace["cad"]]==raw
assert w.persist()
key=w.cad_digest()
w.new()
with patch.object(QFileDialog,"getOpenFileName",return_value=(str(root/"layers.nssproj"),"")):
    w.open_file()
assert key==w.cad_digest()
assert len(w.boundaries)==2 and len(w.boundaries[0]["paths"])==3
for x,y,expected in [(220,220,[1]),(4300,3700,[2]),(8000,6500,[]),(3000,3700,[])]:
    found=[i+1 for i,r in enumerate(w.canvas.regions) if r.contains(QPointF(x,-y))]
    print(x,y,found)
    assert found==expected
w.pick_region(1)
app.processEvents()
w.fit_views()
w.grab().save(str(root/"canvas.png"))
w.close()
