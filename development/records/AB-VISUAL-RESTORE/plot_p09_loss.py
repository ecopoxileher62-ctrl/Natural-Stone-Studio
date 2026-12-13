"""Draw a fixed-scale P09 comparison directly from the registered CAD geometry."""
from PIL import Image, ImageDraw, ImageFont
import ezdxf
from shapely import union_all
from shapely.geometry import LineString
from curve_machining import read, partition
from p09_sectors import DEST as BASE
from p09_stock_loss import HERE as DEST
from check_neighbours import SOURCE
from export_p09 import PAIR
import json


def plot():
    report=json.loads((DEST/'verified.json').read_bytes())
    length=report['new']['added_length_mm']
    before=read(ezdxf.readfile(BASE/PAIR))
    after=read(ezdxf.readfile(DEST/PAIR))
    old=partition(*before)
    parent=union_all([p for k,p in old.items() if k.startswith('P09')])
    surrounding=ezdxf.readfile(SOURCE/'A-numbered-diagnostic.dxf')
    context=[LineString(e.get_points('xy')) for e in surrounding.modelspace().query('LWPOLYLINE[layer=="OF-填充"]')]
    left,bottom,right,top=parent.bounds
    scale=2
    w,h=610,716
    paper=Image.new('RGB',(w*3*scale,h*scale),'#faf9f5')
    factor=min((w-96)/(right-left),(h-168)/(top-bottom))
    def to_pixel(x,y):
        return (round(scale*(w/2+(x-(left+right)/2)*factor)),
                round(scale*(h/2+10-(y-(bottom+top)/2)*factor)))
    for col,(title,caption) in enumerate([
            ('Frozen P09','Original perimeter'),
            ('Previous cuts','5 pieces   /   2934 mm of cuts'),
            ('Revised cuts',f'5 pieces   /   {length:.0f} mm of cuts')]):
        tile=Image.new('RGB',(w*scale,h*scale),'#faf9f5')
        ctx=ImageDraw.Draw(tile)
        def ink(lines,color):
            for l in lines:
                ctx.line([to_pixel(x,y) for x,y in l.coords],width=3*scale,fill=color,joint='curve')
        ink(context,'#aaafa9')
        ink([parent.exterior],'#1b2925')
        if col:
            _,lines,labels=before if col==1 else after
            ink([p for p in lines if not parent.contains(p.interpolate(.5,normalized=True))],'#aaafa9')
            ink([p for p in lines if parent.contains(p.interpolate(.5,normalized=True))],'#1b2925')
        for y in [0,h-58]:
            ctx.rectangle([0,y*scale,w*scale,(y+58)*scale],fill='#ebeeea')
        for y,text,size in [(29,title,23),(h-29,caption,18)]:
            ctx.text((w*scale/2,y*scale),text,font=ImageFont.load_default(size=size*scale),
                     anchor='mm',fill='#193c34')
        ctx.rectangle((0,0,w*scale-1,h*scale-1),outline='white',width=4)
        paper.paste(tile,(col*w*scale,0))
    paper.resize((3*w,h),Image.Resampling.LANCZOS).save(DEST/'P09-comparison.png')


if __name__=='__main__':
    plot()
