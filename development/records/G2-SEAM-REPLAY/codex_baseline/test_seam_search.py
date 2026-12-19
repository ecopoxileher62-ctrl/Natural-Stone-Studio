import unittest
from dataclasses import replace
from unittest.mock import patch

from seam_search import load_profile, search
from seam_trial import fixture


class SeamSearchTest(unittest.TestCase):
    def setUp(self):
        self.trial = fixture()
        self.options = dict(style="A", seed=43, budget=3, area_tolerance=0,
                            max_area_mm2=483000)

    def test_retry_then_commit_one_seam_without_changing_return_paths(self):
        selected, report = search(self.trial, **self.options)
        self.assertEqual(report["outcome"], "candidate_selected")
        rejected, accepted = report["attempts"]
        self.assertEqual(rejected["failed_faces"], ["forward"])
        self.assertEqual(selected.seam, accepted["seam_mm"])
        self.assertIs(selected.forward_return, self.trial.forward_return)
        self.assertIs(selected.reverse_return, self.trial.reverse_return)
        self.assertEqual((selected.seam[0], selected.seam[-1]), self.trial.seam)
        self.assertEqual(selected.evaluate(selected.seam, 0)["overlap_mm2"], 0)
        self.assertEqual(self.trial, fixture())

    def test_reject_either_face_and_return_original_on_exhaustion(self):
        self.options["max_area_mm2"] = 480000
        original, report = search(self.trial, **self.options)
        self.assertIs(original, self.trial)
        self.assertEqual(report["outcome"], "budget_exhausted")
        self.assertEqual([a["failed_faces"] for a in report["attempts"]],
                         [["forward"], ["reverse"], ["forward"]])
        for attempt in report["attempts"]:
            self.assertEqual(attempt["failure"], "face_area_exceeded")
            self.assertTrue(attempt["seam_mm"])

    def test_replay_each_registered_profile_separately(self):
        digests = set()
        paths = set()
        for style in "ABCDE":
            with self.subTest(style=style):
                self.options.update(style=style, max_area_mm2=600000)
                pair, report = search(self.trial, **self.options)
                self.assertEqual(report["outcome"], "candidate_selected")
                self.assertEqual(report, search(self.trial, **self.options)[1])
                digests.add(report["reference_sha256"])
                paths.add(pair.seam)
        self.assertEqual(len(digests), 5)
        self.assertEqual(len(paths), 5)

    def test_wrong_original_rejected_before_sampling(self):
        from pathlib import Path
        read = Path.read_bytes
        with patch.object(Path, "read_bytes",
                          lambda p: b"wrong" if p.suffix == ".webp" else read(p)):
            with self.assertRaisesRegex(ValueError, "identity mismatch"):
                load_profile("A")

    def test_open_or_off_boundary_return_is_rejected(self):
        top, left, right, bottom = self.trial.forward_return
        for path in ((left, right, bottom), (top, (5, 300), bottom)):
            pair = replace(self.trial, forward_return=path)
            result = pair.evaluate((bottom, (580, 410), top), 0)
            self.assertEqual(result["failure"], "invalid_return")
            self.assertEqual(result["side"], "forward")

    def test_invalid_limits_are_never_treated_as_pass(self):
        for key, value in (("budget", 0), ("max_area_mm2", float("nan")),
                           ("area_tolerance", float("inf")), ("area_tolerance", -1)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                search(self.trial, **{**self.options, key: value})
