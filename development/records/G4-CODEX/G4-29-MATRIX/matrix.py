from pathlib import Path
import json, time, sys, traceback
from concurrent.futures import ThreadPoolExecutor
from nss_app.services import planar

root = Path(__file__).resolve().parent
base = root/'B43.dxf'
def run(case):
    name, style, stock, options, source = case
    folder = root/name
    folder.mkdir()
    raw = source.read_bytes()
    settings = dict(style=style, size=stock, layout='reference', **options)
    result = dict(name=name, settings=settings, seed=43, source=source.name)
    start = time.monotonic()
    try:
        with (folder/'progress.log').open('w',encoding='utf8') as log:
            layouts = planar.generate(raw, {'all':settings}, folder, 43,
                                      lambda msg: print(msg,file=log,flush=True))
        result['seconds'] = time.monotonic()-start
        result['regions'] = []
        for item in layouts:
            widths = item.get('joint_widths_mm',[0])
            result['regions'].append(dict(faces=len(item['faces']), scale=item['scale'],
                grade=item['grade_distribution'], widths=[min(widths),max(widths)],
                joint_area=item.get('joint_area_mm2',0)))
        result['export'] = planar.export_plan(raw, layouts, folder/'plan.dxf')
    except Exception:
        result['failure'] = traceback.format_exc()
    result['total'] = time.monotonic()-start
    (folder/'result.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf8')
    print(name,round(result['total'],1),result.get('failure','OK')[-160:],flush=True)

controls = dict(standard={},small=dict(stone_scale='small'),large=dict(stone_scale='large'),
                mixed=dict(placement='mixed'), more_large=dict(area_mix='more_large'),
                more_small=dict(area_mix='more_small'),balanced=dict(area_mix='balanced'),
                equal=dict(joint_mode='equal',joint_mm=5),
                variable=dict(joint_mode='variable',joint_mm=3,joint_max_mm=8))
cases = [(k,'B',[1200,1200],v,base) for k,v in controls.items()]
if __name__=='__main__':
    with ThreadPoolExecutor(9) as pool:
        list(pool.map(run,cases))
