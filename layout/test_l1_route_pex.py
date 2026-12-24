#!/usr/bin/env python3
"""Self-tests for layout/l1_route_pex.py --check-record: the compensation capacitor (#635).

PDK-free and klayout-free. The checker re-derives the record from the raw report and the
compensation capacitor each lane names, so it must accept a self-consistent record whatever
that capacitor is, and still refuse one whose verdict does not follow from it. The fixtures
are the committed record, re-derived with a capacitor, written into a scratch tree laid out
like the repo (the shipped stream and the pin beside the record directory), so the checker's
binding asserts run as they do on the real tree.

Run: python3 -I layout/test_l1_route_pex.py
"""
import copy
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import l1_route_pex as m  # noqa: E402

ROOT = HERE.parent
COMMITTED = HERE / "records/20261224T044801Z"
CHECKER = HERE / "l1_route_pex.py"
# Brings the route's line C, 0.386033 pF, to the centre of the 0.48 to 0.72 pF band.
CENTRE_PF = 0.214
DOES_NOT_FOLLOW = "record does not follow from the raw report"


def compensated(capacitors):
    """The committed record re-derived with `capacitors` (pF, one value or one per lane): what a
    run with that compensation capacitor drawn would have recorded."""
    report = json.loads((COMMITTED / m.REPORT).read_text())
    return m.build_record(COMMITTED, report, capacitors)


def reworded(record, lane, **fields):
    """A copy of `record` with `fields` overwritten on one lane, leaving the rest as it was."""
    record = copy.deepcopy(record)
    record["lanes"][lane].update(fields)
    return record


class CheckRecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.root = Path(scratch.name)
        cls.directory = cls.root / COMMITTED.relative_to(ROOT)
        cls.directory.mkdir(parents=True)
        (cls.root / "signoff").mkdir()
        for source in (m.GDS, ROOT / "signoff/KLT_VERSION", COMMITTED / m.REPORT):
            shutil.copy(source, cls.root / source.relative_to(ROOT))
        cls.committed = json.loads((COMMITTED / m.RECORD).read_text())

    def check(self, record):
        """The checker's refusal of `record`, written into the scratch tree, or None if it passes."""
        (self.directory / m.RECORD).write_text(json.dumps(record, indent=1) + "\n")
        with mock.patch.object(m, "ROOT", self.root), \
                mock.patch.object(m, "GDS", self.root / m.GDS.relative_to(ROOT)), \
                redirect_stdout(io.StringIO()):
            try:
                m.check_record(self.directory)
            except AssertionError as refusal:
                return str(refusal)
        return None

    def test_the_committed_record_with_no_capacitor_passes(self):
        self.assertEqual({lane["c_compensation_pf"] for lane in self.committed["lanes"]}, {0.0})
        self.assertIsNone(self.check(self.committed))

    def test_the_committed_record_passes_through_the_command_line(self):
        r = subprocess.run([sys.executable, "-I", str(CHECKER), "--check-record", str(COMMITTED)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_a_self_consistent_capacitor_record_passes(self):
        record = compensated(CENTRE_PF)
        lane = record["lanes"][0]
        self.assertEqual((lane["c_compensation_pf"], lane["c_line_pf"]), (CENTRE_PF, 0.600033))
        self.assertEqual((lane["c_line_in_band"], lane["status"]), (True, "pass"))
        self.assertEqual(record["summary"]["status"], "pass")
        self.assertIsNone(self.check(record))

    def test_the_capacitor_may_differ_per_lane(self):
        capacitors = [CENTRE_PF] * len(m.WIRES)
        capacitors[m.WIRES.index("CLK")] = capacitors[m.WIRES.index("CLKB")] = 0.2
        record = compensated(capacitors)
        self.assertEqual({lane["c_line_pf"] for lane in record["lanes"]}, {0.600033, 0.586033})
        self.assertIsNone(self.check(record))

    def test_one_value_and_one_per_lane_derive_the_same_record(self):
        report = json.loads((COMMITTED / m.REPORT).read_text())
        self.assertEqual(m.build_record(COMMITTED, report, 0.0),
                         m.build_record(COMMITTED, report, [0.0] * len(m.WIRES)))

    def test_a_capacitor_per_lane_must_name_every_lane(self):
        report = json.loads((COMMITTED / m.REPORT).read_text())
        with self.assertRaisesRegex(AssertionError, "one compensation capacitor per lane"):
            m.build_record(COMMITTED, report, [0.0] * (len(m.WIRES) - 1))

    def test_a_verdict_that_does_not_follow_from_the_capacitor_fails(self):
        drawn = compensated(CENTRE_PF)
        for name, record in (
            ("the capacitor is raised and the verdict left as it was",
             reworded(drawn, 0, c_compensation_pf=CENTRE_PF + 0.05)),
            ("the verdict claims the band and the capacitor says none was drawn",
             reworded(self.committed, 0, c_line_pf=0.600033, c_line_in_band=True, status="pass", failures=[])),
            ("one lane's capacitor is dropped",
             reworded(drawn, 3, c_compensation_pf=0.0)),
        ):
            with self.subTest(name):
                self.assertEqual(self.check(record), DOES_NOT_FOLLOW)

    def test_a_capacitor_that_is_not_a_capacitance_fails(self):
        for name, record in (
            ("null", reworded(self.committed, 0, c_compensation_pf=None)),
            ("a string", reworded(self.committed, 0, c_compensation_pf="0.214")),
            ("negative, though the verdict follows from it", compensated(-0.1)),
        ):
            with self.subTest(name):
                self.assertEqual(self.check(record), "lane 0: c_compensation_pf is not a capacitance")

    def test_a_lane_without_a_capacitor_fails(self):
        record = copy.deepcopy(self.committed)
        del record["lanes"][3]["c_compensation_pf"]
        with self.assertRaises(KeyError):
            self.check(record)


if __name__ == "__main__":
    unittest.main(verbosity=2)
