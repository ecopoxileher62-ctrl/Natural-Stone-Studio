"""Side by side DXF plot in the surrounding frozen seam network, common scale."""
import argparse
from pathlib import Path
import ezdxf
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import LineString
from shapely import union_all
from check_neighbours import LAYER, SOURCE, REFERENCE
from dxf_output_gate import _entity_lines
from audit_fixed_rings import SRC


def render(folder):
    width,height=730,630
    scale=2
    image=Image.new('RGB',(3*width*scale,2*height*scale),'#faf9f5')
    for row,style in enumerate('AB'):
        before=ezdxf.readfile(SRC/f'{style}-pair-check.dxf')
        after=ezdxf.readfile(folder/f'{style}-pair-check.dxf')
        def layer(doc,key):
            return [LineString(_entity_lines(e)) for e in doc.modelspace() if e.dxf.layer==key]
        reference=layer(before,REFERENCE)
        left,bottom,right,top=union_all(reference).bounds
        context=ezdxf.readfile(SOURCE/f'{style}-numbered-diagnostic.dxf')
        lines=layer(context,'OF-填充')
        frame=layer(context,'0A-景观主线')[0]
        lines.append(LineString([*frame.coords,frame.coords[0]]))
        factor=min((width-140)/(right-left),(height-160)/(top-bottom))
        for col,title in enumerate(['Frozen layout','Previous cuts','Revised cuts']):
            tile=Image.new('RGB',(width*scale,height*scale),'#faf9f5')
            ctx=ImageDraw.Draw(tile)
            def pixel(p):
                x,y=p
                return (round(scale*(width/2+(x-(left+right)/2)*factor)),
                        round(scale*(height/2+14-(y-(top+bottom)/2)*factor)))
            def ink(items,color):
                for item in items:
                    ctx.line([pixel(p) for p in item.coords],width=6,fill=color,joint='curve')
            ink(lines,'#adafa9')
            ink(reference,'#232826')
            if col:
                ink(layer(before if col==1 else after,LAYER),'#232826')
            ctx.rectangle((0,0,width*scale,48*scale),fill='#edeee9')
            ctx.text((22*scale,24*scale),f'{style}    /    {title}',fill='#223735',anchor='lm',
                     font=ImageFont.load_default(size=21*scale))
            ctx.rectangle((0,0,width*scale-1,height*scale-1),outline='#ffffff',width=6)
            image.paste(tile,(col*width*scale,row*height*scale))
    image.resize((3*width,2*height),Image.Resampling.LANCZOS).save(folder/'cad-context.png')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    render(parser.parse_args().folder)
