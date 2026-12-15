#!/usr/bin/env python3
"""Read-only audit of the four Dec 8 irregular frozen shared-seam snapshots.

No candidate generation, no seed search, no CAD mutation. Historical screening
metrics ONLY; not formal technical or construction acceptance.
"""
import argparse
import io
import json
import sys
import tempfile
import zipfile
from pathlib import Path
import numpy as np

CASES = ('A-L', 'B-L', 'A-angled', 'B-angled')

def audit_archive(path):
    with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory(prefix='nss-archive-audit-') as td:
        if z.testzip():
            raise ValueError('Archive CRC error')
        root = Path(td)
        for filename in z.namelist():
            if filename.startswith(('experiment/', 'frozen/')) and filename.endswith('.py'):
                target = root / filename
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(filename))
        sys.path.insert(0, str(root / 'experiment'))
        try:
            import irregular_paving
            report = {}
            for name in CASES:
                manifest = json.loads(z.read(f'experiment/{name}.json'))
                with np.load(io.BytesIO(z.read(f'experiment/{name}.npz')), allow_pickle=False) as snap:
                    seams = [snap[k] for k in snap.files]
                boundary = np.asarray(manifest['boundary_vertices_mm'], dtype=float)
                irregular_paving.review.BOUNDARY = boundary
                metrics = irregular_paving.audit(seams, boundary, check_crossings=False)
                metrics = json.loads(json.dumps(metrics, default=lambda v: v.item()))
                assert metrics['stones'] == manifest['stones'], name
                report[name] = {'source_seed': manifest['seed'],
                                'source_seam_count': len(seams),
                                'metrics': metrics,
                                'formal_120sqm_acceptance': 'NOT_RUN',
                                'construction_gate': 'NOT_APPROVED'}
        finally:
            sys.path.pop(0)
            sys.modules.pop('irregular_paving', None)
            sys.modules.pop('detail_stone_review', None)
            sys.modules.pop('adjust_seam_amplitude', None)
            sys.modules.pop('fit_stone_contacts', None)
        return report

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('original_history_zip', type=Path)
    p.add_argument('--output', type=Path)
    args = p.parse_args()
    data = audit_archive(args.original_history_zip)
    result = json.dumps(data, indent=2, ensure_ascii=False) + '\n'
    print(result)
    if args.output:
        args.output.write_text(result, encoding='utf-8')
