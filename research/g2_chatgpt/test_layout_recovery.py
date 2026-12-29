from planar_worker import shape_plan


def recover(degree, *, count=19, mode="standard", width=300, stock=True, edges=6, floor=0):
    profile=dict(piece_count=count,unit_mm=700,peak_area_mm2=900000)
    r=shape_plan(profile,{"violations":[dict(id=0,width=width,stock=stock,edges=[edges,edges])]},
                 {"edges":[{"owners":[0, i+1]} for i in range(degree)]},
                 dict(stone_scale=mode,area=9e6,boundary_min_count=floor))
    assert r["initial_count"]==profile["piece_count"]==count
    assert r["peak_area_mm2"]==profile["peak_area_mm2"]
    return r


def test_unfixable_three_contacts_repartition_even_with_six_effective_edges():
    assert recover(3)["piece_count"]==20
    assert recover(5)["piece_count"]==19
    assert recover(4,width=160,mode="small",count=22)["piece_count"]==23


def test_stock_pressure_and_minimum_count():
    assert recover(6,stock=False)["stock_pressure"]
    assert recover(5,stock=False,edges=4)["piece_count"]==20
    assert recover(6,mode="small",count=22)["piece_count"]==21
    assert recover(6,mode="small",count=22,floor=22)["piece_count"]==22


def test_no_repartition_without_shape_failure_or_for_custom_profile():
    assert shape_plan({"piece_count":10},{"violations":[]},{},{}) is None
    assert shape_plan({"custom_profile":{}},{"violations":[{}]},{},{}) is None


def test_two_straight_walls_keep_corner_count():
    geometry={"edges":[{"owners":[0],"points":[[0,0],[1,0]]},
                       {"owners":[0],"points":[[1,0],[1,1]]},{"owners":[0,1]}]}
    violation=dict(id=0,width=230,stock=True,edges=[6,6])
    plan=shape_plan(dict(piece_count=31,unit_mm=540,peak_area_mm2=900000),
                    {"violations":[violation]},geometry,dict(stone_scale="small",area=9e6))
    assert plan["corner_exchange"] and plan["piece_count"]==31
