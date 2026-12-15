"""Draw the actual verification CAD with cuts off / on / marked and numbered."""
import argparse
from pathlib import Path
import ezdxf
from PIL import Image, ImageDraw, ImageFont
from check_neighbours import REFERENCE, LAYER, LABEL
from dxf_output_gate import _entity_lines


def draw(output):
    scale = 2
    tile = 640
    height = 580
    sheet = Image.new('RGB',(3*tile*scale,2*height*scale),'#f4f2ec')
    ctx = ImageDraw.Draw(sheet)
    def label(x,y,text,size,fill,anchor='mm'):
        ctx.text((x*scale,y*scale),text,fill=fill,anchor=anchor,font=ImageFont.load_default(size=size*scale))
    for row, style in enumerate('AB'):
        model = ezdxf.readfile(output/f'{style}-pair-check.dxf').modelspace()
        lines = [(e.dxf.layer,_entity_lines(e)) for e in model.query('LWPOLYLINE')]
        coords = [p for _,path in lines for p in path]
        xs,ys = zip(*coords)
        factor = min((tile-62)/(max(xs)-min(xs)),(height-100)/(max(ys)-min(ys)))
        for col,title in enumerate(['Original seams','Machining seams visible','Cut IDs / added seams in red']):
            x0,y0 = col*tile,row*height
            cx = x0+tile/2
            cy = y0+height/2+16
            label(x0+26,y0+30,style+'  /  '+title,21,'#263633','lm')
            def xy(x,y):
                return (cx+(x-(min(xs)+max(xs))/2)*factor,cy-(y-(min(ys)+max(ys))/2)*factor)
            for layer,path in lines:
                if layer==LAYER and col==0:
                    continue
                color = '#af391d' if layer==LAYER and col==2 else '#222523'
                ctx.line([(round(a*scale),round(b*scale)) for a,b in (xy(*p) for p in path)],
                         fill=color,width=3*scale,joint='curve')
            if col==2:
                for e in model.query('TEXT'):
                    assert e.dxf.layer==LABEL
                    p=e.dxf.align_point
                    label(*xy(p.x,p.y),e.dxf.text,12,'#163c36')
    sheet.resize((3*tile,2*height),Image.Resampling.LANCZOS).save(output/'adjacent-cad.png')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    draw(parser.parse_args().output)
