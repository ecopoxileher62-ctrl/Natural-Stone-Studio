"""Bounded diagnostic entry, new directories only."""
import argparse,json,subprocess,sys
from pathlib import Path

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('outline',type=Path)
    parser.add_argument('style',choices=list('ABCDE'))
    parser.add_argument('seed',type=int)
    parser.add_argument('count',type=int)
    parser.add_argument('output',type=Path)
    parser.add_argument('--net',type=float,nargs=2,required=True)
    parser.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    a=parser.parse_args()
    if not a.worker:
        a.output.mkdir(parents=True,exist_ok=False)
        try:
            return subprocess.run([sys.executable,*sys.argv,'--worker'],timeout=90).returncode
        except subprocess.TimeoutExpired:
            (a.output/'timeout.txt').write_text('Rejected after 90 seconds')
            return 2
    if any(a.output.iterdir()):raise FileExistsError(a.output)
    from regions import generate
    try:
        d=generate(a.outline,a.style,a.seed,a.count,a.net,a.output)
        print(a.style,a.seed,d['local_pass'],d['junctions']['ok'],d['area_error_mm2'],d['violations'])
        return 0 if d['local_pass'] else 2
    except Exception as exc:
        (a.output/'failure.json').write_text(json.dumps(dict(local_pass=False,error=repr(exc))))
        raise

if __name__=='__main__':sys.exit(main())
