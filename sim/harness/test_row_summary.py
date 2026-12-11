#!/usr/bin/env python3
"""Self-tests for sim/harness/row_summary.py (no PDK, no ngspice, no fleet).

Run: python3 -I sim/harness/test_row_summary.py
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import row_summary as post  # noqa: E402

POST = HERE / "row_summary.py"


def run_post(*args):
    """`row_summary.py` as the harness runs it, for the exit code and both streams."""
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
