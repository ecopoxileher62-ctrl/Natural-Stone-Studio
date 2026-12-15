#!/usr/bin/env python3
"""Read-only integrity gate for archived Dec 8 irregular geometry; NEVER generates paving."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

EXPECTED_ARCHIVE_SHA = "ab564e51ce416f104215c5c2908dbfc4ecfb8c0a6445693df0c6190ec7518d4c"
EXPECTED = {
    "A-L": (1024, 120, 356, "6a11fc9edb0fed093e692592deb68754d9da1abfa835f032380709df42530b8e", "8e7a8476243c96f34f7c2eafa351083c9cfd178e49e2ae935935e1871711d1b4"),
    "B-L": (1021, 109, 304, "78397e053c7bd45fd2df33c2b539e38068025763444c9640b396ac629cccca1b", "79a414622ae233767fcd096f8fe0d4f2cbff55c2e0a4138785707b3e59568794"),
    "A-angled": (1027, 117, 347, "2f84af65fd441a30f4855327b43942cd8a895a1cdb1808342908b0927d267c81", "d0f6b68f9288df3fc06259de75a218cd630ee5663a3f7eb08aa9698beb872b4b"),
    "B-angled": (1023, 97, 285, "90f3365dcbe6254583d574e74fa0d2e1ea02b0be7f83cb60f584595feffa5f67", "a22e4c577d3049f428db85cca2b6f3a604628a2f2e291af675d57a0cf6e1c220"),
}
def sha(data):
    return hashlib.sha256(data).hexdigest()

def verify(path):
    failures=[]
    actual=sha(path.read_bytes())
    result={"source":str(path),"archive_sha256":actual,"cases":{}}
    if actual!=EXPECTED_ARCHIVE_SHA: failures.append("archive sha256 mismatch")
    with ZipFile(path) as z:
        bad=z.testzip()
        if bad: failures.append("zip CRC failure: "+bad)
        names=set(z.namelist())
        for name,(seed,stones,seams,npz,dxf) in EXPECTED.items():
            original="original_archive/experiment/"+name
            ev="derived_and_verified/"+name+"-evidence.json"
            dp="derived_and_verified/"+name+"-derived-from-frozen-npz.dxf"
            paths=[original+".json",original+".npz",original+".png",ev,dp]
            if any(x not in names for x in paths):
                failures.append(name+": missing files");continue
            meta=json.loads(z.read(original+".json"))
            e=json.loads(z.read(ev))
            checks={
                "selected_seed":meta.get("seed")==seed==e.get("selected_seed_from_original_json"),
                "candidate_list":seed in meta.get("generated_seeds",[]),
                "stones":meta.get("stones")==stones==e.get("stones_reported"),
                "seams":e.get("original_seams")==seams,
                "npz_sha256":sha(z.read(original+".npz"))==npz==e.get("snapshot_sha256"),
                "json_sha256":sha(z.read(original+".json"))==e.get("json_sha256"),
                "png_sha256":sha(z.read(original+".png"))==e.get("reference_image_sha256"),
                "derived_dxf_sha256":sha(z.read(dp))==dxf==e.get("derived_dxf_sha256"),
            }
            if not all(checks.values()):
                failures.append(name+": "+",".join(k for k,v in checks.items() if not v))
            result["cases"][name]={"selected_seed":seed,"stones":stones,"seams":seams,"checks":checks,"construction_pass":False}
    result["errors"]=failures
    result["status"]="PASS_EVIDENCE_INTEGRITY_ONLY" if not failures else "FAIL"
    return result

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("--json-out",type=Path)
    args=parser.parse_args()
    output=verify(args.archive)
    text=json.dumps(output,ensure_ascii=False,indent=2)
    print(text)
    if args.json_out: args.json_out.write_text(text+"\n",encoding="utf-8")
    raise SystemExit(bool(output["errors"]))
