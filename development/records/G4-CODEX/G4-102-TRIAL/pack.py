from pathlib import Path
import sys,zipfile,json,hashlib,gzip
root=Path(sys.argv[1])
pkg=root/"Natural-Stone-Studio"
archive=root/"Natural-Stone-Studio-v0.3.11-trial-win64.zip"
data=(pkg/"PACKAGE-MANIFEST.json").read_bytes()
files=json.loads(data)["files"]
assert not any(item["path"].endswith(".pyc") for item in files)
with zipfile.ZipFile(archive,"x",zipfile.ZIP_DEFLATED,compresslevel=3) as z:
    for item in files:
        p=pkg/item["path"]
        b=p.read_bytes()
        assert hashlib.sha256(b).hexdigest()==item["sha256"],p
        z.writestr(p.relative_to(root).as_posix(),b)
    z.writestr(pkg.name+"/PACKAGE-MANIFEST.json",data)
Path(__file__).with_name("manifest.json.gz").write_bytes(gzip.compress(data))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert not (root/"桌面 & 测试").exists()
    z.extractall(root/"桌面 & 测试")
print(len(files),archive.stat().st_size,hashlib.sha256(archive.read_bytes()).hexdigest(),max(len(x.filename) for x in z.infolist()))


