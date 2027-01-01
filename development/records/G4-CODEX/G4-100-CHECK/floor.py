"""Run only on an idle checkout. Enforce the larger of the two Eref windows."""
from pathlib import Path
import subprocess, sys
here=Path(__file__).resolve().parent
p=here.parents[3]/"research/g2_chatgpt/stone_limit_worker.py"
old=p.read_bytes()
line=b'                    trace["audit_seconds"] = samples'
assert old.count(line)==1
new=old.replace(line,b'                    watch.window = max(360, watch.window)\n'+line)
try:
    p.write_bytes(new)
    subprocess.run([sys.executable,str(here/"bench.py"),"E2","E"],check=True)
finally:
    assert p.read_bytes()==new
    p.write_bytes(old)
