import urllib.request,hashlib,json,sys
url="https://github.com/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/download/v0.3.7-trial/Natural-Stone-Studio-v0.3.7-trial-win64.zip"
h=hashlib.sha256()
size=0
with urllib.request.urlopen(url,timeout=180) as r:
    for b in iter(lambda:r.read(1024*1024),b""):
        h.update(b)
        size+=len(b)
print(url,size,h.hexdigest())
assert size==233593952 and h.hexdigest()=="3cc48f5aeb2aba4fac36b902ad623c2cbc31f53b0ffc3e09821b0494a3534ca1"
print("anonymous download PASS")

