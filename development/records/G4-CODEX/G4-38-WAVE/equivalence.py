from pathlib import Path
from unittest.mock import patch
src = Path(__file__).with_name('check.py').read_text(encoding='utf-8-sig')
exec(src.split('    # Replace')[0].split('for i,e in enumerate(edges):')[0])
solver = planar_speed._wave_coefficients
matrix = planar_speed._wave_matrices
calls = 0
def checked(grid):
    t=np.frombuffer(grid,dtype=float)
    result=matrix(grid)
    assert not result.flags.writeable
    for m, period in zip(result,(2,3,4,5)):
        frozen=np.stack([np.ones_like(t),np.sin(2*np.pi*period*t),np.cos(2*np.pi*period*t)],axis=1)
        assert frozen.tobytes()==m.tobytes()
    return result
def verify(matrices, offsets):
    global calls
    actual=solver(matrices,offsets)
    with patch.object(planar_speed,'_wave_solver',None):
        expected=solver(matrices,offsets)
    assert actual.tobytes()==expected.tobytes()
    fit=(matrices@actual[:,:,None])[:,:,0]
    residuals=np.sum((offsets-fit)**2,axis=1)
    for m,c,f,r in zip(matrices,expected,fit,residuals):
        assert f.tobytes()==(m@c).tobytes()
        assert r==np.sum((offsets-m@c)**2)
    calls+=4
    return actual
import inspect
q=runtime.seam_quality
wave=q.mechanical_profile
sample=inspect.getclosurevars(wave).nonlocals['_resample']
def wave_check(p):
    x,y=sample(p),q._resample(p)
    if x is None or y is None:
        assert x is y
    else:
        for k in ('t','offsets'):
            assert x[k].tobytes()==y[k].tobytes()
    return wave(p)
with patch.object(q,'mechanical_profile',wave_check),patch.object(planar_speed,'_wave_coefficients',verify),patch.object(planar_speed,'_wave_matrices',checked):
    exec('for i,e in enumerate(edges):'+src.split('for i,e in enumerate(edges):')[1].split('    # Replace')[0]+'    n+=1\n    if n==32: break')
print('numpy',np.__version__,'batch',planar_speed._wave_solver is not None,'exact matrices and coefficients',calls,matrix.cache_info())
assert calls==20136
