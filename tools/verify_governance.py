"""Offline reference identity and governance completeness check; not product QA."""
import hashlib
import json
from pathlib import Path
r = Path(__file__).resolve().parents[1]
m = json.loads((r / "references/originals/MANIFEST.json").read_text())
assert [i["style_id"] for i in m["images"]] == list("ABCDE")
for i in m["images"]:
    p = r / i["repository_path"]
    b = p.read_bytes()
    assert len(b) == i["bytes"], str(p)
    assert hashlib.sha256(b).hexdigest() == i["sha256"], str(p)
for name in ["AGENTS.md", "SYNC-PROTOCOL.md", "TASK-BOARD.md", "HANDOFF.md", "CHANGELOG.md", "DECISIONS.md", "governance/CONTROL-MANUAL.md", "governance/VISUAL-ACCEPTANCE.md", "governance/ACCEPTANCE-LOG.md", "docs/master-spec/NSS_Product_Requirements_Technical_Control_Master_V2.0.md"]:
    assert (r / name).is_file(), name
json.loads((r / "CURRENT-VERSION.json").read_text())
print("PASS: 5/5 original hashes and sizes; required control documents; state JSON")
print("NOT VERIFIED: application build, visual acceptance, branch protection, three-endpoint sync")
