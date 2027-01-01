#!/usr/bin/env python3
"""Self-tests of the sim and generator infrastructure: the one PVT-FULL corner
table, the shared write-or-check helper, the Monte Carlo negative-control
benches derived from their nominal ones, the per-corner reading's check of
`klt sim`'s native sigma windows, and the clock-path structure check.

Stdlib only; PDK-free. Run alone: python3 -I scripts/ci/test_sim_infra.py
python3 -I drops this directory from sys.path, hence the insert below (the
check_record_not_ignored.py idiom).
"""
import contextlib
import gzip
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import manifest_pins  # noqa: E402  (the one digest formula, #283)
from _checker_test_helpers import HERE, REPO, run  # noqa: E402

CORNERS = HERE / "check_corner_bundles.py"
HOSTPATHS = HERE / "check_no_host_paths.py"


class HostPathTests(unittest.TestCase):
    """check_no_host_paths.py: a host path in a committed record fails, a baselined one passes."""

    def tree(self, root, doc, gz=True):
        import gzip
        d = root / "sim/fam/records/20260101T000000Z"
        d.mkdir(parents=True)
        if gz:
            (d / "report.json.gz").write_bytes(gzip.compress(json.dumps(doc).encode()))
        else:
            (d / "report.json").write_text(json.dumps(doc))
        return d

    def check(self, root, baseline=()):
        b = root / "baseline.json"
        b.write_text(json.dumps({"files": list(baseline)}))
        return run(HOSTPATHS, "--root", root, "--baseline", b)

    def test_the_repository_passes_today(self):
        self.assertEqual(run(HOSTPATHS).returncode, 0)

    def test_a_clean_record_passes(self):
        with tempfile.TemporaryDirectory() as t:
            self.tree(Path(t), {"environment": {"ngspice_binary": "/usr/local/bin/ngspice",
                                                "scratch": "/tmp/x/y.json"}})
            self.assertEqual(self.check(Path(t)).returncode, 0)

    def test_a_host_path_fails_naming_file_and_json_path(self):
        for gz in (True, False):
            with tempfile.TemporaryDirectory() as t:
                self.tree(Path(t), {"environment": {"c": [{"client_ngspice_binary": "/home/u/.local/bin/ngspice"}]}}, gz)
                r = self.check(Path(t))
                self.assertEqual(r.returncode, 1)
                self.assertIn("/environment/c/0/client_ngspice_binary", r.stderr)
                self.assertIn("records/20260101T000000Z/report.json", r.stderr)

    def test_a_macos_home_path_fails_too(self):
        with tempfile.TemporaryDirectory() as t:
            self.tree(Path(t), {"p": "/Users/dev/pdk/x.lib"})
            self.assertEqual(self.check(Path(t)).returncode, 1)

    def test_a_baselined_offender_passes_and_a_stale_entry_fails(self):
        with tempfile.TemporaryDirectory() as t:
            self.tree(Path(t), {"p": "/home/u/x/y"})
            rel = "sim/fam/records/20260101T000000Z/report.json.gz"
            self.assertEqual(self.check(Path(t), [rel]).returncode, 0)
            self.assertEqual(self.check(Path(t), [rel, "sim/fam/records/gone/report.json.gz"]).returncode, 1)

    def test_every_record_writer_outside_batch_record_reaches_the_scrub(self):
        """The writers that bypass batch_record.sh must call --scrub-only (#437)."""
        for rel in ("layout/pex/run_pex.sh", "sim/mc/README.md", "sim/mc/capture_window/run_t19.sh"):
            self.assertIn("write_record.py", (REPO / rel).read_text(), rel)
            self.assertIn("--scrub-only", (REPO / rel).read_text(), rel)


class CornerBundleTests(unittest.TestCase):
    """Every committed request under sim/ or layout/ agrees with the PVT-FULL table."""

    def bundle(self, corner, res, dio):
        return {"name": corner, "sections": [
            {"lib": "libs.tech/ngspice/models/cornerMOSlv.lib", "section": "mos_" + corner},
            {"lib": "libs.tech/ngspice/models/cornerRES.lib", "section": res},
            {"lib": "libs.tech/ngspice/models/cornerDIO.lib", "section": dio}]}

    def check(self, corners):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "sim/fam").mkdir(parents=True)
            (root / "sim/fam/request.json").write_text(json.dumps({"corners": corners}))
            return run(CORNERS, "--root", root).returncode

    def grid(self, *bundles, supply=None, temps=None):
        return {"process": list(bundles),
                "supply_v": {"vddio": supply or [1.08, 1.2, 1.32]},
                "temperature_c": temps or [-40, 27, 125]}

    def test_the_repo_conforms(self):
        self.assertEqual(run(CORNERS, "--root", REPO).returncode, 0)

    def test_matching_bundle_passes(self):
        self.assertEqual(self.check(self.grid(self.bundle("ss", "res_wcs", "dio_ss"))), 0)

    def test_reduced_grid_passes(self):
        self.assertEqual(self.check(self.grid(self.bundle("tt", "res_typ", "dio_tt"),
                                              supply=[1.2], temps=[27])), 0)

    def test_held_diode_section_fails(self):
        # the drift of #184: dio_tt kept at a slow/fast MOS corner
        self.assertNotEqual(self.check(self.grid(self.bundle("ss", "res_wcs", "dio_tt"))), 0)
        self.assertNotEqual(self.check(self.grid(self.bundle("ff", "res_bcs", "dio_tt"))), 0)

    def test_wrong_resistor_section_fails(self):
        self.assertNotEqual(self.check(self.grid(self.bundle("ss", "res_typ", "dio_ss"))), 0)

    def test_missing_diode_section_fails(self):
        b = self.bundle("ss", "res_wcs", "dio_ss")
        del b["sections"][2]
        self.assertNotEqual(self.check(self.grid(b)), 0)

    def test_off_grid_supply_or_temperature_fails(self):
        good = self.bundle("tt", "res_typ", "dio_tt")
        self.assertNotEqual(self.check(self.grid(good, supply=[1.0, 1.2, 1.32])), 0)
        self.assertNotEqual(self.check(self.grid(good, temps=[-40, 25, 125])), 0)

    def test_records_are_not_checked(self):
        # append-only evidence keeps the request it ran with
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            d = root / "sim/fam/records/20260101T000000Z"
            d.mkdir(parents=True)
            (d / "request.json").write_text(json.dumps(
                {"corners": self.grid(self.bundle("ss", "res_wcs", "dio_tt"))}))
            self.assertEqual(run(CORNERS, "--root", root).returncode, 0)

    def test_layout_requests_are_checked(self):
        # #81: the item 7 pex benches carry the same corner object as item 5's,
        # so a held dio_tt there is the same #184 defect in a second tree.
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "layout/pex/benches").mkdir(parents=True)
            (root / "layout/pex/benches/request_dc_static_top.json").write_text(json.dumps(
                {"corners": self.grid(self.bundle("ss", "res_wcs", "dio_tt"))}))
            r = run(CORNERS, "--root", root)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("dio_tt", r.stdout + r.stderr)

    def test_layout_records_are_not_checked(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            d = root / "layout/pex/records/20260101T000000Z"
            d.mkdir(parents=True)
            (d / "request_dc_static_top.json").write_text(json.dumps(
                {"corners": self.grid(self.bundle("ss", "res_wcs", "dio_tt"))}))
            self.assertEqual(run(CORNERS, "--root", root).returncode, 0)

    def test_no_request_tree_at_all_is_an_error(self):
        # a root with neither sim/ nor layout/ is a mis-invocation, not a pass
        with tempfile.TemporaryDirectory() as t:
            self.assertNotEqual(run(CORNERS, "--root", Path(t)).returncode, 0)

    def test_unparseable_json_is_reported_not_skipped(self):
        # a malformed request must not pass the check unexamined
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "sim/fam").mkdir(parents=True)
            (root / "sim/fam/request.json").write_text("{not json")
            r = run(CORNERS, "--root", root)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("not readable as JSON", r.stdout + r.stderr)


class PvtFullTableTests(unittest.TestCase):
    """The shared table emits both request shapes the benches use."""

    def setUp(self):
        sys.path.insert(0, str(REPO / "sim"))
        import pvt_full
        self.pvt = pvt_full

    def test_45_unit_grid(self):
        c = self.pvt.corners(["vddio"])
        units = len(c["process"]) * len(c["supply_v"]["vddio"]) * len(c["temperature_c"])
        self.assertEqual(units, self.pvt.N_UNITS)
        self.assertEqual(units, 45)

    def test_inline_shape_is_the_transient_bench_shape(self):
        e = self.pvt.process()[1]
        self.assertEqual(e["name"], "mos_ss")
        self.assertEqual(e["sections"][0], "mos_ss")
        self.assertEqual([s["section"] for s in e["sections"][1:]], ["res_wcs", "dio_ss"])

    def test_explicit_mismatch_shape_is_the_monte_carlo_shape(self):
        e = self.pvt.process(style="explicit", mismatch=True)[1]
        self.assertEqual(e["name"], "ss")
        self.assertEqual(e["sections"][0], {"lib": self.pvt.LIB_MOS, "section": "mos_ss_mismatch"})
        self.assertEqual([s["section"] for s in e["sections"][1:]], ["res_wcs", "dio_ss"])

    def test_pair_skew_resistor_mismatch_requests(self):
        sys.path.insert(0, str(REPO / "sim/mc"))
        import gen_mc
        files = gen_mc.outputs()
        for row in ("t15", "t16"):
            with self.subTest(row=row):
                expected = json.loads(files[gen_mc.HERE / f"request_{row}.json"])
                for corner in expected["corners"]["process"]:
                    corner["sections"][1]["section"] += "_mismatch"
                actual = json.loads(files[gen_mc.HERE / f"request_{row}_rmm.json"])
                self.assertEqual(actual, expected)
                self.assertEqual(self.pvt.check_corners(actual["corners"]), [])

    def test_mismatch_sections_must_match_family_and_corner(self):
        grid = self.pvt.corners(["vddio"], mismatch=True, res_mismatch=True, only=("ss",))
        sections = grid["process"][0]["sections"]
        sections[1]["section"] = "res_typ_mismatch"
        self.assertTrue(self.pvt.check_corners(grid))
        sections[1]["section"] = "res_wcs_mismatch"
        sections[2]["section"] = "dio_ss_mismatch"
        self.assertTrue(self.pvt.check_corners(grid))
        with self.assertRaises(ValueError):
            self.pvt.process(stat=True, res_mismatch=True)

    def test_diode_follows_the_mos_corner(self):
        # sim/README.md: the resistor and diode sections follow the MOS corner
        self.assertEqual({c: d for c, (_, d) in self.pvt.PROCESS.items()},
                         {"tt": "dio_tt", "ss": "dio_ss", "ff": "dio_ff",
                          "sf": "dio_tt", "fs": "dio_tt"})
    def test_only_shape_restricts_the_grid(self):
        self.assertEqual([e["name"] for e in self.pvt.process(only=("tt",))], ["mos_tt"])

    def test_unknown_style_is_refused(self):
        with self.assertRaises(ValueError):
            self.pvt.process(style="sections")


class T15CoverageBreakEvenTests(unittest.TestCase):
    """The T-15 coverage summary's break-even process sigma (DR-0038): the quadrature
    margin is zero at that sigma, and the tolerance the README quotes is read off the
    committed reports rather than stated."""

    def setUp(self):
        sys.path.insert(0, str(REPO / "sim" / "mc"))
        import summarize_t15_coverage
        self.s = summarize_t15_coverage

    def test_a_point_without_spread_tolerates_the_limit_over_k(self):
        self.assertAlmostEqual(self.s.break_even(0.0, 0.0), self.s.LIMIT_PS / self.s.SIGMA)

    def test_process_probes_name_the_pinned_pdk(self):
        pdk_tag = json.loads((REPO / "sim" / "pdk.json").read_text())["release_tag"]
        for bench in ("probe_gauss_semantics.cir", "probe_muew_frozen.cir", "probe_rppd_mismatch.cir"):
            with self.subTest(bench=bench):
                source = (REPO / "sim" / "mc" / bench).read_text()
                self.assertIn(
                    f"IHP-Open-PDK {pdk_tag} (sim/pdk.json)", source,
                    "Recheck the PDK sampling expressions and replay the probe before updating its pin.",
                )

    def test_the_quadrature_margin_is_zero_at_the_break_even_sigma(self):
        import math
        mu, sd, s_star = 9.95, 3.93, self.s.break_even(9.95, 3.93)
        self.assertAlmostEqual(self.s.margin(mu, math.hypot(sd, s_star)), 0.0)
        self.assertLess(self.s.margin(mu, math.hypot(sd, s_star * 1.01)), 0.0)
        self.assertGreater(self.s.margin(mu, math.hypot(sd, s_star * 0.99)), 0.0)

    def test_a_point_the_mismatch_sigma_already_fails_has_no_tolerance(self):
        self.assertEqual(self.s.break_even(0.0, self.s.LIMIT_PS / self.s.SIGMA + 1.0), 0.0)

    def test_a_mean_that_has_used_the_budget_has_no_tolerance_at_either_sign(self):
        for mu in (74.0, -74.0, 60.0, -60.0):
            self.assertEqual(self.s.break_even(mu, 0.0), 0.0)
            self.assertEqual(self.s.break_even(mu, 3.0), 0.0)
            self.assertLess(self.s.margin(mu, 0.0), 1e-9)
        # the same through the 95 % bound, and through combined(): the failing corner surfaces
        self.assertEqual(self.s.break_even(130.0, self.s.sd_ub95(20, 1.0)), 0.0)
        for mu in (130.0, -130.0):
            proc, arr = self._reports(proc_sd=2.0, arr={("tt", 3.0), ("ss", 1.0)}, mu=mu)
            r = self.s.combined(proc, arr)["t15_x_ps"]
            self.assertEqual(r["min_break_even_process_sigma_ps"], 0.0)
            self.assertEqual(r["min_break_even_ub95_process_sigma_ps"], 0.0)
            self.assertEqual(r["min_break_even_ratio"], 0.0)
            self.assertLess(r["min_margin_7sigma_rss_ps"], 0.0)

    @staticmethod
    def _reports(proc_sd, arr, mu=10.0, n=20, pvt="vdd_core=1.080/27C"):
        def rep(rows):
            return {"measurements": [{"name": "t15_x_ps", "monte_carlo": {"by_corner": [
                {"corner_id": f"{c}/{pvt}", "n": n, "mean": mu, "stddev": sd}
                for c, sd in rows]}}]}
        return rep([("tt", proc_sd)]), rep(sorted(arr))

    def test_an_unavailable_ratio_keeps_the_rest_of_the_summary(self):
        # zero process sigma: ratios unavailable, ps tolerances and margins still reported
        proc, arr = self._reports(proc_sd=0.0, arr={("tt", 3.0), ("ss", 4.0)})
        r = self.s.combined(proc, arr)["t15_x_ps"]
        self.assertIsNone(r["min_break_even_ratio"])
        self.assertIsNone(r["min_break_even_ub95_ratio"])
        self.assertIsNone(r["min_break_even_ratio_at"])
        self.assertGreater(r["min_break_even_process_sigma_ps"], 0.0)
        self.assertIsNotNone(r["min_margin_7sigma_rss_ps"])
        self.assertEqual(r["ss_over_tt_mismatch_sigma_ratio"], [1.33, 1.33])
        # zero tt mismatch sigma: that pair drops out; with no other pair the range is null
        proc, arr = self._reports(proc_sd=2.0, arr={("tt", 0.0), ("ss", 4.0)})
        r = self.s.combined(proc, arr)["t15_x_ps"]
        self.assertIsNone(r["ss_over_tt_mismatch_sigma_ratio"])
        self.assertGreater(r["min_break_even_ratio"], 0.0)
        # no ss row at all (tt only): no pair, no crash
        proc, arr = self._reports(proc_sd=2.0, arr={("tt", 3.0)})
        r = self.s.combined(proc, arr)["t15_x_ps"]
        self.assertIsNone(r["ss_over_tt_mismatch_sigma_ratio"])
        self.assertGreater(r["min_break_even_ratio"], 0.0)

    def test_a_point_without_a_ratio_does_not_hide_one_with_a_ratio(self):
        # two PVT points, zero process sigma at one: the other still sets the minimum ratio
        proc = {"measurements": [{"name": "t15_x_ps", "monte_carlo": {"by_corner": [
            {"corner_id": "tt/a=1/27C", "n": 100, "mean": 0.0, "stddev": 0.0},
            {"corner_id": "tt/a=1/125C", "n": 100, "mean": 0.0, "stddev": 2.0}]}}]}
        arr = {"measurements": [{"name": "t15_x_ps", "monte_carlo": {"by_corner": [
            {"corner_id": "tt/a=1/27C", "n": 20, "mean": 10.0, "stddev": 3.0},
            {"corner_id": "tt/a=1/125C", "n": 20, "mean": 10.0, "stddev": 3.0}]}}]}
        r = self.s.combined(proc, arr)["t15_x_ps"]
        self.assertEqual(r["min_break_even_ratio_at"], "tt 1V 125C")

    def test_the_committed_records_carry_the_documented_tolerance(self):
        proc = self.s.load(self.s.HERE / self.s.RECORDS[0])
        arr = self.s.load(self.s.HERE / self.s.RECORDS[1])
        combined = self.s.combined(proc, arr)
        for pair in combined.values():
            self.assertGreater(pair["min_break_even_ratio"], 1.0)
        rr, rf, rf2 = combined["t15_rr_ps"], combined["t15_rf_ps"], combined["t15_rf2_ps"]
        self.assertEqual((rr["min_margin_7sigma_rss_ps"], rr["at"]), (15.29, "ss 1.080V -40C"))
        self.assertEqual((rr["min_break_even_process_sigma_ps"], rr["min_break_even_ratio"]),
                         (6.32, 2.18))
        self.assertEqual(rf["min_break_even_ratio_at"], "ss 1.080V -40C")
        self.assertEqual(rf2["min_break_even_process_sigma_at"], "ss 1.080V 125C")
        self.assertEqual(min(p["min_break_even_ratio"] for p in combined.values()),
                         rf["min_break_even_ratio"])
        self.assertEqual(rf["min_break_even_ratio"], 2.16)
        self.assertEqual(min(p["min_break_even_process_sigma_ps"] for p in combined.values()),
                         rf2["min_break_even_process_sigma_ps"])
        self.assertEqual(rf2["min_break_even_process_sigma_ps"], 5.81)
        # At the one-sided 95 % sigma the tolerance shrinks to rise/rise's 3.78 ps / 1.30x, and
        # rise/rise's own ss/tt mismatch-sigma ratio (1.52) is above that 1.30x.
        self.assertEqual((rr["min_break_even_ub95_process_sigma_ps"],
                          rr["min_break_even_ub95_ratio"]), (3.78, 1.30))
        self.assertEqual(rr["min_break_even_ub95_ratio_at"], "ss 1.080V -40C")
        self.assertEqual(rr["ss_over_tt_mismatch_sigma_ratio"], [0.92, 1.52])
        self.assertGreater(rr["ss_over_tt_mismatch_sigma_ratio"][1],
                           rr["min_break_even_ub95_ratio"])


class CornerConfidenceTests(unittest.TestCase):
    def test_one_sided_normal_model_bounds(self):
        sys.path.insert(0, str(REPO / "sim/mc"))
        from gen_per_corner import sigma_lower_95

        # Reference roots of scipy.stats.nct.cdf(sqrt(n)*d, n-1, sqrt(n)*L) = 0.95.
        for n, distance, expected in [(20, 5.0, 3.595673468), (40, 6.0, 4.839080527),
                                      (20, -3.0, -3.855711492), (20, 0.0, -0.367800452)]:
            with self.subTest(n=n, distance=distance):
                self.assertAlmostEqual(sigma_lower_95(distance, n), expected, places=7)


class WriteOrCheckHelperTests(unittest.TestCase):
    """sim/gen_common.py is the one write-or-check implementation the generators share (#227)."""

    def setUp(self):
        sys.path.insert(0, str(REPO / "sim"))
        import gen_common
        self.gc = gen_common

    def test_write_creates_parent_directories(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            rc = self.gc.write_or_check({"neg/a.txt": "x\n", "b.txt": "y\n"}, [], base=base)
            self.assertEqual(rc, 0)
            self.assertEqual((base / "neg/a.txt").read_text(), "x\n")
            self.assertEqual((base / "b.txt").read_text(), "y\n")

    def test_an_absolute_output_path_needs_no_base(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "sub" / "a.txt"
            self.assertEqual(self.gc.write_or_check({p: "x\n"}, []), 0)
            self.assertEqual(p.read_text(), "x\n")

    def test_check_is_quiet_and_zero_when_every_file_is_fresh(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            self.gc.write_or_check({"a.txt": "x\n"}, [], base=base)
            err, out = io.StringIO(), io.StringIO()
            with contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
                rc = self.gc.write_or_check({"a.txt": "x\n"}, ["--check"], base=base)
            self.assertEqual(rc, 0)
            self.assertEqual(err.getvalue() + out.getvalue(), "")

    def test_check_names_each_stale_file_on_stderr_and_returns_1(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            self.gc.write_or_check({"a.txt": "x\n", "b.txt": "y\n"}, [], base=base)
            (base / "a.txt").write_text("edited\n")          # content drift
            (base / "b.txt").unlink()                        # missing entirely
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc = self.gc.write_or_check({"a.txt": "x\n", "b.txt": "y\n"}, ["--check"], base=base)
            self.assertEqual(rc, 1)
            self.assertEqual(err.getvalue().count("STALE:"), 2)
            self.assertIn("a.txt", err.getvalue())
            self.assertIn("b.txt", err.getvalue())

    def test_check_writes_nothing(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            with contextlib.redirect_stderr(io.StringIO()):
                rc = self.gc.write_or_check({"a.txt": "x\n"}, ["--check"], base=base)
            self.assertEqual(rc, 1)
            self.assertFalse((base / "a.txt").exists())

    def test_a_stale_file_under_the_repo_is_named_relative_to_it(self):
        # --check writes nothing, so naming a path that does not exist is safe here.
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = self.gc.write_or_check({"no_such_generated_file": "x"}, ["--check"], base=REPO / "sim")
        self.assertEqual(rc, 1)
        self.assertIn("STALE: sim/no_such_generated_file", err.getvalue())

    def test_an_unknown_flag_exits_2_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            with contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as cm:
                    self.gc.write_or_check({"a.txt": "x\n"}, ["--chek"], base=base)
            self.assertEqual(cm.exception.code, 2)
            self.assertFalse((base / "a.txt").exists())

    def test_a_relative_output_without_a_base_is_refused(self):
        with self.assertRaises(ValueError):
            self.gc.write_or_check({"a.txt": "x\n"}, [])

    def test_seed_substitutes_an_anchor_that_matches_exactly_once(self):
        self.assertEqual(self.gc.seed("a b c", "b", "B", "what"), "a B c")

    def test_seed_substitutes_every_match_of_an_anchor_with_the_expected_count(self):
        self.assertEqual(self.gc.seed("a b b", "b", "B", "what", expected=2), "a B B")

    def test_seed_refuses_one_match_where_two_are_expected(self):
        with self.assertRaises(SystemExit) as cm:
            self.gc.seed("a b c", "b", "B", "what", expected=2)
        self.assertIn("matched 1 times", str(cm.exception))
        self.assertIn("expected 2", str(cm.exception))

    def test_seed_refuses_an_anchor_that_does_not_match_once(self):
        for text, anchor, n in (("a b c", "zz", 0), ("a b b", "b", 2)):
            with self.assertRaises(SystemExit) as cm:
                self.gc.seed(text, anchor, "X", "what")
            self.assertIn(f"matched {n} times", str(cm.exception))
            self.assertIn("what", str(cm.exception))

    # -- the shared PWL builders (#256) --------------------------------------

    def test_pwl_writes_picosecond_times_in_seconds(self):
        self.assertEqual(self.gc.pwl([(0, 0), (500, 1)]), "0 0 5e-10 1")

    def test_level_pwl_ramps_each_edge_over_tr_and_holds_to_the_end(self):
        # One edge to 1 at 500 ps, a 100 ps ramp, a 2000 ps stimulus.
        self.assertEqual(self.gc.level_pwl([(500, 1)], 100, 2000),
                         [(0, 0), (500, 0), (600, 1), (2000, 1)])

    def test_level_pwl_starts_from_init(self):
        self.assertEqual(self.gc.level_pwl([(500, 0)], 100, 2000, init=1),
                         [(0, 1), (500, 1), (600, 0), (2000, 0)])

    def test_level_pwl_holds_a_flat_level_across_the_whole_span(self):
        self.assertEqual(self.gc.level_pwl([], 100, 2000, init=1), [(0, 1), (2000, 1)])

    def test_level_pwl_ramp_width_is_the_tr_that_was_passed(self):
        # The parameter is why one helper can serve stimuli with different ramps.
        for tr in (50, 100, 250):
            self.assertEqual(self.gc.level_pwl([(500, 1)], tr, 2000)[2], (500 + tr, 1))


class ClockPinCapacitanceTests(unittest.TestCase):
    """Each T-24 clock reading must excite and meter its own pad at all three biases."""

    def test_clock_pin_probes(self):
        bench = REPO / "sim/dc-static"
        for filename in ("request.json", "request_t24_neg.json"):
            request = json.loads((bench / filename).read_text())
            steps = {step["name"]: step for step in request["analysis_steps"]}
            for pin in ("clk", "clkb"):
                for tag, bias in (("0", 0), ("5", 0.5), ("10", 1)):
                    with self.subTest(request=filename, pin=pin, bias=bias):
                        step = steps[f"cap_{pin}_{tag}"]
                        self.assertEqual(step["alter"], {"Vpf": bias, f"Vac{pin}.ac": 1})
                        measurement, = step["measurements"]
                        self.assertEqual(measurement["name"], f"t24_{pin}_cpin_ff")
                        self.assertIn(f"i(vac{pin})", measurement["expr"].lower())
                        self.assertEqual(measurement["limits"], {"max": 100})


class LaneControlBenchTests(unittest.TestCase):
    """sim/mc/gen_mc.py derives the T-15 / T-16 negative controls from their nominal benches (#506).

    Through 2707563 each control was a second hand-edited copy, so a stimulus edit that
    reached the nominal and missed the control could move the yield comparison by something
    other than the seeded defect, and nothing reported the control stale.
    """

    EDIT_TAG = " ; stimulus edited"

    def stimulus_edit(self, row: str) -> tuple:
        """`(old, new)` for the `Vpa` card the row's nominal bench carries now: `new` is `old`
        with a tag appended, so the edit follows whatever waveform the nominal is given."""
        text = (self.mc.HERE / self.mc.ROWS[row]["netlist"]).read_text()
        cards = [ln + "\n" for ln in text.splitlines() if ln.startswith("Vpa ")]
        self.assertEqual(len(cards), 1, row)
        return cards[0], cards[0].rstrip("\n") + self.EDIT_TAG + "\n"

    def setUp(self):
        sys.path.insert(0, str(REPO / "sim/mc"))
        import gen_mc
        self.mc = gen_mc

    def scratch(self, root: Path, **edits: tuple) -> Path:
        """The nominal T-15 / T-16 benches copied into `root`, each `edits[row]` a tuple of
        `(old, new)` substitutions applied once; `root` stands in as gen_mc.HERE."""
        for row in self.mc.LANE_CTL:
            text = (self.mc.HERE / self.mc.ROWS[row]["netlist"]).read_text()
            for old, new in edits.get(row, ()):
                self.assertEqual(text.count(old), 1, old)
                text = text.replace(old, new)
            (root / self.mc.ROWS[row]["netlist"]).write_text(text)
        return root

    def test_the_committed_controls_are_what_the_generator_derives(self):
        for row in self.mc.LANE_CTL:
            committed = (self.mc.HERE / self.mc.ROWS[row]["ctl_netlist"]).read_text()
            self.assertEqual(self.mc.lane_ctl(row), committed, row)

    def test_a_stimulus_edit_in_the_nominal_reaches_the_control(self):
        edits = {row: self.stimulus_edit(row) for row in self.mc.LANE_CTL}
        with tempfile.TemporaryDirectory() as t:
            here = self.scratch(Path(t), **{row: (edit,) for row, edit in edits.items()})
            with mock.patch.object(self.mc, "HERE", here):
                for row in self.mc.LANE_CTL:
                    with self.subTest(row=row):
                        old, new = edits[row]
                        ctl = self.mc.lane_ctl(row)
                        self.assertIn(new, ctl)
                        self.assertNotIn(old, ctl)
                        defect, lane = self.mc.LANE_CTL[row]
                        first = ctl.splitlines()[0]
                        self.assertTrue(first.startswith(f"* {self.mc.ROWS[row]['ctl_netlist']} -- "), first)
                        self.assertTrue(first.endswith(f"; NEGATIVE CONTROL: {defect}"), first)
                        self.assertIn(".include edge_lane_deg.inc\n", ctl)
                        self.assertIn(f"{lane} lane_deg\n", ctl)

    def test_a_moved_anchor_stops_the_generator_naming_the_control(self):
        # Missing, duplicated, commented-out, extended-filename, or displaced-prefix anchors:
        # each is an edit the control cannot follow by guessing, so it fails generation for
        # both rows and names the control filename.
        include = ".include edge_lane.inc\n"
        for row in self.mc.LANE_CTL:
            netlist = self.mc.ROWS[row]["netlist"]
            ctl_name = self.mc.ROWS[row]["ctl_netlist"]
            _, lane = self.mc.LANE_CTL[row]
            card = f"{lane} lane\n"
            inst, _, rest = card.partition(" ")
            cases = (
                ("missing include", (include, ""), 0),
                ("commented include", (include, f"* {include}"), 0),
                ("extended include filename", (include, ".include edge_lane.inc.v2\n"), 0),
                ("duplicate instance", (card, card * 2), 2),
                ("commented instance with shifted active card",
                 (card, f"* {card}{inst}  {rest}"), 0),
                ("renamed header", (f"* {netlist} -- ", f"* {netlist[:-4]}_bench.cir -- "), 0),
                ("displaced header prefix",
                 (f"* {netlist} -- ", f"* previously * {netlist} -- "), 0),
            )
            for label, edit, n in cases:
                with self.subTest(row=row, case=label), tempfile.TemporaryDirectory() as t:
                    here = self.scratch(Path(t), **{row: (edit,)})
                    with mock.patch.object(self.mc, "HERE", here):
                        with self.assertRaises(SystemExit) as cm:
                            self.mc.lane_ctl(row)
                    self.assertIn(ctl_name, str(cm.exception))
                    self.assertIn(f"matched {n} times", str(cm.exception))

    def test_commented_instance_leaves_comment_untouched_and_degrades_active_card(self):
        for row in self.mc.LANE_CTL:
            _, lane = self.mc.LANE_CTL[row]
            card = f"{lane} lane\n"
            with self.subTest(row=row), tempfile.TemporaryDirectory() as t:
                here = self.scratch(Path(t), **{row: ((card, f"* {card}{card}"),)})
                with mock.patch.object(self.mc, "HERE", here):
                    ctl = self.mc.lane_ctl(row)
                lines = ctl.splitlines()
                self.assertIn(f"* {lane} lane", lines)
                self.assertIn(f"{lane} lane_deg", lines)
                self.assertNotIn(f"* {lane} lane_deg", lines)
                self.assertNotIn(f"{lane} lane", lines)


class TxSkewControlBenchTests(unittest.TestCase):
    """sim/mc/gen_mc.py derives the T-13 / T-14 negative controls from their nominal benches (#586)."""

    EDIT_TAG = " ; stimulus edited"

    def setUp(self):
        import shutil
        sys.path.insert(0, str(REPO / "sim/mc"))
        import gen_mc
        self.mc = gen_mc
        self.shutil = shutil

    def stimulus_edit(self, row: str) -> tuple:
        text = (self.mc.HERE / self.mc.ROWS[row]["netlist"]).read_text()
        cards = [ln + "\n" for ln in text.splitlines() if ln.startswith("Vpa ")]
        self.assertEqual(len(cards), 1, row)
        return cards[0], cards[0].rstrip("\n") + self.EDIT_TAG + "\n"

    def scratch(self, root: Path, **edits: tuple) -> Path:
        for row in self.mc.TX_CTL:
            text = (self.mc.HERE / self.mc.ROWS[row]["netlist"]).read_text()
            for old, new in edits.get(row, ()):
                self.assertEqual(text.count(old), 1, old)
                text = text.replace(old, new)
            (root / self.mc.ROWS[row]["netlist"]).write_text(text)
        return root

    def scratch_mc_dir(self, root: Path) -> Path:
        for pattern in ("*.cir", "*.inc", "*.json"):
            for src in self.mc.HERE.glob(pattern):
                self.shutil.copy2(src, root / src.name)
        cw = root / "capture_window"
        cw.mkdir()
        for src in (self.mc.HERE / "capture_window").glob("*.json"):
            self.shutil.copy2(src, cw / src.name)
        return root

    def test_outputs_include_tx_controls_matching_committed_bytes(self):
        outs = self.mc.outputs()
        for row in self.mc.TX_CTL:
            ctl_path = self.mc.HERE / self.mc.ROWS[row]["ctl_netlist"]
            self.assertIn(ctl_path, outs, row)
            self.assertEqual(outs[ctl_path], ctl_path.read_text(), row)
            self.assertEqual(self.mc.tx_ctl(row), ctl_path.read_text(), row)

    def test_stimulus_edit_triggers_stale_check_and_propagates_on_regeneration(self):
        edits = {row: self.stimulus_edit(row) for row in self.mc.TX_CTL}
        with tempfile.TemporaryDirectory() as t:
            here = self.scratch_mc_dir(Path(t))
            before_ctl = {
                row: (here / self.mc.ROWS[row]["ctl_netlist"]).read_text()
                for row in self.mc.TX_CTL
            }
            for row, (old, new) in edits.items():
                nom_path = here / self.mc.ROWS[row]["netlist"]
                nom_text = nom_path.read_text()
                self.assertEqual(nom_text.count(old), 1, row)
                nom_path.write_text(nom_text.replace(old, new))

            with mock.patch.object(self.mc, "HERE", here):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    rc = self.mc.gen_common.write_or_check(self.mc.outputs(), ["--check"])
                self.assertEqual(rc, 1)
                stale_lines = err.getvalue().splitlines()
                self.assertEqual(len(stale_lines), len(self.mc.TX_CTL), stale_lines)
                for row in self.mc.TX_CTL:
                    ctl_name = self.mc.ROWS[row]["ctl_netlist"]
                    self.assertTrue(any(ctl_name in ln for ln in stale_lines), stale_lines)
                    self.assertEqual((here / ctl_name).read_text(), before_ctl[row], row)

                rc = self.mc.gen_common.write_or_check(self.mc.outputs(), [])
                self.assertEqual(rc, 0)
                err2 = io.StringIO()
                with contextlib.redirect_stderr(err2):
                    rc2 = self.mc.gen_common.write_or_check(self.mc.outputs(), ["--check"])
                self.assertEqual(rc2, 0)
                self.assertEqual(err2.getvalue(), "")

            for row, (old, new) in edits.items():
                with self.subTest(row=row):
                    header, pad = self.mc.TX_CTL[row]
                    nom_lines = (here / self.mc.ROWS[row]["netlist"]).read_text().splitlines()
                    ctl_text = (here / self.mc.ROWS[row]["ctl_netlist"]).read_text()
                    ctl_lines = ctl_text.splitlines()
                    self.assertIn(new, ctl_text)
                    self.assertNotIn(old, ctl_text)
                    self.assertEqual(ctl_lines[0], header)
                    self.assertEqual(ctl_lines[1:-1], nom_lines[1:])
                    self.assertEqual(ctl_lines[-1], f"Cdeg {pad} 0 2p")

    def test_a_moved_anchor_stops_the_generator_naming_the_control(self):
        for row in self.mc.TX_CTL:
            netlist = self.mc.ROWS[row]["netlist"]
            ctl_name = self.mc.ROWS[row]["ctl_netlist"]
            _, pad = self.mc.TX_CTL[row]
            esd_lines = [
                ln + "\n"
                for ln in (self.mc.HERE / netlist).read_text().splitlines()
                if not ln.lstrip().startswith("*")
                and (tok := ln.split())
                and tok[0][0] in "Xx"
                and tok[-1] == "aib_pad_esd"
                and tok[1] == pad
            ]
            self.assertEqual(len(esd_lines), 1, row)
            esd_card = esd_lines[0]
            cases = (
                ("renamed header", (f"* {netlist} -- ", f"* {netlist[:-4]}_bench.cir -- "), "matched 0 times"),
                ("displaced header prefix", (f"* {netlist} -- ", f"* previously * {netlist} -- "), "matched 0 times"),
                ("renamed degraded pad", (esd_card, esd_card.replace(f" {pad} ", " pad_other ", 1)), "matched 0 times"),
                ("commented degraded pad", (esd_card, f"* {esd_card}"), "matched 0 times"),
                ("duplicate degraded pad", (esd_card, esd_card * 2), "matched 2 times"),
                ("existing Cdeg card", (esd_card, f"{esd_card}Cdeg {pad} 0 1p\n"), "already defines Cdeg"),
                ("embedded .end card", (esd_card, f"{esd_card}.end\n"), "contains .end"),
            )
            for label, edit, expected in cases:
                with self.subTest(row=row, case=label), tempfile.TemporaryDirectory() as t:
                    here = self.scratch(Path(t), **{row: (edit,)})
                    with mock.patch.object(self.mc, "HERE", here), self.assertRaises(SystemExit) as cm:
                        self.mc.tx_ctl(row)
                    self.assertIn(ctl_name, str(cm.exception))
                    self.assertIn(expected, str(cm.exception))


class PerCornerNativeWindowTests(unittest.TestCase):
    """sim/mc/gen_per_corner.py checks `klt sim`'s native per-corner windows and the bound
    grade block of `record.json` against what it computes from the same draws (#518, DR-0037).

    The T-16 record declares `monte_carlo.window_scope: "per_corner"`, so it carries both; a
    copy of it in which either is made to disagree with the draws must stop the generator,
    naming the disagreement, and the untouched copy must pass.
    """

    SOURCE = REPO / "sim/mc/records/20261208T151641Z-t16"
    ROW = ("T-16", "RX data-to-clock skew (CH)", "records/x-t16")
    MEAS = "t16_dev_from_half_ui_ps"

    def setUp(self):
        import gzip
        import shutil
        sys.path.insert(0, str(REPO / "sim/mc"))
        import gen_per_corner
        self.g = gen_per_corner
        self.gzip = gzip
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "signoff").mkdir()
        shutil.copy(REPO / "signoff/block-manifest.json", root / "signoff/block-manifest.json")
        self.rec = root / "sim/mc" / self.ROW[2]
        self.rec.mkdir(parents=True)
        for f in self.SOURCE.iterdir():
            shutil.copy(f, self.rec / f.name)
        self.here = root / "sim/mc"

    def report(self):
        with self.gzip.open(self.rec / "report.json.gz", "rt") as f:
            return json.load(f)

    def write_report(self, report):
        with open(self.rec / "report.json.gz", "wb") as f:
            with self.gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as gz:
                gz.write(json.dumps(report, indent=2).encode() + b"\n")

    def rollup(self, report):
        return next(m for m in report["measurements"] if m["name"] == self.MEAS)["monte_carlo"]

    def grade(self):
        # One-row fixture: DR-0019's cited-bound check reads the decision record and the
        # historical T-13..T-16 records, none of which the fixture copies, and it is not
        # what these tests grade.
        with mock.patch.object(self.g, "HERE", self.here), mock.patch.object(self.g, "RECORDS", [self.ROW]), \
                mock.patch.object(self.g, "RMM_RECORDS", []), \
                mock.patch.object(self.g, "DR19_CITED", {}), mock.patch.object(self.g, "cited_bounds", lambda: {}):
            return self.g.outputs()

    def record_grade(self):
        return json.loads((self.rec / "record.json").read_text())["result"]

    def write_record_grade(self, result):
        doc = json.loads((self.rec / "record.json").read_text())
        doc["result"] = result
        (self.rec / "record.json").write_text(json.dumps(doc, indent=2) + "\n")

    def test_the_untouched_record_passes(self):
        text = self.grade()[self.here / "per_corner.md"]
        self.assertIn("**2 of 45 corners miss the 7-sigma window**", text)
        self.assertIn("(sigma x 1.0383 at n = 1000), **2 of 45 corners miss**", text)

    def test_t16_probe_table_uses_the_full_precision_historical_bound(self):
        diag = REPO / "sim/mc/t16-diag"
        probes = diag / "local-probes/20261226T0151Z"
        stage_probes = diag / "local-probes/20261224T0950Z/stage_probes.json"
        previous = json.loads(stage_probes.read_text())["corners"]
        readme_rows = (diag / "README.md").read_text().splitlines()
        report = self.report()
        record = self.record_grade()
        factor = record["per_corner_bound"]["sigma_upper_factor"]
        limit = next(m["limits"]["max"] for m in report["measurements"] if m["name"] == self.MEAS)
        corners = self.rollup(report)["by_corner"]

        for temperature in (125, 27):
            probe = json.loads((probes / f"base_ss_1.08V_{temperature}C.json").read_text())
            corner = probe["corner"]
            with self.subTest(corner=corner):
                entry, = (item for item in corners
                          if item["corner_id"].startswith("ss/vdd_arx=1.080_")
                          and item["corner_id"].endswith(f"/{temperature}C"))
                headroom = limit - entry["sigma_window"]["k"] * entry["stddev"] * factor
                conditional = f'{headroom - abs(probe["skew_ps"]):+.2f}'.replace("-", "−")
                recorded = f'{headroom - abs(entry["mean"]):+.2f}'.replace("-", "−")
                expected = (
                    f'| `{corner}` | {previous[corner]["skew_ps"]:+.2f} | **{probe["skew_ps"]:+.2f}** '
                    f'| {entry["mean"]:+.2f} | {probe["fall_minus_rise_rx_pad_ps"]:+.2f} (unchanged) '
                    f'| {headroom:.2f} | {conditional} (record: {recorded}) |'
                )
                self.assertTrue(expected in readme_rows, f"Missing README row: {expected}")

    def test_a_window_status_that_contradicts_its_margin_fails(self):
        report = self.report()
        flipped = 0
        for entry in self.rollup(report)["by_corner"]:
            if entry["sigma_window"]["status"] == "fail":
                entry["sigma_window"]["status"] = "pass"
                flipped += 1
        self.assertEqual(flipped, 2)
        self.write_report(report)
        with self.assertRaises(SystemExit) as cm:
            self.grade()
        self.assertIn("native sigma window: margin", str(cm.exception))
        self.assertIn("but klt graded it 'pass'", str(cm.exception))

    def test_failing_corners_must_be_the_negative_margins(self):
        report = self.report()
        self.rollup(report)["failing_corners"] = []
        self.write_report(report)
        with self.assertRaises(SystemExit) as cm:
            self.grade()
        self.assertIn("failing_corners", str(cm.exception))

    def test_the_bound_grade_block_is_checked_against_the_draws(self):
        result = self.record_grade()
        result["per_corner_bound"]["corners_below_target"] = []
        self.write_record_grade(result)
        with self.assertRaises(SystemExit) as cm:
            self.grade()
        self.assertIn("bounded sigma-window", str(cm.exception))

    def test_the_bound_factor_must_follow_the_draw_count(self):
        result = self.record_grade()
        result["per_corner_bound"]["sigma_upper_factor"] = 1.0384
        self.write_record_grade(result)
        with self.assertRaises(SystemExit) as cm:
            self.grade()
        self.assertIn("sigma bound factor", str(cm.exception))


class ResistorMismatchCompareTests(unittest.TestCase):
    """sim/mc/gen_per_corner.py tables each MOS-plus-resistor-mismatch record of #524 beside the
    MOS-only campaign it repeats: the same grade checks as the nominal tables, and the paragraph
    and two columns that state how far the resistor sections moved the spread (#524)."""

    RMM = ("T-15", "RX data-to-data skew (CH), MOS + poly-resistor mismatch (#524)",
           "records/x-t15-rmm", "records/x-t15")
    SOURCE = REPO / "sim/mc/records/20261224T014451Z-t15-rmm"
    BASE = REPO / "sim/mc/records/20261208T151641Z-t15"
    MEAS = "t15_skew_ps"

    def setUp(self):
        import gzip
        import shutil
        sys.path.insert(0, str(REPO / "sim/mc"))
        import gen_per_corner
        self.g = gen_per_corner
        self.gzip = gzip
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "signoff").mkdir()
        shutil.copy(REPO / "signoff/block-manifest.json", root / "signoff/block-manifest.json")
        self.rec, self.base = root / "sim/mc" / self.RMM[2], root / "sim/mc" / self.RMM[3]
        for src, dst in ((self.SOURCE, self.rec), (self.BASE, self.base)):
            dst.mkdir(parents=True)
            for f in src.iterdir():
                shutil.copy(f, dst / f.name)
        self.here = root / "sim/mc"

    def report(self, rec):
        with self.gzip.open(rec / "report.json.gz", "rt") as f:
            return json.load(f)

    def write_report(self, rec, report):
        with open(rec / "report.json.gz", "wb") as f:
            with self.gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as gz:
                gz.write(json.dumps(report, indent=2).encode() + b"\n")

    def grade(self):
        with mock.patch.object(self.g, "HERE", self.here), mock.patch.object(self.g, "RECORDS", []), \
                mock.patch.object(self.g, "RMM_RECORDS", [self.RMM]), \
                mock.patch.object(self.g, "DR19_CITED", {}), mock.patch.object(self.g, "cited_bounds", lambda: {}):
            return self.g.outputs()[self.here / "per_corner.md"]

    def test_the_record_reads_beside_its_mos_only_campaign(self):
        import math
        text = self.grade()
        self.assertIn("**0 of 45 corners miss the 7-sigma window**", text)
        self.assertIn("the smallest margin is +21.353 ps at `ss/1.080V/125C`", text)
        self.assertIn("| Sigma, MOS only (ps) | Bounded margin, MOS only (ps) |", text)
        self.assertIn("| ss/1.080V/125C | 200 | 0 | 8.227 | 3.985 | 24.259 | +23.876 | 0.390 | 4.102 | +20.380 |", text)
        self.assertIn("The per-corner sigma ratio (this campaign over MOS only) "
                      "spans 0.903 to 1.069.", text)
        # the resistor term the draws exclude: the mean variance difference plus its one-sided
        # 95 % point, computed here from the two reports' own per-corner sigmas
        diffs, variances = [], []
        for a, b in zip(self.report(self.rec)["measurements"][1]["monte_carlo"]["by_corner"],
                        self.report(self.base)["measurements"][1]["monte_carlo"]["by_corner"]):
            n = a["n"]
            diffs.append(a["stddev"] ** 2 - b["stddev"] ** 2)
            variances.append(2 * (a["stddev"] ** 4 + b["stddev"] ** 4) / (n - 1))
        excluded = math.sqrt(max(0.0, sum(diffs) / len(diffs) + 1.6448536269514722
                                 * math.sqrt(sum(variances)) / len(variances)))
        self.assertIn(f"which excludes at one-sided 95 % a mean added quadrature sigma above {excluded:.3f} ps.", text)
        # no control table: the record ran none
        section = text[text.index("## " + self.RMM[0] + " " + self.RMM[1]):]
        self.assertNotIn("Negative control", section)
        self.assertEqual(section.count("| Corner |"), 1)

    def test_the_bound_grade_block_is_checked_against_the_draws(self):
        doc = json.loads((self.rec / "record.json").read_text())
        doc["result"]["per_corner_bound"]["min_margin_ps"] = 25.0
        (self.rec / "record.json").write_text(json.dumps(doc, indent=2) + "\n")
        with self.assertRaises(SystemExit) as cm:
            self.grade()
        self.assertIn("bounded sigma-window", str(cm.exception))

    def test_the_mos_only_campaign_must_cover_the_same_corners(self):
        base = self.report(self.base)
        drop = base["measurements"][1]["monte_carlo"]["by_corner"][0]["corner_id"]
        base["corners"] = [c for c in base["corners"] if not c["corner_id"].startswith(drop + "/")]
        self.write_report(self.base, base)
        with self.assertRaises(SystemExit) as cm:
            self.grade()
        self.assertIn("does not cover the same corners", str(cm.exception))


class ResistorMismatchCompareT16Tests(ResistorMismatchCompareTests):
    """The T-16 campaign of #524 on the same fixture, a row whose gate fails: the resistor
    sections leave the MOS-only grade (two corners miss under either reading, at the same
    corners), so the section and the record must say so rather than read as a pass."""

    RMM = ("T-16", "RX data-to-clock skew (CH), MOS + poly-resistor mismatch (#524)",
           "records/x-t16-rmm", "records/x-t16")
    SOURCE = REPO / "sim/mc/records/20261224T060329Z-t16-rmm"
    BASE = REPO / "sim/mc/records/20261208T151641Z-t16"
    MEAS = "t16_dev_from_half_ui_ps"

    def test_the_record_reads_beside_its_mos_only_campaign(self):
        import math
        text = self.grade()
        self.assertIn("**2 of 45 corners miss the 7-sigma window**", text)
        self.assertIn("The smallest sigma-window margin is -1.555 ps at `ss/1.080V/125C`", text)
        self.assertIn("the smallest margin is -2.614 ps at `ss/1.080V/125C`", text)
        self.assertIn("| ss/1.080V/125C | 1000 | 0 | 3.910 | 3.949 | 16.369 | -1.555 | 0.321 | 3.898 | -2.222 |", text)
        self.assertIn("| ss/1.080V/27C | 1000 | 0 | 4.762 | 3.684 | 15.785 | -0.548 | 0.434 | 3.690 | -1.670 |", text)
        self.assertIn("The per-corner sigma ratio (this campaign over MOS only) "
                      "spans 0.961 to 1.046.", text)
        self.assertIn("its minimum is -2.614 ps here at `ss/1.080V/125C`, against "
                      "-2.222 ps there at `ss/1.080V/125C`", text)
        # the resistor term the draws exclude, computed as in the T-15 case from the two reports
        graded = lambda rep: [m for m in rep["measurements"] if m["name"] == self.MEAS][0]["monte_carlo"]["by_corner"]
        diffs, variances = [], []
        for a, b in zip(graded(self.report(self.rec)), graded(self.report(self.base))):
            n = a["n"]
            diffs.append(a["stddev"] ** 2 - b["stddev"] ** 2)
            variances.append(2 * (a["stddev"] ** 4 + b["stddev"] ** 4) / (n - 1))
        excluded = math.sqrt(max(0.0, sum(diffs) / len(diffs) + 1.6448536269514722
                                 * math.sqrt(sum(variances)) / len(variances)))
        self.assertIn(f"which excludes at one-sided 95 % a mean added quadrature sigma above {excluded:.3f} ps.", text)
        # the record keeps the failing grade: the resistor sections neither open nor close the gate
        result = json.loads((self.rec / "record.json").read_text())["result"]
        self.assertEqual(result["status"], "fail")
        self.assertEqual(result["per_corner_bound"]["corners_below_target"], ["ss/1.080V/125C", "ss/1.080V/27C"])
        self.assertEqual(result["per_corner_bound"]["min_margin_ps"], -2.6140923744118574)
        # no control table: the record ran none
        section = text[text.index("## " + self.RMM[0] + " " + self.RMM[1]):]
        self.assertNotIn("Negative control", section)
        self.assertEqual(section.count("| Corner |"), 1)


class ClkPairStructureTests(unittest.TestCase):
    """sim/clock-path/check_clk_pair.py (DR-0027): passes on the committed netlists and fails
    when the clkb leg is broken at the TX cell, the channel or the RX cell."""

    SCRIPT = REPO / "sim/clock-path/check_clk_pair.py"
    FILES = ("design/aib_tx_clk.spice", "design/aib_rx_clk.spice", "sim/clock-path/tb_clock_path.cir")

    def check(self, rel=None, old=None, new=None, edits=(), error=None):
        edits = list(edits) + ([(rel, old, new)] if rel else [])
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            for f in set(self.FILES) | {r for r, _, _ in edits}:
                (root / f).parent.mkdir(parents=True, exist_ok=True)
                text = (REPO / f).read_text()
                for r, o, n in edits:
                    if f == r:
                        self.assertIn(o, text)
                        text = text.replace(o, n)
                (root / f).write_text(text)
            result = run(self.SCRIPT, "--root", root)
            if error:
                self.assertIn(error, result.stderr)
            return result.returncode

    def test_committed_netlists_pass(self):
        self.assertEqual(self.check(), 0)

    def test_clkb_cut_in_the_channel_fails(self):
        self.assertEqual(self.check(self.FILES[2], "Xlcb  txpcb rxpcb 0 link", "Xlcb  txpcb nc 0 link"), 1)

    def test_clkb_pad_shorted_to_clk_in_the_tx_cell_fails(self):
        self.assertEqual(self.check(self.FILES[0], "Xclkb CLKB_D OE PUN PD CLKB_PAD", "Xclkb CLKB_D OE PUN PD CLK_PAD"), 1)

    def test_rx_clkb_output_unconverted_fails(self):
        self.assertEqual(self.check(self.FILES[1], "Xclkb CLKB_PAD CLKB_O", "Xclkb CLKB_PAD CLK_O"), 1)

    def test_data_receiver_in_a_clock_leg_fails(self):
        # A clock leg must use the clock-pair inverter receiver, not the supply-referenced data one.
        self.assertEqual(self.check(self.FILES[1], "Xclk CLK_PAD CLK_O VDDIO VSS aib_rx_inv",
                                    "Xclk CLK_PAD CLK_O VDDIO VSS aib_rx_data"), 1)

    TB = FILES[2]

    def test_clock_driver_on_the_esd_protected_node_fails(self):
        self.assertEqual(self.check(self.TB, "0 txpc txpcb vdd_tx 0 aib_tx_clk",
                                    "0 txpc padi_cb vdd_tx 0 aib_tx_clk"), 1)

    def test_subckt_local_nets_do_not_bridge_a_cut_clkb_leg(self):
        # The testbench's `link` subckt has formal ports txp/rxp. Name the clkb leg's channel
        # nets the same and cut that leg: a parser that returns the subckt-local Xch would
        # add a txp-rxp edge and bridge the cut, a false pass.
        self.assertEqual(self.check(edits=[
            (self.TB, ".include ../harness/channel_link.inc",
             ".subckt link txp rxp gnd\nXch txp rxp gnd chan_rlc\n.ends link"),
            (self.TB, "txpcb", "txp"), (self.TB, "rxpcb", "rxp"),
            (self.TB, "Xlcb  txp rxp 0 link", "Xlcb  txp nc 0 link")]), 1)

    def test_trailing_param_on_a_cell_instance_keeps_it_recognised(self):
        # The model is the last positional token, so a key=value tail changes nothing.
        self.assertEqual(self.check(self.TB, "vdd_rx 0 aib_rx_clk", "vdd_rx 0 aib_rx_clk m=1"), 0)

    def test_trailing_param_on_a_cell_instance_still_fails_a_shorted_pair(self):
        self.assertEqual(self.check(edits=[
            (self.TB, "vdd_rx 0 aib_rx_clk", "vdd_rx 0 aib_rx_clk m=1"),
            (self.TB, "Xlcb  txpcb rxpcb 0 link", "Xlcb  txpcb rxpc 0 link")]), 1)

    def test_tc_loopback_decks_pass_and_detect_cut_leg(self):
        for rel in ("sim/clock-path/tb_clock_path_l1.cir", "sim/clock-path/tb_clock_path_l2.cir"):
            with tempfile.TemporaryDirectory() as t:
                root = Path(t)
                for f in (*self.FILES, rel):
                    (root / f).parent.mkdir(parents=True, exist_ok=True)
                    (root / f).write_text((REPO / f).read_text())
                self.assertEqual(run(self.SCRIPT, "--root", root).returncode, 0, rel)
                text = (root / rel).read_text()
                self.assertIn("Xlcb  txpcb rxpcb 0 link", text)
                (root / rel).write_text(text.replace("Xlcb  txpcb rxpcb 0 link", "Xlcb  txpcb nc 0 link"))
                self.assertEqual(run(self.SCRIPT, "--root", root).returncode, 1, rel)

    def test_open_path_inside_link_subckt_fails(self):
        cases = (
            ("l2_removed_lw2", "sim/clock-path/tb_clock_path_l2.cir",
             (("Lw2   mid rxp 2n\n", ""),)),
            ("l2_opened_lw2_node", "sim/clock-path/tb_clock_path_l2.cir",
             (("Lw2   mid rxp 2n", "Lw2   mid nc 2n"),)),
            ("l2_grounded_series_wires", "sim/clock-path/tb_clock_path_l2.cir",
             (("Lw1   txp mid 2n", "Lw1   txp gnd 2n"),
              ("Lw2   mid rxp 2n", "Lw2   gnd rxp 2n"))),
            ("l1_cut_internal_channel", "sim/clock-path/tb_clock_path_l1.cir",
             (("Xrt txp rxp gnd chan_rlc", "Xrt txp nc gnd chan_rlc"),)),
        )
        for label, rel, edits in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as t:
                root = Path(t)
                for f in (*self.FILES, rel):
                    (root / f).parent.mkdir(parents=True, exist_ok=True)
                    (root / f).write_text((REPO / f).read_text())
                self.assertEqual(run(self.SCRIPT, "--root", root).returncode, 0, label)
                text = (root / rel).read_text()
                for old, new in edits:
                    self.assertIn(old, text, label)
                    text = text.replace(old, new)
                (root / rel).write_text(text)
                self.assertEqual(run(self.SCRIPT, "--root", root).returncode, 1, label)

    def test_conditional_wiring_cannot_establish_continuity(self):
        deck = "sim/clock-path/tb_clock_path_l2.cir"
        for wire in ("Lw2   mid rxp 2n", "Xlcb  txpcb rxpcb 0 link"):
            with self.subTest(wire=wire):
                self.assertEqual(self.check(deck, wire, f".if (0)\n{wire}\n.endif",
                                            error="unsupported conditional .if"), 1)

    def test_parameterized_wire_section_needs_a_series_path(self):
        deck = "sim/clock-path/tb_clock_path_l2.cir"
        for params in ("r=1Meg", "params: r=1Meg", "r = 1Meg"):
            for wire, expected in (("Lseries a b 2n\n", 0), ("", 1)):
                with self.subTest(params=params, wire=wire):
                    section = f".subckt section a b ref {params}\n{wire}Rsh b ref {{r}}\n.ends section"
                    self.assertEqual(self.check(edits=[
                        (deck, "Lw2   mid rxp 2n", f"Xw2 mid rxp gnd section {params}"),
                        (deck, ".ends link", f".ends link\n{section}"),
                    ]), expected)

    def test_nested_wire_section_shadows_the_deck_definition(self):
        deck = "sim/clock-path/tb_clock_path_l2.cir"
        outer = ".subckt section a b ref\nLouter a b 2n\n.ends section"
        for wire, expected in (("Linner a b 2n\n", 0), ("", 1)):
            with self.subTest(wire=wire):
                inner = f".subckt section a b ref\n{wire}Rsh b ref 1Meg\n.ends section"
                self.assertEqual(self.check(edits=[
                    (deck, "Lw2   mid rxp 2n", "Xw2 mid rxp gnd section"),
                    (deck, ".ends link", f"{inner}\n.ends link\n{outer}"),
                ]), expected)

    def test_controlled_voltage_source_cannot_establish_wire_continuity(self):
        deck = "sim/clock-path/tb_clock_path_l2.cir"
        wire = "Lw2   mid rxp 2n"
        for source in ("Ebuf mid gnd rxp gnd 1", "Ebuf rxp gnd mid gnd 1"):
            with self.subTest(source=source):
                self.assertEqual(self.check(deck, wire, source), 1)

    def test_transmission_line_cannot_establish_wire_continuity(self):
        deck = "sim/clock-path/tb_clock_path_l2.cir"
        for rx_return in ("nc", "gnd"):
            for line in (f"Twire mid gnd rxp {rx_return} Z0=50 TD=1n",
                         f"Owire mid gnd rxp {rx_return} lossy\n.model lossy LTRA(R=1 L=1u C=1n LEN=1)"):
                with self.subTest(line=line):
                    self.assertEqual(self.check(deck, "Lw2   mid rxp 2n", line,
                                                error="cannot verify continuity"), 1)

    def test_unresolved_wire_section_cannot_establish_continuity(self):
        deck = "sim/clock-path/tb_clock_path_l2.cir"
        # L1 includes chan_rlc, but the standalone wire-bond model in L2 does not.
        self.assertEqual(self.check(deck, "Lw2   mid rxp 2n", "Xw2 mid rxp gnd chan_rlc",
                                    error="cannot verify continuity"), 1)

    def test_inline_comments_preserve_link_ports_and_instances(self):
        deck = "sim/clock-path/tb_clock_path_l2.cir"
        for marker in (";", "$", "//"):
            with self.subTest(marker=marker):
                self.assertEqual(self.check(edits=[
                    (deck, ".subckt link txp rxp gnd",
                     f".subckt link txp rxp gnd {marker} txp drives rxp"),
                    (deck, "Xlcb  txpcb rxpcb 0 link",
                     f"Xlcb  txpcb rxpcb 0 {marker} clock leg\n+ link {marker} model"),
                ]), 0)

    # The structure record the item 8 report cites for T-04 (#660): --record writes it,
    # --check-record keeps it honest. A scratch tree holds the three required inputs and
    # neither TC deck, so a deck added to it below is an input the record never saw.
    REC = "clk_pair_structure.json"
    COMMITTED = REPO / "sim/clock-path" / REC
    SHORT = (FILES[0], "Xclkb CLKB_D OE PUN PD CLKB_PAD", "Xclkb CLKB_D OE PUN PD CLK_PAD")

    def tree(self, edits=()):
        """A scratch root holding the checker's committed inputs, edited as given."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for f in set(self.FILES) | {r for r, _, _ in edits}:
            (root / f).parent.mkdir(parents=True, exist_ok=True)
            text = (REPO / f).read_text()
            for r, o, n in edits:
                if f == r:
                    self.assertIn(o, text)
                    text = text.replace(o, n)
            (root / f).write_text(text)
        return root

    def write_record(self, root):
        """Run --record in root: (process result, the record written, its path)."""
        path = root / self.REC
        result = run(self.SCRIPT, "--root", root, "--record", path)
        self.assertTrue(path.is_file(), result.stderr)
        return result, json.loads(path.read_text()), path

    def test_the_committed_record_is_fresh(self):
        result = run(self.SCRIPT, "--check-record", self.COMMITTED)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_record_pins_every_input_and_agrees_with_the_tree(self):
        root = self.tree()
        result, record, path = self.write_record(root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((record["status"], record["errors"]), ("pass", []))
        self.assertEqual([i["path"] for i in record["inputs"]], list(self.FILES))
        for pin in record["inputs"]:
            self.assertEqual(pin["scope"], "repo")
            self.assertEqual(pin["sha256"], manifest_pins.sha((root / pin["path"]).read_bytes()))
        checked = run(self.SCRIPT, "--root", root, "--check-record", path)
        self.assertEqual(checked.returncode, 0, checked.stderr)

    def test_a_clkb_shorted_to_clk_gives_a_failing_record(self):
        # The record is evidence of a failure too: the TX-cell short that
        # test_clkb_pad_shorted_to_clk_in_the_tx_cell_fails grades, written down with its pins.
        root = self.tree([self.SHORT])
        result, record, path = self.write_record(root)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(record["status"], "fail")
        self.assertTrue(any("share their PAD net" in e for e in record["errors"]), record["errors"])
        # It is a faithful record, so the freshness check passes it; the report's row fails on it.
        self.assertEqual(run(self.SCRIPT, "--root", root, "--check-record", path).returncode, 0)

    def test_a_record_left_behind_by_an_edited_netlist_is_stale(self):
        root = self.tree()
        self.write_record(root)
        cell = root / self.FILES[1]
        cell.write_text(cell.read_text() + "* one more comment line\n")
        result = run(self.SCRIPT, "--root", root, "--check-record", self.REC)
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"{self.FILES[1]}: hashes to sha256:", result.stderr)
        self.assertIn("stale, re-run with --record", result.stderr)
        self.write_record(root)
        self.assertEqual(run(self.SCRIPT, "--root", root, "--check-record", self.REC).returncode, 0)

    def test_a_record_whose_input_has_been_removed_is_refused(self):
        root = self.tree()
        self.write_record(root)
        (root / self.FILES[2]).unlink()
        result = run(self.SCRIPT, "--root", root, "--check-record", self.REC)
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"{self.FILES[2]}: is missing, the record pins sha256:", result.stderr)

    def test_a_record_whose_verdict_contradicts_its_findings_or_the_tree_fails(self):
        root = self.tree()
        _, record, path = self.write_record(root)
        for tamper, complaint in (({"status": "fail"}, "status is 'fail' beside 0 error(s)"),
                                  ({"errors": ["invented"]}, "status is 'pass' beside 1 error(s)"),
                                  ({"errors": ["invented"], "status": "fail"}, "does not reproduce")):
            with self.subTest(tamper=tamper):
                path.write_text(json.dumps(dict(record, **tamper)))
                result = run(self.SCRIPT, "--root", root, "--check-record", path)
                self.assertEqual(result.returncode, 1)
                self.assertIn(complaint, result.stderr)

    def test_a_record_that_is_not_a_structure_record_is_refused(self):
        other = dict(json.loads(self.COMMITTED.read_text()), kind="other")
        for text, complaint in (("[]", "not a JSON object"), (json.dumps(other), "kind is 'other'"),
                                ("{", "not readable as JSON")):
            with self.subTest(text=text), tempfile.TemporaryDirectory() as t:
                path = Path(t) / self.REC
                path.write_text(text)
                result = run(self.SCRIPT, "--check-record", path)
                self.assertEqual(result.returncode, 1)
                self.assertIn(complaint, result.stderr)

    def test_a_record_does_not_cover_a_deck_it_was_not_written_against(self):
        root = self.tree()
        self.write_record(root)
        deck = "sim/clock-path/tb_clock_path_l2.cir"
        (root / deck).write_text((REPO / deck).read_text())
        result = run(self.SCRIPT, "--root", root, "--check-record", self.REC)
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"but the checker reads ['design/aib_rx_clk.spice', 'design/aib_tx_clk.spice', "
                      f"'sim/clock-path/tb_clock_path.cir', '{deck}']", result.stderr)


class TxSkewPadWiringTests(unittest.TestCase):
    """The top-level T-13/T-14 TX skew benches drive aib_pad_esd's PAD pin (the TX cells'
    pad), never PADI, which sits behind XResd (DR-0031)."""

    BENCHES = ("tb_t13", "tb_t13_ctl", "tb_t14", "tb_t14_ctl")
    # TX output pad port positions in the instance node list
    TX_PADS = {"aib_tx_data": (4,), "aib_tx_clk": (5, 6)}

    @staticmethod
    def instances(text):
        for line in text.splitlines():
            tok = line.split()
            if tok and tok[0][0] in "Xx" and not line.startswith("*"):
                yield tok[1:-1], tok[-1]

    def wiring(self, text):
        inst = list(self.instances(text))
        pad = {n[0] for n, m in inst if m == "aib_pad_esd"}
        padi = {n[1] for n, m in inst if m == "aib_pad_esd"}
        tx = [n[i] for n, m in inst for i in self.TX_PADS.get(m, ())]
        return tx, pad, padi

    def test_tx_outputs_drive_the_pad_pin(self):
        for name in self.BENCHES:
            tx, pad, padi = self.wiring((REPO / "sim/mc" / (name + ".cir")).read_text())
            self.assertTrue(tx, name)
            for node in tx:
                self.assertIn(node, pad, "%s: TX output %s is not an aib_pad_esd PAD pin" % (name, node))
                self.assertNotIn(node, padi, "%s: TX output %s drives PADI" % (name, node))

    def test_padi_wiring_is_detected(self):
        text = (REPO / "sim/mc/tb_t13.cir").read_text().replace("0 pada vdd_atx 0 aib_tx_data", "0 padi_a vdd_atx 0 aib_tx_data")
        tx, pad, padi = self.wiring(text)
        self.assertIn("padi_a", tx)
        self.assertNotIn("padi_a", pad)


class BatchRecordExit4Tests(unittest.TestCase):
    HARNESS = REPO / "sim/harness/batch_record.sh"

    @staticmethod
    def _ok_corner(corner_id="mos_tt/1.200V/27C"):
        return {
            "corner_id": corner_id,
            "status": "pass",
            "runtime_s": 12.0,
            "engine_exit_code": 0,
            "diagnostics": [],
            "measurements": [
                {
                    "name": "t01_bit_errors",
                    "status": "pass",
                    "value": 0.0,
                    "margin": 0.0,
                },
            ],
        }

    @staticmethod
    def _err_corner(
        code,
        message,
        corner_id="mos_ss/1.080V/125C",
        engine_exit_code=None,
        runtime_s=0.0,
    ):
        return {
            "corner_id": corner_id,
            "status": "error",
            "runtime_s": runtime_s,
            "engine_exit_code": engine_exit_code,
            "diagnostics": [{"severity": "error", "code": code, "message": message}],
            "measurements": [
                {
                    "name": "t01_bit_errors",
                    "status": "error",
                    "value": None,
                    "margin": None,
                },
            ],
        }

    @contextlib.contextmanager
    def _run_harness(self, corners, stub_rc=4):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pdk = root / "pdk"
            (pdk / "ihp-sg13g2/libs.tech/ngspice").mkdir(parents=True)
            work_parent = root / "worktmp"
            work_parent.mkdir()

            fam = root / "fam"
            fam.mkdir()
            (fam / "request.json").write_text(json.dumps({
                "netlist": "tb_stub.cir",
                "measurements": [{"name": "t01_bit_errors", "spec_row": "T-01"}],
            }))
            (fam / "tb_stub.cir").write_text("* stub netlist\n")
            (fam / "gen_stub.py").write_text("import sys; sys.exit(0)\n")

            stub_report = root / "stub_report.json.gz"
            passed = sum(c["status"] == "pass" for c in corners)
            errored = sum(c["status"] == "error" for c in corners)
            report = {
                "status": "error" if passed == 0 else "fail",
                "corner_count": len(corners),
                "passed": passed,
                "errored": errored,
                "environment": {
                    "remote": {
                        "job_id": "klt-sim-stub",
                        "runner_klt_version": "0.10.0",
                    },
                },
                "corners": corners,
            }
            with gzip.open(stub_report, "wt", encoding="utf-8") as fh:
                json.dump(report, fh)

            uvx = root / "uvx.sh"
            uvx.write_text(
                "set -euo pipefail\n"
                "out_dir='' ; report_out='' ; prev=''\n"
                "for a in \"$@\"; do\n"
                "  [[ \"${prev}\" == '-o' ]] && out_dir=\"${a}\"\n"
                "  [[ \"${prev}\" == '--report-out' ]] && report_out=\"${a}\"\n"
                "  prev=\"${a}\"\n"
                "done\n"
                "if [[ -n \"${out_dir}\" ]]; then\n"
                "  mkdir -p \"${out_dir}\"\n"
                "  printf 'shard-state\\n' > \"${out_dir}/resume_state.json\"\n"
                "fi\n"
                "if [[ -n \"${report_out}\" ]]; then\n"
                "  cp \"${STUB_REPORT}\" \"${report_out}\"\n"
                "fi\n"
                "exit \"${STUB_RC:-4}\"\n"
            )
            # Bash can read the stub even on a noexec temporary filesystem.
            bash_env = root / "bash_env"
            bash_env.write_text('uvx() { bash "$STUB_UVX" "$@"; }\n')

            env = os.environ.copy()
            env.pop("CHANNEL_EYE_WORK", None)
            env.pop("CHANNEL_EYE_RESUME", None)
            env["BASH_ENV"] = str(bash_env)
            env["STUB_UVX"] = str(uvx)
            env["PDK"] = "ihp-sg13g2"
            env["PDK_ROOT"] = str(pdk)
            env["TMPDIR"] = str(work_parent)
            env["STUB_REPORT"] = str(stub_report)
            env["STUB_RC"] = str(stub_rc)

            proc = subprocess.run(
                [
                    "bash",
                    str(self.HARNESS),
                    "--self", "run_channel_eye.sh",
                    "--dir", str(fam),
                    "--record", "channel-eye",
                    "--request", "request.json",
                    "--generator", "gen_stub.py",
                    "--post-label", "ch",
                    "--record-suffix", "-ch",
                    "--max-units-per-job", "1",
                    "--env-prefix", "CHANNEL_EYE",
                ],
                check=False,
                env=env,
                capture_output=True,
                text=True,
            )
            yield proc, fam, work_parent

    def test_unrun_exit_4_diagnostics_exit_6_keep_resume_state_and_write_no_record(self):
        failed_msg = "batch job klt-sim-stub finished 'failed' without a usable report"
        lost_msg = "shard lost: IMDSv2 credential timeout"
        cases = (
            (
                "all-error",
                "batch_job_failed",
                [
                    self._err_corner("batch_job_failed", failed_msg, corner_id="mos_tt/1.200V/27C"),
                    self._err_corner("batch_job_failed", failed_msg, corner_id="mos_ss/1.080V/125C"),
                ],
            ),
            (
                "mixed",
                "batch_job_failed",
                [
                    self._ok_corner(),
                    self._err_corner("batch_job_failed", failed_msg),
                ],
            ),
            (
                "all-error",
                "lost_shard",
                [
                    self._err_corner("lost_shard", lost_msg, corner_id="mos_tt/1.200V/27C"),
                    self._err_corner("lost_shard", lost_msg, corner_id="mos_ss/1.080V/125C"),
                ],
            ),
            (
                "mixed",
                "lost_shard",
                [
                    self._ok_corner(),
                    self._err_corner("lost_shard", lost_msg),
                ],
            ),
        )
        for shape, code, corners in cases:
            with (
                self.subTest(shape=shape, code=code),
                self._run_harness(corners, stub_rc=4) as (proc, fam, work_parent),
            ):
                self.assertEqual(proc.returncode, 6, proc.stderr)
                self.assertEqual(proc.stdout, "")
                self.assertIn(
                    f"batch job failed before running; no record written ({code}).",
                    proc.stderr,
                )
                retry_re = r"CHANNEL_EYE_WORK=(\S+) CHANNEL_EYE_RESUME=1"
                match = re.search(retry_re, proc.stderr)
                self.assertIsNotNone(match, proc.stderr)
                workdir = Path(match.group(1))
                self.assertEqual(workdir.resolve().parent, work_parent.resolve())
                self.assertTrue(workdir.is_dir(), f"work dir missing: {workdir}")
                self.assertEqual(
                    (workdir / "out/resume_state.json").read_text(),
                    "shard-state\n",
                )
                records_dir = fam / "records"
                records = list(records_dir.iterdir()) if records_dir.exists() else []
                self.assertEqual(records, [])

    def test_ordinary_exit_4_diagnostics_write_record_and_clean_work_dir(self):
        cases = (
            (
                "all-error",
                "missing_include",
                [
                    self._err_corner(
                        "missing_include",
                        "could not open tb_stub.cir",
                        corner_id="mos_tt/1.200V/27C",
                        engine_exit_code=1,
                        runtime_s=0.5,
                    ),
                    self._err_corner(
                        "missing_include",
                        "could not open tb_stub.cir",
                        corner_id="mos_ss/1.080V/125C",
                        engine_exit_code=1,
                        runtime_s=0.5,
                    ),
                ],
                0,
                2,
            ),
            (
                "mixed",
                "missing_include",
                [
                    self._ok_corner(),
                    self._err_corner(
                        "missing_include",
                        "could not open tb_stub.cir",
                        engine_exit_code=1,
                        runtime_s=0.5,
                    ),
                ],
                1,
                1,
            ),
            (
                "mixed",
                "batch_job_timeout",
                [
                    self._ok_corner(),
                    self._err_corner(
                        "batch_job_timeout",
                        "batch job timed out",
                        engine_exit_code=None,
                        runtime_s=0.0,
                    ),
                ],
                1,
                1,
            ),
        )
        for shape, code, corners, expected_pass, expected_error in cases:
            with (
                self.subTest(shape=shape, code=code),
                self._run_harness(corners, stub_rc=4) as (proc, fam, work_parent),
            ):
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertNotIn("CHANNEL_EYE_RESUME=1", proc.stderr)
                records = list((fam / "records").iterdir())
                self.assertEqual(len(records), 1, records)
                rec = json.loads((records[0] / "record.json").read_text())
                self.assertEqual(rec["klt_exit_code"], 4)
                self.assertEqual(rec["corners"], len(corners))
                rows = rec["rows"]
                self.assertTrue(rows, rows)
                for row in rows.values():
                    self.assertEqual(row["verdict"], "fail", rows)
                    self.assertEqual(row["pass"], expected_pass, rows)
                    self.assertEqual(row["fail"], 0, rows)
                    self.assertEqual(row["error"], expected_error, rows)
                self.assertEqual(list(work_parent.iterdir()), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
