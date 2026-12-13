import math
import numpy as np
import pytest
from stock_fit_continuous import exact_stock_fit

def rectangle(length,width,angle=0):
    p=np.array([[-length/2,-width/2],[length/2,-width/2],[length/2,width/2],[-length/2,width/2]])
    t=math.radians(angle)
    return p@np.array([[math.cos(t),math.sin(t)],[-math.sin(t),math.cos(t)]])

def test_rotated_boundary_exact_fit():
    for angle in (0,.003,17.234567,44.00037,89.99999,132.1321):
        assert exact_stock_fit(rectangle(1200,600,angle)).fits

def test_exceeds_length_or_width():
    assert not exact_stock_fit(rectangle(1201,600,17.23)).fits
    assert not exact_stock_fit(rectangle(1200,601,17.23)).fits

def test_smaller():
    assert exact_stock_fit(rectangle(900,520,71.123)).fits

def test_nonconvex_polygon_hull():
    p=rectangle(900,500,23)
    p=np.vstack((p[:2],p.mean(axis=0),p[2:]))
    assert exact_stock_fit(p).fits

def test_invalid_parameters():
    with pytest.raises(ValueError):
        exact_stock_fit(rectangle(100,50),length=0)
    with pytest.raises(ValueError):
        exact_stock_fit([[1,2],[3,4],[5,6]])

def test_submillimeter_tolerance():
    assert exact_stock_fit(rectangle(1199.999,599.999,12.345)).fits
