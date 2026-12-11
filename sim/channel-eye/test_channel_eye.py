#!/usr/bin/env python3
"""Self-tests for the channel-eye generator and post-processor (no PDK, no fleet).

Run: python3 -I sim/channel-eye/test_channel_eye.py

One test runs the generated T-09 expression through ngspice on a synthetic deck; it skips
when no ngspice is installed (CI has none).
"""
import json
import math
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import channel_eye_post as post  # noqa: E402
import gen_channel_eye as gen  # noqa: E402

POST = HERE / "channel_eye_post.py"


def run_post(*args):
    """`channel_eye_post.py` as the harness runs it, for the exit code and both streams."""
    return subprocess.run([sys.executable, "-I", str(POST), *map(str, args)],
                          capture_output=True, text=True)


def meas(name, row, status, value=None, margin=None):
    return {"name": name, "spec_row": row, "status": status, "value": value, "margin": margin}


def report(*corner_meas):
    return {"corners": [{"corner_id": f"mos_tt/vdd_atx={v}_vdd_arx={v}/{t}C", "measurements": ms}
                        for (v, t), ms in corner_meas]}


def spread_report(per_corner):
    """A report shaped like a `corners.params` run: the same PVT corner at each (kr, kc).

    per_corner maps a (kr, kc) pair to the measurement list recorded there, so a test can
    seed a defect at exactly one spread corner and check it is reported against that one.
    """
    return {"corners": [
        {"corner_id": f"mos_tt/vdd_atx=1.200_vdd_arx=1.200V/27C/params:ch_kc={kc},ch_kr={kr}",
         "measurements": ms}
        for (kr, kc), ms in per_corner.items()]}


class GeneratorTests(unittest.TestCase):
    def test_prbs7_is_maximal_and_balanced(self):
        p = gen.prbs7()
        self.assertEqual(len(p), 127)
        self.assertEqual(sum(p), 64)

    def test_stream_is_cyclic_so_the_waveform_is_periodic(self):
        s = gen.stream()
        self.assertEqual(len(s), gen.NBITS)
        self.assertEqual(s[gen.WARM:], gen.prbs7())
        self.assertEqual(s[:gen.WARM], gen.prbs7()[-gen.WARM:])

    def test_generated_files_are_fresh(self):
        for name, text in gen.outputs().items():
            self.assertEqual((HERE / name).read_text(), text, f"{name} is stale: run gen_channel_eye.py")

    def test_ch_and_tc_claims_are_separate_requests(self):
        ch, tc = json.loads((HERE / "request_ch_1g.json").read_text()), json.loads((HERE / "request_tc_1g.json").read_text())
        self.assertEqual((ch["netlist"], tc["netlist"]), ("tb_ch.cir", "tb_tc.cir"))
        rows = lambda r: {m["spec_row"] for m in r["measurements"]}
        self.assertTrue({"T-18", "T-15", "T-16"} <= rows(ch))
        self.assertFalse({"T-18", "T-15", "T-16"} & rows(tc))  # test-configuration.md: not observable in L2
        # TC only grades T-09 (expected to fail, recorded); T-01 and T-26 are report-only there
        graded = {m["spec_row"] for m in tc["measurements"] if "limits" in m}
        self.assertEqual(graded, {"T-09"})

    def test_l1_request_reports_rc_observations_without_grading_the_route(self):
        l1 = json.loads((HERE / "request_l1_1g.json").read_text())
        self.assertEqual(l1["netlist"], "tb_l1.cir")
        rows = {m["spec_row"] for m in l1["measurements"]}
        # test-configuration.md: L1 cannot observe an eye (T-18) or RX-input skew (T-15/T-16)
        self.assertFalse({"T-15", "T-16", "T-18"} & rows)
        self.assertEqual(rows, {"T-01", "T-09", "T-26"})
        self.assertFalse(any("limits" in m for m in l1["measurements"]))
        t09 = {m["name"] for m in l1["measurements"] if m["spec_row"] == "T-09"}
        self.assertEqual(t09, {f"t09_{metric}_{lane}" for lane in ("a", "b", "c", "cb")
                               for metric in ("over", "under", "longest_over", "longest_under")})

    def test_l1_sweeps_three_paired_route_rc_settings(self):
        l1 = json.loads((HERE / "request_l1_1g.json").read_text())
        c = l1["corners"]
        # +-20 % of CH-3MM-RC R and C, zipped so R and C move together: 3 points, not 9
        self.assertEqual(c["params"], {"kr_l1": [0.8, 1.0, 1.2], "kc_l1": [0.8, 1.0, 1.2]})
        self.assertEqual(len(c["process"]) * len(next(iter(c["supply_v"].values())))
                         * len(c["temperature_c"]) * len(c["params"]["kr_l1"]), 135)
        # the sweep is inert unless the netlist declares the targets at the top level
        tb = (HERE / "tb_l1.cir").read_text()
        for name in c["params"]:
            self.assertRegex(tb, rf"(?m)^\.param .*\b{name}=")
        self.assertNotIn("l_mm=0.5n", tb)       # DR-0009 Limits: L1 does not reproduce the model's L
        self.assertIn("l_mm=0", tb)

    def test_l1_includes_the_cells_and_never_copies_them(self):
        tb = (HERE / "tb_l1.cir").read_text()
        for cell in ("aib_tx_data", "aib_rx_data", "aib_rx_inv", "aib_pad_esd"):
            self.assertIn(f".include ../../design/{cell}.spice", tb)
        self.assertNotIn(".subckt aib_", tb)     # no cell body is pasted into the bench
        self.assertIn(".include tb_body.inc", tb)

    def test_the_three_claims_are_three_separate_requests(self):
        nets = [json.loads((HERE / f"request_{k}_1g.json").read_text())["netlist"] for k in ("ch", "tc", "l1")]
        self.assertEqual(len(set(nets)), 3)

    def test_45_corner_grid_and_no_2gbps(self):
        ch = json.loads((HERE / "request_ch_1g.json").read_text())
        c = ch["corners"]
        self.assertEqual(len(c["process"]) * len(next(iter(c["supply_v"].values()))) * len(c["temperature_c"]), 45)
        self.assertEqual(gen.UI_PS, 1000)

    def test_spread_request_is_180_units_of_the_four_kr_kc_corners(self):
        """T-12: PVT-FULL once per (kr, kc) pair, zipped by index, not crossed."""
        r = json.loads((HERE / "request_ch_spread_1g.json").read_text())
        c = r["corners"]
        pvt = len(c["process"]) * len(next(iter(c["supply_v"].values()))) * len(c["temperature_c"])
        self.assertEqual(pvt, 45)
        kr, kc = c["params"]["ch_kr"], c["params"]["ch_kc"]
        self.assertEqual(len(kr), len(kc))
        self.assertEqual(pvt * len(kr), 180)
        # zipped by index: the pairs are the four +-20 % combinations, each exactly once
        self.assertEqual(sorted(zip(kr, kc)), [(0.8, 0.8), (0.8, 1.2), (1.2, 0.8), (1.2, 1.2)])

    def test_spread_request_differs_from_nominal_only_in_netlist_params_and_timeout(self):
        """The sensitivity run must not also move a measurement, a limit or the stimulus.

        Three differences are intended: the parameterised netlist, the `corners.params`
        axis, and the shorter per-unit timeout that lets the fleet pack a job. Stripping
        exactly those three must leave the nominal request.
        """
        ch = json.loads((HERE / "request_ch_1g.json").read_text())
        sp = json.loads((HERE / "request_ch_spread_1g.json").read_text())
        self.assertEqual((ch["netlist"], sp["netlist"]), ("tb_ch.cir", "tb_ch_spread.cir"))
        self.assertEqual(sp["measurements"], ch["measurements"])
        stripped = dict(sp, netlist=ch["netlist"],
                        corners={k: v for k, v in sp["corners"].items() if k != "params"},
                        options=dict(sp["options"], timeout_s=ch["options"]["timeout_s"]))
        self.assertEqual(stripped, ch)

    def test_the_packed_job_stays_under_the_fleet_ceiling(self):
        """units x timeout_s must stay below the per-job ceiling, or the fleet refuses the
        submit outright (batch_max_units_per_job_invalid). The two numbers are chosen
        together, so pin them together."""
        sp = json.loads((HERE / "request_ch_spread_1g.json").read_text())
        self.assertEqual(sp["options"]["timeout_s"], gen.SPREAD_TIMEOUT_S)
        # the fleet's own rule, quoted in its refusal message:
        # max_units_per_job = floor((max_job_seconds - 120) / options.timeout_s)
        self.assertLessEqual(
            gen.SPREAD_UNITS_PER_JOB,
            (gen.FLEET_JOB_CEILING_S - gen.FLEET_JOB_OVERHEAD_S) // gen.SPREAD_TIMEOUT_S)
        self.assertGreater(gen.SPREAD_UNITS_PER_JOB, 1, "the point is to pack more than one")
        # and the timeout must still leave real margin over the measured per-corner cost
        self.assertGreater(gen.SPREAD_TIMEOUT_S, 10 * 22)

    def test_the_l1_job_stays_under_the_fleet_ceiling(self):
        """The l1 pair, pinned the same way (#457): its request declares L1_TIMEOUT_S and
        `run_channel_eye.sh l1` submits L1_UNITS_PER_JOB units per job. Both come from the
        generator -- the script carries no second literal -- so the pair that once lived in
        two files cannot drift apart, and the cap stays what the fleet's rule allows."""
        l1 = json.loads((HERE / "request_l1_1g.json").read_text())
        self.assertEqual(l1["options"]["timeout_s"], gen.L1_TIMEOUT_S)
        # floor((3600 - 120) / 480) under the current ceiling
        self.assertEqual(gen.L1_UNITS_PER_JOB, 7)
        self.assertGreater(gen.L1_UNITS_PER_JOB, 1, "the point is to pack more than one")
        self.assertLessEqual(gen.L1_UNITS_PER_JOB * gen.L1_TIMEOUT_S,
                             gen.FLEET_JOB_CEILING_S - gen.FLEET_JOB_OVERHEAD_S)
        # the script hands the fleet the generator's cap, not a literal of its own
        # (--dry-run: no PDK, no fleet)
        cfg = subprocess.run([str(HERE / "run_channel_eye.sh"), "l1", "--dry-run"],
                             check=True, capture_output=True, text=True).stdout
        self.assertEqual(json.loads(cfg)["max_units_per_job"], str(gen.L1_UNITS_PER_JOB))

    def test_t16_recheck_requests_follow_the_251_conventions(self):
        """DR-0034 (issue #196): the T-16 re-check is the CH request with only its corners,
        its parameter axis, its netlist and its timeout changed, so no measurement or limit
        can drift from the row's graded window. Screen: the #251 study's four corners
        (mos_ss, mos_fs; 1.08 V; -40 and 125 C) at kr = kc = 1.2 in both receiver deck
        modes. Grid: PVT-FULL once per (kr, kc) pair in the physical receiver connection."""
        ch = json.loads((HERE / "request_ch_1g.json").read_text())
        screen = json.loads((HERE / "request_t16_xdp2_screen.json").read_text())
        grid = json.loads((HERE / "request_t16_xdp2_grid.json").read_text())

        def units(r):
            c = r["corners"]
            pvt = len(c["process"]) * len(next(iter(c["supply_v"].values()))) * len(c["temperature_c"])
            return pvt, pvt * len(c["params"]["ch_kr"])

        for r, want in ((screen, 8), (grid, 180)):
            self.assertEqual(r["netlist"], "tb_ch_spread.cir")
            self.assertEqual(r["measurements"], ch["measurements"])
            self.assertEqual(r["analysis"], ch["analysis"])
            self.assertEqual(r["options"]["timeout_s"], gen.SPREAD_TIMEOUT_S)
            p, u = units(r)
            # zipped by index: every parameter list names the same number of rows
            self.assertEqual(len({len(v) for v in r["corners"]["params"].values()}), 1)
            self.assertEqual(u, want)
            self.assertEqual(u // p, len(r["corners"]["params"]["ch_kr"]))
        # the screen is the sizing study's four corners, not a PVT-FULL grid
        self.assertEqual(units(screen)[0], 4)
        self.assertEqual([p["name"] for p in screen["corners"]["process"]], ["mos_ss", "mos_fs"])
        self.assertEqual(next(iter(screen["corners"]["supply_v"].values())), [1.08])
        self.assertEqual(screen["corners"]["temperature_c"], [-40, 125])
        self.assertEqual(screen["corners"]["params"],
                         {"ch_kr": [1.2, 1.2], "ch_kc": [1.2, 1.2], "ch_device_load": [0, 1]})
        # the grid is the study's finalist validation grid, in the physical receiver connection
        self.assertEqual(units(grid)[0], 45)
        c = grid["corners"]
        self.assertEqual(sorted(zip(c["params"]["ch_kr"], c["params"]["ch_kc"])),
                         [(0.8, 0.8), (0.8, 1.2), (1.2, 0.8), (1.2, 1.2)])
        self.assertEqual(c["params"]["ch_device_load"], [1, 1, 1, 1])
        # both come out of the one PVT-FULL table: full bundles, on-grid values
        import pvt_full
        for r in (screen, grid):
            self.assertEqual(pvt_full.check_corners(r["corners"], "t16"), [])

    def test_landing_request_is_the_grid_binding_corner_with_the_landing_as_a_parameter(self):
        """Issue #522: the DR-0034 grid's binding unit with the receiver pad landing as its own
        parameter. The CH request with only its netlist, its one PVT corner, its parameter
        axis and its timeout changed, so no measurement or limit drifts from the row's window;
        and the corner is read off the grid's own report, the unit T-16 binds on there."""
        ch = json.loads((HERE / "request_ch_1g.json").read_text())
        r = json.loads((HERE / "request_t16_landing.json").read_text())
        self.assertEqual(r["netlist"], "tb_ch_landing.cir")
        self.assertEqual(r["measurements"], ch["measurements"])
        self.assertEqual(r["analysis"], ch["analysis"])
        self.assertEqual(r["options"]["timeout_s"], gen.SPREAD_TIMEOUT_S)
        c = r["corners"]
        self.assertEqual([p["name"] for p in c["process"]], ["mos_ss"])
        self.assertEqual(next(iter(c["supply_v"].values())), [1.32])
        self.assertEqual(c["temperature_c"], [27])
        self.assertEqual(c["params"], {"ch_kr": [0.8, 0.8, 0.8], "ch_kc": [1.2, 1.2, 1.2],
                                       "ch_landing_c": [0.0, 22.3e-15, 29.946e-15]})
        self.assertEqual(gen.T16_LANDING_C_F[0], 0.0)  # the control: the grid's own deck
        import pvt_full
        self.assertEqual(pvt_full.check_corners(c, "t16-landing"), [])
        grid = json.loads((HERE / "records/20261205T075053Z-t16-xdp2-grid/report.json").read_text())
        worst = min(grid["corners"], key=lambda k: min(m["margin"] for m in k["measurements"]
                                                      if m["name"].startswith("t16_")))
        self.assertEqual([worst["process"]], [p["name"] for p in c["process"]])
        self.assertEqual(set(worst["supply_v"].values()), set(next(iter(c["supply_v"].values()))))
        self.assertEqual([worst["temperature_c"]], c["temperature_c"])
        self.assertEqual((worst["params"]["ch_kr"], worst["params"]["ch_kc"]), (0.8, 1.2))
        self.assertEqual(worst["params"]["ch_device_load"], 1)

    def test_landing_deck_is_the_physical_branch_plus_one_named_capacitor(self):
        """The landing is added to the grid's physical deck, never folded into a fixture: the
        deck is tb_ch_spread.cir with channel_link.inc replaced by a subcircuit of the same
        name whose line card is that file's ch_device_load=1 branch verbatim, plus one linear
        capacitor at the far pin, so ch_landing_c=0 is the grid's deck. channel_link.inc itself
        is untouched: it is in the cited grids' netlist closures."""
        def cards(path):
            return [line for line in path.read_text().splitlines()
                    if line and not line.startswith("*")]

        deck = cards(HERE / "tb_ch_landing.cir")
        spread = cards(HERE / "tb_ch_spread.cir")
        link = [line for line in deck if line.startswith(("Xch ", "Cland ", ".subckt link", ".ends link"))]
        self.assertEqual(link, [
            ".subckt link txp rxp gnd",
            "Xch txp rxp gnd chan_rlc len_mm=3 kr={ch_kr} kc={ch_kc} cfar=0",
            "Cland rxp gnd {ch_landing_c}",
            ".ends link",
        ])
        self.assertIn(link[1], cards(HERE.parent / "harness/channel_link.inc"))
        rest = lambda lines: [l for l in lines if l not in link and not l.startswith(".param")
                              and "channel_link.inc" not in l]
        self.assertEqual(rest(deck), rest(spread))
        self.assertEqual(deck[-1], ".include tb_body.inc")
        # a top-level .param is the only thing corners.params can target (klt refuses the rest)
        self.assertIn(".param ch_kr=1 ch_kc=1 ch_landing_c=0", deck)
        self.assertNotIn(".include ../harness/channel_link.inc", deck)
        self.assertFalse(any("ch_device_load" in line for line in deck))

    def test_the_landing_values_tie_to_their_sources(self):
        """22.3 fF is the landing's bottom plate by area (DR-0031: 43.0 x 43.2 um^2 at the
        v0.3.0 M3 area coefficient), which with the data RX pad's T-24 maximum is DR-0034's
        "about 108.9 fF"; 29.946 fF is that total less the cell's own reading at the binding
        corner, so the third unit carries 108.9 fF there. Both cell readings are the dc-static
        record's, so neither can be misread here."""
        rec = json.loads((HERE.parent / "dc-static/records/20261205T073331Z/report.json").read_text())
        cap = lambda k, step: next(m["value"] for m in k["measurements"] if m["name"] == f"cap_{step}.t24_cpin_ff")
        landing = gen.T16_LANDING_C_F[1] * 1e15
        self.assertAlmostEqual(landing, 43.0 * 43.2 * 11.994 / 1000, delta=0.05)  # 22.28 fF
        worst = max(cap(k, 10) for k in rec["corners"])
        self.assertAlmostEqual(worst + landing, 108.9, delta=0.05)               # 108.87 fF
        cell = next(k for k in rec["corners"] if k["corner_id"] == "ss/1.320V/27C")
        self.assertEqual((cell["process"], cell["temperature_c"]), ("ss", 27))
        self.assertAlmostEqual(gen.T16_LANDING_C_F[2] * 1e15 + cap(cell, 10), 108.9, delta=0.001)
        self.assertLess(cap(cell, 10), worst)  # the binding corner's cell reads below the maximum

    def test_nominal_and_spread_use_the_same_declared_rx_load(self):
        def cards(path):
            return [line for line in path.read_text().splitlines()
                    if line and not line.startswith("*")]

        nominal = cards(HERE / "tb_ch.cir")
        self.assertEqual(nominal, cards(HERE / "tb_ch_spread.cir"))
        for deck in (nominal, cards(HERE.parent / "clock-path/tb_clock_path.cir")):
            self.assertIn(".param ch_kr=1 ch_kc=1 ch_device_load=0", deck)
            self.assertIn(".include ../harness/channel_link.inc", deck)
        link = cards(HERE.parent / "harness/channel_link.inc")
        self.assertEqual(link[1:-1], [
            ".if (ch_device_load)",
            "Xch txp rxp gnd chan_rlc len_mm=3 kr={ch_kr} kc={ch_kc} cfar=0",
            ".else",
            "Xch txp far gnd chan_rlc len_mm=3 kr={ch_kr} kc={ch_kc} cfar=100f",
            "Epin rxp gnd far gnd 1",
            ".endif",
        ])

    def test_both_tx_drivers_drive_the_channel_side_of_the_esd(self):
        body = (HERE / "tb_body.inc").read_text().splitlines()
        self.assertEqual(body.count("Xtx   din vtx vtx 0 txp vtx 0 aib_tx_data"), 2)
        self.assertEqual(body.count("Xesdt txp txi vtx 0 aib_pad_esd"), 2)
        self.assertEqual(body.count("Xlnk  txp rxp 0 link"), 2)

    def test_skew_edges_pair_the_expected_polarity(self):
        t15, t16 = gen.skew_pairs()
        self.assertEqual(len(t15), 4)
        self.assertEqual(len(t16), 8)
        self.assertTrue(all("TRIG v(dsa)" in c for _, c in t15))
        # T-16 entries are the selection itself (bit index, polarities, crossing counts)
        # plus the card rendered from it (#388).
        self.assertTrue(all("TRIG v(dsa)" in e["card"] for e in t16))
        self.assertTrue(all({"i", "pol", "n", "cpol", "cn"} <= e.keys() for e in t16))


class T01WindowTests(unittest.TestCase):
    """#494: T-01 counts DOUT edges where no crossing can straddle a window boundary.

    The count is a diagnostic since #499 (`T01BitCompareTests` carry the grade). An edge
    launched at bit i crosses DOUT mid-rail at i UI + lag. With the window the records were
    run with, the full period [14, 141) ns, a fall lag of 1.00 ns puts one crossing on each
    boundary and the count reads 65 on lane A.
    """

    # (rise lag, fall lag), launch to DOUT mid-rail crossing, ns. The probed corners span
    # 0.26-1.17 ns, and the slow fall sits on 1 UI at mos_ss / 1.08 V / 27 C, kr = kc = 0.8.
    # A pair is swept only while the two lags stay less than a UI apart, which is what keeps
    # the crossings of a one-UI pulse in order.
    LAGS = tuple((rise, fall) for rise in (0.05, 0.26, 0.5, 0.88, 0.99, 0.9975, 1.0, 1.0025, 1.01, 1.17, 1.3, 1.5)
                 for fall in (0.05, 0.26, 0.5, 0.88, 0.99, 0.9975, 1.0, 1.0025, 1.01, 1.17, 1.3, 1.5)
                 if abs(rise - fall) < 0.95)
    # (sample step ps, offset ps): the tran card caps the step at 5 ps and the solver's grid
    # is not commensurate with a UI
    GRIDS = ((2.5, 0.0), (2.5, 1.0), (2.5, 2.0), (3.0, 0.0), (3.0, 2.0), (5.0, 0.0), (5.0, 2.0))

    @classmethod
    def setUpClass(cls):
        cls.a = gen.stream()
        cls.b = [1 - v for v in cls.a]   # lane B carries the complement

    @staticmethod
    def counted(bits, start, end, rise, fall, step_ps, offset_ps):
        """What the T-01 expression reads: a crossing is seen at the first sample at or after
        it, and counted when that sample lies in [start, end)."""
        seen = lambda c: (offset_ps + step_ps * math.ceil((1000 * c - offset_ps) / step_ps - 1e-9)) / 1000
        return sum(1 for i, pol, _ in gen.transitions(bits)
                   if start <= seen(i + (rise if pol == "rise" else fall)) < end)

    def readings(self, bits, start, end):
        """Every count [start, end) can read over the lag sweep and the sample grids."""
        return {self.counted(bits, start, end, rise, fall, step, offset)
                for rise, fall in self.LAGS for step, offset in self.GRIDS}

    def test_the_expected_count_is_the_stream_s_edge_count_inside_the_window(self):
        start, end, n = gen.edge_lag_window()
        inside = [i for i, _, _ in gen.transitions(self.a) if start <= i * gen.UI_PS / 1000 < end]
        self.assertEqual(n, len(inside))
        # the widest lag-safe window is shorter than the period and sits inside it
        self.assertGreater(start, gen.T0_NS)
        self.assertLess(end, gen.T1_NS)
        for name in ("request_ch_1g.json", "request_ch_spread_1g.json", "request_tc_1g.json",
                     "request_t16_xdp2_screen.json", "request_t16_xdp2_grid.json",
                     "request_t16_landing.json", "request_l1_1g.json"):
            t01 = [m for m in json.loads((HERE / name).read_text())["measurements"] if m["spec_row"] == "T-01"]
            edges = [m for m in t01 if m["name"].startswith("t01_dout_edges_")]
            self.assertEqual([m["name"] for m in edges], ["t01_dout_edges_a", "t01_dout_edges_b"])
            for m in edges:
                t = "tran1.time"
                self.assertIn(f"({t}[1,length({t})-1] ge {start:g}e-9)*({t}[1,length({t})-1] lt {end:g}e-9)",
                              m["expr"])
                self.assertNotIn("limits", m, name)  # a diagnostic since #499: a complement keeps the count

    def test_the_count_holds_on_both_lanes_for_every_lag_and_sample_grid(self):
        start, end, n = gen.edge_lag_window()
        self.assertEqual(self.readings(self.a, start, end), {n})
        self.assertEqual(self.readings(self.b, start, end), {n})

    def test_the_full_period_window_was_not_lag_invariant(self):
        """The defect: the same netlist reads 63, 64 or 65 with a fall lag of one UI. The
        #435 spread run read 65 on lane A and 64 on lane B, whose rise never lags a UI."""
        for bits in (self.a, self.b):
            self.assertLessEqual({63, 64, 65}, self.readings(bits, gen.T0_NS, gen.T1_NS))

    def test_no_wider_window_on_bit_edges_is_lag_invariant(self):
        """Both boundaries bind: moving either one back toward the full period lets a
        crossing land on it. A start guard alone, [16, 141), leaves the fall launched at bit
        140 on the end boundary; an end guard alone, [14, 135), the fall launched at bit 13
        on the start boundary."""
        start, end, _ = gen.edge_lag_window()
        ui = gen.UI_PS / 1000
        wider = [(k * ui, end) for k in range(gen.WARM, int(start / ui))] + \
                [(start, k * ui) for k in range(int(end / ui) + 1, gen.NBITS + 1)]
        self.assertIn((start, gen.T1_NS), wider)
        self.assertIn((gen.T0_NS, end), wider)
        for a, b in wider:
            for bits in (self.a, self.b):
                self.assertGreater(len(self.readings(bits, a, b)), 1, (a, b))

    def test_a_lag_bound_no_bit_edge_clears_is_refused(self):
        bound = gen.T01_LAG_MAX_NS
        gen.T01_LAG_MAX_NS = 8.0   # longer than the pattern's longest run
        try:
            with self.assertRaises(ValueError):
                gen.edge_lag_window()
        finally:
            gen.T01_LAG_MAX_NS = bound


class T09LongestExcursionTests(unittest.TestCase):
    """#501: T-09 bounds each excursion, not the sum of all of them.

    AIB 1.2 sec. 4.2 Table 18: at most 0.4 ns above 0.25 x VOS, per excursion. The bench
    summed them (`.meas ... INTEG` over the window), so two 0.25 ns excursions read 0.5 ns
    against the limit. The longest excursion is now counted on the 2 ps grid `linearize`
    makes: `t09_longest_expr` sorts the zero samples into index order, and the longest run
    of ones is the largest gap between consecutive zeros, less one sample.
    """

    DT_S = gen.TRAN_STEP_PS * 1e-12
    REQUESTS = ("request_ch_1g.json", "request_ch_spread_1g.json", "request_tc_1g.json",
                "request_t16_xdp2_screen.json", "request_t16_xdp2_grid.json", "request_t16_landing.json")

    @staticmethod
    def indicator(excursions):
        """1 at each window sample that lies inside an excursion [(a, b) ns, ...].

        The window is [T0_NS, T1_NS) on the linearized grid, one sample per TRAN_STEP_PS.
        """
        return [int(any(a * 1000 <= t < b * 1000 for a, b in excursions))
                for t in range(gen.T0_NS * 1000, gen.T1_NS * 1000, gen.TRAN_STEP_PS)]

    @classmethod
    def by_scan(cls, bits):
        """The definition: the longest run of consecutive one samples, in seconds."""
        best = run = 0
        for b in bits:
            run = run + 1 if b else 0
            best = max(best, run)
        return best * cls.DT_S

    @classmethod
    def as_expression(cls, bits):
        """What `t09_longest_expr` computes, step by step on the same samples.

        The whole plot is the warm-up zeros, the window, then the zero at the window's end
        (the sample at T1 is outside the window). The key lifts every one above every zero
        and keeps both blocks in index order, so the sorted order lists the zeros first.
        """
        ind = [0] * (gen.T0_NS * 1000 // gen.TRAN_STEP_PS) + bits + [0]
        t = [i * cls.DT_S for i in range(len(ind))]
        order = sorted(range(len(ind)), key=lambda i: ind[i] * (1 + t[-1]) + t[i])
        zeros = math.floor(len(ind) - len(ind) * (sum(ind) / len(ind)) + 0.5)
        return (max(order[k + 1] - order[k] for k in range(zeros - 1)) - 1) * cls.DT_S

    @classmethod
    def cumulative(cls, bits):
        """The retired `.meas ... INTEG` on the same grid: the trapezoid under the indicator."""
        return sum(bits) * cls.DT_S

    def assertDuration(self, got, want, msg=None):
        self.assertAlmostEqual(got, want, delta=1e-18, msg=msg)

    def passes(self, seconds):
        return seconds <= gen.T09_TOD_S

    def test_two_separated_excursions_pass_where_their_sum_failed(self):
        bits = self.indicator([(15.0, 15.25), (16.0, 16.25)])
        self.assertDuration(self.by_scan(bits), 0.25e-9)
        self.assertDuration(self.as_expression(bits), 0.25e-9)
        self.assertTrue(self.passes(self.by_scan(bits)))
        # the defect: the sum of two sub-limit excursions against the per-excursion limit
        self.assertDuration(self.cumulative(bits), 0.5e-9)
        self.assertFalse(self.passes(self.cumulative(bits)))

    def test_one_over_limit_excursion_fails(self):
        bits = self.indicator([(15.0, 15.5)])
        self.assertDuration(self.by_scan(bits), 0.5e-9)
        self.assertDuration(self.as_expression(bits), 0.5e-9)
        self.assertFalse(self.passes(self.by_scan(bits)))

    def test_an_excursion_open_at_the_window_start_counts_its_overlap(self):
        bits = self.indicator([(13.9, 14.1)])
        self.assertDuration(self.by_scan(bits), 0.1e-9)
        self.assertDuration(self.as_expression(bits), 0.1e-9)

    def test_an_excursion_open_at_the_window_end_counts_its_overlap(self):
        bits = self.indicator([(140.8, 141.5)])
        self.assertDuration(self.by_scan(bits), 0.2e-9)
        self.assertDuration(self.as_expression(bits), 0.2e-9)

    def test_no_excursion_is_zero_and_the_whole_window_is_127_ns(self):
        self.assertDuration(self.by_scan(self.indicator([])), 0.0)
        self.assertDuration(self.as_expression(self.indicator([])), 0.0)
        whole = self.indicator([(gen.T0_NS, gen.T1_NS)])
        self.assertDuration(self.by_scan(whole), 127e-9)
        self.assertDuration(self.as_expression(whole), 127e-9)

    def test_one_sample_is_the_resolution(self):
        self.assertDuration(self.by_scan(self.indicator([(15.0, 15.002)])), 2e-12)
        self.assertDuration(self.as_expression(self.indicator([(15.0, 15.002)])), 2e-12)

    def test_the_longest_is_found_wherever_it_sits(self):
        # first, middle and last of a train, with the others shorter
        for train in ([(30.0, 30.45), (20.0, 20.1), (40.0, 40.2)],
                      [(20.0, 20.1), (30.0, 30.45), (40.0, 40.2)],
                      [(20.0, 20.1), (40.0, 40.2), (140.0, 140.45)]):
            bits = self.indicator(train)
            self.assertDuration(self.by_scan(bits), 0.45e-9, train)
            self.assertDuration(self.as_expression(bits), 0.45e-9, train)
            self.assertFalse(self.passes(self.by_scan(bits)), train)

    def test_the_count_agrees_with_the_scan_on_random_patterns(self):
        """Excursions off the grid, adjacent, and one sample wide, at several densities."""
        rng = random.Random(501)
        for density in (0.02, 0.2, 0.5, 0.9):
            for _ in range(25):
                bits = [int(rng.random() < density) for _ in range(3000)]
                self.assertDuration(self.as_expression(bits), self.by_scan(bits), density)

    def test_every_request_grades_the_longest_excursion_at_the_t09_limit(self):
        pins = {"a": "rxa", "b": "rxb", "c": "rxc", "cb": "rxcb"}
        longest = {}
        for name in self.REQUESTS:
            r = json.loads((HERE / name).read_text())
            t09 = {m["name"]: m for m in r["measurements"] if m["spec_row"] == "T-09"}
            self.assertFalse(any("dwell" in n for n in t09), name)   # the cumulative sum is gone
            for lane, pin in pins.items():
                for tag, over in (("over", True), ("under", False)):
                    m = t09[f"t09_longest_{tag}_{lane}"]
                    self.assertEqual((m["unit"], m["limits"], m.get("spice")), ("s", {"max": 0.4e-9}, None))
                    self.assertEqual(m["expr"], gen.t09_longest_expr(pin, gen.RX[lane], over))
                    longest[f"{name}:{tag}:{lane}"] = m["expr"]
            self.assertEqual(len(t09), 16, name)   # four pins: a peak and a longest, both polarities
            # the expression counts on the grid the analysis resamples to
            self.assertIs(r["analysis"]["linearize"], True, name)
            self.assertTrue(r["analysis"]["args"].startswith(f"{gen.TRAN_STEP_PS}p "), name)
        self.assertEqual(len(set(longest.values())), 8)   # four pins, two polarities: one expression each

    def test_the_expression_reads_the_level_inside_the_window_on_the_linearized_plot(self):
        for pin, rx in (("rxa", "vdd_arx"), ("rxc", "vdd_crx")):
            over = gen.t09_longest_expr(pin, rx, True)
            under = gen.t09_longest_expr(pin, rx, False)
            self.assertIn(f"((v({pin})-1.25*v({rx})) gt 0)", over)
            self.assertIn(f"((-0.25*v({rx})-v({pin})) gt 0)", under)
            for e in (over, under):
                # the sample at T0 is inside, the one at T1 outside
                self.assertIn(f"(time ge {gen.T0_NS}e-9-{gen.T09_EDGE_TOL_S:g})", e)
                self.assertIn(f"(time lt {gen.T1_NS}e-9-{gen.T09_EDGE_TOL_S:g})", e)
                self.assertTrue(e.endswith(f"*{gen.TRAN_STEP_PS}e-12"))
                self.assertNotIn(gen.NATIVE_PLOT, e)
                self.assertIn("sortorder(", e)

    def test_every_other_expression_keeps_the_solver_own_points(self):
        """`linearize` makes its resampled copy the current plot, and that copy moves the
        T-18 windows and lowers the RX peaks: every expression that predates #501 must read
        the solver's own plot through its name, or its numbers change."""
        for name in self.REQUESTS:
            r = json.loads((HERE / name).read_text())
            for m in r["measurements"]:
                if "expr" not in m or m["name"].startswith("t09_longest_"):
                    continue
                bare = re.findall(r"(?<![\w.])(v\([^()]*\)|i\([^()]*\)|time)\b", m["expr"])
                self.assertEqual(bare, [], (m["name"], m["expr"]))

    @unittest.skipUnless(shutil.which("ngspice"), "no ngspice installed (CI has none)")
    def test_ngspice_reads_the_longest_excursion_from_the_expression(self):
        """The rendered expression, on the real engine: a 1.0 V supply, so a 1.5 V pulse is
        0.25 above 1.25 V and a -0.5 V pulse 0.25 below -0.25 V."""
        cases = {   # node: (level V, excursions)
            "sep": (1.5, [(15.0, 15.25), (16.0, 16.25)]),
            "one": (1.5, [(15.0, 15.5)]),
            "head": (1.5, [(13.9, 14.1)]),
            "tail": (1.5, [(140.8, 141.5)]),
            "off": (1.5, [(15.001, 15.252), (16.003, 16.251), (17.0, 17.2)]),
            "low": (-0.5, [(15.0, 15.25), (16.0, 16.25)]),
            "nil": (1.5, []),
        }
        lines = ["* T-09 longest-excursion expression on synthetic pins", "Vdd vdd_arx 0 dc 1.0"]
        for node, (level, excursions) in cases.items():
            pts, t0 = [], 0.0
            for a, b in excursions:   # 1 ps ramps that complete on the nominal edge
                pts += [(t0, 0.0), (a - 1e-3, 0.0), (a, level), (b - 1e-3, level), (b, 0.0)]
                t0 = b
            pts.append((float(gen.T1_NS), 0.0))
            pwl, last = [], -1.0
            for t, v in pts:   # strictly increasing times only: ngspice drops the rest
                if t > last:
                    pwl += [f"{t * 1e-9:.17g}", f"{v}"]
                    last = t
            lines += [f"V{node} {node} 0 dc 0 pwl({' '.join(pwl)})", f"R{node} {node} 0 1k"]
        lines += [".control", f"tran {gen.TRAN_STEP_PS}p {gen.T1_NS}n 0 5p", "linearize"]
        for node, (level, _) in cases.items():
            lines += [f"let l_{node} = {gen.t09_longest_expr(node, 'vdd_arx', level > 0)}", f"print l_{node}"]
        lines += ["quit", ".endc", ".end"]
        with tempfile.TemporaryDirectory() as d:
            deck = Path(d) / "t09.cir"
            deck.write_text("\n".join(lines) + "\n")
            run = subprocess.run(["ngspice", "-b", str(deck)], capture_output=True, text=True)
        got = {m.group(1): float(m.group(2))
               for m in re.finditer(r"^l_(\w+) = (\S+)", run.stdout + run.stderr, re.M)}
        self.assertEqual(set(got), set(cases), run.stderr[-2000:])
        for node, (level, excursions) in cases.items():
            with self.subTest(pin=node):
                self.assertAlmostEqual(got[node], self.by_scan(self.indicator(excursions)), delta=1e-15)


class T01BitCompareTests(unittest.TestCase):
    """#499 (DR-0033): T-01 is graded on sampled bits; the edge count is a diagnostic.

    Lane B launches the complement of lane A, so both lanes launch the same 57 edges and a
    count cannot tell a received stream from an inverted one. The grade reads each lane's
    DOUT once per UI of [T0, T1), at a sampling phase, against that lane's own launched
    stream delayed by T01_LATENCY_NS -- the CH requests' `stimulus` reference -- and passes
    when one phase of `gen.t01_phases()` reads every bit of the period correctly on both
    lanes. `errors()` below is what one per-phase expression reads, on an ideal DOUT.
    """

    CH_REQUESTS = ("request_ch_1g.json", "request_ch_spread_1g.json",
                   "request_t16_xdp2_screen.json", "request_t16_xdp2_grid.json",
                   "request_t16_landing.json")
    # launch-to-DOUT-mid-rail lag (rise, fall), ns: the corners probed for #494
    # (records/20261205T111232Z-ch-spread/README.md) and the fastest rise it measured
    LAGS = ((0.47, 1.00), (0.44, 1.15), (0.52, 0.88), (0.26, 0.30))
    GRIDS = T01WindowTests.GRIDS
    EDGE_ONLY = ("sim/channel-eye/records/20261205T112338Z-ch", "sim/channel-eye/records/20261205T111232Z-ch-spread")

    @classmethod
    def setUpClass(cls):
        cls.a = gen.stream()
        cls.b = [1 - v for v in cls.a]

    @staticmethod
    def dout(bits, rise, fall):
        """[(t ns, level)]: the mid-rail crossings of an ideal DOUT carrying `bits`."""
        out, level = [], bits[0]
        for i in range(1, len(bits)):
            if bits[i] != level:
                out.append((i * gen.UI_PS / 1000 + (rise if bits[i] else fall), bits[i]))
                level = bits[i]
        return out

    @staticmethod
    def errors(crossings, reference, phase_ps, step_ps, offset_ps):
        """(bits misread, bits sampled) for one lane at one phase: the sample of bit i is the
        first solver sample at or after i UI + latency + phase, inside [T0, T1); the reference
        holds reference[i] in that slot; DOUT is the level of its last crossing."""
        ui, latency = gen.UI_PS / 1000, gen.T01_LATENCY_NS
        err = samples = 0
        for i, bit in enumerate(reference):
            t = i * ui + latency + phase_ps / 1000
            ts = (offset_ps + step_ps * math.ceil((t * 1000 - offset_ps) / step_ps - 1e-9)) / 1000
            if not gen.T0_NS <= ts < gen.T1_NS:
                continue
            samples += 1
            err += next((lv for tc, lv in reversed(crossings) if tc <= ts), 1 - crossings[0][1]) != bit
        return err, samples

    def per_lane(self, dout_a, dout_b, rise, fall):
        """{(step, offset): [(lane A errors, lane B errors) at each phase]} over every grid.

        The DOUTs carry `dout_a`/`dout_b` -- a lane's launched stream, or its complement --
        and each is read against that lane's own launched stream, the reference.
        """
        out = {}
        for step, offset in self.GRIDS:
            ca, cb = self.dout(dout_a, rise, fall), self.dout(dout_b, rise, fall)
            lanes = []
            for s in gen.t01_phases():
                (ea, na), (eb, nb) = self.errors(ca, self.a, s, step, offset), self.errors(cb, self.b, s, step, offset)
                self.assertEqual((na, nb), (gen.PERIOD, gen.PERIOD), (s, step, offset))
                lanes.append((ea, eb))
            out[step, offset] = lanes
        return out

    @staticmethod
    def grade(per_lane):
        """What `t01_bit_errors` reads: the smallest errors of both lanes over the phases."""
        return min(ea + eb for ea, eb in per_lane)

    def test_correct_reception_on_both_lanes_passes_at_every_probed_lag(self):
        for rise, fall in self.LAGS:
            for grid, lanes in self.per_lane(self.a, self.b, rise, fall).items():
                self.assertEqual(self.grade(lanes), 0, (rise, fall, grid))

    def test_the_open_phases_are_the_dout_eye(self):
        """A phase S is open once every crossing into a bit has landed and none leaving it
        has: lag_max <= latency + S < 1 UI + lag_min. At the narrowest probed corner (0.44,
        1.15) that is a 0.29 ns window, and the grid finds it."""
        rise, fall = self.LAGS[1]
        for (step, offset), lanes in self.per_lane(self.a, self.b, rise, fall).items():
            for s, (ea, eb) in zip(gen.t01_phases(), lanes):
                t, slack = gen.T01_LATENCY_NS + s / 1000, step / 1000
                if max(rise, fall) <= t and t + slack < 1 + min(rise, fall):
                    self.assertEqual((ea, eb), (0, 0), (s, step, offset))
                if t + slack <= max(rise, fall) or t >= 1 + min(rise, fall):
                    self.assertGreater(ea + eb, 0, (s, step, offset))

    def test_either_lane_inverted_fails_while_the_edge_count_stays_at_57(self):
        """The grade DR-0033 asked for: the complement of a stream keeps every edge, so the
        count reads 57 on the inverted lane, yet at every phase where both lanes read
        correctly the inverted lane misreads all 127 bits, and the grade fails."""
        rise, fall = self.LAGS[0]
        start, end, n = gen.edge_lag_window()
        launched = {"a": self.a, "b": self.b}
        correct = self.per_lane(self.a, self.b, rise, fall)
        for lane in ("a", "b"):
            inverted = [1 - v for v in launched[lane]]
            douts = dict(launched, **{lane: inverted})
            k = 0 if lane == "a" else 1
            for grid, lanes in self.per_lane(douts["a"], douts["b"], rise, fall).items():
                open_ = [i for i, (ea, eb) in enumerate(correct[grid]) if ea + eb == 0]
                self.assertTrue(open_, grid)
                self.assertEqual([lanes[i][k] for i in open_], [gen.PERIOD] * len(open_), (lane, grid))
                self.assertGreater(self.grade(lanes), 0, (lane, grid))
                self.assertEqual(T01WindowTests.counted(inverted, start, end, rise, fall, *grid), n)

    def test_a_shut_eye_or_a_lane_two_ui_behind_fails(self):
        """Not vacuous: rise-to-fall over one UI leaves no phase a bit is held through, and a
        lane a whole two UI behind shows the previous bit at every phase."""
        for rise, fall in ((0.30, 1.35), (2.0, 2.0)):
            for grid, lanes in self.per_lane(self.a, self.b, rise, fall).items():
                self.assertGreater(self.grade(lanes), 0, (rise, fall, grid))

    def test_the_sampled_bits_are_one_period(self):
        """One sample per UI of [T0, T1), a UI behind the reference: bits 13-139, the period
        rotated by one bit (bit 13 is its last bit, carried by the cyclic prefix)."""
        first, last = int(gen.T0_NS - gen.T01_LATENCY_NS), int(gen.T1_NS - gen.T01_LATENCY_NS)
        self.assertEqual((last - first, gen.T1_NS - gen.T0_NS), (gen.PERIOD, gen.PERIOD))
        p = gen.prbs7()
        self.assertEqual(self.a[first:last], p[-1:] + p[:-1])

    def test_every_ch_request_grades_t01_on_the_bit_comparison_and_reports_the_edges(self):
        phases = gen.t01_phases()
        names = [f"t01_bit_err_ph{k:02d}" for k in range(len(phases))]
        want = gen.PERIOD * len(phases)
        t = "tran1.time"
        window = f"({t}[1,length({t})-1] ge {gen.T0_NS}e-9)*({t}[1,length({t})-1] lt {gen.T1_NS}e-9)"
        for name in self.CH_REQUESTS:
            req = json.loads((HERE / name).read_text())
            t01 = {m["name"]: m for m in req["measurements"] if m["spec_row"] == "T-01"}
            self.assertEqual(sorted(n for n in t01 if "limits" in t01[n]),
                             ["t01_bit_errors", "t01_samples_compared"], name)
            self.assertEqual(t01["t01_bit_errors"]["limits"], {"max": 0})
            self.assertEqual(t01["t01_samples_compared"]["limits"], {"min": want - 0.5, "max": want + 0.5})
            self.assertEqual([n for n in t01 if n.startswith("t01_bit_err_ph")], names)
            for k, (nm, s) in enumerate(zip(names, phases)):
                e = t01[nm]["expr"]
                gate = f"((({t}*1e12)%1000)[1,length({t})-1] ge {s:g})*((({t}*1e12)%1000)[0,length({t})-2] lt {s:g})"
                for part in (gate, window, *(f"tran1.v({v})" for v in ("douta", "vdd_arx", "expa", "doutb", "vdd_brx", "expb"))):
                    self.assertIn(part, e, (name, nm, part))
                self.assertNotIn("limits", t01[nm])
                other = phases[(k + 1) % len(phases)]
                self.assertNotIn(f"[1,length({t})-1] ge {other:g})", e)
            for nm in names:  # the grade is over every phase, and only over them
                self.assertIn(nm, t01["t01_bit_errors"]["expr"])
                self.assertIn(nm, t01["t01_open_phases"]["expr"])
            self.assertEqual(set(re.findall(r"t01_\w+", t01["t01_bit_errors"]["expr"])), set(names))
            self.assertNotIn("limits", t01["t01_open_phases"])
            self.assertNotIn("limits", t01["t01_dout_edges_a"])
            self.assertNotIn("limits", t01["t01_dout_edges_b"])
            self.assertEqual(req["stimulus"], gen.t01_reference())
        tc = json.loads((HERE / "request_tc_1g.json").read_text())
        self.assertNotIn("stimulus", tc)  # L2 has no channel latency to declare; T-01 stays report-only there
        self.assertFalse([m for m in tc["measurements"] if m["name"].startswith("t01_bit")])

    def test_the_reference_is_each_lane_s_stream_delayed_by_the_latency(self):
        signals = gen.t01_reference()["signals"]
        self.assertEqual([(s["source"], s["node"], s["initial"]) for s in signals],
                         [("Vexpa", "expa", self.a[0]), ("Vexpb", "expb", self.b[0])])
        latency_ps = gen.T01_LATENCY_NS * 1e3
        for s, bits in zip(signals, (self.a, self.b)):
            edges = [i for i in range(1, gen.NBITS) if bits[i] != bits[i - 1] and i * gen.UI_PS + latency_ps < gen.END_PS]
            self.assertEqual([round(e["t_s"] * 1e12, 6) for e in s["events"]], [i * gen.UI_PS + latency_ps for i in edges])
            self.assertEqual([e["level"] for e in s["events"]], [bits[i] for i in edges])
            # klt refuses an edge at or after the transient stop time
            self.assertTrue(all(0 < e["t_s"] < gen.T1_NS * 1e-9 for e in s["events"]))
            self.assertLess(s["rise_s"] * 1e12 + 5, gen.t01_phases()[0])  # settled before the first sample (5 ps step)

            def level_at(t_s):
                held = [e["level"] for e in s["events"] if e["t_s"] + s["rise_s"] <= t_s]
                return held[-1] if held else s["initial"]
            for i in range(int(gen.T0_NS - gen.T01_LATENCY_NS), int(gen.T1_NS - gen.T01_LATENCY_NS)):
                for ph in gen.t01_phases():
                    self.assertEqual(level_at((i * gen.UI_PS + latency_ps + ph) * 1e-12), bits[i], (s["node"], i, ph))

    def test_no_current_t01_evidence_is_an_edge_only_record(self):
        """The evidence map may cite a current T-01 pass only from a record that grades the
        bit comparison. The archived edge-only records on the current cell still read T-01
        `pass` on the two counts, so they are not cited; the row stays not-yet-measured."""
        root, rows = HERE.parent.parent, "rows.json"
        evidence = json.loads((root / "measurements/row-evidence.json").read_text())
        historical = set(evidence["historical_records"])

        def t01_measurements(record):
            path = root / record
            return json.loads((path if path.name == rows else path.parent / rows).read_text())["rows"]["T-01"]["measurements"]
        for entry in evidence["rows"]["T-01"]:
            if entry["record"] not in historical:
                self.assertIn("t01_bit_errors", t01_measurements(entry["record"]), entry["record"])
        for record in self.EDGE_ONLY:  # the guard has teeth
            self.assertNotIn("t01_bit_errors", t01_measurements(f"{record}/{rows}"))


class PostTests(unittest.TestCase):
    def test_all_pass_is_pass(self):
        r = report((("1.200", 27), [meas("a", "T-09", "pass", 0.1, 0.15)]),
                   (("1.080", 125), [meas("a", "T-09", "pass", 0.2, 0.05)]))
        row = post.summarise(r)["T-09"]
        self.assertEqual(row["verdict"], "pass")
        self.assertEqual(row["binding"]["corner"], "mos_tt/1.080V/125C")

    def test_seeded_bad_bound_fails_on_a_named_corner(self):
        r = report((("1.200", 27), [meas("a", "T-18", "pass", 0.2, 0.11)]),
                   (("1.320", -40), [meas("a", "T-18", "fail", 0.05, -0.04)]))
        row = post.summarise(r)["T-18"]
        self.assertEqual(row["verdict"], "fail")
        self.assertEqual(row["binding"]["corner"], "mos_tt/1.320V/-40C")

    def test_error_corner_is_never_a_pass(self):
        r = report((("1.200", 27), [meas("a", "T-26", "error")]))
        self.assertEqual(post.summarise(r)["T-26"]["verdict"], "fail")

    def test_short_corner_collapses_equal_named_rails_with_trailing_unit(self):
        six_rail = ("mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080"
                    "_vdd_crx=1.080_vdd_ctx=1.080V/-40C")
        self.assertEqual(post.short_corner(six_rail), "mos_ff/1.080V/-40C")
        self.assertEqual(post.short_corner("mos_tt/vdd_rx=1.080_vdd_tx=1.080V/-40C"),
                         "mos_tt/1.080V/-40C")
        self.assertEqual(post.short_corner("mos_tt/vdd=1.200V/27C"), "mos_tt/1.200V/27C")

    def test_short_corner_emits_unit_for_unitless_named_rails(self):
        self.assertEqual(post.short_corner("mos_tt/vdd_atx=1.080_vdd_arx=1.080/125C"),
                         "mos_tt/1.080V/125C")
        self.assertEqual(post.short_corner("mos_tt/vdd=1.200/27C"), "mos_tt/1.200V/27C")

    def test_short_corner_labels_differing_rails_mixed(self):
        self.assertEqual(post.short_corner("mos_tt/vdd_atx=1.080_vdd_arx=1.320V/27C"),
                         "mos_tt/mixed/27C")
        self.assertEqual(post.short_corner("mos_tt/vdd_atx=1.080_vdd_arx=1.320/27C"),
                         "mos_tt/mixed/27C")

    def test_short_corner_keeps_bare_supply_segments_verbatim(self):
        self.assertEqual(post.short_corner("tt/1.080V/-40C"), "tt/1.080V/-40C")
        self.assertEqual(post.short_corner("mos_tt/1.080V/-40C/params:ch_kc=1,ch_kr=1,ch_len=3"),
                         "mos_tt/1.080V/-40C/ch_kc=1,ch_kr=1,ch_len=3")
        self.assertEqual(post.short_corner("tt/novdd/27C"), "tt/novdd/27C")

    def test_param_axis_corner_keeps_its_temperature(self):
        """The L1 R/C sweep adds a 4th corner_id segment; the temperature must survive it."""
        cid = ("mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080"
               "_vdd_crx=1.080_vdd_ctx=1.080V/125C/params:kc_l1=0.8,kr_l1=0.8")
        short = post.short_corner(cid)
        self.assertEqual(short, "mos_ss/1.080V/125C/kc_l1=0.8,kr_l1=0.8")
        self.assertIn("125C", short)
        self.assertEqual(post.short_corner("mos_tt/vdd_atx=1.200_vdd_arx=1.200V/-40C"),
                         "mos_tt/1.200V/-40C")

    def test_short_ids_keep_their_params_segment(self):
        """A corner_id of two or fewer PVT segments must not lose its `params:` segment."""
        self.assertEqual(post.short_corner("mos_tt/27C/params:kr=0.8,kc=0.8"), "mos_tt/27C/kr=0.8,kc=0.8")
        self.assertEqual(post.short_corner("mos_tt/params:kr=0.8"), "mos_tt/kr=0.8")
        self.assertEqual(post.short_corner("mos_tt/27C"), "mos_tt/27C")
        self.assertEqual(post.short_corner("mos_tt"), "mos_tt")

    def test_ungraded_row_is_reported_not_passed(self):
        r = report((("1.200", 27), [meas("a", "T-01", "pass", 64.0, None)]))
        self.assertEqual(post.summarise(r)["T-01"]["verdict"], "reported")


class ParamCornerTests(unittest.TestCase):
    """The `corners.params` half: T-12's +-20 % channel R/C spread corners."""

    SPREAD = ((0.8, 0.8), (0.8, 1.2), (1.2, 0.8), (1.2, 1.2))

    PVT = "mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_crx=1.080V/-40C"

    def test_short_corner_keeps_the_temperature_and_names_the_spread_corner(self):
        short = post.short_corner(f"{self.PVT}/params:ch_kc=1.2,ch_kr=0.8")
        self.assertIn("-40C", short, "the temperature must survive the params segment")
        self.assertIn("ch_kc=1.2,ch_kr=0.8", short)
        self.assertEqual(short, "mos_ss/1.080V/-40C/ch_kc=1.2,ch_kr=0.8")

    def test_short_corner_is_unchanged_without_a_params_segment(self):
        self.assertEqual(post.short_corner(self.PVT), "mos_ss/1.080V/-40C")

    def test_no_param_groups_without_the_axis(self):
        r = report((("1.200", 27), [meas("a", "T-18", "pass", 0.2, 0.11)]))
        self.assertEqual(post.param_groups(r), {})

    def test_a_failure_is_reported_against_its_own_spread_corner_only(self):
        """The result T-12 asks for: pass at three spread corners, fail at the fourth."""
        ok = [meas("t18_eye_height_ok_v", "T-18", "pass", 0.20, 0.11)]
        bad = [meas("t18_eye_height_ok_v", "T-18", "fail", 0.05, -0.04)]
        r = spread_report({p: (bad if p == (1.2, 1.2) else ok) for p in self.SPREAD})
        groups = post.param_groups(r)
        self.assertEqual(len(groups), 4)
        for kr, kc in self.SPREAD:
            key = f"ch_kc={kc},ch_kr={kr}"
            row = groups[key]["rows"]["T-18"]
            self.assertEqual(groups[key]["corners"], 1)
            if (kr, kc) == (1.2, 1.2):
                self.assertEqual(row["verdict"], "fail", key)
                self.assertEqual(row["fail"], 1)
                self.assertIn(key, row["binding"]["corner"])
            else:
                self.assertEqual(row["verdict"], "pass", key)
                self.assertEqual(row["fail"], 0)
        # the pooled summary still fails, and names the failing spread corner
        pooled = post.summarise(r)["T-18"]
        self.assertEqual(pooled["verdict"], "fail")
        self.assertIn("ch_kc=1.2,ch_kr=1.2", pooled["binding"]["corner"])

    def test_an_unmeasurable_spread_corner_is_error_never_a_pass(self):
        ok = [meas("t26_energy_per_bit_simulated_j", "T-26", "pass", 6e-13, 4e-13)]
        err = [meas("t26_energy_per_bit_simulated_j", "T-26", "error")]
        r = spread_report({p: (err if p == (0.8, 1.2) else ok) for p in self.SPREAD})
        groups = post.param_groups(r)
        bad = groups["ch_kc=1.2,ch_kr=0.8"]["rows"]["T-26"]
        self.assertEqual(bad["verdict"], "fail")
        self.assertEqual((bad["error"], bad["pass"]), (1, 0))
        self.assertEqual(bad["binding"]["why"], "error")
        self.assertEqual(groups["ch_kc=0.8,ch_kr=0.8"]["rows"]["T-26"]["verdict"], "pass")

    def test_the_grid_splits_evenly_across_the_spread_corners(self):
        """45 PVT corners at each pair: every group must hold its own 45, not 180."""
        ms = [meas("t01_dout_edges_a", "T-01", "pass", 64.0, 0.5)]
        r = {"corners": [
            {"corner_id": f"mos_{p}/vdd_atx={v}V/{tc}C/params:ch_kc={kc},ch_kr={kr}",
             "measurements": ms}
            for p in ("tt", "ss", "ff", "sf", "fs")
            for v in ("1.080", "1.200", "1.320")
            for tc in (-40, 27, 125)
            for kr, kc in self.SPREAD]}
        self.assertEqual(len(r["corners"]), 180)
        groups = post.param_groups(r)
        self.assertEqual(sorted(groups), ["ch_kc=0.8,ch_kr=0.8", "ch_kc=0.8,ch_kr=1.2",
                                          "ch_kc=1.2,ch_kr=0.8", "ch_kc=1.2,ch_kr=1.2"])
        self.assertEqual([g["corners"] for g in groups.values()], [45, 45, 45, 45])


class PostFlagAndRefusalTests(unittest.TestCase):
    """`main`'s flag handling and the empty-summary refusal (#267).

    The fixture is the one measured in that issue: one corner, one graded measurement
    carrying no `spec_row`, whose row only the request declares. So the request is the
    single source `resolve_rows` can reach, and a flag scan that never looked for a
    mistyped `--request` printed `rows: {}` at exit 0 -- which `write_record.py` passes
    through into a committed, append-only record with no verdicts in it.

    These go through a subprocess rather than calling `main` directly, because the exit
    code and the *absence* of JSON on stdout are the contract `sim/harness/batch_record.sh`
    depends on: it redirects stdout into `rows.json` under `set -e`.
    """

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name)
        self.report, self.request = d / "report.json", d / "request.json"
        untagged = {"name": "t18_eye_height_ok_v", "status": "pass", "value": 0.20,
                    "margin": 0.11}
        self.report.write_text(json.dumps({"corners": [
            {"corner_id": "mos_tt/vdd_atx=1.200_vdd_arx=1.200V/27C",
             "measurements": [untagged]}]}))
        self.request.write_text(json.dumps(
            {"measurements": [{"name": "t18_eye_height_ok_v", "spec_row": "T-18"}]}))

    def test_the_good_invocation_still_grades_the_row(self):
        """The control: without it every refusal below could pass for the wrong reason."""
        r = run_post(self.report, "--request", self.request, "--label", "ch")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["label"], "ch")
        self.assertEqual(out["rows"]["T-18"]["verdict"], "pass")

    def test_a_mistyped_request_flag_exits_2_and_prints_no_json(self):
        """#267's measured case: `--requst` exited 0 with every verdict silently gone."""
        r = run_post(self.report, "--requst", self.request, "--label", "ch")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertEqual(r.stdout, "")

    def test_a_mistyped_label_flag_exits_2_rather_than_labelling_null(self):
        r = run_post(self.report, "--request", self.request, "--labl", "ch")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertEqual(r.stdout, "")

    def test_a_value_less_flag_exits_2_rather_than_raising(self):
        r = run_post(self.report, "--request", self.request, "--label")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertEqual(r.stdout, "")
        self.assertNotIn("Traceback", r.stderr)

    def test_no_arguments_exits_2(self):
        r = run_post()
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertEqual(r.stdout, "")

    def test_a_summary_that_grades_nothing_is_refused(self):
        """The same empty `rows`, no typo needed: no source reaches a measurement.

        A new family wired into `batch_record.sh` whose request declares no `spec_row`
        and which is missing its (conditionally appended) `--row-map` lands here.
        """
        r = run_post(self.report, "--label", "ch")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertEqual(r.stdout, "")
        self.assertIn("no measurement reached a spec row", r.stderr)
        # the message names all three sources, so the reader knows which one to supply
        self.assertIn("report-echoed spec_row: 0 of 1 measurement(s)", r.stderr)
        self.assertIn("--request not given", r.stderr)
        self.assertIn("--row-map not given", r.stderr)

    def test_a_prefix_map_alone_is_enough_to_grade_the_row(self):
        """The refusal is about grading nothing, not about `--request` specifically."""
        r = run_post(self.report, "--label", "ch", "--row-map", '{"t18_": "T-18"}')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["rows"]["T-18"]["verdict"], "pass")

    def test_a_malformed_row_map_exits_2_rather_than_raising(self):
        for bad in ("{", "[]", '{"t18_": 18}', '{"t18_": ["T-18", 7]}'):
            with self.subTest(row_map=bad):
                r = run_post(self.report, "--request", self.request, "--row-map", bad)
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertEqual(r.stdout, "")
                self.assertNotIn("Traceback", r.stderr)

    # --- the esd-diode leg (#281): a request that declares no measurements at all --------

    def write_ungraded_request(self, **extra):
        self.request.write_text(json.dumps(dict(extra) or {"netlist": "tb_esd_diode.cir"}))

    def test_a_request_without_measurements_is_refused_not_raising(self):
        """Wall 1 of #281: `req["measurements"]` raised KeyError before any refusal could.

        request_esd_diode.json has no top-level `measurements` key at all, so the
        comprehension that reads it must treat the key as declaring no row -- and
        still refuse (#267), having printed no traceback and no JSON.
        """
        self.write_ungraded_request()
        r = run_post(self.report, "--request", self.request, "--label", "esd-diode")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertEqual(r.stdout, "")
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("no measurement reached a spec row", r.stderr)
        self.assertIn("request-declared spec_row: 0 name(s)", r.stderr)

    def test_allow_empty_rows_writes_the_ungraded_summary(self):
        """The opt-out a leg states for itself: ungraded by construction, exit 0, `rows: {}`.

        This is dc-static's esd-diode arm only; nothing about the emptiness itself
        may select this path.
        """
        self.write_ungraded_request()
        r = run_post(self.report, "--request", self.request, "--label", "esd-diode",
                     "--allow-empty-rows")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["label"], "esd-diode")
        self.assertEqual(out["rows"], {})

    def test_an_empty_measurements_list_is_the_same_as_none(self):
        self.write_ungraded_request(measurements=[])
        r = run_post(self.report, "--request", self.request, "--allow-empty-rows")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["rows"], {})
        r = run_post(self.report, "--request", self.request)
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertEqual(r.stdout, "")

    def test_measurements_without_a_spec_row_still_refuse_without_the_flag(self):
        """A request that HAS measurements, none declaring a row: not the opt-out case."""
        self.request.write_text(json.dumps(
            {"measurements": [{"name": "t18_eye_height_ok_v"}]}))
        r = run_post(self.report, "--request", self.request)
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertEqual(r.stdout, "")
        self.assertIn("request-declared spec_row: 0 name(s)", r.stderr)

    def test_allow_empty_rows_is_a_no_op_when_something_grades(self):
        """The flag permits an empty `rows`; it must not force one."""
        r = run_post(self.report, "--allow-empty-rows", "--row-map", '{"t18_": "T-18"}')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["rows"]["T-18"]["verdict"], "pass")

    def test_a_misspelled_allow_empty_rows_exits_2_under_strict_flag_parsing(self):
        self.write_ungraded_request()
        r = run_post(self.report, "--request", self.request, "--alow-empty-rows")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertEqual(r.stdout, "")
        self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
