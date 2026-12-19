from pathlib import Path
import sys, json
import planar_joint, stone_limit_worker
from g0_execution_plan import _load_style_cases

class Captured(Exception):
    pass

def capture(edges, adj, unit, net, n, style, limits):
    import joint_select
    edges, _ = original(edges, adj, unit, net, n, style, limits)
    result = joint_select.layout_report(edges, adj, unit, net, n)
    for v in result['violations']:
        v['degree'] = sum(v['id'] in e['owners'] for e in edges)
    (out/'diagnostics.json').write_text(json.dumps(result, default=str))
    print(style,result,flush=True)
    raise Captured()

if __name__ == '__main__':
    original = planar_joint.resolve_local
    planar_joint.resolve_local = capture
    root = Path(__file__).parent
    for style in sys.argv[1]:
        out=root/'probe'/style/'actual'
        out.mkdir(parents=True,exist_ok=True)
        run=next((root/style/'runs').glob('*/1'))
        try:
            stone_limit_worker.run(run/'source.dxf',style,43,_load_style_cases()[style][2]*20,(1800,1200),out,run/'limits.json',True,True)
        except Captured:
            pass
