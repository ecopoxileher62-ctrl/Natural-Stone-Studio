"""Publish the Windows trial package as a GitHub release asset.

The credential comes from the git credential manager, the same one the
push uses. The tag is pointed at the commit that carries the release, the
uploaded file is read back from the release afterwards and its digest is
compared with the local one, so the release is only reported as
delivered when the remote bytes match.
"""
from __future__ import annotations

import hashlib
import http.client
import json
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO = "ecopoxileher62-ctrl/Natural-Stone-Studio"
API = f"https://api.github.com/repos/{REPO}"
UPLOAD = f"https://uploads.github.com/repos/{REPO}"


def credential() -> tuple[str, str]:
    """The GitHub credential of the git credential manager."""
    request = ("protocol=https\nhost=github.com\n\n").encode("utf8")
    result = subprocess.run(["git", "credential", "fill"], input=request,
                            capture_output=True, check=True)
    fields = dict(line.split("=", 1)
                  for line in result.stdout.decode("utf8").splitlines() if "=" in line)
    return fields["username"], fields["password"]


def call(token: str, method: str, path: str, payload=None):
    """One JSON API call."""
    url = path if path.startswith("http") else API + path
    data = json.dumps(payload).encode("utf8") if payload is not None else None
    request = urllib.request.Request(url, data=data, method=method)
    request.add_header("Authorization", f"Bearer {token}")
    request.add_header("Accept", "application/vnd.github+json")
    request.add_header("X-GitHub-Api-Version", "2022-11-28")
    if data is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        print("HTTP", error.code, error.read().decode("utf8", "replace")[:800])
        raise


def upload(token: str, release_id: int, name: str, path: Path) -> dict:
    """Upload one asset with an explicit content length."""
    connection = http.client.HTTPSConnection("uploads.github.com", timeout=3600)
    query = urllib.parse.urlencode({"name": name})
    connection.request("POST", f"/repos/{REPO}/releases/{release_id}/assets?{query}",
                       body=path.read_bytes(),
                       headers={"Authorization": f"Bearer {token}",
                                "Accept": "application/vnd.github+json",
                                "Content-Type": "application/octet-stream",
                                "Content-Length": str(path.stat().st_size)})
    response = connection.getresponse()
    payload = response.read()
    connection.close()
    if response.status >= 300:
        print("HTTP", response.status, payload.decode("utf8", "replace")[:800])
        raise RuntimeError("asset upload failed")
    return json.loads(payload.decode("utf8"))


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main() -> int:
    tag = sys.argv[1]
    commit = sys.argv[2]
    asset = Path(sys.argv[3])
    name = sys.argv[4]
    title = sys.argv[5]
    notes = Path(sys.argv[6]).read_text(encoding="utf8")
    username, token = credential()
    print("authenticated as", username)

    # The tag must point at the commit that carries the release.
    status, raw = call(token, "PATCH", f"/git/refs/tags/{tag}",
                       {"sha": commit, "force": True})
    print("tag", tag, "->", json.loads(raw.decode("utf8"))["object"]["sha"])

    status, raw = call(token, "GET", "/releases/tags/" + tag)
    release = json.loads(raw.decode("utf8"))
    if release.get("draft"):
        status, raw = call(token, "PATCH", f"/releases/{release['id']}",
                           {"draft": False, "name": title, "body": notes})
        release = json.loads(raw.decode("utf8"))
    print("release", release["html_url"])

    for existing in release.get("assets") or []:
        if existing.get("name") == name:
            call(token, "DELETE", f"/releases/assets/{existing['id']}")
    uploaded = upload(token, release["id"], name, asset)
    print("asset", uploaded["browser_download_url"])

    local = digest(asset)
    url = f"https://github.com/{REPO}/releases/download/{tag}/{name}"
    request = urllib.request.Request(url)
    request.add_header("Authorization", f"Bearer {token}")
    h = hashlib.sha256()
    size = 0
    with urllib.request.urlopen(request, timeout=3600) as response:
        while True:
            block = response.read(1 << 20)
            if not block:
                break
            h.update(block)
            size += len(block)
    remote = h.hexdigest()
    print("local ", local, asset.stat().st_size)
    print("remote", remote, size)
    print("MATCH" if remote == local else "MISMATCH")
    return 0 if remote == local else 1


if __name__ == "__main__":
    sys.exit(main())
