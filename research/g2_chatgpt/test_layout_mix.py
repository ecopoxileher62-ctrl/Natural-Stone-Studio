from layout_mix import propose, improves

OLD = dict(count=12, gap=64., equal=.26, error=.087, deviations=5)
NEW = dict(count=11, gap=5., equal=.18, error=.049, deviations=4)


def test_count_direction_and_boundary_floor():
    plan = dict(stock_mm=[1800,1200], piece_count=12, peak_area_mm2=1500000)
    assert propose(plan, OLD, 12, "large", 0)["piece_count"] == 11
    assert propose(plan, OLD, 12, "large", 12)["piece_count"] == 12
    assert propose(plan, OLD, 12, "small", 0)["piece_count"] == 14
    assert propose(plan, NEW, 12, "large", 0) is None
    assert plan["piece_count"] == 12


def test_tradeoffs_keep_original():
    assert improves(OLD, NEW, 12, "large")
    for mode in ("standard", "small"):
        assert not improves(OLD, NEW, 12, mode)
    for field in ("gap", "equal", "error", "deviations"):
        assert not improves(OLD, dict(NEW, **{field: OLD[field]+1}), 12, "large")
    assert not improves(OLD, OLD, 12, "large")


def test_field_keeps_continuous_grade_targets():
    plan = dict(stock_mm=[1800,1200], piece_count=200, placement="reference")
    field = dict(OLD, count=200)
    trial = propose(plan, field, 200, "standard", 0)
    assert trial["continuous_mix"] and not trial.get("whole_board_targets")
    assert trial["piece_count"] == 200
