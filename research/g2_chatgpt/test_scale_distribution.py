import numpy as np
from planar_speed import pair_deficit
from reference_partition import distribute_neighbors


def test_pressure_preserves_area_and_has_correct_gradient():
    pairs = np.array([[0,1,2],[1,2,3]])
    goal = np.array([.5,1.4,.7,1.2])
    area = np.array([.9,1.15,1.,1.25])
    loss = lambda x: pair_deficit(x,pairs,goal)[0]
    value, grad = pair_deficit(area,pairs,goal)
    assert value>0 and abs(grad.sum())<1e-12
    np.testing.assert_allclose(grad,[(loss(area+h)-loss(area-h))/2e-6 for h in np.eye(4)*1e-6],atol=1e-8)
    assert loss(goal)==0
    assert loss(area-.01*grad)<value


def test_exchange_preserves_quantiles_and_peak_even_with_duplicate_contacts():
    values=np.array([.35,.44,.55,.8,.9,1.,1.3,1.4,1.6,2.5])
    original=values.copy()
    adj={i:(i,(i+1)%10) for i in range(10)}
    spec=dict(median_adjacent_ratio=2.2,small_pair_fraction=.06)
    revised=distribute_neighbors(values,adj,spec)
    assert not np.array_equal(revised,original)
    assert revised.argmax()==original.argmax()
    np.testing.assert_array_equal(values,original)
    np.testing.assert_array_equal(np.sort(revised),original)
    np.testing.assert_array_equal(revised,distribute_neighbors(values,{**adj,10:(1,0),11:(5,)},spec))
