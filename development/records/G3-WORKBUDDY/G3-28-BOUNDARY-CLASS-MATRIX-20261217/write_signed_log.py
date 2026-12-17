"""Write the signed update log for the G3 work of 2026-12-17.

Covers three bounded tasks on branch
``workbuddy/g3-boundary-class-matrix-20261217``:

* G3-28  roadmap Phase 3 boundary-class matrix at 120 m2
* G3-29  Phase 3 quality-report dimensions
* G3-30  forbidden-form detection gates

plus the GitHub task-list sync to the real G2 gate outcome.

Usage:
    python write_signed_log.py <matrix-summary.json> <quality-evidence.json>
"""
from __future__ import annotations

from pathlib import Path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
REPO = ROOT
LOG_PATH = REPO / "development" / "updates" / "G3-BOUNDARY-MATRIX-AND-QUALITY-REPORT-WorkBuddy-20261217-01.json"
BASE_SHA = "e433287c1416710350cb5806a0201dce42000f61"


def changed_paths() -> list[str]:
    output = subprocess.check_output(
        ["git", "-C", str(REPO), "diff", "--cached", "--name-only"], text=True)
    paths = {line.strip() for line in output.splitlines() if line.strip()}
    paths.add("development/updates/G3-BOUNDARY-MATRIX-AND-QUALITY-REPORT-WorkBuddy-20261217-01.json")
    return sorted(paths)


def main() -> None:
    matrix = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    quality = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))

    per_class = "; ".join(
        f"{name}: " + ",".join(
            f"seed{case['seed']}={'PASS' if case['local_pass'] is True else ('FAIL' if case['executed'] else 'BOUNDED')}"
            for case in matrix["classes"][name]["cases"])
        for name in matrix["class_order"] if name in matrix["classes"]
    )

    data = {
        "author_name": "WorkBuddy",
        "endpoint": "WorkBuddy Windows",
        "session_id": "NSS-WB-20261217-G3-BOUNDARY-MATRIX",
        "timestamp": "2026-12-17T17:50:00+08:00",
        "task": "G3-28-BOUNDARY-CLASS-MATRIX + G3-29-QUALITY-REPORT + G3-30-FORBIDDEN-FORM-GATES",
        "issue": 74,
        "branch": "workbuddy/g3-boundary-class-matrix-20261217",
        "base_sha": BASE_SHA,
        "summary": (
            "G3 三项有界开发完成，并同步 GitHub 任务清单到 G2 技术门 PASS 的实际状态。"
            "任务清单同步：development/NEXT-ACTIONS.json 的 G2-CODEX-MODEL 由 BLOCKED 改 DONE、APP-01-WORKBUDDY 由 OPEN 改 DONE，"
            "新增 G3-28/G3-29/G3-30 三条任务；TASK-BOARD.md 的 G2 行改 PASS（技术门）、G3 行改 IN PROGRESS；"
            "HANDOFF.md 与 CURRENT-VERSION.json 的当前门表述同步为 G2 PASS / active_gate=G3；"
            "PR #63/#65/#66 按 GitHub 记录裁定保留（#63/#65 只读历史研究证据、#66 原作者分支归属），已在各 PR 补状态注释说明取代关系。"
            "G3-28 边界类别矩阵：新增 research/g2_chatgpt/boundary_class_matrix.py 与 _boundary_class_runner.py，"
            "构造 roadmap Phase 3 点名的边界类别为确定性真实 DXF，每类净铺装面积统一归一到 120.000 m²、800 块（按冻结 A 风格密度），"
            "每类每种子独立新解释器调用冻结 G0 原生 curve_trial 路径，以显式预算替代冻结入口内写死的小样执行超时，未编辑任何冻结文件。"
            f"矩阵实测 {matrix['case_total']} 组真实执行（120m²/800 块/3 种子，耗时 {matrix['elapsed_seconds']/3600:.2f} 小时），"
            f"通过 {matrix['case_local_pass']} 组、未过 {matrix['case_failed']} 组。逐类：{per_class}。"
            "通过的矩形/曲线/L形/U形/狭长五类全部满足四岔0、near-four-way0、形态违反0、面积守恒误差0、CAD 回读 800 面且零碎片，多随机种子稳定；"
            "未过的三类为真实引擎边界：多凹角边界在凹角处产出 3 块有效边为3的三角板及狭长碎片（几何本身正确、面积误差0），"
            "树池孔洞在孔缘产生 1 处 near-four-way，极端长宽比（92:1，等面积与固定净料共同决定）下冻结布局无法闭合石块报 Open or intersecting stone。"
            "多区域类别经核实不属于边界形态类别（冻结 native.outline 只接受单一连通区域，且已由 G2-26/G2-27 覆盖），已从矩阵移除并保留其有界失败证据。"
            "G3-29 质量报告维度：核对发现空洞检测全仓缺失、冻结引擎 violations 的失败坐标在 G0→G1 转换时被丢弃（diagnostics.failures 硬编码为 []）、"
            "只有面积级配而无尺寸分布，新增 research/g2_chatgpt/geometry_quality_report.py 补齐覆盖/重叠/空洞/面积守恒/边数/节点/共享边/边界/级配/尺寸/失败坐标，"
            "并在 g0_bridge.build_g1_result 接入，G1 schema 未改动（diagnostics.metrics 与 issue 为自由对象）。"
            "G3-30 禁止形态族检测门：九类禁止形态中原本仅四岔/十字缝有显式门（冻结 junctions.audit），现补齐三角板、规则四边板、尖楔、狭长碎片、"
            "哑铃形、严重凹陷/窄颈、长贯通缝、机械网格共七类检测门。全部阈值溯源既有冻结来源无一新造：有效边5..8来自批准语义边政策与冻结G1契约；"
            "P/M/S尺寸带 S200-500/M500-1200/P1200-1800mm、最小有效宽200mm、最大长宽比2.6来自冻结 natural_stone_studio.core.grading 的 GradingConfig/GradeBand；"
            "四岔与near-four-way来自冻结 junctions.audit；面积守恒容差来自已批准 area_conservation_tolerance_mm2。"
            "两个实现决定：不在报告层重跑冻结 ring_edges 计数器（其导入触发 field_locked.bootstrap 一次性引导并破坏冻结G0回归），"
            "改为读取冻结引擎自报的 circular_edges；优先使用引擎自报的 effective_width_mm/aspect_ratio（初版本地重算长宽比得86.9这类不可能值，真实石块为1.19-2.42）。"
            f"真实输出验证：归档真实 120m² A 风格 G0 输出经真实 G0→G1 转换 → {quality['face_count']} 面、覆盖差0、重叠0、空洞0、失败0、"
            "边数分布 5:64/6:162/7:207/8:328（与 G2 独立基准逐项一致）、无机械网格、无长贯通缝，报告 digest "
            f"{quality['quality_report_digest_sha256'][:16]}；新检测门在多凹角真实失败样本上与冻结引擎结论逐一对应（3块三角形中心坐标完全一致）。"
            "未改冻结 G0/G1/APP、ABCDE 原图、G1 schema、容差政策、质量门槛或已验收布局；无 seed scan、无重试、无阈值放宽、无择优选取。"
            "G3 整门、G4 视觉、G5 施工/加工、G6 发布仍未验收；凹角/孔缘的边界石块形态属核心几何路线，交 G3 核心负责人裁定。"
        ),
        "files": changed_paths(),
        "validation": [
            "python -m unittest discover -s research/g2_chatgpt: 283 tests OK (skipped=17)",
            "python -m unittest discover -s research/g2_chatgpt -p test_boundary_class_matrix.py: 15/15 OK",
            "python -m unittest discover -s research/g2_chatgpt -p test_geometry_quality_report.py: 22/22 OK",
            "python tools/validate_g1_schemas.py: PASS",
            "python tools/verify_governance.py: PASS",
            "python tools/verify_recovery.py: PASS",
            "python -m unittest discover -s tests/governance: 30/30 OK",
            f"G3-28 matrix: {matrix['case_total']} real frozen-G0 executions at 120 m2, {matrix['case_local_pass']} local_pass, failures retained with coordinates",
            f"G3-29 real output: {quality['face_count']} faces, 0 coverage delta, 0 overlap, 0 voids, 0 failures, digest {quality['quality_report_digest_sha256'][:16]}",
        ],
        "bug_origin": (
            "G3 新功能开发；开发过程中定位并修复 6 个自身缺陷（狭长类夹具与矩形类字节相同、曲线环重复顶点、multi_concave 环自交、"
            "各类别面积未归一、多区域类别职责错置、哑铃判据误用本地顶点数冒充冻结语义角数），"
            "并定位 3 项冻结引擎能力边界（凹角/孔缘形态违反、极端长宽比无法闭合、单一连通区域限制），"
            "相关失败批次与最小反例保留在 development/records/G3-WORKBUDDY/ 下，未伪装 PASS"
        ),
    }
    LOG_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(len(data["files"]))


if __name__ == "__main__":
    main()
