"""Actual G2 diagnostic generation workspace. No simulated layout."""
from copy import deepcopy
from pathlib import Path
import shutil
from uuid import uuid4

from PySide6.QtCore import QPointF, QThread, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QFileDialog, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)


class CadResultCanvas(QWidget):
    def __init__(self):
        super().__init__()
        self.paths = []
        self.setMinimumHeight(300)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#F5F5F2"))
        points = [p for _, path in self.paths for p in path]
        if not points:
            painter.end()
            return
        x0, y0 = min(p[0] for p in points), min(p[1] for p in points)
        x1, y1 = max(p[0] for p in points), max(p[1] for p in points)
        scale = min(max(1, self.width()-40)/max(x1-x0, 1),
                    max(1, self.height()-40)/max(y1-y0, 1))
        ox = (self.width()-(x1-x0)*scale)/2
        oy = (self.height()-(y1-y0)*scale)/2
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for layer, path in self.paths:
            pen = QPen(QColor("#203843" if layer == "0A-景观主线" else "#333333"))
            pen.setWidthF(1.6 if layer == "0A-景观主线" else 0.8)
            painter.setPen(pen)
            for a, b in zip(path, path[1:]):
                painter.drawLine(QPointF(ox+(a[0]-x0)*scale, oy+(y1-a[1])*scale),
                                 QPointF(ox+(b[0]-x0)*scale, oy+(y1-b[1])*scale))
        painter.end()


class GenerationJob(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, engine, project, assets, root, seed, parent):
        super().__init__(parent)
        self.engine, self.project, self.assets = engine, project, assets
        self.root, self.seed = root, seed

    def run(self):
        try:
            self.succeeded.emit(self.engine.generate(
                self.project, self.assets, self.root, seed=self.seed))
        except Exception as exc:
            self.failed.emit(f"{getattr(exc, 'code', type(exc).__name__)}: {exc}")


class GenerationPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.job = None
        self.result = None
        self.run_directory = None
        self.binding = None
        self.generation_error = None
        layout = QVBoxLayout(self)
        title = QLabel("生成工作区")
        title.setStyleSheet("font-size: 18px; font-weight: 600;")
        layout.addWidget(title)
        info = QLabel("真实核心诊断：使用已绑定的登记原图、原始 CAD、荒料和接缝参数。"
                      "当前限密拼、已支持风格及独立单外轮廓区域；结果不是正式施工图。")
        info.setWordWrap(True)
        layout.addWidget(info)
        actions = QHBoxLayout()
        self.generate_button = QPushButton("生成铺装（诊断）")
        self.generate_button.clicked.connect(self.choose_output)
        actions.addWidget(self.generate_button)
        actions.addWidget(QLabel("随机种子"))
        self.seed = QSpinBox()
        self.seed.setRange(0, 2147483647)
        self.seed.setValue(44)
        actions.addWidget(self.seed)
        self.export_button = QPushButton("保存实际 DXF…")
        self.export_button.clicked.connect(self.export_dxf)
        actions.addWidget(self.export_button)
        actions.addStretch()
        layout.addLayout(actions)
        self.status = QLabel("请先创建项目、导入 CAD 并绑定意向图和荒料。")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.canvas = CadResultCanvas()
        layout.addWidget(self.canvas, 1)
        self.refresh()

    def _project_key(self):
        p = self.window.project
        return (p.project_id, p.revision, p.state_hash()) if p else None

    def busy(self):
        return self.job is not None

    def refresh(self):
        if not self.busy() and self.binding != self._project_key():
            self.result = None
            self.canvas.paths = []
            self.canvas.update()
            self.status.setText("项目已变化；请重新生成。")
        self.generate_button.setEnabled(self.window.project is not None and not self.busy())
        self.export_button.setEnabled(self.result is not None and self.binding == self._project_key() and not self.busy())

    def choose_output(self):
        folder = QFileDialog.getExistingDirectory(self, "选择诊断结果保存目录")
        if folder:
            self.start_generation(folder, seed=self.seed.value())

    def start_generation(self, output_root, *, seed=44):
        if self.busy() or self.window.project is None:
            return False
        self.result, self.generation_error = None, None
        self.canvas.paths = []
        self.canvas.update()
        self.binding = self._project_key()
        self.run_directory = Path(output_root) / ("NSS-run-" + uuid4().hex[:12])
        self.status.setText("正在真实生成，请等待；本次输入快照和结果将保存在 " + str(self.run_directory))
        self.job = GenerationJob(self.window.engine, deepcopy(self.window.project),
                                 dict(self.window.assets), self.run_directory, seed, self)
        self.job.succeeded.connect(self._success)
        self.job.failed.connect(self._failure)
        self.job.finished.connect(self._finished)
        self.refresh()
        self.job.start()
        return True

    def _success(self, result):
        if self.binding != self._project_key():
            self.status.setText("生成期间项目已修改；旧版本结果已保存，但不显示为当前项目。")
            return
        self.result = result
        self.canvas.paths = result["paths"]
        self.canvas.update()
        m = result["manifest"]
        self.status.setText(f"诊断生成完成 · {m['faces']} 块 · {m['seams']} 条单线缝 · "
                            f"{m['area_mm2']/1e6:.3f} m² · 生产/视觉 NOT VERIFIED\n{result['directory']}")

    def _failure(self, message):
        self.generation_error = message
        self.status.setText("生成未完成：" + message + "\n证据目录：" + str(self.run_directory))

    def _finished(self):
        job, self.job = self.job, None
        job.deleteLater()
        self.refresh()

    def export_dxf(self):
        if self.result is None or self.binding != self._project_key():
            return
        path, _ = QFileDialog.getSaveFileName(self, "保存实际诊断 DXF", "paving-diagnostic.dxf", "DXF (*.dxf)")
        if path:
            target = Path(path).with_suffix(".dxf")
            try:
                if target.resolve() != Path(self.result["cad"]).resolve():
                    shutil.copy2(self.result["cad"], target)
                self.status.setText("实际诊断 DXF 已保存：" + str(target) + "（非正式施工图）")
            except OSError as exc:
                self.status.setText("导出失败：" + str(exc))
