"""Read-only startup. --fetch updates remote refs; never claims tasks or changes branches."""
import argparse
import json
import subprocess
from pathlib import Path
from verify_governance import verify
from verify_recovery import verify as verify_recovery


ALIASES = {
    'author_name': ('author_name', 'actor'),
    'endpoint': ('endpoint',),
    'session_id': ('session_id', 'session_instance'),
    'task': ('task',),
    'timestamp': ('timestamp',),
}


def pick(data, key):
    for name in ALIASES.get(key, (key,)):
        value = data.get(name)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ''


def read_update_logs(root):
    """Read signed update logs without ever blocking startup on a schema deviation."""
    entries, malformed = [], []
    for path in sorted(Path(root).glob('development/updates/*.json')):
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except (ValueError, OSError, UnicodeDecodeError) as exc:
            malformed.append({'path': str(Path(path).relative_to(root)), 'reason': 'unreadable: '+str(exc)})
            continue
        if not isinstance(data, dict):
            malformed.append({'path': str(Path(path).relative_to(root)), 'reason': 'not a JSON object'})
            continue
        entry = {key: pick(data, key) for key in ALIASES}
        entry['path'] = str(Path(path).relative_to(root))
        missing = [key for key in ('author_name', 'endpoint', 'session_id', 'task', 'timestamp') if not entry[key]]
        if missing:
            malformed.append({'path': entry['path'], 'reason': 'missing fields: '+', '.join(missing)})
            continue
        entries.append(entry)
    return entries, malformed


def git(root,*args):
    return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()


def select_actions(actions, gate):
    return sorted((a for a in actions if a['gate']==gate and a['status']=='OPEN'),
                  key=lambda a:(a['priority'],a['id']))


def snapshot(root):
    root=Path(root)
    state=json.loads((root/'governance/PROJECT-STATE.json').read_text(encoding='utf-8'))
    actions=json.loads((root/'development/NEXT-ACTIONS.json').read_text(encoding='utf-8'))['actions']
    logs,malformed=read_update_logs(root)
    return {'head':git(root,'rev-parse','HEAD'),'main':git(root,'rev-parse','origin/main'),
            'worktree':git(root,'status','--short') or 'clean','gate':state['active_gate'],
            'parallel_product_writes_allowed':state['parallel_product_writes_allowed'],
            'governance':verify(root),'recovery':verify_recovery(root),
            'next_actions_pending_live_issue_check':select_actions(actions,state['active_gate']),
            'recent_signed_logs':sorted(logs,key=lambda a:a['timestamp'],reverse=True)[:5],
            'malformed_update_logs':malformed,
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
