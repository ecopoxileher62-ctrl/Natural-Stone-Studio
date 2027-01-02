from pathlib import Path
import json,sys,hashlib
for arg in sys.argv[1:]:
    root=Path(arg)
    data=json.loads((root/"PACKAGE-MANIFEST.json").read_bytes())
    for item in data["files"]:
        p=root/item["path"]
        assert hashlib.sha256(p.read_bytes()).hexdigest()==item["sha256"],p
    assert not list(root.rglob("*.pyc"))
    print(root.name,root.parent.name,len(data["files"]),"PASS")
