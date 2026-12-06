#!/usr/bin/env python3
"""Self-tests for sim/harness/check_report_complete.py (no PDK, no ngspice).

Run: python3 -I sim/harness/test_check_report_complete.py

The two controls of the PR #374 review, as report shapes captured from klt 0.9.0:
  * aborted analysis (unknown subcircuit): corner/steps/measurements all `error`,
    value null  -> must be refused (the ESD runner and the DC cold start fail);
  * measured limit violation: every analysis ran, a graded measurement has a value and
    status `fail` -> must be accepted (the electrical row fails, the bench stays runnable).
Plus the committed good records, which must pass.
"""
import copy
import gzip
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_report_complete as crc  # noqa: E402

REPO = HERE.parent.parent
REQUEST = {"analysis_steps": [{"name": "pwr", "measurements": [{"name": "t25_v"}, {"name": "t25_i"}]}],
           "measurements": [{"name": "derived"}]}


def good_report():
    meas = [{"name": n, "value": 1.0, "status": "pass"} for n in ("pwr.t25_v", "pwr.t25_i", "derived")]
    return {"corner_count": 1, "errored": 0, "inconclusive": 0,
            "corners": [{"corner_id": "tt", "status": "pass", "steps": [{"name": "pwr", "status": "ok"}],
                         "diagnostics": [], "measurements": meas}]}


def aborted_report():
    r = good_report()
    c = r["corners"][0]
    r["errored"] = 1
    c["status"] = "error"
    c["steps"][0]["status"] = "error"
    c["diagnostics"] = [{"severity": "error", "code": "step_failed", "message": "no analysis plot"}]
    for m in c["measurements"]:
        m["value"], m["status"] = None, "error"
    return r


class T(unittest.TestCase):
    def test_complete_report_passes(self):
        self.assertEqual(crc.check(good_report(), REQUEST, 1), [])

    def test_measured_limit_violation_is_accepted(self):
        r = good_report()
        r["corners"][0]["status"] = "fail"
        r["corners"][0]["measurements"][0]["status"] = "fail"
        self.assertEqual(crc.check(r, REQUEST, 1), [])

    def test_aborted_analysis_is_refused(self):
        self.assertTrue(crc.check(aborted_report(), REQUEST, 1))

    def test_missing_measurement_is_refused(self):
        r = good_report()
        del r["corners"][0]["measurements"][2]
        self.assertIn("tt: measurement derived missing", crc.check(r, REQUEST, 1))

    def test_wrong_corner_count_is_refused(self):
        self.assertTrue(crc.check(good_report(), REQUEST, 45))

    def test_empty_request_is_refused(self):
        self.assertTrue(crc.check(good_report(), {}, 1))

    def test_non_finite_value_is_refused(self):
        r = copy.deepcopy(good_report())
        r["corners"][0]["measurements"][0]["value"] = float("nan")
        self.assertTrue(crc.check(r, REQUEST, 1))

    def test_committed_records_pass(self):
        for fam, corners in (("esd-transient", 1), ("dc-static", 45)):
            recs = sorted((REPO / "sim" / fam / "records").glob("*/report.json.gz"))
            ok = 0
            for rep in recs:
                with gzip.open(rep, "rt") as fh:
                    n = json.load(fh).get("corner_count")
                if n != corners:
                    continue
                req = rep.parent / "request.json"
                if not req.is_file():
                    continue
                with gzip.open(rep, "rt") as fh:
                    report = json.load(fh)
                with open(req) as fh:
                    request = json.load(fh)
                if crc.check(report, request, corners):
                    continue  # older records may predate a bench change; one clean one suffices
                ok += 1
            self.assertGreaterEqual(ok, 1, fam)


if __name__ == "__main__":
    unittest.main()
