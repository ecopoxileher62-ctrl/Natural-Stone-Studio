"""Verify and recover the original split handoff without touching the inputs."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

source, target = map(Path, sys.argv[1:3])
manifest = json.loads((source / 'NSS-Handoff-manifest.json').read_bytes())
assert manifest['bytes'] == 279512487
assert manifest['sha256'] == '5bfc5a6512542238fbe356b0ebf293cc8803e05e3d44deb2210170b3e0628c2c'
assert [entry['name'] for entry in manifest['parts']] == [
    f'NSS-Handoff-20261208.part{i:02}' for i in range(1, 15)
]
target.mkdir()
output = target / 'Natural-Stone-Studio-Codex-Handoff-20261208.zip'
whole = hashlib.sha256()
with output.open('xb') as restored:
    for entry in manifest['parts']:
        data = (source / entry['name']).read_bytes()
        assert len(data) == entry['bytes']
        assert hashlib.sha256(data).hexdigest() == entry['sha256'], entry['name']
        restored.write(data)
        whole.update(data)
assert output.stat().st_size == manifest['bytes'] and whole.hexdigest() == manifest['sha256']
with zipfile.ZipFile(output) as archive:
    members = archive.infolist()
    for member in members:
        name = PurePosixPath(member.filename)
        assert not name.is_absolute() and '..' not in name.parts
        assert not any(':' in p or '\\' in p for p in name.parts)
    assert archive.testzip() is None
    archive.extractall(target / 'extracted')
    print(f'PASS: {len(manifest["parts"])} parts, {output.stat().st_size} bytes, {len(members)} entries, ZIP CRC')
