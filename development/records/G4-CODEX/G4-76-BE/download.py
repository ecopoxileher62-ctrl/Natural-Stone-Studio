import urllib.request,hashlib,json,sys
url="https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/download/v0.3.8-trial/Natural-Stone-Studio-v0.3.8-trial-win64.zip"
h=hashlib.sha256()
size=0
with urllib.request.urlopen(url,timeout=180) as r:
    for b in iter(lambda:r.read(1024*1024),b""):
        h.update(b)
        size+=len(b)
print(url,size,h.hexdigest())
assert size==233602380 and h.hexdigest()=="7308cd7a9377121758618d35cf551025a1dbea5f36a871345c71046307053c1b"
print("anonymous download PASS")


