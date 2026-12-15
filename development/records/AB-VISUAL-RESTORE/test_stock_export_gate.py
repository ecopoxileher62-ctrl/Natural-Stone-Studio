import numpy as np
import pytest
from stock_export_gate import InputError, audit_feature_collection


def feature(points, ident='P001'):
    ring=points+[points[0]]
    return {'type':'Feature','properties':{'piece_id':ident},'geometry':{'type':'Polygon','coordinates':[ring]}}


def sample(*features, units='mm'):
    return {'type':'FeatureCollection','units':units,'features':list(features)}


def test_passes_small_valid():
    x=audit_feature_collection(sample(feature([[0,0],[900,0],[900,500],[0,500]])))
    assert x['passed'] and x['passed_count']==1
    assert x['full_construction_approved'] is False


def test_fails_oversized():
    x=audit_feature_collection(sample(feature([[0,0],[1201,0],[1201,600],[0,600]])))
    assert not x['passed'] and x['failed_piece_ids']==['P001']


def test_mixed_and_ids():
    x=audit_feature_collection(sample(feature([[0,0],[500,0],[500,500],[0,500]],'A'),feature([[0,0],[2000,0],[2000,500],[0,500]],'B')))
    assert x['checked_count']==2 and x['failed_piece_ids']==['B']


def test_reject_unknown_units():
    with pytest.raises(InputError,match='units=mm'):
        audit_feature_collection(sample(feature([[0,0],[900,0],[900,500],[0,500]]),units='m'))


def test_reject_unclosed():
    x=feature([[0,0],[900,0],[900,500],[0,500]])
    x['geometry']['coordinates'][0].pop()
    with pytest.raises(InputError,match='unclosed'):
        audit_feature_collection(sample(x))


def test_reject_self_intersection():
    with pytest.raises(InputError,match='invalid'):
        audit_feature_collection(sample(feature([[0,0],[500,500],[500,0],[0,500]])))


def test_reject_duplicate_ids():
    x=feature([[0,0],[500,0],[500,500],[0,500]])
    with pytest.raises(InputError,match='Duplicate'):
        audit_feature_collection(sample(x,x))


def test_reject_holes():
    x=feature([[0,0],[500,0],[500,500],[0,500]])
    x['geometry']['coordinates'].append([[100,100],[200,100],[200,200],[100,200],[100,100]])
    with pytest.raises(InputError,match='holes'):
        audit_feature_collection(sample(x))


def test_custom_stock():
    x=audit_feature_collection(sample(feature([[0,0],[1100,0],[1100,650],[0,650]])),length=1200,width=700)
    assert x['passed']