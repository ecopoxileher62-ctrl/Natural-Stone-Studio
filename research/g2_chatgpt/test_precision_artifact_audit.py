import unittest
from pathlib import Path
from precision_artifact_audit import audit_directory

class PrecisionArtifactAuditTests(unittest.TestCase):
 def test_four_fixed_g2_12_artifacts(self):
  root=Path(__file__).resolve().parents[2]
  folder=root/"development/records/G2-CHATGPT/G2-13C-ARTIFACTS"
  if not folder.exists() or len(list(folder.glob("*.zip")))!=4:
   self.skipTest("download the four immutable Actions artifacts listed in G2-13C report")
  result=audit_directory(folder)
  self.assertEqual(result["aggregate"]["faces"],153)
  self.assertEqual(result["aggregate"]["seams"],357)
  self.assertLess(result["aggregate"]["max_chord_mm"],0.005)
  self.assertLess(result["aggregate"]["max_node_move_mm"],0.005)
  self.assertEqual(result["aggregate"]["max_endpoint_residual_mm"],0.0)
  self.assertEqual(result["production_tolerances"],"ALL_NINE_CANDIDATE_NOT_APPROVED")

if __name__=="__main__": unittest.main()
