"""Compute a small bounded deformation on adjacent shared nodes."""
import numpy as np
from math import sin,cos
from scipy.optimize import minimize
from field_limits import MAX_SHIFT,MAX_STRETCH


def coupled(layout,i):
    m=layout.states[i]['measure']
    axis=np.array([cos(m.orientation_rad),sin(m.orientation_rad)])
    core=sorted({k for j in layout.links[i] for k in layout.edges[j]['nodes']})
    around={v for e in layout.edges if set(e['nodes']).intersection(core) for v in e['nodes']}
    active=sorted(around)
    pos=layout.current
    orig=layout.origin
    fixed=layout.fixed
    # Translation of each vertex along a common principal direction.
    # A locked boundary coordinate gets zero displacement.
    basis=np.where(fixed,0.,axis)
    support=pos[core]@axis
    left,right=core[support.argmin()],core[support.argmax()]
    constraint=np.zeros(len(pos))
    constraint[left]=-axis@basis[left]
    constraint[right]=axis@basis[right]
    required=504.-m.major_length_mm
    if not np.any(constraint):return None
    pairs=np.array([e['nodes'] for e in layout.edges if set(e['nodes']).intersection(around)])
    a,b=pairs.T
    cap=np.linalg.norm(orig[a]-orig[b],axis=1)*(MAX_STRETCH-1e-5)
    offset=pos-orig
    def delta(x):
        move=offset.copy()
        move[active]+=basis[active]*x[:,None]
        return move
    def limits(x):
        move=delta(x)
        diff=move[a]-move[b]
        return np.r_[(MAX_SHIFT-.001)**2-(move[active]**2).sum(axis=1),
                     cap**2-(diff**2).sum(axis=1)]
    def energy(x):
        move=delta(x)-offset
        return x@x+.44*np.sum((move[a]-move[b])**2)
    def derivative(x):
        move=delta(x)-offset
        g=np.zeros_like(move)
        np.add.at(g,a,move[a]-move[b])
        np.add.at(g,b,move[b]-move[a])
        return 2*x+.88*np.sum(g[active]*basis[active],axis=1)
    c=constraint[active]
    fit=minimize(energy,np.zeros(len(active)),jac=derivative,method='SLSQP',
                 constraints=[dict(type='eq',fun=lambda x:c@x-required,jac=lambda x:c),
                              dict(type='ineq',fun=limits)],options={'maxiter':25})
    if not fit.success:return None
    return np.round(orig+delta(fit.x),5)
