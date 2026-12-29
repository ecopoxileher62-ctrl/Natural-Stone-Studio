from blank_partition import *
import sys
root=Path(__file__).parent
src=json.loads((root.parent/"G4-30-CURVES/regression/single_region_with_hole/1/layout.json").read_bytes())
src["locked_stones"]=["R1-Mw04"]
d,p,parts=domains(src)
for i,part in enumerate(parts):
    print(part.area,len(part.exterior.coords),len(part.interiors))
    prepare(src,part,root/"probe",44)
