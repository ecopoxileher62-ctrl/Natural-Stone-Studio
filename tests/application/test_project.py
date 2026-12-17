from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ._bootstrap import REPO_ROOT  # noqa: F401 - registers import path
from nss_app.domain.canon import sha256_bytes
from nss_app.domain.commands import CommandStack
from nss_app.domain.project import Boundary, Project, Region, SourceAsset
from nss_app.services import project_store

FIXTURE = REPO_ROOT / "tests" / "application" / "fixtures" / "sample_two_regions.dxf"


class ProjectPersistenceTests(unittest.TestCase):
    def _project_with_asset(self) -> tuple[Project, dict[str, bytes]]:
        raw = FIXTURE.read_bytes()
        project = Project.create("往返测试项目", "mm")
        asset = SourceAsset(new_id := "ASSET-TEST", "cad", FIXTURE.name, sha256_bytes(raw), len(raw), f"source/cad/{new_id}_{FIXTURE.name}")
        project.source_assets[asset.asset_id] = asset
        boundary = Boundary(
            boundary_id="BND-TEST",
            source_asset_id=asset.asset_id,
            source_units="mm",
            rings=[{"role": "outer", "points": [[0, 0], [1000, 0], [1000, 500], [0, 500]], "orientation": "ccw"}],
            validation="PASS",
        )
        project.boundaries[boundary.boundary_id] = boundary
        project.regions.append(Region("REG-TEST", "R01", "测试区域", boundary.boundary_id))
        return project, {asset.asset_id: raw}

    def test_nssproj_roundtrip_and_backup(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "roundtrip.nssproj"
            project, assets = self._project_with_asset()
            project_store.save_project(project, target, assets)
            reopened, reopened_assets, warnings = project_store.open_project(target)
            self.assertEqual(warnings, [])
            self.assertEqual(reopened.name, "往返测试项目")
            self.assertEqual(reopened.regions[0].boundary_id, "BND-TEST")
            self.assertEqual(reopened.boundaries["BND-TEST"].area_m2(), 0.5)
            self.assertEqual(reopened_assets["ASSET-TEST"], assets["ASSET-TEST"])

            reopened.name = "第二次保存"
            project_store.save_project(reopened, target, reopened_assets)
            self.assertTrue(target.with_name("roundtrip.nssproj.bak").is_file())
            second, _, _ = project_store.open_project(target)
            self.assertEqual(second.name, "第二次保存")

    def test_failed_final_replace_preserves_committed_project(self):
        from unittest.mock import patch
        import os
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "save.nssproj"
            project, assets = self._project_with_asset()
            project_store.save_project(project, target, assets)
            before = target.read_bytes()
            replace = os.replace
            def failure(src, dst):
                if Path(dst) == target:
                    raise OSError("injected final replace failure")
                return replace(src, dst)
            project.name = "未正式保存"
            with patch.object(project_store.os, "replace", side_effect=failure):
                with self.assertRaises(project_store.ProjectStoreError):
                    project_store.save_project(project, target, assets)
            self.assertEqual(target.read_bytes(), before)

    def test_autosave_retains_new_original_asset(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "save.nssproj"
            project = Project.create("空项目")
            project_store.save_project(project, target, {})
            full, assets = self._project_with_asset()
            project.source_assets = full.source_assets
            project_store.write_autosave(project, target, assets)
            recovered, recovered_assets, warnings = project_store.recover_autosave_package(target)
            self.assertEqual(warnings, [])
            self.assertEqual(recovered_assets, assets)
            self.assertEqual(len(recovered.source_assets), 1)

    def test_original_asset_mutation_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            project, assets = self._project_with_asset()
            assets["ASSET-TEST"] = b"modified original bytes"
            with self.assertRaises(project_store.ProjectStoreError):
                project_store.save_project(project, Path(folder) / "bad.nssproj", assets)

    def test_autosave_recovery_checkpoint(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "autosave.nssproj"
            project, assets = self._project_with_asset()
            project_store.save_project(project, target, assets)
            project.name = "崩溃前修改"
            project_store.write_autosave(project, target)
            found = project_store.check_autosave(target)
            self.assertIsNotNone(found)
            self.assertTrue(found["newer"])
            recovered = project_store.recover_autosave(target)
            self.assertEqual(recovered.name, "崩溃前修改")
            project_store.clear_autosave(target)
            self.assertIsNone(project_store.check_autosave(target))

    def test_command_undo_redo_and_version_rollback(self) -> None:
        project = Project.create("命令测试")
        stack = CommandStack()
        project = stack.apply(project, "新增区域", lambda p: p.regions.append(Region("R1", "R01", "区域1")))
        project = stack.apply(project, "新增荒料", lambda p: p.stock_specs.append(__import__("nss_app.domain.project", fromlist=["StockSpec"]).StockSpec("S1", vendor="厂家", code="规格")))
        self.assertEqual(project.revision, 2)
        undone = stack.undo(project)
        self.assertIsNotNone(undone)
        self.assertEqual(len(undone.stock_specs), 0)
        redone = stack.redo(undone)
        self.assertEqual(len(redone.stock_specs), 1)

        rolled = project_store.rollback(project, 1)
        self.assertEqual(rolled.revision, 3)
        self.assertEqual(len(rolled.stock_specs), 0)
        self.assertEqual(len(rolled.regions), 1)
        self.assertEqual(len(rolled.journal), 3)
        self.assertIn("回退", rolled.journal[-1]["label"])


if __name__ == "__main__":
    unittest.main()
