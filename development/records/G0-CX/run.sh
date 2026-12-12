#!/usr/bin/env bash
# Run from repository root. Keep failures and evidence outside the checkout.
set -eu
D=$PWD/development/records/G0-CX
T=$(mktemp -d)
echo "Evidence: $T"
python3 tools/verify_governance.py
python3 tools/verify_recovery.py --extract "$T/audit"
python3 -m venv "$T/env"
source "$T/env/bin/activate"
python -m pip install -r "$D/requirements.txt"
python -m pip install --no-deps --target "$T/alt" shapely==2.1.2
cd "$T/audit/NaturalStoneStudio-0.8.6-dev"
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.
python "$D/lineage.py" >"$T/lineage.txt"
python "$D/probe.py" >"$T/probe.txt" 2>&1
status=0
python "$D/inspect_failure.py" >"$T/inspect.txt" 2>&1 || status=1
suite() {
    python -m pytest -p no:cacheprovider -v tests/test_{ab_baseline_regression,reference_*,visual_baseline_ranking_legacy_metric,candidate_portfolio,global_dual_optimizer,visual_semantic_edge_consistency,cross_module_semantic_edge_invariant}.py >"$T/$1.txt" 2>&1 || status=1
}
suite pytest
python "$D/fixture.py" >"$T/base.jsonl"
OPENBLAS_NUM_THREADS=1 python "$D/fixture.py" >"$T/single.jsonl"
export PYTHONPATH=.:$T/alt
suite compare
python "$D/fixture.py" >"$T/alt.jsonl"
exit "$status"
