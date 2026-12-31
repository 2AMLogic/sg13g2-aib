#!/usr/bin/env python3
"""Self-tests for layout/l1_coupling_pex.py --check-record: the L1 lane coupling record (#635).

PDK-free and klayout-free. Every refusal the checker claims is driven through it on scratch
copies of the committed record: the report saying the lateral pass did not run, an adjacent
lane pair missing or unlike on its two sides, a coupling to something that is not a lane, a
value that does not follow from the report, another stream, a moved report, and a supplemented
record that moved or reads another route R or ground C. The scratch tree is laid out like the
repo, so the checker's binding asserts run as they do on the real tree.

Run: python3 -I layout/test_l1_coupling_pex.py
"""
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
import l1_coupling_pex as c  # noqa: E402

ROOT = HERE.parent
COUPLING = HERE / "records/20261231T185103Z"
PINNED = HERE / "records/20261231T183612Z"
CHECKER = HERE / "l1_coupling_pex.py"


def coupled_entry(net, lane_name):
    """The `coupled[]` entry of `net` for the lane net named `lane_name`."""
    return next(entry for entry in net["coupled"] if entry["net"] == lane_name)


class CheckRecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.root = Path(scratch.name)
        cls.directory = cls.root / COUPLING.relative_to(ROOT)
        cls.directory.mkdir(parents=True)
        (cls.root / "signoff").mkdir()
        cls.pinned = cls.root / PINNED.relative_to(ROOT)
        cls.pinned.mkdir()
        for source in (c.GDS, ROOT / "signoff/KLT_VERSION", COUPLING / c.REPORT, PINNED / c.PINNED_RECORD):
            shutil.copy(source, cls.root / source.relative_to(ROOT))
        cls.committed = json.loads((COUPLING / c.RECORD).read_text())

    def check(self, edit_record=None, edit_report=None, edit_pinned=None, unbound=None):
        """The checker's refusal of a scratch copy carrying the edits, or None if it passes. Each
        file's hash in the record follows the edited file, except the one named by `unbound`."""
        report = json.loads((COUPLING / c.REPORT).read_text())
        if edit_report:
            edit_report(report)
        (self.directory / c.REPORT).write_text(json.dumps(report, indent=1) + "\n")
        shutil.copy(PINNED / c.PINNED_RECORD, self.pinned / c.PINNED_RECORD)
        if edit_pinned:
            pinned = json.loads((self.pinned / c.PINNED_RECORD).read_text())
            edit_pinned(pinned)
            (self.pinned / c.PINNED_RECORD).write_text(json.dumps(pinned, indent=1) + "\n")
        record = json.loads((COUPLING / c.RECORD).read_text())
        if unbound != "report":
            record["extraction"]["content_hash"] = c.sha((self.directory / c.REPORT).read_bytes())
        if unbound != "pinned":
            record["supplements"]["content_hash"] = c.sha((self.pinned / c.PINNED_RECORD).read_bytes())
        if edit_record:
            edit_record(record)
        (self.directory / c.RECORD).write_text(json.dumps(record, indent=1) + "\n")
        with mock.patch.object(c, "ROOT", self.root), \
                mock.patch.object(c, "GDS", self.root / c.GDS.relative_to(ROOT)), \
                redirect_stdout(io.StringIO()):
            try:
                c.check_record(self.directory)
            except AssertionError as refusal:
                return str(refusal)
        return None

    def test_the_committed_record_passes(self):
        self.assertIsNone(self.check())
        result = subprocess.run(
            [sys.executable, "-I", str(CHECKER), "--check-record", str(COUPLING)],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_the_committed_record_measures_what_the_readme_states(self):
        record = self.committed
        report = json.loads((COUPLING / c.REPORT).read_text())
        self.assertEqual(report["parasitics"]["lateral_coupling"], "computed")
        self.assertEqual(record["tool"]["klt_version"], "0.10.9")
        self.assertEqual(record["stream"], json.loads((PINNED / c.PINNED_RECORD).read_text())["stream"])
        summary = record["summary"]
        self.assertEqual((summary["lanes"], summary["adjacent_pairs"]), (24, 23))
        self.assertEqual((summary["c_coupling_ff_min"], summary["c_coupling_ff_max"], summary["c_coupling_ff_total"]),
                         (283.580896, 531.63098, 10647.3087))
        self.assertEqual((summary["c_to_neighbours_ff_min"], summary["c_to_neighbours_ff_max"]),
                         (283.580896, 1062.17672))
        pairs = {(row["lane"], n["lane"]): n["c_coupling_ff"] for row in record["lanes"] for n in row["neighbours"]}
        self.assertEqual(sorted(k for k in pairs if k[0] < k[1]), [(k, k + 1) for k in range(23)])
        self.assertEqual((min(pairs.values()), max(pairs.values())), (283.580896, 531.63098))
        self.assertEqual((pairs[22, 23], pairs[13, 14]), (283.580896, 531.63098))
        self.assertEqual((pairs[10, 11], pairs[11, 12], pairs[12, 13]), (517.539, 520.34121, 529.276368))
        # On TopMetal2 throughout; lanes 15 and 16 also face on TopMetal1, their capacitors' islands.
        levels = {(row["lane"], n["lane"]): n["lateral_levels"] for row in record["lanes"] for n in row["neighbours"]}
        self.assertEqual({pair: lv for pair, lv in levels.items() if lv != [6]},
                         {(15, 16): [5, 6], (16, 15): [5, 6]})
        self.assertEqual({(15, 16): pairs[15, 16]}, {(15, 16): 497.936884})

    def test_a_report_whose_lateral_pass_did_not_run_fails(self):
        for name, value in (("unmodelled", "unmodelled"), ("absent", None)):
            with self.subTest(name):
                refusal = self.check(edit_report=lambda r: r["parasitics"].__setitem__("lateral_coupling", value))
                self.assertEqual(refusal, f"the extractor did not compute lateral coupling ({value!r})")

    def test_an_adjacent_pair_missing_or_unlike_on_its_two_sides_fails(self):
        def drop(report):
            net = next(n for n in report["parasitics"]["nets"] if n["net"] == "PAD|PAD$12")
            net["coupled"].remove(coupled_entry(net, "PAD|PAD$1|PAD$11"))

        def disagree(report):
            coupled_entry(next(n for n in report["parasitics"]["nets"] if n["net"] == "PAD|PAD$12"),
                          "PAD|PAD$1|PAD$11")["capacitance_ff"] += 1.0

        for name, edit in (("missing from one side", drop), ("unlike on its two sides", disagree)):
            with self.subTest(name):
                self.assertEqual(self.check(edit_report=edit),
                                 "lanes 11 and 12: their mutual coupling is missing or not alike on both sides")

    def test_a_coupling_to_something_that_is_not_a_lane_fails(self):
        def to_supply(report):
            net = next(n for n in report["parasitics"]["nets"] if n["net"] == "PAD|PAD$12")
            coupled_entry(net, "PAD|PAD$13")["net"] = "VSS"

        self.assertEqual(self.check(edit_report=to_supply), "lane 12 couples to VSS, which is not a lane")

    def test_a_value_that_does_not_follow_from_the_report_fails(self):
        def raised(record):
            record["lanes"][12]["neighbours"][1]["c_coupling_ff"] = 529.276368 + 1.0

        self.assertEqual(self.check(edit_record=raised), "record does not follow from the raw report")

    def test_another_stream_a_moved_report_or_a_moved_supplemented_record_fails(self):
        self.assertEqual(self.check(edit_record=lambda r: r["stream"].__setitem__("content_hash", "sha256:" + "0" * 64)),
                         "record does not bind the shipped stream")
        self.assertEqual(self.check(edit_report=lambda r: r["parasitics"].__setitem__("cc_count", 22), unbound="report"),
                         "raw report moved")
        self.assertEqual(self.check(edit_pinned=lambda p: p["lanes"][0].__setitem__("c_route_pf", 0.4), unbound="pinned"),
                         "the supplemented record moved")

    def test_another_route_r_or_ground_c_in_the_supplemented_record_fails(self):
        for field, value in (("c_route_pf", 0.4), ("r_ohm_typ", 16.5)):
            with self.subTest(field):
                self.assertEqual(self.check(edit_pinned=lambda p: p["lanes"][7].__setitem__(field, value)),
                                 f"lane 7: route R or ground C differs from the supplemented record")


if __name__ == "__main__":
    unittest.main(verbosity=2)
