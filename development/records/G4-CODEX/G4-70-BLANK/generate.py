from blank_partition import *
import sys,subprocess
root=Path(__file__).resolve().parent
def sample(name):
    if name=="C":
        src=json.loads((root.parent/"G4-66-FIELD/field/C-1-1800-standard/1/layout.json").read_bytes())
        src["locked_stones"]=["R1-M04","R1-M96"]
    else:
        src=json.loads((root.parent/"G4-30-CURVES/regression/single_region_with_hole/1/layout.json").read_bytes())
        src["locked_stones"]=[name]
    return src
if __name__=="__main__":
    name=sys.argv[1]
    src=sample(name)
    d,p,parts=domains(src)
    for i,part in enumerate(parts):
        print(part.area,len(part.exterior.coords),len(part.interiors))
        folder=root/(name+"-"+sys.argv[2]+"-"+str(i))
        prepare(src,part,folder,int(sys.argv[2])+i)
        subprocess.run([sys.executable,str(Path("research/g2_chatgpt/planar_worker.py")),str(folder)],check=True)
