"""Read-only verifier and entry point for the locked A visual generator."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from importlib.metadata import version
import argparse
import json
import sys

HOME=Path(__file__).resolve().parent
ROOT=HOME.parents[2]
LOCK=HOME/'a-field'/'A-1.0.lock.json'
ARCHIVE=ROOT/'recovery/0.8.6/NSS-0.8.6-dev-reference-routing-fix.zip'


def digest(p):
    raw=p.read_bytes()
    if p.suffix in ('.py','.json','.txt'):
        raw=raw.replace(b'\r\n',b'\n')
    return sha256(raw).hexdigest()


def verify(lock,root=ROOT):
    if not __debug__:raise RuntimeError('Normal Python with assertions required')
    if list(sys.version_info[:2])!=lock['python']:
        raise RuntimeError('Python version mismatch')
    for key,expected in lock['packages'].items():
        if version(key)!=expected:raise RuntimeError('Dependency drift: '+key)
    for name,expected in lock['files'].items():
        if digest(root/name)!=expected:raise RuntimeError('Content drift: '+name)


def bootstrap():
    lock=json.loads(LOCK.read_bytes())
    verify(lock)
    if any(m=='natural_stone_studio' or m.startswith('natural_stone_studio.') for m in sys.modules):
        raise RuntimeError('Run in a fresh interpreter')
    sys.path.insert(0,str(ARCHIVE/'NaturalStoneStudio-0.8.6-dev'))
    from field_pipeline import VALIDATION,RELEASE
    if RELEASE!=lock['release'] or list(map(list,VALIDATION))!=[r['params'] for r in lock['cases']]:
        raise RuntimeError('Inputs differ from locked cases')
    return lock


def replay(case,destination):
    from field_pipeline import trial
    report=trial(tuple(case['params']),destination)
    for k in ('base_edges','output_edges'):
        if case[k]!=report[k]:raise RuntimeError('Network mismatch: '+k)
    if report['failures'] or report['net_blocked'] or report['faces']!=case['params'][2]:
        raise RuntimeError('Sample check failed')
    return dict(seed=case['params'][3],base_edges=report['base_edges'],output_edges=report['output_edges'],
                input_equal=True,optimized_equal=True,construction_released=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay',action='store_true',help='Rebuild five networks in a temporary directory')
    parser.add_argument('--seed',type=int,help='Generate a rectangular visual trial, never a fabrication release')
    parser.add_argument('--output',type=Path,help='New directory for one trial or new JSON path for replay')
    args=parser.parse_args()
    if args.replay and args.seed is not None:parser.error('Choose replay or one seed')
    if args.seed is not None and (args.seed<0 or not args.output):parser.error('Provide a nonnegative seed and --output')
    if args.output and args.output.exists():parser.error('Refusing to replace existing files')
    lock=bootstrap()
    if args.replay:
        results=[]
        for case in lock['cases']:
            with TemporaryDirectory() as tmp:
                results.append(replay(case,Path(tmp)))
        if args.output:
            with args.output.open('x',encoding='utf8') as stream:
                json.dump(results,stream,indent=2)
                stream.write('\n')
        print('PASS: all registered baseline and optimized networks')
    elif args.seed is not None:
        args.output.mkdir(parents=True,exist_ok=False)
        case=next((c for c in lock['cases'] if c['params'][3]==args.seed),None)
        if case:
            replay(case,args.output)
        else:
            from field_pipeline import trial
            trial((3750,1600,38,args.seed),args.output,True)
        print('Diagnostic only. Check audit.json. No fabrication approval.')
    else:
        print('PASS:',lock['release'],len(lock['files']),'pinned files, dependencies and cases')

if __name__=='__main__':
    main()
