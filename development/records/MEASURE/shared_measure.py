"""Scoped candidate optimization retaining exact measurements and classification."""
import inspect

def apply(module):
    source=inspect.getsource(module._measure_grade)
    source=source.replace('minimum_short_mm: float = 200.0)', 'minimum_short_mm: float = 200.0, *, measured_sides=None)')
    old="""    rect=poly.minimum_rotated_rectangle
    pts=list(rect.exterior.coords)[:-1]
    lens=[hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(pts,pts[1:]+pts[:1])]"""
    assert old in source
    source=source.replace(old,"""    if measured_sides is None:
        rect=poly.minimum_rotated_rectangle
        pts=list(rect.exterior.coords)[:-1]
        lens=[hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(pts,pts[1:]+pts[:1])]
    else:
        lens=measured_sides""")
    score=inspect.getsource(module._shape_score)
    assert score.count('grade=_measure_grade(poly)')==1
    score=score.replace('grade=_measure_grade(poly)','grade=_measure_grade(poly, measured_sides=lens)')
    exec(compile(source+'\n'+score,'<shared_measure>','exec'),module.__dict__)
