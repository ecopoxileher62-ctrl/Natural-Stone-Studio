"""Offline governance checks. These checks do not authorize a product gate."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

LOCK_SHA256 = 'b04d5cee552e72e362f273508b5dfb8b9eec7e2467fe73ecdbbdd68f97c4417e'
REQUIRED = ('AGENTS.md', 'README.md', 'START-HERE.md', 'SYNC-PROTOCOL.md',
            'TASK-BOARD.md', 'HANDOFF.md', 'CHANGELOG.md', 'DECISIONS.md',
            'governance/CONTROL-MANUAL.md', 'governance/VISUAL-ACCEPTANCE.md',
            'governance/ENDPOINT-REGISTER.md', 'governance/BRANCH-PROTECTION-VERIFICATION.md',
            'governance/ACCEPTANCE-LOG.md', 'BOOTSTRAP.md',
            'governance/CONTINUITY-PROTOCOL.md', 'docs/UNIVERSAL-START-PROMPT.md',
            'development/SESSION-HANDOFF-TEMPLATE.md', 'recovery/README.md')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical_sha256(path):
    """Hash text as committed (LF), independent of CRLF checkout on Windows."""
    data = path.read_bytes().replace(b'\r\n', b'\n')
    return hashlib.sha256(data).hexdigest()


def read_json(root, name):
    return json.loads((root / name).read_text(encoding='utf-8'))


def contained(root, name):
    p = (root / name).resolve()
    require(p.is_relative_to(root.resolve()), f'Path outside repository: {name}')
    return p


def verify(root):
    root = Path(root)
    lock_path = root / 'governance/BASELINE-IDENTITIES.json'
    require(canonical_sha256(lock_path) == LOCK_SHA256,
            'Frozen identity lock changed; requires explicit reference/spec review')
    lock = read_json(root, 'governance/BASELINE-IDENTITIES.json')
    manifest = read_json(root, 'references/originals/MANIFEST.json')
    require(manifest['images'] == lock['images'], 'Image manifest differs from frozen identity lock')
    for item in lock['images']:
        p = contained(root, item['repository_path'])
        b = p.read_bytes()
        require(len(b) == item['bytes'], f'Original size mismatch: {p.name}')
        require(hashlib.sha256(b).hexdigest() == item['sha256'], f'Original hash mismatch: {p.name}')
    spec = contained(root, lock['spec_path'])
    require(canonical_sha256(spec) == lock['spec_sha256'],
            'Master V2.0 changed; requires explicit product review')
    for name in REQUIRED:
        require((root / name).is_file(), f'Missing control document: {name}')
    # Check real relative file links, not URLs, anchors or illustrative code paths.
    pages = ['README.md', 'START-HERE.md', 'references/README.md',
             'references/ABCDE-ORIGINAL-IMAGE-REGISTER.md']
    for name in pages:
        for target in re.findall(r'\]\(([^)]+)\)', (root / name).read_text(encoding='utf-8')):
            if target.startswith(('https:', 'http:', '#', 'mailto:')):
                continue
            require((root / name).parent.joinpath(target.split('#')[0]).exists(),
                    f'Broken link in {name}: {target}')
    state = read_json(root, 'governance/PROJECT-STATE.json')
    version = read_json(root, 'CURRENT-VERSION.json')
    gates = [f'G{i}' for i in range(7)]
    require(state['active_gate'] == version['active_gate'] and state['active_gate'] in gates,
            'Active gate inconsistent between state/version')
    require(set(state['gate_results']) == set(gates), 'Gate list incomplete')
    for gate in gates:
        result = state['gate_results'][gate]
        require(result in ('PASS', 'FAIL', 'NOT VERIFIED'), f'Invalid gate result: {gate}')
        if result == 'PASS':
            evidence = state.get('gate_evidence', {}).get(gate)
            require(bool(evidence) and contained(root, evidence).is_file(), f'Missing gate evidence: {gate}')
            require(all(state['gate_results'][g] == 'PASS' for g in gates[:gates.index(gate)]),
                    f'Prior gate not passed for {gate}')
    active = gates.index(state['active_gate'])
    require(all(state['gate_results'][g] == 'PASS' for g in gates[:active]), 'Active gate advanced prematurely')
    for name, result in state['readiness'].items():
        require(result in ('PASS', 'FAIL', 'NOT VERIFIED'), f'Invalid readiness: {name}')
        if result == 'PASS':
            evidence = state['evidence'].get(name)
            require(bool(evidence) and contained(root, evidence).is_file(), f'Missing readiness evidence: {name}')
    if state['parallel_product_writes_allowed']:
        require(state['gate_results']['G0'] == 'PASS' and all(
            state['readiness'][k] == 'PASS' for k in ('source_baseline', 'branch_protection', 'endpoint_sync')),
            'Parallel product writes declared without prerequisites')
    actions = read_json(root, 'development/NEXT-ACTIONS.json')['actions']
    ids = [a['id'] for a in actions]
    require(len(ids) == len(set(ids)), 'Duplicate next-action ID')
    for action in actions:
        require(action['gate'] in gates, 'Unknown next-action gate')
        require(action['status'] in ('OPEN', 'BLOCKED', 'IN PROGRESS', 'REVIEW', 'DONE'), 'Invalid action state')
        require(type(action['issue']) is int and action['issue'] > 0, 'Next action lacks Issue')
        require(type(action['priority']) is int and action['priority'] > 0, 'Invalid task priority')
        for name in action['inputs']:
            require(contained(root, name).is_file(), 'Missing task input: '+name)
    return 'PASS: five frozen originals, master V2.0, entry links, control files and state consistency'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        print(verify(args.root))
        print('Evidence presence is not proof of approval; product and endpoint acceptance remain separate.')
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f'FAIL: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
