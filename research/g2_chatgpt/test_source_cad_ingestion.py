from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
import uuid

import ezdxf

from fabrication_binding import make_request_envelope
from native_boundary_runtime import _candidate_tolerance_policy, handle_transport_request
from source_cad_ingestion import (
    SourceCadIngestionError,
    build_source_boundary_payload,
    verify_source_boundary_payload,
)
from vendor_asset_resolver import NSSAssetResolver


def _dxf_bytes(build):
    doc = ezdxf.new("R2018")
    doc.header["$INSUNITS"] = 4
    msp = doc.modelspace()
    build(msp)
    from io import StringIO
    stream = StringIO()
    doc.write(stream)
    return stream.getvalue().encode("utf-8")


def _rectangle(msp):
    msp.add_line((0, 0), (100, 0))
    msp.add_line((100, 0), (100, 60))
    msp.add_line((100, 60), (0, 60))
    msp.add_line((0, 60), (0, 0))


def _resolver_for(root: Path, source_bytes: bytes):
    (root / "cad").mkdir(parents=True, exist_ok=True)
    (root / "cad" / "source.dxf").write_bytes(source_bytes)
    manifest = {
        "schema_version": "1.0",
        "assets": [{
            "uri": "nss-asset://g2-16/source.dxf",
            "relative_path": "cad/source.dxf",
            "sha256": sha256(source_bytes).hexdigest(),
            "media_type": "application/dxf",
            "asset_kind": "source_cad",
        }],
    }
    raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
    (root / "asset-manifest.json").write_bytes(raw)
    return NSSAssetResolver(root, expected_manifest_sha256=sha256(raw).hexdigest())


class GenericSourceCadIngestionTests(unittest.TestCase):
    def _build(self, source_bytes, **kwargs):
        return build_source_boundary_payload(
            source_bytes,
            project_id=str(uuid.uuid4()),
            boundary_revision=1,
            tolerance_policy=_candidate_tolerance_policy(),
            **kwargs,
        )

    def test_builds_and_reopens_closed_line_boundary(self):
        source = _dxf_bytes(_rectangle)
        payload = self._build(source)
        self.assertEqual(payload["source_units"], "mm")
        self.assertEqual(len(payload["regions"]), 1)
        self.assertEqual(len(payload["regions"][0]["outer_ring"]), 4)
        self.assertEqual(len(payload["regions"][0]["holes"]), 0)
        evidence = verify_source_boundary_payload(source, payload)
        self.assertEqual(evidence["source_native_re_evaluation"], "PASS")
        self.assertEqual(evidence["source_span_coverage"], "PASS")
        self.assertEqual(evidence["source_mapping_count"], 4)

    def test_builds_lwpolyline_bulge_and_maps_native_arc_parts(self):
        def build(msp):
            msp.add_lwpolyline(
                [(0, 0, 0.5), (100, 0, 0), (100, 60, 0), (0, 60, 0)],
                format="xyb",
                close=True,
            )
        source = _dxf_bytes(build)
        payload = self._build(source)
        kinds = {span["curve_kind"] for span in payload["source_spans"]}
        self.assertIn("ARC", kinds)
        self.assertIn("LINE", kinds)
        evidence = verify_source_boundary_payload(source, payload)
        self.assertEqual(evidence["source_span_coverage"], "PASS")

    def test_builds_one_outer_ring_with_circle_hole(self):
        def build(msp):
            _rectangle(msp)
            msp.add_circle((50, 30), 10)
        source = _dxf_bytes(build)
        payload = self._build(source)
        self.assertEqual(len(payload["regions"][0]["holes"]), 1)
        evidence = verify_source_boundary_payload(source, payload)
        self.assertGreater(evidence["source_mapping_count"], 4)

    def test_builds_closed_ellipse_boundary(self):
        source = _dxf_bytes(lambda msp: msp.add_ellipse(center=(50, 30), major_axis=(30, 0), ratio=0.5))
        payload = self._build(source)
        self.assertIn("ELLIPSE", {span["curve_kind"] for span in payload["source_spans"]})
        evidence = verify_source_boundary_payload(source, payload)
        self.assertEqual(evidence["source_span_coverage"], "PASS")

    def test_builds_closed_spline_boundary(self):
        def build(msp):
            msp.add_spline(
                fit_points=[(0, 0), (100, 0), (100, 60), (0, 60), (0, 0)],
                dxfattribs={"flags": 1},
            )
        source = _dxf_bytes(build)
        payload = self._build(source)
        self.assertIn("SPLINE", {span["curve_kind"] for span in payload["source_spans"]})
        evidence = verify_source_boundary_payload(source, payload)
        self.assertEqual(evidence["source_span_coverage"], "PASS")

    def test_self_intersecting_contour_fails_closed(self):
        def build(msp):
            msp.add_line((0, 0), (100, 60))
            msp.add_line((100, 60), (0, 60))
            msp.add_line((0, 60), (100, 0))
            msp.add_line((100, 0), (0, 0))
        source = _dxf_bytes(build)
        with self.assertRaises(SourceCadIngestionError):
            self._build(source)

    def test_converts_inches_to_project_millimetres(self):
        doc = ezdxf.new("R2018")
        doc.header["$INSUNITS"] = 1
        _rectangle(doc.modelspace())
        from io import StringIO
        stream = StringIO()
        doc.write(stream)
        payload = self._build(stream.getvalue().encode("utf-8"))
        self.assertEqual(payload["source_units"], "inch")
        matrix = payload["source_to_project_transform"]["matrix_3x3"]
        self.assertEqual(matrix[0][0], 25.4)
        self.assertEqual(matrix[1][1], 25.4)

    def test_unitless_dxf_requires_explicit_scale(self):
        doc = ezdxf.new("R2018")
        doc.header["$INSUNITS"] = 0
        _rectangle(doc.modelspace())
        from io import StringIO
        stream = StringIO()
        doc.write(stream)
        source = stream.getvalue().encode("utf-8")
        with self.assertRaises(SourceCadIngestionError) as caught:
            self._build(source)
        self.assertEqual(caught.exception.code, "SOURCE_UNITS_REQUIRED")
        payload = self._build(source, source_units="unitless", unit_scale_to_mm=1.0)
        self.assertEqual(payload["source_units"], "unitless")

    def test_open_contour_fails_closed(self):
        def build(msp):
            msp.add_line((0, 0), (100, 0))
            msp.add_line((100, 0), (100, 60))
            msp.add_line((100, 60), (0, 60))
        source = _dxf_bytes(build)
        with self.assertRaises(SourceCadIngestionError) as caught:
            self._build(source)
        self.assertEqual(caught.exception.code, "SOURCE_TOPOLOGY_INVALID")

    def test_unsupported_entity_fails_closed(self):
        def build(msp):
            _rectangle(msp)
            msp.add_text("NOT A BOUNDARY")
        source = _dxf_bytes(build)
        with self.assertRaises(SourceCadIngestionError) as caught:
            self._build(source)
        self.assertEqual(caught.exception.code, "UNSUPPORTED_SOURCE_ENTITY")

    def test_explicit_entity_selection_ignores_non_boundary_annotation(self):
        def build(msp):
            _rectangle(msp)
            msp.add_text("ANNOTATION", dxfattribs={"insert": (5, 5)})
        source = _dxf_bytes(build)
        doc = ezdxf.read(__import__("io").StringIO(source.decode("utf-8")))
        handles = [entity.dxf.handle for entity in doc.modelspace() if entity.dxftype() == "LINE"]
        payload = self._build(source, entity_handles=handles)
        self.assertEqual(len(payload["source_entities"]), 4)

    def test_worker_reopens_managed_source_and_validates_native_mappings(self):
        source = _dxf_bytes(_rectangle)
        payload = self._build(source)
        with tempfile.TemporaryDirectory(prefix="nss-g2-16-store-") as temporary:
            resolver = _resolver_for(Path(temporary), source)
            request = make_request_envelope(
                "validate_boundary",
                payload,
                str(uuid.uuid4()),
            )
            messages = handle_transport_request(request, asset_resolver=resolver)
        terminal = messages[-1]
        self.assertEqual(terminal["status"], "completed")
        result = terminal["result"]["payload"]
        self.assertEqual(result["overall_validity"], "needs_review")
        self.assertTrue(any(issue["code"] == "NATIVE_SOURCE_REOPENED_AND_REVERIFIED" for issue in result["issues"]))

    def test_worker_fails_closed_when_managed_source_bytes_change(self):
        source = _dxf_bytes(_rectangle)
        payload = self._build(source)
        with tempfile.TemporaryDirectory(prefix="nss-g2-16-store-") as temporary:
            root = Path(temporary)
            resolver = _resolver_for(root, source)
            (root / "cad" / "source.dxf").write_bytes(source + b"\n0\nEOF\n")
            request = make_request_envelope("validate_boundary", payload, str(uuid.uuid4()))
            messages = handle_transport_request(request, asset_resolver=resolver)
        terminal = messages[-1]
        self.assertEqual(terminal["status"], "failed")
        self.assertEqual(terminal["error"]["code"], "ASSET_HASH_MISMATCH")

    def test_worker_refuses_generic_source_without_managed_resolver(self):
        source = _dxf_bytes(_rectangle)
        payload = self._build(source)
        request = make_request_envelope("validate_boundary", payload, str(uuid.uuid4()))
        messages = handle_transport_request(request)
        terminal = messages[-1]
        self.assertEqual(terminal["status"], "failed")
        self.assertEqual(terminal["error"]["code"], "SOURCE_ASSET_RESOLVER_REQUIRED")

    def test_verifier_rejects_transform_scale_inconsistent_with_source_units(self):
        source = _dxf_bytes(_rectangle)
        payload = self._build(source)
        altered = deepcopy(payload)
        altered["source_to_project_transform"]["matrix_3x3"][0][0] = 25.4
        altered["source_to_project_transform"]["matrix_3x3"][1][1] = 25.4
        with self.assertRaises(SourceCadIngestionError) as caught:
            verify_source_boundary_payload(source, altered)
        self.assertEqual(caught.exception.code, "SOURCE_TRANSFORM_UNIT_MISMATCH")

    def test_verifier_rejects_tampered_ring_endpoint(self):
        source = _dxf_bytes(_rectangle)
        payload = self._build(source)
        altered = deepcopy(payload)
        altered["regions"][0]["outer_ring"][0][0] += 1.0
        with self.assertRaises(SourceCadIngestionError) as caught:
            verify_source_boundary_payload(source, altered)
        self.assertEqual(caught.exception.code, "SOURCE_MAPPING_ENDPOINT_MISMATCH")


if __name__ == "__main__":
    unittest.main()
