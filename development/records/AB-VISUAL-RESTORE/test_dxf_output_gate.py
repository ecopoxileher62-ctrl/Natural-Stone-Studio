import ezdxf
from dxf_output_gate import inspect_dxf, InvalidDXF
import pytest


def fixture(tmp_path, *, x=300, y=150, gap=False, duplicates=False,
            fourway=False, numbers=False, bad_units=False, bad_color=False):
    doc=ezdxf.new('R2010');doc.units=4 if not bad_units else 6
    for name,color in [('0A-景观主线',4),('OF-填充',251),('0F-铺装编号',7)]:
        doc.layers.new(name,dxfattribs={'color':color if not bad_color or name!='OF-填充' else 1})
    m=doc.modelspace()
    m.add_lwpolyline([(0,0),(x,0),(x,y),(0,y)],close=True,dxfattribs={'layer':'0A-景观主线'})
    if fourway:
        segments=[[(x/2,0),(x/2,y)],[(0,y/2),(x,y/2)]]
    else:
        segments=[[(x/2,0),(x/2,y)]]
    if gap:
        segments=[[(x/2,1),(x/2,y-1)]]
    for seg in segments:
        m.add_lwpolyline(seg,dxfattribs={'layer':'OF-填充'})
        if duplicates:m.add_lwpolyline(seg[::-1],dxfattribs={'layer':'OF-填充'})
    if numbers:
        points=[(x*.25,y*.5),(x*.75,y*.5)] if not fourway else [(x*.25,y*.25),(x*.75,y*.25),(x*.25,y*.75),(x*.75,y*.75)]
        for i,point in enumerate(points):m.add_text(f'M{i+1:02d}',dxfattribs={'layer':'0F-铺装编号','height':5,'insert':point})
    f=tmp_path/'a.dxf';doc.saveas(f);return f


def test_valid_two_faces_with_numbering(tmp_path):
    a=inspect_dxf(fixture(tmp_path,numbers=True),expected_faces=2)
    assert a['enclosed_faces']==2 and a['stock_fit_pass']==2
    assert a['preflight_passed'] and not a['full_construction_approved']


def test_no_numbering_is_failure(tmp_path):
    a=inspect_dxf(fixture(tmp_path))
    assert 'NUMBERING_MISSING_OR_INCOMPLETE' in a['problems']


def test_fourway_is_failure(tmp_path):
    a=inspect_dxf(fixture(tmp_path,fourway=True,numbers=True),expected_faces=4)
    assert a['nodes_degree_four_plus']>=1
    assert 'FOUR_OR_MORE_WAY_NODES' in a['problems']


def test_gapped_line_is_not_two_faces(tmp_path):
    a=inspect_dxf(fixture(tmp_path,gap=True,numbers=True),expected_faces=2)
    assert 'FACE_COUNT_DIFFERS_FROM_SOURCE_GEOMETRY' in a['problems']


def test_duplicate_reverse_seam_is_failure(tmp_path):
    a=inspect_dxf(fixture(tmp_path,duplicates=True,numbers=True))
    assert 'DUPLICATED_SEAM_ENTITIES' in a['problems']


def test_overstock_faces_rejected(tmp_path):
    a=inspect_dxf(fixture(tmp_path,x=2800,y=1500,numbers=True))
    assert a['stock_fit_fail']>=1 and 'STOCK_FIT_FAILED' in a['problems']


def test_units_fail_closed(tmp_path):
    with pytest.raises(InvalidDXF,match='INSUNITS'):
        inspect_dxf(fixture(tmp_path,bad_units=True))


def test_layer_color_fail_closed(tmp_path):
    with pytest.raises(InvalidDXF,match='Wrong ACI'):
        inspect_dxf(fixture(tmp_path,bad_color=True))


def test_source_face_count_mismatch(tmp_path):
    a=inspect_dxf(fixture(tmp_path,numbers=True),expected_faces=3)
    assert 'FACE_COUNT_DIFFERS_FROM_SOURCE_GEOMETRY' in a['problems']