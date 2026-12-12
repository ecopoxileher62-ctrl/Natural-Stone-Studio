import importlib.util
from pathlib import Path
import pytest
from shapely.geometry import box
from natural_stone_studio.core import global_graph_generator as module

@pytest.mark.parametrize('length',[199.999,200,499.999,500,1199.999,1200,1800,1800.001])
def test_classification_and_score_unchanged(length):
    polygon=box(0,0,length,400)
    grade=module._measure_grade(polygon)
    score=module._shape_score(polygon,400000,'M')
    spec=importlib.util.spec_from_file_location('shared',Path(__file__).with_name('shared_measure.py'))
    shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
    original_grade,original_score=module._measure_grade,module._shape_score
    try:
        shared.apply(module)
        assert module._measure_grade(polygon)==grade
        assert module._shape_score(polygon,400000,'M')==score
    finally:
        module._measure_grade,module._shape_score=original_grade,original_score
