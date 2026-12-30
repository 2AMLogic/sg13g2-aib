"""PDK-free regression for the fresh-field replay and landing circuit partition."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


STUDY = Path(__file__).resolve().parent
ORIGINAL = STUDY.parent / "records" / "20261230T023046Z"
CORRECTED = STUDY.parent / "records" / "20261230T075017Z"


class LandingReplay(unittest.TestCase):
    def replay(self, field, expected):
        with tempfile.TemporaryDirectory() as work:
            candidate = Path(work) / "field.json"
            candidate.write_text(json.dumps(field))
            return subprocess.run(
                [sys.executable, "-I", str(STUDY / "compose_rx.py"),
                 str(ORIGINAL), str(ORIGINAL / "access.json"),
                 "--field", str(candidate), "--check", str(expected)],
                capture_output=True, text=True,
            )

    def test_partition_keeps_deck_crossover(self):
        field = json.loads((CORRECTED / "field.json").read_text())
        out = self.replay(field, CORRECTED / "rx.spice")
        self.assertEqual(out.returncode, 0, out.stderr)
        shunt, *rest = [line for line in out.stdout.splitlines() if line.startswith("CPAD PAD vsubs ")]
        self.assertFalse(rest)
        coupling, *rest = [line for line in out.stdout.splitlines() if line.startswith("Clanding_vddio ")]
        self.assertFalse(rest)
        self.assertTrue(coupling.startswith("Clanding_vddio PAD VDDIO "))
        self.assertAlmostEqual(float(coupling.split()[-1][:-1]), field["pad_vddio_ff"], places=7)
        self.assertAlmostEqual(
            float(shunt.split()[-1][:-1]) + float(coupling.split()[-1][:-1]),
            52.090137 - field["deck_ff"] + field["field_ff"], places=7,
        )
        (deck_crossover,) = [
            line for line in (ORIGINAL / "raw.spice").read_text().splitlines()
            if line.startswith("Ccc_PAD_VDDIO ")
        ]
        self.assertEqual(out.stdout.splitlines().count(deck_crossover), 1)

    def test_fresh_isolated_field_is_checked(self):
        field = json.loads((ORIGINAL / "field.json").read_text())
        expected = ORIGINAL / "rx.spice"
        field["field_ff"] += 0.01
        out = self.replay(field, expected)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertNotEqual(out.stdout, expected.read_text())
        field["field_ff"] += 3.37
        out = self.replay(field, expected)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("composed replay differs", out.stderr)

    def test_redistributing_without_changing_total_is_detected(self):
        field = json.loads((CORRECTED / "field.json").read_text())
        field["pad_vddio_ff"] -= 0.25
        out = self.replay(field, CORRECTED / "rx.spice")
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("composed replay differs", out.stderr)


if __name__ == "__main__":
    unittest.main()
