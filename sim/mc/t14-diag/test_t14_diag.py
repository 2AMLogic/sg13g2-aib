#!/usr/bin/env python3
"""PDK-free regression tests for the T-14 diagnostic decks and report replay."""
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_t14_diag as generator  # noqa: E402
import summarize  # noqa: E402

REPORTS = HERE / "results/20261231T1334Z"


class GradedCellTests(unittest.TestCase):
    def test_embedded_only_width_edit_invalidates_both_t14_decks(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            design = root / "design"
            shutil.copytree(generator.ROOT / "design", design)
            clk = design / "aib_tx_clk.spice"
            original = clk.read_text()
            card = "XMnd1p GP DIN VDDIO VDDIO sg13_lv_pmos w=2.68u"
            self.assertEqual(original.count(card), 1)
            edited = card.replace("2.68u", "6u")
            clk.write_text(original.replace(card, edited))

            with patch.object(generator, "ROOT", root), patch.object(generator.gen_t16_diag, "ROOT", root):
                outputs = generator.outputs()
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                self.assertEqual(generator.gen_common.write_or_check(outputs, argv=["--check"]), 1)
            for deck in ("tb_t14_knobs.cir", "tb_t14_mc.cir"):
                self.assertIn(deck, errors.getvalue())
                self.assertIn(edited, outputs[HERE / deck].split(".ends", 1)[0])


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.request = json.loads((HERE / "request_t14_t16screen.json").read_text())
        self.report = summarize.check_report_complete.load(str(REPORTS / "t16screen.report.json.gz"))

    def test_archived_t16_grid_reproduces_the_four_baseline_misses(self):
        result = io.StringIO()
        with contextlib.redirect_stdout(result):
            summarize.t16(summarize.values(self.report, self.request))
        self.assertIn("`m0`: 4 of 15 corners miss", result.getvalue())
        self.assertIn("`c2`: 3 of 15 corners miss", result.getvalue())

    def test_errored_draw_stops_cli_before_any_margin(self):
        # Omitting this draw used to move the baseline margin from -0.53 to +0.17 ps.
        unit = next(u for u in self.report["corners"] if u["process"] == "tt" and
                    u["temperature_c"] == 125 and u["monte_carlo"]["sample_index"] == 44)
        unit["status"] = "error"
        unit["measurements"] = []
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "incomplete.json"
            path.write_text(json.dumps(self.report))
            result = subprocess.run([sys.executable, "-I", HERE / "summarize.py", "t16", path],
                                    capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("corner status 'error'", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_missing_corner_even_when_report_counts_agree(self):
        self.report["corners"] = [u for u in self.report["corners"]
                                  if (u["process"], u["temperature_c"]) != ("tt", 125)]
        self.report["corner_count"] = self.report["passed"] = len(self.report["corners"])
        with self.assertRaisesRegex(SystemExit, "expected 1500 corners"):
            summarize.values(self.report, self.request)

    def test_repeated_draw_cannot_replace_a_missing_draw(self):
        units = self.report["corners"]
        units[1] = units[0]
        with self.assertRaisesRegex(SystemExit, "duplicate unit"):
            summarize.values(self.report, self.request)

    def test_wrong_corner_with_the_right_draw_count(self):
        unit = self.report["corners"][0]
        unit["corner_id"] = unit["corner_id"].replace("/-40C/", "/0C/")
        unit["temperature_c"] = 0
        with self.assertRaisesRegex(SystemExit, "unexpected or duplicate unit"):
            summarize.values(self.report, self.request)

    def test_missing_variant_in_every_draw(self):
        for unit in self.report["corners"]:
            unit["measurements"] = [m for m in unit["measurements"] if m["name"] != "skew_c2"]
        with self.assertRaisesRegex(SystemExit, "skew_c2 missing"):
            summarize.values(self.report, self.request)

    def test_duplicate_measurement_cannot_count_as_an_extra_draw(self):
        measurements = self.report["corners"][0]["measurements"]
        measurements.append(measurements[-1])
        with self.assertRaisesRegex(SystemExit, "duplicate measurement"):
            summarize.values(self.report, self.request)


if __name__ == "__main__":
    unittest.main()
