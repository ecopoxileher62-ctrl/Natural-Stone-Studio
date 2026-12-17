from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from vendor_asset_resolver import AssetResolutionError, NSSAssetResolver


URI = "nss-asset://vendor-registry/stock-specification-001.pdf"
CONTENT = b"%PDF-1.4\nsynthetic supplier document fixture\n%%EOF\n"


def create_store(root: Path, *, content: bytes = CONTENT, relative_path: str = "vendor/spec.pdf", asset_uri: str = URI, asset_kind: str = "supplier_stock_specification"):
    asset_path = root / relative_path
    asset_path.parent.mkdir(parents=True, exist_ok=True)
    asset_path.write_bytes(content)
    manifest = {
        "schema_version": "1.0",
        "assets": [{
            "uri": asset_uri,
            "relative_path": relative_path,
            "sha256": sha256(content).hexdigest(),
            "media_type": "application/pdf",
            "asset_kind": asset_kind,
        }],
    }
    raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
    (root / "asset-manifest.json").write_bytes(raw)
    return sha256(raw).hexdigest(), sha256(content).hexdigest()


class NSSAssetResolverTests(unittest.TestCase):
    def test_resolves_only_exact_manifest_pinned_bytes(self):
        with tempfile.TemporaryDirectory(prefix="nss-asset-store-") as temporary:
            root = Path(temporary)
            manifest_sha, asset_sha = create_store(root)
            resolver = NSSAssetResolver(root, expected_manifest_sha256=manifest_sha)
            result = resolver.resolve_asset(
                URI,
                expected_sha256=asset_sha,
                expected_asset_kind="supplier_stock_specification",
            )
        self.assertEqual(result.content, CONTENT)
        self.assertEqual(result.sha256, asset_sha)
        self.assertEqual(result.size_bytes, len(CONTENT))
        self.assertEqual(result.media_type, "application/pdf")
        self.assertEqual(result.asset_kind, "supplier_stock_specification")

    def test_manifest_requires_a_trusted_hash_pin(self):
        with tempfile.TemporaryDirectory(prefix="nss-asset-store-") as temporary:
            root = Path(temporary)
            create_store(root)
            with self.assertRaises(AssetResolutionError) as caught:
                NSSAssetResolver(root, expected_manifest_sha256="0" * 64)
        self.assertEqual(caught.exception.code, "MANIFEST_HASH_MISMATCH")

    def test_unknown_uri_is_not_resolved(self):
        with tempfile.TemporaryDirectory(prefix="nss-asset-store-") as temporary:
            root = Path(temporary)
            manifest_sha, asset_sha = create_store(root)
            resolver = NSSAssetResolver(root, expected_manifest_sha256=manifest_sha)
            with self.assertRaises(AssetResolutionError) as caught:
                resolver.resolve_bytes("nss-asset://other/unknown.pdf", expected_sha256=asset_sha)
        self.assertEqual(caught.exception.code, "ASSET_URI_NOT_REGISTERED")

    def test_non_nss_uri_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="nss-asset-store-") as temporary:
            root = Path(temporary)
            manifest_sha, asset_sha = create_store(root)
            resolver = NSSAssetResolver(root, expected_manifest_sha256=manifest_sha)
            for uri in ("https://example.invalid/spec.pdf", "file:///etc/passwd", "nss-asset://vendor/spec.pdf?download=1"):
                with self.subTest(uri=uri), self.assertRaises(AssetResolutionError):
                    resolver.resolve_bytes(uri, expected_sha256=asset_sha)

    def test_uri_path_traversal_and_percent_encoding_are_rejected(self):
        with tempfile.TemporaryDirectory(prefix="nss-asset-store-") as temporary:
            root = Path(temporary)
            manifest_sha, asset_sha = create_store(root)
            resolver = NSSAssetResolver(root, expected_manifest_sha256=manifest_sha)
            for uri in (
                "nss-asset://vendor/../secret.pdf",
                "nss-asset://vendor/%2e%2e/secret.pdf",
                "nss-asset://vendor//spec.pdf",
                "nss-asset://vendor/spec.pdf#fragment",
            ):
                with self.subTest(uri=uri), self.assertRaises(AssetResolutionError):
                    resolver.resolve_bytes(uri, expected_sha256=asset_sha)

    def test_manifest_path_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="nss-asset-store-") as temporary:
            root = Path(temporary)
            create_store(root)
            with self.assertRaises(AssetResolutionError) as caught:
                NSSAssetResolver(
                    root,
                    expected_manifest_sha256=sha256((root / "asset-manifest.json").read_bytes()).hexdigest(),
                    manifest_relative_path="../asset-manifest.json",
                )
        self.assertEqual(caught.exception.code, "UNSAFE_ASSET_PATH")

    def test_manifest_asset_path_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="nss-asset-store-") as temporary:
            root = Path(temporary)
            manifest = {
                "schema_version": "1.0",
                "assets": [{
                    "uri": URI,
                    "relative_path": "../outside.pdf",
                    "sha256": sha256(CONTENT).hexdigest(),
                    "media_type": "application/pdf",
                    "asset_kind": "supplier_stock_specification",
                }],
            }
            raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
            (root / "asset-manifest.json").write_bytes(raw)
            with self.assertRaises(AssetResolutionError) as caught:
                NSSAssetResolver(root, expected_manifest_sha256=sha256(raw).hexdigest())
        self.assertEqual(caught.exception.code, "UNSAFE_ASSET_PATH")

    def test_changed_file_bytes_fail_against_manifest_digest(self):
        with tempfile.TemporaryDirectory(prefix="nss-asset-store-") as temporary:
            root = Path(temporary)
            manifest_sha, asset_sha = create_store(root)
            resolver = NSSAssetResolver(root, expected_manifest_sha256=manifest_sha)
            (root / "vendor" / "spec.pdf").write_bytes(CONTENT + b"tampered")
            with self.assertRaises(AssetResolutionError) as caught:
                resolver.resolve_bytes(URI, expected_sha256=asset_sha)
        self.assertEqual(caught.exception.code, "ASSET_HASH_MISMATCH")

    def test_expected_digest_must_match_manifest_entry(self):
        with tempfile.TemporaryDirectory(prefix="nss-asset-store-") as temporary:
            root = Path(temporary)
            manifest_sha, asset_sha = create_store(root)
            resolver = NSSAssetResolver(root, expected_manifest_sha256=manifest_sha)
            with self.assertRaises(AssetResolutionError) as caught:
                resolver.resolve_bytes(URI, expected_sha256="f" * 64)
        self.assertEqual(caught.exception.code, "EXPECTED_HASH_MISMATCH")

    def test_asset_kind_must_match_supplier_specification(self):
        with tempfile.TemporaryDirectory(prefix="nss-asset-store-") as temporary:
            root = Path(temporary)
            manifest_sha, asset_sha = create_store(root, asset_kind="general_attachment")
            resolver = NSSAssetResolver(root, expected_manifest_sha256=manifest_sha)
            with self.assertRaises(AssetResolutionError) as caught:
                resolver.resolve_bytes(
                    URI,
                    expected_sha256=asset_sha,
                    expected_asset_kind="supplier_stock_specification",
                )
        self.assertEqual(caught.exception.code, "ASSET_KIND_MISMATCH")

    def test_symlinked_asset_file_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="nss-asset-store-") as temporary, tempfile.TemporaryDirectory(prefix="nss-outside-") as outside:
            root = Path(temporary)
            outside_path = Path(outside) / "outside.pdf"
            outside_path.write_bytes(CONTENT)
            asset_path = root / "vendor" / "spec.pdf"
            asset_path.parent.mkdir(parents=True)
            asset_path.symlink_to(outside_path)
            manifest = {
                "schema_version": "1.0",
                "assets": [{
                    "uri": URI,
                    "relative_path": "vendor/spec.pdf",
                    "sha256": sha256(CONTENT).hexdigest(),
                    "media_type": "application/pdf",
                    "asset_kind": "supplier_stock_specification",
                }],
            }
            raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
            (root / "asset-manifest.json").write_bytes(raw)
            resolver = NSSAssetResolver(root, expected_manifest_sha256=sha256(raw).hexdigest())
            with self.assertRaises(AssetResolutionError) as caught:
                resolver.resolve_bytes(URI, expected_sha256=sha256(CONTENT).hexdigest())
        self.assertEqual(caught.exception.code, "SYMLINK_ASSET_PATH")

    def test_duplicate_asset_uri_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="nss-asset-store-") as temporary:
            root = Path(temporary)
            entry = {
                "uri": URI,
                "relative_path": "vendor/spec.pdf",
                "sha256": sha256(CONTENT).hexdigest(),
                "media_type": "application/pdf",
                "asset_kind": "supplier_stock_specification",
            }
            manifest = {"schema_version": "1.0", "assets": [entry, dict(entry, relative_path="vendor/spec2.pdf")]}
            raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
            (root / "asset-manifest.json").write_bytes(raw)
            with self.assertRaises(AssetResolutionError) as caught:
                NSSAssetResolver(root, expected_manifest_sha256=sha256(raw).hexdigest())
        self.assertEqual(caught.exception.code, "DUPLICATE_ASSET_URI")

    def test_resolves_source_cad_by_exact_sha_and_kind(self):
        source_bytes = b"0\nSECTION\n2\nHEADER\n0\nENDSEC\n0\nEOF\n"
        with tempfile.TemporaryDirectory(prefix="nss-source-assets-") as temporary:
            root = Path(temporary)
            manifest_sha, asset_sha = create_store(
                root,
                content=source_bytes,
                relative_path="cad/input.dxf",
                asset_uri="nss-asset://project-source/input.dxf",
                asset_kind="source_cad",
            )
            resolver = NSSAssetResolver(root, expected_manifest_sha256=manifest_sha)
            asset = resolver.resolve_asset_by_sha256(asset_sha, expected_asset_kind="source_cad")
        self.assertEqual(asset.content, source_bytes)
        self.assertEqual(asset.asset_kind, "source_cad")
        self.assertEqual(asset.sha256, asset_sha)

    def test_sha_lookup_does_not_cross_asset_kinds(self):
        source_bytes = b"source cad bytes"
        with tempfile.TemporaryDirectory(prefix="nss-source-assets-") as temporary:
            root = Path(temporary)
            manifest_sha, asset_sha = create_store(
                root,
                content=source_bytes,
                relative_path="vendor/spec.pdf",
                asset_uri="nss-asset://vendor/spec.pdf",
                asset_kind="supplier_stock_specification",
            )
            resolver = NSSAssetResolver(root, expected_manifest_sha256=manifest_sha)
            with self.assertRaises(AssetResolutionError) as caught:
                resolver.resolve_asset_by_sha256(asset_sha, expected_asset_kind="source_cad")
        self.assertEqual(caught.exception.code, "ASSET_SHA_NOT_REGISTERED")

    def test_sha_lookup_rejects_ambiguous_same_kind_assets(self):
        source_bytes = b"identical source cad bytes"
        digest = sha256(source_bytes).hexdigest()
        entries = [
            {
                "uri": "nss-asset://project-a/input.dxf",
                "relative_path": "cad/a.dxf",
                "sha256": digest,
                "media_type": "application/dxf",
                "asset_kind": "source_cad",
            },
            {
                "uri": "nss-asset://project-b/input.dxf",
                "relative_path": "cad/b.dxf",
                "sha256": digest,
                "media_type": "application/dxf",
                "asset_kind": "source_cad",
            },
        ]
        with tempfile.TemporaryDirectory(prefix="nss-source-assets-") as temporary:
            root = Path(temporary)
            (root / "cad").mkdir()
            (root / "cad" / "a.dxf").write_bytes(source_bytes)
            (root / "cad" / "b.dxf").write_bytes(source_bytes)
            raw = json.dumps({"schema_version": "1.0", "assets": entries}, sort_keys=True, separators=(",", ":")).encode("utf-8")
            (root / "asset-manifest.json").write_bytes(raw)
            resolver = NSSAssetResolver(root, expected_manifest_sha256=sha256(raw).hexdigest())
            with self.assertRaises(AssetResolutionError) as caught:
                resolver.resolve_asset_by_sha256(digest, expected_asset_kind="source_cad")
        self.assertEqual(caught.exception.code, "AMBIGUOUS_ASSET_SHA")

    def test_duplicate_manifest_json_keys_are_rejected(self):
        with tempfile.TemporaryDirectory(prefix="nss-asset-store-") as temporary:
            root = Path(temporary)
            raw = b'{"schema_version":"1.0","schema_version":"1.0","assets":[]}'
            (root / "asset-manifest.json").write_bytes(raw)
            with self.assertRaises(AssetResolutionError) as caught:
                NSSAssetResolver(root, expected_manifest_sha256=sha256(raw).hexdigest())
        self.assertEqual(caught.exception.code, "DUPLICATE_MANIFEST_KEY")


if __name__ == "__main__":
    unittest.main()
