"""Read-only CAD boundary preview canvas (normalized derivative display)."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget


class BoundaryCanvas(QWidget):
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.boundaries: List[Tuple[Dict[str, Any], str]] = []
        self.highlight: Optional[str] = None
        self.setMinimumHeight(320)
        self.setAutoFillBackground(True)

    def set_boundaries(self, items: List[Tuple[Dict[str, Any], str]], highlight: Optional[str] = None) -> None:
        self.boundaries = items
        self.highlight = highlight
        self.update()

    def clear(self) -> None:
        self.boundaries = []
        self.highlight = None
        self.update()

    def _bounds(self) -> Optional[Tuple[float, float, float, float]]:
        xs: List[float] = []
        ys: List[float] = []
        for boundary, _ in self.boundaries:
            for ring in boundary.get("rings", []):
                for point in ring.get("points", []):
                    xs.append(float(point[0]))
                    ys.append(float(point[1]))
        if not xs or not ys:
            return None
        return min(xs), min(ys), max(xs), max(ys)

    def paintEvent(self, event: Any) -> None:  # noqa: N802 - Qt naming
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#0D1117"))
        bounds = self._bounds()
        if bounds is None:
            painter.setPen(QColor("#8B949E"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "尚未导入 CAD 边界\n点击「导入 DXF」开始")
            return
        min_x, min_y, max_x, max_y = bounds
        width = max(max_x - min_x, 1e-6)
        height = max(max_y - min_y, 1e-6)
        margin = 42.0
        scale = min((self.width() - 2 * margin) / width, (self.height() - 2 * margin) / height)
        off_x = (self.width() - width * scale) / 2.0
        off_y = (self.height() - height * scale) / 2.0

        def to_screen(point: List[float]) -> QPointF:
            return QPointF(off_x + (float(point[0]) - min_x) * scale, self.height() - off_y - (float(point[1]) - min_y) * scale)

        for boundary, label in self.boundaries:
            selected = boundary.get("boundary_id") == self.highlight
            for ring in boundary.get("rings", []):
                role = ring.get("role", "outer")
                if role == "outer":
                    color, width_pen, style = (QColor("#58A6FF"), 2.6, Qt.PenStyle.SolidLine) if selected else (QColor("#E6EDF3"), 1.8, Qt.PenStyle.SolidLine)
                elif role == "hole":
                    color, width_pen, style = QColor("#8B949E"), 1.4, Qt.PenStyle.DashLine
                else:
                    color, width_pen, style = QColor("#D29922"), 1.4, Qt.PenStyle.DotLine
                pen = QPen(color, width_pen if selected or role == "outer" else width_pen, style)
                painter.setPen(pen)
                pts = [to_screen(p) for p in ring.get("points", [])]
                for a, b in zip(pts, pts[1:] + pts[:1]):
                    painter.drawLine(a, b)
            outers = [r for r in boundary.get("rings", []) if r.get("role") == "outer"]
            if outers:
                center = to_screen(outers[0]["points"][0])
                painter.setPen(QColor("#7EE787") if selected else QColor("#8B949E"))
                painter.drawText(center + QPointF(6, -6), label)
        painter.setPen(QColor("#6E7681"))
        painter.drawText(10, 18, f"单位 mm  |  比例约 1:{max(width, height) / max(self.width(), 1):.1f}  |  外轮廓=白/蓝 孔洞=虚线 障碍=点线")
