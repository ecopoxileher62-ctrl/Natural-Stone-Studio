"""Regression: original archived A/B shared seams are NOT construction-ready CAD.

No generation or attempts to improve visual baselines. Historical source archive
must be reconstructed first from Git binary parts using rebuild_original_archive.
"""
import io
import os
import zipfile
from pathlib import Path

import ezdxf
import numpy as np
import pytest

from dxf_output_gate import inspect_dxf


@pytest.mark.parametrize('style,face_count,seam_count', [('A', 120, 351), ('B', 103, 294)])
def test_original_frozen_geometry_rejected_before_export(tmp_path, style, face_count, seam_count):
    archive_env = os.environ.get('NSS_ORIGINAL_ARCHIVE')
    assert archive_env, 'NSS_ORIGINAL_ARCHIVE must point to verified reconstructed original ZIP'
    archive = Path(archive_env)
    assert archive.is_file()
    with zipfile.ZipFile(archive) as z:
        with np.load(io.BytesIO(z.read(f'frozen/{style}-seams.npz')), allow_pickle=False) as arr:
            seams = [arr[key] for key in arr.files]
    assert len(seams) == seam_count
    d = ezdxf.new('R2010');d.units=4
    for name, color in (('0A-景观主线',4), ('OF-填充',251),('0F-铺装编号',7)):
        d.layers.new(name,dxfattribs={'color':color})
    m=d.modelspace()
    m.add_lwpolyline([(0,0),(12000,0),(12000,10000),(0,10000)], close=True,
                     dxfattribs={'layer':'0A-景观主线'})
    for seam in seams:
        m.add_lwpolyline(seam.tolist(),close=False,dxfattribs={'layer':'OF-填充'})
    candidate=tmp_path/f'{style}-derived.dxf';d.saveas(candidate)
    result=inspect_dxf(candidate,expected_faces=face_count)
    assert result['preflight_passed'] is False
    assert result['seam_entities'] == seam_count
    assert result['enclosed_faces'] != face_count
    assert result['stock_fit_fail'] > 0
    assert 'NUMBERING_MISSING_OR_INCOMPLETE' in result['problems']
    assert 'FACE_COUNT_DIFFERS_FROM_SOURCE_GEOMETRY' in result['problems']
    assert result['full_construction_approved'] is False