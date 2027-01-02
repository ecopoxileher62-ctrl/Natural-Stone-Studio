from pathlib import Path
import sys,json
root=Path(__file__).parent
sys.path.insert(0,str(root.parent/"G4-70-BLANK"))
from generate import sample
import blank_partition as bp
src=sample("R1-Mw04")
v=json.loads((root.parent/"G4-70-BLANK/probe/layout.json").read_bytes())
import copy,numpy as np
def shift(lines,original,target):
    for line in lines:
        if original not in (line[0],line[-1]):continue
        a=np.array(line if line[0]==original else line[::-1])
        z=a[:,0]+1j*a[:,1]
        z=z[-1]+(z-z[-1])*(complex(*target)-z[-1])/(z[0]-z[-1])
        seq=np.stack([z.real,z.imag],axis=1).tolist()
        seq[0],seq[-1]=target,a[-1].tolist()
        line[:]=seq if line[0]==original else seq[::-1]
for i,offsets in [(5,[( -80,0),(-120,0),(-160,0),(-100,50),(-100,100)]),(17,[(60,0),(100,0),(50,100)])]:
    for dx,dy in offsets:
        u=copy.deepcopy(v)
        pt=v["seams"][i][0 if i==5 else -1]
        shift(u["seams"],pt,[pt[0]+dx,pt[1]+dy])
        try:
            d=bp.assemble(src,[u],44)
            print("ok",i,dx,dy)
            break
        except ValueError as e:print(i,dx,dy,str(e)[:135])
