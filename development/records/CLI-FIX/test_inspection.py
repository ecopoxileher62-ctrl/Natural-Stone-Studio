import ast
import inspect
import pytest
from natural_stone_studio import __main__ as cli
from natural_stone_studio.visual_baseline import quality


@pytest.mark.parametrize('style,count,expected', [('STYLE_DENSE',39,.16),('STYLE_DENSE',40,.30),('STYLE_LARGE',40,.16),('CUSTOM',40,.16)])
def test_inspection_uses_explicit_style(monkeypatch,style,count,expected):
    class ReachedInspection(Exception):
        pass
    def stop(stones,topology,*,semantic_edges,max_deficit):
        assert semantic_edges is True
        assert max_deficit == expected
        raise ReachedInspection
    monkeypatch.setattr(quality,'inspect',stop)
    with pytest.raises(ReachedInspection):
        cli._inspect_candidate(dict.fromkeys(range(count)),None,None,style_id=style)


def test_both_dispatch_branches_pass_resolved_style():
    tree=ast.parse(inspect.getsource(cli._generate))
    calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='_inspect_candidate']
    assert len(calls)==2
    assert all(any(k.arg=='style_id' and isinstance(k.value,ast.Name) and k.value.id=='style_id' for k in n.keywords) for n in calls)
