"""Compare embedded manifest claims, without inferring missing archive bytes."""
import json
from pathlib import Path

previous = {}
for manifest in sorted(Path(".").glob("SOURCE-MANIFEST-*.json")):
    data = json.loads(manifest.read_text())
    current = {f["path"]: f["sha256"] for f in data["files"]}
    assert len(current) == len(data["files"])
    print(manifest.name, len(current))
    for path in sorted(previous.keys() | current.keys()):
        before, after = previous.get(path), current.get(path)
        if before != after:
            print(before or "-", after or "-", path)
    previous = current
