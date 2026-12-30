from cases import data,edit,root,json
from selection_geometry import cut_arc,cut_points
from nss_app.services import planar
spec=json.loads((root/"cases.json").read_bytes())["cut"]
spec["click"]["bow_mm"]=-60.93
spec["click"]["skew"]=.55
out=edit(data,**spec)
pts=out["seams"][-1]
a,b=cut_points(data["faces"][12],spec["click"]["start"],spec["click"]["end"])
expected=cut_arc(a,b,-60.93,.55)
assert pts==expected or pts[::-1]==expected
print("signed arc OK")
