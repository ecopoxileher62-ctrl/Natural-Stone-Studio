from ._bootstrap import REPO_ROOT
from nss_app.services import planar


def test_cad_span_junction_fixed_and_interior_contact_free(monkeypatch):
    monkeypatch.syspath_prepend(str(planar.engine_path()))
    from planar_joint import boundary_plan
    edges = [
        dict(nodes=[25, 26], source_interval=[9, 0, .2]),
        dict(nodes=[26, 27], source_interval=[9, .2, 1]),
        dict(nodes=[28, 27], source_interval=[10, 1, 0]),
        dict(nodes=[26, 31], source_interval=None),
    ]
    rows = [dict(span=9, movable=[(0, 26), (1, 27)]),
            dict(span=10, movable=[(1, 27)])]
    def original(edges, curves):
        return rows

    plan = boundary_plan(edges, [], original=original)
    assert plan[0]["movable"] == [(0, 26)]
    assert plan[1]["movable"] == []
    assert len(rows[0]["movable"]) == 2
