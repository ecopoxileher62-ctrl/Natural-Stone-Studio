from pathlib import Path
import json
folder = Path(__file__).resolve().parent
new = json.loads((folder.parent/"G4-26-LOCAL-RING/final-conflict-comparison.json").read_bytes())["new"]
for file in ("owners.json","compound.json"):
    doc = json.loads((folder/file).read_bytes())
    print(file, doc["counts"])
    for row in doc["seams"]:
        if sorted(row["owners"]) in new:
            print(row["owners"], row["cause"], len(row["candidates"]))
