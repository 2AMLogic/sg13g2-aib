#!/usr/bin/env python3
"""Self-test for the lane-spacing guard of the L1 route plan in gen_io_column.py (#634).

check_l1_plan() pairs the lanes' TopMetal2 rectangles on a 20 um grid and compares only
pairs that share a bucket, so each rectangle's bucket range is widened by the spacing: a
pair closer than the spacing is compared wherever it sits relative to the grid lines. Before
#634 the ranges were not widened and a pair either side of a line was never compared, so the
guard passed it.

PDK-free and klayout-free. The synthetic plans replace lane_rects(), so nothing is drawn.
Each is two lanes of 1500 squares whose rectangles meet across a grid line or corner at a
chosen gap, and the verdict must follow the threshold on each; a seeded plan of many such
rectangles is held to an all-pairs comparison, and the real 24-lane plan must still pass.

Run: python3 -I layout/test_gen_io_column.py
"""
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_io_column as m  # noqa: E402

S = int(round(m.L1_S * 1000))
CELL = 20000
W = 4000
L = int(round(m.L1_SQUARES)) * W
TOO_CLOSE = "L1 lanes too close"
GAPS = (0, 1, S - 2, S)


def verdict(*rect_lists):
    """check_l1_plan()'s verdict on a plan whose lane k is exactly rect_lists[k]: the pair of
    lanes it rejects, or None when it accepts."""
    lanes = [dict(k=k, teeth=[]) for k in range(len(rect_lists))]
    with mock.patch.object(m, "lane_rects", lambda lane, width: rect_lists[lane["k"]]):
        try:
            m.check_l1_plan(W, lanes)
        except AssertionError as e:
            assert e.args[0][0] == TOO_CLOSE, e
            return e.args[0][1:]
    return None


def across(gap_x, gap_y):
    """Two lanes gap_x apart horizontally and gap_y apart vertically about the grid corner at
    (CELL, CELL): the first ends 1 nm short of both lines, the second starts beyond them."""
    x, y = CELL - 1, CELL - 1
    return [(x - L, y - W, x, y)], [(x + gap_x, y + gap_y, x + gap_x + L, y + gap_y + W)]


def too_close(a, b):
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    return max(ax0 - bx1, bx0 - ax1, ay0 - by1, by0 - ay1) < S - 1


def violating_pair(rect_lists):
    """The first pair of different lanes closer than the spacing, or None: every pair, no grid."""
    rects = [(i, r) for i, rs in enumerate(rect_lists) for r in rs]
    for n, (i, a) in enumerate(rects):
        for j, b in rects[n + 1:]:
            if i != j and too_close(a, b):
                return i, j
    return None


def seeded_plans(count, seed=634):
    """`count` synthetic plans from one seed: 2 to 5 lanes that share their rectangle sizes,
    so they are of equal length, and differ only in position. Each lane is one filler that
    brings it to about 1500 squares, stacked the spacing apart from the other lanes' fillers
    and far from everything else, and 1 to 6 small rectangles with one edge within 3 um of a
    grid line, in x and in y.
    """
    rng = random.Random(seed)
    for _ in range(count):
        sizes = [(rng.randint(200, 6000), rng.randint(200, 6000)) for _ in range(rng.randint(1, 6))]
        plan = []
        for k in range(rng.randint(2, 5)):
            y = 50_000_000 + k * (W + S)
            rects = [(0, y, 5_990_000, y + W)]
            for w, h in sizes:
                x0 = CELL * rng.randint(0, 3) + rng.randint(-3000, 3000) - rng.choice((0, w))
                y0 = CELL * rng.randint(0, 3) + rng.randint(-3000, 3000) - rng.choice((0, h))
                rects.append((x0, y0, x0 + w, y0 + h))
            plan.append(rects)
        yield plan


class PairAcrossAGridLineTests(unittest.TestCase):
    def test_a_pair_1_nm_apart_across_a_vertical_line_is_rejected(self):
        self.assertEqual(verdict(*across(1, 0)), (0, 1))

    def test_a_pair_1_nm_apart_across_a_horizontal_line_is_rejected(self):
        self.assertEqual(verdict(*across(0, 1)), (0, 1))

    def test_a_pair_1_nm_apart_across_a_grid_corner_is_rejected(self):
        self.assertEqual(verdict(*across(1, 1)), (0, 1))

    def test_a_gap_at_the_spacing_is_accepted_across_a_line(self):
        for gap_x, gap_y in ((S, 0), (0, S), (S, S)):
            with self.subTest(gap_x=gap_x, gap_y=gap_y):
                self.assertIsNone(verdict(*across(gap_x, gap_y)))

    def test_the_verdict_is_the_threshold_on_each_side_of_the_corner(self):
        for gap_x in GAPS:
            for gap_y in GAPS:
                with self.subTest(gap_x=gap_x, gap_y=gap_y):
                    want = (0, 1) if max(gap_x, gap_y) < S - 1 else None
                    self.assertEqual(verdict(*across(gap_x, gap_y)), want)

    def test_a_violation_whose_junction_lies_inside_one_bucket_is_still_rejected(self):
        x = 1000
        self.assertEqual(verdict([(x, x, x + L, x + W)], [(x + L + 1, x, x + 2 * L + 1, x + W)]),
                         (0, 1))


class EveryPairTests(unittest.TestCase):
    def test_the_guard_agrees_with_every_pair_on_a_seeded_plan(self):
        seen = set()
        for n, rect_lists in enumerate(seeded_plans(300)):
            want = violating_pair(rect_lists) is not None
            seen.add(want)
            with self.subTest(plan=n):
                self.assertEqual(verdict(*rect_lists) is not None, want)
        self.assertEqual(seen, {True, False})


class RealPlanTests(unittest.TestCase):
    def test_the_24_lane_plan_passes(self):
        width, lanes = m.l1_plan()
        self.assertAlmostEqual(m.check_l1_plan(width, lanes) / m.L1_SQUARES, 1.0, delta=0.01)


if __name__ == "__main__":
    unittest.main(verbosity=2)
