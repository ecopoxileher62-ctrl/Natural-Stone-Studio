"""A5 pages: the numbering index with its detail drawings, and the statistics.

Both pages read the current version of the project and never change it.
They show what the engine produced: the outlines of the stones, their
numbers, their grades and the measurements the workshop needs. The source
is the result of the last real generation, one envelope per region.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..services import fabrication
from .pages import MUTED, TEXT, _note, _table

DETAIL_COLUMNS = 4


def generation_regions(window: Any) -> List[Dict[str, Any]]:
    """The region geometries of the last real generation.

    The engine writes one result envelope per region. The envelopes are
    read from the run directory of the generation that is still current
    for the project; a project that was changed in the meantime has no
    current result and the pages say so.
    """
    page = getattr(window, "generation", None)
    result = getattr(page, "result", None) if page is not None else None
    if not result:
        return []
    binding = getattr(page, "binding", None)
    key = page._project_key() if page is not None else None
    if binding is not None and key is not None and binding != key:
        return []
    manifest = result.get("manifest") or {}
    root = Path(result.get("directory", "")) / "result"
    regions: List[Dict[str, Any]] = []
    for index, row in enumerate(manifest.get("regions") or [], 1):
        envelope = root / str(row.get("result_envelope", ""))
        if not envelope.is_file():
            continue
        try:
            data = json.loads(envelope.read_text(encoding="utf8"))
        except (OSError, ValueError):
            continue
        geometry = (data.get("payload") or {}).get("geometry") or {}
        regions.append({"region": index, "geometry": geometry,
                        "envelope": str(envelope)})
    return regions


def region_stocks(window: Any) -> Dict[int, Dict[str, Any]]:
    """The stock of every region of the project, by region number."""
    project = getattr(window, "project", None)
    if project is None:
        return {}
    out: Dict[int, Dict[str, Any]] = {}
    for index, region in enumerate(project.regions or [], 1):
        spec = None
        for stock_id in region.stock_ids or []:
            spec = next((s for s in project.stock_specs if s.spec_id == stock_id), None)
            if spec is not None:
                break
        if spec is None:
            continue
        out[index] = {
            "code": spec.code, "spec_id": spec.spec_id,
            "usable_l_mm": spec.usable_l_mm, "usable_w_mm": spec.usable_w_mm,
            "usable_h_mm": spec.usable_h_mm, "kerf_mm": spec.kerf_mm,
            "allowance_mm": spec.allowance_mm,
            "cutting_direction": spec.cutting_direction,
            "thickness_mm": (region.params or {}).get("thickness_mm"),
        }
    return out


def signature_for(window: Any):
    """The machining signature of a stone, by the region it is in."""
    stocks = region_stocks(window)

    def signature(record: Dict[str, Any]) -> str:
        stock = stocks.get(record.get("region")) or {}
        return fabrication.machining_signature(stock, stock.get("thickness_mm"))

    return signature


class _FabricationPage(QWidget):
    """The shared part of the two A5 pages."""

    def __init__(self, window: Any, title: str, note: str) -> None:
        super().__init__()
        self.window = window
        self.records: List[Dict[str, Any]] = []
        self.index: Dict[Any, Dict[str, Any]] = {}
        self.regions: List[Dict[str, Any]] = []
        self.stats: Dict[str, Any] = {}
        layout = QVBoxLayout(self)
        heading = QLabel(title)
        heading.setStyleSheet(f"font-size:18px; font-weight:600; color:{TEXT};")
        layout.addWidget(heading)
        self.summary = _note(note)
        layout.addWidget(self.summary)

    def load(self) -> bool:
        self.regions = generation_regions(self.window)
        self.records = fabrication.records_from_regions(self.regions)
        self.index = fabrication.shape_index(self.records, signature_for(self.window))
        return bool(self.records)

    def stock_totals(self) -> Dict[str, Any]:
        stocks = region_stocks(self.window)
        kerf = next((s.get("kerf_mm") for s in stocks.values() if s.get("kerf_mm")), 0.0)
        allowance = next((s.get("allowance_mm") for s in stocks.values()
                          if s.get("allowance_mm")), 0.0)
        return {"kerf_mm": kerf, "allowance_mm": allowance}


class DetailPage(_FabricationPage):
    """A5 numbering index and detail drawings of the current version."""

    def __init__(self, window: Any) -> None:
        super().__init__(window, "编号与大样",
                         "尚未生成铺装版本。")
        layout = self.layout()
        self.table = _table(["大样号", "长度(mm)", "宽度(mm)", "面积(m²)", "等级", "块数", "编号"])
        layout.addWidget(self.table, 1)
        actions = QHBoxLayout()
        self.detail_button = QPushButton("导出大样图 DXF…")
        self.detail_button.clicked.connect(self.export_detail)
        self.index_button = QPushButton("导出编号索引 CSV…")
        self.index_button.clicked.connect(self.export_index)
        actions.addWidget(self.detail_button)
        actions.addWidget(self.index_button)
        actions.addStretch(1)
        layout.addLayout(actions)
        layout.addWidget(_note(
            "大样按 1:1 出图，每个唯一轮廓一张；编号索引列出每一块石材所属的大样号。", MUTED))
        self.refresh()

    def refresh(self) -> None:
        self.table.setRowCount(0)
        if not self.load():
            self.summary.setText("尚未生成铺装版本，或项目已改动、结果已过期。")
            self.detail_button.setEnabled(False)
            self.index_button.setEnabled(False)
            return
        self.detail_button.setEnabled(True)
        self.index_button.setEnabled(True)
        reused = sum(1 for entry in self.index.values() if entry["count"] > 1)
        self.summary.setText(
            f"{len(self.records)} 块石材，{len(self.index)} 种轮廓"
            + (f"，其中 {reused} 种由多块共用" if reused else "，轮廓各不相同")
            + "。大样按 1:1 出图，编号索引列出每一块。")
        for entry in list(self.index.values())[:2000]:
            row = self.table.rowCount()
            self.table.insertRow(row)
            grades = "、".join(f"{k}×{v}" for k, v in entry["grades"].items())
            numbers = "、".join(entry["numbers"][:6])
            if len(entry["numbers"]) > 6:
                numbers += f" 等 {len(entry['numbers'])} 块"
            for column, value in enumerate([
                entry["code"], f"{entry['length_mm']:.0f}", f"{entry['width_mm']:.0f}",
                f"{entry['area_mm2'] / 1_000_000:.4f}", grades, str(entry["count"]), numbers]):
                self.table.setItem(row, column, QTableWidgetItem(value))

    def export_detail(self) -> None:
        if not self.index:
            return
        name = QFileDialog.getSaveFileName(self, "导出大样图", "大样图.dxf", "DXF (*.dxf)")[0]
        if not name:
            return
        try:
            path = fabrication.write_detail_sheet(self.index, Path(name),
                                                  columns=DETAIL_COLUMNS)
        except Exception as exc:
            QMessageBox.warning(self, "导出失败", str(exc))
            return
        self.window.statusBar().showMessage(
            f"已导出大样图 {len(self.index)} 种轮廓：{Path(path).name}")

    def export_index(self) -> None:
        if not self.records:
            return
        name = QFileDialog.getSaveFileName(self, "导出编号索引", "编号索引.csv", "CSV (*.csv)")[0]
        if not name:
            return
        path = fabrication.write_number_index(self.records, self.index, Path(name))
        self.window.statusBar().showMessage(
            f"已导出编号索引 {len(self.records)} 块：{Path(path).name}")


class StatisticsPage(_FabricationPage):
    """A5 statistics and exports of the current version."""

    def __init__(self, window: Any) -> None:
        super().__init__(window, "统计与导出",
                         "尚未生成铺装版本。")
        layout = self.layout()
        self.table = _table(["区域 / 等级", "块数", "面积(m²)", "荒料估算(m²)", "备注"])
        layout.addWidget(self.table, 1)
        actions = QHBoxLayout()
        self.csv_button = QPushButton("导出统计 CSV…")
        self.csv_button.clicked.connect(self.export_csv)
        self.plan_button = QPushButton("导出施工图 DXF…")
        self.plan_button.clicked.connect(self.export_plan)
        actions.addWidget(self.csv_button)
        actions.addWidget(self.plan_button)
        actions.addStretch(1)
        layout.addLayout(actions)
        layout.addWidget(_note(
            "荒料估算 = 每块石材外接矩形加锯缝与留边后的面积之和，是用料估算，不是套裁结果。", MUTED))
        self.refresh()

    def refresh(self) -> None:
        self.table.setRowCount(0)
        if not self.load():
            self.summary.setText("尚未生成铺装版本，或项目已改动、结果已过期。")
            self.csv_button.setEnabled(False)
            self.plan_button.setEnabled(False)
            return
        self.csv_button.setEnabled(True)
        self.plan_button.setEnabled(True)
        self.stats = fabrication.statistics(self.records, self.index, self.stock_totals())
        self.summary.setText(
            f"{self.stats['stones']} 块石材，铺装面积 "
            f"{self.stats['total_area_mm2'] / 1_000_000:.3f} m²，荒料估算 "
            f"{self.stats['total_stock_mm2'] / 1_000_000:.3f} m²。")
        for region, row in self.stats["regions"].items():
            self._row(f"区域 {region}", row["count"], row["area_mm2"], row["stock_mm2"],
                      "、".join(f"{k}:{v}" for k, v in row["grades"].items()))
        for grade, row in self.stats["grades"].items():
            self._row(f"等级 {grade}", row["count"], row["area_mm2"], None, "")
        self._row("合计", self.stats["stones"], self.stats["total_area_mm2"],
                  self.stats["total_stock_mm2"], "")

    def _row(self, label: str, count: int, area: float, stock: Optional[float],
             note: str) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        values = [label, str(count), f"{area / 1_000_000:.4f}",
                  "" if stock is None else f"{stock / 1_000_000:.4f}", note]
        for column, value in enumerate(values):
            self.table.setItem(row, column, QTableWidgetItem(value))

    def export_csv(self) -> None:
        if not self.records:
            return
        name = QFileDialog.getSaveFileName(self, "导出统计", "铺装统计.csv", "CSV (*.csv)")[0]
        if not name:
            return
        path = fabrication.write_statistics_csv(self.stats, Path(name))
        self.window.statusBar().showMessage(f"已导出统计：{Path(path).name}")

    def export_plan(self) -> None:
        if not self.regions:
            return
        name = QFileDialog.getSaveFileName(self, "导出施工图", "铺装施工图.dxf", "DXF (*.dxf)")[0]
        if not name:
            return
        try:
            report = fabrication.write_construction_dxf(self.regions, Path(name))
        except Exception as exc:
            QMessageBox.warning(self, "导出失败", str(exc))
            return
        self.window.statusBar().showMessage(
            f"已导出施工图：{report['faces']} 块编号、{report['seams']} 条共享缝。")
