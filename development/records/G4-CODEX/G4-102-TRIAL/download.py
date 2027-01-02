import urllib.request,hashlib,json,sys
url="https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/download/v0.3.11-trial/Natural-Stone-Studio-v0.3.11-trial-win64.zip"
h=hashlib.sha256()
size=0
with urllib.request.urlopen(url,timeout=180) as r:
    for b in iter(lambda:r.read(1024*1024),b""):
        h.update(b)
        size+=len(b)
print(url,size,h.hexdigest())
assert size==216751883 and h.hexdigest()=="0f4f94dbb9dbb91d1ce8047605be7f27ff52df5eca6cbb216ff9e144fdcae962"
print("anonymous download PASS")



