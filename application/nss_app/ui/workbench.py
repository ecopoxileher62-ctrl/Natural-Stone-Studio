"""UI-02 desktop workspace."""
from copy import deepcopy
from hashlib import sha256
import json
import base64
from pathlib import Path
from uuid import uuid4

from PySide6.QtCore import Qt, QSize, QThread, Signal, QTimer, QStandardPaths
from PySide6.QtGui import QColor, QPen, QPainter, QPainterPath, QIcon, QPixmap, QFont
from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel,
    QPushButton, QGraphicsView, QGraphicsScene, QComboBox, QCheckBox, QGridLayout,
    QFileDialog, QMessageBox, QDoubleSpinBox, QSplitter, QButtonGroup, QToolButton,
    QDialog, QTableWidget, QTableWidgetItem, QAbstractItemView, QInputDialog, QLineEdit, QMenu)
from ..services import planar, project_store, transfer
from ..domain.project import Project, SourceAsset, new_id
from ..domain.commands import CommandStack


class Job(QThread):
    completed_region = Signal(int, object)
    status = Signal(str)
    ready = Signal(object)

    def __init__(self, *args, **options):
        super().__init__()
        self.args = args
        self.options = options
        self.failures = {}

    def run(self):
        try:
            done = self.options.pop("completed", {})
            if done:
                prior = {d["request"]["region"]: d for d in self.options["previous"]}
                prior.update({int(i): row for i, row in done.items()})
                self.options["previous"] = [prior[i] for i in sorted(prior)]
                self.options["region_ids"] = [i for i in self.options["region_ids"] if str(i) not in done]
                if not self.options["region_ids"]:
                    self.ready.emit(self.options["previous"])
                    return
            layouts = planar.generate(*self.args, self.status.emit, self.isInterruptionRequested,
                                      checkpoint=self.completed_region.emit, failures=self.failures, **self.options)
            self.ready.emit(layouts)
        except Exception as exc:
            self.status.emit(f"{exc} 本次生成未提交，可在区域管理中恢复选择。")


class SelectedJob(Job):
    def run(self):
        try:
            self.ready.emit(planar.repack_picks(*self.args,self.status.emit,self.isInterruptionRequested))
        except Exception as exc:
            self.status.emit(f"局部重排未提交，保留原版。{exc}")


class BatchRepackJob(Job):
    def run(self):
        try:
            self.ready.emit(planar.batch_repack(*self.args,self.status.emit,self.isInterruptionRequested))
        except Exception as exc:
            self.status.emit(str(exc))


class EditJob(QThread):
    ready = Signal(object)
    failed = Signal(str)

    def __init__(self, *args):
        super().__init__()
        self.args = args

    def run(self):
        try:
            self.ready.emit(planar.edit_stone(*self.args))
        except Exception as exc:
            self.failed.emit(str(exc))


class Canvas(QGraphicsView):
    def __init__(self):
        super().__init__()
        self.regions = []
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.Antialiasing)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setBackgroundBrush(QColor("#19282e"))

    picked = Signal(int)
    stone_clicked = Signal(object, object)
    editing = False

    def contextMenuEvent(self, event):
        if self.editing:
            event.accept()
        else:
            super().contextMenuEvent(event)

    navigated=Signal(object)
    box_selected=Signal(object)
    toggle_board=Signal(object)
    box_start=None
    press_point = None

    def mouseDoubleClickEvent(self,event):
        if event.button()==Qt.LeftButton and not self.editing:
            self.press_point=None
            self.fit()
            self.navigated.emit(self)
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def mouseMoveEvent(self,event):
        if self.box_start is not None:
            from PySide6.QtCore import QRect
            self.rubber.setGeometry(QRect(self.box_start,event.position().toPoint()).normalized())
            event.accept()
            return
        super().mouseMoveEvent(event)
        if self.press_point is not None and not self.editing:
            self.navigated.emit(self)


    def mousePressEvent(self, event):
        if event.button()==Qt.LeftButton and event.modifiers() & Qt.ControlModifier and getattr(self,"allow_box",False):
            from PySide6.QtWidgets import QRubberBand
            from PySide6.QtCore import QRect
            if not hasattr(self,"rubber"):
                self.rubber=QRubberBand(QRubberBand.Rectangle,self.viewport())
            self.box_start=event.position().toPoint()
            self.rubber.setGeometry(QRect(self.box_start,self.box_start))
            self.rubber.show()
            event.accept()
            return
        if self.editing and event.button()==Qt.LeftButton and event.modifiers() & Qt.ShiftModifier:
            self.pick_start=True
            event.accept()
            return
        if self.editing and event.button() == Qt.LeftButton:
            self.press_point = event.position().toPoint()
            event.accept()
            return
        if event.button() == Qt.LeftButton:
            self.press_point = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if getattr(self,"pick_start",False) and event.button()==Qt.LeftButton:
            self.pick_start=False
            self.toggle_board.emit(self.mapToScene(event.position().toPoint()))
            event.accept()
            return
        if self.box_start is not None and event.button()==Qt.LeftButton:
            from PySide6.QtCore import QRect
            box=QRect(self.box_start,event.position().toPoint()).normalized()
            self.box_start=None
            self.rubber.hide()
            event.accept()
            self.box_selected.emit(self.mapToScene(box).boundingRect())
            return
        if (event.button()==Qt.RightButton or (self.editing and event.button()==Qt.LeftButton)):
            start = self.press_point if event.button()==Qt.LeftButton else None
            self.press_point = None
            point = event.position().toPoint()
            self.stone_clicked.emit(start if start is not None else point, point)
            event.accept()
            return
        super().mouseReleaseEvent(event)
        point = event.position().toPoint()
        if (event.button() == Qt.LeftButton and self.press_point is not None
                and (point-self.press_point).manhattanLength() < 4):
            scene_point = self.mapToScene(point)
            for i, path in enumerate(getattr(self, "regions", ()), 1):
                if path.contains(scene_point):
                    self.picked.emit(i)
                    break
        self.press_point = None

    def mark(self, index):
        if not hasattr(self, "highlight"):
            return
        self.highlight.setPath(self.regions[index-1] if 0 < index <= len(self.regions) else QPainterPath())

    def wheelEvent(self, event):
        factor = 1.2 if event.angleDelta().y() > 0 else 1 / 1.2
        self.scale(factor, factor)
        self.navigated.emit(self)

    def fit(self):
        rect = self.scene().itemsBoundingRect()
        if not rect.isEmpty():
            self.setSceneRect(rect.adjusted(-rect.width(), -rect.height(), rect.width(), rect.height()))
            self.fitInView(rect, Qt.KeepAspectRatio)
            self.scale(.93, .93)

    def draw(self, boundaries, layouts, flags):
        scene = self.scene()
        scene.clear()
        self.regions = []
        for region in boundaries:
            path = QPainterPath()
            path.setFillRule(Qt.OddEvenFill)
            for ring in region["paths"]:
                for j, (x, y) in enumerate(ring):
                    (path.lineTo if j else path.moveTo)(x, -y)
                path.closeSubpath()
            self.regions.append(path)
        pen = QPen(QColor("#ffb343"), 3)
        pen.setCosmetic(True)
        self.highlight = scene.addPath(QPainterPath(), pen)
        self.highlight.setZValue(10)
        colors = {"P": "#89b6ae", "M": "#d1c5a5", "S": "#ae9181"}

        def line(points, color, width=0, fill=None, physical=False):
            path = QPainterPath()
            for i, (x, y) in enumerate(points):
                (path.lineTo if i else path.moveTo)(x, -y)
            pen = QPen(QColor(color), width)
            pen.setCosmetic(not physical)
            item = scene.addPath(path, pen)
            if fill:
                item.setBrush(QColor(fill))
            return item

        for layout in layouts:
            for face in layout["faces"]:
                if flags[3]:
                    line(face.get("net_ring", face["ring"]) if flags[1] else face["ring"], "transparent", fill=colors[face["grade"]])
                if flags[2]:
                    label = scene.addSimpleText(face["number"], QFont("Arial", 32))
                    label.setBrush(QColor("#13232b" if flags[3] else "#f4dcab"))
                    x, y = face["center"]
                    box = label.boundingRect()
                    label.setPos(x - box.width()/2, -y - box.height()/2)
                if face["number"] in layout.get("locked_stones", []):
                    line(face["ring"], "#ffbb40", 3).setZValue(12)
            if flags[1]:
                if layout.get("joint_parts"):
                    planar.engine_path()
                    from paving_controls import joint_segments
                    lines=(item for group in joint_segments(layout) for item in group)
                else:
                    widths=layout.get("joint_widths_mm",[0.]*len(layout["seams"]))
                    lines=zip(layout["seams"],widths,strict=True)
                for seam,width in lines:
                    if width and flags[3]:
                        continue
                    line(seam, "#162329" if flags[3] else "#cadbd9", width or 1, physical=bool(width))
        if flags[0]:
            for region in boundaries:
                for ring in region["paths"]:
                    line(ring, "#55e4cb", 2)


def button(label, action):
    widget = QPushButton(label)
    widget.clicked.connect(action)
    return widget


def row(layout, *widgets):
    group = QHBoxLayout()
    layout.addLayout(group)
    for widget in widgets:
        group.addWidget(widget)


def edit_recovery_files(target):
    from glob import escape,glob
    pattern=escape(str(target))+".edits-*.autosave.nssproj"
    for prefix in (escape(str(target)), pattern, escape(str(target))+".autosave.nssproj"):
        for file in glob(prefix+".pending-*.writing.zip"):
            yield file[len(str(target)):],"中断保存副本"
    for tail,label in (("", "编辑恢复"),(".bak","上步编辑备份"),(".writing.zip","中断编辑快照")):
        for file in glob(pattern+tail):
            yield file[len(str(target)):],label


class Workbench(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Natural Stone Studio  ·  v0.3.11-trial  ·  碎拼设计")
        self.resize(1280, 704)
        self.setAcceptDrops(True)
        self.setStyleSheet("""
        QWidget {color:#203338;background:#f1f4f3;font:10pt 'Microsoft YaHei';}
        QPushButton,QToolButton,QComboBox,QDoubleSpinBox {border:1px solid #cdd7d5;
          background:white;padding:5px;border-radius:5px;min-height:20px}
        QPushButton:hover,QToolButton:hover {border-color:#0c8579}
        QToolButton:checked {background:#ccebe3;border:2px solid #08786a}
        *:disabled {color:#788989;background:#e6ebea}
        QLabel#heading {font-weight:600;color:#294944;padding-top:4px}
        QPushButton#primary {background:#08796b;color:white;font-weight:600;min-height:32px}
        QGraphicsView {border:0}
        """)
        self.styles = planar.references()
        self.commands = CommandStack()
        self.job = None
        self.root = Path(QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)) / "Natural Stone Studio"
        from tempfile import NamedTemporaryFile
        fallback = False
        try:
            if not self.root.is_absolute():
                raise OSError("Documents unavailable")
            self.root.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=self.root):
                pass
        except OSError:
            local = QStandardPaths.writableLocation(QStandardPaths.GenericDataLocation)
            if local and Path(local).is_absolute():
                self.root = Path(local) / "Natural Stone Studio" / "Projects"
                fallback = True
        self.timer = QTimer(self, singleShot=True, interval=800)
        self.timer.timeout.connect(self.persist)
        body = QWidget()
        self.setCentralWidget(body)
        base = QVBoxLayout(body)
        self.title = QLabel()
        self.title.setMinimumWidth(205)
        self.export = button("导出铺装平面图 DXF", self.export_file)
        self.mutations = [button("新建", self.new), button("打开", self.open_file),
                          button("撤销", lambda: self.restore(self.commands.undo)),
                          button("重做", lambda: self.restore(self.commands.redo)),
                          button("导入 CAD", self.import_file)]
        save = button("保存", self.save_current)
        save_as = button("另存为", self.save_file)
        recent = button("最近与恢复", self.show_recent)
        portable = button("迁移副本", self.transfer_copy)
        portable.setToolTip("将当前项目、图纸、原图、方案和历史版本复制为一个可在其他电脑打开的项目文件")
        for widget, key in zip([*self.mutations[:2], save, save_as], ["Ctrl+N", "Ctrl+O", "Ctrl+S", "Ctrl+Shift+S"]):
            widget.setShortcut(key)
            widget.setToolTip(key)
        row(base, self.title, *self.mutations[:2], recent, save, save_as, portable, *self.mutations[2:], self.export)
        self.mutations.extend([recent, save, save_as, portable])
        split = QSplitter()
        base.addWidget(split, 1)
        panel = QWidget()
        panel.setMinimumWidth(322)
        panel.setMaximumWidth(440)
        split.addWidget(panel)
        left = QVBoxLayout(panel)
        left.setSpacing(3)

        def heading(text):
            label = QLabel(text)
            label.setObjectName("heading")
            left.addWidget(label)

        cad_title = QLabel("CAD 边界")
        cad_title.setObjectName("heading")
        row(left, cad_title, button("按图层导入", self.import_layers))
        self.info = QLabel()
        self.info.setWordWrap(True)
        left.addWidget(self.info)
        self.region = QComboBox()
        self.region.currentIndexChanged.connect(self.sync)
        self.manage = button("区域管理", self.manage_regions)
        self.manage.setMaximumWidth(100)
        self.region.setToolTip("共用设置保留独立区域的参数，可在区域管理中恢复共用。")
        self.find_failure = button("定位失败", self.next_failure)
        self.find_failure.hide()
        row(left, self.region, self.manage, self.find_failure)
        heading("铺装风格")
        cards = QGridLayout()
        left.addLayout(cards)
        self.group = QButtonGroup(self)
        self.cards = {}
        for i, (key, (path, digest)) in enumerate(self.styles.items()):
            card = QToolButton()
            card.setText(key)
            card.setIcon(QIcon(str(path)))
            card.setIconSize(QSize(72, 44))
            card.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            card.setCheckable(True)
            self.group.addButton(card)
            self.cards[key] = card
            cards.addWidget(card, i//3, i%3)
            card.clicked.connect(self.select_registered)
        cards.addWidget(button("＋ 意向图", self.custom), 1, 2)
        self.library = QComboBox()
        self.library.setIconSize(QSize(74, 42))
        self.library.setToolTip("选线稿提取面积分布与曲线特征，沿用选中风格的荒料标定和质量门。点击 A–E 返回原图。")
        self.library.currentIndexChanged.connect(self.edit)
        self.library.setMinimumContentsLength(12)
        self.library.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.images = button("图库", self.manage_images)
        self.mutations.append(self.images)
        row(left, self.library, self.images)
        heading("荒料最大尺寸  ·  mm")
        self.sizes = []
        for prefix in ["长  ", "宽  "]:
            spin = QDoubleSpinBox()
            spin.setRange(0, 100000)
            spin.setPrefix(prefix)
            spin.setSpecialValueText(prefix + "待输入")
            spin.setKeyboardTracking(False)
            spin.valueChanged.connect(self.edit)
            self.sizes.append(spin)
        row(left, *self.sizes)

        def choices(items):
            box = QComboBox()
            for key, label in items:
                box.addItem(label, key)
            box.currentIndexChanged.connect(self.edit)
            self.mutations.append(box)
            return box

        self.fidelity = choices([("close","更贴近意向图"),("balanced","均衡"),("free","更多自然变化")])
        self.fidelity.setToolTip("控制布局求解对意向图板块面积目标的贴合强度，不改变质量门")
        row(left, QLabel("风格保持"), self.fidelity)
        self.stone_scale = choices([("small", "偏小"), ("standard", "标准"), ("large", "偏大")])
        self.stone_scale.setToolTip("最大板按荒料旋转裁切极限，调整其余板的平均尺度")
        self.placement = choices([("reference", "原图分布"), ("mixed", "大小穿插")])
        self.area_mix = choices([("reference", "跟随原图"), ("more_large", "大板多  37 / 50 / 13"),
                                 ("balanced", "均衡  35 / 50 / 15"), ("more_small", "小板多  33 / 50 / 17")])
        row(left, QLabel("尺度"), self.stone_scale, QLabel("分布"), self.placement)
        row(left, QLabel("大 / 中 / 小面积 %"), self.area_mix)
        self.joint = choices([("tight", "密拼 0 mm"), ("equal", "等宽缝"), ("variable", "不等宽缝")])
        self.joint.setToolTip("不等宽缝按每条共享缝在指定范围内分配缝宽")
        self.widths = []
        for value in (3., 6.):
            spin = QDoubleSpinBox()
            spin.setRange(.01, 100.)
            spin.setValue(value)
            spin.setKeyboardTracking(False)
            spin.valueChanged.connect(self.edit)
            self.widths.append(spin)
        self.mutations.extend(self.widths)
        self.joint_only = button("只调缝", self.adjust_joints)
        self.joint_only.setText("只调缝 · 保留现有排板")
        self.joint_only.setToolTip("仅更新所选区域的缝宽，保留排板、编号及共享线")
        self.mutations.append(self.joint_only)
        row(left, QLabel("缝宽 mm"), self.joint, *self.widths)
        left.addWidget(self.joint_only)
        row(left, button("项目方案库", self.preset_library), button("导出方案", self.save_preset),
            button("导入方案", self.load_preset))
        self.mutations.extend(panel.findChildren(QPushButton))
        self.mutations.extend([self.region, *self.cards.values(), *self.sizes])
        left.addStretch()
        self.generate = button("生成铺装", self.start)
        self.generate.setObjectName("primary")
        left.addWidget(self.generate)
        right = QWidget()
        split.addWidget(right)
        split.setSizes([346, 920])
        area = QVBoxLayout(right)
        area.setContentsMargins(0, 0, 0, 0)
        self.canvas = Canvas()
        self.layers = [QCheckBox(name) for name in ["外轮廓", "分缝", "编号", "分级颜色"]]
        for layer in self.layers:
            layer.setChecked(True)
            layer.toggled.connect(self.draw)
        self.history = QComboBox()
        self.history.currentIndexChanged.connect(self.choose_version)
        self.compare = QComboBox()
        self.compare.currentIndexChanged.connect(self.choose_version)
        self.other = Canvas()
        for view in (self.canvas, self.other):
            view.picked.connect(self.pick_region)
        self.reuse = button("套用主版参数", self.reuse_version)
        self.reuse.setToolTip("恢复主版所有区域的生成设置，保留历史版本及下一次生成种子")
        self.rollback = button("恢复此版", self.restore_version)
        self.rollback.setToolTip("复制所选历史铺装及实际参数为新版本，保留后续版本，不重新生成")
        self.mutations.append(self.rollback)
        self.rename = button("命名版本", self.rename_version)
        self.mutations.extend([self.reuse, self.history, self.library, self.rename, self.compare])
        row(area, *self.layers, self.history, self.compare, self.reuse, button("适应窗口", self.fit_views))
        self.primary_title, self.other_title = QLabel(), QLabel()
        views = QGridLayout()
        views.setContentsMargins(0, 0, 0, 0)
        area.addLayout(views, 1)
        for col, (title, view) in enumerate(((self.primary_title, self.canvas), (self.other_title, self.other))):
            title.setWordWrap(True)
            views.addWidget(title, 0, col)
            views.addWidget(view, 1, col)
        self._view_keys = None
        self.result = QLabel()
        self.result.setWordWrap(True)
        self.edit_board = QPushButton("编辑石板")
        self.edit_board.setCheckable(True)
        self.edit_board.setStyleSheet("QPushButton:checked {background:#08796b;color:white;border-color:#08796b;}")
        self.edit_board.setToolTip("左键选板，拖动弧线，右键打开石板菜单。取消勾选后可平移。")
        self.canvas.stone_clicked.connect(self.board_menu)
        self.edit_board.toggled.connect(self.edit_mode)
        self.mutations.append(self.edit_board)
        self.plans=button("整图方案",self.plan_center)
        self.mutations.append(self.plans)
        self.link_views=QCheckBox("联动")
        self.link_views.setChecked(True)
        self.link_views.toggled.connect(lambda on:self.link_canvas(self.canvas) if on else None)
        for view in (self.canvas,self.other):
            view.navigated.connect(self.link_canvas)
        self.canvas.allow_box=True
        self.canvas.box_selected.connect(self.box_action)
        self.canvas.toggle_board.connect(self.toggle_board)
        self.picks=set()
        self.markers=[]
        self.multi=button("多选 0",self.pick_menu)
        self.multi.setToolTip("Shift 点选增减石板，Ctrl 框选可追加。青色表示已选。")
        self.multi.hide()
        self.mutations.append(self.multi)
        self.canvas.setToolTip("滚轮缩放，双击适应窗口。Ctrl + 左键框选区域，编辑石板时框选多块板。")
        row(area, self.result, self.plans,self.edit_board,self.multi,self.rename,self.rollback,self.link_views)
        self.status = QLabel()
        self.status.setTextFormat(Qt.PlainText)
        self.status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.status.setWordWrap(True)
        base.addWidget(self.status)
        self.reset(Project.create("未命名项目"), {}, None)

        if fallback:
            self.status.setText(f"文档目录不可写，自动保存改用 {self.root}，也可另存项目。")

    def reset(self, project, assets, path):
        self.timer.stop()
        self.dirty = False
        self.title.setToolTip(str(path or ""))
        self.project, self.assets, self.path = project, assets, path
        self.commands.clear()
        self.loading = True
        self.region.clear()
        self.history.clear()
        self.loading = False
        self.refresh()
        self.status.setText("滚轮缩放，按住左键平移   ·   选择历史版本对比   ·   仅供二维设计试用" if self.raw else "拖入 DXF 或项目文件开始设计   ·   滚轮缩放，按住左键平移")

    def refresh(self):
        self.loading = True
        self.title.setText("   " + self.project.name[:25])
        original = self.assets.get(self.project.workspace.get("cad"))
        layers = self.project.workspace.get("cad_layers")
        self.raw = planar.calculation_view(original, True, layers=layers,
                                           excluded=self.project.workspace.get("cad_excluded", ())) if original else None
        self.info.setToolTip("边界图层 · " + "、".join(layers) if layers else "全图导入")
        self.boundaries = planar.inspect(self.raw) if self.raw else []
        self.region.clear()
        self.region.addItem("全部区域共用设置")
        for i in range(len(self.boundaries)):
            self.region.addItem(f"单独设置区域 {i+1}")
        area = sum(r["outer_area_mm2"] - r["hole_area_mm2"] for r in self.boundaries)
        self.info.setText(f"{self.project.source_assets[self.project.workspace['cad']].name[:24]}\n{len(self.boundaries)} 个区域  ·  {area/1e6:.3f} m²  ·  mm  ·  边界已识别"
                          if self.raw else "尚未导入 DXF")
        self.history.clear()
        self.compare.clear()
        self.compare.addItem("关闭对比")
        self.history.addItem("原始边界")
        ws = self.project.workspace
        for i, key in enumerate(ws.get("versions", [])):
            label = ws.get("version_names", {}).get(key) or f"版本 {i+1}"
            self.history.addItem(label, key)
            self.compare.addItem("对比"+label, key)
        current = ws.get("active_version", self.history.itemData(self.history.count()-1))
        self.history.setCurrentIndex(max(0,self.history.findData(current)) if current else 0)
        self.compare.setCurrentIndex(max(0,self.compare.findData(ws.get("compare_version"))))
        self.library.clear()
        self.library.addItem("使用上方原图 · 或选自定义线稿")
        for asset in self.project.source_assets.values():
            if asset.kind == "reference":
                digest = sha256(self.assets[asset.asset_id]).hexdigest()
                if digest not in ws.get("hidden_images",[]) or any(
                        c.get("custom_sha")==digest for c in self.settings().values()):
                    name = ws.get("image_names",{}).get(digest, asset.name)
                    self.library.addItem(QIcon(self.thumbnail(self.assets[asset.asset_id])),name,digest)
        self.loading = False
        self.sync()
        self.draw()
        self.canvas.fit()

    @staticmethod
    def thumbnail(raw):
        image = QPixmap()
        image.loadFromData(raw)
        return image.scaledToHeight(64, Qt.SmoothTransformation)

    def settings(self):
        # The default stock size is only the fallback for a project that has
        # no saved settings. The spin boxes always hold the user's own
        # values, and any manual change is written back to the settings.
        return self.project.workspace.get("settings", {"all": {"style": "A", "size": [1500, 1000], "layout": "reference"}})

    def sync(self):
        if self.loading:
            return
        self.loading = True
        settings = self.settings()
        config = settings.get(str(self.region.currentIndex()), settings["all"])
        self.cards[config["style"]].setChecked(True)
        self.library.setCurrentIndex(self.library.findData(config["custom_sha"]) if config.get("custom_sha") else 0)
        self.fidelity.setCurrentIndex(self.fidelity.findData(config.get("fidelity","balanced")))
        for spin, value in zip(self.sizes, config["size"]):
            spin.setValue(value)
        for widget, key, default in ((self.stone_scale, "stone_scale", "standard"),
                                     (self.placement, "placement", "reference"),
                                     (self.area_mix, "area_mix", "reference"),
                                     (self.joint, "joint_mode", "tight")):
            widget.setCurrentIndex(widget.findData(config.get(key, default)))
        self.widths[0].setValue(config.get("joint_mm") or 3.)
        self.widths[1].setValue(config.get("joint_max_mm") if self.joint.currentData() == "variable" else 6.)
        self.show_widths()
        self.loading = False

        self.mark_region()
        if hasattr(self, "layouts"):
            self.update_pending()

    def edit_mode(self, enabled):
        self.edit_board.setText("完成编辑" if enabled else "编辑石板")
        self.canvas.editing = enabled
        self.multi.setVisible(enabled)
        if not enabled:
            self.show_picks(set())
        self.canvas.setDragMode(QGraphicsView.NoDrag if enabled else QGraphicsView.ScrollHandDrag)
        self.status.setText("Shift 点选，Ctrl 框选，点多选可拖节点、画线拆分、批量变形或重排，右键编辑单板，拖动调整弧线。金色边表示锁定。"
                            if enabled else "左键平移或选区，Ctrl + 左键框选多个区域，双击适应窗口。")

    def board_menu(self, start, end):
        if self.busy() or not self.layouts:
            return
        from shapely.geometry import Polygon, Point, LineString
        pos = self.canvas.mapToScene(start)
        click = [pos.x(), -pos.y()]
        hit = next(((i,f) for i,d in enumerate(self.layouts) for f in d["faces"]
                    if Polygon(f["ring"]).covers(Point(click))), None)
        if hit is None:
            self.status.setText("请在已生成的石板内点击。")
            return
        i,face = hit
        layout, number = self.layouts[i], face["number"]
        locked = number in layout.get("locked_stones",[])
        path = QPainterPath()
        for k,(x,y) in enumerate(face["ring"]):
            (path.lineTo if k else path.moveTo)(x,-y)
        pen = QPen(QColor("#51e2ff"), 3)
        pen.setCosmetic(True)
        marker = self.canvas.scene().addPath(path,pen)
        marker.setZValue(20)
        try:
            if (end-start).manhattanLength()>=4:
                if locked:
                    self.status.setText("请先解锁所选石板。")
                    return
                poly = Polygon(face["ring"])
                edge = min((LineString(q) for q in layout["seams"]
                            if poly.boundary.covers(LineString(q))), key=lambda l:l.distance(Point(click)),default=None)
                if edge is None or edge.distance(Point(click))*self.canvas.transform().m11()>12:
                    self.status.setText("请从石板内靠近共享弧线的位置起拖。")
                    return
                a,b = edge.coords[0],edge.coords[-1]
                x,y = a[1]-b[1],b[0]-a[0]
                dest = self.canvas.mapToScene(end)
                delta = (x*(dest.x()-pos.x())-y*(dest.y()-pos.y()))/(x*x+y*y)**.5
                if x*(poly.centroid.x-a[0])+y*(poly.centroid.y-a[1])>0:
                    delta = -delta
                if not .1<=abs(delta)<=50:
                    self.status.setText("请放大画布，沿分缝法向拖动 0.1 至 50 mm。")
                    return
                self.apply_board(i,number,"bend",round(delta,2),click)
                return
            menu = QMenu(self)
            menu.addSection(number)
            toggle = menu.addAction("解锁此板" if locked else "锁定此板")
            actions = {}
            if layout.get("locked_stones"):
                actions[menu.addAction("保留锁定板，从空白重新排板")] = "blank"
                actions[menu.addAction("保留锁定板，调整原分区")] = "partition"
                actions[menu.addAction("保留节点，仅重生成未锁定弧线")] = "regenerate"
            if not locked:
                actions[menu.addAction("自由轮廓 · 调整点击处")] = "free"
                actions[menu.addAction("拆分此板 · 自动寻找合格切线")] = "split"
                actions[menu.addAction("与点击处最近共享边对面的板合并")] = "merge"
                for label, mode in [("调整板面大小","size"),("调整最近共享弧线","bend"),("局部换形","shape")]:
                    actions[menu.addAction(label)] = mode
            chosen = menu.exec(self.canvas.viewport().mapToGlobal(start))
            if chosen == toggle:
                self.apply_board(i,number,"lock",0,click)
            elif chosen in actions:
                mode = actions[chosen]
                if mode in ("blank","partition","regenerate","split","merge"):
                    self.apply_board(i,number,mode,1,click)
                    menu.deleteLater()
                    return
                label = "换形幅度，正负控制方向（mm）" if mode=="shape" else "弧线中部偏移，正值外扩，负值内收（mm）"
                if mode=="free":
                    label = "点击处局部偏移，正值外扩，负值内收（mm）"
                amount,ok = QInputDialog.getDouble(self,number,label,2.,-50.,50.,2)
                if ok and amount:
                    self.apply_board(i,number,mode,amount,click)
            menu.deleteLater()
        finally:
            from shiboken6 import isValid
            if isValid(marker):
                self.canvas.scene().removeItem(marker)

    def apply_board(self, index, number, mode, amount, click):
        if self.busy():
            return
        layout = self.layouts[index]
        if mode=="lock":
            updated = deepcopy(layout)
            locks = set(updated.get("locked_stones",[]))
            locks.symmetric_difference_update({number})
            updated["locked_stones"] = sorted(locks)
            self.commit_board(updated,number+(" 已锁定" if number in locks else " 已解锁"))
            return
        self.job = EditJob(layout,number,mode,amount,click)
        self.cancelled = False
        self.job.ready.connect(self.board_ready)
        self.job.failed.connect(self.board_error)
        self.job.finished.connect(self.finish_board)
        self.edit_message = "未修改，保留原版。"
        for widget in self.mutations:
            widget.setEnabled(False)
        self.generate.setEnabled(False)
        self.status.setText("正在保留锁定板并重新分区，请稍候…" if mode in ("blank","partition") else f"正在校核 {number} 和相邻板…")
        self.job.start()

    def board_ready(self, layout):
        edit = layout["manual_edits"][-1]
        label = {"blank":"已从空白重排","partition":"保留锁定板，已重新分区","regenerate":"保留锁定板，已重生成弧线","merge":"合并完成","split":"拆分完成"}.get(edit["mode"],"轮廓已修改")
        if edit["mode"] in ("blank","partition"):
            label += f" · 锁定 {len(layout['locked_stones'])} 块，本区共 {len(layout['faces'])} 块"
        else:
            label += f" · 涉及 {len(edit['affected'])} 个板号"
        self.commit_board(layout,label)

    def board_error(self, message):
        self.edit_message = message

    def finish_board(self):
        self.job_finished()
        self.status.setText(self.edit_message)

    def commit_board(self, updated, label):
        layouts = [updated if v["request"]["region"]==updated["request"]["region"] else v
                   for v in self.layouts]
        self.commit_edits(layouts,label)

    def adjust_joints(self):
        if self.busy() or not self.layouts:
            self.status.setText("请先生成铺装。")
            return
        region = self.region.currentIndex()
        mode = self.joint.currentData()
        low = self.widths[0].value() if mode!="tight" else 0.
        high = self.widths[1].value() if mode=="variable" else low
        result = []
        try:
            for layout in self.layouts:
                old = layout["request"]
                cfg = dict(old,joint_mode=mode,joint_mm=low,joint_max_mm=high)
                if region in (0,old["region"]) and planar.parameter_change(cfg,layout)=="调缝":
                    planar.guard_locks([layout],[old["region"]])
                    result.append(planar.reapply_joints(layout,cfg))
                else:
                    result.append(layout)
        except Exception as exc:
            self.status.setText(f"调缝未生效，已保留原版。{exc}")
            return
        if result==self.layouts:
            self.status.setText("所选区域尚未生成或缝宽未变。")
            return
        self.commit_edits(result,"仅调整接缝")

    def commit_edits(self,layouts,label):
        base = self.history.currentData()
        def commit(ws,key):
            ws.setdefault("versions",[]).append(key)
            ws.setdefault("version_names",{})[key] = label
            if base in ws.get("version_scopes",{}):
                ws["version_scopes"][key] = deepcopy(ws["version_scopes"][base])
            ws.update(active_version=key, compare_version=None, pending_batch=None)
            issues=ws.get("generation_errors",{}).get(base)
            if issues:
                self.save_issues(ws,key,issues)
        view = self.canvas.transform()
        center = self.canvas.mapToScene(self.canvas.viewport().rect().center())
        region = self.region.currentIndex()
        self.attach("layout",label,json.dumps(layouts).encode(),commit)
        self.region.setCurrentIndex(region)
        version = self.history.currentData()
        def keep_view():
            if self.history.currentData()==version:
                self.canvas.setTransform(view)
                self.canvas.centerOn(center)
        QTimer.singleShot(0, self.canvas, keep_view)
        self.edit_message = label+"，已保留上版，可撤销或对比。"
        self.status.setText(self.edit_message)

    def pick_region(self, index):
        if not self.busy():
            self.region.setCurrentIndex(index)
            self.status.setText(f"已选区域 {index}，仅生成此区。选择全部区域可生成全图。")

    def mark_region(self):
        index = self.region.currentIndex()
        self.canvas.mark(index)
        if not self.other.isHidden():
            self.other.mark(index)
        if not self.busy():
            ids = {v["request"]["region"] for v in getattr(self,"layouts",[])}
            targets = [index] if index else range(1, len(self.boundaries) + 1)
            if ids and planar.joint_changes_only(self.settings(), self.layouts, targets):
                self.generate.setText("应用缝宽 · 保留排板")
            elif index > 0:
                self.generate.setText(("重新生成" if index in ids else "生成") + f"区域 {index}")
            else:
                self.generate.setText("重新生成全部区域" if ids else "生成铺装")

    def show_widths(self):
        mode = self.joint.currentData()
        self.widths[0].setVisible(mode != "tight")
        self.widths[1].setVisible(mode == "variable")
        self.widths[0].setToolTip("最小宽度" if mode == "variable" else "统一宽度")
        self.widths[1].setToolTip("最大宽度")

    def change(self, label, fn):
        self.project = self.commands.apply(self.project, label, fn, actor="UI-02")
        self.schedule_save()

    def select_registered(self):
        self.library.blockSignals(True)
        self.library.setCurrentIndex(0)
        self.library.blockSignals(False)
        self.edit()

    def edit(self):
        if self.loading:
            return
        settings = deepcopy(self.settings())
        self.show_widths()
        mode = self.joint.currentData()
        low = self.widths[0].value() if mode != "tight" else 0.
        high = self.widths[1].value() if mode == "variable" else low
        if mode == "variable" and high <= low:
            # Move the opposite endpoint, never silently reverse the interval.
            if self.sender() is self.widths[1] or low >= 100:
                high = max(.02, high) if self.sender() is self.widths[1] else 100.
                low = round(high - .01, 2)
            else:
                high = round(low + .01, 2)
            for spin, value in zip(self.widths, (low, high)):
                spin.blockSignals(True)
                spin.setValue(value)
                spin.blockSignals(False)
        config = dict(style=self.group.checkedButton().text(), size=[s.value() for s in self.sizes],
                      layout="reference", joint_mode=mode, joint_mm=low, joint_max_mm=high,
                      stone_scale=self.stone_scale.currentData(), area_mix=self.area_mix.currentData(),
                      placement=self.placement.currentData())
        if self.library.currentData():
            config["custom_sha"] = self.library.currentData()
        if self.fidelity.currentData() != "balanced":
            config["fidelity"] = self.fidelity.currentData()
        index = self.region.currentIndex()
        if index:
            settings[str(index)] = config
        else:
            settings["all"] = config
        self.change("设置铺装", lambda p: p.workspace.update(settings=settings))
        self.update_pending()
        self.mark_region()
        self.status.setText("参数已更新，已有版本保留原参数。点击生成以应用新设置。")

    def restore(self, operation):
        project = operation(self.project)
        if project:
            index = self.region.currentIndex()
            same_cad = project.workspace.get("cad") == self.project.workspace.get("cad")
            self.project = project
            self.refresh()
            if same_cad and 0 < index < self.region.count():
                self.region.setCurrentIndex(index)
            self.schedule_save()

    def attach(self, kind, name, raw, update):
        key = new_id("FILE")
        self.assets[key] = raw
        def mutate(project):
            project.source_assets[key] = SourceAsset(key, kind, name, sha256(raw).hexdigest(),
                                                    len(raw), f"model/{key}.bin")
            update(project.workspace, key)
        self.change(name, mutate)
        self.refresh()

    def new(self):
        if self.flush():
            self.reset(Project.create("未命名项目"), {}, None)

    def import_file(self):
        name = QFileDialog.getOpenFileName(self, "导入 CAD", "", "CAD (*.dxf *.dwg)")[0]
        if name:
            self.import_path(Path(name))

    def import_layers(self):
        name = QFileDialog.getOpenFileName(self, "按图层导入", "", "CAD (*.dxf *.dwg)")[0]
        if not name:
            return
        try:
            path,raw = planar.drawing_source(Path(name))
            dialog = LayerPicker(self, raw)
            if dialog.exec():
                self.import_path(path, layers=dialog.selected(), excluded=dialog.excluded(), source=raw)
            dialog.deleteLater()
        except Exception as exc:
            self.status.setText(f"读取图层失败。{exc}")

    def prepare_cad(self, raw, confirmed=False, layers=None, excluded=()):
        view = planar.calculation_view(raw, True, layers=layers, excluded=excluded)
        try:
            return planar.inspect(view)
        except ValueError as exc:
            raise ValueError(f"边界检查未通过。{exc}") from exc

    def import_path(self, path, *, layers=None, source=None, excluded=()):
        try:
            if source is None:
                path,raw = planar.drawing_source(path)
            else:
                raw = source
            current = self.project.workspace.get("cad")
            if (current and self.assets[current] == raw and
                    set(self.project.workspace.get("cad_layers") or ()) == set(layers or ()) and
                    set(self.project.workspace.get("cad_excluded", ())) == set(excluded)):
                self.status.setText("同一图纸及图层已打开，原有版本和参数已保留。")
                return
            self.prepare_cad(raw, layers=layers, excluded=excluded)
            config = deepcopy(self.settings()["all"])
            if current:
                # The active file autosaves. Never replace its CAD/history
                # when another file or a different layer selection is dropped.
                if not self.flush() or (self.path is None and not self.persist()):
                    return
                new_project = Project.create(path.stem)
                presets = {k: deepcopy(v) for k, v in self.project.workspace.get("presets", {}).items()
                           if "settings" not in v}
                new_project.workspace.update(settings={"all": config}, presets=presets)
                images = {c.get("custom_sha") for c in [config, *presets.values()]}
                keep = {}
                for key, asset in self.project.source_assets.items():
                    if asset.kind == "reference" and asset.sha256 in images:
                        new_project.source_assets[key] = deepcopy(asset)
                        keep[key] = self.assets[key]
                self.reset(new_project, keep, None)
            self.attach("cad", path.name, raw, lambda ws, key: ws.update(
                cad=key, cad_layers=layers, cad_excluded=sorted(excluded), confirmed_mm=True, region_groups={}, pending_batch=None, interrupted_batches={}, generation_errors={}, drawing_plans={}, versions=[], version_names={}, version_scopes={}, active_version=None, compare_version=None, settings={"all": config}))
            note = "已新建项目，原项目可从「最近与恢复」打开。 " if current else ""
            self.status.setText(note + f"{path.name}   ·   按毫米导入，原始边界已锁定")
        except Exception as exc:
            self.status.setText(f"导入失败。{exc}  含辅助线时请用「按图层导入」。")

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()
        if not self.busy() and len(urls) == 1 and urls[0].toLocalFile().lower().endswith((".dxf", ".dwg", ".nssproj")):
            event.acceptProposedAction()

    def dropEvent(self, event):
        if self.busy():
            return
        path = Path(event.mimeData().urls()[0].toLocalFile())
        if path.suffix.lower() == ".nssproj":
            self.open_path(path)
        elif path.suffix.lower() in (".dxf",".dwg"):
            self.import_path(path)

    def manage_images(self):
        images = [a for a in self.project.source_assets.values() if a.kind=="reference"]
        if not images:
            self.status.setText("请先通过「＋ 意向图」添加自定义线稿。")
            return
        ws = self.project.workspace
        hidden = ws.get("hidden_images",[])
        labels = [f"{i+1}   " + ("[已移除] " if a.sha256 in hidden else "") +
                  ws.get("image_names",{}).get(a.sha256,a.name) for i,a in enumerate(images)]
        item,ok = QInputDialog.getItem(self,"项目图库","选择线稿",labels,0,False)
        if not ok:
            return
        asset = images[labels.index(item)]
        digest = asset.sha256
        if digest in hidden:
            self.update_image(digest,hide=False)
            return
        menu = QMenu(self)
        use = menu.addAction("使用此线稿")
        rename = menu.addAction("重命名")
        hide = menu.addAction("从列表移除（保留历史）")
        action = menu.exec(self.images.mapToGlobal(self.images.rect().bottomLeft()))
        if action==use:
            self.library.setCurrentIndex(self.library.findData(digest))
        elif action==rename:
            text,ok = QInputDialog.getText(self,"项目图库","名称",text=ws.get("image_names",{}).get(digest,asset.name))
            if ok and text.strip():
                self.update_image(digest,name=text.strip())
        elif action==hide:
            self.update_image(digest,hide=True)
        menu.deleteLater()

    def update_image(self,digest,*,name=None,hide=None):
        if hide and any(c.get("custom_sha")==digest for c in self.settings().values()):
            self.status.setText("有选区正在使用此线稿，请先切换风格。")
            return
        def change(project):
            ws = project.workspace
            if name:
                ws.setdefault("image_names",{})[digest] = name
            if hide is not None:
                archived = set(ws.get("hidden_images",[]))
                (archived.add if hide else archived.discard)(digest)
                ws["hidden_images"] = sorted(archived)
        index = self.region.currentIndex()
        self.change("更新项目图库",change)
        self.refresh()
        self.region.setCurrentIndex(index)
        self.status.setText("图库已更新，已移除的线稿可从图库恢复。")

    def custom(self):
        name = QFileDialog.getOpenFileName(self, "保存自定义意向图", "", "图片 (*.png *.jpg *.webp)")[0]
        if name and QPixmap(name).isNull():
            self.status.setText("无法读取图片，请选择 PNG、JPG 或 WebP 线稿。")
            return
        if name:
            raw = Path(name).read_bytes()
            digest = sha256(raw).hexdigest()
            if digest in self.project.workspace.get("hidden_images",[]):
                self.update_image(digest,hide=False)
            if self.library.findData(digest) < 0:
                region, version = self.region.currentIndex(), self.history.currentIndex()
                self.attach("reference", Path(name).name, raw, lambda ws, key: None)
                self.history.setCurrentIndex(version)
                self.region.setCurrentIndex(region)
            self.library.setCurrentIndex(self.library.findData(digest))
            self.status.setText("已选自定义线稿，生成时提取板块面积与曲线特征。上方字母为荒料和质量标定，点击可返回原图。")

    def schedule_save(self):
        self.dirty = True
        self.timer.start()

    def recent_paths(self):
        try:
            names = json.loads((self.root/"recent.json").read_bytes())
            return [Path(x) for x in names if isinstance(x, str)][:12]
        except (OSError, TypeError, ValueError):
            return []

    def remember(self, path):
        if not path:
            return
        path = Path(path).resolve()
        recent = [path] + [x for x in self.recent_paths() if x != path]
        try:
            project_store._atomic_write(self.root/"recent.json",
                json.dumps([str(x) for x in recent[:12]], ensure_ascii=False).encode())
        except OSError:
            pass  # Recent-file metadata must not invalidate a saved project.

    def show_recent(self):
        dialog = RecentProjects(self)
        dialog.exec()
        dialog.deleteLater()

    def persist(self, destination=None):
        try:
            target = destination or self.path or self.root / self.project.project_id / "设计.nssproj"
            candidate = self.project
            if destination is not None:
                candidate = deepcopy(self.project)
                candidate.name = target.stem
            project_store.save_project(candidate, target, self.assets)
            self.project, self.path = candidate, target
            self.dirty = False
            self.timer.stop()
            self.title.setText("   " + self.project.name[:22] + "  ·  已保存")
            self.title.setToolTip(str(target))
            self.remember(target)
            return True
        except Exception as exc:
            self.status.setText(f"保存失败，仍保留原项目。请另存到可用目录。{exc}")
            return False

    def flush(self):
        if self.dirty:
            self.timer.stop()
            return self.persist()
        return True

    def save_current(self):
        if not self.path or self.path.parent == self.root / self.project.project_id:
            self.save_file()
        elif self.persist():
            self.status.setText(f"已保存 {self.path.name}")

    def save_file(self):
        name = QFileDialog.getSaveFileName(self, "另存项目", str(self.path or "设计.nssproj"), "项目 (*.nssproj)")[0]
        if name:
            target = Path(name)
            if target.suffix.lower() != ".nssproj":
                target = target.with_name(target.name + ".nssproj")
            if self.persist(target):
                self.status.setText(f"已保存到 {target}")

    def transfer_copy(self):
        if self.busy():
            return
        stem = self.path.stem if self.path else "设计"
        name = QFileDialog.getSaveFileName(self, "创建跨电脑迁移副本", stem+"-迁移.nssproj", "项目 (*.nssproj)")[0]
        if not name:
            return
        target = Path(name)
        if target.suffix.lower() != ".nssproj":
            target = target.with_name(target.name+".nssproj")
        try:
            result = transfer.write_copy(self.project, self.assets, target, self.path, self.styles)
            self.status.setText(f"已校验 {target.name} · {result['regions']} 区 · {result['versions']} 版 · "
                                f"{len(self.project.workspace.get('drawing_plans',{}))} 套整图方案 · {result['presets']} 套参数预设 · {result['images']} 张自定义图。"
                                f"{result['groups']} 个勾选组 · {result['batches']} 个中断批次。可在同版本软件打开。")
        except Exception as exc:
            self.status.setText(f"迁移失败，未替换目标文件。{exc}")

    def open_file(self):
        name = QFileDialog.getOpenFileName(self, "打开项目", "", "项目 (*.nssproj)")[0]
        if name:
            self.open_path(Path(name))

    def open_path(self, path, recover=False):
        path = Path(path)
        recover = recover or path.name.lower().endswith((".autosave.nssproj", ".nssproj.bak", ".writing.zip"))
        if self.busy():
            return False
        try:
            # Saving a dirty project rotates its .bak. Pin the selected
            # recovery point first, even if it is that exact backup.
            snapshot = project_store.open_project(path) if recover else None
            if not self.flush():
                return False
            project, assets, warnings = snapshot or project_store.open_project(path)
            if warnings:
                raise ValueError("项目资产不完整")
            destination = path
            if not project.workspace:
                cad = next((a.asset_id for a in project.source_assets.values() if a.kind == "cad"), None)
                project.workspace = {"cad": cad}
                destination = None
            regions = []
            if project.workspace.get("cad"):
                regions = self.prepare_cad(assets[project.workspace["cad"]], layers=project.workspace.get("cad_layers"),
                                           excluded=project.workspace.get("cad_excluded", ()))
                project.workspace["confirmed_mm"] = True
            reset_widths = transfer.restore_draft_widths(project, assets)
            transfer.check_links(project, assets, len(regions), self.styles)
            recover = recover or bool(reset_widths)
            if recover:
                # A recovery snapshot is never the next autosave target.
                destination = self.root / "恢复副本" / uuid4().hex / "恢复.nssproj"
                project_store.save_project(project, destination, assets)
            previous = self.project, self.assets, self.path
            commands = self.commands
            self.commands = CommandStack()
            try:
                self.reset(project, assets, destination)
            except Exception:
                self.reset(*previous)
                self.commands = commands
                raise
            self.title.setToolTip(str(destination or ""))
            self.remember(destination)
            if reset_widths:
                self.status.setText("已打开独立恢复副本，原文件保留。以下区域无效缝宽已恢复为原排板值，请核对：" + "、".join(reset_widths))
            elif recover:
                self.status.setText("已打开独立恢复副本，原项目和备份未覆盖。可另存到指定位置。")
            elif self.interrupted_batch():
                batch = self.interrupted_batch()
                self.status.setText(f"上次生成完成 {len(batch['completed'])}/{len(batch['ids'])} 区，可在区域管理继续。")
            elif next(edit_recovery_files(path),None):
                self.status.setText("发现未完成的编辑。可从「最近与恢复」打开编辑恢复副本。")
            return True
        except Exception as exc:
            self.status.setText(f"打开失败。{exc} 可在「最近与恢复」中查找备份。")
            return False

    def cad_digest(self):
        # The calculation view may regenerate DXF metadata on every open.
        digest = sha256(self.assets[self.project.workspace["cad"]])
        layers = self.project.workspace.get("cad_layers")
        if layers:
            digest.update(b"\0boundary-layers\0" + json.dumps(sorted(layers)).encode())
        excluded = self.project.workspace.get("cad_excluded")
        if excluded:
            digest.update(b"excluded-handles" + json.dumps(sorted(excluded)).encode())
        return digest.hexdigest()

    def snapshot_preset(self, *, full=False):
        index = self.region.currentIndex()
        settings = self.settings()
        if full or (not index and len(settings) > 1):
            return dict(format="regions-v2", cad=self.cad_digest(),
                        settings={k: self.apply_config(v) for k, v in settings.items()})
        return self.apply_config(settings.get(str(index), settings["all"]))

    def preset_library(self):
        if not self.busy():
            dialog = PresetLibrary(self)
            dialog.exec()
            dialog.deleteLater()

    def save_preset(self):
        name = QFileDialog.getSaveFileName(self, "保存参数方案", "铺装.json", "方案 (*.json)")[0]
        if name:
            try:
                data = self.snapshot_preset()
                label = "已保存全图分区方案，仅适用于同一图纸。" if "settings" in data else "已保存单套参数，可在其他图纸使用。"
                configs = data["settings"].values() if "settings" in data else [data]
                required = {c["custom_sha"] for c in configs if c.get("custom_sha")}
                if required:
                    images = {}
                    for asset in self.project.source_assets.values():
                        if asset.kind == "reference":
                            raw = self.assets[asset.asset_id]
                            digest = sha256(raw).hexdigest()
                            if digest in required:
                                images[digest] = dict(name=asset.name, image=base64.b64encode(raw).decode("ascii"))
                    if set(images) != required:
                        raise ValueError("项目缺少方案原图")
                    data["references"] = images
                    label += "已包含自定义原图。"
                Path(name).write_text(json.dumps(data), encoding="utf8")
                self.status.setText(label)
            except (OSError, ValueError) as exc:
                self.status.setText(f"方案保存失败。{exc}")

    def apply_config(self, data, supplied=()):
        if not isinstance(data["size"], (list, tuple)):
            raise ValueError("荒料尺寸无效")
        config = dict(style=data["style"], size=list(data["size"]), layout="reference",
                      **planar.design_controls(data))
        if config.get("custom_sha") and config["custom_sha"] not in supplied and self.library.findData(config["custom_sha"]) < 0:
            raise ValueError("请先将方案对应的原图导入图库")
        if (config["style"] not in self.cards or len(config["size"]) != 2 or
                not all(type(v) in (int, float) and 0 < v <= 100000 for v in config["size"])):
            raise ValueError("风格或荒料尺寸无效")
        return config

    def reuse_version(self):
        if self.busy() or not self.layouts:
            return
        try:
            configs = {str(item["request"]["region"]): self.apply_config(item["request"])
                       for item in self.layouts}
            if set(configs) != {str(i+1) for i in range(len(self.boundaries))}:
                raise ValueError("版本区域与当前图纸不符")
            settings = {"all": configs["1"]}
            settings.update({k: v for k, v in configs.items() if v != settings["all"]})
        except (KeyError, TypeError, ValueError) as exc:
            self.status.setText(f"无法套用版本参数。{exc}")
            return
        self.change("套用主版参数", lambda p: p.workspace.update(settings=settings))
        self.sync()
        self.status.setText(f"已套用{self.history.currentText()}的各区域参数。再生成将使用新种子，可撤销。")

    def install_preset(self, data):
        index = self.region.currentIndex()
        supplied = {}
        for digest, entry in data.get("references", {}).items():
            raw = base64.b64decode(entry["image"], validate=True)
            if sha256(raw).hexdigest() != digest or not QPixmap().loadFromData(raw):
                raise ValueError("方案原图损坏或摘要不匹配")
            if digest in self.project.workspace.get("hidden_images",[]):
                self.update_image(digest,hide=False)
            if self.library.findData(digest) < 0:
                supplied[digest] = (Path(entry["name"]).name, raw)
        if "format" in data and data["format"] not in ("regions-v1", "regions-v2"):
            raise ValueError("无法识别方案版本")
        if data.get("format") in ("regions-v1", "regions-v2"):
            if index or not self.raw:
                raise ValueError("请在原图纸选择「全部区域共用设置」后加载分区方案")
            expected = self.cad_digest() if data["format"] == "regions-v2" else sha256(self.raw).hexdigest()
            if data["cad"] != expected:
                raise ValueError("图纸摘要不匹配，请在原项目中重新导出分区方案")
            settings = {k: self.apply_config(v, supplied) for k, v in data["settings"].items()}
            valid = {"all"} | {str(i+1) for i in range(len(self.boundaries))}
            if "all" not in settings or not settings.keys() <= valid:
                raise ValueError("区域编号无效")
        else:
            settings = deepcopy(self.settings())
            settings[str(index) if index else "all"] = self.apply_config(data, supplied)
        def load(project):
            for digest in {c.get("custom_sha") for c in settings.values()} & supplied.keys():
                filename, raw = supplied[digest]
                key = new_id("FILE")
                self.assets[key] = raw
                project.source_assets[key] = SourceAsset(
                    key, "reference", filename, digest, len(raw), f"model/{key}.bin")
            project.workspace.update(settings=settings)
        self.change("加载方案", load)
        if supplied:
            self.refresh()
            self.region.setCurrentIndex(index)
        self.sync()
        self.status.setText(f"已加载方案 · {self.region.currentText()}，生成后生效。")

    def load_preset(self):
        if self.busy():
            return
        name = QFileDialog.getOpenFileName(self, "加载参数方案", "", "方案 (*.json)")[0]
        if name:
            try:
                data = json.loads(Path(name).read_bytes())
                self.install_preset(data)
            except Exception as exc:
                self.status.setText(f"方案无效。{exc}")

    def busy(self):
        return self.job is not None

    def choose_version(self):
        if self.loading:
            return
        self.draw()
        self.project.workspace.update(active_version=self.history.currentData(),
                                      compare_version=self.compare.currentData())
        self.schedule_save()

    def restore_version(self):
        index = self.history.currentIndex()
        if self.busy() or not 0 < index < self.history.count()-1 or not self.layouts:
            return
        try:
            configs = {str(row["request"]["region"]): self.apply_config(row["request"])
                       for row in self.layouts}
            valid = {str(i+1) for i in range(len(self.boundaries))}
            if len(configs) != len(self.layouts) or not configs.keys() <= valid:
                raise ValueError("历史版本区域不匹配")
            settings = deepcopy(self.settings())
            scope = self.project.workspace.get("version_scopes", {}).get(self.history.currentData())
            independent = set()
            if scope:
                settings["all"] = self.apply_config(scope["common"])
                independent = set(scope["independent"])
            elif configs.keys() == valid:
                # Older projects kept only the actual per-region requests.
                settings = {"all": configs["1"]}
            for region, config in configs.items():
                if region in independent or config != settings["all"]:
                    settings[region] = config
                else:
                    settings.pop(region, None)
        except (ValueError, KeyError, TypeError) as exc:
            self.status.setText(f"恢复失败。{exc}")
            return
        source = self.history.currentData()
        latest = self.history.itemData(self.history.count()-1)
        label = f"版本 {self.history.count()} · 恢复自 {index}"
        def commit(ws, key):
            ws["versions"].append(key)
            ws.setdefault("version_names", {})[key] = label
            self.record_scope(ws, key, settings)
            ws.update(active_version=key, compare_version=latest, settings=settings, pending_batch=None)
            self.save_issues(ws, key, ws.get("generation_errors", {}).get(source, {}))
        current = self.region.currentIndex()
        self.attach("layout", label, self.assets[source], commit)
        self.region.setCurrentIndex(current)
        self.status.setText("已恢复铺装和实际参数，右侧为恢复前的最新版。历史保留，可撤销。")

    def rename_version(self):
        key = self.history.currentData()
        if not key or self.busy():
            return
        text, ok = QInputDialog.getText(self, "命名铺装版本", "版本名称", text=self.history.currentText())
        text = text.strip()
        if not ok or not text:
            return
        if len(text) > 18 or any(i != self.history.currentIndex() and self.history.itemText(i)==text
                              for i in range(self.history.count())):
            self.status.setText("请使用不重复的版本名称，最多 18 个字。")
            return
        self.change("命名版本", lambda p: p.workspace.setdefault("version_names", {}).update({key: text}))
        self.history.setItemText(self.history.currentIndex(),text)
        self.compare.setItemText(self.compare.findData(key),"对比"+text)
        self.draw()

    def link_canvas(self,view):
        if self.other.isHidden() or not self.link_views.isChecked():
            return
        peer=self.other if view is self.canvas else self.canvas
        peer.setTransform(view.transform())
        peer.centerOn(view.mapToScene(view.viewport().rect().center()))

    def toggle_board(self,pos):
        if self.busy():
            return
        from shapely.geometry import Point, Polygon
        point=Point(pos.x(),-pos.y())
        for d in self.layouts:
            for f in d["faces"]:
                if Polygon(f["ring"]).covers(point):
                    self.show_picks(self.picks^{(d["request"]["region"],f["number"])})
                    return

    def show_picks(self,picks):
        scene=self.canvas.scene()
        for marker in self.markers:
            scene.removeItem(marker)
        self.markers=[]
        self.picks=set(picks)
        self.multi.setText(f"多选 {len(picks)}")
        if not picks:
            return
        pen=QPen(QColor("#00ddff"),3)
        pen.setCosmetic(True)
        for d in self.layouts:
            for f in d["faces"]:
                if (d["request"]["region"],f["number"]) in picks:
                    path=QPainterPath()
                    for j,(x,y) in enumerate(f["ring"]):
                        (path.lineTo if j else path.moveTo)(x,-y)
                    marker=scene.addPath(path,pen)
                    marker.setZValue(21)
                    self.markers.append(marker)

    def pick_menu(self):
        if self.busy() or not self.layouts:
            return
        menu=QMenu(self)
        lock=menu.addAction("锁定已选")
        unlock=menu.addAction("解锁已选")
        protect=menu.addAction("锁定所选区内其余板（保留已有锁）")
        for action in (lock,unlock,protect):
            action.setEnabled(bool(self.picks))
        geometry=menu.addAction("轮廓 / 收口 / 批量调缝 / 节点及拆并…")
        geometry.setEnabled(bool(self.picks))
        pick_cut=menu.addAction("选中上次拆分涉及的全部板")
        groups=[{(d["request"]["region"],n) for n in d.get("last_cut",{}).get("changed",[])}
                for d in self.layouts]
        matches=[group for group in groups if group & self.picks]
        pick_cut.setEnabled(len(matches)==1)
        repack=menu.addAction("仅重排已选石板…")
        repack.setEnabled(len(self.picks)>=2)
        inverse=menu.addAction("在已选区域反选")
        inverse.setEnabled(bool(self.picks))
        clear=menu.addAction("取消全部选择")
        action=menu.exec(self.multi.mapToGlobal(self.multi.rect().bottomLeft()))
        menu.deleteLater()
        if not action:
            return
        ids={i for i,n in self.picks}
        rest={(i,f["number"]) for d in self.layouts for i in [d["request"]["region"]]
              if i in ids for f in d["faces"]}-self.picks
        if action==pick_cut:
            self.show_picks(matches[0])
            self.status.setText("已选中拆分涉及的板。进入几何编辑，选择重合上次拆分后预览。")
            return
        if action==geometry:
            self.edit_selection()
            return
        if action==repack:
            self.repack_picks()
            return
        if action in (clear,inverse):
            self.show_picks(rest if action==inverse else set())
            return
        targets=rest if action==protect else self.picks
        self.batch_lock({i:[n for j,n in targets if j==i] for i in ids},action!=unlock)

    def edit_checkpoint(self,path,layouts,label):
        # Write a self-contained recovery project without changing the command stack.
        project=deepcopy(self.project)
        ws=project.workspace
        raw=json.dumps(layouts).encode()
        key=new_id("FILE")
        project.source_assets[key]=SourceAsset(key,"layout",label,sha256(raw).hexdigest(),
                                                len(raw),f"model/{key}.bin")
        base=self.history.currentData()
        ws.setdefault("versions",[]).append(key)
        ws.setdefault("version_names",{})[key]=label
        if base in ws.get("version_scopes",{}):
            ws["version_scopes"][key]=deepcopy(ws["version_scopes"][base])
        ws.update(active_version=key,compare_version=base,pending_batch=None)
        self.save_issues(ws,key,ws.get("generation_errors",{}).get(base,{}))
        project_store.save_project(project,path,{**self.assets,key:raw})

    def edit_selection(self):
        if self.busy() or not self.picks or not self.persist():
            return
        groups={}
        for region,name in self.picks:
            groups.setdefault(region,set()).add(name)
        staged={d["request"]["region"]:d for d in self.layouts}
        for region,names in groups.items():
            data=staged.get(region)
            if not data or not names<={f["number"] for f in data["faces"]}:
                self.status.setText(f"第 {region} 区选板已变更，请重新选择。")
                return
            if names.intersection(data.get("locked_stones",[])):
                self.status.setText(f"第 {region} 区包含锁定板，请取消选择锁定板后再编辑。")
                return
        path=self.path.with_name(self.path.name+".edits-"+uuid4().hex[:12]+".autosave.nssproj")
        def rows():
            return [staged[d["request"]["region"]] for d in self.layouts]
        def checkpoint(candidate):
            region=candidate["request"]["region"]
            data=[candidate if d["request"]["region"]==region else d for d in rows()]
            self.edit_checkpoint(path,data,f"编辑恢复 · 第 {region} 区")
        def discard():
            try:
                for suffix in (".bak",".writing.zip",""):
                    Path(str(path)+suffix).unlink(missing_ok=True)
            except OSError:
                self.status.setText("恢复副本仍保留在项目目录。")
        changed=[]
        for index,region in enumerate(sorted(groups),1):
            dialog=GeometryDialog(self,staged[region],groups[region])
            dialog.checkpoint=checkpoint
            dialog.setWindowTitle(f"第 {region} 区 · {index}/{len(groups)} · 取消将放弃本批编辑")
            if len(groups)>1:
                dialog.skip.show()
                dialog.confirm.setText("确认并继续" if index<len(groups) else "确认并保存整批")
            result=dialog.exec()
            dialog.deleteLater()
            if result==2:
                if changed:
                    try:
                        self.edit_checkpoint(path,rows(),"编辑恢复 · 已确认区域")
                    except Exception as exc:
                        self.status.setText(f"恢复副本更新失败，原项目未修改。{exc}")
                        return
                else:
                    discard()
                continue
            if result!=QDialog.Accepted or dialog.candidate is None:
                discard()
                self.status.setText("已放弃本批编辑，保留原版。")
                return
            staged[region]=dialog.candidate
            changed.append(region)
            label="组合编辑" if len(dialog.steps)>1 else dialog.mode.currentText()
        if changed:
            self.commit_edits(rows(),label if len(groups)==1 else f"批量编辑 · {len(changed)} 区")
            if not self.persist():
                return
        discard()

    def repack_picks(self):
        if self.busy() or not self.picks or not self.persist():
            return
        self.cancelled=False
        self.job=SelectedJob(self.layouts,frozenset(self.picks))
        self.job.status.connect(self.status.setText)
        self.job.ready.connect(self.preview_picks)
        self.job.finished.connect(self.job_finished)
        for widget in self.mutations:
            widget.setEnabled(False)
        self.generate.setText("取消生成")
        self.job.start()

    def preview_picks(self,layouts):
        if self.cancelled:
            return
        dialog=QDialog(self)
        dialog.resize(1080,600)
        dialog.setWindowTitle("局部重排预览")
        box=QVBoxLayout(dialog)
        box.addWidget(QLabel("左侧原版，右侧重排结果。未选板保持原样。取消将丢弃此次修改。"))
        views=[Canvas(),Canvas()]
        row(box,*views)
        flags=[True,True,False,True]
        for view,data in zip(views,(self.layouts,layouts)):
            view.draw(self.boundaries,data,flags)
        def focus():
            rect=QPainterPath()
            for d in self.layouts:
                for f in d["faces"]:
                    if (d["request"]["region"],f["number"]) in self.picks:
                        for i,(x,y) in enumerate(f["ring"]):
                            (rect.lineTo if i else rect.moveTo)(x,-y)
            for v in views:
                v.fitInView(rect.boundingRect(),Qt.KeepAspectRatio)
                v.scale(.9,.9)
        row(box,button("定位选区",focus),button("取消",dialog.reject),button("采用并保存新版",dialog.accept))
        QTimer.singleShot(0,dialog,focus)
        if dialog.exec()==QDialog.Accepted:
            self.commit_edits(layouts,"已选石板局部重排")
        else:
            self.status.setText("已取消预览，原版保留。")
        dialog.deleteLater()

    def box_action(self,rect):
        if self.busy():
            return
        if not self.canvas.editing:
            ids=[i for i,path in enumerate(self.canvas.regions,1) if path.intersects(rect)]
            if ids:
                dlg=RegionManager(self)
                dlg.select(ids)
                dlg.exec()
                dlg.deleteLater()
            else:
                self.status.setText("框内没有区域。")
            return
        from PySide6.QtCore import QPointF
        chosen={d["request"]["region"]:[f["number"] for f in d["faces"]
                if rect.contains(QPointF(f["center"][0],-f["center"][1]))] for d in self.layouts}
        count=sum(map(len,chosen.values()))
        if not count:
            self.status.setText("请框住石板编号位置。")
            return
        menu=QMenu(self)
        lock=menu.addAction(f"锁定框内 {count} 块板")
        unlock=menu.addAction(f"解锁框内 {count} 块板")
        add=menu.addAction("追加到多选")
        from PySide6.QtGui import QCursor
        action=menu.exec(QCursor.pos())
        if action==add:
            self.show_picks(self.picks|{(i,n) for i,nums in chosen.items() for n in nums})
        if action in (lock,unlock):
            self.batch_lock(chosen,action==lock)
        menu.deleteLater()

    def batch_lock(self,chosen,lock):
        if self.busy():
            return
        layouts=deepcopy(self.layouts)
        total=0
        for d in layouts:
            ids=set(chosen.get(d["request"]["region"],())) & {f["number"] for f in d["faces"]}
            before=set(d.get("locked_stones",[]))
            after=before|ids if lock else before-ids
            if after!=before:
                total+=len(after^before)
                d["locked_stones"]=sorted(after)
        if total:
            self.commit_edits(layouts,("批量锁定" if lock else "批量解锁")+f" {total} 块")
        else:
            self.status.setText("选中板已是目标状态。")

    def plan_center(self):
        if not self.busy():
            dlg=PlanCenter(self)
            dlg.exec()
            dlg.deleteLater()

    def plan_data(self,key):
        if key not in self.project.workspace.get("versions",[]):
            raise ValueError("版本不属于当前图纸。")
        rows=json.loads(self.assets[key])
        data={d["request"]["region"]:d for d in rows}
        if len(data)!=len(rows) or not set(data)<=set(range(1,len(self.boundaries)+1)):
            raise ValueError("方案与图纸不匹配。")
        return data

    def save_plan(self,name):
        key=self.history.currentData()
        ws=self.project.workspace
        name=name.strip()
        if not key or len(self.plan_data(key))!=len(self.boundaries):
            raise ValueError("请先生成完整铺装。")
        if not name or len(name)>30 or name in ws.get("drawing_plans",{}):
            raise ValueError("方案名应唯一，最多30字。")
        item=dict(version=key,settings=deepcopy(self.settings()),cad=ws["cad"])
        self.change("保存整图方案",lambda p:p.workspace.setdefault("drawing_plans",{}).update({name:item}))

    def activate_plan(self,name,compare=None):
        ws=self.project.workspace
        item=ws["drawing_plans"][name]
        key=item["version"]
        if item["cad"]!=ws["cad"] or len(self.plan_data(key))!=len(self.boundaries):
            raise ValueError("此方案不能用于当前图纸。")
        settings={k:self.apply_config(v) for k,v in item["settings"].items()}
        if compare:
            self.plan_data(compare)
        self.change("切换整图方案",lambda p:p.workspace.update(active_version=key,
            compare_version=compare if compare!=key else None,settings=settings,pending_batch=None))
        self.refresh()
        self.status.setText(f"已切换到「{name}」，铺装与保存时参数已恢复，可撤销。")

    def combine_versions(self,left,right,ids):
        self.combine_sources(left,{i:right for i in ids})

    def combine_sources(self,left,sources):
        primary=self.plan_data(left)
        ids=set(sources)
        if not ids or left in sources.values():
            raise ValueError("请选择其他版本中已生成的区域。")
        cache={key:self.plan_data(key) for key in set(sources.values())}
        other={}
        for i,key in sources.items():
            if i not in cache[key]:
                raise ValueError(f"第 {i} 区在所选版本中尚未生成。")
            other[i]=cache[key][i]
        for i in ids:
            old=primary.get(i,{})
            locks=set(old.get("locked_stones",[]))
            if locks and (not locks<=set(other[i].get("locked_stones",[])) or
                    any(f not in other[i]["faces"] for f in old["faces"] if f["number"] in locks)):
                raise ValueError(f"第 {i} 区存在冲突的锁定板，请先解锁或取消勾选。")
        primary.update(other)
        for current in self.layouts:
            i=current["request"]["region"]
            locks=set(current.get("locked_stones",[]))
            candidate=primary.get(i,{})
            if locks and (not locks<=set(candidate.get("locked_stones",[])) or
                    any(f not in candidate.get("faces",[]) for f in current["faces"] if f["number"] in locks)):
                raise ValueError(f"组合会改变当前第 {i} 区的锁定板，请调整来源。")
        if len(primary)!=len(self.boundaries):
            raise ValueError("组合后仍缺少区域，请先补齐。")
        settings={"all":self.apply_config(primary[1]["request"])}
        settings.update({str(i):self.apply_config(d["request"]) for i,d in primary.items()})
        label=f"组合方案 · {len(ids)} 区"
        def commit(ws,key):
            ws["versions"].append(key)
            ws.setdefault("version_names",{})[key]=label
            self.record_scope(ws,key,settings)
            ws.update(active_version=key,compare_version=left,settings=settings,pending_batch=None)
            issues = ws.get("generation_errors", {})
            inherited = {}
            for i in primary:
                error = issues.get(sources.get(i, left), {}).get(str(i))
                if error:
                    inherited[str(i)] = error
            self.save_issues(ws, key, inherited)
        self.attach("layout",label,json.dumps([primary[i] for i in sorted(primary)]).encode(),commit)

    def manage_regions(self):
        if not self.boundaries or self.busy():
            return
        dialog = RegionManager(self)
        dialog.exec()
        dialog.deleteLater()

    def start_repack(self,ids):
        if self.busy() or not ids or not self.raw:
            return
        self.batch_ids=tuple(ids)
        self.project.workspace["pending_batch"]=dict(
            base=self.history.currentData(),ids=list(ids),repack=True)
        if not self.persist():
            return
        self.cancelled=False
        self.run_seed=self.project.workspace.get("next_seed",43)
        images={sha256(self.assets[a.asset_id]).hexdigest():self.assets[a.asset_id]
                for a in self.project.source_assets.values() if a.kind=="reference"}
        self.job=BatchRepackJob(self.raw,self.settings(),self.path.parent/"runs"/uuid4().hex,
            self.run_seed,self.batch_ids,self.layouts,images)
        self.job.status.connect(self.status.setText)
        self.job.ready.connect(self.repack_ready)
        self.job.finished.connect(self.job_finished)
        for widget in self.mutations:
            widget.setEnabled(False)
        self.generate.setText("取消生成")
        self.job.start()

    def repack_ready(self,result):
        if self.cancelled:
            return
        layouts,failed=result
        done=len(self.batch_ids)-len(failed)
        def commit(ws,key):
            ws.setdefault("versions",[]).append(key)
            ws.setdefault("version_names",{})[key]=f"批量重排 · {done} 区"
            self.record_scope(ws,key,self.settings())
            ws.update(active_version=key,compare_version=None,next_seed=self.run_seed+1,
                      pending_batch=pending(key))
        def pending(key):
            if failed:
                return dict(base=key,ids=list(failed),repack=True,
                            errors={str(i):e for i,e in failed.items()})
        if done:
            self.attach("layout","批量重排",json.dumps(layouts).encode(),commit)
        else:
            self.project.workspace["pending_batch"]=pending(self.history.currentData())
        if self.persist():
            message=f"已重排 {done} 区。"
            if failed:
                message+=f"{len(failed)} 区失败，保留原状。打开区域管理查看原因并重试。"
            self.status.setText(message)

    def interrupted_batch(self):
        ws = self.project.workspace
        base = self.history.currentData()
        batch = ws.get("interrupted_batches", {}).get(base or "empty")
        if not batch or batch.get("cad") != ws.get("cad") or batch.get("base") != base:
            return None
        return batch

    def checkpoint_region(self, index, layout):
        if self.cancelled or self.sender() != self.job or index not in self.run_ids:
            return
        batch = self.interrupted_batch()
        if batch and len(batch["ids"]) > 1:
            # Joint offsets contain coordinate tuples. Store the actual JSON
            # representation so a transfer immediately after cancellation
            # compares equal to its readback without relaxing that check.
            layout = json.loads(json.dumps(layout, allow_nan=False))
            batch["digests"][str(index)] = planar.checkpoint_digest(layout)
            batch["completed"][str(index)] = layout
            if not self.persist():
                self.checkpoint_failed = True
                self.dirty = True
                self.cancelled = True
                self.job.requestInterruption()
                self.generate.setEnabled(False)

    def start(self, checked=False, *, selected=None, changed_only=False, resume=False):
        if self.busy():
            self.cancelled = True
            self.job.requestInterruption()
            self.generate.setEnabled(False)
            self.generate.setText("正在取消…")
            return
        settings = self.settings()
        index = self.region.currentIndex()
        batch = self.interrupted_batch() if resume else None
        if resume:
            try:
                planar.validate_batch(batch, self.project.workspace["cad"], len(self.boundaries))
            except (KeyError, TypeError, ValueError):
                self.status.setText("中断数据不完整，请重新生成勾选区。原版保留。")
                return
            if any(settings.get(str(i),settings["all"]) != batch["configs"][str(i)]
                                for i in batch["ids"]):
                self.status.setText("区域参数已变化，请重新生成勾选区或恢复原参数再继续。")
                return
            selected = batch["ids"]
            changed_only = batch["changed_only"]
        if selected is not None:
            selected = tuple(selected)
            if not selected:
                self.status.setText("请先勾选需要生成的区域。")
                return
            index = 0
        if (index or selected is not None) and not self.layouts and self.history.count() > 1:
            self.status.setText("请先选一个铺装版本，作为局部重生成时保留其他区域的主版。")
            return
        ids = selected or ([index] if index else range(1,len(self.boundaries)+1))
        if not self.raw:
            self.status.setText("请导入边界并填写荒料最大长度和宽度。")
            return
        if selected is None and not resume and not changed_only:
            changed_only = planar.joint_changes_only(settings, self.layouts, ids)
        if changed_only:
            # A skipped region may still have an unresolved generation error.
            # Only actual work belongs to this version's recovery scope.
            ids = planar.changed_regions(settings, self.layouts, ids)
            if not ids:
                self.status.setText("勾选区参数与主版相同，无需重新生成。")
                return
            selected = ids
            index = 0
        try:
            planar.guard_locks(self.layouts, ids)
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        # A cancellation discards the entire run. Individual rejected regions
        # retain their previous layout and remain visible for a targeted retry.
        self.run_ids=set(ids)
        self.run_base=self.history.currentData()
        self.run_before=self.generation_failures()
        ws = self.project.workspace
        seed = batch["seed"] if resume else ws.get("next_seed", 43)
        self.checkpoint_failed = False
        if not resume:
            batch = dict(base=self.run_base, ids=list(ids), changed_only=changed_only,
                         seed=seed, cad=ws["cad"], completed={}, digests={},
                         configs={str(i):deepcopy(settings.get(str(i),settings["all"])) for i in ids})
            ws.setdefault("interrupted_batches", {})[self.run_base or "empty"] = batch
        ws["pending_batch"] = dict(base=self.run_base, ids=list(ids), changed_only=changed_only)
        if not self.persist():
            return
        out = self.path.parent / "runs" / uuid4().hex
        self.cancelled = False
        self.run_region = index
        self.run_seed = seed
        images = {sha256(self.assets[a.asset_id]).hexdigest(): self.assets[a.asset_id]
                  for a in self.project.source_assets.values() if a.kind=="reference"}
        self.job = Job(self.raw, settings, out, seed, region_id=index, previous=self.layouts, images=images, region_ids=selected, changed_only=changed_only, completed=batch["completed"])
        self.job.completed_region.connect(self.checkpoint_region)
        self.job.status.connect(self.status.setText)
        self.job.ready.connect(self.finish_generation)
        self.job.finished.connect(self.job_finished)
        for widget in self.mutations:
            widget.setEnabled(False)
        self.generate.setText("取消生成")
        self.status.setText("正在准备铺装，计算期间可缩放或平移画布。")
        self.job.start()

    def job_finished(self):
        self.job.wait()
        self.job = None
        for widget in self.mutations:
            widget.setEnabled(True)
        if self.cancelled:
            self.status.setText("已取消生成，原有版本保留。" + (
                "中断进度保存失败，请另存项目。" if getattr(self,"checkpoint_failed",False)
                else "可在区域管理继续。" if self.interrupted_batch() else ""))
        self.generate.setEnabled(True)
        self.draw()

    @staticmethod
    def record_scope(ws, key, settings):
        # Preserve explicitly independent settings even when their current
        # values match the common ones. The layout itself owns actual values.
        ws.setdefault("version_scopes", {})[key] = dict(
            common=deepcopy(settings["all"]), independent=sorted(set(settings)-{"all"}))

    def generation_failures(self):
        key=self.history.currentData() or "empty"
        return self.project.workspace.get("generation_errors",{}).get(key,{})

    def next_failure(self):
        if self.busy():
            return
        failures = self.generation_failures()
        ids = sorted(int(i) for i in failures if 0 < int(i) <= len(self.boundaries))
        if not ids:
            return
        i = next((k for k in ids if k > self.region.currentIndex()), ids[0])
        self.pick_region(i)
        for view in (self.canvas, self.other):
            if i <= len(view.regions):
                view.mark(i)
                view.fitInView(view.regions[i-1].boundingRect(), Qt.KeepAspectRatio)
                view.scale(.85, .85)
        self.status.setText(f"第 {i} 区（失败区 {ids.index(i)+1}/{len(ids)}）· {failures[str(i)]} · 可单独生成该区")

    def finish_generation(self,layouts):
        if self.cancelled:
            return
        self.project.workspace.get("interrupted_batches", {}).pop(self.run_base or "empty", None)
        failed=self.job.failures
        errors={k:v for k,v in self.run_before.items() if int(k) not in self.run_ids}
        errors.update({str(i):msg for i,msg in failed.items()})
        if layouts!=self.layouts:
            self.accept_layout(layouts,errors)
        else:
            self.save_issues(self.project.workspace,self.run_base,errors)
        if not self.persist():
            return
        if failed:
            i=min(failed)
            self.region.setCurrentIndex(i)
            for view in (self.canvas,self.other):
                if i<=len(view.regions):
                    view.fitInView(view.regions[i-1].boundingRect(),Qt.KeepAspectRatio)
                    view.scale(.85,.85)
            self.status.setText(f"未完成 {len(errors)} 区，已定位第 {i} 区。{failed[i]} 区域管理可单独重试。")

    @staticmethod
    def save_issues(ws,key,errors):
        records=ws.setdefault("generation_errors",{})
        if errors:
            records[key or "empty"]=dict(errors)
            ws["pending_batch"]=dict(base=key,ids=sorted(map(int,errors)),errors=errors,changed_only=False)
        else:
            records.pop(key or "empty",None)
            ws["pending_batch"]=None

    def accept_layout(self, layouts, errors=None):
        if self.busy() and self.cancelled:
            return

        def commit(ws, key):
            ws.setdefault("versions", []).append(key)
            if self.busy():
                self.record_scope(ws, key, self.settings())
            ws.update(active_version=key, compare_version=None, pending_batch=None)
            if errors:
                self.save_issues(ws,key,errors)
            seed = self.run_seed if self.busy() else layouts[0]["request"]["seed"]
            ws["next_seed"] = max(ws.get("next_seed", 0), seed + 1)

        self.attach("layout", "铺装版本", json.dumps(layouts).encode(), commit)
        if self.busy() and self.run_region:
            self.region.setCurrentIndex(self.run_region)
        if len(layouts) < len(self.boundaries):
            self.status.setText("当前选区已保存。请点击未铺区域继续生成，补齐后可导出全图。")
            return
        errors = sum(len(layout.get("deviations") or []) for layout in layouts)
        self.status.setText(
            f"已生成，存在 {errors} 处未解析共享缝。仍可导出 DXF，请自行确认是否采用。"
            if errors else "已生成，切换版本可对比。导出使用当前显示版本。")

    def fit_views(self):
        self.canvas.fit()
        if not self.other.isHidden():
            self.other.fit()

    @staticmethod
    def version_title(label, layouts):
        faces = [face for item in layouts for face in item["faces"]]
        areas = dict.fromkeys("PMS", 0.)
        for face in faces:
            ring = face.get("net_ring") or face["ring"]
            x0, y0 = ring[0]
            areas[face["grade"]] += abs(sum((x-x0)*(v-y0)-(y-y0)*(u-x0)
                for (x,y),(u,v) in zip(ring, ring[1:])))
        total = sum(areas.values())
        shares = " / ".join(f"{v/total:.1%}" for v in areas.values()) if total else "—"
        styles = "、".join(dict.fromkeys(("自定义" if item["request"].get("custom_sha") else item["request"]["style"]) for item in layouts))
        return f"{label}  {styles}  {len(faces)} 块 · 大 / 中 / 小净面积 {shares}"

    def pending_count(self):
        settings = self.settings()
        pending = 0
        for item in self.layouts:
            config = settings.get(str(item["request"]["region"]), settings["all"])
            try:
                pending += planar.parameter_change(config, item) != "未改"
            except ValueError:
                pending += 1
        return pending

    def update_pending(self):
        if not self.layouts:
            return
        pending = self.pending_count()
        text = self.version_title("主版 · "+self.history.currentText(), self.layouts)
        if pending:
            text += f"  ·  {pending} 区参数待生成"
        self.primary_title.setText(text)

    def draw(self):
        if getattr(self, "loading", True):
            return
        key = self.history.currentData()
        self.layouts = json.loads(self.assets[key]) if key else []
        flags = [box.isChecked() for box in self.layers]
        if getattr(self,"pick_key",None)!=key:
            self.picks.clear()
        self.pick_key=key
        self.markers=[]
        self.canvas.draw(self.boundaries, self.layouts, flags)
        self.show_picks(self.picks)
        other = self.compare.currentData()
        if other == key or not key:
            self.compare.blockSignals(True)
            self.compare.setCurrentIndex(0)
            self.compare.blockSignals(False)
            other = None
        self.rollback.setEnabled(bool(key) and self.history.currentIndex() < self.history.count()-1 and not self.busy())
        self.rename.setEnabled(bool(key) and not self.busy())
        self.manage.setEnabled(bool(self.boundaries) and not self.busy())
        self.compare.setEnabled(bool(key) and self.history.count() > 2 and not self.busy())
        self.other.setVisible(bool(other))
        self.link_views.setVisible(bool(other))
        self.plans.setEnabled(self.history.count()>1 and not self.busy())
        self.other_title.setVisible(bool(other))
        self.primary_title.setVisible(bool(key))
        if key:
            self.update_pending()
        if other:
            reference = json.loads(self.assets[other])
            self.other.draw(self.boundaries, reference, flags)
            self.other_title.setText(self.version_title(self.compare.currentText(), reference))
        else:
            self.other.scene().clear()
        if self._view_keys != (key, other):
            self._view_keys = (key, other)
            QTimer.singleShot(0, self.fit_views)
        count = sum(len(item["faces"]) for item in self.layouts)
        errors = sum(len(item.get("deviations") or []) for item in self.layouts)
        self.mark_region()
        complete = not self.boundaries or len(self.layouts) == len(self.boundaries)
        self.export.setEnabled(bool(count) and complete)
        self.export.setToolTip("" if complete else "请补齐剩余区域后导出全图")
        self.reuse.setEnabled(bool(count) and complete and not self.busy())
        summary = f"{count} 块  ·  分缝偏差 {errors}  ·  二维试用，未作施工放行"
        if errors:
            issue = next(item["deviations"][0] for item in self.layouts if item["deviations"])
            x, y = issue.get("start_mm", [0, 0])
            summary += f"  ·  首处局部坐标 ({x:.0f}, {y:.0f}) mm" + ("，可导出，请自行确认" if complete else "")
        if any((layout.get("grade_distribution") or {}).get("passed") is False
               for layout in self.layouts):
            summary = "面积比例未达标  ·  " + summary
        scale_notes = []
        for layout in self.layouts:
            i = layout["request"]["region"]
            distribution = layout.get("grade_distribution") or {}
            if distribution.get("area_share"):
                shares = distribution["area_share"]
                actual = " / ".join(f"{shares[k]:.1%}" for k in "PMS")
                scale_notes.append(f"区域 {i}  大 / 中 / 小实际面积 {actual}")
            if layout.get("joint_widths_mm"):
                widths = layout["joint_widths_mm"]
                scale_notes.append(f"区域 {i}  缝宽 {min(widths):g}–{max(widths):g} mm  "
                                   f"石材净面积 {layout['net_area_mm2']/1e6:.3f} m²")
            scale = layout.get("scale")
            if not scale:
                continue
            length, width = scale["stock_mm"]
            x, y = scale["envelope_mm"]
            scale_notes.append(
                f"区域 {i}  最大板 {scale['largest']}  旋转后包络 {x:.1f}×{y:.1f} mm"
                f"  荒料 {length:g}×{width:g} mm  限制边余量 {scale['remaining_mm']:.1f} mm")
        self.result.setToolTip("\n".join(scale_notes))
        if len(self.layouts) == 1 and self.layouts[0].get("scale"):
            scale = self.layouts[0]["scale"]
            x, y = scale["envelope_mm"]
            summary = f"最大板 {x:.0f}×{y:.0f} mm  ·  " + summary
        if count and not complete:
            summary = f"已生成 {len(self.layouts)}/{len(self.boundaries)} 区 · 补齐后可导出全图 · " + summary
        self.result.setText(summary if count else "CAD 工作区")
        failures=self.generation_failures()
        grade_issues=[str(d["request"]["region"]) for d in self.layouts if d.get("grade_distribution",{}).get("passed") is False]
        if grade_issues:
            self.result.setText(self.result.text()+" · 面积比例待核 "+ "、".join(grade_issues))
        self.find_failure.setVisible(bool(failures))
        self.find_failure.setToolTip("依次放大失败区域，显示原因并选中该区")
        self.manage.setText(f"待重试 {len(failures)} 区" if failures else "区域管理")
        self.manage.setToolTip("\n".join(f"第 {k} 区 · {v}" for k,v in failures.items()))

    def export_file(self):
        errors = sum(len(item.get("deviations") or []) for item in self.layouts)
        pending = self.pending_count()
        rejected=self.generation_failures()
        grade_issues=[str(d["request"]["region"]) for d in self.layouts if d.get("grade_distribution",{}).get("passed") is False]
        if errors or pending or rejected or grade_issues:
            text = f"{pending} 区参数尚未生成，本次只导出画布主版。\n" if pending else ""
            if grade_issues:
                text+="第 "+"、".join(grade_issues)+" 区大小板面积比例未达标。\n"
            if rejected:
                text+="第 "+ "、".join(rejected)+" 区上次生成失败，只能导出保留的旧铺装。\n"
            if errors:
                text += f"当前版本有 {errors} 处未解析共享缝（分缝偏差）。\n"
            answer = QMessageBox.question(
                self, "确认导出当前主版",
                text + "\n"
                "仍要导出 DXF 吗？导出文件仅供设计核对与后续工序参考，"
                "不代表施工放行，请自行判断是否采用。",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if answer != QMessageBox.Yes:
                self.status.setText("已取消导出，未写入文件。")
                return
        name = QFileDialog.getSaveFileName(self, "导出铺装平面图", "铺装平面图.dxf", "铺装平面图 (*.dxf)")[0]
        if name:
            try:
                target = planar.dxf_destination(name)
                original = self.assets.get(self.project.workspace.get("cad"))
                if (original and target.is_file() and target.stat().st_size == len(original)
                        and target.read_bytes() == original):
                    raise ValueError("不能覆盖当前项目的原始 CAD，请另选文件名。")
                if target != Path(name) and target.exists():
                    if QMessageBox.question(self, "确认覆盖", f"{target.name} 已存在，是否覆盖？",
                                            QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                        self.status.setText("已取消导出，未写入文件。")
                        return
                report = planar.export_plan(self.raw, self.layouts, target)
                notes = list(report.get("warnings") or [])
                note = ("　".join(notes[:3]) + ("　……" if len(notes) > 3 else "")) if notes else ""
                self.status.setText(f"已导出主版 {len(self.layouts)} 区，共 {report['faces']} 块，图层、编号与围合回读通过。"
                                    + (note + "　" if note else "") + "仅供设计试用。")
            except Exception as exc:
                self.status.setText(f"导出失败：{exc}")

    def closeEvent(self, event):
        if self.busy() or not self.flush():
            event.ignore()
            self.status.setText("请等待生成完成或保存项目后关闭。")


class PlanCenter(QDialog):
    def __init__(self,w):
        super().__init__(w)
        self.w=w
        self.setWindowTitle("整图方案与版本对比")
        self.resize(1120,560)
        box=QVBoxLayout(self)
        self.names=QComboBox()
        self.names.setMinimumWidth(200)
        self.names.addItems(list(w.project.workspace.get("drawing_plans",{})))
        row(box,QLabel("整图方案"),self.names,button("保存当前整图",self.save),
            button("切换到方案",self.activate),button("重命名",self.rename),button("移除",self.remove))
        box.addWidget(QLabel("保存包含铺装、锁定板和面板参数。切换不重新生成。移除方案仍保留历史版本。"))
        self.left,self.right=QComboBox(),QComboBox()
        for i in range(1,w.history.count()):
            for combo in (self.left,self.right):
                combo.addItem(f"{i} · "+w.history.itemText(i),w.history.itemData(i))
        active=w.history.currentData() or self.left.itemData(self.left.count()-1)
        self.left.setCurrentIndex(self.left.findData(active))
        self.right.setCurrentIndex(max(0,self.right.findData(w.compare.currentData())))
        if self.right.currentData()==active and self.left.count()>1:
            self.right.setCurrentIndex((self.left.currentIndex()-1)%self.left.count())
        row(box,QLabel("主版"),self.left,button("交换",self.swap),QLabel("对比版"),self.right,
            button("并排查看",self.show_pair))
        self.table=QTableWidget(len(w.boundaries),7)
        self.table.setHorizontalHeaderLabels(["采用右侧","变化","主版 · 风格 / 块数 / 锁定","对比版 · 风格 / 块数 / 锁定","主版接缝","对比版接缝","指定来源（优先）"])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().hide()
        box.addWidget(self.table)
        self.note=QLabel()
        self.note.setWordWrap(True)
        box.addWidget(self.note)
        row(box,button("勾选所有变化区",self.select_changed),button("组合为新版",self.combine),
            button("关闭",self.reject))
        for combo in (self.left,self.right):
            combo.currentIndexChanged.connect(self.refresh)
        self.names.currentIndexChanged.connect(self.preview)
        self.refresh()

    def preview(self):
        item=self.w.project.workspace.get("drawing_plans",{}).get(self.names.currentText())
        if item:
            self.right.setCurrentIndex(self.right.findData(item["version"]))

    def refresh(self):
        a,b=[self.w.plan_data(c.currentData()) for c in (self.left,self.right)]
        self.changed=[]
        def label(d):
            if not d:
                return ["未生成","—"]
            req=d["request"]
            low=req.get("joint_mm",0)
            high=req.get("joint_max_mm",low)
            joint="密拼" if not low else f"{low:g} mm" if low==high else f"{low:g}–{high:g} mm"
            style="自定义" if req.get("custom_sha") else req["style"]
            return [f"{style} · {len(d['faces'])} 块 · 锁 {len(d.get('locked_stones',[]))}",joint]
        for i in range(1,self.table.rowCount()+1):
            x,y=a.get(i),b.get(i)
            reasons=[]
            for field,title in (("request","参数"),("faces","板面"),("seams","分缝"),("locked_stones","锁定")):
                if (x or {}).get(field)!=(y or {}).get(field):
                    reasons.append(title)
            if y and reasons:
                self.changed.append(i)
            l,j=label(x)
            r,k=label(y)
            for col,text in enumerate((f"第 {i} 区","、".join(reasons) or "相同",l,r,j,k)):
                cell=QTableWidgetItem(text)
                if col==0:
                    if i in self.changed:
                        cell.setCheckState(Qt.Unchecked)
                    else:
                        cell.setFlags(Qt.NoItemFlags)
                self.table.setItem(i-1,col,cell)
            choice=QComboBox()
            choice.addItem("按左侧勾选",None)
            for k in range(self.left.count()):
                if k!=self.left.currentIndex():
                    choice.addItem(self.left.itemText(k),self.left.itemData(k))
            choice.setMaximumWidth(190)
            self.table.setCellWidget(i-1,6,choice)
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setStretchLastSection(True)
        self.note.setText(f"{len(self.changed)} 个变化区可采用对比版。可逐区指定不同来源，未选择的区域保留主版。切换对比将重置选择。")

    def select_changed(self):
        for i in self.changed:
            self.table.item(i-1,0).setCheckState(Qt.Checked)

    def swap(self):
        a,b=self.left.currentIndex(),self.right.currentIndex()
        self.left.setCurrentIndex(b)
        self.right.setCurrentIndex(a)

    def show_pair(self):
        a,b=self.left.currentData(),self.right.currentData()
        if a==b:
            self.note.setText("请选择不同版本。")
            return
        self.w.history.setCurrentIndex(self.w.history.findData(a))
        self.w.compare.setCurrentIndex(self.w.compare.findData(b))
        self.accept()

    def combine(self):
        try:
            sources={i:self.right.currentData() for i in self.changed
                     if self.table.item(i-1,0).checkState()==Qt.Checked}
            for row in range(self.table.rowCount()):
                key=self.table.cellWidget(row,6).currentData()
                if key:
                    sources[row+1]=key
            self.w.combine_sources(self.left.currentData(),sources)
            self.accept()
        except (ValueError,KeyError) as e:
            self.note.setText(str(e))

    def activate(self):
        if not self.names.currentText():
            self.note.setText("请先保存一个整图方案。")
            return
        try:
            self.w.activate_plan(self.names.currentText(),self.left.currentData())
            self.accept()
        except (ValueError,KeyError) as e:
            self.note.setText(str(e))

    def save(self):
        name,ok=QInputDialog.getText(self,"保存当前整图","方案名称")
        if ok:
            try:
                self.w.save_plan(name)
                self.names.addItem(name.strip())
                self.names.setCurrentText(name.strip())
                self.note.setText("已保存到当前项目。")
            except ValueError as e:
                self.note.setText(str(e))

    def rename(self):
        current=self.names.currentText()
        if current:
            name,ok=QInputDialog.getText(self,"重命名","方案名称",text=current)
            name=name.strip()
            if ok and name!=current:
                if not name or len(name)>30 or self.names.findText(name)>=0:
                    self.note.setText("名称为空、过长或已存在。")
                    return
                def action(p):
                    bank=p.workspace["drawing_plans"]
                    bank[name]=bank.pop(current)
                self.w.change("重命名整图方案",action)
                self.names.setItemText(self.names.currentIndex(),name)

    def remove(self):
        name=self.names.currentText()
        if name and QMessageBox.question(self,"移除整图方案",f"移除「{name}」？历史铺装仍保留。")==QMessageBox.Yes:
            self.w.change("移除整图方案",lambda p:p.workspace["drawing_plans"].pop(name))
            self.names.removeItem(self.names.currentIndex())


class RegionManager(QDialog):
    def __init__(self, workbench):
        super().__init__(workbench)
        self.w = workbench
        self.setWindowTitle("区域管理")
        self.resize(1120, 520)
        box = QVBoxLayout(self)
        self.generated = {v["request"]["region"]: v for v in workbench.layouts}
        self.ids = tuple(range(1, len(workbench.boundaries)+1))
        self.missing = tuple(i for i in self.ids if i not in self.generated)
        current = workbench.region.currentIndex()
        box.addWidget(QLabel(f"主版已生成 {len(self.generated)}/{len(self.ids)} 区    ·    双击定位区域    ·    整套套用来源为{workbench.region.currentText()}"))
        self.groups = QComboBox()
        self.groups.setMaximumWidth(200)
        self.groups.addItems(sorted(workbench.project.workspace.get("region_groups", {})))
        self.pick_group = button("勾选组", self.load_group)
        self.remove_group = button("删除组", self.delete_group)
        self.pick_group.setEnabled(bool(self.groups.count()))
        self.remove_group.setEnabled(bool(self.groups.count()))
        row(box, button("全选", lambda: self.select(self.ids)),
            button("仅选未生成", lambda: self.select(self.missing)),
            button("清空选择", lambda: self.select(())),
            button("排除锁定区", self.exclude_locked),
            self.groups, self.pick_group, button("保存勾选组", self.save_group), self.remove_group)
        self.presets = QComboBox()
        for name, config in sorted(workbench.project.workspace.get("presets", {}).items()):
            if "settings" not in config:
                self.presets.addItem(name)
        self.assign = button("套用到勾选区", self.assign_preset)
        self.assign.setToolTip("使用项目方案库中的单套方案，保留其他区域的独立设置")
        self.summary = QLabel()
        if self.presets.count():
            row(box, QLabel("项目单套方案"), self.presets, self.assign)
        else:
            self.presets.hide()
            self.assign.hide()
        box.addWidget(self.summary)
        labels = ["区域", "面积 m²", "孔洞", "参数", "意向", "荒料 mm", "接缝 mm", "尺度", "分布", "保持", "主版大/中/小 %", "主版板数", "分缝偏差", "待应用"]
        self.table = QTableWidget(len(self.ids), len(labels))
        self.table.setHorizontalHeaderLabels(labels)
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.cellDoubleClicked.connect(self.locate)
        box.addWidget(self.table)
        box.addWidget(QLabel("参数修改后需重新生成才生效。成功区保存为一个新版本，失败区和未选区保留原版。"))
        self.fields={}
        for label,keys in [("意向",("style","custom_sha")),("荒料",("size",)),
                           ("尺度",("stone_scale",)),("比例",("area_mix",)),
                           ("分布",("placement",)),("保持",("fidelity",)),("接缝",planar.JOINT_KEYS)]:
            self.fields[keys]=QCheckBox(label)
        self.source=QComboBox()
        self.source.addItem("共用",0)
        for i in self.ids:
            self.source.addItem(f"第 {i} 区",i)
        self.source.setCurrentIndex(max(0,current))
        self.source.setToolTip("只复制右侧勾选项，保留目标区域的其他参数。应用变化时将同时处理目标区已有的待生成修改。")
        row(box,QLabel("复制自"),self.source,*self.fields.values(),
            button("仅套用勾选项",self.partial_apply_only),
            button("套用并更新变化区",lambda:self.partial_apply(True)))
        self.apply = button("勾选区套用当前参数", lambda: self.configure(False))
        self.reset = button("勾选区恢复共用", lambda: self.configure(True))
        self.update_selected = button("应用勾选区变化", lambda: self.submit(self.selected(), True))
        self.update_selected.setToolTip("未生成区补铺，仅调缝时保留原排板，其他参数变化重排，未变区跳过")
        self.run = button("生成勾选区", lambda: self.submit(self.selected()))
        self.fill = button("补齐未生成区域", lambda: self.submit(self.missing))
        self.fill.setEnabled(bool(self.missing))
        row(box, self.apply, self.reset, self.update_selected, self.run, self.fill, button("关闭", self.reject))
        self.repack=button("批量重排勾选区",self.submit_repack)
        self.retry_info=QLabel("有锁定板的区域沿用原参数从空白重排，其余区域按当前参数生成。失败区保留原状。")
        self.retry_info.setWordWrap(True)
        self.locked_ids=tuple(i for i,d in self.generated.items() if d.get("locked_stones"))
        locked_only=button("只选有锁定板的区",lambda:self.select(self.locked_ids))
        locked_only.setEnabled(bool(self.locked_ids))
        self.precheck=button("预检勾选区",self.check_selected)
        row(box,locked_only,self.precheck,self.repack,self.retry_info)
        self.table.itemChanged.connect(self.update_actions)
        pending = workbench.project.workspace.get("pending_batch") or {}
        retry = pending.get("ids") if pending.get("base") == workbench.history.currentData() else None
        failures={k:v for k,v in workbench.generation_failures().items() if k in {str(i) for i in self.ids}}
        self.refresh(retry or tuple(map(int,failures)) or ((current,) if current else self.missing or self.ids))
        interrupted = workbench.interrupted_batch()
        if interrupted:
            def resume():
                self.accept()
                workbench.start(resume=True)
            self.resume_button = button(
                f"继续上次生成（已完成 {len(interrupted['completed'])}/{len(interrupted['ids'])} 区）", resume)
            self.resume_button.setToolTip("按原批次选区、参数及种子继续，保留已完成区域。")
            def restore_parameters():
                def apply(project):
                    settings = project.workspace["settings"]
                    settings.update(deepcopy(interrupted["configs"]))
                workbench.change("恢复中断批次选区参数", apply)
                workbench.refresh()
                self.refresh(interrupted["ids"])
            row(box, self.resume_button, button("恢复上次批次参数", restore_parameters))
        if failures and not pending.get("repack"):
            self.retry_region=QComboBox()
            for k in sorted(failures,key=int):
                self.retry_region.addItem(f"第 {k} 区",int(k))
                cell=self.table.item(int(k)-1,self.table.columnCount()-1)
                cell.setText("待重试")
                cell.setToolTip(failures[k])
            self.reason=QLabel()
            self.reason.setWordWrap(True)
            def reason():
                self.reason.setText(failures[str(self.retry_region.currentData())])
                self.table.selectRow(self.retry_region.currentData()-1)
            self.retry_region.currentIndexChanged.connect(reason)
            reason()
            row(box,self.retry_region,button("定位失败区",lambda:self.locate(self.retry_region.currentData()-1,0)),
                button("只重试此区",self.retry_one),
                button("仅勾选失败区",lambda:self.select(tuple(map(int,failures)))))
            box.addWidget(self.reason)
            return
        if retry:
            if pending.get("repack"):
                for i in retry:
                    error=pending.get("errors",{}).get(str(i),"未完成")
                    cell=self.table.item(i-1,self.table.columnCount()-1)
                    cell.setText("待重试")
                    cell.setToolTip(error)
                self.retry_info.setText("已勾选未完成区域。悬停在“待重试”查看原因。")
                return
            mode = "应用勾选区变化" if pending.get("changed_only") else "生成勾选区"
            self.summary.setText(f"上次未完成，已恢复选择。检查参数后点击「{mode}」。")

    def retry_one(self):
        i=self.retry_region.currentData()
        errors=self.w.generation_failures()
        self.submit([i],errors.get(str(i),"").startswith("调缝失败"))

    def check_selected(self):
        settings=self.w.settings()
        images={sha256(self.w.assets[a.asset_id]).hexdigest():self.w.assets[a.asset_id]
                for a in self.w.project.source_assets.values() if a.kind=="reference"}
        blocked=[]
        for i in self.selected():
            config=settings.get(str(i),settings["all"])
            item=self.table.item(i-1,0)
            try:
                info=planar.region_preflight(self.w.boundaries[i-1],config,images)
                if i in self.locked_ids:
                    raise ValueError("有锁定板，请用保留锁定板重排。")
                features="、".join(info["features"]) or "常规"
                item.setText(f"第 {i} 区 · {features}")
                item.setToolTip(f"净面积 {info['area_mm2']/1e6:.3f} m²，外包短边 {info['span_mm']:.1f} mm")
            except ValueError as exc:
                blocked.append(f"第 {i} 区 {exc}")
                item.setText(f"第 {i} 区 · 待处理")
                item.setToolTip(str(exc))
        self.table.resizeColumnToContents(0)
        self.retry_info.setText(("；".join(blocked[:3])+" 双击表中区域定位。") if blocked else
                                f"{len(self.selected())} 区通过输入预检，实际铺装仍须几何及面积复核。")

    def refresh(self, selected):
        settings = self.w.settings()
        self.table.blockSignals(True)
        for i, r in enumerate(self.w.boundaries, 1):
            c = settings.get(str(i), settings["all"])
            result = self.generated.get(i)
            width = c.get("joint_mm", 0)
            high = c.get("joint_max_mm", width)
            seam = f"{width:g}–{high:g}" if high > width else (f"{width:g}" if width else "密拼")
            try:
                action = planar.parameter_change(c, result)
            except ValueError:
                action = "参数无效"
            def label(box, key, default):
                return box.itemText(box.findData(c.get(key, default)))
            shares = ((result or {}).get("grade_distribution") or {}).get("area_share")
            values = [i, round((r["outer_area_mm2"]-r["hole_area_mm2"])/1e6, 3),
                      len(r["paths"])-1, "独立" if str(i) in settings else "共用",
                      "自定义" if c.get("custom_sha") else c["style"],
                      "%g × %g" % tuple(c["size"]), seam,
                      label(self.w.stone_scale, "stone_scale", "standard"),
                      label(self.w.placement, "placement", "reference"),
                      label(self.w.fidelity, "fidelity", "balanced"),
                      "/".join(f"{shares[k]*100:.1f}" for k in "PMS") if shares else "—",
                      len(result["faces"]) if result else "未生成",
                      len(result.get("deviations") or []) if result else "—", action]
            for col, value in enumerate(values):
                self.table.setItem(i-1, col, QTableWidgetItem(str(value)))
            self.table.item(i-1, 9).setToolTip("目标面积比例 · " + label(self.w.area_mix, "area_mix", "reference"))
        self.select(selected)
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setStretchLastSection(True)

    def select(self, ids):
        self.table.blockSignals(True)
        for i in self.ids:
            self.table.item(i-1, 0).setCheckState(Qt.Checked if i in ids else Qt.Unchecked)
        self.table.blockSignals(False)
        self.update_actions()

    def selected(self):
        return tuple(i for i in self.ids if self.table.item(i-1, 0).checkState() == Qt.Checked)

    def update_actions(self):
        ids = self.selected()
        n = len(ids)
        actions = [self.table.item(i-1, self.table.columnCount()-1).text() for i in ids]
        self.summary.setText("勾选区  ·  " + "    ".join(
            f"{key} {actions.count(key)}" for key in ("未生成", "重排", "调缝", "未改", "参数无效")))
        self.precheck.setEnabled(bool(n))
        self.repack.setEnabled(bool(n))
        self.repack.setText(f"批量重排 {n} 区（含锁定 {len(set(ids)&set(self.locked_ids))} 区）")
        self.assign.setEnabled(bool(n and self.presets.count()))
        self.run.setText(f"生成勾选区（{n}）")
        for b in (self.run, self.update_selected, self.apply, self.reset):
            b.setEnabled(bool(n))

    def exclude_locked(self):
        self.select(tuple(i for i in self.selected() if i not in self.locked_ids))

    def save_group(self):
        ids = self.selected()
        if not ids:
            self.summary.setText("请先勾选区域。")
            return
        name, ok = QInputDialog.getText(self, "保存勾选组", "名称（只保存区域编号，不修改参数）")
        if not ok:
            return
        name = name.strip()
        if not name or len(name)>30 or self.groups.findText(name)>=0:
            self.summary.setText("组名应唯一，长度为 1 至 30 字。")
            return
        self.w.change("保存勾选组", lambda p: p.workspace.setdefault("region_groups", {}).update({name:list(ids)}))
        self.groups.addItem(name)
        self.groups.setCurrentText(name)
        self.pick_group.setEnabled(True)
        self.remove_group.setEnabled(True)

    def load_group(self):
        groups = self.w.project.workspace.get("region_groups", {})
        self.select(groups[self.groups.currentText()])

    def delete_group(self):
        name = self.groups.currentText()
        if QMessageBox.question(self, "删除勾选组", f"删除「{name}」？区域和铺装将保留。") != QMessageBox.Yes:
            return
        self.w.change("删除勾选组", lambda p: p.workspace["region_groups"].pop(name))
        self.groups.removeItem(self.groups.currentIndex())
        self.pick_group.setEnabled(bool(self.groups.count()))
        self.remove_group.setEnabled(bool(self.groups.count()))

    def assign_preset(self):
        name = self.presets.currentText()
        try:
            config = self.w.apply_config(self.w.project.workspace["presets"][name])
        except (KeyError, TypeError, ValueError) as exc:
            self.summary.setText(f"方案无效。{exc}")
            return
        self.configure(False, config)

    def partial_apply_only(self):
        self.partial_apply(False)

    def partial_apply(self,run):
        ids=self.selected()
        keys=[k for group,box in self.fields.items() if box.isChecked() for k in group]
        if not ids or not keys:
            self.summary.setText("请勾选目标区域和要复制的参数项。")
            return
        settings=deepcopy(self.w.settings())
        try:
            source=self.w.apply_config(settings.get(str(self.source.currentData()),settings["all"]))
            changed=[]
            for i in ids:
                config=deepcopy(settings.get(str(i),settings["all"]))
                for k in keys:
                    config.pop(k,None)
                    if k in source:
                        config[k]=deepcopy(source[k])
                settings[str(i)]=self.w.apply_config(config)
                if planar.parameter_change(settings[str(i)],self.generated.get(i))!="未改":
                    changed.append(i)
            if run:
                planar.guard_locks(self.w.layouts,changed)
        except (ValueError,KeyError,TypeError) as exc:
            self.summary.setText(str(exc))
            return
        if settings!=self.w.settings():
            self.w.change("批量套用指定参数",lambda p:p.workspace.update(settings=settings))
            self.w.sync()
        self.refresh(ids)
        if run and changed:
            self.submit(changed,True)
        else:
            self.summary.setText(f"已套用 {len(ids)} 区，其中 {len(changed)} 区需要生成。")

    def configure(self, reset, config=None):
        settings = deepcopy(self.w.settings())
        if config is None:
            config = settings.get(str(self.w.region.currentIndex()), settings["all"])
        ids = self.selected()
        for i in ids:
            if reset:
                settings.pop(str(i), None)
            else:
                settings[str(i)] = deepcopy(config)
        self.w.change("批量设置区域", lambda p: p.workspace.update(settings=settings))
        self.w.sync()
        self.refresh(ids)

    def locate(self, index, column):
        self.accept()
        self.w.pick_region(index+1)
        for view in (self.w.canvas, self.w.other):
            if index < len(view.regions):
                view.fitInView(view.regions[index].boundingRect(), Qt.KeepAspectRatio)
                view.scale(.85, .85)

    def submit_repack(self):
        ids=self.selected()
        self.accept()
        self.w.start_repack(ids)

    def submit(self, ids, changed_only=False):
        self.accept()
        self.w.start(selected=ids, changed_only=changed_only)


class PresetLibrary(QDialog):
    def __init__(self, workbench):
        super().__init__(workbench)
        self.w = workbench
        self.setWindowTitle("项目方案库")
        self.resize(590, 260)
        box = QVBoxLayout(self)
        box.addWidget(QLabel("当前 · " + workbench.region.currentText() +
                             "    切换只更新参数，生成后才改变铺装。"))
        self.names = QComboBox()
        self.names.currentIndexChanged.connect(self.describe)
        box.addWidget(self.names)
        self.details = QLabel()
        self.details.setWordWrap(True)
        self.preview = QLabel()
        self.preview.setFixedSize(106, 86)
        self.preview.setAlignment(Qt.AlignCenter)
        row(box, self.preview, self.details)
        self.message = QLabel()
        box.addWidget(self.message)
        self.rename = button("重命名", lambda: self.save(True))
        self.remove = button("删除", self.delete)
        self.use = button("切换到方案", self.activate)
        row(box, button("从其他项目导入方案", self.import_project))
        row(box, button("另存当前参数", lambda: self.save(False)), self.rename,
            self.remove, self.use, button("关闭", self.reject))
        self.reload()

    def import_project(self):
        path = QFileDialog.getOpenFileName(self, "导入项目方案", "", "项目 (*.nssproj)")[0]
        if not path:
            return
        try:
            source, files, warnings = project_store.open_project(path)
            if warnings:
                raise ValueError("来源项目资产不完整")
            options = {}
            def add(label, config):
                title = label
                suffix = 2
                while title in options:
                    title = f"{label} ({suffix})"
                    suffix += 1
                options[title] = config
            # Never transfer region IDs or geometry to an unrelated drawing.
            for name, entry in source.workspace.get("presets", {}).items():
                if "settings" in entry:
                    for region, config in entry["settings"].items():
                        add(name + (" · 共用" if region == "all" else f" · 区域 {region}"), config)
                else:
                    add(name, entry)
            for region, config in source.workspace.get("settings", {}).items():
                add("当前共用" if region == "all" else f"当前区域 {region}", config)
            if not options:
                raise ValueError("来源项目没有保存参数")
            name, ok = QInputDialog.getItem(self, "导入单套方案", "只复制参数和对应原图", list(options), 0, False)
            if not ok:
                return
            data = options[name]
            digest = data.get("custom_sha")
            image = None
            if digest and self.w.library.findData(digest) < 0:
                for asset in source.source_assets.values():
                    if asset.kind == "reference":
                        raw = files[asset.asset_id]
                        if sha256(raw).hexdigest() == digest and QPixmap().loadFromData(raw):
                            image = (asset.name, raw)
                            break
                if image is None:
                    raise ValueError("缺少对应原图或原图损坏")
            config = self.w.apply_config(data, [digest] if image else ())
            bank = self.presets()
            title = name[:30]
            suffix = 2
            while title in bank and bank[title] != config:
                tail = f" ({suffix})"
                title = name[:30-len(tail)] + tail
                suffix += 1
            def add_to_bank(project):
                if image:
                    filename, raw = image
                    key = new_id("FILE")
                    self.w.assets[key] = raw
                    project.source_assets[key] = SourceAsset(key, "reference", filename, digest,
                                                             len(raw), f"model/{key}.bin")
                project.workspace.setdefault("presets", {})[title] = config
            index = self.w.region.currentIndex()
            self.w.change("跨项目导入方案", add_to_bank)
            if image:
                self.w.refresh()
                self.w.region.setCurrentIndex(index)
            self.reload(title)
            self.message.setText("已加入项目方案库。点击切换到方案后应用参数。")
        except Exception as exc:
            self.message.setText(f"导入失败。{exc}")

    def presets(self):
        return self.w.project.workspace.get("presets", {})

    def reload(self, name=""):
        self.names.blockSignals(True)
        self.names.clear()
        self.names.addItems(sorted(self.presets()))
        if name:
            self.names.setCurrentText(name)
        self.names.blockSignals(False)
        self.describe()

    def describe(self):
        self.message.clear()
        self.preview.clear()
        data = self.presets().get(self.names.currentText())
        for b in (self.rename, self.remove, self.use):
            b.setEnabled(bool(data))
        if not data:
            self.details.setText("暂无方案。另存当前参数后，可随项目一起保存和重新打开。")
            return
        if "settings" in data:
            scope = f"全图 · 替换全部设置，含 {len(data['settings'])-1} 个独立区域"
            data = data["settings"]["all"]
        else:
            scope = "单套 · 应用到当前区域，其他独立区域不变"
        try:
            data = self.w.apply_config(data)
        except (KeyError, ValueError, TypeError) as exc:
            self.details.setText(f"方案参数无效。{exc}")
            self.use.setEnabled(False)
            return
        def label(combo, key, default):
            return combo.itemText(combo.findData(data.get(key, default)))
        style = data["style"]
        if data.get("custom_sha"):
            style += " · " + label(self.w.library, "custom_sha", "")
            icon = self.w.library.itemIcon(self.w.library.findData(data["custom_sha"]))
        else:
            icon = self.w.cards[style].icon()
        self.preview.setPixmap(icon.pixmap(104, 84))
        width = f"{data['joint_mm']:g}"
        if data["joint_mode"] == "variable":
            width += f"–{data['joint_max_mm']:g}"
        self.details.setText(scope + "\n" + "  ·  ".join([
            style, "%g × %g mm" % tuple(data["size"]),
            label(self.w.stone_scale, "stone_scale", "standard"),
            label(self.w.area_mix, "area_mix", "reference"),
            label(self.w.placement, "placement", "reference"),
            label(self.w.fidelity, "fidelity", "balanced"),
            label(self.w.joint, "joint_mode", "tight") + (" " + width + " mm" if data["joint_mm"] else "")]))

    def save(self, rename):
        old = self.names.currentText()
        name, ok = QInputDialog.getText(self, "项目方案", "名称（最多 30 字）", text=old if rename else "")
        name = name.strip()
        if not ok or (rename and name == old):
            return
        bank = deepcopy(self.presets())
        if not name or len(name) > 30 or name in bank:
            self.message.setText("请输入不重复的名称，最多 30 字。")
            return
        try:
            bank[name] = bank.pop(old) if rename else self.w.snapshot_preset(
                full=bool(self.w.raw and not self.w.region.currentIndex()))
        except ValueError as exc:
            self.message.setText(str(exc))
            return
        self.w.change("项目方案命名", lambda p: p.workspace.update(presets=bank))
        self.reload(name)

    def delete(self):
        name = self.names.currentText()
        if QMessageBox.question(self, "删除项目方案", f"删除「{name}」？已有铺装版本将保留。") == QMessageBox.Yes:
            self.w.change("删除项目方案", lambda p: p.workspace["presets"].pop(name))
            self.reload()

    def activate(self):
        try:
            self.w.install_preset(self.presets()[self.names.currentText()])
        except (KeyError, TypeError, ValueError) as exc:
            self.message.setText(str(exc))
            return
        self.accept()


class EntityPreview(QGraphicsView):
    picked = Signal(str)

    def __init__(self, raw):
        from io import BytesIO
        from ezdxf.recover import read
        from ezdxf.path import make_path
        from shapely.geometry import LineString
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setMinimumWidth(410)
        self.setRenderHint(QPainter.Antialiasing)
        self.paths = []
        self.missing = []
        doc, _ = read(BytesIO(raw))
        for e in doc.modelspace():
            if e.dxftype() in ("TEXT", "MTEXT", "DIMENSION", "LEADER", "MULTILEADER"):
                continue
            try:
                parts = planar._block_parts(e) if e.dxftype() == "INSERT" else [e]
                for part in parts:
                    if part.dxftype() in ("TEXT", "MTEXT", "DIMENSION", "LEADER", "MULTILEADER"):
                        continue
                    # Approximation only for picking. Import always reads original entities.
                    pts = [(v.x, -v.y) for v in make_path(part).flattening(.2)]
                    if len(pts) < 2:
                        raise ValueError("empty path")
                    path = QPainterPath()
                    path.moveTo(*pts[0])
                    for point in pts[1:]:
                        path.lineTo(*point)
                    item = self.scene().addPath(path)
                    inner = planar.BLOCK_LAYER + part.dxf.layer if e.dxftype()=="INSERT" else ""
                    item.setData(1, inner)
                    item.setToolTip(f"{e.dxf.layer} · {e.dxftype()} #{e.dxf.handle} {inner}")
                    self.paths.append((e.dxf.layer, e.dxf.handle, item, LineString(pts)))
            except Exception:
                self.missing.append(f"{e.dxftype()} #{e.dxf.handle}")
        self.active = set()

    def update_selection(self, layers, excluded):
        self.active = set(layers)
        for layer, handle, item, _ in self.paths:
            chosen = layer in self.active or item.data(1) in self.active
            color = "#bbc5cc" if not chosen else "#c23c26" if handle in excluded else "#007968"
            pen = QPen(QColor(color), 2 if chosen else 1)
            pen.setCosmetic(True)
            if chosen and handle in excluded:
                pen.setStyle(Qt.DashLine)
            item.setPen(pen)
            item.setZValue(int(chosen))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fitInView(self.scene().itemsBoundingRect(), Qt.KeepAspectRatio)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            from shapely.geometry import Point
            pos = self.mapToScene(event.position().toPoint())
            pt = Point(pos.x(), pos.y())
            hits = [(line.distance(pt), handle) for layer, handle, item, line in self.paths
                    if layer in self.active or item.data(1) in self.active]
            if hits:
                distance, handle = min(hits)
                if distance * self.transform().m11() <= 6:
                    self.picked.emit(handle)
                    return
        super().mousePressEvent(event)


class LayerPicker(QDialog):
    def __init__(self, parent, raw):
        super().__init__(parent)
        self.raw = raw
        self.setWindowTitle("按图层导入 CAD")
        self.resize(1030, 550)
        box = QVBoxLayout(self)
        box.addWidget(QLabel("勾选完整的外边界和孔洞图层。未选图层仍保留在项目原件中。"))
        layers = planar.drawing_layers(raw)
        self.table = QTableWidget(len(layers), 2)
        self.table.setHorizontalHeaderLabels(["边界图层", "实体类型及数量"])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        for i, (layer, counts) in enumerate(sorted(layers.items())):
            name = QTableWidgetItem(layer)
            name.setToolTip(layer)
            name.setCheckState(Qt.Unchecked)
            self.table.setItem(i, 0, name)
            summary = "  ".join(f"{kind} × {count}" for kind, count in sorted(counts.items()))
            self.table.setItem(i, 1, QTableWidgetItem(summary))
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setColumnWidth(0, max(240, self.table.columnWidth(0)+28))
        self.preview = EntityPreview(raw)
        row(box, self.table, self.preview)
        box.addWidget(QLabel("勾选图层后点击绿线排除辅助实体，再点红虚线恢复。选外层包含整块；仅选“图块内”可筛分内部图层。点选排除仍按整块，请保留孔洞。"))
        self.omit = QLineEdit()
        self.omit.setPlaceholderText("可输入实体编号，用空格或逗号分隔")
        row(box, QLabel("排除编号"), self.omit, button("全部恢复", self.omit.clear))
        if self.preview.missing:
            label = QLabel("未能预览，仍参与检查 · " + "、".join(self.preview.missing[:6]))
            label.setWordWrap(True)
            box.addWidget(label)
        self.preview.picked.connect(self.toggle_handle)
        self.omit.textChanged.connect(self.invalidate)
        self.preview.update_selection([], set())
        self.note = QLabel("请先勾选图层，再检查区域和孔洞数量。")
        self.note.setWordWrap(True)
        self.note.setTextFormat(Qt.PlainText)
        self.note.setTextInteractionFlags(Qt.TextSelectableByMouse)
        box.addWidget(self.note)
        self.confirm = button("导入已检查区域", self.accept)
        self.confirm.setEnabled(False)
        self.table.itemChanged.connect(self.invalidate)
        row(box, button("检查边界", self.check), self.confirm, button("取消", self.reject))

    def selected(self):
        items = (self.table.item(i, 0) for i in range(self.table.rowCount()))
        return [item.text() for item in items if item.checkState() == Qt.Checked]

    def excluded(self):
        text = self.omit.text().upper().replace("，", " ").replace(",", " ")
        return {word.removeprefix("#") for word in text.split()}

    def toggle_handle(self, handle):
        self.omit.setText(" ".join(sorted(self.excluded() ^ {handle})))

    def invalidate(self):
        self.preview.update_selection(self.selected(), self.excluded())
        self.confirm.setEnabled(False)
        self.note.setText("选择已改变，请重新检查。")

    def check(self):
        self.confirm.setEnabled(False)
        try:
            regions = planar.inspect(planar.calculation_view(self.raw, True, layers=self.selected(), excluded=self.excluded()))
            holes = sum(len(r["hole_loops"]) for r in regions)
            area = sum(r["outer_area_mm2"] - r["hole_area_mm2"] for r in regions)
            self.note.setText(f"{len(regions)} 个区域 · {holes} 个孔洞 · 净面积 {area/1e6:.3f} m²")
            self.confirm.setEnabled(True)
        except Exception as exc:
            self.note.setText(f"边界检查失败。{exc}")


class RecentProjects(QDialog):
    def __init__(self, workbench):
        super().__init__(workbench)
        self.w = workbench
        self.setWindowTitle("最近项目与异常恢复")
        self.resize(790, 410)
        box = QVBoxLayout(self)
        box.addWidget(QLabel("双击打开。备份和中断快照通过完整性校验后，将作为独立副本打开。"))
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["来源", "修改时间", "项目文件"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.cellDoubleClicked.connect(self.activate)
        box.addWidget(self.table)
        self.message = QLabel()
        self.message.setWordWrap(True)
        box.addWidget(self.message)
        row(box, button("查找项目及备份", self.browse),
            button("打开所选", lambda: self.activate(self.table.currentRow())), button("关闭", self.reject))
        self.entries = []
        paths = ([workbench.path] if workbench.path else []) + workbench.recent_paths()
        self.populate(paths)

    def populate(self, paths):
        from datetime import datetime
        self.table.setRowCount(0)
        self.entries.clear()
        for target in dict.fromkeys(paths):
            edits=list(edit_recovery_files(target))
            for suffix, label in edits+[("", "项目"), (".bak", "上次备份"),
                                  (".autosave.nssproj", "自动快照"), (".writing.zip", "中断快照")]:
                path = Path(str(target)+suffix)
                try:
                    stamp = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                except OSError:
                    continue
                index = len(self.entries)
                self.entries.append((path, bool(suffix)))
                self.table.insertRow(index)
                for col, value in enumerate([label, stamp, str(path)]):
                    item = QTableWidgetItem(value)
                    item.setToolTip(value)
                    self.table.setItem(index, col, item)
        self.table.resizeColumnsToContents()
        if self.entries:
            self.table.selectRow(0)
        self.message.setText("请选择项目或恢复点。" if self.entries else "暂无记录，可手动查找项目或备份。")

    def browse(self):
        name = QFileDialog.getOpenFileName(self, "查找项目及备份", "",
            "项目及恢复点 (*.nssproj *.nssproj.bak *.writing.zip)")[0]
        if name:
            if ".pending-" in name and name.lower().endswith(".writing.zip"):
                selected = Path(name)
                self.populate([Path(name.rsplit(".pending-",1)[0])])
                if (selected, True) in self.entries:
                    self.table.selectRow(self.entries.index((selected, True)))
                return
            for suffix in (".writing.zip", ".bak", ".autosave.nssproj"):
                if name.lower().endswith(suffix):
                    name = name[:-len(suffix)]
                    break
            self.populate([Path(name)])

    def activate(self, index, column=0):
        if index < 0:
            return
        path, recover = self.entries[index]
        if self.w.open_path(path, recover):
            self.accept()
        else:
            self.message.setText(self.w.status.text())

class GeometryJob(Job):
    def run(self):
        try:
            self.ready.emit(planar.edit_stone(*self.args, cancelled=self.isInterruptionRequested))
        except Exception as exc:
            self.status.emit(str(exc))


class DragView(Canvas):
    def __init__(self, editor):
        super().__init__()
        self.editor=editor
        self.anchor=None

    def world(self,event):
        q=self.mapToScene(event.position().toPoint())
        return [q.x(),-q.y()]

    def mousePressEvent(self,event):
        if event.button()==Qt.LeftButton and not event.modifiers() and not self.editor.job:
            self.anchor=self.editor.begin(self.world(event))
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self,event):
        if self.anchor is not None:
            self.editor.draft(self.anchor,self.world(event))
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self,event):
        if self.anchor is not None and event.button()==Qt.LeftButton:
            start,self.anchor=self.anchor,None
            self.editor.submit(start,self.world(event))
            event.accept()
            return
        super().mouseReleaseEvent(event)


class GeometryDialog(QDialog):
    def __init__(self,parent,data,names):
        super().__init__(parent)
        planar.engine_path()
        from selection_geometry import vertices
        self.setWindowTitle("石板几何编辑")
        self.resize(1100,650)
        self.data=data
        self.names=sorted(names)
        self.nodes=vertices(data,names)
        self.members={f["number"]:f for f in data["faces"] if f["number"] in names}
        self.job=self.candidate=None
        self.cancelling=False
        box=QVBoxLayout(self)
        self.mode=QComboBox()
        self.mode.addItem("拖动共享节点","node")
        self.mode.addItem("画线拆分","cut")
        self.mode.addItem("批量移动选区内部节点","group")
        for label,key in (("轮廓控制点","control"),("沿边收口","rim"),("多缝联动","seams"),("合并选中板","combine"),("重合上次拆分","rejoin")):
            self.mode.addItem(label,key)
        self.steps=[(data,self.names)]
        self.future=[]
        self.checkpoint=None
        self.skip=button("跳过本区",lambda:self.done(2))
        self.skip.hide()
        self.versions=QComboBox()
        self.versions.setMaximumWidth(270)
        for i in reversed(range(1,parent.history.count())):
            self.versions.addItem(parent.history.itemText(i),parent.history.itemData(i))
        if self.versions.count():
            self.mode.addItem("从历史版本恢复选区","history")
            self.versions.setCurrentIndex(min(1,self.versions.count()-1))
        self.target=QComboBox()
        self.target.addItems(self.names)
        self.bow=QDoubleSpinBox()
        self.bow.setRange(-1000,1000)
        self.bow.setSuffix(" mm")
        self.bow.setToolTip("0 按原风格自动找弧线。正值偏向拖动方向左侧，负值偏向右侧。")
        self.bow.setPrefix("弓高 ")
        self.skew=QComboBox()
        for text,value in (("弧顶居中",0.),("偏起点",-.55),("偏终点",.55)):
            self.skew.addItem(text,value)
        self.view=DragView(self)
        self.note=QLabel()
        self.note.setWordWrap(True)
        self.confirm=button("确认并保存新版",self.accept)
        self.reset_button=button("重试本步",self.reset_view)
        self.merge_btn=button("预览合并",lambda:self.submit([0,0],[1,1]))
        self.stage=button("保留并继续编辑",self.advance)
        self.back=button("退回上一步",self.previous_step)
        self.save_steps=button("仅保存已保留步骤",self.finish_steps)
        self.counter=QLabel()
        self.redo_step=button("重做",self.forward_step)
        self.restart=button("回到编辑前",self.start_over)
        row(box,self.counter,self.merge_btn,self.stage,self.back,self.redo_step,self.restart,self.save_steps)
        box.addWidget(self.versions)
        self.subset=button("选择参与合并的板",self.pick_merge)
        self.merge_names=set(self.names)
        box.addWidget(self.subset)
        self.versions.currentIndexChanged.connect(self.reset_view)
        row(box,self.mode,QLabel("拆分目标"),self.target,self.bow,self.skew,
            button("定位选区",self.focus),self.reset_button)
        box.addWidget(self.view,1)
        box.addWidget(self.note)
        row(box,QLabel("滚轮缩放，按住 Alt 拖动平移。切换工具前请保留本步。取消将放弃全部步骤。"),
            self.skip,button("取消",self.reject),self.confirm)
        if not self.nodes:
            self.mode.setCurrentIndex(1)
        self.mode.currentIndexChanged.connect(self.reset_view)
        self.target.currentIndexChanged.connect(self.reset_view)
        self.bow.valueChanged.connect(self.reset_view)
        self.skew.currentIndexChanged.connect(self.reset_view)
        self.reset_view()
        QTimer.singleShot(0,self,self.focus)

    def pick_merge(self):
        menu=QMenu(self)
        for name in self.names:
            item=menu.addAction(name)
            item.setCheckable(True)
            item.setChecked(name in self.merge_names)
            item.toggled.connect(lambda checked,n=name:self.toggle_merge(n,checked))
        menu.exec(self.subset.mapToGlobal(self.subset.rect().bottomLeft()))
        menu.deleteLater()

    def toggle_merge(self,name,checked):
        (self.merge_names.add if checked else self.merge_names.discard)(name)
        self.reset_view()

    def protect_step(self,data):
        if self.checkpoint:
            try:
                self.checkpoint(data)
            except Exception as exc:
                self.note.setText(f"编辑恢复点保存失败，请检查项目目录后重试。{exc}")
                return False
        return True

    def advance(self):
        if not self.protect_step(self.candidate):
            return
        before={face["number"] for face in self.data["faces"]}
        current={face["number"] for face in self.candidate["faces"]}
        names=sorted(current-(before-set(self.names)))
        self.future.clear()
        self.steps.append((self.candidate,names))
        self.load_step()

    def finish_steps(self):
        self.candidate=self.steps[-1][0]
        self.accept()

    def previous_step(self):
        if not self.protect_step(self.steps[-2][0]):return
        self.future.append(self.steps.pop())
        self.load_step()

    def forward_step(self):
        if not self.protect_step(self.future[-1][0]):return
        self.steps.append(self.future.pop())
        self.load_step()

    def start_over(self):
        if not self.protect_step(self.steps[0][0]):return
        while len(self.steps)>1:
            self.future.append(self.steps.pop())
        self.load_step()

    def load_step(self):
        self.data,self.names=self.steps[-1]
        self.merge_names=set(self.names)
        self.members={f["number"]:f for f in self.data["faces"] if f["number"] in self.names}
        self.target.blockSignals(True)
        self.target.clear()
        self.target.addItems(self.names)
        self.target.blockSignals(False)
        if len(self.names)==1:
            self.mode.setCurrentIndex(1)
        self.reset_view()
        self.focus()

    def step_controls(self):
        self.counter.setText(f"选中 {len(self.names)} 块 · 已保留 {len(self.steps)-1} 步")
        self.stage.setEnabled(self.candidate is not None)
        self.back.setEnabled(len(self.steps)>1)
        self.redo_step.setEnabled(bool(self.future))
        self.restart.setEnabled(len(self.steps)>1)
        history=self.mode.currentData()=="history"
        self.versions.setVisible(history)
        self.subset.setVisible(self.mode.currentData()=="combine")
        self.subset.setText(f"选择参与合并的板（{len(self.merge_names)} / {len(self.names)}）")
        self.merge_btn.setText("预览恢复" if history else "预览合并")
        self.save_steps.setEnabled(len(self.steps)>1 and self.candidate is None)
        self.merge_btn.setEnabled(history or (self.mode.currentData() in ("combine","rejoin") and len(self.names)>1))

    def focus(self):
        self.view.fitInView(self.bounds,Qt.KeepAspectRatio)
        self.view.scale(.82,.82)

    def reset_view(self):
        self.view.anchor=None
        self.candidate=None
        self.confirm.setEnabled(False)
        from selection_geometry import vertices,handles
        self.step_controls()
        mode=self.mode.currentData()
        self.nodes=(handles(self.data,self.names,mode) if mode in ("control","rim","seams")
                    else {} if mode in ("combine","rejoin","history") else vertices(self.data,self.names))
        cut=mode=="cut"
        self.target.setEnabled(cut)
        self.bow.setEnabled(cut)
        self.skew.setEnabled(cut and bool(self.bow.value()))
        self.view.draw([], [self.data], [False,True,False,True])
        rect=self.view.scene().itemsBoundingRect()
        self.view.setSceneRect(rect.adjusted(-rect.width(),-rect.height(),rect.width(),rect.height()))
        path=QPainterPath()
        for name,f in self.members.items():
            if mode=="combine" and name not in self.merge_names:
                continue
            for j,(x,y) in enumerate(f["ring"]):
                (path.lineTo if j else path.moveTo)(x,-y)
        self.bounds=path.boundingRect()
        self.stroke(path,"#00e5ff",2)
        if cut:
            target=QPainterPath()
            for j,(x,y) in enumerate(self.members[self.target.currentText()]["ring"]):
                (target.lineTo if j else target.moveTo)(x,-y)
            self.stroke(target,"#ffcb44",3)
            hint="从黄色板的一边拖到另一边。两端吸附轮廓，弓高 0 自动找弧，正负控制左右。切口两侧邻板也需选中。"
        else:
            for x,y in self.nodes:
                dot=self.view.scene().addEllipse(-5,-5,10,10,QPen(QColor("#ffffff")),QColor("#e45312"))
                dot.setFlag(dot.GraphicsItemFlag.ItemIgnoresTransformations)
                dot.setPos(x,-y)
            hint="拖动橙色节点，松手后校核。" if self.mode.currentData()=="node" else "拖动一个橙点，所有橙点同步移动，选区外保持原样。"
            if not self.nodes:
                hint="没有可用节点。请选中三岔点全部邻板，避开原始偏差缝和边界。"
        if mode=="history":
            hint="选择此前保存的版本，再点预览恢复。仅接受同参数、未选板和锁定板完全一致的版本。"
        elif mode=="rejoin":
            needed=set(self.data.get("last_cut",{}).get("changed",[]))
            missing=needed-set(self.names)
            self.merge_btn.setEnabled(bool(needed) and not missing)
            hint=("请补选 "+", ".join(sorted(missing)) if missing else
                  "恢复上次拆分涉及的轮廓和原缝宽，重新校核后确认。" if needed else "当前版本没有可重合的拆分。")
        elif mode=="combine":
            self.merge_btn.setEnabled(len(self.merge_names)>1)
            hint="青色轮廓参与合并。点击上方选板按钮调整范围，至少选两块相邻板。"
        elif mode in ("control","rim","seams"):
            hint={"control":"拖动橙点调整局部轮廓，保持两端不动。",
                  "rim":"沿边拖动橙点，曲线沿原轮廓连续移动，不跨越邻接收口。",
                  "seams":"拖动任一橙点，联动选区中标出的全部分缝。"}[mode]
            if not self.nodes:
                hint+=" 当前无可用点，请选中分缝两侧石板。"
        self.note.setText(hint)
        self.overlay=self.stroke(QPainterPath(),"#e83954",3)

    def stroke(self,path,color,size):
        pen=QPen(QColor(color),size)
        pen.setCosmetic(True)
        return self.view.scene().addPath(path,pen)

    def begin(self,q):
        from math import dist
        if self.mode.currentData() in ("combine","rejoin","history"):return None
        if self.mode.currentData()!="cut":
            node=min(self.nodes,key=lambda p:dist(p,q),default=None)
            if node is None or dist(node,q)*self.view.transform().m11()>16:
                self.note.setText("请从橙色共享节点开始拖动。")
                return None
            q=list(node)
        self.reset_view()
        return q

    def draft(self,start,end):
        from selection_geometry import cut_points,cut_arc,deform
        from math import dist
        mode=self.mode.currentData()
        path=QPainterPath()
        try:
            if mode=="cut":
                a,b=cut_points(self.members[self.target.currentText()],start,end)
                lines=[cut_arc(a,b,self.bow.value(),self.skew.currentData())]
            else:
                lines=deform(self.data,self.names,mode,start,end).values()
            for line in lines:
                for j,(x,y) in enumerate(line):
                    (path.lineTo if j else path.moveTo)(x,-y)
            self.note.setText(f"红线为试改，拖动距离 {dist(start,end):.1f} mm，松手查看校核后的实际结果。")
        except ValueError as exc:
            self.note.setText(str(exc))
        self.overlay.setPath(path)

    def submit(self,start,end):
        if self.job:
            return
        self.confirm.setEnabled(False)
        self.candidate=None
        self.note.setText("正在校核共享线、整板轮廓、面积分布和净板…")
        spec=dict(selected=self.names,start=start,end=end)
        if self.mode.currentData()=="cut":
            spec.update(bow_mm=self.bow.value(),skew=self.skew.currentData())
        if self.mode.currentData()=="history":
            key=self.versions.currentData()
            try:
                spec.update(version=key,snapshot=self.parent().plan_data(key)[self.data["request"]["region"]])
            except (KeyError,TypeError,ValueError):
                self.note.setText("此版本缺少当前区域或无法读取。")
                return
        target=self.target.currentText()
        if self.mode.currentData()=="combine":
            spec["selected"]=sorted(self.merge_names)
            target=spec["selected"][0]
        self.job=GeometryJob(self.data,target,self.mode.currentData(),1,spec)
        self.job.ready.connect(self.validated)
        self.job.status.connect(self.note.setText)
        self.job.finished.connect(self.finished_check)
        for control in (self.mode,self.target,self.bow,self.skew,self.reset_button,self.view,self.stage,self.back,self.save_steps,self.merge_btn,self.redo_step,self.restart,self.versions,self.subset,self.skip):
            control.setEnabled(False)
        self.job.start()

    def validated(self,data):
        self.candidate=data

    def finished_check(self):
        self.job.wait()
        self.job=None
        if self.cancelling:
            super().reject()
            return
        self.skip.setEnabled(True)
        self.subset.setEnabled(True)
        self.versions.setEnabled(True)
        self.mode.setEnabled(True)
        self.target.setEnabled(self.mode.currentData()=="cut")
        self.bow.setEnabled(self.mode.currentData()=="cut")
        self.skew.setEnabled(self.bow.isEnabled() and bool(self.bow.value()))
        self.view.setEnabled(True)
        self.reset_button.setEnabled(True)
        self.step_controls()
        if self.candidate is None:
            self.overlay.setPath(QPainterPath())
            return
        self.view.draw([], [self.candidate], [False,True,False,True])
        self.note.setText("已通过编辑校核，当前显示修改后的实际铺装。确认后写入新版本，取消保留原版。")
        self.confirm.setEnabled(True)

    def accept(self):
        if self.job is None and self.candidate is not None and self.protect_step(self.candidate):
            super().accept()

    def reject(self):
        if self.job:
            self.cancelling=True
            self.job.requestInterruption()
            self.note.setText("正在取消校核…")
            return
        super().reject()
