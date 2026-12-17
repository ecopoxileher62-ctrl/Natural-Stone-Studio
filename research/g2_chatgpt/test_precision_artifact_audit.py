import unittest
from pathlib import Path
from precision_artifact_audit import EXPECTED, audit_directory

class PrecisionArtifactAuditTests(unittest.TestCase):
 def test_fixed_artifact_identity_catalog(self):
  self.assertEqual(set(EXPECTED), {"arc", "spline", "bulge", "hole"})
  ids = [row[0] for row in EXPECTED.values()]
  zips = [row[1] for row in EXPECTED.values()]
  sources = [row[2] for row in EXPECTED.values()]
  self.assertEqual(len(set(ids)), 4)
  self.assertTrue(all(len(value) == 64 for value in zips + sources))
  self.assertEqual(len(set(zips)), 4)
  self.assertEqual(len(set(sources)), 4)

 def test_four_fixed_g2_12_artifacts_when_archived(self):
  root=Path(__file__).resolve().parents[2]
  folder=root/"development/records/G2-CHATGPT/G2-13C-ARTIFACTS"
  if not folder.exists() or len(list(folder.glob("*.zip")))!=4:
   self.skipTest("immutable Actions artifacts are not vendored; see IDs and SHA-256 in G2-13C audit report")
  result=audit_directory(folder)
  self.assertEqual(result["aggregate"]["faces"],153)
  self.assertEqual(result["aggregate"]["seams"],357)
  self.assertLess(result["aggregate"]["max_chord_mm"],0.005)
  self.assertLess(result["aggregate"]["max_node_move_mm"],0.005)
  self.assertEqual(result["aggregate"]["max_endpoint_residual_mm"],0.0)
  self.assertEqual(result["production_tolerances"],"ALL_NINE_CANDIDATE_NOT_APPROVED")

if __name__=="__main__": unittest.main()
