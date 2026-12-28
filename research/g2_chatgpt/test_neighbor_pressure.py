import numpy as np
from planar_speed import neighbor_pressure


def test_local_contrast_gradient_and_area_scale():
    pairs = np.array([[0, 1, 2, 3, 1], [1, 2, 3, 0, 3]])
    a = np.array([.86, .95, 1.3, 1.17])
    def loss(x):
        return neighbor_pressure(x, pairs, 1.98)[0]
    penalty, grad = neighbor_pressure(a, pairs, 1.98)
    assert penalty > 0
    approx = [(loss(a+v)-loss(a-v))/2e-6 for v in np.eye(4)*1e-6]
    np.testing.assert_allclose(approx, grad, atol=1e-7)
    np.testing.assert_allclose(loss(a*3), penalty)
    np.testing.assert_allclose(grad @ a, 0., atol=1e-10)
    assert loss(a-.01*grad) < penalty


def test_reference_specific_and_no_force_above_median():
    pairs = np.array([[0, 1, 2, 3], [1, 2, 3, 0]])
    areas = np.array([1., 1.8, 1., 1.8])
    low, grad = neighbor_pressure(areas, pairs, 1.52)
    assert low == 0 and not grad.any()
    high, _ = neighbor_pressure(areas, pairs, 2.21)
    assert high > 0
    np.testing.assert_allclose(high, neighbor_pressure(areas, pairs[::-1], 2.21)[0])
