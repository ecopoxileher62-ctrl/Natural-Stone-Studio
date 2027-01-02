import urllib.request,hashlib,json,sys
url="https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/download/v0.3.5-trial/Natural-Stone-Studio-v0.3.5-trial-win64.zip"
h=hashlib.sha256()
size=0
with urllib.request.urlopen(url,timeout=180) as r:
    for b in iter(lambda:r.read(1024*1024),b""):
        h.update(b)
        size+=len(b)
print(url,size,h.hexdigest())
assert size==233532372 and h.hexdigest()=="f757f766ce3ac8568ea11f6fe945eaad7de9b81509fc957d8aba84cf3263c294"
print("anonymous download PASS")
