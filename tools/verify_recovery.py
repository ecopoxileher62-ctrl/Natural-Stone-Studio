"""Verify immutable recovery artifacts. No dependencies installed; no product gate granted."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import zipfile

ARTIFACTS = {
 'NSS-0.8.6-dev-reference-routing-fix.zip': 'c1eceddf83c66579d54ba569480834c3542652e19a7ae68ea16c31da8ff677c6',
 'natural_stone_studio-0.8.6.dev0-py3-none-any.whl': '6b6748fbd28edf5f9fb272350eb8c68c0ae324ce7b8fbba00761105a193bb762',
}
PREFIX = 'NaturalStoneStudio-0.8.6-dev/'


def verify(root, extract=None):
    folder = Path(root)/'recovery/0.8.6'
    for name, digest in ARTIFACTS.items():
        if hashlib.sha256((folder/name).read_bytes()).hexdigest() != digest:
            raise ValueError('Recovery artifact SHA mismatch: '+name)
    with zipfile.ZipFile(folder/list(ARTIFACTS)[0]) as z, zipfile.ZipFile(folder/list(ARTIFACTS)[1]) as wheel:
        for archive in (z, wheel):
            if archive.testzip() is not None:
                raise ValueError('Archive CRC failure')
            if sum(i.file_size for i in archive.infolist()) > 50_000_000:
                raise ValueError('Unexpected uncompressed artifact size')
            for i in archive.infolist():
                path = PurePosixPath(i.filename)
                if path.is_absolute() or '..' in path.parts or '\\' in i.filename or stat.S_ISLNK(i.external_attr >> 16):
                    raise ValueError('Unsafe archive member')
        manifest = json.loads(z.read(PREFIX+'SOURCE-MANIFEST-0.8.6.json'))
        if len(manifest['files']) != manifest['file_count']:
            raise ValueError('Manifest entry count mismatch')
        for item in manifest['files']:
            b = z.read(PREFIX+item['path'])
            if len(b) != item['size_bytes'] or hashlib.sha256(b).hexdigest() != item['sha256']:
                raise ValueError('Source manifest mismatch: '+item['path'])
        package = [n for n in wheel.namelist() if n.startswith('natural_stone_studio/') and not n.endswith('/')]
        for name in package:
            if wheel.read(name) != z.read(PREFIX+name):
                raise ValueError('Wheel/source mismatch: '+name)
        if extract:
            target = Path(extract)
            if target.exists():
                raise ValueError('Extract destination must be new; never overwrite another workspace')
            target.mkdir(parents=True)
            z.extractall(target)
        return {'source_sha256':ARTIFACTS[list(ARTIFACTS)[0]],'wheel_sha256':ARTIFACTS[list(ARTIFACTS)[1]],
                'crc':'PASS','source_manifest_matched':len(manifest['files']),
                'wheel_package_files_matched':len(package),'source_file_count':sum(not n.endswith('/') for n in z.namelist()),
                'scope':'Exact recovery candidate only; no G0, runtime, visual or production acceptance'}

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument('--extract', type=Path)
    args = p.parse_args()
    print(json.dumps(verify(args.root,args.extract),indent=2))
