from __future__ import annotations

from hashlib import sha256
import io
import json
from pathlib import Path
import stat
import tempfile
import unittest
import warnings
import zipfile

from PIL import Image

from nssproj_asset_bundle import (
    EXPECTED_DIRECTORY_MEMBERS,
    NSSProjectAssetBundle,
    NSSProjectAssetBundleError,
)


ROOT = Path(__file__).resolve().parents[2]
CAD_BYTES = b"0\nSECTION\n2\nHEADER\n0\nENDSEC\n0\nEOF\n"
CREATED = "2026-12-17T00:00:00+00:00"


class NSSProjectAssetBundleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="nssproj-bundle-test-")
        self.root = Path(self.temp.name)
        self.style_a_bytes = (ROOT / "references/originals/A/REF-A-original.webp").read_bytes()

    def tearDown(self):
        self.temp.cleanup()

    def _make_package(
        self,
        *,
        style_bytes: bytes | None = None,
        include_pdf: bool = False,
        cad_bytes: bytes = CAD_BYTES,
        cad_package_path: str = "source/cad/boundary.dxf",
        cad_kind: str = "cad",
        tamper_asset_bytes: bool = False,
        manifest_mutator=None,
        project_mutator=None,
        duplicate_manifest: bool = False,
        symlink_cad: bool = False,
        extra_source_member: bool = False,
        normalized_directory_collision: bool = False,
    ) -> tuple[Path, dict]:
        style_bytes = self.style_a_bytes if style_bytes is None else style_bytes
        if style_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
            style_media_type = "image/png"
        elif len(style_bytes) >= 12 and style_bytes[:4] == b"RIFF" and style_bytes[8:12] == b"WEBP":
            style_media_type = "image/webp"
        else:
            style_media_type = "application/octet-stream"
        raw_by_id = {
            "SRC-CAD-001": cad_bytes,
            "SRC-STYLE-001": style_bytes,
        }
        assets = {
            "SRC-CAD-001": {
                "asset_id": "SRC-CAD-001",
                "kind": cad_kind,
                "name": "boundary.dxf",
                "sha256": sha256(cad_bytes).hexdigest(),
                "byte_size": len(cad_bytes),
                "package_path": cad_package_path,
                "media_type": "application/dxf",
                "provenance": "user-imported",
                "immutable": True,
            },
            "SRC-STYLE-001": {
                "asset_id": "SRC-STYLE-001",
                "kind": "reference",
                "name": "style-reference.webp",
                "sha256": sha256(style_bytes).hexdigest(),
                "byte_size": len(style_bytes),
                "package_path": "source/references/style-reference.webp",
                "media_type": style_media_type,
                "provenance": "user-imported",
                "immutable": True,
            },
        }
        if include_pdf:
            pdf_bytes = b"%PDF-1.4\n% supplier document test fixture\n%%EOF\n"
            raw_by_id["SRC-PDF-001"] = pdf_bytes
            assets["SRC-PDF-001"] = {
                "asset_id": "SRC-PDF-001",
                "kind": "reference",
                "name": "unclassified-reference.pdf",
                "sha256": sha256(pdf_bytes).hexdigest(),
                "byte_size": len(pdf_bytes),
                "package_path": "source/references/unclassified-reference.pdf",
                "media_type": "application/pdf",
                "provenance": "user-imported",
                "immutable": True,
            }

        style_sha = assets["SRC-STYLE-001"]["sha256"]
        project = {
            "project_id": "PRJ-G2-BRIDGE-TEST",
            "name": "G2 package bridge test",
            "schema_version": "1.0",
            "revision": 1,
            "units": "mm",
            "created_at": CREATED,
            "updated_at": CREATED,
            "app_version": "0.8.6-dev",
            "regions": [
                {
                    "region_id": "REG-001",
                    "name": "test region",
                    "boundary_id": "BND-001",
                    "style_entry_id": "STYLE-001",
                    "stock_ids": ["STK-001"],
                    "parameters": {},
                    "status": "NOT VERIFIED",
                }
            ],
            "boundaries": {
                "BND-001": {
                    "boundary_id": "BND-001",
                    "name": "test boundary",
                    "source_asset_id": "SRC-CAD-001",
                    "source_units": "mm",
                    "transform": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
                    "rings": [{"role": "outer", "points": [[0, 0], [100, 0], [100, 100], [0, 100]]}],
                    "area_mm2": 10000,
                    "source_mapping": "NOT VERIFIED",
                    "validation_state": "NOT VERIFIED",
                }
            },
            "style_entries": [
                {
                    "entry_id": "STYLE-001",
                    "name": "Imported style A",
                    "origin": "builtin-abcde",
                    "source_asset_id": "SRC-STYLE-001",
                    "source_sha256": style_sha,
                    "profile_id": "PROFILE-APP-RANDOM",
                    "profile_version": "unlearned-v0",
                    "summary": {},
                    "status": "NOT VERIFIED",
                    "created_at": CREATED,
                }
            ],
            "stock_specs": [
                {
                    "spec_id": "STK-001",
                    "vendor": "Example Supplier",
                    "code": "BLOCK-001",
                    "raw_l_mm": 1200,
                    "raw_w_mm": 600,
                    "raw_h_mm": 80,
                    "usable_l_mm": 1180,
                    "usable_w_mm": 580,
                    "usable_h_mm": 75,
                    "finished_thickness_mm": 30,
                    "kerf_mm": 4,
                    "allowance_mm": 10,
                    "quantity": 10,
                    "cutting_direction": "length-width",
                    "allow_rotation": True,
                    "allow_mirror": False,
                    "notes": "metadata only; no supplier document attached",
                }
            ],
            "source_assets": assets,
            "journal": [],
        }
        manifest = {
            "schema_version": "1.0",
            "project_id": project["project_id"],
            "name": project["name"],
            "revision": project["revision"],
            "units": project["units"],
            "created_at": project["created_at"],
            "updated_at": project["updated_at"],
            "app_version": project["app_version"],
            "assets": [
                {
                    "asset_id": asset["asset_id"],
                    "kind": asset["kind"],
                    "package_path": asset["package_path"],
                    "sha256": asset["sha256"],
                    "byte_size": asset["byte_size"],
                }
                for asset in assets.values()
            ],
            "qa_states": {"design": "NOT VERIFIED", "fabrication": "NOT VERIFIED", "delivery": "NOT VERIFIED"},
            "engine_port": {"adapter": "MOCK-APP-01-NONPRODUCTION", "verification": "NOT VERIFIED"},
            "directory_contract": [
                "manifest.json", "project.json", "history/journal.jsonl",
                "source/cad/", "source/references/", "config/styles/",
                "config/regions/", "model/", "runs/", "qa/", "delivery/", "autosave/",
            ],
        }
        if manifest_mutator:
            manifest_mutator(manifest)
        if project_mutator:
            project_mutator(project)

        path = self.root / "fixture.nssproj"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                for folder in sorted(EXPECTED_DIRECTORY_MEMBERS):
                    archive.writestr(folder + "/", b"")
                archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
                archive.writestr("project.json", json.dumps(project, ensure_ascii=False, indent=2).encode("utf-8"))
                archive.writestr("history/journal.jsonl", b"")
                for asset_id, asset in assets.items():
                    raw = raw_by_id[asset_id]
                    if tamper_asset_bytes and asset_id == "SRC-CAD-001":
                        raw = b"X" * len(CAD_BYTES)
                    if symlink_cad and asset_id == "SRC-CAD-001":
                        info = zipfile.ZipInfo(asset["package_path"])
                        info.create_system = 3
                        info.external_attr = (stat.S_IFLNK | 0o777) << 16
                        archive.writestr(info, b"outside-target")
                    else:
                        archive.writestr(asset["package_path"], raw)
                if extra_source_member:
                    archive.writestr("source/cad/unlisted.dxf", b"unlisted")
                if normalized_directory_collision:
                    archive.writestr("source/cad", b"not-a-directory")
                if duplicate_manifest:
                    archive.writestr("manifest.json", b"{}")
        return path, {"assets": assets, "raw_by_id": raw_by_id, "manifest": manifest, "project": project}

    def test_valid_package_builds_pinned_asset_root_and_resolves_exact_cad_bytes(self):
        path, meta = self._make_package(include_pdf=True)
        with NSSProjectAssetBundle(path) as bundle:
            self.assertEqual(bundle.verification_summary()["project_package_integrity"], "PASS")
            self.assertEqual(bundle.verification_summary()["production_generation"], "BLOCKED")
            self.assertTrue(bundle.g1_project_id)
            cad_ref = bundle.source_asset_for_boundary("BND-001")
            self.assertEqual(cad_ref.asset_kind, "source_cad")
            self.assertEqual(bundle.asset_uri_for_id("SRC-CAD-001"), cad_ref.uri)
            resolved = bundle.asset_resolver().resolve_asset_by_sha256(
                cad_ref.sha256,
                expected_asset_kind="source_cad",
            )
            self.assertEqual(resolved.content, meta["raw_by_id"]["SRC-CAD-001"])
            self.assertEqual(bundle.asset_refs["SRC-PDF-001"].asset_kind, "unclassified_reference")
            self.assertFalse(bundle.supplier_evidence[0]["supplier_document_verified"])
            self.assertEqual(bundle.supplier_evidence[0]["blocker"], "SUPPLIER_DOCUMENT_NOT_VERIFIED")

    def test_builtin_A_style_maps_to_frozen_G0_profile_not_APP_random_profile_id(self):
        path, _ = self._make_package()
        with NSSProjectAssetBundle(path) as bundle:
            style = bundle.style_profile_for_entry("STYLE-001")
            self.assertEqual(style["style_key"], "A")
            self.assertNotEqual(style["profile_id"], "PROFILE-APP-RANDOM")
            self.assertTrue(style["profile_version"].startswith("sha256:"))
            self.assertEqual(style["source_image_sha256"], sha256(self.style_a_bytes).hexdigest())

    def test_custom_unlearned_style_fails_closed(self):
        buffer = io.BytesIO()
        Image.new("RGB", (1, 1), (30, 60, 90)).save(buffer, format="PNG")
        custom_png = buffer.getvalue()
        path, _ = self._make_package(style_bytes=custom_png)
        with NSSProjectAssetBundle(path) as bundle:
            with self.assertRaises(NSSProjectAssetBundleError) as ctx:
                bundle.style_profile_for_entry("STYLE-001")
            self.assertEqual(ctx.exception.code, "STYLE_PROFILE_NOT_FOUND")

    def test_hash_mismatch_in_asset_bytes_is_rejected(self):
        path, _ = self._make_package(tamper_asset_bytes=True)
        with self.assertRaises(NSSProjectAssetBundleError) as ctx:
            with NSSProjectAssetBundle(path):
                pass
        self.assertEqual(ctx.exception.code, "PROJECT_ASSET_HASH_MISMATCH")

    def test_manifest_and_project_asset_inventory_must_match_exactly(self):
        def mutate(manifest):
            manifest["assets"][0]["sha256"] = "0" * 64
        path, _ = self._make_package(manifest_mutator=mutate)
        with self.assertRaises(NSSProjectAssetBundleError) as ctx:
            with NSSProjectAssetBundle(path):
                pass
        self.assertEqual(ctx.exception.code, "PROJECT_MANIFEST_ASSET_INVENTORY_MISMATCH")


    def test_style_media_type_mismatch_is_rejected(self):
        buffer = io.BytesIO()
        Image.new("RGB", (1, 1), (10, 20, 30)).save(buffer, format="PNG")
        png_bytes = buffer.getvalue()

        def mutate(project):
            project["source_assets"]["SRC-STYLE-001"]["media_type"] = "image/webp"

        path, _ = self._make_package(style_bytes=png_bytes, project_mutator=mutate)
        with self.assertRaises(NSSProjectAssetBundleError) as ctx:
            with NSSProjectAssetBundle(path):
                pass
        self.assertEqual(ctx.exception.code, "ASSET_MEDIA_TYPE_MISMATCH")

    def test_duplicate_zip_members_are_rejected(self):
        path, _ = self._make_package(duplicate_manifest=True)
        with self.assertRaises(NSSProjectAssetBundleError) as ctx:
            with NSSProjectAssetBundle(path):
                pass
        self.assertEqual(ctx.exception.code, "DUPLICATE_ZIP_MEMBER")

    def test_path_traversal_is_rejected(self):
        path, _ = self._make_package(cad_package_path="../escape.dxf")
        with self.assertRaises(NSSProjectAssetBundleError) as ctx:
            with NSSProjectAssetBundle(path):
                pass
        self.assertEqual(ctx.exception.code, "UNSAFE_ZIP_PATH")

    def test_symlink_asset_member_is_rejected(self):
        path, _ = self._make_package(symlink_cad=True)
        with self.assertRaises(NSSProjectAssetBundleError) as ctx:
            with NSSProjectAssetBundle(path):
                pass
        self.assertEqual(ctx.exception.code, "ZIP_SYMLINK_REJECTED")

    def test_unlisted_source_member_is_rejected(self):
        path, _ = self._make_package(extra_source_member=True)
        with self.assertRaises(NSSProjectAssetBundleError) as ctx:
            with NSSProjectAssetBundle(path):
                pass
        self.assertEqual(ctx.exception.code, "UNLISTED_SOURCE_PACKAGE_MEMBER")

    def test_normalized_directory_collision_is_rejected(self):
        path, _ = self._make_package(normalized_directory_collision=True)
        with self.assertRaises(NSSProjectAssetBundleError) as ctx:
            with NSSProjectAssetBundle(path):
                pass
        self.assertEqual(ctx.exception.code, "DUPLICATE_NORMALIZED_ZIP_PATH")

    def test_unsupported_asset_kind_is_rejected(self):
        path, _ = self._make_package(cad_kind="supplier_spec")
        with self.assertRaises(NSSProjectAssetBundleError) as ctx:
            with NSSProjectAssetBundle(path):
                pass
        self.assertEqual(ctx.exception.code, "PROJECT_ASSET_KIND_UNSUPPORTED")

    def test_package_qa_and_mock_engine_claims_are_never_trusted(self):
        def mutate(manifest):
            manifest["qa_states"] = {"design": "PASS", "fabrication": "PASS", "delivery": "PASS"}
            manifest["engine_port"] = {"adapter": "PRODUCTION", "verification": "PASS"}
        path, _ = self._make_package(manifest_mutator=mutate)
        with NSSProjectAssetBundle(path) as bundle:
            summary = bundle.verification_summary()
            self.assertEqual(summary["project_qa_states"], "UNTRUSTED_METADATA")
            self.assertEqual(summary["engine_port_claim"], "UNTRUSTED_METADATA")
            self.assertEqual(summary["production_generation"], "BLOCKED")

    def test_journal_must_match_project_snapshot(self):
        def mutate(project):
            project["journal"] = [{"event": "changed"}]
        path, _ = self._make_package(project_mutator=mutate)
        with self.assertRaises(NSSProjectAssetBundleError) as ctx:
            with NSSProjectAssetBundle(path):
                pass
        self.assertEqual(ctx.exception.code, "PROJECT_JOURNAL_MISMATCH")

    def test_bundle_root_is_scoped_to_context_lifetime(self):
        path, _ = self._make_package()
        bundle = NSSProjectAssetBundle(path)
        with bundle:
            root = Path(bundle.asset_root)
            self.assertTrue(root.is_dir())
        self.assertFalse(root.exists())
        with self.assertRaises(NSSProjectAssetBundleError) as ctx:
            _ = bundle.asset_root
        self.assertEqual(ctx.exception.code, "BUNDLE_NOT_OPEN")


if __name__ == "__main__":
    unittest.main()
