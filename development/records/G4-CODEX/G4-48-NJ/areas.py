from check import *
from shapely.geometry import Polygon
def stats(layouts):
    rows=[]
    totals={g:0. for g in "PMS"}
    for i,layout in enumerate(layouts,1):
        areas=dict.fromkeys(totals,0.)
        grades={}
        for face in layout["faces"]:
            grades[face["id"]]=face["grade"]
            areas[face["grade"]]+=Polygon(face["ring"]).area
        for g in totals: totals[g]+=areas[g]
        shares={g:v/sum(areas.values()) for g,v in areas.items()}
        assert all(abs(shares[g]-layout["grade_distribution"]["area_share"][g])<1e-6 for g in totals)
        ok=all(lo<=shares[g]<=hi for g,lo,hi in [('P',.30,.40),('M',.45,.55),('S',.10,.20)])
        assert ok==layout['grade_distribution']['passed']
        rows.append(dict(region=i,share=shares,passed=ok,boards=len(grades)))
    return dict(area_share={g:v/sum(totals.values()) for g,v in totals.items()},regions=rows,failed=[r['region'] for r in rows if not r['passed']])
if __name__=='__main__':
    before=load()
    results={k:stats(v) for k,v in [('before',before),('after',before[:-1]+[read('regen/25')])]}
    for k,v in results.items():print(k,v['area_share'],v['failed'])
    (root/'areas.json').write_text(json.dumps(results,indent=2))
