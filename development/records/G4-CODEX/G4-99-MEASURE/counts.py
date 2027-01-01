from pathlib import Path
import json
root=Path(__file__).resolve().parent
for label in ("C","E","C2","E2"):
    case=label[0]
    baseline=root.parent/"G4-98-RINGS"/("C2" if case=="C" else "E")
    def totals(folder):
        rows=[json.loads((folder/"1"/stage/"size-generation-trace.json").read_bytes()) for stage in ("before-mix","actual")]
        return [sum(row.get(name,0) for row in rows) for name in ("allocation_candidate_scores","reused_owner_scores","carried_scores","local_replays","score_cpu")]
    old,new=totals(baseline),totals(root/label)
    print(label,old,new)
    assert old[:2]==new[:2]
    print("measurements",old[0]-old[1],new[0]-new[1]-new[2])
