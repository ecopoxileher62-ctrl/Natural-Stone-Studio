"""Application pages for A1/A2 and explicit NOT VERIFIED placeholders for A3-A6."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..domain.cad import BoundaryDraft, UnitAmbiguous, parse_dxf, point_in_polygon
from ..domain.canon import sha256_bytes
from ..domain.project import Boundary, Region, SourceAsset, StockSpec, new_id
from ..domain.styles import add_builtin_style, archive_style, import_style_bytes, load_builtin_manifest
from .canvas import BoundaryCanvas

DARK_CARD = "#161B22"
BORDER = "#30363D"
TEXT = "#E6EDF3"
MUTED = "#8B949E"
ACCENT = "#58A6FF"
WARN = "#D29922"


def _table(headers: List[str]) -> QTableWidget:
    widget = QTableWidget(0, len(headers))
    widget.setHorizontalHeaderLabels(headers)
    widget.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    widget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    widget.verticalHeader().setVisible(False)
    return widget


def _original_thumbnail(path: Path, width: int = 240, height: int = 110) -> Optional[QPixmap]:
    """Show exact original bytes; Pillow decodes WebP when Qt lacks the plugin."""
    image = QImage(str(path))
    if image.isNull():
        try:
            from PIL import Image  # type: ignore

            with Image.open(path) as source:
                rgba = source.convert("RGBA")
                data = rgba.tobytes("raw", "RGBA")
                image = QImage(data, rgba.width, rgba.height, QImage.Format.Format_RGBA8888).copy()
        except Exception:  # pragma: no cover - optional codec
            return None
    if image.isNull():
        return None
    return QPixmap.fromImage(image.scaled(width, height, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))


def _note(text: str, color: str = MUTED) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    label.setStyleSheet(f"color:{color}; padding:6px 4px;")
    return label


class OverviewPage(QWidget):
    """A1 project overview, revision history and version rollback."""

    def __init__(self, window: Any) -> None:
        super().__init__()
        self.window = window
        layout = QVBoxLayout(self)
        title = QLabel("项目总览 · 工作区")
        title.setStyleSheet(f"font-size:18px; font-weight:600; color:{TEXT};")
        layout.addWidget(title)
        layout.addWidget(_note("新建/打开/保存 .nssproj；所有编辑通过命令记录，支持撤销、重做、自动保存、异常恢复和版本回退。"))

        self.info = QTextEdit()
        self.info.setReadOnly(True)
        self.info.setMaximumHeight(180)
        layout.addWidget(self.info)

        row = QHBoxLayout()
        for text, slot in (
            ("新建项目", window.new_project),
            ("打开项目", window.open_project),
            ("保存", window.save_project),
            ("另存为", window.save_as),
        ):
            button = QPushButton(text)
            button.clicked.connect(slot)
            row.addWidget(button)
        row.addStretch(1)
        layout.addLayout(row)

        history_label = QLabel("版本记录（回退生成新版本，不删除历史）")
        history_label.setStyleSheet(f"color:{TEXT}; font-weight:600;")
        layout.addWidget(history_label)
        self.history = _table(["修订", "操作", "执行者", "时间", "状态哈希"])
        layout.addWidget(self.history, 2)
        rollback = QPushButton("回退到选中版本")
        rollback.clicked.connect(self._rollback)
        layout.addWidget(rollback)
        layout.addStretch(1)

    def _rollback(self) -> None:
        row = self.history.currentRow()
        if row < 0 or self.window.project is None:
            QMessageBox.information(self, "版本回退", "请先选择一个历史版本。")
            return
        try:
            revision = int(self.history.item(row, 0).text().lstrip("r"))
            self.window.apply(f"版本回退至 r{revision}", lambda p: self.window.rollback_in_place(p, revision))
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "版本回退失败", str(exc))

    def refresh(self) -> None:
        project = self.window.project
        self.history.setRowCount(0)
        if project is None:
            self.info.setPlainText("尚未创建项目。点击「新建项目」开始。")
            return
        lines = [
            f"项目名称：{project.name}",
            f"项目 ID：{project.project_id}",
            f"当前修订：r{project.revision}   内部单位：mm（源 CAD 单位在导入时确认）",
            f"创建：{project.created_at}   更新：{project.updated_at}",
            f"区域 {len(project.regions)} 个 | 意向图 {len(project.style_entries)} 张 | 荒料规格 {len(project.stock_specs)} 项",
            f"项目文件：{getattr(self.window, 'project_path', None) or '尚未保存'}",
            f"引擎状态：{self.window.engine.state_label()}（真实诊断，非生产验收）",
        ]
        self.info.setPlainText("\n".join(lines))
        for entry in reversed(project.journal[-100:]):
            row = self.history.rowCount()
            self.history.insertRow(row)
            values = [
                f"r{entry.get('revision', '?')}",
                str(entry.get("label", "")),
                str(entry.get("actor", "")),
                str(entry.get("timestamp", "")),
                str(entry.get("after_hash", ""))[:12],
            ]
            for col, value in enumerate(values):
                self.history.setItem(row, col, QTableWidgetItem(value))


class CadPage(QWidget):
    """A2 CAD import, preview, region list and immutable original protection."""

    def __init__(self, window: Any) -> None:
        super().__init__()
        self.window = window
        self.selected_boundary: Optional[str] = None
        layout = QVBoxLayout(self)
        title = QLabel("CAD 导入与边界识别")
        title.setStyleSheet(f"font-size:18px; font-weight:600; color:{TEXT};")
        layout.addWidget(title)
        layout.addWidget(_note("支持 DXF；DWG 需转换适配器（尚未交付）。原始 CAD 字节只读并锁定 SHA-256，归一化边界与孔洞/障碍识别均为派生物。单位不明时必须人工确认，不会静默猜测。"))
        controls = QHBoxLayout()
        import_button = QPushButton("导入 DXF…")
        import_button.clicked.connect(self.import_cad)
        reload_button = QPushButton("从原始 CAD 重新生成边界")
        reload_button.clicked.connect(self.reload_original)
        controls.addWidget(import_button)
        controls.addWidget(reload_button)
        controls.addStretch(1)
        layout.addLayout(controls)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        left_layout = QVBoxLayout(left)
        self.canvas = BoundaryCanvas()
        left_layout.addWidget(self.canvas)
        self.source_label = QLabel("原始文件：未导入")
        self.source_label.setWordWrap(True)
        self.source_label.setStyleSheet(f"color:{MUTED};")
        left_layout.addWidget(self.source_label)
        splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.addWidget(QLabel("识别到的铺装区域"))
        self.regions = _table(["编号", "名称", "面积 m²", "环数", "启用", "校验"])
        self.regions.itemSelectionChanged.connect(self._on_region_selected)
        right_layout.addWidget(self.regions, 2)
        right_layout.addWidget(QLabel("边界诊断"))
        self.issues = QListWidget()
        right_layout.addWidget(self.issues, 1)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        layout.addWidget(splitter, 1)

    def _require_project(self) -> bool:
        if self.window.project is None:
            QMessageBox.information(self, "尚未创建项目", "请先在「项目总览」新建或打开项目。")
            return False
        return True

    def _ask_units(self, draft_error: UnitAmbiguous) -> Optional[str]:
        unit, ok = QInputDialog.getItem(
            self,
            "确认 CAD 单位",
            f"{draft_error}\n请选择源图使用的单位（内部一律换算为 mm）：",
            ["mm", "cm", "m", "inch", "ft"],
            0,
            False,
        )
        return unit if ok else None

    def _parse(self, path: Path, unit: Optional[str] = None) -> Optional[BoundaryDraft]:
        try:
            return parse_dxf(path, unit)
        except UnitAmbiguous as exc:
            chosen = self._ask_units(exc)
            if chosen:
                return self._parse(path, chosen)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "DXF 导入失败", str(exc))
        return None

    def _build(self, draft: BoundaryDraft, asset_id: str) -> List[Tuple[Dict[str, Any], Region]]:
        outers = [r for r in draft.rings if r.get("role") == "outer"]
        base = draft.to_boundary("temporary", asset_id)
        built: List[Tuple[Dict[str, Any], Region]] = []
        for index, outer in enumerate(outers):
            boundary_id = new_id("BND")
            boundary = dict(base)
            boundary["boundary_id"] = boundary_id
            boundary["rings"] = [outer]
            outer_points = [(float(p[0]) * draft.scale, float(p[1]) * draft.scale) for p in outer["points"]]
            for ring in draft.rings:
                if ring.get("role") not in ("hole", "obstacle"):
                    continue
                first = ring["points"][0]
                if point_in_polygon((float(first[0]) * draft.scale, float(first[1]) * draft.scale), outer_points):
                    boundary["rings"].append(ring)
            region = Region(region_id=new_id("REG"), code=f"R{index + 1:02d}", name=f"铺装区域 {index + 1}", boundary_id=boundary_id)
            built.append((boundary, region))
        return built

    def import_cad(self) -> None:
        if not self._require_project():
            return
        path_text, _ = QFileDialog.getOpenFileName(self, "选择 DXF 文件", "", "DXF 文件 (*.dxf);;所有文件 (*.*)")
        if path_text:
            self._import_path(Path(path_text), None, notify=True)

    def _parse_and_import_for_smoke(self, path: str | Path, unit: str = "mm") -> bool:
        """Deterministic import used by the reproducible headless smoke run."""
        return self._import_path(Path(path), unit, notify=False)

    def _import_path(self, path: Path, unit: Optional[str], notify: bool) -> bool:
        draft = self._parse(path, unit)
        if draft is None:
            return False
        raw = path.read_bytes()
        from ..services.generation import refine_native_preview
        refine_native_preview(draft, raw)
        asset_id = new_id("SRC")
        asset = SourceAsset(
            asset_id=asset_id,
            kind="cad",
            name=path.name,
            sha256=sha256_bytes(raw),
            byte_size=len(raw),
            package_path=f"source/cad/{asset_id}_{path.name}",
            media_type="application/dxf",
            provenance="user-import",
        )
        built = self._build(draft, asset_id)
        if not built:
            if notify:
                QMessageBox.warning(self, "边界识别失败", "未识别到闭合外轮廓；原始 CAD 未被修改。")
            return False
        self.window.assets[asset_id] = raw

        def mutate(project: Any) -> None:
            project.source_assets[asset_id] = asset
            for existing in list(project.regions):
                if existing.boundary_id and existing.boundary_id in project.boundaries:
                    project.boundaries.pop(existing.boundary_id, None)
            project.regions = []
            for boundary, region in built:
                project.boundaries[boundary["boundary_id"]] = Boundary.from_dict(boundary)
                project.regions.append(region)

        self.window.apply(f"导入 CAD {path.name}（{len(built)} 个区域）", mutate)
        self.selected_boundary = built[0][1].boundary_id
        self.refresh()
        if notify:
            QMessageBox.information(
                self,
                "导入完成",
                f"识别区域 {len(built)} 个；源单位 {draft.source_units} → mm。\n原生参数映射 NOT VERIFIED；原始 CAD 哈希已锁定。",
            )
        return True

    def reload_original(self) -> None:
        if not self._require_project():
            return
        cad_assets = [a for a in self.window.project.source_assets.values() if a.kind == "cad"]
        if not cad_assets:
            QMessageBox.information(self, "无原始 CAD", "当前项目尚未导入 CAD。")
            return
        asset = cad_assets[-1]
        raw = self.window.assets.get(asset.asset_id)
        if raw is None:
            QMessageBox.warning(self, "无法恢复", "原始 CAD 字节不在当前会话中，请重新打开项目。")
            return
        temp = Path(self.window.project_path or ".").parent / f"_original_{asset.asset_id}.dxf"
        temp.write_bytes(raw)
        first_boundary = next(iter(self.window.project.boundaries.values()), None)
        unit = first_boundary.source_units if first_boundary else None
        draft = self._parse(temp, unit)
        temp.unlink(missing_ok=True)
        if draft is None:
            return
        from ..services.generation import refine_native_preview
        refine_native_preview(draft, raw)
        built = self._build(draft, asset.asset_id)
        old_settings = [(r.style_entry_id, list(r.stock_ids), dict(r.params)) for r in self.window.project.regions]

        def mutate(project: Any) -> None:
            project.boundaries = {}
            project.regions = []
            for index, (boundary, region) in enumerate(built):
                if index < len(old_settings):
                    region.style_entry_id, region.stock_ids, region.params = old_settings[index]
                    region.params = dict(region.params)
                    region.stock_ids = list(region.stock_ids)
                project.boundaries[boundary["boundary_id"]] = Boundary.from_dict(boundary)
                project.regions.append(region)

        self.window.apply("从原始 CAD 重新生成归一化边界", mutate)
        self.selected_boundary = built[0][1].boundary_id if built else None
        self.refresh()

    def _on_region_selected(self) -> None:
        row = self.regions.currentRow()
        if row < 0 or self.window.project is None:
            return
        region = self.window.project.regions[row]
        self.selected_boundary = region.boundary_id
        self._update_canvas()

    def _update_canvas(self) -> None:
        if self.window.project is None:
            self.canvas.clear()
            return
        items = [
            (self.window.project.boundaries[r.boundary_id].to_dict(), f"{r.code} {r.name}")
            for r in self.window.project.regions
            if r.boundary_id in self.window.project.boundaries
        ]
        self.canvas.set_boundaries(items, self.selected_boundary)

    def refresh(self) -> None:
        self.regions.setRowCount(0)
        self.issues.clear()
        project = self.window.project
        if project is None:
            self.canvas.clear()
            self.source_label.setText("原始文件：未导入")
            return
        cad_assets = [a for a in project.source_assets.values() if a.kind == "cad"]
        if cad_assets:
            asset = cad_assets[-1]
            self.source_label.setText(f"原始文件：{asset.name} | SHA-256 {asset.sha256[:24]}… | 只读")
        else:
            self.source_label.setText("原始文件：未导入")
        for region in project.regions:
            row = self.regions.rowCount()
            self.regions.insertRow(row)
            boundary = project.boundaries.get(region.boundary_id or "")
            values = [
                region.code,
                region.name,
                f"{boundary.area_m2():.3f}" if boundary else "-",
                str(len(boundary.rings)) if boundary else "-",
                "是" if region.enabled else "否",
                boundary.validation if boundary else "NOT VERIFIED",
            ]
            for col, value in enumerate(values):
                self.regions.setItem(row, col, QTableWidgetItem(value))
        seen = set()
        for boundary in project.boundaries.values():
            for issue in boundary.issues:
                text = f"[{issue.get('severity', '?')}] {issue.get('code', '')}: {issue.get('message', '')}"
                if text not in seen:
                    self.issues.addItem(text)
                    seen.add(text)
        if self.issues.count() == 0:
            self.issues.addItem("无边界诊断。原生参数映射仍为 NOT VERIFIED。")
        self._update_canvas()


class StylePage(QWidget):
    """A2 reference library: exact originals only, immutable SHA and versions."""

    def __init__(self, window: Any) -> None:
        super().__init__()
        self.window = window
        layout = QVBoxLayout(self)
        title = QLabel("意向图库与风格档案")
        title.setStyleSheet(f"font-size:18px; font-weight:600; color:{TEXT};")
        layout.addWidget(title)
        layout.addWidget(_note("只允许仓库登记的用户原图或用户自行导入的图片；禁止网络图/AI图替代。一次生成只绑定一张主意向图，ABCDEF 风格互不混合。风格学习属于 Codex G2/G3，本原型不生成伪装的特征档案。", WARN))

        body = QSplitter(Qt.Orientation.Horizontal)
        left = QGroupBox("已登记原始 A–E（用户批准）")
        left_layout = QVBoxLayout(left)
        self.builtin = QListWidget()
        self.builtin.setMaximumWidth(320)
        left_layout.addWidget(self.builtin)
        add_builtin = QPushButton("将选中原图加入项目")
        add_builtin.clicked.connect(self._add_builtin)
        left_layout.addWidget(add_builtin)
        body.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        import_button = QPushButton("导入用户自有意向图…")
        import_button.clicked.connect(self._import_user_image)
        right_layout.addWidget(import_button)
        self.library = _table(["名称", "来源", "原图 SHA-256", "档案版本", "状态", "标签"])
        self.library.itemSelectionChanged.connect(self._refresh_binding)
        right_layout.addWidget(self.library, 2)
        actions = QHBoxLayout()
        self.region_combo = QComboBox()
        actions.addWidget(QLabel("绑定到区域："))
        actions.addWidget(self.region_combo)
        bind = QPushButton("设为该区域主意向图")
        bind.clicked.connect(self._bind)
        actions.addWidget(bind)
        rename = QPushButton("重命名/标签")
        rename.clicked.connect(self._rename)
        actions.addWidget(rename)
        archive = QPushButton("归档")
        archive.clicked.connect(self._archive)
        actions.addWidget(archive)
        right_layout.addLayout(actions)
        self.binding = QLabel("当前绑定：未选择")
        self.binding.setWordWrap(True)
        right_layout.addWidget(self.binding)
        body.addWidget(right)
        body.setStretchFactor(1, 3)
        layout.addWidget(body, 1)

    def _add_builtin(self) -> None:
        if not self.window.project:
            QMessageBox.information(self, "尚未创建项目", "请先创建或打开项目。")
            return
        row = self.builtin.currentRow()
        if row < 0:
            return
        style_id = self.builtin.item(row).data(Qt.ItemDataRole.UserRole)
        try:
            self._add_builtin_for_smoke(style_id)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "导入失败", str(exc))
        self.refresh()

    def _add_builtin_for_smoke(self, style_id: str) -> None:
        """Add one registered original with hash verification; also used by headless smoke."""
        source = entry_tags_path(style_id)
        raw = source.read_bytes()
        record = next(r for r in load_builtin_manifest() if r.get("style_id") == style_id)
        if not record.get("hash_ok"):
            raise ValueError("原图哈希与登记不符，禁止导入")
        if any(e.source_sha256 == sha256_bytes(raw) for e in self.window.project.style_entries):
            raise ValueError("该原图已在意向图库中")
        display_name = f"{style_id} 原始意向图（{record.get('revision', 'r?')}）"
        tags = [style_id, str(record.get("revision", ""))]

        def mutate(project: Any) -> None:
            asset, _ = import_style_bytes(
                project, raw, source.name, display_name=display_name, origin="builtin-abcde", tags=tags
            )
            self.window.assets[asset.asset_id] = raw

        self.window.apply(f"加入用户原图 {style_id}", mutate)
        self.refresh()

    def _import_user_image(self) -> None:
        if not self.window.project:
            QMessageBox.information(self, "尚未创建项目", "请先创建或打开项目。")
            return
        path_text, _ = QFileDialog.getOpenFileName(self, "选择用户原图", "", "图片 (*.webp *.png *.jpg *.jpeg *.bmp);;所有文件 (*.*)")
        if not path_text:
            return
        path = Path(path_text)
        try:
            raw = path.read_bytes()
            if any(e.source_sha256 == sha256_bytes(raw) for e in self.window.project.style_entries):
                raise ValueError("该图片字节已在意向图库中；不重复导入同一原图")

            def mutate(project: Any) -> None:
                asset, entry = import_style_bytes(project, raw, path.name)
                self.window.assets[asset.asset_id] = raw

            self.window.apply(f"导入用户意向图 {path.name}", mutate)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "导入失败", str(exc))
            return
        self.refresh()

    def _selected_entry(self) -> Optional[Any]:
        if not self.window.project:
            return None
        row = self.library.currentRow()
        if row < 0:
            return None
        entry_id = self.library.item(row, 0).data(Qt.ItemDataRole.UserRole)
        return next((e for e in self.window.project.style_entries if e.entry_id == entry_id), None)

    def _bind(self) -> None:
        entry = self._selected_entry()
        region_id = self.region_combo.currentData()
        if entry is None or not region_id:
            QMessageBox.information(self, "绑定意向图", "请先选择意向图与区域。")
            return
        if entry.status == "archived":
            QMessageBox.warning(self, "绑定意向图", "已归档的档案不能绑定；请重新导入或在库中选择其他条目。")
            return

        def mutate(project: Any) -> None:
            for region in project.regions:
                if region.region_id == region_id:
                    region.style_entry_id = entry.entry_id

        self.window.apply(f"区域绑定主意向图 {entry.display_name}", mutate)
        self.refresh()

    def _rename(self) -> None:
        entry = self._selected_entry()
        if entry is None:
            return
        name, ok = QInputDialog.getText(self, "编辑意向图条目", "显示名称：", text=entry.display_name)
        if not ok:
            return
        tags, ok2 = QInputDialog.getText(self, "编辑意向图条目", "标签（逗号分隔）：", text=",".join(entry.tags))
        if not ok2:
            return

        def mutate(project: Any) -> None:
            target = next(e for e in project.style_entries if e.entry_id == entry.entry_id)
            target.display_name = name.strip() or target.display_name
            target.tags = [t.strip() for t in tags.split(",") if t.strip()]

        self.window.apply("更新意向图名称/标签", mutate)
        self.refresh()

    def _archive(self) -> None:
        entry = self._selected_entry()
        if entry is None:
            return
        self.window.apply(f"归档意向图 {entry.display_name}", lambda p: archive_style(p, entry.entry_id))
        self.refresh()

    def _refresh_binding(self) -> None:
        entry = self._selected_entry()
        if entry is None or not self.window.project:
            self.binding.setText("当前绑定：未选择")
            return
        regions = [r.code for r in self.window.project.regions if r.style_entry_id == entry.entry_id]
        self.binding.setText(f"当前条目：{entry.display_name} | SHA {entry.source_sha256[:20]}… | 档案 {entry.profile_version} | 绑定区域：{', '.join(regions) or '无'}")

    def refresh(self) -> None:
        self.builtin.clear()
        for record in load_builtin_manifest():
            label = f"{record.get('style_id')} · {record.get('revision', '')} · {record.get('canonical_filename', '')}"
            if not record.get("hash_ok"):
                label += "（哈希不符，禁止导入）"
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, record.get("style_id"))
            path = Path(record["file_path"])
            if path.is_file():
                pixmap = _original_thumbnail(path)
                if pixmap is not None:
                    item.setIcon(pixmap)
            item.setToolTip(f"SHA-256 {record.get('sha256', '')}\n原始字节 {record.get('bytes', '?')}")
            self.builtin.addItem(item)

        self.library.setRowCount(0)
        self.region_combo.clear()
        project = self.window.project
        if project is None:
            return
        for region in project.regions:
            self.region_combo.addItem(f"{region.code} {region.name}", region.region_id)
        for entry in project.style_entries:
            row = self.library.rowCount()
            self.library.insertRow(row)
            values = [entry.display_name, entry.origin, entry.source_sha256, entry.profile_version, entry.status, ",".join(entry.tags)]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, entry.entry_id)
                self.library.setItem(row, col, item)
        self._refresh_binding()


def entry_tags_path(style_id: str) -> Path:
    """Resolve the verified built-in original path for a style id."""
    for record in load_builtin_manifest():
        if record.get("style_id") == style_id:
            return Path(record["file_path"])
    raise ValueError(f"未登记的原图：{style_id}")


class StockDialog(QDialog):
    def __init__(self, parent: QWidget, spec: Optional[StockSpec] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("荒料规格与加工参数")
        self.spec = spec
        fields = [
            ("vendor", "厂家名称", "text"), ("code", "规格编号", "text"),
            ("raw_l_mm", "荒料长 L (mm)", "num"), ("raw_w_mm", "荒料宽 W (mm)", "num"), ("raw_h_mm", "荒料高 H (mm)", "num"),
            ("usable_l_mm", "可用长 (mm)", "num"), ("usable_w_mm", "可用宽 (mm)", "num"), ("usable_h_mm", "可用高 (mm)", "num"),
            ("finished_thickness_mm", "成品厚度 (mm)", "num"), ("kerf_mm", "锯缝 (mm)", "num"), ("allowance_mm", "加工余量 (mm)", "num"),
            ("quantity", "可用数量", "int"), ("cutting_direction", "切割方向", "text"),
        ]
        form = QFormLayout(self)
        self.widgets: Dict[str, Any] = {}
        for key, label, kind in fields:
            if kind == "num":
                widget = QDoubleSpinBox()
                widget.setRange(0.0, 100000.0)
                widget.setDecimals(2)
                widget.setSpecialValueText("未填写")
            elif kind == "int":
                widget = QSpinBox()
                widget.setRange(0, 1000000)
                widget.setSpecialValueText("未填写")
            else:
                widget = QLineEdit()
            current = getattr(spec, key, None) if spec else None
            if isinstance(widget, QLineEdit):
                widget.setText(str(current or ""))
            else:
                widget.setValue(float(current or 0))
            self.widgets[key] = widget
            form.addRow(label, widget)
        self.rotation = QCheckBox("允许旋转")
        self.rotation.setChecked(bool(spec.allow_rotation) if spec else True)
        self.mirror = QCheckBox("允许镜像")
        self.mirror.setChecked(bool(spec.allow_mirror) if spec else False)
        form.addRow("", self.rotation)
        form.addRow("", self.mirror)
        self.notes = QLineEdit(getattr(spec, "notes", "") if spec else "")
        form.addRow("备注", self.notes)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        form.addRow(_note("无通用默认荒料尺寸；留空即“未填写”，加工检查不会给出 PASS。1170×570mm 历史试算不作为默认值。", WARN))

    def to_spec(self) -> StockSpec:
        values: Dict[str, Any] = {}
        for key, widget in self.widgets.items():
            if isinstance(widget, QLineEdit):
                values[key] = widget.text().strip() or None
            elif isinstance(widget, QSpinBox):
                values[key] = int(widget.value()) if widget.value() > 0 else None
            else:
                values[key] = float(widget.value()) if widget.value() > 0 else None
        values["allow_rotation"] = self.rotation.isChecked()
        values["allow_mirror"] = self.mirror.isChecked()
        values["notes"] = self.notes.text().strip()
        if self.spec:
            values["spec_id"] = self.spec.spec_id
        return StockSpec(**values)


class StockPage(QWidget):
    """A2 vendor stock library and per-region fabrication inputs."""

    def __init__(self, window: Any) -> None:
        super().__init__()
        self.window = window
        self._loading = True
        layout = QVBoxLayout(self)
        title = QLabel("荒料规格与加工参数")
        title.setStyleSheet(f"font-size:18px; font-weight:600; color:{TEXT};")
        layout.addWidget(title)
        layout.addWidget(_note("必须录入厂家实际可用尺寸、厚度、锯缝、余量与数量；缺失参数显示为“未填写”，加工门保持 NOT VERIFIED。默认接缝 0mm。"))
        buttons = QHBoxLayout()
        add = QPushButton("新增荒料规格")
        add.clicked.connect(self._add)
        edit = QPushButton("编辑选中规格")
        edit.clicked.connect(self._edit)
        delete = QPushButton("移除规格")
        delete.clicked.connect(self._delete)
        choose = QPushButton("选择区域荒料…")
        choose.clicked.connect(self._choose_stocks)
        for button in (add, edit, delete, choose):
            buttons.addWidget(button)
        buttons.addStretch(1)
        layout.addLayout(buttons)
        self.table = _table(["厂家", "编号", "毛料 L/W/H", "可用 L/W/H", "厚度", "锯缝", "余量", "数量", "缺失参数"])
        layout.addWidget(self.table, 2)
        assign = QGroupBox("区域设置（基础参数）")
        assign_layout = QVBoxLayout(assign)
        self.assign_table = _table(["区域", "启用生成", "主意向图", "选用荒料", "厚度 mm", "最大面积 mm²", "接缝 mm", "级配模式"])
        assign_layout.addWidget(self.assign_table)
        self.assign_table.itemChanged.connect(self._param_edited)
        layout.addWidget(assign, 2)
        layout.addWidget(_note("style_priority 为当前视觉迭代默认：报告 P/M/S 面积但不强行拉比例；enforce_targets 仅在用户明确重新启用时使用。硬几何约束不可通过界面关闭。"))

    def _add_stock_for_smoke(self, values: Dict[str, Any]) -> None:
        """Add a complete stock specification without dialogs (headless smoke)."""
        spec = StockSpec(spec_id=new_id("STK"), **values)
        self.window.apply(f"新增荒料规格 {spec.vendor}/{spec.code}", lambda p: p.stock_specs.append(spec))
        self.refresh()

    def _selected_spec(self) -> Optional[StockSpec]:
        if not self.window.project:
            return None
        row = self.table.currentRow()
        if row < 0:
            return None
        spec_id = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        return next((s for s in self.window.project.stock_specs if s.spec_id == spec_id), None)

    def _add(self) -> None:
        if not self.window.project:
            QMessageBox.information(self, "尚未创建项目", "请先创建或打开项目。")
            return
        dialog = StockDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        spec = dialog.to_spec()

        def mutate(project: Any) -> None:
            project.stock_specs.append(spec)

        self.window.apply(f"新增荒料规格 {spec.vendor}/{spec.code}", mutate)
        self.refresh()

    def _edit(self) -> None:
        spec = self._selected_spec()
        if spec is None:
            return
        dialog = StockDialog(self, spec)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        updated = dialog.to_spec()

        def mutate(project: Any) -> None:
            for idx, item in enumerate(project.stock_specs):
                if item.spec_id == updated.spec_id:
                    project.stock_specs[idx] = updated

        self.window.apply(f"修改荒料规格 {updated.code}", mutate)
        self.refresh()

    def _delete(self) -> None:
        spec = self._selected_spec()
        if spec is None:
            return
        self.window.apply(f"移除荒料规格 {spec.code}", lambda p: setattr(p, "stock_specs", [s for s in p.stock_specs if s.spec_id != spec.spec_id]))
        self.refresh()

    def _choose_stocks(self) -> None:
        if not self.window.project:
            return
        row = self.assign_table.currentRow()
        if row < 0 or not self.window.project.stock_specs:
            QMessageBox.information(self, "选择区域荒料", "请先选择区域，并至少录入一项荒料规格。")
            return
        region = self.window.project.regions[row]
        dialog = QDialog(self)
        dialog.setWindowTitle(f"{region.code} 选用荒料规格")
        dlayout = QVBoxLayout(dialog)
        checks: List[QCheckBox] = []
        for spec in self.window.project.stock_specs:
            check = QCheckBox(f"{spec.vendor} / {spec.code}（缺失：{'、'.join(spec.missing()) or '无'}）")
            check.setChecked(spec.spec_id in region.stock_ids)
            checks.append(check)
            dlayout.addWidget(check)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        dlayout.addWidget(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        selected = [spec.spec_id for spec, check in zip(self.window.project.stock_specs, checks) if check.isChecked()]

        def mutate(project: Any) -> None:
            target = next(r for r in project.regions if r.region_id == region.region_id)
            target.stock_ids = selected

        self.window.apply(f"更新 {region.code} 选用荒料", mutate)
        self.refresh()

    def _param_edited(self, item: QTableWidgetItem) -> None:
        if self._loading or not self.window.project:
            return
        row, column = item.row(), item.column()
        if row >= len(self.window.project.regions) or column in (0, 2, 3):
            return
        region = self.window.project.regions[row]
        value = item.text()
        try:
            if column in (4, 5, 6):
                number = float(value) if value else 0.0
                if number < 0:
                    raise ValueError("参数不能为负")
        except ValueError as exc:
            QMessageBox.warning(self, "参数无效", str(exc))
            self.refresh()
            return

        def mutate(project: Any) -> None:
            target = next(r for r in project.regions if r.region_id == region.region_id)
            if column == 1:
                target.enabled = value == "是"
            elif column == 4:
                target.params["thickness_mm"] = float(value) if value else None
            elif column == 5:
                target.params["max_area_mm2"] = float(value) if value else None
            elif column == 6:
                target.params["joint_width_mm"] = float(value or 0)
            elif column == 7:
                target.params["grade_control_mode"] = value

        self.window.apply(f"更新区域 {region.code} 参数", mutate)

    def refresh(self) -> None:
        self._loading = True
        self.table.setRowCount(0)
        self.assign_table.setRowCount(0)
        project = self.window.project
        if project is None:
            self._loading = False
            return
        for spec in project.stock_specs:
            row = self.table.rowCount()
            self.table.insertRow(row)
            values = [
                spec.vendor, spec.code,
                f"{spec.raw_l_mm or '-'}/{spec.raw_w_mm or '-'}/{spec.raw_h_mm or '-'}",
                f"{spec.usable_l_mm or '-'}/{spec.usable_w_mm or '-'}/{spec.usable_h_mm or '-'}",
                str(spec.finished_thickness_mm or "未填写"), str(spec.kerf_mm if spec.kerf_mm is not None else "未填写"),
                str(spec.allowance_mm if spec.allowance_mm is not None else "未填写"), str(spec.quantity or "未填写"),
                "、".join(spec.missing()) or "无",
            ]
            for col, value in enumerate(values):
                cell = QTableWidgetItem(value)
                if col == 0:
                    cell.setData(Qt.ItemDataRole.UserRole, spec.spec_id)
                self.table.setItem(row, col, cell)
        for region in project.regions:
            row = self.assign_table.rowCount()
            self.assign_table.insertRow(row)
            style = next((s.display_name for s in project.style_entries if s.entry_id == region.style_entry_id), "未选择")
            stock = ",".join(s.code for s in project.stock_specs if s.spec_id in region.stock_ids) or "未选择"
            values = [
                region.code, "是" if region.enabled else "否", style, stock,
                str(region.params.get("thickness_mm") or ""),
                str(region.params.get("max_area_mm2") or ""),
                str(region.params.get("joint_width_mm", 0)),
                str(region.params.get("grade_control_mode", "style_priority")),
            ]
            for col, value in enumerate(values):
                self.assign_table.setItem(row, col, QTableWidgetItem(value))
        self._loading = False


FUTURE_MODULES = {
    "A3 生成工作区": [
        "Engine Port v1.0 能力协商与请求摘要绑定（适配器骨架已备，联调 NOT VERIFIED）",
        "生成任务：进度 / 取消 / 失败 / 过期结果处理",
        "requested / effective seed 与 attempts 记录",
        "真实生成引擎接入（等待 Codex G2/G3）",
    ],
    "A4 质量检查与人工编辑": [
        "设计 / 加工 / 施工交付三道独立验收门显示",
        "石材选择、共享缝联动编辑、局部重排",
        "不合格石材定位与派生物失效标记",
    ],
    "A5 施工图与工程交付": [
        "P/M/S/W 编号与独立大样、相同轮廓+加工签名合并",
        "详细尺寸标注、面积/数量/荒料统计",
        "DXF / CSV / XLSX / PDF 导出（0A/OF/0F 图层规则）",
    ],
    "A6 完整集成": [
        "真实引擎联调与 Windows 安装/升级/卸载",
        "完整功能、异常、稳定性与性能回归",
        "从新建项目到施工交付的完整操作流程",
    ],
}


class FuturePage(QWidget):
    def __init__(self, window: Any, module: str) -> None:
        super().__init__()
        self.window = window
        layout = QVBoxLayout(self)
        title = QLabel(module)
        title.setStyleSheet(f"font-size:18px; font-weight:600; color:{TEXT};")
        layout.addWidget(title)
        badge = QLabel("状态：NOT VERIFIED / 未实现 —— 本页不展示模拟铺装结果，也不冒充生产验收")
        badge.setStyleSheet(f"color:{WARN}; font-weight:600; padding:8px; border:1px solid {BORDER}; background:{DARK_CARD};")
        badge.setWordWrap(True)
        layout.addWidget(badge)
        layout.addWidget(_note("该模块属于后续批次。当前 A3 仅提供真实诊断生成与 CAD 预览。"))
        for item in FUTURE_MODULES.get(module, []):
            row = QHBoxLayout()
            row.addWidget(QLabel("☐"))
            label = QLabel(item)
            label.setWordWrap(True)
            row.addWidget(label, 1)
            layout.addLayout(row)
        layout.addStretch(1)
