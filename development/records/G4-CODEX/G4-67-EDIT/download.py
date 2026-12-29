import urllib.request,hashlib,json,sys
url="https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/download/v0.3.6-trial/Natural-Stone-Studio-v0.3.6-trial-win64.zip"
h=hashlib.sha256()
size=0
with urllib.request.urlopen(url,timeout=180) as r:
    for b in iter(lambda:r.read(1024*1024),b""):
        h.update(b)
        size+=len(b)
print(url,size,h.hexdigest())
assert size==233573400 and h.hexdigest()=="4fbb3e7d81b02a2bf58d2acba20d05bc23ecb077fa341b7b7accdcd3c12301e6"
print("anonymous download PASS")
