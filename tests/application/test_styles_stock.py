from __future__ import annotations

import unittest

from ._bootstrap import REPO_ROOT  # noqa: F401
from nss_app.domain.canon import sha256_bytes
from nss_app.domain.project import Project, StockSpec
from nss_app.domain.styles import add_builtin_style, archive_style, import_style_bytes, load_builtin_manifest


class StyleLibraryTests(unittest.TestCase):
    def test_registered_originals_are_byte_verified(self) -> None:
        records = load_builtin_manifest()
        self.assertEqual({r["style_id"] for r in records}, {"A", "B", "C", "D", "E"})
        self.assertTrue(all(r["available"] and r["hash_ok"] for r in records))

    def test_add_original_duplicate_rejection_and_archive(self) -> None:
        project = Project.create("图库测试")
        asset, entry = add_builtin_style(project, "A")
        self.assertEqual(entry.source_sha256, sha256_bytes(REPO_ROOT.joinpath("references/originals/A/REF-A-original.webp").read_bytes()))
        self.assertEqual(entry.profile_summary["confidence"], "NOT VERIFIED")
        self.assertEqual(project.source_assets[asset.asset_id].byte_size, 60580)
        with self.assertRaises(ValueError):
            import_style_bytes(project, REPO_ROOT.joinpath("references/originals/A/REF-A-original.webp").read_bytes(), "dup.webp")
        archive_style(project, entry.entry_id)
        self.assertEqual(project.style_entries[0].status, "archived")
        self.assertEqual(len(project.style_entries), 1, "归档不删除已引用的版本")


class StockInputTests(unittest.TestCase):
    def test_missing_vendor_data_never_becomes_pass(self) -> None:
        spec = StockSpec("STK", vendor="某厂家", code="S1", raw_l_mm=1800)
        missing = spec.missing()
        self.assertIn("raw_w_mm", missing)
        self.assertIn("finished_thickness_mm", missing)
        self.assertIn("kerf_mm", missing)
        complete = StockSpec(
            "STK2", vendor="某厂家", code="S2", raw_l_mm=1800, raw_w_mm=1200, raw_h_mm=300,
            usable_l_mm=1750, usable_w_mm=1150, usable_h_mm=280, finished_thickness_mm=30,
            kerf_mm=3, allowance_mm=20, quantity=10,
        )
        self.assertEqual(complete.missing(), [])


if __name__ == "__main__":
    unittest.main()
