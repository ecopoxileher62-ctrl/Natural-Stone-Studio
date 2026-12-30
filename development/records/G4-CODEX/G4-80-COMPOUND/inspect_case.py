from setup_case import *
from shapely import Polygon
raw=json.loads((old/"variable.json").read_bytes())
for f in owners(edge):
    print(f["number"],list(Polygon(f["ring"]).simplify(45).exterior.coords))
for line in raw["seams"]:
    if edge[23] in (line[0],line[-1]):
        print(line[0],line[-1])
