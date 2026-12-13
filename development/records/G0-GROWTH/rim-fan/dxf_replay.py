"""Validate readback of real DXF and reject a genuinely missing label."""

import inspect
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import ezdxf
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree

from fan import HERE, write


def unnumbered_regions(path):
    from natural_stone_studio.cad_outline import load_cad_outline
    from natural_stone_studio.core.topology import polygonize_paving
    from natural_stone_studio.io_dxf import LAYER_FILL, LAYER_LABEL, LAYER_OUTLINE

    drawing = ezdxf.readfile(path)
    plan = drawing.modelspace()
    outline = load_cad_outline(path, layer=LAYER_OUTLINE).geometry
    lines = [LineString([(x,y) for x,y in entity.get_points('xy')]) for entity in plan
             if entity.dxf.layer == LAYER_FILL]
    faces, dangles, cuts, invalid = polygonize_paving(outline, lines)
    polygons = [p for p in faces.geoms if outline.covers(p.representative_point())]
    index = STRtree(polygons)
    numbered = set()
    for entity in plan:
        if entity.dxf.layer == LAYER_LABEL:
            location = Point(entity.dxf.insert.x, entity.dxf.insert.y)
            numbered.update(map(int,index.query(location,predicate='within')))
    return {'regions': len(polygons), 'numbered': len(numbered),
            'unmatched': [{'area_mm2': p.area, 'location_mm': p.representative_point().coords[0]}
                          for i,p in enumerate(polygons) if i not in numbered],
            'dangles_mm': dangles.length, 'cut_length_mm': cuts.length, 'invalid_length_mm': invalid.length}


def run():
    from natural_stone_studio import paving_review
    from natural_stone_studio.core.topology import validate_closed_regions
    from natural_stone_studio.io_dxf import LAYER_LABEL

    cutoff = inspect.signature(validate_closed_regions).parameters['area_tolerance_mm2'].default
    reader = inspect.getsource(paving_review.read_paving_review)
    old = 'regions = [face for face in faces.geoms if boundary.covers(face.representative_point())]'
    if reader.count(old) != 1:
        raise ValueError('Replay expects the verified 0.8.6 readback code')
    replacement = ('regions = [face for face in faces.geoms if face.area > ' + repr(cutoff)
                   + ' and boundary.covers(face.representative_point())]')
    # Exercise the isolated reader with the same area tolerance the topology
    # gate already uses. Keep all seam, area, label, and perimeter checks.
    isolated = dict(vars(paving_review))
    exec(compile(reader.replace(old,replacement), '<isolated DXF area parity test>', 'exec'), isolated)
    parse = isolated['read_paving_review']
    stats = {}
    for style, expected in (('A',13), ('B',18)):
        path = HERE / f'{style}-6m2-diagnostic.dxf'
        before = unnumbered_regions(path)
        assert before['numbered']==expected
        assert all(entry['area_mm2']<=cutoff for entry in before['unmatched'])
        recovered = parse(path)
        assert len(recovered.stones)==len(recovered.numbers)==expected
        stats[style] = {'original_reader_regions': before, 'region_count_after_parity': len(recovered.stones),
                        'unique_labels_after_parity': len(set(recovered.numbers.values()))}
    with TemporaryDirectory() as tmp:
        b = ezdxf.readfile(HERE / 'B-6m2-diagnostic.dxf')
        plan = b.modelspace()
        label = next(entity for entity in plan if entity.dxf.layer == LAYER_LABEL)
        missing = label.dxf.text
        plan.delete_entity(label)
        bad = Path(tmp) / 'missing-real-label.dxf'
        b.saveas(bad)
        example = unnumbered_regions(bad)
        assert any(entry['area_mm2']>cutoff for entry in example['unmatched'])
        try:
            parse(bad)
        except ValueError as exc:
            stats['unlabeled_positive_area_rejected'] = {'label': missing, 'reason': str(exc), 'regions': example}
        else:
            raise AssertionError('An actual unlabeled stone was accepted')
    write(HERE / 'dxf-replay.json', {'topology_area_cutoff_mm2': cutoff, 'results': stats})
    print('2 authentic DXF replays passed, 1 genuinely missing label rejected')


if __name__ == '__main__':
    sys.path.insert(0, sys.argv[1])
    run()
