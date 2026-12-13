"""Exercise recovered style binding with the real current A/B analysis profiles."""

from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile


def rejects(resolver, preset, *, approve):
    try:
        resolver(preset, approve_custom_reference=approve)
    except ValueError as exc:
        return str(exc)
    raise AssertionError('Binding unexpectedly succeeded')


def check(source_root):
    sys.path.insert(0, str(source_root.resolve()))
    from natural_stone_studio.core.style_preset import (
        GlobalGraphConfig, PavingStylePreset, builtin_style_id_for_image, load_builtin_style,
        load_saved_style, resolve_generation_preset, save_style,
    )

    root = Path(__file__).resolve().parents[4]
    lock = json.loads((root / 'governance/BASELINE-IDENTITIES.json').read_text(encoding='utf-8'))
    learned = json.loads((Path(__file__).resolve().parents[1] / 'result.json').read_text(encoding='utf-8'))
    profiles = {row['profile']['style_id']: row['profile'] for row in learned if row['requested_mode'] == 'auto'}
    results = {}
    for record in lock['images']:
        style = record['style_id']
        if style not in ('A', 'B'):
            continue
        path = root / record['repository_path']
        image = path.read_bytes()
        profile = profiles[style]
        if sha256(image).hexdigest() != record['sha256'] or profile['source_sha256'] != record['sha256']:
            raise ValueError('Original and profile must match the same repository lock')
        assert builtin_style_id_for_image(image) is None
        preset = PavingStylePreset(style, path.name, image, profile, GlobalGraphConfig())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'unapproved.nspstyle'
            save_style(path, preset)
            saved = load_saved_style(path)
            assert saved == preset
            pending = rejects(resolve_generation_preset, saved, approve=False)
            assert '审批' in pending
            resolved = resolve_generation_preset(saved, approve_custom_reference=True)
            assert resolved.image == image and resolved.profile['source_sha256'] == record['sha256']
            assert resolved.profile['review_approved'] is True and resolved.profile['manual_review_required'] is False
            assert load_saved_style(path).profile == profile
        assert profile['review_approved'] is False and profile['manual_review_required'] is True

        other = 'B' if style == 'A' else 'A'
        mismatch = rejects(resolve_generation_preset, replace(preset, profile=profiles[other]), approve=True)
        assert 'SHA-256' in mismatch
        legacy_id = 'STYLE_DENSE' if style == 'A' else 'STYLE_LARGE'
        legacy = load_builtin_style(legacy_id)
        assert sha256(legacy.image).hexdigest() == record['supersedes_sha256']
        renamed = replace(legacy, name='custom label', image_name='custom.webp', profile={})
        assert resolve_generation_preset(renamed) == legacy
        results[style] = {
            'current_sha256': record['sha256'], 'saved_reference_without_approval': pending,
            'explicit_approval_preserves_reference_identity': True,
            'explicit_approval_leaves_saved_review_flags_intact': True,
            'mismatched_profile_with_approval': mismatch, 'legacy_builtin_identity': legacy_id,
        }
    return results


if __name__ == '__main__':
    result = check(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n',
                                encoding='utf-8', newline='\n')
    print(f'{len(result) * 4} binding cases passed')
