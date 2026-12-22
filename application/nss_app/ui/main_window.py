"""A1 desktop shell: workspace, navigation, commands and project lifecycle."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from ..domain.commands import CommandStack
from ..services.generation import RealDiagnosticEngine
from .generation_page import GenerationPage
from ..domain.project import Project
from ..services import project_store
from .fabrication_page import DetailPage, StatisticsPage
from .pages import CadPage, FuturePage, OverviewPage, StockPage, StylePage

DARK = "#0D1117"
CARD = "#161B22"
BORDER = "#30363D"
TEXT = "#E6EDF3"
MUTED = "#8B949E"
ACCENT = "#58A6FF"

STYLE_SHEET = f"""
QMainWindow, QWidget {{ background: {DARK}; color: {TEXT}; font-family: 'Microsoft YaHei', 'Segoe UI', sans-serif; font-size: 12px; }}
QListWidget {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 4px; padding: 6px; }}
QListWidget::item {{ padding: 9px 10px; border-radius: 4px; }}
QListWidget::item:selected {{ background: #1F6FEB; color: #FFFFFF; }}
QPushButton {{ background: #21262D; color: {TEXT}; border: 1px solid {BORDER}; border-radius: 4px; padding: 7px 12px; }}
QPushButton:hover {{ background: #30363D; border-color: {ACCENT}; }}
QTableWidget, QListWidget, QTextEdit {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 4px; gridline-color: {BORDER}; }}
QHeaderView::section {{ background: #21262D; color: {MUTED}; border: 1px solid {BORDER}; padding: 5px; }}
QLabel {{ color: {TEXT}; }}
QStatusBar {{ background: {CARD}; color: {MUTED}; }}
QMenuBar {{ background: {CARD}; color: {TEXT}; }}
QMenu {{ background: {CARD}; color: {TEXT}; }}
QToolTip {{ background: {CARD}; color: {TEXT}; border: 1px solid {BORDER}; }}
"""


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Natural Stone Studio — APP-01 原型（A1+A2）")
        self.resize(1380, 860)
        self.setStyleSheet(STYLE_SHEET)
        self.project: Optional[Project] = None
        self.project_path: Optional[Path] = None
        self.assets: Dict[str, bytes] = {}
        self.commands = CommandStack()
        self.engine = RealDiagnosticEngine()
        self.dirty = False

        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(10, 10, 10, 8)
        self.nav = QListWidget()
        self.nav.setFixedWidth(200)
        self.pages = QStackedWidget()
        root.addWidget(self.nav)
        root.addWidget(self.pages, 1)
        self.setCentralWidget(central)

        self.overview = OverviewPage(self)
        self.cad = CadPage(self)
        self.style = StylePage(self)
        self.stock = StockPage(self)
        self.generation = GenerationPage(self)
        self.pages_list = [
            ("00  项目总览", self.overview),
            ("01  CAD 与区域", self.cad),
            ("02  意向图库", self.style),
            ("03  荒料与加工", self.stock),
            ("04  生成工作区 · A3", self.generation),
            ("05  质量检查 · A4", FuturePage(self, "A4 质量检查与人工编辑")),
            ("06  人工编辑 · A4", FuturePage(self, "A4 质量检查与人工编辑")),
            ("07  编号与大样 · A5", DetailPage(self)),
            ("08  统计与导出 · A5", StatisticsPage(self)),
            ("09  集成交付 · A6", FuturePage(self, "A6 完整集成")),
        ]
        for label, page in self.pages_list:
            self.nav.addItem(QListWidgetItem(label))
            self.pages.addWidget(page)
        self.nav.setCurrentRow(0)
        self.nav.currentRowChanged.connect(lambda index: self.pages.setCurrentIndex(index))

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status_label = QLabel("未创建项目")
        self.status.addWidget(self.status_label, 1)
        self.engine_label = QLabel(self.engine.state_label())
        self.status.addPermanentWidget(self.engine_label)

        self._build_menu()
        self.autosave_timer = QTimer(self)
        self.autosave_timer.setInterval(60_000)
        self.autosave_timer.timeout.connect(lambda: self.autosave())
        self.autosave_timer.start()
        self.refresh_all()

    def _build_menu(self) -> None:
        bar = self.menuBar()
        file_menu = bar.addMenu("文件")
        actions = [
            ("新建项目", QKeySequence.StandardKey.New, self.new_project),
            ("打开项目…", QKeySequence.StandardKey.Open, self.open_project),
            ("保存", QKeySequence.StandardKey.Save, self.save_project),
            ("另存为…", QKeySequence("Ctrl+Shift+S"), self.save_as),
        ]
        for text, shortcut, slot in actions:
            action = QAction(text, self)
            action.setShortcut(shortcut)
            action.triggered.connect(slot)
            file_menu.addAction(action)
        file_menu.addSeparator()
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        edit_menu = bar.addMenu("编辑")
        undo = QAction("撤销", self)
        undo.setShortcut(QKeySequence.StandardKey.Undo)
        undo.triggered.connect(self.undo)
        redo = QAction("重做", self)
        redo.setShortcut(QKeySequence("Ctrl+Y"))
        redo.triggered.connect(self.redo)
        edit_menu.addAction(undo)
        edit_menu.addAction(redo)

        import_menu = bar.addMenu("导入")
        cad_action = QAction("导入 DXF…", self)
        cad_action.triggered.connect(lambda: (self.nav.setCurrentRow(1), self.cad.import_cad()))
        style_action = QAction("导入用户意向图…", self)
        style_action.triggered.connect(lambda: (self.nav.setCurrentRow(2), self.style._import_user_image()))
        import_menu.addAction(cad_action)
        import_menu.addAction(style_action)

        help_menu = bar.addMenu("帮助")
        about = QAction("关于与状态说明", self)
        about.triggered.connect(self._about)
        help_menu.addAction(about)

    def _about(self) -> None:
        QMessageBox.information(
            self,
            "关于",
            "Natural Stone Studio APP-01 独立应用原型。\n"
            "已实现：A1 项目持久化/恢复/版本/撤销重做；A2 CAD 导入预览、意向图库、荒料加工参数。\n"
            "现已接入 G2 真实诊断生成与实际 CAD 预览；三道质量门均为 NOT VERIFIED。\n"
            "尚未正式产品验收。",
        )

    # ---------- project lifecycle ----------
    def new_project(self) -> None:
        name, ok = QInputDialog.getText(self, "新建项目", "项目名称：", text="未命名铺装项目")
        if not ok:
            return
        unit, ok2 = QInputDialog.getItem(self, "新建项目", "绘图单位（内部统一为 mm）：", ["mm", "cm", "m", "inch", "ft"], 0, False)
        if not ok2:
            return
        self.create_project(name, unit)

    def create_project(self, name: str, units: str = "mm") -> Project:
        self.project = Project.create(name, units)
        self.project_path = None
        self.assets = {}
        self.commands.clear()
        self.dirty = False
        self.refresh_all()
        return self.project

    def open_project(self) -> None:
        from PySide6.QtWidgets import QFileDialog

        path_text, _ = QFileDialog.getOpenFileName(
            self, "打开 .nssproj 项目", "", "Natural Stone Studio 项目 (*.nssproj)"
        )
        if not path_text:
            return
        recovery = project_store.check_autosave(path_text)
        if recovery and recovery.get("newer"):
            answer = QMessageBox.question(
                self,
                "发现自动恢复点",
                f"检测到 {recovery['saved_at']} 的自动保存（修订 r{recovery['revision']}）。\n"
                "选择“是”恢复自动保存状态；选择“否”打开上次正式保存的项目。",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            use_recovery = answer == QMessageBox.StandardButton.Yes
        else:
            use_recovery = False
        try:
            if use_recovery:
                project, assets, warnings = project_store.recover_autosave_package(path_text)
            else:
                project, assets, warnings = project_store.open_project(path_text)
        except project_store.ProjectStoreError as exc:
            QMessageBox.warning(self, "打开失败", str(exc))
            return
        self.project = project
        self.project_path = Path(path_text)
        self.assets = assets
        self.commands.clear()
        self.dirty = use_recovery
        self.refresh_all()
        if warnings:
            QMessageBox.warning(self, "项目完整性提示", "\n".join(warnings[:20]))
        if use_recovery:
            QMessageBox.information(self, "恢复完成", "已从自动保存点恢复；请在确认后重新保存为正式修订。")

    def save_project(self) -> None:
        if self.project is None:
            QMessageBox.information(self, "保存", "尚未创建项目。")
            return
        if self.project_path is None:
            self.save_as()
            return
        try:
            project_store.save_project(self.project, self.project_path, self.assets)
            project_store.clear_autosave(self.project_path)
            self.dirty = False
            self.refresh_all()
            self.status_label.setText(f"已保存 {self.project_path.name} · r{self.project.revision}")
        except project_store.ProjectStoreError as exc:
            QMessageBox.warning(self, "保存失败", str(exc))

    def save_as(self) -> None:
        from PySide6.QtWidgets import QFileDialog

        if self.project is None:
            return
        path_text, _ = QFileDialog.getSaveFileName(self, "另存为 .nssproj", self.project.name + ".nssproj", "Natural Stone Studio 项目 (*.nssproj)")
        if not path_text:
            return
        path = Path(path_text)
        if path.suffix.lower() != ".nssproj":
            path = path.with_suffix(".nssproj")
        self.project_path = path
        self.save_project()

    def autosave(self, manual: bool = False) -> None:
        if self.project is None or not (self.dirty or manual):
            return
        if self.project_path is None:
            return
        try:
            target = project_store.write_autosave(self.project, self.project_path, self.assets)
        except project_store.ProjectStoreError as exc:
            self.status_label.setText("自动保存失败：" + str(exc))
            return
        self.status_label.setText(f"自动恢复点：{target.name} · r{self.project.revision}（非正式保存）")

    # ---------- commands ----------
    def apply(self, label: str, mutate: Any) -> bool:
        if self.project is None:
            raise RuntimeError("项目尚未创建")
        nxt = self.commands.apply(self.project, label, mutate)
        if nxt is self.project:
            return False
        self.project = nxt
        self.dirty = True
        self.refresh_all()
        self.autosave()
        return True

    def undo(self) -> None:
        if self.project is None:
            return
        nxt = self.commands.undo(self.project)
        if nxt is None:
            self.status_label.setText("没有可撤销的操作")
            return
        self.project = nxt
        self.dirty = True
        self.refresh_all()

    def redo(self) -> None:
        if self.project is None:
            return
        nxt = self.commands.redo(self.project)
        if nxt is None:
            self.status_label.setText("没有可重做的操作")
            return
        self.project = nxt
        self.dirty = True
        self.refresh_all()

    def rollback_in_place(self, project: Project, revision: int) -> None:
        rolled = project_store.rollback(project, revision)
        project.__dict__.clear()
        project.__dict__.update(rolled.__dict__)

    def _assign_smoke(self) -> None:
        """Deterministic bindings for the reproducible headless smoke run."""
        if not self.project or not self.project.style_entries or not self.project.stock_specs:
            return
        style_id = self.project.style_entries[0].entry_id
        stock_id = self.project.stock_specs[0].spec_id

        def mutate(project: Any) -> None:
            for region in project.regions:
                region.style_entry_id = style_id
                region.stock_ids = [stock_id]
                region.params["thickness_mm"] = project.stock_specs[0].finished_thickness_mm

        self.apply("自测绑定：区域主意向图与荒料", mutate)

    def refresh_all(self) -> None:
        for _, page in self.pages_list:
            if hasattr(page, "refresh"):
                page.refresh()
        if self.project:
            status = []
            for region in self.project.regions:
                state, problems = self.project.region_status(region)
                status.append(f"{region.code}:{state}" + (f"({len(problems)}项待补)" if problems else ""))
            self.status_label.setText(
                f"{self.project.name} · r{self.project.revision} · {'未保存' if self.dirty else '已保存'} · "
                + (" ".join(status) or "无区域")
                + " · 设计/加工/交付：NOT VERIFIED"
            )
            self.setWindowTitle(f"Natural Stone Studio — {self.project.name} r{self.project.revision}{' *' if self.dirty else ''} · APP-01 原型")
        else:
            self.status_label.setText("未创建项目 · 设计/加工/交付：NOT VERIFIED")
            self.setWindowTitle("Natural Stone Studio — APP-01 原型（A1+A2）")
        self.engine_label.setText(self.engine.state_label())

    def closeEvent(self, event: Any) -> None:  # noqa: N802
        if self.generation.busy():
            event.ignore()
            self.status_label.setText("真实生成正在运行，请等待生成结束后退出。")
            return
        if self.dirty and self.project and self.project_path:
            self.autosave(manual=True)
        event.accept()


def install_chinese_font(app: QApplication) -> None:
    """Register a local Chinese font so offscreen/headless screenshots are readable."""
    from PySide6.QtGui import QFont, QFontDatabase

    for font_path in ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/simhei.ttf"):
        if Path(font_path).exists():
            QFontDatabase.addApplicationFont(font_path)
    app.setFont(QFont("Microsoft YaHei", 9))


def run(argv: Optional[list[str]] = None) -> int:
    import sys

    app = QApplication(argv if argv is not None else sys.argv)
    app.setStyle("Fusion")
    install_chinese_font(app)
    from .workbench import Workbench
    window = Workbench()
    window.show()
    return app.exec()
