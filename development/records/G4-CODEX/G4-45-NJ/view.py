exec((__import__('pathlib').Path(__file__).with_name('tip.py').read_text()).split("print('tip'")[0])
from arc_sites import taper_sites
print(taper_sites(shape,np.sqrt(shape.area/35)))
print(list(shape.exterior.coords)[:3],list(shape.exterior.coords)[-3:])
print(list(shape.exterior.coords)[3:6]);print(shape.area)
s=rotate(shape,-32.78,origin=(0,0));print([(round(u),round(-v)) for u,v in list(s.exterior.coords)[2::23]])
