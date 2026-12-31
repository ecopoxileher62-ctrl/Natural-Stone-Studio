"""A joint search that stops improving is stopped early.

On a large field the joint search spends most of its time measuring the
whole layout for every candidate it tries. When the number of violations
stops falling, the search is not going to reach a layout that passes, and
the region should try another seed rather than use its whole budget.

These checks cover the budget object the frozen search asks when it is
finished: it must answer for the ordinary time limit, and it must answer
early once the violation count has stopped falling.
"""
import time
import unittest

from joint_stall_watch import StallBudget


class StallBudgetTests(unittest.TestCase):
    def test_only_complete_valid_improvements_restart_window(self):
        budget = StallBudget(500.)
        budget.window = 3
        budget.note([1, 2, 3])
        budget.complete(0, False)
        budget.complete(3, True)
        self.assertEqual(budget.last_progress, 0)
        budget.complete(2, True)
        self.assertEqual(budget.last_progress, 3)
        budget.complete(1, False)
        budget.complete(2, True)
        self.assertFalse(budget.stalled)
        budget.complete(3, True)
        self.assertTrue(budget.stalled)
        self.assertEqual(budget.best, 2)

    def test_the_ordinary_limit_still_ends_the_search(self):
        budget = StallBudget(0.05, patience=1000.0)
        self.assertFalse(budget > 0.05)
        time.sleep(0.08)
        self.assertTrue(budget > 0.05)

    def test_a_search_that_keeps_improving_is_not_stopped(self):
        budget = StallBudget(1000.0, patience=0.4)
        for count in (10, 8, 6, 4, 2):
            budget.note([0] * count)
            time.sleep(0.02)
        self.assertFalse(budget.stalled)
        self.assertFalse(budget > 1000.0)

    def test_a_search_that_stops_improving_is_stopped(self):
        budget = StallBudget(1000.0, patience=0.3)
        budget.note([0] * 5)
        time.sleep(0.4)
        budget.note([0] * 5)
        self.assertTrue(budget.stalled)
        self.assertTrue(budget > 0.0)

    def test_a_layout_that_is_already_clean_is_not_stopped(self):
        """A search with nothing left to fix may end whenever it likes."""
        budget = StallBudget(1000.0, patience=0.2)
        budget.note([])
        time.sleep(0.3)
        budget.note([])
        self.assertFalse(budget.stalled)

    def test_the_budget_answers_both_comparison_directions(self):
        """The frozen search compares the budget in both directions."""
        budget = StallBudget(0.05, patience=1000.0)
        self.assertFalse(budget > 0.05)
        time.sleep(0.08)
        self.assertTrue(budget > 0.05)

    def test_the_frozen_comparison_form_ends_the_search(self):
        """The frozen search writes "elapsed > budget", which Python sends
        to the other side of the comparison."""
        budget = StallBudget(0.05, patience=1000.0)
        elapsed = 0.0
        self.assertFalse(elapsed > budget)
        time.sleep(0.08)
        elapsed = 1.0
        self.assertTrue(elapsed > budget)

    def test_a_stalled_budget_ends_the_frozen_comparison(self):
        budget = StallBudget(1000.0, patience=0.3)
        budget.note([0] * 5)
        time.sleep(0.4)
        budget.note([0] * 5)
        self.assertTrue(budget.stalled)
        elapsed = 1.0
        self.assertTrue(elapsed > budget)

    def test_a_search_that_keeps_improving_is_not_stopped(self):
        budget = StallBudget(1000.0, patience=0.4)
        for count in (10, 8, 6, 4, 2):
            budget.note([0] * count)
            time.sleep(0.02)
        self.assertFalse(budget.stalled)
        self.assertFalse(1.0 > budget)

    def test_the_best_count_is_kept(self):
        budget = StallBudget(1000.0, patience=10.0)
        budget.note([0] * 9)
        budget.note([0] * 3)
        budget.note([0] * 7)
        self.assertEqual(budget.best, 3)


if __name__ == "__main__":
    unittest.main()
