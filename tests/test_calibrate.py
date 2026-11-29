import unittest

from reasonbench.calibrate import (
    build,
    counts,
    edges,
    flag_repeated_prompts,
    refine,
    thresholds,
)
from reasonbench.generators import (
    solve_constraints,
    solve_propagated_constraints,
)


def rows(rung, size, results):
    return [dict(rung=rung, size=size, correct=result) for result in results]


class CalibrationTests(unittest.TestCase):
    def test_nonmonotone_observations_keep_a_transition_band(self):
        observations = (
            rows(2, 2, [True] * 4)
            + rows(3, 3, [False])
            + rows(4, 4, [True] * 4)
            + rows(5, 5, [False])
            + rows(6, 6, [False] * 4 + [None])
        )
        self.assertEqual(edges(counts(observations)), (2, 5))
        report = thresholds(observations, 4)
        self.assertEqual((report["low"], report["midpoint"], report["high"]), (2, 4, 6))
        self.assertTrue(report["confirmed_low"] and report["confirmed_high"])

    def test_censored_boundary_refines_the_missing_end(self):
        old = rows(4, 4, [True] * 4) + rows(8, 8, [True, False, True])
        self.assertIsNone(thresholds(old, 4)["high"])
        new = refine([2, 4, 8, 16, 24], old, 10, 4)
        self.assertEqual(len(new), 10)
        self.assertGreaterEqual(new.count(24), 4)

    def test_counts_measure_work_and_seeds_change(self):
        v = dict(
            id="register-js",
            family="registers",
            format="javascript",
            variant="round_offsets",
            depth={"width": 1},
            work={"depth": 8},
        )
        one = build(dict(master_seed=82), v, "work", 4, "toy", 1, 0)
        two = build(dict(master_seed=82), v, "work", 4, "toy", 1, 1)
        self.assertEqual(one.size, 32)
        self.assertNotEqual(one.task.prompt, two.task.prompt)

    def test_constraint_solvers_agree_on_a_unique_instance(self):
        constraints = [
            [],
            [(0, {(0, 1), (1, 0)})],
            [(1, {(1, 2), (0, 1)}), (0, {(0, 2)})],
        ]
        a, _ = solve_constraints(3, constraints)
        b, _ = solve_propagated_constraints(3, constraints)
        self.assertEqual(a, [[0, 1, 2]])
        self.assertEqual(a, b)

    def test_seed_collision_is_marked_from_the_rendered_prompt(self):
        observations = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
        annotated = flag_repeated_prompts(
            observations, {"a": "first", "b": "second", "c": "first"}
        )
        self.assertEqual(
            [row["duplicate_prompt"] for row in annotated], [False, False, True]
        )
