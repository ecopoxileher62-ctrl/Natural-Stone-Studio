"""Fixed five-piece net-stock proof. One separate diagnostic blank per part."""
import csv
import json
from math import radians,cos,sin

import ezdxf
from shapely import from_wkb
from shapely.affinity import rotate,translate
from shapely.geometry import box, Polygon

from check_neighbours import digest, _entity_lines, read_overlay, LAYER
from curve_machining import read, partition
from export_p09 import verify, DEST, PAIR, CUTS
from p09_stock_loss import HERE, FIXTURE, usable, check, source_parts

PROOF='P09-blank-check.dxf'


def export_pair(row):
    if row['errors'] or (HERE/PAIR).exists():
        raise ValueError('Rejected proposal or existing output')
    old=read_overlay(DEST/CUTS)
    shapes=list(map(from_wkb,row['seams']))
    for name in (CUTS,PAIR):
        doc=ezdxf.readfile(DEST/name)
        count=0
        for e in doc.modelspace():
            if e.dxf.layer!=LAYER:
                continue
            coords=_entity_lines(e)
            for i,s in enumerate(old):
                if coords==list(s.coords):
                    e.set_points(shapes[i].coords,format='xy')
                    count+=1
                    break
        assert count==len(old)
        doc.saveas(HERE/name)


def prove(plates,stock,folder):
    doc=ezdxf.new('R2018')
    doc.units=4
    for layer,color in [('GROSS',8),('USABLE',1),('FINISHED',3),('CHECK',7)]:
        doc.layers.new(layer,dxfattribs={'color':color})
    model=doc.modelspace()
    transforms={}
    for i,(name,p) in enumerate(sorted(plates.items())):
        spec=stock['parts'][name]
        assert spec['continuous_fit']
        cx,cy=600,300+760*i
        length,width=spec['usable_mm']
        net=box(cx-length/2,cy-width/2,cx+length/2,cy+width/2)
        gross=box(cx-600,cy-300,cx+600,cy+300)
        angle=-spec['angle_deg']
        turned=rotate(p,angle,origin=(0,0))
        a,b,c,d=turned.bounds
        dx,dy=cx-(a+c)/2,cy-(b+d)/2
        piece=translate(turned,xoff=dx,yoff=dy)
        assert net.covers(piece)
        for key,shape in [('GROSS',gross),('USABLE',net),('FINISHED',piece)]:
            model.add_lwpolyline(list(shape.exterior.coords)[:-1],close=True,dxfattribs={'layer':key})
        model.add_text(f'{name}   CHECK ONLY   1200 x 600   /   NET {length:g} x {width:g} mm',
                       dxfattribs={'insert':(0,cy+348),'height':25,'layer':'CHECK'})
        transforms[name]=dict(angle_deg=angle,translation_mm=[dx,dy])
    doc.saveas(folder/PROOF)
    return transforms


def verify_proof(plates,folder,transforms):
    doc=ezdxf.readfile(folder/PROOF)
    assert doc.units==4
    length,width=usable(*FIXTURE)
    assert length==1170 and width==570
    entities=list(doc.modelspace())
    assert len(entities)==4*len(plates)
    result={}
    for i,(name,p) in enumerate(sorted(plates.items())):
        outer,net,part,text=entities[4*i:4*i+4]
        assert text.dxf.text.split()[0]==name
        assert all(e.closed for e in (outer,net,part))
        assert [e.dxf.layer for e in [outer,net,part]]==['GROSS','USABLE','FINISHED']
        gross,usable_box,placed=[Polygon(_entity_lines(e)) for e in (outer,net,part)]
        assert gross.equals(box(0,760*i,1200,760*i+600))
        assert usable_box.equals(box(15,760*i+15,1185,760*i+585))
        assert placed.is_valid and usable_box.covers(placed)
        tr=transforms[name]
        dx,dy=tr['translation_mm']
        angle=radians(tr['angle_deg'])
        # Independently invert every transformed vertex. No rescaling, no clipping.
        recovered=[((x-dx)*cos(angle)+(y-dy)*sin(angle),-(x-dx)*sin(angle)+(y-dy)*cos(angle))
                   for x,y in placed.exterior.coords]
        assert Polygon(recovered).equals_exact(p,1e-7)
        result[name]=dict(vertices=len(recovered)-1,remaining_mm_per_side=usable_box.boundary.distance(placed))
    return result


def main():
    row=json.loads((HERE/'curved.json').read_bytes())['selected']
    export_pair(row)
    result=verify(HERE,candidate=row)
    original=json.loads((DEST/'verified.json').read_bytes())
    assert result['owners']==original['owners']
    assert result['junction_min_angle']>=45
    assert result['new']['longest_run_mm']['5']<original['new']['longest_run_mm']['5']
    assert result['new']['added_length_mm']<original['new']['added_length_mm']
    before=read(ezdxf.readfile(DEST/PAIR))
    after=read(ezdxf.readfile(HERE/PAIR))
    assert before[2]==after[2]
    assert [s.wkb for s in before[0]]==[s.wkb for s in after[0]]
    previous=partition(*before)
    current=partition(*after)
    assert all(previous[k].equals(p) for k,p in current.items() if k.startswith('P05'))
    assert all(abs(p.area/previous[k].area-1)<=.08 for k,p in current.items())
    shapes=source_parts()
    plates={k:from_wkb(v['wkb']) for k,v in result['measured'].items() if k.startswith('P09-')}
    shapes.update(plates)
    fixture=check(shapes,*FIXTURE)
    assert fixture['blocked']==['P05-02']
    transforms=prove(plates,fixture,HERE)
    readback=verify_proof(plates,HERE,transforms)
    result.update(previous_parts=5,old=original['new'],previous_source=digest(DEST/PAIR),
                  actual_vendor_inputs=None,fixture_only=fixture,placement=transforms,
                  readback=readback,placement_hash=digest(HERE/PROOF))
    (HERE/'verified.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    with (HERE/'P09-net.csv').open('w',newline='',encoding='utf-8-sig') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(['校验件','面积 m²','有效宽 mm','长宽比','有效边','旋转角 °','占长 mm','占宽 mm',
                    '每侧总损耗上限 mm','试算每侧剩余 mm','旧版清单判定','用途'])
        for k in plates:
            m=result['measured'][k]
            v=fixture['parts'][k]
            w.writerow([k,round(m['area_mm2']/1e6,6),round(m['effective_width_mm'],2),
                        round(m['aspect_ratio'],3),m['circular_edges'],round(transforms[k]['angle_deg'],4),
                        *[round(n,3) for n in v['box_mm']],round(v['max_combined_per_side_mm'],4),
                        round(readback[k]['remaining_mm_per_side'],4),v['manifest_fit'],
                        '试算每侧锯缝5+修边10 mm，未放行'])
    print(result['new'],sum(v['directed_starts'] for v in result['measured'].values()))
    print(readback,fixture['legacy_disagrees'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
