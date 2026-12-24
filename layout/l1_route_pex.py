#!/usr/bin/env python3
"""Record (or --check-record) the pinned-tool R/C extraction of the 24 L1 loopback lanes.

The L1 route (#182, spec/test-configuration.md "L1: on-die loopback") is one TopMetal2 path per
lane, TX pad k to RX pad k. This runs the pinned `klt extract --parasitics` on the committed
column once, for every lane net, and writes an append-only record beside the raw report:

    uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" python -I layout/l1_route_pex.py \
        -o layout/records/<utc-stamp>
    python3 -I layout/l1_route_pex.py --check-record layout/records/<utc-stamp>

`--check-record` is PDK-free and reads committed files only: the record must bind the shipped
stream, the pinned klt, and its raw report, and every verdict must follow from the raw numbers
and the compensation capacitor each lane records. That capacitor is the one input the raw
report does not carry (`spec/test-configuration.md` allows one; none is drawn), so the checker
reads it back per lane and re-derives with it: a record is accepted when it is self-consistent,
whatever capacitor it names (#635).

What is measured, and what is not. The pinned extractor's `--parasitics` is a first-order
lumped model: one series R and one ground C per net from the curated deck's sheet-resistance
and capacitance table at its `nominal` corner, quasi-static, with no inductance. The RSTM2
process spread is not a deck corner, so R at min and max sheet resistance is the extracted
typical R scaled by the PDK's RSTM2 min/typ and max/typ. `--parasitics-top-cell-only` splits
each lane into the route drawn in the top cell and everything inside the two cells (bond
pads, ESD and driver or receiver), which are reported separately: the line budget of
CH-3MM-RC is compared against the route alone plus any explicit compensation capacitor, and
the cell contributions are listed so the total can be reconciled with the real endpoints.
Out-of-band values are recorded as failures; nothing is relaxed here.
"""
import argparse
import json
import math
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "ci"))
from manifest_pins import sha  # noqa: E402

GDS = ROOT / "layout" / "aib_io_column.gds"
REPORT = "l1_lanes.extract.report.json"
RECORD = "l1_route_extraction.json"
# Column slot k carries this wire (gen_io_column.build_column).
WIRES = [f"D{i}" for i in range(11)] + ["CLK", "CLKB"] + [f"D{i}" for i in range(11, 20)] + ["SP0", "SP1"]
# CH-3MM-RC, spec/channel/channel_rc.cir and spec/channel-model.md.
R_TYP_OHM = 16.5                 # 3 mm x 5.5 ohm/mm, on RSTM2 typ
R_BAND_OHM = (13.2, 19.8)        # +/-20 %
C_LINE_PF = 0.60                # 3 mm x 0.20 pF/mm, the model's line alone
C_BAND_PF = (0.48, 0.72)
RSTM2_MOHM_PER_SQ = {"min": 7.5, "typ": 11.0, "max": 14.5}   # PDK-proc 2.13, as channel-model.md cites
COMMAND = ("klt extract layout/aib_io_column.gds --deck sg13g2 --top aib_io_column --parasitics "
           "--parasitics-net-pattern 'PAD*' --parasitics-top-cell-only --strict-net-patterns "
           "--no-netlist --format json")
TOKEN = re.compile(r"^PAD(?:\$(\d+))?$")


def lane_of(name):
    """Lane index of a parasitics net: the largest `PAD$k` label on it. The unit and pair cells
    put their own `PAD` / `PAD$1` labels on column lanes 0, 1, 11 and 12; the column's own
    port label carries the largest k, and every lane k >= 2 has only that one."""
    ks = [int(m.group(1) or 0) for m in map(TOKEN.match, name.split("|")) if m]
    assert ks, name
    return max(ks)


def in_band(value, band):
    return band[0] <= value <= band[1]


def verdicts(r_typ, c_route, c_total, capacitor_pf):
    r_min = r_typ * RSTM2_MOHM_PER_SQ["min"] / RSTM2_MOHM_PER_SQ["typ"]
    r_max = r_typ * RSTM2_MOHM_PER_SQ["max"] / RSTM2_MOHM_PER_SQ["typ"]
    c_line = c_route + capacitor_pf
    failures = []
    if not in_band(r_typ, R_BAND_OHM):
        failures.append("R_TYP_OUT_OF_BAND")
    if not in_band(c_line, C_BAND_PF):
        failures.append("C_LINE_BELOW_BAND" if c_line < C_BAND_PF[0] else "C_LINE_ABOVE_BAND")
    return dict(r_ohm_typ=round(r_typ, 4), r_ohm_min=round(r_min, 4), r_ohm_max=round(r_max, 4),
                r_typ_in_band=in_band(r_typ, R_BAND_OHM), r_min_in_band=in_band(r_min, R_BAND_OHM),
                r_max_in_band=in_band(r_max, R_BAND_OHM),
                c_route_pf=round(c_route, 6), c_compensation_pf=capacitor_pf,
                c_line_pf=round(c_line, 6), c_line_in_band=in_band(c_line, C_BAND_PF),
                c_cells_pf=round(c_total - c_route, 6), c_total_pf=round(c_total, 6),
                status="fail" if failures else "pass", failures=failures)


def summarize(lanes):
    return dict(lanes=len(lanes),
                r_ohm_typ=max(l["r_ohm_typ"] for l in lanes),
                c_line_pf=max(l["c_line_pf"] for l in lanes),
                r_typ_in_band=sum(1 for l in lanes if l["r_typ_in_band"]),
                r_min_in_band=sum(1 for l in lanes if l["r_min_in_band"]),
                r_max_in_band=sum(1 for l in lanes if l["r_max_in_band"]),
                c_line_in_band=sum(1 for l in lanes if l["c_line_in_band"]),
                failed_lanes=[l["lane"] for l in lanes if l["status"] != "pass"],
                status="pass" if all(l["status"] == "pass" for l in lanes) else "fail")


def lane_capacitors(capacitor_pf):
    """The compensation capacitor of every lane in pF, by lane number, from one value for
    all of them or one per lane."""
    if isinstance(capacitor_pf, (int, float)):
        capacitor_pf = [capacitor_pf] * len(WIRES)
    capacitors = list(capacitor_pf)
    assert len(capacitors) == len(WIRES), "one compensation capacitor per lane"
    return capacitors


def recorded_capacitors(record):
    """The compensation capacitor each lane of a record says its verdict was computed with,
    by lane number."""
    capacitors = [None] * len(WIRES)
    for lane in record["lanes"]:
        k, cap = lane["lane"], lane["c_compensation_pf"]
        assert type(k) is int and 0 <= k < len(WIRES) and capacitors[k] is None, "lane repeated or out of range"
        assert type(cap) in (int, float) and math.isfinite(cap) and cap >= 0, f"lane {k}: c_compensation_pf is not a capacitance"
        capacitors[k] = cap
    assert None not in capacitors, "a lane is missing"
    return capacitors


def build_record(directory, report, capacitor_pf=0.0):
    prov = report["provenance"]
    capacitors = lane_capacitors(capacitor_pf)
    lanes = []
    for net in report["parasitics"]["nets"]:
        k = lane_of(net["net"])
        assert 0 <= k < len(WIRES) and not any(l["lane"] == k for l in lanes), net["net"]
        assert net["inductance_nh"] == 0.0 and report["parasitics"]["l_count"] == 0, "inductance modelled"
        lanes.append(dict(lane=k, wire=WIRES[k], net=net["net"], net_id=net["net_id"],
                          terminals=len(net["terminals"]), inductance_nh=None,
                          inductance_note="the pinned extractor is quasi-static RC: no inductance is modelled or extracted",
                          **verdicts(net["resistance_ohm_top_cell"], net["capacitance_ff_top_cell"] / 1000.0,
                                     net["capacitance_ff"] / 1000.0, capacitors[k])))
    lanes.sort(key=lambda l: l["lane"])
    assert [l["lane"] for l in lanes] == list(range(len(WIRES))), "not every lane was extracted"
    return {
        "schema_version": 1,
        "kind": "l1_route_extraction",
        "summary": summarize(lanes),
        "stream": {"path": GDS.relative_to(ROOT).as_posix(), "scope": "repo",
                   "content_hash": sha(GDS.read_bytes())},
        "extraction": {"file": (Path(directory) / REPORT).relative_to(ROOT).as_posix(), "scope": "repo",
                       "content_hash": sha((Path(directory) / REPORT).read_bytes())},
        "tool": {"klt_version": prov["klt_version"], "klt_reinstall_spec": prov["klt_reinstall_spec"],
                 "klt_git_commit": prov["klt_git_commit"], "klayout_version": prov["klayout_version"],
                 "klayout_version_mismatch": prov.get("klayout_version_mismatch"),
                 "deck": prov["deck"], "parasitic_corner": prov["deck"]["options"]["parasitic_corner"]},
        "command": f"uvx --from klayout-tools=={prov['klt_version']} {COMMAND}",
        "endpoints": "TX pad k to RX pad k for column slots 0..23 (PAD k); the RX pad is an internal node of the lane",
        "model": "pinned klt extract --parasitics: one lumped series R and one ground C per net from the "
                 "curated sg13g2 deck's sheet-resistance/capacitance table at its nominal corner; "
                 "--parasitics-top-cell-only splits the route (top cell) from the two cells it joins",
        "target": {"model": "CH-3MM-RC, spec/channel/channel_rc.cir",
                   "r_ohm_typ": R_TYP_OHM, "r_band_ohm": list(R_BAND_OHM),
                   "c_line_pf": C_LINE_PF, "c_band_pf": list(C_BAND_PF),
                   "rstm2_mohm_per_sq": RSTM2_MOHM_PER_SQ,
                   "c_total_note": "the CH-3MM-RC line budget is met by the route plus an explicit "
                                   "compensation capacitor; the cells' own capacitance is reported apart "
                                   "and is not credited to the line (the L1 bench runs cfar=0)"},
        "scope": "TC (test configuration): the L1 route emulates the channel, it is not the channel",
        "lanes": lanes,
    }


def run(directory):
    pin = (ROOT / "signoff" / "KLT_VERSION").read_text().strip()
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    out = directory / REPORT
    if out.exists():
        sys.exit(f"l1_route_pex.py: {out} exists; records are append-only, use a new directory")
    cmd = ["uvx", "--from", f"klayout-tools=={pin}", *shlex.split(COMMAND)]
    with out.open("w") as fh:
        rc = subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=sys.stderr).returncode
    if rc:
        sys.exit(f"l1_route_pex.py: klt extract exited {rc}")
    report = json.loads(out.read_text())
    record = build_record(directory, report)
    (directory / RECORD).write_text(json.dumps(record, indent=1) + "\n")
    print_record(record)
    return 0


def check_record(directory):
    directory = Path(directory).resolve()
    record = json.loads((directory / RECORD).read_text())
    pin = (ROOT / "signoff" / "KLT_VERSION").read_text().strip()
    assert record["stream"]["content_hash"] == sha(GDS.read_bytes()), "record does not bind the shipped stream"
    report_path = ROOT / record["extraction"]["file"]
    assert record["extraction"]["file"] == (directory / REPORT).relative_to(ROOT).as_posix()
    assert record["extraction"]["content_hash"] == sha(report_path.read_bytes()), "raw report moved"
    report = json.loads(report_path.read_text())
    assert report["provenance"]["input"]["content_hash"] == record["stream"]["content_hash"]
    assert record["tool"]["klt_version"] == report["provenance"]["klt_version"] == pin, "not the pinned klt"
    assert build_record(directory, report, recorded_capacitors(record)) == record, \
        "record does not follow from the raw report"
    print(f"L1 route extraction record binds stream {record['stream']['content_hash'][7:15]} with klt {pin}: "
          f"{record['summary']}")
    return 0


def print_record(record):
    s = record["summary"]
    print(f"L1 route extraction on stream {record['stream']['content_hash'][7:15]}: R typ in band "
          f"{s['r_typ_in_band']}/{s['lanes']} lanes, line C in band {s['c_line_in_band']}/{s['lanes']} "
          f"lanes; status {s['status']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--output", help="new UTC-stamped layout/records/<stamp> directory to write")
    ap.add_argument("--check-record", help="verify a committed record against the shipped stream (PDK-free)")
    args = ap.parse_args()
    if bool(args.output) == bool(args.check_record):
        ap.error("give exactly one of -o DIR or --check-record DIR")
    return run(args.output) if args.output else check_record(args.check_record)


if __name__ == "__main__":
    sys.exit(main())
