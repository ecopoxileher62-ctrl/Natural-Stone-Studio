"""Readable manufacturing diagnostics for the five revised P09 pieces."""
import csv
import json
from p09_sectors import DEST


def write_table():
    evidence=json.loads((DEST/'verified.json').read_bytes())
    with (DEST/'P09-pieces.csv').open('w',newline='',encoding='utf-8-sig') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(['校验件号','面积(m²)','有效宽度(mm)','长宽比','稳定有效边','旧版整网读回边数',
                    '原料包络长(mm)','原料包络宽(mm)','最佳方向(°)','加工缝邻件','用途'])
        for k,m in sorted(evidence['measured'].items()):
            if not k.startswith('P09-'):
                continue
            adjacent=sorted(other for pair in evidence['owners'] if k in pair for other in pair if other!=k)
            fit=m['stock_fit']
            w.writerow([k,round(m['area_mm2']/1e6,6),round(m['effective_width_mm'],2),
                        round(m['aspect_ratio'],3),m['circular_edges'],m['effective_edges'],
                        round(fit['bounding_width'],2),round(fit['bounding_height'],2),
                        round(fit['best_rotation_degrees'],3),' / '.join(adjacent),'固定小样，未放行加工'])


if __name__=='__main__':
    write_table()
