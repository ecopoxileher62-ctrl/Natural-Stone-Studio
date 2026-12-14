"""One entry for bounded rectangular style trials. Writes only into a new directory."""
import argparse,json,subprocess,sys
from pathlib import Path
from hashlib import sha256

def run(style,seed,root):
    from five import generate
    from local import repair
    from exchange import solve
    from review import verify
    code=style+str(seed)
    folder=root/'v2'/code
    folder.mkdir(parents=True)
    generate(style,seed,folder)
    report=json.loads((folder/'report.json').read_bytes())
    if not report['local_pass']:
        if not report['after']['ok'] or 'error' in report:raise ValueError('Invalid initial topology')
        repair(folder,root)
        folder=root/'local'/code
        report=json.loads((folder/'report.json').read_bytes())
    if not report['local_pass']:
        failed=[i for i,s in enumerate(report['stones']) if s['effective_edges']>8]
        if len(failed)!=1 or len(json.loads((folder/'geometry.json').read_bytes())['edges'])==0:
            raise ValueError('Local repair insufficient')
        solve(folder,failed[0],root)
        folder=root/'exchange'/code
    checked=verify(folder,root)
    checked.update(visual_accepted=False,production_released=False,diagnostic_only=True,
        geometry_sha256=sha256((folder/'geometry.json').read_bytes()).hexdigest())
    (root/'result.json').write_text(json.dumps(checked,indent=2),encoding='utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('style',choices=list('ABCDE'))
    p.add_argument('seed',type=int)
    p.add_argument('destination',type=Path)
    p.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    a=p.parse_args()
    if a.seed<0:p.error('Seed must be non-negative')
    dest=a.destination.resolve()
    if a.worker:
        run(a.style,a.seed,dest)
    else:
        dest.mkdir(parents=True,exist_ok=False)
        try:
            subprocess.run([sys.executable,str(Path(__file__).resolve()),a.style,str(a.seed),
                            str(dest),'--worker'],timeout=90,check=True)
        except (subprocess.TimeoutExpired,subprocess.CalledProcessError) as exc:
            (dest/'rejected.txt').write_text(str(exc),encoding='utf8')
            sys.exit(2)
