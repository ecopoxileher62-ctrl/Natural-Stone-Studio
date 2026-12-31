from pathlib import Path
import json,sys
from stone_limit_worker import LIVE
sys.path.insert(0,str(LIVE))
import curve_trial
from joint_audit_cache import same_report
path=Path(__file__).resolve().parent
diff=json.loads((path/"E2/1/actual/size-generation-trace.json").read_bytes())["audit_difference"]
assert same_report(diff["cached"],diff["reference"])
assert not diff["reference"]["ok"] and not diff["cached"]["ok"]
print("Degenerate #24 rejected in both reports; NaN bounds match.")
