"""Read-only startup. --fetch updates remote refs; never claims tasks or changes branches."""
import argparse
import json
import subprocess
from pathlib import Path
from verify_governance import verify
from verify_recovery import verify as verify_recovery


def git(root,*args):
    return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()


def select_actions(actions, gate):
    return sorted((a for a in actions if a['gate']==gate and a['status']=='OPEN'),
                  key=lambda a:(a['priority'],a['id']))


def snapshot(root):
    root=Path(root)
    state=json.loads((root/'governance/PROJECT-STATE.json').read_text())
    actions=json.loads((root/'development/NEXT-ACTIONS.json').read_text())['actions']
    logs=[]
    for path in (root/'development/updates').glob('*.json'):
        d=json.loads(path.read_text())
        logs.append({'author':d['author_name'],'endpoint':d['endpoint'],'session':d['session_id'],
                     'task':d['task'],'timestamp':d['timestamp'],'path':str(path.relative_to(root))})
    return {'head':git(root,'rev-parse','HEAD'),'main':git(root,'rev-parse','origin/main'),
            'worktree':git(root,'status','--short') or 'clean','gate':state['active_gate'],
            'parallel_product_writes_allowed':state['parallel_product_writes_allowed'],
            'governance':verify(root),'recovery':verify_recovery(root),
            'next_actions_pending_live_issue_check':select_actions(actions,state['active_gate']),
            'recent_signed_logs':sorted(logs,key=lambda a:a['timestamp'],reverse=True)[:5],
            'live_issue_pr_check':'REQUIRED — snapshots are not task locks or live GitHub status',
            'read_first':['START-HERE.md','HANDOFF.md','BOOTSTRAP.md','AGENTS.md'],
            'recent_commits':git(root,'log','-5','--format=%h %s')}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fetch',action='store_true')
    p.add_argument('--json',action='store_true')
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    args=p.parse_args()
    if args.fetch:
        subprocess.run(['git','-C',str(args.root),'fetch','origin'],check=True)
    result=snapshot(args.root)
    result['head_differs_from_main'] = result['head'] != result['main']
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if not args.json and result['head_differs_from_main']:
        print('NOTICE: HEAD differs from latest tracked main. Preserve work and inspect differences before choosing a base.')
