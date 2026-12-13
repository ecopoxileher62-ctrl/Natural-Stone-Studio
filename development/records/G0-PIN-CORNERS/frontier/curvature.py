"""Report curve turn concentration from locked seam observations, without reclassifying corners."""

import json
from pathlib import Path


HERE = Path(__file__).resolve().parent


def main():
    source = json.loads((HERE.parent/'corners.json').read_text(encoding='utf-8'))
    tables = {}
    for key, inspects in source.items():
        rows = []
        for group in inspects['counted_turns']:
            phases = group['constituent_turns']
            total = group['accumulated_turn_deg']
            rows.append({'center_mm':group['point_mm'],'turn_deg':total,'turn_span_mm':group['arc_span_mm'],
                         'turn_sample_count':len(phases),
                         'peak_turn_share':max(item['turn_deg'] for item in phases)/total,
                         'owners_at_peak':[seam['ids'] for seam in group['incident_seams']],
                         'seam_ids_at_peak':[seam['seam_id'] for seam in group['incident_seams']]})
        tables[key] = rows
    output = {'scope':'Measurements only. No corner was removed or reclassified.', 'stones':tables}
    (HERE/'curvature.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf-8',newline='\n')
    print({key:[(round(x['turn_deg'],2),round(x['peak_turn_share'],3)) for x in rows if x['turn_sample_count']>=9]
           for key,rows in tables.items()})


if __name__=='__main__':
    main()
