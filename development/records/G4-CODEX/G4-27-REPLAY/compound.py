import numpy as np


def compound_bows(points, rules):
    """Join short end bends to a central quadratic with tangent straight runs."""
    a, b = np.asarray(points)[[0, -1]]
    chord = b - a
    length = np.linalg.norm(chord)
    if length <= 0:
        return
    normal = np.array([-chord[1], chord[0]])
    t = np.linspace(0., 1., 25)[:, None]
    def bend(u, v, w):
        return (1-t)**2*u + 2*t*(1-t)*v + t**2*w

    for side in (1, -1):
        for offset in (.0, .08, -.08):
            centre = .5 + offset
            reach = min(.21, 118 / length)
            radius = min(.12, 56 / length)
            for sign in (1, -1):
                peak = a + centre*chord + side * rules["bow_ratio_p50"] * normal
                left = a + reach * chord + sign * .012 * normal
                right = b - reach * chord + sign * .012 * normal
                first = (peak - left) / (centre - reach)
                last = (right - peak) / (1 - reach - centre)
                start = bend(a, left - .5*reach*first, left)
                middle = bend(peak - radius*first, peak, peak + radius*last)
                end = bend(right, right + .5*reach*last, b)
                yield dict(points=np.vstack((start, middle, end)), family="compound_bow")
