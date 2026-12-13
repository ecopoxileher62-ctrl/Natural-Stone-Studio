"""Analyze the repository's locked A/B originals using an extracted 0.8.6 candidate."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[3]


def analyze(image, style, mode, expected_hash):
    import cv2
    import numpy
    import shapely
    from natural_stone_studio.core.reference_learning import analyze_reference_image

    raw = image.read_bytes()
    if sha256(raw).hexdigest() != expected_hash:
        raise ValueError(f'Original identity check failed: {style}')
    profile = analyze_reference_image(image, style_id=style, mode=mode, source_image=raw).profile
    if profile['source_sha256'] != expected_hash:
        raise ValueError(f'Profile identity check failed: {style}')
    print(json.dumps({'requested_mode': mode, 'opencv': cv2.__version__,
                      'numpy': numpy.__version__, 'shapely': shapely.__version__, 'profile': profile},
                     allow_nan=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_root', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    images = json.loads((ROOT / 'governance/BASELINE-IDENTITIES.json').read_text(encoding='utf-8'))['images']
    results = []
    for record in images:
        style = record['style_id']
        if style not in ('A', 'B'):
            continue
        for mode in ('auto', 'linework'):
            arguments = [str(ROOT / record['repository_path']), style, mode, record['sha256']]
            worker = ('import sys; from pathlib import Path; sys.path[:0] = sys.argv[1:3]; '
                      'from probe import analyze; analyze(Path(sys.argv[3]), *sys.argv[4:])')
            command = [sys.executable, '-c', worker, str(args.source_root.resolve()),
                       str(Path(__file__).resolve().parent), *arguments]
            try:
                child = subprocess.run(command, capture_output=True, timeout=15, check=True)
                results.append(json.loads(child.stdout))
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
                results.append({'style': style, 'requested_mode': mode, 'error': str(error),
                                'stderr': (error.stderr or b'').decode(errors='replace')})
    args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n',
                           encoding='utf-8', newline='\n')
    return int(any('error' in result for result in results))


if __name__ == '__main__':
    raise SystemExit(main())
