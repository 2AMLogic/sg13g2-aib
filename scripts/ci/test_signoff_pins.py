#!/usr/bin/env python3
"""Self-tests of the signoff, attestation and pin checkers: each must accept a
good input and reject a seeded-bad one.

Stdlib only; PDK-free. Run alone: python3 -I scripts/ci/test_signoff_pins.py
python3 -I drops this directory from sys.path, hence the inserts below (the
check_design_sources.py idiom).
"""
import gzip
import hashlib
import json
import posixpath
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_characterization_report import row_table  # noqa: E402
import manifest_pins  # noqa: E402  (the one manifest pin definition, #283)
from _checker_test_helpers import HERE, REPO, run  # noqa: E402

ATTESTED = HERE / "check_attested_paths.py"
KLT_PIN = HERE / "check_inventory_klt_pin.py"
GEN = HERE / "gen_characterization_report.py"
SRC = HERE / "check_design_sources.py"
SDF7 = HERE / "check_item7_sdf.py"
PNR_PINS = HERE / "check_pnr_pins.py"
EV_PINS = HERE / "check_evidence_pins.py"
IO_COLUMN = REPO / "layout/check_io_column.py"
SLOTS_RECORD = "layout/stats/io_column_slots.json"
STREAM = "layout/aib_io_column.gds"


class AttestedPathsTests(unittest.TestCase):
    """The hash-bound attested-path guard: a good tree passes, drift bites.

    The fixture keeps the two skip classes hostile on purpose: the inventory
    file holds invalid JSON (so ever reading it as an envelope would fail the
    good tree) and the envelope with no attestation block is bare.
    """

    ENV = "signoff/attest/item10.json"

    def scenario(self, mutate=None, extra=None):
        """One consistent envelope over README.md; `extra` adds fixtures,
        `mutate` seeds the bad state. Returns the checker's CompletedProcess."""
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            att = root / "signoff/attest"
            att.mkdir(parents=True)
            (root / "README.md").write_text("# attest me\n")
            digest = hashlib.sha256((root / "README.md").read_bytes()).hexdigest()
            env = {
                "schema_version": 1, "kind": "generic", "status": "pass", "t1_item": 10,
                "source": "signoff/attest/item10.inventory.json",
                "attestation": {
                    "producer": "klt signoff --attest",
                    "hash_algorithm": "sha256-raw-bytes",
                    "checks": [
                        {"check": "present", "role": "hygiene", "path": "README.md",
                         "passed": True, "content_hash": "sha256:" + digest},
                        {"check": "command", "role": "audit", "name": "self-test",
                         "argv": ["/usr/bin/python3", "-I", "scripts/ci/test_checkers.py"],
                         "cwd": ".", "exit_status": 0, "passed": True},
                    ],
                },
            }
            (att / "item10.json").write_text(json.dumps(env))
            (att / "item10.inventory.json").write_text("{ not even json")
            (att / "item8.json").write_text(json.dumps({"t1_item": 8, "status": "pass"}))
            if extra:
                extra(root)
            if mutate:
                mutate(root)
            return run(ATTESTED, "--root", root)

    def test_good_tree_passes(self):
        self.assertEqual(self.scenario().returncode, 0)

    def test_drifted_bytes_fail_and_name_the_repair(self):
        def bad(r):
            (r / "README.md").write_text("# edited without re-attesting\n")
        p = self.scenario(bad)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("README.md", p.stderr)
        self.assertIn(self.ENV, p.stderr)
        self.assertIn("klt signoff --attest", p.stderr)
        self.assertIn("KLT_VERSION", p.stderr)

    def test_deleted_attested_path_fails(self):
        p = self.scenario(lambda r: (r / "README.md").unlink())
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("README.md", p.stderr)

    def test_subdirectory_envelopes_are_walked(self):
        def extra(r):
            target = r / "verification/tb_top.v"
            target.parent.mkdir(parents=True)
            target.write_text("module tb_top; endmodule\n")
            digest = hashlib.sha256(target.read_bytes()).hexdigest()
            env = {"t1_item": 5, "source": "signoff/attest/item5-digital/x.inventory.json",
                   "attestation": {"hash_algorithm": "sha256-raw-bytes", "checks": [
                       {"check": "present", "role": "testbench", "path": "verification/tb_top.v",
                        "passed": True, "content_hash": "sha256:" + digest}]}}
            (r / "signoff/attest/item5-digital").mkdir()
            (r / "signoff/attest/item5-digital/fv_top.json").write_text(json.dumps(env))
        self.assertEqual(self.scenario(extra=extra).returncode, 0)

        def bad(r):
            (r / "verification/tb_top.v").write_text("changed\n")
        p = self.scenario(extra=extra, mutate=bad)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("verification/tb_top.v", p.stderr)

    def test_envelope_without_present_members_is_skipped(self):
        def extra(r):
            env = {"t1_item": 2, "attestation": {"checks": [
                {"check": "command", "role": "audit", "name": "x",
                 "argv": ["true"], "exit_status": 0, "passed": True}]}}
            (r / "signoff/attest/item2-analog.json").write_text(json.dumps(env))
        self.assertEqual(self.scenario(extra=extra).returncode, 0)

    def test_unparseable_envelope_fails_naming_the_file(self):
        def bad(r):
            (r / self.ENV).write_text("{")
        p = self.scenario(bad)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(self.ENV, p.stderr)

    def test_unsupported_hash_algorithm_fails(self):
        def extra(r):
            env_path = r / self.ENV
            env = json.loads(env_path.read_text())
            env["attestation"]["checks"][0]["content_hash"] = "md5:abc"
            env_path.write_text(json.dumps(env))
        p = self.scenario(extra=extra)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("unsupported hash", p.stderr)

    def test_present_entry_without_hash_fails(self):
        def extra(r):
            env_path = r / self.ENV
            env = json.loads(env_path.read_text())
            del env["attestation"]["checks"][0]["content_hash"]
            env_path.write_text(json.dumps(env))
        p = self.scenario(extra=extra)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("no content_hash", p.stderr)

    def test_zero_attested_paths_fails(self):
        with tempfile.TemporaryDirectory() as t:
            p = run(ATTESTED, "--root", t)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(str(Path(t).resolve()), p.stderr)
        self.assertIn("0 attested path(s) across 0 envelope(s)", p.stderr)

    def test_empty_attest_dir_fails(self):
        # distinct code path: the attest.is_dir() guard passes here and fails
        # in test_zero_attested_paths_fails
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "signoff/attest").mkdir(parents=True)
            p = run(ATTESTED, "--root", t)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("0 attested path(s) across 0 envelope(s)", p.stderr)

    def test_renamed_present_discriminator_fails(self):
        # the case an envelopes == 0 guard would miss: the envelope parses and
        # counts, but nothing is verified
        def bad(r):
            env_path = r / self.ENV
            env = json.loads(env_path.read_text())
            env["attestation"]["checks"][0]["check"] = "exists"
            env_path.write_text(json.dumps(env))
        p = self.scenario(bad)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("0 attested path(s) across 1 envelope(s)", p.stderr)

    def test_missing_hash_algorithm_fails(self):
        def bad(r):
            env_path = r / self.ENV
            env = json.loads(env_path.read_text())
            del env["attestation"]["hash_algorithm"]
            env_path.write_text(json.dumps(env))
        p = self.scenario(bad)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(self.ENV, p.stderr)

    def test_declared_algorithm_mismatch_fails_without_reattest_advice(self):
        # not test_unsupported_hash_algorithm_fails: that name is taken by the
        # per-entry content_hash prefix case, whose message carries the
        # re-attest repair on purpose. This one is a toolchain/checker gap --
        # the message must name the declared value and carry no such advice.
        def bad(r):
            env_path = r / self.ENV
            env = json.loads(env_path.read_text())
            env["attestation"]["hash_algorithm"] = "sha256-normalized"
            env_path.write_text(json.dumps(env))
        p = self.scenario(bad)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(self.ENV, p.stderr)
        self.assertIn("sha256-normalized", p.stderr)
        self.assertNotIn("klt signoff --attest", p.stderr)
        self.assertNotIn("re-attest", p.stderr)


class InventoryKltPinTests(unittest.TestCase):
    """The inventory-pin/envelope-version guard: a good tree passes, drift bites.

    The fixture mirrors the item 9 pair shape the guard exists for: the
    carrying inventory pins klt "0.9.0" and ngspice "ngspice-46", its paired
    envelope records the same klt version as provenance, and two skip-class
    inventories keep the hostility honest -- one valid inventory with no pins
    block (item 10's shape) and one carrying no klt pin next to an envelope
    that does not exist (item 1's shape), so ever pairing a non-carrying
    inventory would fail the good tree. The ngspice pin is compared against
    the newest pdk-smoke record instead, so the fixture seeds one under
    `sim/pdk-smoke/records/` by default.
    """

    INV = "signoff/attest/item9-analog.inventory.json"
    ENV = "signoff/attest/item9-analog.json"
    NEWEST_STAMP = "20261119T042213Z"

    def scenario(self, pin="0.9.0", version="0.9.0", ngspice_pin="ngspice-46",
                 records=None, mutate=None):
        """The item 9 analog pair plus the two skip-class inventories.

        `records` maps pdk-smoke stamp directory names to the tools.ngspice
        each record carries (a None value omits the field); None seeds the
        one landed newest record, {} seeds none.
        """
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            att = root / "signoff/attest"
            att.mkdir(parents=True)
            inv = {
                "schema_version": 1, "kind": "t1-attestation-inventory", "t1_item": 9,
                "testbenches": ["sim/bench.sh"], "cold_start": {"argv": ["sim/bench.sh"]},
                "pins": {"pdk": {"name": "IHP-Open-PDK"},
                         "tools": {"klt": pin, "ngspice": ngspice_pin}},
            }
            (att / "item9-analog.inventory.json").write_text(json.dumps(inv))
            env = {
                "schema_version": 1, "kind": "generic", "status": "pass", "t1_item": 9,
                "provenance": {"klt_version": version, "klayout_version": None},
            }
            (att / "item9-analog.json").write_text(json.dumps(env))
            (att / "item10.inventory.json").write_text(
                json.dumps({"schema_version": 1, "kind": "t1-attestation-inventory",
                            "t1_item": 10}))
            (att / "item1-digital.inventory.json").write_text(
                json.dumps({"schema_version": 1, "kind": "t1-attestation-inventory",
                            "t1_item": 1, "pins": {"tools": {"iverilog": "13.0"}}}))
            if records is None:
                records = {self.NEWEST_STAMP: "ngspice-46"}
            for stamp, ngspice in records.items():
                rec_dir = root / "sim/pdk-smoke/records" / stamp
                rec_dir.mkdir(parents=True)
                tools = {"ngspice": ngspice} if ngspice is not None else {}
                (rec_dir / "record.json").write_text(json.dumps(
                    {"record": "pdk-smoke", "utc_stamp": stamp, "tools": tools}))
            if mutate:
                mutate(root)
            return run(KLT_PIN, "--root", root)

    def test_good_tree_passes(self):
        self.assertEqual(self.scenario().returncode, 0)

    def test_pin_below_provenance_fails_and_names_the_repair(self):
        # The filed drift: inventory pinned 0.8.0, envelope produced by 0.9.0.
        p = self.scenario(pin="0.8.0")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(self.INV, p.stderr)
        self.assertIn(self.ENV, p.stderr)
        self.assertIn("0.8.0", p.stderr)
        self.assertIn("0.9.0", p.stderr)
        self.assertIn("klt signoff --attest 9", p.stderr)
        self.assertIn("KLT_VERSION", p.stderr)

    def test_pin_ahead_of_provenance_fails(self):
        # The mirror drift: pin bumped without the re-attest.
        p = self.scenario(version="0.8.0")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(self.INV, p.stderr)

    def test_missing_paired_envelope_fails(self):
        def bad(r):
            (r / self.ENV).unlink()
        p = self.scenario(mutate=bad)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(self.ENV, p.stderr)
        self.assertIn("missing", p.stderr)

    def test_null_klt_version_fails_without_reattest_advice(self):
        # A grader that stops recording provenance.klt_version is a
        # toolchain/checker gap, not tree drift: name it, carry no repair.
        def bad(r):
            env_path = r / self.ENV
            env = json.loads(env_path.read_text())
            env["provenance"]["klt_version"] = None
            env_path.write_text(json.dumps(env))
        p = self.scenario(mutate=bad)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(self.ENV, p.stderr)
        self.assertNotIn("re-attest", p.stderr)

    def test_unparseable_carrying_inventory_fails(self):
        def bad(r):
            (r / self.INV).write_text("{ not even json")
        p = self.scenario(mutate=bad)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(self.INV, p.stderr)

    def test_non_carrying_inventories_are_skipped(self):
        # item 1's shape: pins without klt, and no envelope to pair. The good
        # tree already proves the skip; this asserts it survives a missing
        # envelope for exactly that shape.
        self.assertEqual(self.scenario().returncode, 0)

    def test_zero_population_fails_loudly(self):
        # A schema rename that strips every pins.tools.klt must not turn the
        # guard into a silent pass.
        def bad(r):
            p = r / self.INV
            inv = json.loads(p.read_text())
            del inv["pins"]["tools"]["klt"]
            p.write_text(json.dumps(inv))
        p = self.scenario(mutate=bad)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("0 inventory klt pin", p.stderr)

    def test_renamed_suffix_leaves_zero_inventories_fails_loudly(self):
        # The zero-population shape a filename-suffix rename produces: no
        # *.inventory.json left at all, so "inventories present, none
        # carrying" never applies. Gating the guard on inventories existing
        # would exit 0 here.
        def bad(r):
            for f in sorted((r / "signoff/attest").glob("*.inventory.json")):
                f.rename(f.with_name(f.name.replace(".inventory.json", ".inv.json")))
        p = self.scenario(mutate=bad)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("0 inventory klt pin", p.stderr)
        self.assertIn("filename suffix", p.stderr)

    def test_ngspice_pin_vs_newest_record_drift_fails_and_names_both_fixes(self):
        # The filed drift (#368): the newest smoke record ran ngspice-47
        # while the inventory pinned ngspice-46.
        p = self.scenario(records={"20261017T215144Z": "ngspice-46",
                                   "20261119T042213Z": "ngspice-47"})
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(self.INV, p.stderr)
        self.assertIn(self.NEWEST_STAMP, p.stderr)
        self.assertIn("ngspice-46", p.stderr)
        self.assertIn("ngspice-47", p.stderr)
        self.assertIn("append-only", p.stderr)
        self.assertIn("re-run", p.stderr)
        self.assertIn("re-attest", p.stderr)

    def test_older_record_drift_is_not_checked(self):
        # Append-only history may legitimately differ; only the newest
        # record is compared.
        p = self.scenario(records={"20261017T215144Z": "ngspice-47",
                                   "20261119T042213Z": "ngspice-46"})
        self.assertEqual(p.returncode, 0)

    def test_same_day_stamp_ordering_picks_the_later_record(self):
        # Stamp directories sort lexicographically and their stamps are UTC,
        # so a later time-of-day stamp on the same date is the newest. The
        # older same-day record drifted; the guard must compare the newer
        # one and pass.
        p = self.scenario(records={"20261119T000247Z": "ngspice-47",
                                   "20261119T042213Z": "ngspice-46"})
        self.assertEqual(p.returncode, 0)

    def test_record_without_tools_ngspice_fails(self):
        # A record that drops the field must not read as a silent match.
        p = self.scenario(records={self.NEWEST_STAMP: None})
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("tools.ngspice", p.stderr)

    def test_no_records_fails_loudly(self):
        # Zero population must fail, not pass vacuously: a renamed records
        # path must not turn the ngspice guard off silently.
        p = self.scenario(records={})
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("no pdk-smoke record", p.stderr)

    def test_zero_ngspice_population_fails_loudly(self):
        # A schema rename stripping every pins.tools.ngspice must not turn
        # the guard into a silent pass (the klt vacuous-guard precedent).
        def bad(r):
            p = r / self.INV
            inv = json.loads(p.read_text())
            del inv["pins"]["tools"]["ngspice"]
            p.write_text(json.dumps(inv))
        p = self.scenario(mutate=bad)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("0 inventory ngspice pin", p.stderr)


class CharacterizationReportTests(unittest.TestCase):
    """The item 8 report and envelope must reproduce; a stale or tampered one must fail."""
    FILES = ("spec/target-spec.md", "measurements/row-evidence.json", "measurements/characterization-report.md",
             "signoff/attest/item8.json", "signoff/block-manifest.json", "layout/pnr/request.report.json",
             "signoff/attest/item5-digital")

    @classmethod
    def populate(cls, root):
        """Copy FILES plus every record the evidence rows cite, so a new record needs no edit here."""
        rows = json.loads((REPO / "measurements/row-evidence.json").read_text())["rows"]
        cited = {e["record"] for entries in rows.values() for e in entries}
        for f in cls.FILES + tuple(sorted(cited - set(cls.FILES))):
            dst = root / f
            dst.parent.mkdir(parents=True, exist_ok=True)
            if (REPO / f).is_dir():
                shutil.copytree(REPO / f, dst)
            else:
                shutil.copy(REPO / f, dst)

    def scenario(self, change=None, *args):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            self.populate(root)
            if change:
                change(root)
            return run(GEN, "--root", root, *args)

    def test_committed_report_is_fresh(self):
        self.assertEqual(self.scenario(None, "--check").returncode, 0)

    def test_report_edit_without_repin_fails(self):
        def edit(r):
            p = r / "measurements/characterization-report.md"
            p.write_text(p.read_text() + "x")
        self.assertNotEqual(self.scenario(edit, "--check").returncode, 0)

    def test_stale_manifest_hash_fails(self):
        def edit(r):
            p = r / "signoff/block-manifest.json"
            before = p.read_text()
            d = json.loads(before)
            entry = d["evidence"]["8.analog"]
            h = entry["content_hash"]
            # flip the last hex digit: independent of layout and leading digit
            entry["content_hash"] = h[:-1] + ("0" if h[-1] != "0" else "1")
            p.write_text(json.dumps(d, indent=2) + "\n")
            self.assertNotEqual(p.read_text(), before)
        self.assertNotEqual(self.scenario(edit, "--check").returncode, 0)

    def test_changed_record_makes_report_stale(self):
        def edit(r):
            p = r / "signoff/attest/item5-digital/sta_clk.json"
            p.write_text(p.read_text().replace("1647.47", "1647.48"))
        self.assertNotEqual(self.scenario(edit, "--check").returncode, 0)

    def test_failing_row_writes_fail_envelope(self):
        def edit(r):
            p = r / "signoff/attest/item5-digital/fv_shift_redundancy.json"
            d = json.loads(p.read_text())
            d["failed_count"] = 1
            p.write_text(json.dumps(d))
            self.assertEqual(run(GEN, "--root", r).returncode, 0)
            self.assertEqual(json.loads((r / "signoff/attest/item8.json").read_text())["status"], "fail")
        self.assertNotEqual(self.scenario(edit, "--check").returncode, 0)

    def test_row_without_record_is_listed(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            self.populate(root)
            run(GEN, "--root", root)
            rows = [l for l in (root / "measurements/characterization-report.md").read_text().splitlines() if l.startswith("| T-")]
            self.assertEqual(len(rows), 30)
            mapped = json.loads((root / "measurements/row-evidence.json").read_text())["rows"]
            unmapped = [l for l in rows if l.split("|")[1].strip() not in mapped]
            self.assertTrue(unmapped, "expected at least one spec row with no map entry")
            for line in unmapped:
                self.assertIn("not-yet-measured", line)

    def test_t09_historical_ch_and_l1_do_not_inherit_current_l2_peak_failure(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            checks = []
            for setup, peak in [("CH", 0.01), ("L1", 0.0074), ("L2", 0.2692231)]:
                record = f"{setup}.json"
                (root / record).write_text(json.dumps({"peak": peak}))
                checks.append(dict(record=record, field="peak", op="<=", value=0.25,
                                   scope="CH" if setup == "CH" else "TC", setup=setup,
                                   criterion="peak", corner="fast", basis="peak / VOS"))

            def report(historical):
                table, counts = row_table(root, [("T-09", "Pin excursions")],
                                          {"T-09": checks}, historical, set())
                return table[-1].split("|")[6].strip().split("<br>"), counts

            status, counts = report({"CH.json", "L1.json"})
            self.assertEqual(status, ["fail", "CH: not-yet-measured", "TC L1: not-yet-measured",
                                      "TC L2: fail (peak: fail, single-excursion duration: not-yet-measured)"])
            self.assertEqual(counts["fail"], 1)

            # With the L2 failure superseded, a current CH peak alone cannot pass T-09.
            status, counts = report({"L1.json", "L2.json"})
            self.assertEqual(status[0], "not-yet-measured")
            self.assertIn("CH: not-yet-measured (peak: pass, single-excursion duration: not-yet-measured)", status)
            self.assertIn("TC L2: not-yet-measured", status)
            self.assertEqual(counts["not-yet-measured"], 1)

            # A current observation can be reported while its formal citation is pending.
            checks[0]["supporting_only"] = True
            del checks[0]["op"], checks[0]["value"]
            status, counts = report({"L1.json"})
            self.assertIn("CH: measured (awaiting grading citation)", status)
            self.assertIn("TC L1: not-yet-measured", status)
            self.assertEqual(counts["fail"], 1)
            status, counts = report({"L1.json", "L2.json"})
            self.assertEqual(counts["not-yet-measured"], 1)

    def test_supporting_results_do_not_grade_the_row(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            self.populate(root)
            p = root / "measurements/row-evidence.json"
            evidence = json.loads(p.read_text())
            # T-06 passes. Cite its numbers for a second row as historical context.
            graded = evidence["rows"]["T-06"]
            supporting = [dict(e, supporting_only=True) for e in graded]
            evidence["rows"]["T-29"] = supporting
            # Borrow a failing L2 check. T-09 owns it, so T-06 still passes.
            l2 = next(e for e in evidence["rows"]["T-09"]
                      if "20261206T080342Z-tc" in e["record"] and e["field"] == "rows.T-09.binding.value")
            graded.append(dict(l2, supporting_only=True))
            p.write_text(json.dumps(evidence))
            result = run(GEN, "--root", root)
            self.assertEqual(result.returncode, 0, result.stderr)
            lines = (root / "measurements/characterization-report.md").read_text().splitlines()
            partial = next(line for line in lines if line.startswith("| T-29 |"))
            self.assertIn("| not-yet-measured |", partial)
            self.assertIn(supporting[0]["record"], partial)
            self.assertIn("| pass |", next(line for line in lines if line.startswith("| T-06 |")))

    def test_t19_d_pin_observations_cannot_grade_rx_pin_aperture(self):
        evidence = json.loads((REPO / "measurements/row-evidence.json").read_text())
        for stamp in ("20261123T094302Z", "20261228T041846Z"):
            record = f"sim/mc/records/{stamp}-t19/record.json"
            legs = [entry for entry in evidence["rows"]["T-19"] if entry["record"] == record]
            self.assertCountEqual([e["field"] for e in legs], ["result.max", "result.sigma_to_spec"])
            result = json.loads((REPO / record).read_text())["result"]
            # Exercise each actual D-pin record alone, including the passing
            # current-cell re-run. Neither a historical exclusion nor a
            # manifest gap should be needed to keep the RX-pin grade open.
            with tempfile.TemporaryDirectory() as t, self.subTest(stamp=stamp):
                root = Path(t)
                path = root / record
                path.parent.mkdir(parents=True)
                path.write_text(json.dumps({"result": result}))
                table, counts = row_table(root, [("T-19", "RX-pin aperture")],
                                          {"T-19": legs}, set(), set())
                self.assertEqual(counts["not-yet-measured"], 1)
                self.assertIn(f"{result['max']} (supporting only)", table[-1])
                self.assertIn(f"{result['sigma_to_spec']} (supporting only)", table[-1])

    def test_t19_current_mismatch_failure_takes_precedence_over_process_gap(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            mismatch = dict(record="mismatch.json", field="margin_ps", op=">=", value=0,
                            corner="sf/1.080V/125C", scope="BOTH", basis="RX-pin mismatch margin (ps)")
            for margin, expected in [(-1, "fail"), (0, "not-yet-measured")]:
                with self.subTest(margin=margin):
                    (root / mismatch["record"]).write_text(json.dumps({"margin_ps": margin}))
                    table, counts = row_table(root, [("T-19", "RX-pin aperture")],
                                              {"T-19": [mismatch]}, set(), {"T-19"})
                    self.assertEqual(counts[expected], 1)
                    self.assertEqual(table[-1].split("|")[6].strip(), expected)

    def test_supporting_only_citation_cannot_cover_manifest(self):
        def edit(root):
            p = root / "measurements/row-evidence.json"
            evidence = json.loads(p.read_text())
            for entry in evidence["rows"]["T-06"]:
                entry["supporting_only"] = True
            p.write_text(json.dumps(evidence))
        result = self.scenario(edit)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not grade", result.stderr)

    def test_historical_supporting_observation_cannot_borrow_a_limit(self):
        def edit(root):
            p = root / "measurements/row-evidence.json"
            evidence = json.loads(p.read_text())
            l1 = next(e for e in evidence["rows"]["T-29"] if "20261130T195241Z-l1" in e["record"])
            l1.update(op="==", value=0)
            p.write_text(json.dumps(evidence))
        result = self.scenario(edit)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("historical limit", result.stderr)

    def test_supporting_limit_requires_the_same_check_on_its_own_row(self):
        def edit(root):
            p = root / "measurements/row-evidence.json"
            evidence = json.loads(p.read_text())
            row = evidence["rows"]["T-09"]
            check = next(e for e in row if "20261206T080342Z-tc" in e["record"]
                         and e["field"] == "rows.T-09.binding.value")
            evidence["rows"]["T-01"].append(dict(check))
            check["value"] = 0.30
            p.write_text(json.dumps(evidence))
        result = self.scenario(edit)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("cite the same check and scope under T-09", result.stderr)

    def test_historical_reading_is_displayed_without_pass_credit(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            self.populate(root)
            p = root / "measurements/row-evidence.json"
            evidence = json.loads(p.read_text())
            record = evidence["rows"]["T-05"][0]["record"]
            evidence["historical_records"].append(record)
            p.write_text(json.dumps(evidence))
            envelope = root / "signoff/attest/item8.json"
            before = json.loads(envelope.read_text())["metrics"]
            self.assertEqual(run(GEN, "--root", root).returncode, 0)
            after = json.loads(envelope.read_text())["metrics"]
            self.assertEqual(after["rows_pass"], before["rows_pass"] - 1)
            self.assertEqual(after["rows_not_yet_measured"], before["rows_not_yet_measured"] + 1)
            lines = (root / "measurements/characterization-report.md").read_text().splitlines()
            row = next(line for line in lines if line.startswith("| T-05 |"))
            self.assertIn("Historical RTL simulation", row)
            self.assertIn("| not-yet-measured |", row)
            self.assertIn(record, row)

    def test_historical_record_cannot_satisfy_manifest_citation(self):
        def edit(root):
            p = root / "measurements/row-evidence.json"
            evidence = json.loads(p.read_text())
            evidence["historical_records"].append(evidence["rows"]["T-06"][0]["record"])
            p.write_text(json.dumps(evidence))
        out = self.scenario(edit)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("does not grade", out.stderr)

    def test_partial_row_keeps_its_readings_and_still_reports_a_failure(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            self.populate(root)
            manifest = root / "signoff/block-manifest.json"
            data = json.loads(manifest.read_text())
            row = next(r for r in data["spec_rows"]["5.analog"] if r["id"] == "T-06")
            row["gap"] = "One required measurement is outstanding"
            manifest.write_text(json.dumps(data))

            def report_row():
                result = run(GEN, "--root", root)
                self.assertEqual(result.returncode, 0, result.stderr)
                report = (root / "measurements/characterization-report.md").read_text()
                return next(line for line in report.splitlines() if line.startswith("| T-06 |"))

            partial = report_row()
            self.assertIn("| not-yet-measured |", partial)
            self.assertIn("simulated DC", partial)

            mapping = root / "measurements/row-evidence.json"
            evidence = json.loads(mapping.read_text())
            evidence["rows"]["T-06"][0]["value"] = 1  # the measured margin is under 0.1 V
            mapping.write_text(json.dumps(evidence))
            self.assertIn("| fail |", report_row())

    def test_manifest_cited_row_missing_from_map_fails(self):
        """A row the manifest cites as evidence must be graded, not silently not-yet-measured."""
        def drop(r):
            p = r / "measurements/row-evidence.json"
            d = json.loads(p.read_text())
            man = json.loads((r / "signoff/block-manifest.json").read_text())["evidence"]
            cited = [row for k in ("5.analog", "6.analog") for e in man[k] for row in e.get("rows", [])]
            victim = next(row for row in cited if row in d["rows"])
            del d["rows"][victim]
            p.write_text(json.dumps(d, indent=2) + "\n")
        out = self.scenario(drop, "--check")
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("does not grade", out.stderr)

    def test_map_citing_a_superseded_record_fails(self):
        """Citing some other record for a cited row is the same drift: the manifest's own record must be graded."""
        def repoint(r):
            p = r / "measurements/row-evidence.json"
            d = json.loads(p.read_text())
            man = json.loads((r / "signoff/block-manifest.json").read_text())["evidence"]
            cited = [(e["file"], row) for k in ("5.analog", "6.analog")
                     for e in man[k] for row in e.get("rows", [])]
            f, victim = next((f, row) for f, row in cited if row in d["rows"])
            keep = posixpath.dirname(f)
            for entry in d["rows"][victim]:
                if posixpath.dirname(entry["record"]) == keep:
                    entry["record"] = posixpath.join(keep + "-superseded", posixpath.basename(entry["record"]))
            p.write_text(json.dumps(d, indent=2) + "\n")
        out = self.scenario(repoint, "--check")
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("does not grade", out.stderr)

    def test_t02_t03_t04_pass_from_records_of_the_type_their_spec_rows_name(self):
        # T-02 `RTL`; T-03 `LAYOUT`, `RTL`; T-04 `NETLIST` (spec/target-spec.md, DR-0027).
        rows = json.loads((REPO / "measurements/row-evidence.json").read_text())["rows"]
        report = (REPO / "measurements/characterization-report.md").read_text().splitlines()
        for row in ("T-02", "T-03", "T-04"):
            line = next(l for l in report if l.startswith(f"| {row} |"))
            self.assertIn("| pass |", line, row)
            self.assertNotIn("not-yet-measured", line)
            for e in rows[row]:
                self.assertTrue((REPO / e["record"]).is_file(), e["record"])
        rtl = "signoff/attest/item5-digital/fv_datapath_n20.json"
        self.assertEqual({e["record"] for e in rows["T-02"]}, {rtl})
        self.assertEqual({posixpath.dirname(e["record"]) for e in rows["T-03"]},
                         {posixpath.dirname(rtl), "layout/stats"})
        self.assertEqual({e["record"] for e in rows["T-04"]}, {"sim/clock-path/clk_pair_structure.json"})
        t04 = next(l for l in report if l.startswith("| T-04 |"))
        self.assertIn("netlist connectivity on the modeled channel and measures nothing", t04)

    def test_t03_grades_twenty_tx_and_rx_wires_from_rtl_and_layout(self):
        rows = json.loads((REPO / "measurements/row-evidence.json").read_text())["rows"]["T-03"]
        rtl = [e for e in rows if e["record"].endswith("fv_datapath_n20.json")]
        layout = [e for e in rows if e["record"] == SLOTS_RECORD]
        self.assertEqual(sorted(e["basis"].split()[2] for e in rtl), ["RX", "TX"])
        self.assertEqual({e["field"] for e in rtl}, {"environment.parameters.N"})
        self.assertEqual(sorted(e["field"] for e in layout),
                         ["columns.aib_io_column_rx.data", "columns.aib_io_column_tx.data"])
        for e in rtl + layout:
            self.assertEqual((e["op"], e["value"]), ("==", 20), e["field"])
            self.assertFalse(e.get("supporting_only"), e["field"])

    def test_t03_record_with_19_data_slots_fails_the_row(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            self.populate(root)
            shutil.copy(REPO / STREAM, root / STREAM)
            p = root / SLOTS_RECORD
            record = json.loads(p.read_text())
            column = record["columns"]["aib_io_column_tx"]
            column["order"].remove("D19")   # a TX column drawn with 19 data slots
            column.update(slots=23, data=19, status="fail")
            record["status"] = "fail"
            p.write_text(json.dumps(record))
            # The record is faithful to what it read, so its integrity check passes it ...
            checked = run(IO_COLUMN, "--root", root, "--check-record", SLOTS_RECORD)
            self.assertEqual(checked.returncode, 0, checked.stderr)
            # ... and the row's grade is what fails: 19 is not the 20 the spec target names.
            result = run(GEN, "--root", root)
            self.assertEqual(result.returncode, 0, result.stderr)
            line = next(l for l in (root / "measurements/characterization-report.md").read_text().splitlines()
                        if l.startswith("| T-03 |"))
            self.assertIn(": 19 (needs == 20)", line)
            self.assertIn("| fail |", line)


class IoColumnSlotRecordTests(unittest.TestCase):
    """layout/check_io_column.py --check-record (#660), run without klayout as CI runs it: the
    committed T-03 slot record must bind the shipped stream by sha256, and every count and
    verdict in it must follow from the slot labels it lists."""

    def check(self, edit=None, stream=None):
        """--check-record on a scratch copy of the committed record and the shipped stream."""
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / SLOTS_RECORD).parent.mkdir(parents=True)
            shutil.copy(REPO / SLOTS_RECORD, root / SLOTS_RECORD)
            gds = (REPO / STREAM).read_bytes() if stream is None else stream
            (root / STREAM).write_bytes(gds)
            if edit:
                record = json.loads((root / SLOTS_RECORD).read_text())
                edit(record)
                (root / SLOTS_RECORD).write_text(json.dumps(record))
            return run(IO_COLUMN, "--root", root, "--check-record", SLOTS_RECORD)

    def test_the_committed_record_binds_the_shipped_stream(self):
        result = run(IO_COLUMN, "--check-record", SLOTS_RECORD)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.check().returncode, 0)

    def test_a_stream_that_moved_under_the_record_fails_naming_both_hashes(self):
        pinned = json.loads((REPO / SLOTS_RECORD).read_text())["stream"]["content_hash"]
        result = self.check(stream=b"GDS rewritten")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"stale: the record describes stream {pinned[:15]}, the shipped stream hashes to "
                      "sha256:", result.stderr)
        self.assertIn("re-run with --record", result.stderr)

    def test_a_count_that_does_not_follow_from_the_labels_fails(self):
        def edit(record):
            record["columns"]["aib_io_column_rx"]["data"] = 19
        result = self.check(edit)
        self.assertEqual(result.returncode, 1)
        self.assertIn("aib_io_column_rx: data is 19, but its 24 slot labels give 20", result.stderr)

    def test_a_verdict_that_contradicts_the_columns_fails(self):
        def edit(record):
            column = record["columns"]["aib_io_column_tx"]
            column["order"].remove("D19")
            column.update(slots=23, data=19, status="fail")
            record["status"] = "pass"
        result = self.check(edit)
        self.assertEqual(result.returncode, 1)
        self.assertIn("status is 'pass', but the columns read aib_io_column_tx fail, aib_io_column_rx pass",
                      result.stderr)

    def test_a_record_that_is_not_the_slot_census_of_this_stream_is_refused(self):
        for tamper in (lambda r: r["stream"].update(path="layout/other.gds"),
                       lambda r: r["stream"].update(scope="external"),
                       lambda r: r.update(kind="t22-t23-layout-measured"),
                       lambda r: r.pop("columns"),
                       lambda r: r["columns"].pop("aib_io_column_rx"),
                       lambda r: r["columns"]["aib_io_column_tx"].update(order=[])):
            with self.subTest(tamper=tamper):
                self.assertEqual(self.check(tamper).returncode, 1)


class DesignSourcesTests(unittest.TestCase):
    """The committed netlist chain must pass, and a seeded-stale input must fail."""

    def check(self, mutate=None):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            for d in ("rtl", "design/synth", "signoff/attest"):
                shutil.copytree(REPO / d, root / d)
            shutil.copy(REPO / "signoff/block-manifest.json", root / "signoff/block-manifest.json")
            if mutate:
                mutate(root)
            return run(SRC, "--root", root).returncode

    def test_good(self):
        self.assertEqual(self.check(), 0)

    def test_edited_rtl_fails(self):
        def edit(r):
            with open(r / "rtl/aib_datapath.v", "a") as f:
                f.write("// x\n")
        self.assertNotEqual(self.check(edit), 0)

    def test_stale_netlist_fails(self):
        def edit(r):
            nl = next((r / "design/synth/.klt").rglob("aib_channel_dir_synth.v"))
            with open(nl, "a") as f:
                f.write("// x\n")
        self.assertNotEqual(self.check(edit), 0)

    def test_edited_inventory_fails(self):
        def edit(r):
            p = r / "signoff/attest/item1-digital.inventory.json"
            p.write_text(p.read_text().replace("aib_datapath", "aib_datapathX", 1))
        self.assertNotEqual(self.check(edit), 0)

    def test_stale_manifest_pin_fails(self):
        def edit(r):
            p = r / "signoff/block-manifest.json"
            m = json.loads(p.read_text())
            m["evidence"]["1.digital"]["content_hash"] = "sha256:" + "0" * 64
            p.write_text(json.dumps(m))
        self.assertNotEqual(self.check(edit), 0)


class Item7SdfTests(unittest.TestCase):
    """The derived SDFs must reproduce from the pinned source; drift must fail."""

    def check(self, mutate=None):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            for d in ("verification/klt", "signoff/attest/item7-digital", "layout/pnr/.klt/place-and-route"):
                (root / d).mkdir(parents=True)
            shutil.copy(REPO / "verification/klt/run_evidence.py", root / "verification/klt/run_evidence.py")
            shutil.copy(REPO / "signoff/KLT_VERSION", root / "signoff/KLT_VERSION")
            shutil.copy(REPO / "signoff/block-manifest.json", root / "signoff/block-manifest.json")
            shutil.copy(REPO / "layout/pnr/.klt/place-and-route/aib_channel_dir_route.sdf",
                        root / "layout/pnr/.klt/place-and-route/aib_channel_dir_route.sdf")
            for f in (REPO / "signoff/attest/item7-digital").glob("*.sdf"):
                shutil.copy(f, root / "signoff/attest/item7-digital" / f.name)
            if mutate:
                mutate(root)
            return run(SDF7, "--root", root)

    def test_good(self):
        self.assertEqual(self.check().returncode, 0)

    def test_edited_derived_sdf_fails(self):
        def edit(r):
            with open(r / "signoff/attest/item7-digital/aib_channel_dir_route.tb.sdf", "a") as f:
                f.write("\n")
        self.assertNotEqual(self.check(edit).returncode, 0)

    def test_edited_source_sdf_fails(self):
        def edit(r):
            with open(r / "layout/pnr/.klt/place-and-route/aib_channel_dir_route.sdf", "a") as f:
                f.write("\n")
        self.assertNotEqual(self.check(edit).returncode, 0)

    def test_stale_pin_fails(self):
        def edit(r):
            p = r / "signoff/block-manifest.json"
            m = json.loads(p.read_text())
            m["derived_inputs"]["7.digital"]["files"][0]["content_hash"] = "sha256:" + "0" * 64
            p.write_text(json.dumps(m))
        self.assertNotEqual(self.check(edit).returncode, 0)

    def test_missing_pins_fail(self):
        def edit(r):
            p = r / "signoff/block-manifest.json"
            m = json.loads(p.read_text())
            del m["derived_inputs"]
            p.write_text(json.dumps(m))
        self.assertNotEqual(self.check(edit).returncode, 0)

    def test_missing_output_file_is_reported_not_crashed(self):
        # The pre-consolidation checker read a pinned output unguarded, so an
        # absent file died in a traceback instead of reporting it (#283). The
        # exit code alone cannot tell those apart (both are 1); the stderr can.
        def edit(r):
            (r / "signoff/attest/item7-digital/aib_channel_dir_route.tb.sdf").unlink()
        r = self.check(edit)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("file is missing", r.stderr)
        self.assertNotIn("Traceback", r.stderr)


class PnrPinTests(unittest.TestCase):
    """The committed routed SPEF and DEF must match their manifest pins."""
    def check(self, mutate=None):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            pnr = root / "layout/pnr/.klt/place-and-route"
            pnr.mkdir(parents=True)
            (root / "signoff").mkdir()
            shutil.copy(REPO / "signoff/block-manifest.json", root / "signoff/block-manifest.json")
            for n in ("aib_channel_dir_route.spef", "aib_channel_dir.def"):
                shutil.copy(REPO / "layout/pnr/.klt/place-and-route" / n, pnr / n)
            if mutate:
                mutate(root)
            return run(PNR_PINS, "--root", root).returncode

    def edit_manifest(self, fn):
        def edit(r):
            p = r / "signoff/block-manifest.json"
            m = json.loads(p.read_text())
            fn(m["derived_inputs"])
            p.write_text(json.dumps(m))
        return edit

    def test_good(self):
        self.assertEqual(self.check(), 0)

    def test_edited_spef_fails(self):
        def edit(r):
            with open(r / "layout/pnr/.klt/place-and-route/aib_channel_dir_route.spef", "a") as f:
                f.write("\n")
        self.assertNotEqual(self.check(edit), 0)

    def test_edited_def_fails(self):
        def edit(r):
            with open(r / "layout/pnr/.klt/place-and-route/aib_channel_dir.def", "a") as f:
                f.write("\n")
        self.assertNotEqual(self.check(edit), 0)

    def test_stale_pin_fails(self):
        def stale(d):
            d["pnr.digital"]["files"][0]["content_hash"] = "sha256:" + "0" * 64
        self.assertNotEqual(self.check(self.edit_manifest(stale)), 0)

    def test_missing_block_fails(self):
        self.assertNotEqual(self.check(self.edit_manifest(lambda d: d.pop("pnr.digital"))), 0)

    def test_one_file_pinned_fails(self):
        def drop(d):
            del d["pnr.digital"]["files"][1]
        self.assertNotEqual(self.check(self.edit_manifest(drop)), 0)


class EvidencePinsTests(unittest.TestCase):
    """Every cited record must bind the stream the repo ships (#273).

    The fixture is a synthetic manifest plus fake records: the real
    block-manifest.json cites 34 records and their streams, too heavy to
    stage. It seeds every shape the resolution table covers, records the
    population must skip, and a stale record that is uncited -- the case a
    path glob over records/ would flag but the citation-driven population
    must not.
    """

    STREAM = "layout/aib_stream.gds"
    NETLIST = "design/synth/aib_netlist.v"
    DEF = "layout/pnr/.klt/place-and-route/aib_channel_dir.def"
    SCHEMS = ("design/a_pad.sch", "design/b_pad.sch", "design/c_pad.sch")
    RECORD = "layout/pex/records/20260101T000000Z/aib_io_tx.extract.report.json"
    PNR = "layout/pnr/request.report.json"
    MULTI = "signoff/attest/item1-analog.json"
    FV = "signoff/attest/item5-digital/fv_datapath.json"
    FV_RTL = "rtl/aib_datapath.v"
    FV_BENCH = "verification/tb_datapath.v"
    FV_POST_ROUTE = "signoff/attest/item7-digital/fv_post_route.json"
    # a `klt sta` run on the routed DEF (geometry_source: routed, #247): its stream
    # is named only by `def_path`, the last key of the resolution table
    STA_INPUT = "signoff/attest/item5-digital/sta_clk_input.json"
    STALE = "layout/pex/records/20250101T000000Z/superseded.extract.report.json"
    SPEC = "signoff/item6/digital-spec.json"
    STATEMENT = "signoff/item6/digital-statement.json"

    def check(self, mutate=None):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            self.tree(root)
            if mutate:
                mutate(root)
            r = run(EV_PINS, "--root", root)
            self.assertNotIn("Traceback", r.stderr)
            return r

    def put(self, root, rel, obj):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, indent=1) + "\n")
        return p

    def put_raw(self, root, rel, text):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        return p

    def tree(self, root):
        for rel, text in [(self.STREAM, "stream bytes v1\n"),
                          (self.NETLIST, "module m; endmodule\n"),
                          (self.DEF, "DEFUNITS 1000;\n"),
                          *[(s, f"schematic {s}\n") for s in self.SCHEMS]]:
            self.put_raw(root, rel, text)
        self.put(root, self.RECORD, {
            "layout": {"path": self.STREAM, "scope": "repo"},
            "netlist": {"path": None, "scope": "external"},
            "provenance": {"input": {
                "content_hash": manifest_pins.sha((root / self.STREAM).read_bytes()),
                "role": "layout"}},
        })
        self.put(root, self.PNR, {
            "file": None,
            "layout": {"path": None, "scope": "external"},
            "netlist": {"path": self.NETLIST, "scope": "repo"},
            "verilog_path": "/scratch/old-tree/layout/pnr/.klt/aib_datapath.v",
            "provenance": {"input": {
                "content_hash": manifest_pins.sha((root / self.NETLIST).read_bytes()),
                "role": "netlist"}},
        })
        self.put(root, self.MULTI, {
            "provenance": {"input": {
                "content_hash": "sha256:" + "4" * 64,
                "paths": [{"path": {"path": s, "scope": "repo"},
                           "content_hash": manifest_pins.sha((root / s).read_bytes())}
                          for s in self.SCHEMS],
            }},
        })
        rtl = self.put_raw(root, self.FV_RTL, "module datapath; endmodule\n")
        bench = self.put_raw(root, self.FV_BENCH, "module tb; endmodule\n")
        rtl_sha = hashlib.sha256(rtl.read_bytes()).hexdigest()
        bench_sha = hashlib.sha256(bench.read_bytes()).hexdigest()
        self.put(root, self.FV, {
            "engine": "icarus",
            "provenance": {"input": {
                "role": "source",
                "content_hash": manifest_pins.sha((rtl_sha + bench_sha).encode()),
            }},
            "environment": {"sources": [
                {"path": self.FV_BENCH, "scope": "repo", "sha256": bench_sha},
                {"path": self.FV_RTL, "scope": "repo", "sha256": rtl_sha},
            ]},
        })
        self.put(root, self.FV_POST_ROUTE, {
            "engine": "icarus",
            "provenance": {"input": {"role": "source", "content_hash": "sha256:" + "1" * 64}},
            "environment": {"sources": [
                {"path": None, "scope": "external", "sha256": "2" * 64},
            ]},
        })
        self.put(root, self.STA_INPUT, {
            "geometry_source": "routed",
            "def_path": {"path": self.DEF, "scope": "repo"},
            "spef_path": {"path": "layout/pnr/.klt/place-and-route/aib_channel_dir_route.spef",
                          "scope": "repo"},
            "verilog_path": None,
            "provenance": {"input": {
                "content_hash": manifest_pins.sha((root / self.DEF).read_bytes()),
                "role": "layout"}},
        })
        self.put(root, self.SPEC, {"rows": [1, 2]})
        self.put(root, self.STATEMENT, {"statement": "ok"})
        self.put(root, self.STALE, {
            "layout": {"path": self.STREAM, "scope": "repo"},
            "provenance": {"input": {"content_hash": "sha256:" + "0" * 64,
                                     "role": "layout"}},
        })
        self.put(root, "signoff/block-manifest.json", {
            "evidence": {
                "7.analog": [{"file": self.RECORD}],
                "11.digital": [{"file": self.PNR}],
                "1.analog": {"file": self.MULTI, "content_hash": "sha256:" + "1" * 64},
                "5.digital": [{"file": self.FV}, {"file": self.STA_INPUT}],
                "7.digital": [{"file": self.FV_POST_ROUTE}],
                "6.digital": {"not_applicable": {
                    "spec": {"file": self.SPEC, "content_hash": "sha256:" + "2" * 64},
                    "statement": {"file": self.STATEMENT,
                                  "content_hash": "sha256:" + "3" * 64},
                }},
            },
        })

    def test_good(self):
        self.assertEqual(self.check().returncode, 0)

    def test_the_uncited_stale_record_is_not_reported(self):
        r = self.check()
        self.assertEqual(r.returncode, 0)
        self.assertNotIn(self.STALE, r.stderr)

    def test_edited_stream_fails(self):
        def edit(r):
            with open(r / self.STREAM, "a") as f:
                f.write("edited\n")
        r = self.check(edit)
        self.assertEqual(r.returncode, 1)
        self.assertIn(self.RECORD, r.stderr)
        self.assertIn(self.STREAM, r.stderr)

    def test_edited_netlist_fails(self):
        def edit(r):
            with open(r / self.NETLIST, "a") as f:
                f.write("// edited\n")
        r = self.check(edit)
        self.assertEqual(r.returncode, 1)
        self.assertIn(self.PNR, r.stderr)

    def test_edited_routed_def_fails_through_def_path(self):
        # The DEF-mode `klt sta` record names its stream only by `def_path`;
        # a P&R re-run that moves the DEF must be caught on it like any other.
        def edit(r):
            with open(r / self.DEF, "a") as f:
                f.write("edited\n")
        r = self.check(edit)
        self.assertEqual(r.returncode, 1)
        self.assertIn(self.STA_INPUT, r.stderr)
        self.assertIn(self.DEF, r.stderr)

    def test_edited_multi_source_path_fails(self):
        def edit(r):
            with open(r / self.SCHEMS[1], "a") as f:
                f.write("edited\n")
        r = self.check(edit)
        self.assertEqual(r.returncode, 1)
        self.assertIn(self.SCHEMS[1], r.stderr)

    def test_edited_fv_rtl_fails(self):
        def edit(root):
            self.put_raw(root, self.FV_RTL, "module edited; endmodule\n")
        r = self.check(edit)
        self.assertEqual(r.returncode, 1)
        self.assertIn(self.FV, r.stderr)
        self.assertIn(self.FV_RTL, r.stderr)

    def test_fv_source_hash_is_checked_even_when_aggregate_matches(self):
        def edit(root):
            record = json.loads((root / self.FV).read_text())
            record["environment"]["sources"][0]["sha256"] = "0" * 64
            self.put(root, self.FV, record)
        r = self.check(edit)
        self.assertEqual(r.returncode, 1)
        self.assertIn(self.FV_BENCH, r.stderr)
        self.assertIn("hashes to", r.stderr)

    def test_fv_aggregate_is_checked_even_when_source_hashes_match(self):
        def edit(root):
            record = json.loads((root / self.FV).read_text())
            record["provenance"]["input"]["content_hash"] = "sha256:" + "0" * 64
            self.put(root, self.FV, record)
        r = self.check(edit)
        self.assertEqual(r.returncode, 1)
        self.assertIn(self.FV, r.stderr)
        self.assertIn("source aggregate", r.stderr)

    def test_fv_missing_or_empty_sources_fail_closed(self):
        for sources in ({}, {"sources": []}, {"sources": {"path": self.FV_RTL}}):
            with self.subTest(environment=sources):
                def edit(root):
                    record = json.loads((root / self.FV).read_text())
                    record["environment"] = sources
                    self.put(root, self.FV, record)
                r = self.check(edit)
                self.assertEqual(r.returncode, 1)
                self.assertIn(self.FV, r.stderr)
                self.assertIn("environment.sources", r.stderr)

    def test_fv_external_sources_require_the_post_route_record(self):
        def edit(root):
            record = json.loads((root / self.FV_POST_ROUTE).read_text())
            self.put(root, self.FV, record)
        r = self.check(edit)
        self.assertEqual(r.returncode, 1)
        self.assertIn(self.FV, r.stderr)

    def test_post_route_mixed_sources_do_not_qualify_for_the_exception(self):
        def edit(root):
            record = json.loads((root / self.FV_POST_ROUTE).read_text())
            fv = json.loads((root / self.FV).read_text())
            record["environment"]["sources"].append(fv["environment"]["sources"][0])
            self.put(root, self.FV_POST_ROUTE, record)
        r = self.check(edit)
        self.assertEqual(r.returncode, 1)
        self.assertIn(self.FV_POST_ROUTE, r.stderr)

    def test_a_record_matching_no_resolution_key_fails_closed(self):
        def edit(r):
            p = r / self.RECORD
            rec = json.loads(p.read_text())
            rec["layout"] = {"path": None, "scope": "repo"}
            p.write_text(json.dumps(rec))
        r = self.check(edit)
        self.assertEqual(r.returncode, 1)
        self.assertIn(self.RECORD, r.stderr)
        self.assertIn("tried provenance.input.path, file, layout, netlist, verilog_path, def_path",
                      r.stderr)

    def test_an_empty_multi_source_paths_list_fails_closed(self):
        def edit(r):
            p = r / self.MULTI
            rec = json.loads(p.read_text())
            rec["provenance"]["input"]["paths"] = []
            p.write_text(json.dumps(rec))
        r = self.check(edit)
        self.assertEqual(r.returncode, 1)
        self.assertIn(self.MULTI, r.stderr)

    def test_multi_source_without_aggregate_hash_still_checks_its_pins(self):
        def edit(r):
            p = r / self.MULTI
            rec = json.loads(p.read_text())
            del rec["provenance"]["input"]["content_hash"]
            rec["provenance"]["input"]["paths"][1]["content_hash"] = "sha256:" + "0" * 64
            p.write_text(json.dumps(rec))
        r = self.check(edit)
        self.assertEqual(r.returncode, 1)
        self.assertIn(self.MULTI, r.stderr)
        self.assertIn(self.SCHEMS[1], r.stderr)

    def test_multi_source_without_aggregate_hash_passes_when_pins_are_good(self):
        def edit(r):
            p = r / self.MULTI
            rec = json.loads(p.read_text())
            del rec["provenance"]["input"]["content_hash"]
            p.write_text(json.dumps(rec))
        r = self.check(edit)
        self.assertEqual(r.returncode, 0)
        self.assertNotIn(self.MULTI, r.stderr)

    def test_an_empty_paths_list_without_aggregate_is_skipped(self):
        def edit(r):
            p = r / self.MULTI
            rec = json.loads(p.read_text())
            del rec["provenance"]["input"]["content_hash"]
            rec["provenance"]["input"]["paths"] = []
            p.write_text(json.dumps(rec))
        r = self.check(edit)
        self.assertEqual(r.returncode, 0)
        self.assertNotIn(self.MULTI, r.stderr)

    def test_a_non_list_paths_fails_closed(self):
        def edit(r):
            p = r / self.MULTI
            rec = json.loads(p.read_text())
            del rec["provenance"]["input"]["content_hash"]
            rec["provenance"]["input"]["paths"] = {"0": "not a list"}
            p.write_text(json.dumps(rec))
        r = self.check(edit)
        self.assertEqual(r.returncode, 1)
        self.assertIn(self.MULTI, r.stderr)
        self.assertIn("provenance.input.paths is not a list", r.stderr)

    def test_missing_cited_record_fails(self):
        def edit(r):
            (r / self.RECORD).unlink()
        r = self.check(edit)
        self.assertEqual(r.returncode, 1)
        self.assertIn("cited record file is missing", r.stderr)

    def test_missing_stream_fails(self):
        def edit(r):
            (r / self.STREAM).unlink()
        r = self.check(edit)
        self.assertEqual(r.returncode, 1)
        self.assertIn("which is missing", r.stderr)

    def test_missing_manifest_fails(self):
        def edit(r):
            (r / "signoff/block-manifest.json").unlink()
        self.assertEqual(self.check(edit).returncode, 1)

    def test_gzipped_cited_record_passes_and_catches_stale_stream(self):
        gz_record = "sim/channel-eye/records/20260101T000000Z-ch-spread/report.json.gz"

        def add_gz(r):
            payload = json.dumps({
                "netlist": {"path": self.NETLIST, "scope": "repo"},
                "provenance": {"input": {
                    "content_hash": manifest_pins.sha((r / self.NETLIST).read_bytes()),
                    "role": "netlist",
                }},
            }).encode()
            p = r / gz_record
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(gzip.compress(payload))
            man_path = r / "signoff/block-manifest.json"
            man = json.loads(man_path.read_text())
            man["evidence"]["5.analog"] = [{"file": gz_record}]
            man_path.write_text(json.dumps(man, indent=1) + "\n")

        self.assertEqual(self.check(add_gz).returncode, 0)

        def edit_stream(r):
            add_gz(r)
            with open(r / self.NETLIST, "a") as f:
                f.write("// edited\n")

        res = self.check(edit_stream)
        self.assertEqual(res.returncode, 1)
        self.assertIn(gz_record, res.stderr)
        self.assertIn(self.NETLIST, res.stderr)

    def test_corrupt_gzipped_cited_record_fails(self):
        gz_record = "sim/channel-eye/records/20260101T000000Z-ch-spread/report.json.gz"

        def add_bad_gz(r):
            p = r / gz_record
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"not a gzip stream")
            man_path = r / "signoff/block-manifest.json"
            man = json.loads(man_path.read_text())
            man["evidence"]["5.analog"] = [{"file": gz_record}]
            man_path.write_text(json.dumps(man, indent=1) + "\n")

        res = self.check(add_bad_gz)
        self.assertEqual(res.returncode, 1)
        self.assertIn(gz_record, res.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
