"""Fixed G0 #6 curve trials, in millimetres."""
from pathlib import Path
import math,sys,subprocess
import ezdxf
from ezdxf.math import bulge_to_arc

def fixture(name):
    doc=ezdxf.new('R2018',units=4)
    m=doc.modelspace()
    a,b,c,d=(0,0),(3000,0),(3000,1900),(0,1900)
    if name=='hole':
        m.add_lwpolyline([a,b,(3000,2200),(0,2200)],close=True)
        m.add_circle((1500,1100),400)
    elif name=='bulge':
        m.add_lwpolyline([(*a,.06),(*b,0),(*c,.095),(*d,0)],format='xyb',close=True)
    else:
        m.add_line(c,b)
        m.add_line(a,d)
        m.add_line(a,b)
        if name=='arc':
            center,start,end,r=bulge_to_arc(c,d,.095)
            m.add_arc(center,r,math.degrees(start),math.degrees(end))
        elif name=='spline':
            m.add_open_spline([c,(2200,2260),(800,1710),d],degree=3)
        else:raise ValueError(name)
    return doc

if __name__=='__main__':
    for name in ['arc','spline','bulge','hole']:
        p=Path('curve-inputs')/(name+'.dxf')
        p.parent.mkdir(exist_ok=True)
        if not p.exists():fixture(name).saveas(p)
        out=Path(sys.argv[1])/name
        if out.exists():raise FileExistsError(out)
        result=subprocess.run([sys.executable,'curve_trial.py',str(p),'A','43','38',str(out),'--net','1170','570'],capture_output=True,text=True)
        log=result.stdout+result.stderr
        (out/'run.txt').write_text(log,encoding='utf8')
        print(name,result.returncode,log[-550:],flush=True)
