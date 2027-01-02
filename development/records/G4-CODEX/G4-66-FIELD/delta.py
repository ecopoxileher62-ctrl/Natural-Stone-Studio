from pathlib import Path
import json,collections,sys
root=Path(__file__).resolve().parent
def read(p): return json.loads(p.read_bytes())
for style in 'ABD':
    folder=root.parent/sys.argv[1]/'field'/f'{style}-1-1800-standard'/'1'
    def parse(path):
        d=read(folder/path/'geometry.json')
        return ({tuple(sorted(e['owners'])):e['points'] for e in d['edges'] if len(e['owners'])==2},
                {tuple(sorted(e['owners'])) for e in d['joint_selection']['shared_seam_unresolved']})
    base,trial=('before-mix','actual') if (folder/'before-mix').exists() else ('actual','mix-refit')
    a,x=parse(base)
    b,y=parse(trial)
    same={k for k in a.keys()&b.keys() if a[k]==b[k]}
    print(style,len(a),len(b),'retained connections',len(a.keys()&b.keys()),'identical',len(same),'resolved',len(x-y),'new',len(y-x),'unchanged issues',len(x&y))
