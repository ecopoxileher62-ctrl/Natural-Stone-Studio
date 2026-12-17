from copy import deepcopy
import unittest
import numpy as np
from stone_limit_generation import apply_limits, capped_targets

class StoneLimitPlanningTests(unittest.TestCase):
    def test_count_and_net_change_before_generator(self):
        plan={"net_stock_mm":[1180.,580.],"piece_count":26,"boundary_area_mm2":6097353.}
        apply_limits(plan,{"maximum_area_mm2":250000,"maximum_length_mm":1100,"maximum_width_mm":570})
        self.assertEqual(plan["piece_count"],31)
        self.assertEqual(plan["generation_net_mm"],[1100.,570.])
        self.assertEqual(plan["net_stock_mm"],[1180.,580.])

    def test_capacity_conserves_area_and_caps_target(self):
        targets=capped_targets([1,2,7],10,4)
        self.assertAlmostEqual(sum(targets),10)
        self.assertLessEqual(max(targets),4.)
        self.assertGreater(targets[1],targets[0])

    def test_impossible_width_rejects_before_worker(self):
        plan={"net_stock_mm":[1180.,580.],"piece_count":26,"boundary_area_mm2":6097353.}
        with self.assertRaises(ValueError):
            apply_limits(plan,{"maximum_width_mm":300,"minimum_effective_width_mm":400})
