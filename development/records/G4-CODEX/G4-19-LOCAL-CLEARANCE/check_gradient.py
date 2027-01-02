"""Finite difference and opposite-owner checks for the room objective."""
import numpy as np
from planar_speed import local_curve_room

p = np.array([[0., 0.], [2., .03], [2.2, .13], [-.2, .18], [-.4, -3.], [2.5, -3.1]])
start, end = np.array([0,0]), np.array([1,1])
rings = np.array([[0,1,2,3],[1,0,4,5]])
following = np.roll(rings, -1, axis=1)
signs = np.array([1.,-1.])

def evaluate(points):
    gradient = np.zeros_like(points)
    result = local_curve_room(points, gradient, start, end, rings, following, signs, .2)
    return result, gradient

value, grad = evaluate(p)
assert value > 0
np.testing.assert_array_equal(grad[4:], 0.)
for i, j in np.ndindex(p.shape):
    step = np.zeros_like(p)
    step[i,j] = 1e-6
    derivative = (evaluate(p+step)[0] - evaluate(p-step)[0])/2e-6
    np.testing.assert_allclose(derivative, grad[i,j], atol=1e-8)
print("PASS: both owners, inactive spacious side, finite differences")

