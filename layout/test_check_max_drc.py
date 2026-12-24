#!/usr/bin/env python3
"""Self-tests for layout/check_max_drc.py: the four-rule maximum-deck regression (#614).

PDK-free and klayout-free: every verdict is driven through the record checker with
synthetic reports and with the committed record. Each property the checker claims is
exercised both ways, so a seeded defect fails for the stated reason.

Run: python3 -I layout/test_check_max_drc.py
"""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_max_drc as m  # noqa: E402

ROOT = HERE.parent
RECORD = HERE / "records/20261224T042830Z/maximal_drc.json"
STREAM = HERE / "aib_io_column.gds"
CHECKER = HERE / "check_max_drc.py"
STREAM_SHA = hashlib.sha256(STREAM.read_bytes()).hexdigest()

LYRDB = """<report-database><top-cell>aib_io_column</top-cell><categories>
<category><name>'M1.c1'</name><description>d1</description></category>
<category><name>'LU.a'</name><description>d4</description></category>
<category><name>'pSD.i'</name><description>d2</description></category>
<category><name>'M2.d'</name><description>d3</description></category>
<category><name>'Pad.d1R'</name><description>d5</description></category>
</categories><items>
<item><category>'M2.d'</category></item><item><category>'Pad.d1R'</category></item>
<item><category>'Pad.d1R'</category></item></items></report-database>
"""
STDOUT = ("Rule M1.c1: 0 error(s)\nRule pSD.i: 0 error(s)\nRule M2.d: 1 error(s)\n"
          "Rule LU.a: 0 error(s)\nRule Pad.d1R: 2 error(s)\n"
          "Number of DRC errors for maximum rule set: 3\n")


def good():
    """A minimal record that passes: consistent counts, every gated rule at its ceiling."""
    counts = {rule: 1 for rule in m.RULES}
    return {
        "stream_sha256": STREAM_SHA,
        "klayout_version": "KLayout 0.30.12",
        "top": "aib_io_column",
        "runset": "sg13g2_maximal.drc",
        "runset_sha256": "9516612355c2d96aaffd15281727816b52cda43beffbcc54df42488aaac812db",
        "run_mode": "flat",
        "pdk_release_tag": "v0.3.0",
        "deck_categories": 5,
        "rules_reported": sorted(m.RULES),
        "deck_reported_total": 5,
        "deck_rules_printed": 5,
        "xml_counts_by_rule": {**counts, "Pad.d1R": 1},
        "stdout_counts_by_rule": {**counts, "Pad.d1R": 1},
        "total_markers": 5,
        "markers_by_rule": counts,
        "rule_text": {rule: f"description of {rule}" for rule in m.RULES},
        "other_markers_by_rule": {"Pad.d1R": 1},
        "counting_method": m.COUNTING_METHOD,
    }


def limits():
    return {"top": "aib_io_column", "runset": "sg13g2_maximal.drc", "run_mode": "flat",
            "runset_sha256": "9516612355c2d96aaffd15281727816b52cda43beffbcc54df42488aaac812db",
            "klayout_version": "KLayout 0.30.12", "deck_categories": 5, "ceilings": {rule: 1 for rule in m.RULES}}


def run_checker(*args):
    return subprocess.run([sys.executable, "-I", str(CHECKER), *map(str, args)],
                          capture_output=True, text=True)


class RecordTests(unittest.TestCase):
    def verdict(self, record, lim=None):
        try:
            m.check_record(record, STREAM_SHA, lim or limits())
            return None
        except (ValueError, TypeError, KeyError) as exc:
            return str(exc)

    def test_a_consistent_record_at_its_ceilings_passes(self):
        self.assertIsNone(self.verdict(good()))

    def test_one_marker_over_a_ceiling_fails_and_names_the_rule(self):
        for rule in m.RULES:
            with self.subTest(rule=rule):
                record = good()
                record["markers_by_rule"][rule] += 1
                record["xml_counts_by_rule"][rule] += 1
                record["stdout_counts_by_rule"][rule] += 1
                record["total_markers"] += 1
                record["deck_reported_total"] += 1
                message = self.verdict(record)
                self.assertIsNotNone(message)
                self.assertIn(f"{rule} has 2 markers, ceiling 1", message)

    def test_a_lower_count_passes_and_the_ceiling_decides(self):
        record = good()
        record["markers_by_rule"]["M2.d"] = 0
        record["xml_counts_by_rule"]["M2.d"] = 0
        record["stdout_counts_by_rule"]["M2.d"] = 0
        record["total_markers"] -= 1
        record["deck_reported_total"] -= 1
        self.assertIsNone(self.verdict(record))
        tight = limits()
        tight["ceilings"]["M2.d"] = 0
        self.assertIn("M2.d has 1 markers, ceiling 0", self.verdict(good(), tight))

    def test_a_missing_rule_category_fails(self):
        record = good()
        record["rules_reported"] = [r for r in m.RULES if r != "LU.a"]
        self.assertIn("no category for ['LU.a']", self.verdict(record))

    def test_every_gated_rule_must_be_counted(self):
        record = good()
        del record["markers_by_rule"]["pSD.i"]
        self.assertIn("must carry exactly", self.verdict(record))

    def test_mismatched_provenance_fails(self):
        for key, value in (("stream_sha256", "0" * 64), ("runset_sha256", "f" * 64),
                           ("run_mode", "deep"), ("top", "aib_io_tx"),
                           ("klayout_version", "KLayout 0.29.0"), ("runset", "sg13g2.drc"),
                           ("counting_method", "hierarchical items"), ("pdk_release_tag", "v0.2.0")):
            with self.subTest(key=key):
                record = good()
                record[key] = value
                message = self.verdict(record)
                self.assertIsNotNone(message)
                self.assertIn(key, message)

    def test_an_incomplete_run_fails(self):
        seeds = {
            "totalMarkers": lambda r: r.update(total_markers=6),
            "deckTotal": lambda r: r.update(deck_reported_total=6),
            "noDeckTotal": lambda r: r.update(deck_reported_total=None),
            "perRuleSum": lambda r: r["other_markers_by_rule"].update({"Pad.d1R": 0}),
            "missingKey": lambda r: r.pop("rules_reported"),
            "bool": lambda r: r["markers_by_rule"].update({"M2.d": True}),
            "negative": lambda r: r["markers_by_rule"].update({"M2.d": -1}),
            "float": lambda r: r["markers_by_rule"].update({"M2.d": 1.0}),
            "gatedRuleInOthers": lambda r: r["other_markers_by_rule"].update({"M2.d": 1}),
            "emptyRuleText": lambda r: r["rule_text"].update({"M2.d": ""}),
            "noPdkRelease": lambda r: r.update(pdk_release_tag=""),
            "tooFewRules": lambda r: r.update(deck_categories=2),
            "tooFewPrintedRules": lambda r: r.update(deck_rules_printed=4),
            "missingZeroRule": lambda r: r["stdout_counts_by_rule"].pop("LU.a"),
            "contradictoryRule": lambda r: r["stdout_counts_by_rule"].update({"LU.a": 0}),
        }
        for name, seed in seeds.items():
            with self.subTest(seed=name):
                record = good()
                seed(record)
                self.assertIsNotNone(self.verdict(record))

    def test_the_ceilings_file_must_be_explicit(self):
        self.assertEqual(set(m.load_limits()["ceilings"]), set(m.RULES))
        for name, seed in (("missingRule", lambda l: l["ceilings"].pop("LU.a")),
                           ("extraRule", lambda l: l["ceilings"].update({"Foo.a": 0})),
                           ("negative", lambda l: l["ceilings"].update({"M2.d": -1})),
                           ("bool", lambda l: l["ceilings"].update({"M2.d": False})),
                           ("noPin", lambda l: l.pop("runset_sha256"))):
            with self.subTest(seed=name):
                lim = limits()
                seed(lim)
                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / "ceilings.json"
                    path.write_text(json.dumps(lim))
                    with self.assertRaises(ValueError):
                        m.load_limits(path)


class CommittedRecordTests(unittest.TestCase):
    def test_the_committed_record_passes_against_the_shipped_stream(self):
        record = json.loads(RECORD.read_text())
        m.check_record(record, STREAM_SHA, m.load_limits())
        self.assertEqual(record["stream_sha256"], STREAM_SHA)

    def test_cli_pass_case(self):
        r = run_checker("--check-record", RECORD, STREAM)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"matches stream {STREAM_SHA[:8]}", r.stdout)

    def test_cli_negative_control_one_increased_count(self):
        record = json.loads(RECORD.read_text())
        ceiling = m.load_limits()["ceilings"]["M2.d"]
        record["markers_by_rule"]["M2.d"] = ceiling + 1
        record["xml_counts_by_rule"]["M2.d"] = ceiling + 1
        record["stdout_counts_by_rule"]["M2.d"] = ceiling + 1
        record["total_markers"] += 1
        record["deck_reported_total"] += 1
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "seeded.json"
            path.write_text(json.dumps(record))
            r = run_checker("--check-record", path, STREAM)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn(f"M2.d has {ceiling + 1} markers, ceiling {ceiling}", r.stderr)

    def test_cli_incomplete_rule_coverage(self):
        record = json.loads(RECORD.read_text())
        record["deck_rules_printed"] = 4
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "incomplete.json"
            path.write_text(json.dumps(record))
            r = run_checker("--check-record", path, STREAM)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("stdout rule counts", r.stderr)

    def test_cli_negative_control_another_stream(self):
        with tempfile.TemporaryDirectory() as tmp:
            other = Path(tmp) / "other.gds"
            other.write_bytes(STREAM.read_bytes() + b"\0")
            r = run_checker("--check-record", RECORD, other)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("the stream hashes to", r.stderr)

    def test_an_unknown_flag_exits_2(self):
        self.assertEqual(run_checker("--chek").returncode, 2)


class ParseTests(unittest.TestCase):
    def parse(self, lyrdb=LYRDB, stdout=STDOUT, top="aib_io_column"):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "r.lyrdb"
            path.write_text(lyrdb)
            return m.parse_report(path, stdout, top)

    def test_counts_come_from_the_items_by_category(self):
        categories, counts, total, lines = self.parse()
        self.assertEqual(dict(counts), {"M2.d": 1, "Pad.d1R": 2})
        self.assertEqual(total, 3)
        self.assertEqual(dict(lines), {"M1.c1": 0, "pSD.i": 0, "M2.d": 1, "LU.a": 0, "Pad.d1R": 2})
        self.assertEqual(categories["M2.d"], "d3")

    def test_a_rule_the_deck_prints_twice_is_the_sum_of_its_lines(self):
        twice = STDOUT.replace("Rule Pad.d1R: 2 error(s)", "Rule Pad.d1R: 1 error(s)\nRule Pad.d1R: 1 error(s)")
        self.assertEqual(self.parse(stdout=twice)[1]["Pad.d1R"], 2)
        with self.assertRaisesRegex(ValueError, "Pad.d1R: 2 markers in the report, 1 on the deck"):
            self.parse(stdout=STDOUT.replace("Rule Pad.d1R: 2 error(s)", "Rule Pad.d1R: 0 error(s)\nRule Pad.d1R: 1 error(s)"))

    def test_a_truncated_or_failed_run_fails(self):
        with self.assertRaisesRegex(ValueError, "deck total 4"):
            self.parse(stdout=STDOUT.replace("set: 3", "set: 4"))
        with self.assertRaisesRegex(ValueError, "expected one"):
            self.parse(stdout=STDOUT.splitlines()[0] + "\n")
        with self.assertRaisesRegex(ValueError, "expected one"):
            self.parse(stdout=STDOUT + STDOUT)
        with self.assertRaisesRegex(ValueError, "2 markers in the report, 1 on the deck"):
            self.parse(stdout=STDOUT.replace("Pad.d1R: 2", "Pad.d1R: 1")
                       .replace("set: 3", "set: 2"))
        with self.assertRaisesRegex(ValueError, "M2.d: 1 markers in the report, 0 on the deck"):
            self.parse(stdout=STDOUT.replace("M2.d: 1", "M2.d: 0"))

    def test_missing_or_contradictory_zero_rule_fails(self):
        with self.assertRaisesRegex(ValueError, "missing on stdout .*LU.a"):
            self.parse(stdout=STDOUT.replace("Rule LU.a: 0 error(s)\n", ""))
        with self.assertRaisesRegex(ValueError, "LU.a: 0 markers in the report, 1 on the deck"):
            self.parse(stdout=STDOUT.replace("LU.a: 0", "LU.a: 1"))
        with self.assertRaisesRegex(ValueError, "missing in XML .*Unknown.a"):
            self.parse(stdout=STDOUT + "Rule Unknown.a: 0 error(s)\n")

    def test_a_wrong_top_cell_or_undeclared_category_fails(self):
        with self.assertRaisesRegex(ValueError, "top cell is 'aib_io_tx'"):
            self.parse(lyrdb=LYRDB.replace("aib_io_column", "aib_io_tx"))
        with self.assertRaisesRegex(ValueError, "did not declare: \\['M3.d'\\]"):
            self.parse(lyrdb=LYRDB.replace("'M2.d'</category></item>",
                                          "'M3.d'</category></item>"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
