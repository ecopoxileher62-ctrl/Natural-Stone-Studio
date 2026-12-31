import json,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from tools.publish_trial_release import credential
token=credential()[1]
def api(update=False):
    args=["curl.exe","-fsS","--retry","3","--max-time","40","-H","@-"]
    if update:
        args+=["-X","PATCH","-H","Content-Type: application/json","--data",json.dumps(dict(draft=False,prerelease=True,make_latest="false"))]
    args+=["https://api.github.com/repos/ecopoxileher62-ctrl/Natural-Stone-Studio/releases/504851848"]
    return json.loads(subprocess.run(args,input=("Authorization: Bearer "+token+"\n").encode(),stdout=subprocess.PIPE,check=True).stdout)
d=api()
assert d["tag_name"]=="v0.3.9-trial" and d["target_commitish"]=="c828c6b94e22623555bea0f2d5c9b6e13e81b09e"
a,=d["assets"]
assert a["state"]=="uploaded" and a["size"]==225655288 and a["digest"]=="sha256:40713e813ebdadcbfb86cb5576fc6159925e9d8533afb2d6baa95a3756df8613"
print(a["digest"],a["size"],flush=True)
if d["draft"]:d=api(True)
assert not d["draft"] and d["prerelease"]
print(d["html_url"],a["browser_download_url"])
