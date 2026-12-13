"""Re-node only the B diagnostic export on the DXF auditor's six-decimal grid."""

from hashlib import sha256
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

import ezdxf
from shapely import union_all
from shapely.ops import polygonize_full
from shapely.strtree import STRtree

from dxf_replay import unnumbered_regions
from fan import HERE, read_geometry, write


def run():
    from natural_stone_studio.core.topology import build_shared_seam_topology
    from natural_stone_studio.io_dxf import LAYER_LABEL, audit_paving_dxf, export_paving_dxf
    from natural_stone_studio.paving_review import read_paving_review

    original_file = HERE / 'B-calibrated-geometry.json'
    original_hash, boundary, original = read_geometry(original_file)
    topology = build_shared_seam_topology(boundary, original)
    internal = [seam.geometry for seam in topology.seams.values() if not seam.is_boundary]
    quantum = 1e-6
    noded = union_all([boundary.boundary, *internal], grid_size=quantum)
    faces,dangles,cuts,invalid = polygonize_full(noded)
    polygons = [p for p in faces.geoms if boundary.covers(p.representative_point())]
    result = {'precision_mm': quantum, 'original_geometry_sha256': original_hash,
              'diagnostic_regions': len(polygons), 'original_stones': len(original),
              'dangles_mm': dangles.length, 'cuts_mm': cuts.length, 'invalid_mm': invalid.length}
    try:
        if len(polygons) != len(original) or any(part.length > 1e-5 for part in (dangles,cuts,invalid)):
            raise ValueError('Grid noding did not reconstruct the complete domain')
        index = STRtree(polygons)
        export = {}
        matches = set()
        for key,p in original.items():
            hits = index.query(p.representative_point(), predicate='within')
            if len(hits)!=1 or int(hits[0]) in matches:
                raise ValueError(f'Grid noding lost a unique face for {key}')
            matches.add(int(hits[0]))
            export[key] = polygons[int(hits[0])]
        result['max_area_delta_mm2'] = max(p.symmetric_difference(original[key]).area for key,p in export.items())
        if result['max_area_delta_mm2'] > .01:
            raise ValueError('Grid noding changed a real stone region beyond the existing tolerance')
        path = HERE / 'B-6m2-grid-diagnostic.dxf'
        rebuilt = build_shared_seam_topology(boundary, export)
        export_paving_dxf(boundary, export, path, topology=rebuilt)
        result['artifact'] = {'path': path.name, 'bytes': path.stat().st_size,
                              'sha256': sha256(path.read_bytes()).hexdigest()}
        result['dxf_audit'] = audit_paving_dxf(path)
        result['dxf_regions'] = unnumbered_regions(path)
        roundtrip = read_paving_review(path)
        assert len(roundtrip.stones)==len(roundtrip.numbers)==len(original)
        result['dxf_readback_passed'] = True
        with TemporaryDirectory() as tmp:
            bad = Path(tmp) / 'no-real-label.dxf'
            drawing = ezdxf.readfile(path)
            plan = drawing.modelspace()
            e = next(entity for entity in plan if entity.dxf.layer==LAYER_LABEL)
            result['removed_real_label'] = e.dxf.text
            plan.delete_entity(e)
            drawing.saveas(bad)
            try:
                read_paving_review(bad)
            except ValueError as exc:
                result['unlabeled_real_face_rejected'] = str(exc)
            else:
                raise AssertionError('Reader accepted a genuine missing label')
    except ValueError as exc:
        result.update(dxf_readback_passed=False,error=str(exc))
    assert read_geometry(original_file)[0] == original_hash
    write(HERE / 'dxf-precision.json',result)
    print('B six-decimal CAD export readback:',result['dxf_readback_passed'])


if __name__ == '__main__':
    sys.path.insert(0,sys.argv[1])
    run()
