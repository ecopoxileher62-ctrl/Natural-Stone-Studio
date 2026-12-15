"""Mixed input cases with metric project offsets, independent of archived layouts."""
from pathlib import Path
import json,ezdxf

RINGS={
'A':[[(0,0),(3000,0),(3000,1200),(1500,1200),(1500,2800),(0,2800)]],
'B':[[(0,0),(2600,0),(2900,2000),(400,2400)]],
'C':[[(0,0),(3000,0),(3000,2400),(0,2400)],[(1100,800),(1900,800),(1900,1600),(1100,1600)]],
'D':[[(0,0),(3200,0),(3200,2300),(2100,2300),(2100,1100),(1100,1100),(1100,2300),(0,2300)]],
'E':[[(0,0),(4300,0),(4300,1200),(0,1600)]]}
COUNTS=dict(A=38,B=26,C=43,D=30,E=35)

def write(root):
    root.mkdir(exist_ok=False)
    for k,rings in RINGS.items():
        shifted=[[(x+19324.125,y-8730.25) for x,y in r] for r in rings]
        if k in 'BCD':
            doc=ezdxf.new('R2018')
            doc.units=4
            for r in shifted[::-1]:doc.modelspace().add_lwpolyline(r,close=True)
            doc.saveas(root/(k+'.dxf'))
        else:
            (root/(k+'.json')).write_text(json.dumps(dict(units='mm',boundary=dict(type='Polygon',
                coordinates=[r+[r[0]] for r in shifted]))))

if __name__=='__main__':write(Path('inputs'))
