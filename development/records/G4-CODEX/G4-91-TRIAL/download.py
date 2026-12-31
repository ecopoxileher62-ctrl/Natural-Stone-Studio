import urllib.request,hashlib,json,sys
url="https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/download/v0.3.10-trial/Natural-Stone-Studio-v0.3.10-trial-win64.zip"
h=hashlib.sha256()
size=0
with urllib.request.urlopen(url,timeout=180) as r:
    for b in iter(lambda:r.read(1024*1024),b""):
        h.update(b)
        size+=len(b)
print(url,size,h.hexdigest())
assert size==216738192 and h.hexdigest()=="c17cb48266e17b864990f1cc18406b181750fa4d332dfd498610d0a2476d1aa9"
print("anonymous download PASS")


