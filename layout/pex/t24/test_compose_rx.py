"""PDK-free regression for the fresh-field replay and landing circuit partition."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

try:
    import klayout.db as db
except ImportError:  # the composition tests below need no KLayout
    db = None


STUDY = Path(__file__).resolve().parent
ORIGINAL = STUDY.parent / "records" / "20261230T023046Z"
CORRECTED = STUDY.parent / "records" / "20261230T122800Z"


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
        self.assertAlmostEqual(float(coupling.split()[-1][:-1]),
                               field["pad_vddio_ff"] - field["landing_crossover_ff"], places=7)
        self.assertAlmostEqual(
            float(shunt.split()[-1][:-1]) + float(coupling.split()[-1][:-1]),
            52.090137 - field["deck_ff"] + field["field_ff"] - field["landing_crossover_ff"], places=7,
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


@unittest.skipIf(db is None, "klayout is not installed")
class LandingPartition(unittest.TestCase):
    def test_only_other_nets_remove_substrate_area(self):
        sys.path.insert(0, str(STUDY))
        from landing_partition import exposed_region

        def box(x0, x1):
            return db.Region(db.Box(x0, 0, x1, 10))

        pad, same_net, other_net = box(0, 100), box(10, 30), box(50, 90)
        exposed = exposed_region(pad, [same_net + other_net], [same_net])
        self.assertEqual(exposed.area(), 600)
        self.assertEqual(exposed_region(pad, [same_net], [same_net]).area(), pad.area())


if __name__ == "__main__":
    unittest.main()
