"""Create an isolated recovered candidate with the scoped CLI inspection fix."""
import argparse
from pathlib import Path
from verify_recovery import verify


def prepare(destination):
    root = Path(__file__).resolve().parents[1]
    verify(root, destination)
    candidate = destination / 'NaturalStoneStudio-0.8.6-dev'
    path = candidate / 'natural_stone_studio/__main__.py'
    source = path.read_text()
    old = 'def _inspect_candidate(stones, topology, result, *, require_grade_mix=True):'
    assert source.count(old) == 1
    source = source.replace(old, 'def _inspect_candidate(stones, topology, result, *, style_id, require_grade_mix=True):')
    for arguments in ('stones, topology, result', 'shaped.stones, topology, result'):
        old = f'_inspect_candidate({arguments}, require_grade_mix=False)'
        assert source.count(old) == 1
        source = source.replace(old, f'_inspect_candidate({arguments}, style_id=style_id, require_grade_mix=False)')
    path.write_text(source)
    return candidate


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    print(prepare(parser.parse_args().destination))
