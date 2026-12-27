"""UI-02 desktop workspace."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from uuid import uuid4

from PySide6.QtCore import Qt, QSize, QThread, Signal, QTimer, QStandardPaths
from PySide6.QtGui import QColor, QPen, QPainter, QPainterPath, QIcon, QPixmap, QFont
from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel,
    QPushButton, QGraphicsView, QGraphicsScene, QComboBox, QCheckBox, QGridLayout,
    QFileDialog, QMessageBox, QDoubleSpinBox, QSplitter, QButtonGroup, QToolButton)
from ..services import planar, project_store
from ..domain.project import Project, SourceAsset, new_id
from ..domain.commands import CommandStack


class Job(QThread):
    status = Signal(str)
    ready = Signal(object)

    def __init__(self, *args):
        super().__init__()
        self.args = args

    def run(self):
        try:
            layouts = planar.generate(*self.args, self.status.emit, self.isInterruptionRequested)
            self.ready.emit(layouts)
        except Exception as exc:
            self.status.emit(str(exc))


class Canvas(QGraphicsView):
    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.Antialiasing)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setBackgroundBrush(QColor("#19282e"))

    def wheelEvent(self, event):
        factor = 1.2 if event.angleDelta().y() > 0 else 1 / 1.2
        self.scale(factor, factor)

    def fit(self):
        rect = self.scene().itemsBoundingRect()
        if not rect.isEmpty():
            self.setSceneRect(rect.adjusted(-rect.width(), -rect.height(), rect.width(), rect.height()))
            self.fitInView(rect, Qt.KeepAspectRatio)
            self.scale(.93, .93)

    def draw(self, boundaries, layouts, flags):
        scene = self.scene()
        scene.clear()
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
            if flags[1]:
                widths = layout.get("joint_widths_mm", [0.] * len(layout["seams"]))
                for seam, width in zip(layout["seams"], widths, strict=True):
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


class Workbench(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Natural Stone Studio  ·  碎拼设计")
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
        row(base, self.title, *self.mutations[:2],
            button("保存项目", self.save_file), *self.mutations[2:], self.export)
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

        heading("CAD 边界")
        self.info = QLabel()
        self.info.setWordWrap(True)
        left.addWidget(self.info)
        self.region = QComboBox()
        self.region.currentIndexChanged.connect(self.sync)
        left.addWidget(self.region)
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
            card.clicked.connect(self.edit)
        cards.addWidget(button("＋ 存入图库", self.custom), 1, 2)
        self.library = QComboBox()
        self.library.setIconSize(QSize(74, 42))
        self.library.setToolTip("已存图片可随项目重开查看，暂不参与生成")
        left.addWidget(self.library)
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
        row(left, QLabel("缝宽 mm"), self.joint, *self.widths)
        row(left, button("保存方案", self.save_preset), button("加载方案", self.load_preset))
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
        self.history.currentIndexChanged.connect(self.draw)
        self.compare = QComboBox()
        self.compare.currentIndexChanged.connect(self.draw)
        self.other = Canvas()
        self.reuse = button("套用主版参数", self.reuse_version)
        self.reuse.setToolTip("恢复主版所有区域的生成设置，保留历史版本及下一次生成种子")
        self.mutations.append(self.reuse)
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
        area.addWidget(self.result)
        self.status = QLabel()
        self.status.setWordWrap(True)
        base.addWidget(self.status)
        self.reset(Project.create("未命名项目"), {}, None)

    def reset(self, project, assets, path):
        self.timer.stop()
        self.dirty = False
        self.project, self.assets, self.path = project, assets, path
        self.commands.clear()
        self.loading = True
        self.region.clear()
        self.history.clear()
        self.loading = False
        self.refresh()
        self.status.setText("滚轮缩放，按住左键平移   ·   选择历史版本对比   ·   仅供二维设计试用" if self.raw else "拖入毫米 DXF 开始设计   ·   滚轮缩放，按住左键平移")

    def refresh(self):
        self.loading = True
        self.title.setText("   " + self.project.name[:25])
        original = self.assets.get(self.project.workspace.get("cad"))
        self.raw = planar.calculation_view(original, self.project.workspace.get("confirmed_mm", False)) if original else None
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
        for i, key in enumerate(self.project.workspace.get("versions", [])):
            self.history.addItem(f"版本 {i+1}", key)
            self.compare.addItem(f"对比版本 {i+1}", key)
        self.history.setCurrentIndex(self.history.count()-1)
        self.library.clear()
        self.library.addItem("自定义图库 · 可保存，生成暂未支持")
        for asset in self.project.source_assets.values():
            if asset.kind == "reference":
                self.library.addItem(QIcon(self.thumbnail(self.assets[asset.asset_id])), asset.name)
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

    def show_widths(self):
        mode = self.joint.currentData()
        self.widths[0].setVisible(mode != "tight")
        self.widths[1].setVisible(mode == "variable")
        self.widths[0].setToolTip("最小宽度" if mode == "variable" else "统一宽度")
        self.widths[1].setToolTip("最大宽度")

    def change(self, label, fn):
        self.project = self.commands.apply(self.project, label, fn, actor="UI-02")
        self.schedule_save()

    def edit(self):
        if self.loading:
            return
        settings = deepcopy(self.settings())
        self.show_widths()
        mode = self.joint.currentData()
        low = self.widths[0].value() if mode != "tight" else 0.
        high = self.widths[1].value() if mode == "variable" else low
        config = dict(style=self.group.checkedButton().text(), size=[s.value() for s in self.sizes],
                      layout="reference", joint_mode=mode, joint_mm=low, joint_max_mm=high,
                      stone_scale=self.stone_scale.currentData(), area_mix=self.area_mix.currentData(),
                      placement=self.placement.currentData())
        index = self.region.currentIndex()
        if index:
            settings[str(index)] = config
        else:
            settings = {"all": config}
        self.change("设置铺装", lambda p: p.workspace.update(settings=settings))
        self.status.setText("参数已更新，已有版本保留原参数。点击生成以应用新设置。")

    def restore(self, operation):
        project = operation(self.project)
        if project:
            self.project = project
            self.refresh()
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
        name = QFileDialog.getOpenFileName(self, "导入 CAD", "", "DXF (*.dxf)")[0]
        if name:
            self.import_path(Path(name))

    def prepare_cad(self, raw, confirmed=False):
        view = planar.calculation_view(raw, True)
        try:
            planar.inspect(view)
        except ValueError as exc:
            raise ValueError(f"边界检查未通过，请检查重叠、自交或断点。{exc}") from exc

    def import_path(self, path):
        try:
            raw = path.read_bytes()
            self.prepare_cad(raw)
            config = self.settings()["all"]
            self.attach("cad", path.name, raw, lambda ws, key: ws.update(
                cad=key, confirmed_mm=True, versions=[], settings={"all": config}))
            self.status.setText(f"{path.name}   ·   按毫米导入，原始边界已锁定")
        except Exception as exc:
            self.status.setText(f"导入失败。{exc}")

    def dragEnterEvent(self, event):
        if not self.busy() and event.mimeData().hasUrls() and event.mimeData().urls()[0].toLocalFile().lower().endswith(".dxf"):
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.import_path(Path(event.mimeData().urls()[0].toLocalFile()))

    def custom(self):
        name = QFileDialog.getOpenFileName(self, "保存自定义意向图", "", "图片 (*.png *.jpg *.webp)")[0]
        if name and not QPixmap(name).isNull():
            self.attach("reference", Path(name).name, Path(name).read_bytes(), lambda ws, key: None)
            self.status.setText("已保存原图及摘要到项目。自定义风格学习尚未开放。")

    def schedule_save(self):
        self.dirty = True
        self.timer.start()

    def persist(self):
        try:
            if not self.path:
                self.path = self.root / self.project.project_id / "设计.nssproj"
            project_store.save_project(self.project, self.path, self.assets)
            self.dirty = False
            self.timer.stop()
            self.title.setText("   " + self.project.name[:22] + "  ·  已保存")
            return True
        except Exception as exc:
            self.status.setText(f"保存失败，请另存项目。{exc}")
            return False

    def flush(self):
        if self.dirty:
            self.timer.stop()
            return self.persist()
        return True

    def save_file(self):
        name = QFileDialog.getSaveFileName(self, "保存项目", str(self.path or "设计.nssproj"), "项目 (*.nssproj)")[0]
        if name:
            self.path = Path(name)
            self.project.name = self.path.stem
            self.persist()

    def open_file(self):
        name = QFileDialog.getOpenFileName(self, "打开项目", "", "项目 (*.nssproj)")[0]
        if name and self.flush():
            try:
                project, assets, warnings = project_store.open_project(name)
                if warnings:
                    raise ValueError("项目资产不完整")
                if not project.workspace:
                    cad = next((a.asset_id for a in project.source_assets.values() if a.kind == "cad"), None)
                    project.workspace = {"cad": cad}
                    name = None
                if project.workspace.get("cad"):
                    self.prepare_cad(assets[project.workspace["cad"]], project.workspace.get("confirmed_mm", False))
                    project.workspace["confirmed_mm"] = True
                self.reset(project, assets, Path(name) if name else None)
            except Exception as exc:
                self.status.setText(f"打开失败。{exc}")

    def save_preset(self):
        name = QFileDialog.getSaveFileName(self, "保存参数方案", "铺装.json", "方案 (*.json)")[0]
        if name:
            try:
                index = self.region.currentIndex()
                settings = self.settings()
                if not index and len(settings) > 1:
                    data = dict(format="regions-v1", cad=sha256(self.raw).hexdigest(),
                                settings={k: self.apply_config(v) for k, v in settings.items()})
                    label = "已保存全部区域方案，仅适用于同一图纸。"
                else:
                    data = self.apply_config(settings.get(str(index), settings["all"]))
                    label = "已保存单套参数，可在其他图纸使用。"
                Path(name).write_text(json.dumps(data), encoding="utf8")
                self.status.setText(label)
            except (OSError, ValueError) as exc:
                self.status.setText(f"方案保存失败。{exc}")

    def apply_config(self, data):
        if not isinstance(data["size"], (list, tuple)):
            raise ValueError("荒料尺寸无效")
        config = dict(style=data["style"], size=list(data["size"]), layout="reference",
                      **planar.design_controls(data))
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

    def load_preset(self):
        if self.busy():
            return
        name = QFileDialog.getOpenFileName(self, "加载参数方案", "", "方案 (*.json)")[0]
        if name:
            try:
                data = json.loads(Path(name).read_bytes())
                index = self.region.currentIndex()
                if data.get("format") == "regions-v1":
                    if index or not self.raw or data["cad"] != sha256(self.raw).hexdigest():
                        self.status.setText("多区域方案须在原图纸选择「全部区域共用设置」后加载。")
                        return
                    settings = {k: self.apply_config(v) for k, v in data["settings"].items()}
                    valid = {"all"} | {str(i+1) for i in range(len(self.boundaries))}
                    if "all" not in settings or not settings.keys() <= valid:
                        raise ValueError("区域编号无效")
                else:
                    settings = deepcopy(self.settings()) if index else {}
                    settings[str(index) if index else "all"] = self.apply_config(data)
                self.change("加载方案", lambda p: p.workspace.update(settings=settings))
                self.sync()
                self.status.setText(f"已加载方案 · {self.region.currentText()}，生成后生效。")
            except Exception:
                self.status.setText("方案无效，请检查风格和尺寸。")

    def busy(self):
        return self.job is not None

    def start(self):
        if self.busy():
            self.cancelled = True
            self.job.requestInterruption()
            self.generate.setEnabled(False)
            self.generate.setText("正在取消…")
            return
        settings = self.settings()
        if not self.raw or any(min(c["size"]) <= 0 for c in settings.values()):
            self.status.setText("请导入边界并填写荒料最大长度和宽度。")
            return
        try:
            for config in settings.values():
                planar.design_controls(config)
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        if not self.persist():
            return
        out = self.path.parent / "runs" / uuid4().hex
        seed = self.project.workspace.get("next_seed", 43)
        self.cancelled = False
        self.job = Job(self.raw, settings, out, seed)
        self.job.status.connect(self.status.setText)
        self.job.ready.connect(self.accept_layout)
        self.job.finished.connect(self.job_finished)
        for widget in self.mutations:
            widget.setEnabled(False)
        self.generate.setText("取消生成")
        self.status.setText("正在准备铺装，计算期间可操作画布或查看历史版本。")
        self.job.start()

    def job_finished(self):
        self.job.wait()
        self.job = None
        for widget in self.mutations:
            widget.setEnabled(True)
        if self.cancelled:
            self.status.setText("已取消生成，原有版本保留。")
        self.generate.setEnabled(True)
        self.draw()

    def accept_layout(self, layouts):
        if self.busy() and self.cancelled:
            return

        def commit(ws, key):
            ws.setdefault("versions", []).append(key)
            ws["next_seed"] = layouts[0]["request"]["seed"] + 1

        self.attach("layout", "铺装版本", json.dumps(layouts).encode(), commit)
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
        styles = "、".join(dict.fromkeys(item["request"]["style"] for item in layouts))
        return f"{label}  {styles}  {len(faces)} 块 · 大 / 中 / 小净面积 {shares}"

    def draw(self):
        if getattr(self, "loading", True):
            return
        key = self.history.currentData()
        self.layouts = json.loads(self.assets[key]) if key else []
        flags = [box.isChecked() for box in self.layers]
        self.canvas.draw(self.boundaries, self.layouts, flags)
        other = self.compare.currentData()
        if other == key or not key:
            self.compare.blockSignals(True)
            self.compare.setCurrentIndex(0)
            self.compare.blockSignals(False)
            other = None
        self.compare.setEnabled(bool(key) and self.history.count() > 2)
        self.reuse.setEnabled(bool(key) and not self.busy())
        self.other.setVisible(bool(other))
        self.other_title.setVisible(bool(other))
        self.primary_title.setVisible(bool(key))
        if key:
            self.primary_title.setText(self.version_title("导出 · "+self.history.currentText(), self.layouts))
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
        if not self.busy():
            self.generate.setText("再生成一版" if count else "生成铺装")
        self.export.setEnabled(bool(count))
        summary = f"{count} 块  ·  分缝偏差 {errors}  ·  二维试用，未作施工放行"
        if errors:
            issue = next(item["deviations"][0] for item in self.layouts if item["deviations"])
            x, y = issue.get("start_mm", [0, 0])
            summary += f"  ·  首处局部坐标 ({x:.0f}, {y:.0f}) mm，可导出，请自行确认"
        if any((layout.get("grade_distribution") or {}).get("passed") is False
               for layout in self.layouts):
            summary = "面积比例未达标  ·  " + summary
        scale_notes = []
        for i, layout in enumerate(self.layouts, 1):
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
        self.result.setText(summary if count else "CAD 工作区")

    def export_file(self):
        errors = sum(len(item.get("deviations") or []) for item in self.layouts)
        if errors:
            answer = QMessageBox.question(
                self, "存在未解析共享缝",
                f"当前版本有 {errors} 处未解析共享缝（分缝偏差）。\n\n"
                "仍要导出 DXF 吗？导出文件仅供设计核对与后续工序参考，"
                "不代表施工放行，请自行判断是否采用。",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if answer != QMessageBox.Yes:
                self.status.setText("已取消导出，未写入文件。")
                return
        name = QFileDialog.getSaveFileName(self, "导出铺装平面图", "铺装平面图.dxf", "DXF (*.dxf)")[0]
        if name:
            try:
                report = planar.export_plan(self.raw, self.layouts, Path(name))
                notes = list(report.get("warnings") or [])
                note = ("　".join(notes[:3]) + ("　……" if len(notes) > 3 else "")) if notes else ""
                self.status.setText("已导出当前版本，图层、编号与围合回读通过。"
                                    + (note + "　" if note else "") + "仅供设计试用。")
            except Exception as exc:
                self.status.setText(f"导出失败：{exc}")

    def closeEvent(self, event):
        if self.busy() or not self.flush():
            event.ignore()
            self.status.setText("请等待生成完成或保存项目后关闭。")
