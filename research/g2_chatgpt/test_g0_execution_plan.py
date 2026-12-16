from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
import uuid

from fabrication_binding import make_request_envelope
from native_boundary_runtime import build_native_generation_request
from vendor_asset_resolver import NSSAssetResolver
from g0_execution_plan import (
    G0ExecutionPlanError, plan_g0_execution, _read_json, G0_FIVE,
    read_source_asset_bytes, resolve_source_asset,
)


class G2FrozenG0ExecutionPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.boundary_request, cls.envelope, cls.evidence = build_native_generation_request("arc")
        cls.plan = plan_g0_execution(cls.envelope)

    def _rebuild(self, payload):
        return make_request_envelope("generate", payload, self.envelope["request_id"])

    def _build_managed_source_resolver(self, root, source_bytes, *, asset_kind="source_cad", duplicate=False):
        (root / "cad").mkdir(parents=True, exist_ok=True)
        (root / "cad" / "arc.dxf").write_bytes(source_bytes)
        uri = "nss-asset://project-source/arc.dxf"
        entries = [{
            "uri": uri,
            "relative_path": "cad/arc.dxf",
            "sha256": sha256(source_bytes).hexdigest(),
            "media_type": "application/dxf",
            "asset_kind": asset_kind,
        }]
        if duplicate:
            (root / "cad" / "arc-copy.dxf").write_bytes(source_bytes)
            entries.append({
                "uri": "nss-asset://project-source/arc-copy.dxf",
                "relative_path": "cad/arc-copy.dxf",
                "sha256": sha256(source_bytes).hexdigest(),
                "media_type": "application/dxf",
                "asset_kind": asset_kind,
            })
        raw = json.dumps(
            {"schema_version": "1.0", "assets": entries},
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        (root / "asset-manifest.json").write_bytes(raw)
        return NSSAssetResolver(root, expected_manifest_sha256=sha256(raw).hexdigest())

    def test_managed_source_cad_resolves_by_exact_sha_into_g0_preflight(self):
        _, original_bytes = read_source_asset_bytes(self.evidence["source_sha256"])
        with tempfile.TemporaryDirectory(prefix="nss-g0-managed-source-") as temporary:
            resolver = self._build_managed_source_resolver(Path(temporary), original_bytes)
            reference = resolve_source_asset(self.evidence["source_sha256"], asset_resolver=resolver)
            resolved_reference, resolved_bytes = read_source_asset_bytes(
                self.evidence["source_sha256"],
                asset_resolver=resolver,
            )
            plan = plan_g0_execution(self.envelope, source_asset_resolver=resolver)
        self.assertEqual(reference["asset_store"], "NSS_MANAGED_ASSET_STORE")
        self.assertEqual(reference["asset_kind"], "source_cad")
        self.assertEqual(reference["source_sha256"], self.evidence["source_sha256"])
        self.assertEqual(reference["asset_uri"], "nss-asset://project-source/arc.dxf")
        self.assertEqual(resolved_reference, reference)
        self.assertEqual(resolved_bytes, original_bytes)
        self.assertEqual(plan["source_asset"], reference)
        self.assertFalse(plan["generator_invoked"])
        self.assertFalse(plan["production_ready"])

    def test_managed_source_cad_does_not_fall_back_to_frozen_fixture_archive(self):
        with tempfile.TemporaryDirectory(prefix="nss-g0-managed-source-") as temporary:
            root = Path(temporary)
            root.mkdir(exist_ok=True)
            raw = json.dumps({"schema_version": "1.0", "assets": []}, sort_keys=True, separators=(",", ":")).encode("utf-8")
            (root / "asset-manifest.json").write_bytes(raw)
            resolver = NSSAssetResolver(root, expected_manifest_sha256=sha256(raw).hexdigest())
            with self.assertRaises(G0ExecutionPlanError) as caught:
                resolve_source_asset(self.evidence["source_sha256"], asset_resolver=resolver)
        self.assertEqual(caught.exception.code, "SOURCE_ASSET_NOT_FOUND")

    def test_managed_source_cad_requires_source_cad_asset_kind(self):
        _, original_bytes = read_source_asset_bytes(self.evidence["source_sha256"])
        with tempfile.TemporaryDirectory(prefix="nss-g0-managed-source-") as temporary:
            resolver = self._build_managed_source_resolver(
                Path(temporary), original_bytes, asset_kind="supplier_stock_specification"
            )
            with self.assertRaises(G0ExecutionPlanError) as caught:
                resolve_source_asset(self.evidence["source_sha256"], asset_resolver=resolver)
        self.assertEqual(caught.exception.code, "SOURCE_ASSET_NOT_FOUND")

    def test_managed_source_cad_ambiguous_sha_is_rejected(self):
        _, original_bytes = read_source_asset_bytes(self.evidence["source_sha256"])
        with tempfile.TemporaryDirectory(prefix="nss-g0-managed-source-") as temporary:
            resolver = self._build_managed_source_resolver(
                Path(temporary), original_bytes, duplicate=True
            )
            with self.assertRaises(G0ExecutionPlanError) as caught:
                resolve_source_asset(self.evidence["source_sha256"], asset_resolver=resolver)
        self.assertEqual(caught.exception.code, "SOURCE_ASSET_AMBIGUOUS")

    def test_original_native_cad_sha_and_style_profile_resolve(self):
        self.assertEqual(self.plan["source_asset"]["source_sha256"], self.evidence["source_sha256"])
        self.assertIn(self.plan["source_asset"]["archive"], ("samples.zip", "curves.zip", "initial.zip"))
        self.assertTrue(self.plan["source_asset"]["member"].endswith(".dxf"))
        self.assertEqual(self.plan["style_profile"]["style_key"], "A")
        self.assertEqual(
            self.plan["style_profile"]["source_image_sha256"],
            self.envelope["payload"]["style"]["source_image_sha256"],
        )

    def test_piece_count_is_deterministic_from_frozen_style_density(self):
        profile = self.plan["style_profile"]
        expected = max(
            1,
            int(
                (self.plan["boundary_area_mm2"] * profile["baseline_piece_count"]
                 / profile["baseline_area_mm2"]) + 0.5
            ),
        )
        self.assertEqual(self.plan["piece_count"], expected)
        self.assertEqual(self.plan["piece_count_policy"], "G0_STYLE_BASELINE_AREA_DENSITY_V1")
        self.assertGreater(self.plan["piece_count"], 0)

    def test_diagnostic_net_is_explicit_historical_fixture_not_vendor_stock(self):
        self.assertEqual(self.plan["net_stock_mm"], [1170.0, 570.0])
        self.assertEqual(self.plan["net_stock_source"], "G0_LOCKED_HISTORICAL_DIAGNOSTIC_NET")
        self.assertFalse(self.plan["production_ready"])
        self.assertIn("G0_HISTORICAL_NET_FIXTURE_USED", self.plan["blockers"])
        self.assertIn("SUPPLIER_DOCUMENT_NOT_VERIFIED", self.plan["blockers"])
        self.assertFalse(self.plan["generator_invoked"])

    def test_all_frozen_A_to_E_profiles_map_from_source_image_sha(self):
        profiles = _read_json(G0_FIVE / "profiles.json")
        for style_key in "ABCDE":
            with self.subTest(style=style_key):
                payload = deepcopy(self.envelope["payload"])
                image_sha = profiles[style_key]["sha256"]
                payload["style"]["source_image_sha256"] = image_sha
                payload["style"]["profile_id"] = str(
                    uuid.uuid5(uuid.UUID("e81a43ce-9021-4f10-b96b-820e0ecfbf19"), f"g0-style-profile:{image_sha.lower()}")
                )
                plan = plan_g0_execution(self._rebuild(payload))
                self.assertEqual(plan["style_profile"]["style_key"], style_key)

    def test_request_digest_tampering_is_rejected(self):
        tampered = deepcopy(self.envelope)
        tampered["payload"]["parameters"]["seed"] += 1
        with self.assertRaises(G0ExecutionPlanError) as caught:
            plan_g0_execution(tampered)
        self.assertEqual(caught.exception.code, "REQUEST_DIGEST_MISMATCH")

    def test_unknown_original_source_asset_sha_fails_closed(self):
        payload = deepcopy(self.envelope["payload"])
        payload["boundary"]["source_asset_sha256"] = "f" * 64
        with self.assertRaises(G0ExecutionPlanError) as caught:
            plan_g0_execution(self._rebuild(payload))
        self.assertEqual(caught.exception.code, "SOURCE_ASSET_NOT_FOUND")

    def test_style_profile_uuid_must_match_original_image_sha(self):
        payload = deepcopy(self.envelope["payload"])
        payload["style"]["profile_id"] = str(uuid.uuid4())
        with self.assertRaises(G0ExecutionPlanError) as caught:
            plan_g0_execution(self._rebuild(payload))
        self.assertEqual(caught.exception.code, "STYLE_PROFILE_ID_MISMATCH")

    def test_production_mode_rejects_fixture_only_tolerance_policy(self):
        payload = deepcopy(self.envelope["payload"])
        payload["parameters"]["diagnostic_only"] = False
        with self.assertRaises(G0ExecutionPlanError) as caught:
            plan_g0_execution(self._rebuild(payload))
        self.assertEqual(caught.exception.code, "SCHEMA_INVALID")

    def test_production_mode_does_not_promote_without_registered_policy(self):
        payload = deepcopy(self.envelope["payload"])
        payload["parameters"]["diagnostic_only"] = False
        payload["tolerance_policy"]["status"] = "approved"
        payload["tolerance_policy"]["policy_id"] = "test-only-unregistered"
        payload["tolerance_policy"]["policy_version"] = "0.0.0-test"
        with self.assertRaises(G0ExecutionPlanError) as caught:
            plan_g0_execution(self._rebuild(payload))
        self.assertEqual(caught.exception.code, "TOLERANCE_POLICY_NOT_REGISTERED")

    def test_untrusted_piece_count_override_is_not_part_of_frozen_g1_request_schema(self):
        payload = deepcopy(self.envelope["payload"])
        payload["parameters"]["target_piece_count"] = 1
        with self.assertRaises(G0ExecutionPlanError) as caught:
            plan_g0_execution(self._rebuild(payload))
        self.assertEqual(caught.exception.code, "SCHEMA_INVALID")


if __name__ == "__main__":
    unittest.main(verbosity=2)
