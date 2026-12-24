#!/usr/bin/env python3
"""Self-test of l1_route_pex.py's --check-record against the committed record.

The check accepts that record (one compensation capacitor per lane, counted once), and refuses,
from in-memory copies so nothing committed is touched, a record whose capacitor is zeroed on a
lane, whose capacitor value is not the deck's c_f, whose line C, band verdict or status is
edited, whose plates-in-ground-C claim is not what the two extractions say, whose stream or raw
report binding moves, and a raw report that still carries the plates in its no-MIM half. The
band arithmetic is driven on synthetic numbers apart from the record. PDK-free and
klayout-free: it reads committed files only.

    python3 -I layout/test_l1_route_pex.py layout/records/<utc-stamp>
"""
import copy
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import l1_route_pex as pex  # noqa: E402


def load(directory):
    record = json.loads((directory / pex.RECORD).read_text())
    report = json.loads((directory / pex.REPORT).read_text())
    report_no_mim = json.loads((directory / pex.REPORT_NO_MIM).read_text())
    return record, report, report_no_mim


def refused(record, report, report_no_mim, path):
    try:
        pex.verify_record(record, report, report_no_mim, path)
    except AssertionError as exc:
        return str(exc)
    return None


def main(directory):
    directory = Path(directory).resolve()
    record, report, report_no_mim = load(directory)
    fresh = pex.verify_record(record, report, report_no_mim, directory / pex.RECORD)
    assert fresh == record, "the committed record does not verify"
    cap = record["capacitor"]
    assert cap["count"] == 24 and cap["c_pf"] > 0 and cap["counted_once_check"]["plates_in_ground_c"] == "none"
    assert all(l["c_compensation_pf"] == cap["c_pf"] for l in record["lanes"])
    print("PASS the committed record verifies: 24 lanes, one capacitor each, counted once")
    r = subprocess.run([sys.executable, "-I", str(Path(pex.__file__).resolve()), "--check-record", str(directory)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    print("PASS the committed record passes through the command line")

    def variant(edit, needle):
        rec = copy.deepcopy(record)
        edit(rec)
        why = refused(rec, report, report_no_mim, directory / pex.RECORD)
        assert why is not None and needle in why, (needle, why)
        print(f"PASS refused ({why}): {edit.__name__}")

    def zero_one_lane(rec):
        rec["lanes"][3]["c_compensation_pf"] = 0.0

    def cap_value_edited(rec):
        rec["capacitor"]["c_pf"] = round(rec["capacitor"]["c_pf"] * 2, 6)

    def all_zeroed_verdict_kept(rec):
        for lane in rec["lanes"]:
            lane["c_compensation_pf"] = 0.0

    def capacitor_differs_per_lane(rec):
        rec["lanes"][5]["c_compensation_pf"] = round(rec["lanes"][5]["c_compensation_pf"] + 0.05, 6)

    def capacitor_not_a_capacitance(rec):
        rec["lanes"][0]["c_compensation_pf"] = None

    def capacitor_dropped(rec):
        del rec["lanes"][3]["c_compensation_pf"]

    def cap_counted_twice(rec):
        for lane in rec["lanes"]:
            lane["c_line_pf"] = round(lane["c_route_pf"] + 2 * lane["c_compensation_pf"], 6)

    def verdict_edited(rec):
        rec["lanes"][5]["c_line_in_band"] = False

    def status_edited(rec):
        rec["summary"]["status"] = "fail"

    def plates_claim_edited(rec):
        rec["capacitor"]["counted_once_check"]["plates_in_ground_c"] = "YES: the route C moved with the plates"

    def lane_plates_edited(rec):
        rec["lanes"][0]["plates_in_ground_c"]["dc_ff"] = 3.0

    def stream_moved(rec):
        rec["stream"]["content_hash"] = "sha256:" + "0" * 64

    def report_moved(rec):
        rec["extraction_no_mim"]["content_hash"] = "sha256:" + "0" * 64

    def no_mim_input_moved(rec):
        rec["extraction_no_mim"]["input_content_hash"] = "sha256:" + "0" * 64

    for edit, group in ((zero_one_lane, "lanes"), (all_zeroed_verdict_kept, "lanes"),
                        (capacitor_differs_per_lane, "lanes"), (capacitor_not_a_capacitance, "lanes"),
                        (capacitor_dropped, "lanes"), (cap_value_edited, "capacitor"),
                        (cap_counted_twice, "lanes"), (verdict_edited, "lanes"), (status_edited, "summary"),
                        (plates_claim_edited, "capacitor"), (lane_plates_edited, "lanes"),
                        (no_mim_input_moved, "no-MIM raw report")):
        variant(edit, group)
    for edit in (stream_moved, report_moved):
        rec = copy.deepcopy(record)
        edit(rec)
        assert refused(rec, report, report_no_mim, directory / pex.RECORD) is not None, edit.__name__
        print(f"PASS refused, binding: {edit.__name__}")

    # A raw report that does not carry every lane's cap_cmim, or one whose c_f is not the
    # generator's figure for the drawn plate.
    bad = copy.deepcopy(report)
    bad["devices"] = [d for d in bad["devices"] if not (d["class"] == "cap_cmim" and pex.lane_of(d["nets"]["b"]) == 7)]
    assert refused(record, bad, report_no_mim, directory / pex.RECORD) is not None
    print("PASS refused, a raw report without lane 7's cap_cmim")
    bad = copy.deepcopy(report)
    cap = next(d for d in bad["devices"] if d["class"] == "cap_cmim")
    cap["params"]["c_f"] *= 2
    assert refused(record, bad, report_no_mim, directory / pex.RECORD) is not None
    print("PASS refused, a cap_cmim whose c_f is not the generator's model figure")
    # A raw no-MIM report that still carries the plates is not the scratch extraction.
    bad = copy.deepcopy(report_no_mim)
    bad["device_counts"]["cap_cmim"] = 24
    assert refused(record, report, bad, directory / pex.RECORD) is not None
    print("PASS refused, a no-MIM report that still carries cap_cmim")
    # A raw report whose lanes do not pair with the no-MIM one.
    bad = copy.deepcopy(report_no_mim)
    bad["parasitics"]["nets"] = bad["parasitics"]["nets"][1:]
    assert refused(record, report, bad, directory / pex.RECORD) is not None
    print("PASS refused, a no-MIM report over different lanes")

    # The band arithmetic on synthetic numbers: the capacitor closes a short route, not more.
    inside = dict(c_pf=0.214)
    assert pex.verdicts(16.5, 0.386, 0.555, inside)["status"] == "pass"
    below = pex.verdicts(16.5, 0.386, 0.555, dict(c_pf=0.0))
    assert below["failures"] == ["C_LINE_BELOW_BAND"] and below["c_compensation_pf"] == 0.0
    above = pex.verdicts(16.5, 0.386, 0.555, dict(c_pf=0.4))
    assert above["failures"] == ["C_LINE_ABOVE_BAND"]
    both = pex.verdicts(25.0, 0.386, 0.555, dict(c_pf=0.4))
    assert both["failures"] == ["R_TYP_OUT_OF_BAND", "C_LINE_ABOVE_BAND"]
    assert pex.verdicts(16.5, 0.386, 0.555, inside)["c_cells_pf"] == 0.169
    print("PASS verdicts follow the band on synthetic numbers")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
