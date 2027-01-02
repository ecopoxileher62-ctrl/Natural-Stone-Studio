"""Create a fresh trial draft, never replace an existing release or asset. Run from repository root."""
import sys,json,urllib.request,hashlib
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from tools.publish_trial_release import credential,call,upload,digest,REPO
tag="v0.3.10-trial"
path=Path(sys.argv[1])
sha=sys.argv[2]
token=credential()[1]
expected="c17cb48266e17b864990f1cc18406b181750fa4d332dfd498610d0a2476d1aa9"
assert digest(path)==expected and path.stat().st_size==216738192
def api(method,url,payload=None):
    return json.loads(call(token,method,url,payload)[1])
if len(sys.argv)==3:
    draft=api("POST","/releases",dict(tag_name=tag,target_commitish=sha,draft=True,prerelease=True,
        name="Natural Stone Studio v0.3.10-trial · Windows 64 位试用版",
        body=Path(__file__).with_name("release.md").read_text(encoding="utf-8-sig")+"\n\nCommit "+sha+"\n\nSHA-256 "+expected))
else:
    draft=api("GET","/releases/"+str(int(sys.argv[3])))
assert draft["tag_name"]==tag and draft["target_commitish"]==sha and draft["draft"]
print("draft",draft["id"],flush=True)
asset=next((a for a in draft["assets"] if a["name"]==path.name),None)
if asset is None:
    asset=upload(token,draft["id"],path.name,path)
print(asset["state"],asset["size"],asset.get("digest"),flush=True)
assert asset["size"]==path.stat().st_size and asset["state"]=="uploaded"
assert asset.get("digest")=="sha256:"+expected
if "--publish" not in sys.argv:
    print("verified draft only")
    sys.exit()
release=api("PATCH","/releases/"+str(draft["id"]),dict(draft=False,prerelease=True,make_latest="false"))
print(release["html_url"],flush=True)


