from pathlib import Path
import json,time
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from nss_app.services import planar
from nss_app.ui.workbench import Workbench,LayerPicker
app=QApplication([])
root=Path(__file__).resolve().parent
w=Workbench()
w.root=root/"ui2"
w.path=w.root/"多图层.nssproj"
w.resize(1366,768)
w.show()
cad=root/'mixed.dxf'
layer=planar.BLOCK_LAYER+'paving'
picker=LayerPicker(w,cad.read_bytes())
for i in range(picker.table.rowCount()):
    item=picker.table.item(i,0)
    if item.text()==layer:
        item.setCheckState(Qt.Checked)
picker.show()
app.processEvents()
assert picker.selected()==[layer]
assert sum(item.zValue()==1 for _,_,item,_ in picker.preview.paths)==5
picker.grab().save(str(root/'layers.png'))
picker.reject()
w.import_path(cad,layers=[layer])
assert len(w.boundaries)==3
rows=json.loads((root/'results.json').read_bytes())['rows']
settings={str(i+1):w.apply_config(d['request']) for i,d in enumerate(rows)}
settings['all']=settings['1'].copy()
w.project.workspace['settings']=settings
w.accept_layout(rows)
assert w.persist()
assert w.open_path(w.path) and w.layouts==rows
for k in ['1','3']:
    w.settings()[k].update(joint_mode='variable',joint_mm=8,joint_max_mm=3)
w.start(selected=[1,3])
limit=time.monotonic()+30
while w.busy() and time.monotonic()<limit:
    app.processEvents()
    time.sleep(.02)
print(w.status.text(),w.generation_failures())
assert set(w.generation_failures())=={'1','3'} and w.layouts==rows
for i in (3,1):
    w.find_failure.click()
    app.processEvents()
    assert w.region.currentIndex()==i and w.canvas.highlight.path()==w.canvas.regions[i-1]
    print(w.status.text())
    w.grab().save(str(root/f'focus-{i}.png'))
assert w.persist()
assert w.open_path(w.path) and w.layouts==rows
assert set(w.generation_failures())=={'1','3'}
print(w.status.text())
w.close()
print('PASS')

