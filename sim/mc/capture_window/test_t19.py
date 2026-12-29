#!/usr/bin/env python3
"""Self-tests for the T-19 bench generator and aperture post-processing (no PDK, no fleet).

Run: python3 -I sim/mc/capture_window/test_t19.py
"""
import gzip
import json
import re
import sys
import unittest
from pathlib import Path
from statistics import NormalDist, mean, stdev

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import gen_mc  # noqa: E402
import gen_per_corner  # noqa: E402
import gen_t19 as g  # noqa: E402


def pwl_points(netlist: str, src: str) -> list:
    line = next(l for l in netlist.splitlines() if l.startswith(src + " "))
    nums = re.search(r"pwl\((.*)\)", line).group(1).split()
    vals = [float(n.rstrip("n")) if n.endswith("n") else float(n) for n in nums]
    return list(zip(vals[0::2], vals[1::2]))


class AperturePostProcessing(unittest.TestCase):
    def test_known_samples(self):
        # first failing setup offset -120 ps, first capturing hold offset -90 ps, delays 65/60 ps
        setup, hold, ap = g.setup_hold_ps(-0.120, -0.090, 65e-12, 60e-12)
        self.assertAlmostEqual(setup, 60.0)   # x* = -125, D crossing at -125+65 = -60 ps
        self.assertAlmostEqual(hold, -35.0)   # y* = -95, D crossing at -95+60 = -35 ps
        self.assertAlmostEqual(ap, 25.0)

    def test_window_wider_than_the_limit_is_measured_not_clipped(self):
        # an aperture of 300 ps still lies inside the sweep window (-400..+100 ps at the pad)
        _, _, ap = g.setup_hold_ps(-0.390, 0.100, 0.0, 0.0)
        self.assertAlmostEqual(ap, 490.0)

    def test_request_expressions_match_the_python_reference(self):
        row = {m["name"]: m["expr"] for m in gen_mc.ROWS["t19"]["top"]}
        xs, ys, dr, df = -0.130, -0.070, 7.0e-11, 5.5e-11
        env = {"cw": type("M", (), {"xs": xs, "ys": ys, "dr": dr, "df": df})}
        got = [eval(row[k], {}, env) for k in ("t19_setup_ps", "t19_hold_ps", "t19_aperture_ps")]
        for a, b in zip(got, g.setup_hold_ps(xs, ys, dr, df)):
            self.assertAlmostEqual(a, b)


class TimingEvidence(unittest.TestCase):
    def test_archived_control_outcomes_are_distinguished_by_date(self):
        for stamp, nominal, control, verdict in (
            ("20261112T082047Z", 1.0, 816 / 828, "detected"),
            ("20261123T094302Z", 749 / 900, 831 / 900, "not_detected"),
            ("20261228T041846Z", 1.0, 874 / 900, "detected"),
        ):
            with self.subTest(stamp=stamp):
                record = HERE.parent / "records" / f"{stamp}-t19"
                result = json.loads((record / "yield.json").read_text())["measurements"][0]
                degraded = result["negative_control"]
                self.assertAlmostEqual(result["yield"]["empirical"]["estimate"], nominal)
                self.assertAlmostEqual(degraded["yield"]["empirical"]["estimate"], control)
                self.assertEqual(degraded["verdict"], verdict)
                self.assertEqual(degraded["degradation_detected"], verdict == "detected")

    def test_december_28_d_pin_rerun_remains_supporting_evidence(self):
        record = HERE.parent / "records/20261228T041846Z-t19"
        bench = (record / "tb_t19.cir").read_text()
        self.assertIn("Bpad pad 0", bench)
        self.assertIn("Xrx pad d", bench)
        self.assertNotIn("aib_pad_esd", bench)
        with gzip.open(record / "report.json.gz", "rt") as stream:
            report = json.load(stream)
        values = [{m["name"]: m["value"] for m in draw["measurements"]}
                  for draw in report["corners"]]
        self.assertEqual(len(values), 900)
        self.assertAlmostEqual(max(d["t19_aperture_ps"] for d in values), 66.1089)
        for field, source in (("cw.xs", "Vxr"), ("cw.ys", "Vyr")):
            offsets = [voltage for _, voltage in pwl_points(bench, source)]
            self.assertTrue(all(min(offsets) < d[field] < max(offsets) for d in values))

    def test_dr0021_capture_transfer_deadline_examples(self):
        decision = HERE.parents[2] / "spec/decisions/0021-t19-reference-node.md"
        table = decision.read_text().split("| Capture edge | Bit |", 1)[1].split("\n\n", 1)[0]
        # E1 is slightly late, and both capture registers transfer at E2.
        capture_edges = {"rise": 10, "fall": 1025}
        transfer = 2010
        deadline, hold_end = transfer - 100, transfer + 40
        seen = set()
        for row in table.splitlines()[2:]:
            edge, bit, crossing, settled, valid_through, transferred, expected = (
                cell.strip() for cell in row.strip("|").split("|"))
            bit, crossing, settled, valid_through, transferred = map(
                int, (bit, crossing, settled, valid_through, transferred))
            with self.subTest(edge=edge, bit=bit, settled=settled):
                self.assertLess(capture_edges[edge], crossing)
                # Every waveform would meet a first-crossing test. Only
                # the stable valid-level interval protects the actual transfer.
                self.assertLess(crossing, deadline)
                self.assertLessEqual(crossing, settled)
                captures = (settled <= deadline and valid_through >= hold_end
                            and transferred == bit)
                self.assertEqual(expected, "capture" if captures else "fail")
                seen.add((edge, bit, expected))
        self.assertIn(("rise", 1, "capture"), seen)
        self.assertIn(("fall", 1, "fail"), seen)  # correct level reached too late
        self.assertIn(("fall", 0, "capture"), seen)
        self.assertIn(("rise", 0, "fail"), seen)  # hold interval violated
        self.assertIn(("fall", 0, "fail"), seen)  # wrong transferred bit

    def test_dr0021_process_population_examples(self):
        decision = HERE.parents[2] / "spec/decisions/0021-t19-reference-node.md"
        table = decision.read_text().split("| VDDIO (V) | Temperature (°C) | s | r |", 1)[1].split("\n\n", 1)[0]
        grid = {(v, t) for v in gen_mc.pvt_full.SUPPLY_V
                for t in gen_mc.pvt_full.TEMPERATURE_C}
        self.assertEqual(len(grid), 9)
        n = 20
        # Synthetic normal quantile draws, rescaled to the example's sample
        # mean and sigma. This exercises the actual AD and confidence-factor
        # functions on each population without a process simulation.
        z = [NormalDist().inv_cdf((i + 0.5) / n) for i in range(n)]
        normal = [(x - mean(z)) / stdev(z) for x in z]
        k = 7 * gen_per_corner.sigma_upper_factor(n)
        populations = {point: [100 + x for x in normal] for point in grid}
        grades = {}
        for row in table.splitlines()[2:]:
            v, t, sigma, radius, point, bounded, lower, upper, grade = (
                cell.strip().replace("−", "-") for cell in row.strip("|").split("|"))
            key = (float(v), int(t))
            self.assertIn(key, grid)
            draws = [100 + float(sigma) * x for x in normal]
            populations[key] = draws
            self.assertLessEqual(gen_per_corner.anderson_darling(draws), gen_per_corner.AD_CRIT_5PCT)
            mu, s, r = mean(draws), stdev(draws), float(radius)
            b = r * (n / (n - 1)) ** 0.5
            lo = 150 - mu - r - k * (s + b)
            hi = 150 - mu + r - k * max(0, s - b)
            self.assertAlmostEqual(150 - mu - 7 * s, float(point), places=2)
            self.assertAlmostEqual(150 - mu - k * s, float(bounded), places=2)
            self.assertAlmostEqual(lo, float(lower), places=2)
            self.assertAlmostEqual(hi, float(upper), places=2)
            grades[key] = "pass" if lo >= 0 else "fail" if hi < 0 else "open"
            self.assertEqual(grades[key], grade)
        self.assertEqual(grades, {(1.08, -40): "pass", (1.08, 27): "fail", (1.08, 125): "open"})
        pooled = [value for draws in populations.values() for value in draws]
        self.assertEqual(len(pooled), 180)
        self.assertGreater(150 - mean(pooled) - 7 * gen_per_corner.sigma_upper_factor(len(pooled))
                           * stdev(pooled), 0)

    def test_november_12_matched_cell_estimate_and_conditional_margins(self):
        record = HERE.parent / "records/20261112T082047Z-t19"
        # The historical source drives the cell input directly. The channel
        # bench instead inserts protection between the external pin and rxi.
        bench = (record / "tb_t19.cir").read_text()
        self.assertIn("Bpad pad 0", bench)
        self.assertIn("Xrx pad d", bench)
        self.assertNotIn("aib_pad_esd", bench)
        channel = HERE.parents[1] / "channel-eye/records/20261111T235838Z-ch/tb_body.inc"
        self.assertIn("Xesdr rxp rxi", channel.read_text())

        with gzip.open(record / "report.json.gz", "rt") as stream:
            report = json.load(stream)
        corners = {}
        for draw in report["corners"]:
            values = {m["name"]: m["value"] for m in draw["measurements"]}
            difference_ps = (values["cw.dr"] - values["cw.df"]) * 1e12
            aperture = values["t19_aperture_ps"] + 2 * abs(difference_ps)
            corner = draw["corner_id"].rsplit("/", 1)[0]
            corners.setdefault(corner, []).append(aperture)

        self.assertEqual(len(corners), 45)
        self.assertTrue(all(len(draws) == 20 for draws in corners.values()))
        pooled = [value for draws in corners.values() for value in draws]
        self.assertAlmostEqual(max(pooled), 99.52, places=2)
        self.assertAlmostEqual((150 - mean(pooled)) / stdev(pooled), 5.78, places=2)
        factor = gen_per_corner.sigma_upper_factor(20)
        margins = {corner: 150 - mean(draws) - 7 * stdev(draws) * factor
                   for corner, draws in corners.items()}
        rejected = {corner for corner, draws in corners.items()
                    if gen_per_corner.anderson_darling(draws) > gen_per_corner.AD_CRIT_5PCT}
        self.assertEqual(len(rejected), 35)
        self.assertTrue(all(margins[corner] > 0 for corner in rejected))
        self.assertEqual({corner for corner, margin in margins.items() if margin < 0},
                         {"sf/1.080V/-40C", "sf/1.080V/27C", "ss/1.080V/-40C"})
        self.assertIn("ss/1.080V/125C", rejected)
        self.assertAlmostEqual(margins["ss/1.080V/125C"], 6.96, places=2)

        # DR-0021 decision 3. A uniform shift within both historical
        # brackets flips the margin without changing the normality test.
        corner = "sf/1.080V/125C"
        draws = corners[corner]
        self.assertAlmostEqual(margins[corner], 3.528, places=3)
        shifted = [value + 2 + 2 for value in draws]
        for values in (draws, shifted):
            self.assertAlmostEqual(gen_per_corner.anderson_darling(values), 0.6554, places=4)
        k = 7 * factor
        self.assertAlmostEqual(150 - mean(shifted) - k * stdev(shifted), -0.472, places=3)

        def margin_bounds(radius):
            spread_error = radius * (len(draws) / (len(draws) - 1)) ** 0.5
            lower = 150 - mean(draws) - radius - k * (stdev(draws) + spread_error)
            upper = 150 - mean(draws) + radius - k * max(0, stdev(draws) - spread_error)
            return lower, upper

        # Two 10 ps steps give an aperture radius of 10 ps. Even moving
        # every draw to its upper endpoint can understate the worst spread.
        lower, upper = margin_bounds(10)
        self.assertAlmostEqual(lower, -104.89, places=2)
        self.assertAlmostEqual(upper, 77.95, places=2)
        midpoint_mean = mean(draws)
        extremes = [value + (10 if value >= midpoint_mean else -10) for value in draws]
        self.assertLess(150 - mean(extremes) - k * stdev(extremes), margins[corner] - 10)
        # Hypothetical refinement about the same midpoints.
        self.assertGreaterEqual(margin_bounds(0.1)[0], 0)

    def test_november_23_hold_clipping_disclosed_in_item_8(self):
        record = HERE.parent / "records/20261123T094302Z-t19"
        # Read the first hold offset from the archived bench, even if a re-run
        # changes the generator's sweep range.
        bench = (record / "tb_t19.cir").read_text()
        first_setup = pwl_points(bench, "Vxr")[0][1]
        first_hold = pwl_points(bench, "Vyr")[0][1]
        with gzip.open(record / "report.json.gz", "rt") as stream:
            report = json.load(stream)

        clipped, interior, corners = [], [], {}
        for draw in report["corners"]:
            values = {m["name"]: m["value"] for m in draw["measurements"]}
            aperture = values["t19_aperture_ps"]
            self.assertGreater(values["cw.xs"], first_setup)
            at_start = values["cw.ys"] == first_hold
            if at_start:
                clipped.append(aperture)
            else:
                self.assertGreater(values["cw.ys"], first_hold)
                interior.append(aperture)
            corner = draw["corner_id"].rsplit("/", 1)[0]
            corners.setdefault(corner, []).append((aperture, at_start))

        high_means = [draws for draws in corners.values()
                      if mean(aperture for aperture, _ in draws) > 150]
        self.assertEqual(report["status"], "fail")
        self.assertEqual(len(high_means), 8)
        self.assertTrue(all(at_start for draws in high_means for _, at_start in draws))
        self.assertLessEqual(max(interior), 150)
        self.assertGreater(max(clipped), 150)

        evidence = json.loads((HERE.parents[2] / "measurements/row-evidence.json").read_text())
        peak = next(leg for leg in evidence["rows"]["T-19"]
                    if leg["record"] == f"sim/mc/records/{record.name}/record.json"
                    and leg["field"] == "result.max")
        self.assertIn("hold clipped", peak["basis"])
        affected = sum(any(at_start for _, at_start in draws) for draws in corners.values())
        for observation in (f"{len(clipped)} of {report['corner_count']} draws across {affected} corners",
                            f"{sum(a > 150 for a in clipped)} values over 150 ps",
                            f"maximum {max(clipped)} ps",
                            f"other {len(interior)} draws was {max(interior)} ps"):
            self.assertIn(observation, peak["note"])

    def test_dr0021_signed_brackets_bound_the_common_phase(self):
        # Different pairings bind setup and hold. A negative upper hold
        # requirement extends the interval past the pin-eye closing.
        setup = [(90, 100), (75, 85), (80, 90), (70, 80)]
        hold = [(-40, -30), (-30, -20), (-25, -15), (-35, -25)]
        apertures = [max(s[end] for s in setup) + max(h[end] for h in hold)
                     for end in (0, 1)]
        self.assertEqual(apertures, [65, 85])
        opening = max(30 + s[1] for s in setup)
        closing = min(430 - h[1] for h in hold)
        self.assertEqual((opening, closing), (130, 445))
        # 25 ps jitter per side and a placed phase of 205 ps give exactly
        # 100 ps. Using the midpoints would overstate that width by 10 ps.
        self.assertEqual(2 * min(205 - (opening + 25), closing - 25 - 205), 100)

    def test_dr0021_observed_clock_crossings(self):
        decision = HERE.parents[2] / "spec/decisions/0021-t19-reference-node.md"
        table = decision.read_text().split("| Falling crossing |", 1)[1].split("\n\n", 1)[0]
        rows = [list(map(int, row.replace("−", "-").strip("|").split("|")))
                for row in table.splitlines()[2:]]
        self.assertEqual([row[0] for row in rows], [1000, 1020])
        for falling, left, right, centre, width in rows:
            with self.subTest(falling=falling):
                # Keep the absolute eyes fixed. Only the falling crossing moves.
                eyes = [(-200, 200, 0), (800, 1200, falling)]
                self.assertEqual(left, max(o + 60 - t for o, q, t in eyes) + 25)
                self.assertEqual(right, min(q - 60 - t for o, q, t in eyes) - 25)
                self.assertEqual(centre, (left + right) / 2)
                # Check the placed clock directly in absolute time.
                clearances = []
                for placement in (-62.5, 62.5):
                    for jitter in (-25, 25):
                        delay = centre + placement + jitter
                        for opening, closing, crossing in eyes:
                            sample = crossing + delay
                            clearances.extend([sample - opening - 60, closing - 60 - sample])
                self.assertEqual(width, 2 * max(0, min(clearances)))
                self.assertEqual(width >= 100, falling == 1000)

    def test_dr0021_finite_slew_data_reference(self):
        decision = HERE.parents[2] / "spec/decisions/0021-t19-reference-node.md"
        table = decision.read_text().split("| Data reference |", 1)[1].split("\n\n", 1)[0]
        rows = {}
        for row in table.splitlines()[2:]:
            reference, *values = row.replace("−", "-").strip("|").split("|")
            rows[reference.strip()] = list(map(float, values))

        opening, closing = -10, 410
        setup = hold = 70
        # Sample the same clock phase at both placement limits and jitter extremes.
        samples = [200 + placement + jitter for placement in (-62.5, 62.5)
                   for jitter in (-25, 25)]
        for bit in (0, 1):
            # Interpolate the mask crossing from each linear edge. A one
            # opens on a rise at +90 mV, and a zero opens on a fall at −90 mV.
            direction = 2 * bit - 1
            opening_slope = direction * 1.2 / 100
            closing_slope = -opening_slope
            mask_offset = direction * 0.09
            mask_opening = opening + mask_offset / opening_slope
            mask_closing = closing + mask_offset / closing_slope
            mask_setup = setup + opening - mask_opening
            mask_hold = hold + mask_closing - closing
            self.assertLessEqual(mask_opening, 0)
            self.assertGreaterEqual(mask_closing, 400)
            self.assertAlmostEqual(mask_opening + mask_setup, opening + setup)
            self.assertAlmostEqual(mask_closing - mask_hold, closing - hold)

            cases = {
                "Mid-rail": (opening, closing, setup, hold),
                "Mask with mid-rail timing": (mask_opening, mask_closing, setup, hold),
                "Mask with translated timing": (mask_opening, mask_closing, mask_setup, mask_hold),
            }
            self.assertEqual(rows.keys(), cases.keys())
            for reference, (start, end, s, h) in cases.items():
                with self.subTest(bit=bit, reference=reference):
                    clearance = min(min(sample - start - s, end - h - sample) for sample in samples)
                    width = 2 * max(0, clearance)
                    for actual, expected in zip((start, end, s, h, width), rows[reference]):
                        self.assertAlmostEqual(actual, expected)
                    self.assertEqual(width >= 100, reference != "Mask with mid-rail timing")

    def test_dr0021_dll_reference_translation(self):
        decision = HERE.parents[2] / "spec/decisions/0021-t19-reference-node.md"
        table = decision.read_text().split("| Reference delay p0 |", 1)[1].split("\n\n", 1)[0]
        refs = set()
        for row in table.splitlines()[2:]:
            p0, setup, hold, left, right, selected, width = map(
                int, row.replace("−", "-").strip("|").split("|"))
            refs.add(p0)
            with self.subTest(reference=p0):
                self.assertEqual((setup + p0, hold - p0), (60, 60))
                self.assertEqual(setup + hold, 120)
                self.assertEqual(left, -200 + setup + 25)
                self.assertEqual(right, 200 - hold - 25)
                self.assertEqual(selected, 10 - p0)
                for delay, expected in ((10, 110), (20, 90)):
                    clearances = []
                    for placement in (-50, 50):
                        for jitter in (-25, 25):
                            relative_sample = delay - p0 + placement + jitter
                            # Directly evaluate both DDR samples in absolute
                            # time using the measured tap-referred bounds.
                            for crossing in (0, 1000):
                                sample = crossing + relative_sample
                                clearances.extend((sample - (crossing - 200) - setup,
                                                   crossing + 200 - hold - sample))
                    relative_width = 2 * max(0, min(clearances))
                    self.assertEqual(relative_width, expected)
                    self.assertEqual(relative_width >= 100, delay == 10)
                    translated_width = 2 * min(delay - (left + p0) - 50,
                                               right + p0 - delay - 50)
                    self.assertEqual(relative_width, translated_width)
                    if delay == 10:
                        self.assertEqual(relative_width, width)
                if p0 == 80:
                    self.assertEqual(2 * max(0, min(10 - left - 50, right - 10 - 50)), 0)
        self.assertEqual(refs, {0, 80, -40})

    def test_dr0021_common_phase_examples(self):
        decision = HERE.parents[2] / "spec/decisions/0021-t19-reference-node.md"
        table = decision.read_text().split("| δ on lane A |", 1)[1].split("\n\n", 1)[0]
        rows = table.splitlines()[2:]
        cases = set()
        for row in rows:
            delay_a, delay_b, opening, closing, width = map(int, row.strip("|").split("|"))
            cases.add((delay_a, delay_b))
            with self.subTest(delay_a=delay_a, delay_b=delay_b):
                # Shift signed setup and hold in opposite directions. Every
                # individual aperture stays at 150 ps.
                intervals = [(pin + 100 + delay, pin + 400 - (50 - delay))
                             for pin, delay in [(-30, delay_a), (30, delay_b)]]
                left = max(lo for lo, hi in intervals)
                right = min(hi for lo, hi in intervals)
                self.assertEqual((left, right), (opening, closing))
                midpoint = (left + right) / 2
                for displacement in (-62.5, 62.5):
                    phase = midpoint + displacement
                    adjusted_left, adjusted_right = left + 25, right - 25
                    early = phase - adjusted_left
                    late = adjusted_right - phase
                    symmetric = 2 * max(0, min(early, late))
                    self.assertEqual(symmetric, width)
                    if delay_a == delay_b == 0:
                        # A raw shmoo span would pass at either placement limit.
                        self.assertEqual(adjusted_right - adjusted_left, 140)
                        self.assertEqual(symmetric, 15)
                        self.assertLess(symmetric, 100)
        self.assertTrue({(0, 0), (10, 10), (0, 10), (0, 20)} <= cases)


class Bench(unittest.TestCase):
    def test_sweep_covers_the_nominal_windows_with_margin(self):
        self.assertEqual(g.K, 51)
        self.assertLessEqual(g.XLO_PS, -300)
        self.assertGreaterEqual(g.XHI_PS, 50)

    def test_pwl_times_are_strictly_increasing(self):
        for ctl in (False, True):
            nl = g.netlist(ctl)
            for src in ("Vpn", "Vcn", "Vxr", "Vyr"):
                t = [p[0] for p in pwl_points(nl, src)]
                self.assertTrue(all(b > a for a, b in zip(t, t[1:])), f"{src} ctl={ctl}")

    def test_staircase_holds_between_cycle_starts(self):
        pts = pwl_points(g.netlist(False), "Vxr")
        # the level at the middle of cycle k is x_k
        for k in (0, 7, g.K - 2):
            t_mid = (k * g.PERIOD_PS + g.CLK_PS) / 1000
            lvl = next(v0 for (t0, v0), (t1, v1) in zip(pts, pts[1:]) if t0 <= t_mid <= t1 and v0 == v1)
            self.assertAlmostEqual(lvl, (g.XLO_PS + k * g.DELTA_PS) / 1000)

    def test_control_differs_only_in_the_clock_edge(self):
        a, b = g.netlist(False), g.netlist(True)
        self.assertNotEqual(a, b)
        self.assertEqual(pwl_points(a, "Vpn"), pwl_points(b, "Vpn"))
        self.assertNotEqual(pwl_points(a, "Vcn"), pwl_points(b, "Vcn"))

    def test_generated_files_are_fresh(self):
        for name, text in g.outputs().items():
            self.assertEqual((HERE / name).read_text(), text, f"{name} is stale: run gen_t19.py")


if __name__ == "__main__":
    unittest.main()
