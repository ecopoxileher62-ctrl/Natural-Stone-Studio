"""Create a byte-verifiable evidence set. No regenerated failures or screenshots."""
from fit import HERE,ROOT
import hashlib,json,zipfile
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def pack():
    records={}
    for name in ['runs','v2','local','tangent','exchange','boundary']:
        files=sorted(f for f in (HERE/name).rglob('*') if f.is_file())
        if not files:raise FileNotFoundError(name)
        package=HERE/(name+'.zip')
        with zipfile.ZipFile(package,'x',zipfile.ZIP_DEFLATED) as z:
            for p in files:z.write(p,p.relative_to(HERE).as_posix())
        with zipfile.ZipFile(package) as z:
            if z.testzip() is not None:raise ValueError(name)
            for p in files:
                key=p.relative_to(HERE).as_posix()
                if z.read(key)!=p.read_bytes():raise ValueError(key)
                records[key]=digest(p)
    with (HERE/'members.json').open('x') as f:json.dump(records,f,indent=2)
    print(len(records))
if __name__=='__main__':pack()
