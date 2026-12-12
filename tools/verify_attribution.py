"""Validate named change logs for a Git diff; does not authenticate identities."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True)


ALIASES = {
    'author_name': ('author_name', 'actor'),
    'endpoint': ('endpoint',),
    'session_id': ('session_id', 'session_instance'),
    'task': ('task',),
    'branch': ('branch',),
    'summary': ('summary',),
}


def field(data, key):
    """Accept the canonical key or a documented legacy alias; never a placeholder."""
    for name in ALIASES.get(key, (key,)):
        value = data.get(name)
        if isinstance(value, str) and value.strip():
            if value.strip().lower() in ('ai', 'unknown', 'tbd', 'todo', '开发端') or '填写' in value:
                raise ValueError(f'{key}: placeholder value is not allowed')
            return value.strip()
    raise ValueError(f'missing real {key}')


def issue_number(data):
    value = data.get('issue')
    if isinstance(value, bool):
        raise ValueError('missing Issue number')
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        digits = value.strip().lstrip('#')
        if digits.isdigit():
            return int(digits)
    raise ValueError('missing Issue number')


def check(root, changes):
    # changes: [(status, path)]; git diff disables rename detection to expose both paths.
    root = Path(root)
    prefix = 'development/updates/'
    logs = [(s, p) for s, p in changes if p.startswith(prefix) and p.endswith('.json')]
    if any(s != 'A' for s, _ in logs):
        raise ValueError('Historical update logs must not be edited or deleted; append a correction')
    if changes and not logs:
        raise ValueError('Every update needs a NEW named development/updates/*.json log')
    covered = set()
    for _, path in logs:
        data = json.loads((root / path).read_text(encoding='utf-8'))
        if not isinstance(data, dict):
            raise ValueError(f'{path}: signed log must be a JSON object')
        for key in ('author_name', 'endpoint', 'session_id', 'task', 'branch', 'summary'):
            field(data, key)
        if issue_number(data) <= 0:
            raise ValueError(f'{path}: missing Issue number')
        if not re.fullmatch(r'[0-9a-f]{40}', data.get('base_sha','')):
            raise ValueError(f'{path}: invalid base SHA')
        stamp = datetime.fromisoformat(data.get('timestamp','').replace('Z','+00:00'))
        if stamp.tzinfo is None:
            raise ValueError(f'{path}: timestamp needs timezone')
        files = data.get('files')
        if not isinstance(files, list) or not files or any(not isinstance(p,str) or not p or Path(p).is_absolute() or '..' in Path(p).parts for p in files):
            raise ValueError(f'{path}: invalid file scope')
        if not isinstance(data.get('validation'),list) or not data['validation'] or any(not isinstance(v,str) or not v.strip() for v in data['validation']):
            raise ValueError(f'{path}: missing validation results')
        covered.update(files)
    missing = {p for _, p in changes} - covered
    if missing:
        raise ValueError('Files missing from signed logs: '+', '.join(sorted(missing)))
    return f'PASS: {len(logs)} named update log(s), {len(changes)} changed paths covered'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', required=True)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args=parser.parse_args()
    base=args.base
    # A new-branch push has no before SHA. Inspect its latest commit; PR checks full base.
    if base and set(base)=={'0'}:
        base='HEAD^'
    try:
        git(args.root,'rev-parse','--verify',base+'^{commit}')
        fields=git(args.root,'diff','--no-renames','--name-status','-z',base).strip('\0').split('\0')
        changes=[] if fields==[''] else list(zip(fields[::2],fields[1::2]))
        print(check(args.root,changes))
    except (ValueError, OSError, TypeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f'FAIL: {exc}\n')


if __name__=='__main__':
    main()
