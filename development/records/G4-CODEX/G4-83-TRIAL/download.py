import urllib.request,hashlib,json,sys
url="https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/download/v0.3.9-trial/Natural-Stone-Studio-v0.3.9-trial-win64.zip"
h=hashlib.sha256()
size=0
with urllib.request.urlopen(url,timeout=180) as r:
    for b in iter(lambda:r.read(1024*1024),b""):
        h.update(b)
        size+=len(b)
print(url,size,h.hexdigest())
assert size==225655288 and h.hexdigest()=="40713e813ebdadcbfb86cb5576fc6159925e9d8533afb2d6baa95a3756df8613"
print("anonymous download PASS")


