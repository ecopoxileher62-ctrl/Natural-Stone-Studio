#!/usr/bin/env python3
"""Losslessly reassemble the verified 2026-12-08 historical archive from Git parts.

No stone generation. Every part is validated by its Git SHA-1 blob-object identity;
the final ZIP is validated by size, SHA-256, and every ZIP member CRC. Fail closed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

def git_blob_hash(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()

def rebuild(parts_dir, output, manifest_path=None):
    parts_dir=Path(parts_dir)
    output=Path(output)
    manifest_path=Path(manifest_path) if manifest_path else parts_dir.parent/"original_archive_parts.manifest.json"
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
    if len(manifest["parts"])!=15:
        raise ValueError("Expected 15 original byte chunks")
    output.parent.mkdir(parents=True,exist_ok=True)
    tmp=output.with_name(output.name+".tmp")
    total=0
    digest=hashlib.sha256()
    try:
        with tmp.open("wb") as target:
            for entry in manifest["parts"]:
                path=parts_dir/entry["filename"]
                data=path.read_bytes()
                if len(data)!=entry["bytes"]:
                    raise ValueError("Part size mismatch: "+path.name)
                if git_blob_hash(data)!=entry["git_blob_sha1"]:
                    raise ValueError("Part Git object hash mismatch: "+path.name)
                target.write(data)
                digest.update(data)
                total+=len(data)
        if total!=manifest["original_size_bytes"]:
            raise ValueError("Reassembled byte length mismatch")
        if digest.hexdigest()!=manifest["original_sha256"]:
            raise ValueError("Original ZIP SHA-256 mismatch")
        with zipfile.ZipFile(tmp) as archive:
            corrupt=archive.testzip()
            if corrupt is not None:
                raise ValueError("ZIP member CRC failed: "+corrupt)
        tmp.replace(output)
    finally:
        if tmp.exists():
            tmp.unlink()
    print("PASS: original ZIP restored verbatim:",output)
    print("bytes:",total,"SHA-256:",digest.hexdigest())
    return output

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("parts_dir",type=Path)
    ap.add_argument("--output",type=Path,required=True)
    ap.add_argument("--manifest",type=Path)
    args=ap.parse_args()
    rebuild(args.parts_dir,args.output,args.manifest)
