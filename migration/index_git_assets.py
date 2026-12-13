"""Index the committed bytes of a pinned Git tree as a reproducible CSV."""

import argparse
import csv
import hashlib
from pathlib import Path
import subprocess


def git(*args, input_bytes=None):
    return subprocess.run(
        ['git', *args], input=input_bytes, capture_output=True, check=True, timeout=30,
    ).stdout


def index(revision):
    commit = git('rev-parse', '--verify', f'{revision}^{{commit}}').strip().decode('ascii')
    entries = []
    for item in git('ls-tree', '-rz', commit).split(b'\0')[:-1]:
        metadata, path = item.split(b'\t', 1)
        mode, kind, oid = metadata.decode('ascii').split()
        if kind != 'blob':
            raise ValueError(f'Cannot hash non-blob entry {path!r} ({kind})')
        entries.append((path.decode('utf-8'), mode, oid))

    request = ''.join(f'{oid}\n' for oid in dict.fromkeys(row[2] for row in entries))
    data = git('cat-file', '--batch', input_bytes=request.encode('ascii'))
    blobs = {}
    offset = 0
    for oid in request.splitlines():
        header_end = data.index(b'\n', offset)
        found_oid, kind, size_text = data[offset:header_end].decode('ascii').split()
        size = int(size_text)
        start = header_end + 1
        end = start + size
        if (found_oid, kind) != (oid, 'blob') or data[end:end + 1] != b'\n':
            raise ValueError(f'Unexpected Git response for blob {oid}')
        raw = data[start:end]
        storage = 'git-lfs-pointer' if raw.startswith(b'version https://git-lfs.github.com/spec/v1\n') else 'git'
        blobs[oid] = (size, hashlib.sha256(raw).hexdigest(), storage)
        offset = end + 1
    if offset != len(data):
        raise ValueError('Unexpected trailing Git blob data')

    return [(commit, path, mode, oid, *blobs[oid]) for path, mode, oid in entries]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('revision', help='Git commit to index')
    parser.add_argument('output', type=Path, help='Output CSV path')
    args = parser.parse_args()
    rows = index(args.revision)
    with args.output.open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(['source_commit', 'path', 'git_mode', 'git_blob', 'bytes', 'sha256', 'storage'])
        writer.writerows(rows)
    print(f'{len(rows)} paths, {sum(row[4] for row in rows)} bytes; '
          f'{sum(row[6] == "git-lfs-pointer" for row in rows)} LFS pointers')


if __name__ == '__main__':
    main()
