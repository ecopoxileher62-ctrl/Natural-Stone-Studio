"""Read-only local preflight; --fetch updates remote tracking refs only."""
import argparse
import json
import subprocess
from pathlib import Path
from verify_governance import verify

root = Path(__file__).resolve().parents[1]
def git(*args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch', action='store_true')
    args = parser.parse_args()
    if args.fetch:
        subprocess.run(['git', '-C', str(root), 'fetch', 'origin'], check=True)
    print('HEAD:', git('rev-parse', 'HEAD'))
    print('origin/main:', git('rev-parse', 'origin/main'))
    print('Local changes (preserve before switching):')
    print(git('status', '--short') or 'clean')
    print(verify(root))
    s = json.loads((root / 'governance/PROJECT-STATE.json').read_text())
    print('Gate:', s['active_gate'], '| parallel product writes:', s['parallel_product_writes_allowed'])
    print('Next: read START-HERE.md; inspect live Issues/PRs; claim a non-overlapping task.')
