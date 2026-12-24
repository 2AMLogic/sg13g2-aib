#!/usr/bin/env python3
"""Record (or --check-record) the lane-to-lane sidewall coupling of the 24 L1 loopback lanes.

`l1_route_pex.py` records each lane's series R and ground C with the pinned klt, and that
report carries no coupling (`lateral_coupling: null`, `cc_count: 0`): at 0.10.0 the curated
sg13g2 deck has no sidewall coefficients for the lateral pass to use
(2AMLogic/klayout-tools#9653). The route is 24 lanes 2.0 um apart over a 5.2 mm run, so that
is the term the pinned record cannot speak to. This is the supplementary record: the same
extraction with the lateral pass asked for, on a klt version that computes it. The version is
an argument, because the repo pin is not moved for this:

    python3 -I layout/l1_coupling_pex.py --klt-version 0.10.9 --supplements DIR -o layout/records/<utc-stamp>
    python3 -I layout/l1_coupling_pex.py --check-record layout/records/<utc-stamp>

What is measured, and what it is not. Per lane, the coupling capacitor to each neighbouring
lane it faces on the same layer, as the report's `coupled[]` states it, and the lane's own
route R and ground C beside it. The extractor adds lateral coupling between the two nets and
does not deduct it from either net's substrate fringe term, so it is not a term the CH-3MM-RC
line C, which is line-to-ground, can absorb: nothing here is compared against a band, and the
pinned record's ground-C verdict and its +/-20 % band stand as they are. Coupling to a
neighbouring signal lane is a crosstalk term. The model is first-order: facing-edge length
within each layer's own minimum-spacing lookback, at the deck's `nominal` corner,
quasi-static, no fringe shielding, and not calibrated against a measured structure.
`--supplements` names the pinned record this one is read beside; its per-lane route R and
ground C must read the same here, or the two records are not describing one extraction.

`--check-record` is PDK-free and reads committed files only: the record must bind the shipped
stream, its raw report and the record it supplements, the report must say the lateral pass
ran on every lane, every adjacent lane pair must be listed, and every value must follow from
the raw report.
"""
import argparse
import json
import math
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "layout"))
from l1_route_pex import GDS, WIRES, lane_of  # noqa: E402
sys.path.insert(0, str(ROOT / "scripts" / "ci"))
from manifest_pins import sha  # noqa: E402

REPORT = "l1_coupling.extract.report.json"
RECORD = "l1_coupling.json"
PINNED_RECORD = "l1_route_extraction.json"
COMMAND = ("klt extract layout/aib_io_column.gds --deck sg13g2 --top aib_io_column --parasitics "
           "--parasitics-net-pattern 'PAD*' --critical-net-pattern 'PAD*' "
           "--parasitics-top-cell-only --strict-net-patterns --no-netlist --format json")


def lane_rows(report):
    """Per lane, in lane order: the route R and ground C the pinned record also carries, and
    the coupling to each neighbouring lane."""
    parasitics = report["parasitics"]
    nets = {net["net"]: net for net in parasitics["nets"]}
    lanes = {lane_of(name): net for name, net in nets.items()}
    assert sorted(lanes) == list(range(len(WIRES))), "not every lane was extracted exactly once"
    assert parasitics["lateral_coupling"] == "computed", \
        f"the extractor did not compute lateral coupling ({parasitics['lateral_coupling']!r})"
    assert parasitics["critical_net_patterns"] == ["PAD*"] and sorted(parasitics["critical_nets"]) == sorted(nets), \
        "the lateral pass was not run on every lane"
    rows = []
    for k, net in sorted(lanes.items()):
        neighbours = []
        for coupled in net["coupled"]:
            assert coupled["net"] in nets, f"lane {k} couples to {coupled['net']}, which is not a lane"
            assert coupled["levels"] == [] and coupled["lateral_levels"], f"lane {k}: coupling that is not sidewall"
            j = lane_of(coupled["net"])
            assert abs(j - k) == 1, f"lanes {k} and {j} are not adjacent"
            neighbours.append(dict(lane=j, c_coupling_ff=coupled["capacitance_ff"],
                                   lateral_levels=coupled["lateral_levels"]))
        neighbours.sort(key=lambda n: n["lane"])
        rows.append(dict(lane=k, wire=WIRES[k], net=net["net"],
                         r_ohm_typ=round(net["resistance_ohm_top_cell"], 4),
                         c_route_pf=round(net["capacitance_ff_top_cell"] / 1000.0, 6),
                         neighbours=neighbours,
                         c_to_neighbours_ff=round(sum(n["c_coupling_ff"] for n in neighbours), 6)))
    return rows


def adjacent_pairs(rows):
    """The coupling of each adjacent lane pair (k, k+1), k ascending: listed by both lanes, and alike."""
    pairs = []
    for lower, upper in zip(rows, rows[1:]):
        k = lower["lane"]
        mutual = [[n["c_coupling_ff"] for n in row["neighbours"] if n["lane"] == other] for row, other in ((lower, k + 1), (upper, k))]
        assert len(mutual[0]) == 1 and mutual[0] == mutual[1], \
            f"lanes {k} and {k + 1}: their mutual coupling is missing or not alike on both sides"
        pairs.append(mutual[0][0])
    return pairs


def build_record(directory, report, pinned):
    """`pinned` is the l1_route_extraction.json this record supplements."""
    prov = report["provenance"]
    rows = lane_rows(report)
    pairs = adjacent_pairs(rows)
    assert report["parasitics"]["cc_count"] == len(pairs), "coupling capacitors beyond the adjacent lane pairs"
    assert math.isclose(sum(pairs), report["parasitics"]["total_coupling_capacitance_ff"], rel_tol=1e-9), "coupling total"
    assert len({(r["r_ohm_typ"], r["c_route_pf"]) for r in rows}) == 1, "the lanes do not read alike in route R or ground C"
    return {
        "schema_version": 1,
        "kind": "l1_lane_coupling",
        "summary": dict(lanes=len(rows), adjacent_pairs=len(pairs),
                        c_coupling_ff_min=min(pairs), c_coupling_ff_max=max(pairs),
                        c_coupling_ff_total=report["parasitics"]["total_coupling_capacitance_ff"],
                        c_to_neighbours_ff_min=min(r["c_to_neighbours_ff"] for r in rows),
                        c_to_neighbours_ff_max=max(r["c_to_neighbours_ff"] for r in rows),
                        r_ohm_typ=rows[0]["r_ohm_typ"], c_route_pf=rows[0]["c_route_pf"]),
        "stream": {"path": GDS.relative_to(ROOT).as_posix(), "scope": "repo",
                   "content_hash": sha(GDS.read_bytes())},
        "extraction": {"file": (Path(directory) / REPORT).relative_to(ROOT).as_posix(), "scope": "repo",
                       "content_hash": sha((Path(directory) / REPORT).read_bytes())},
        "supplements": {"record": Path(pinned).resolve().relative_to(ROOT).as_posix(), "scope": "repo",
                        "content_hash": sha(Path(pinned).read_bytes()),
                        "note": "supplementary to the pinned R/C record, whose klt reports this term "
                                "unmodelled; the repo pin signoff/KLT_VERSION is not moved, and the "
                                "ground-C verdict and the +/-20 % band there are unchanged by this record"},
        "tool": {"klt_version": prov["klt_version"], "klt_reinstall_spec": prov["klt_reinstall_spec"],
                 "klt_git_commit": prov["klt_git_commit"], "klayout_version": prov["klayout_version"],
                 "klayout_version_mismatch": prov.get("klayout_version_mismatch"),
                 "deck": prov["deck"], "parasitic_corner": prov["deck"]["options"]["parasitic_corner"]},
        "command": f"uvx --from klayout-tools=={prov['klt_version']} {COMMAND}",
        "endpoints": "lane k to lane k+1 for column slots 0..22: the coupling capacitor between the two "
                     "whole lane nets (TX pad k to RX pad k), each lane to each neighbour it faces",
        "model": "klt extract --parasitics lateral coupling (2AMLogic/klayout-tools#976): the facing-edge "
                 "length of two nets' conductors on one layer within that layer's own minimum-spacing "
                 "lookback, charged between the two nets; additive, not deducted from either net's substrate "
                 "fringe term; first-order, at the curated sg13g2 deck's nominal corner, quasi-static, no "
                 "fringe shielding, not calibrated against a measured structure. Every pair here is on "
                 "TopMetal2 (lateral_levels 6), the layer the route is drawn on, and where two lanes' "
                 "compensation capacitors (#182) face each other the pair is also on TopMetal1 (5); each "
                 "pair's levels are in its row. "
                 "--parasitics-top-cell-only splits ground terms only, so a pair's value is for the whole "
                 "lane nets, route and pad plates alike",
        "use": "a crosstalk term between signal lanes, not a loading term: it is not added to the "
               "CH-3MM-RC line C, which is line-to-ground, and no band grades it",
        "scope": "TC (test configuration): the L1 route emulates the channel, it is not the channel",
        "lanes": rows,
    }


def check_supplements(record):
    """The pinned record this one supplements: unchanged, on the same stream, with the same
    per-lane route R and ground C."""
    pinned_path = ROOT / record["supplements"]["record"]
    assert record["supplements"]["content_hash"] == sha(pinned_path.read_bytes()), "the supplemented record moved"
    pinned = json.loads(pinned_path.read_text())
    assert pinned["stream"]["content_hash"] == record["stream"]["content_hash"], "not the same stream"
    for mine, theirs in zip(record["lanes"], pinned["lanes"]):
        assert (mine["lane"], mine["r_ohm_typ"], mine["c_route_pf"]) == \
            (theirs["lane"], theirs["r_ohm_typ"], theirs["c_route_pf"]), \
            f"lane {mine['lane']}: route R or ground C differs from the supplemented record"


def run(directory, klt_version, supplements):
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    out = directory / REPORT
    if out.exists():
        sys.exit(f"l1_coupling_pex.py: {out} exists; records are append-only, use a new directory")
    cmd = ["uvx", "--from", f"klayout-tools=={klt_version}", *shlex.split(COMMAND)]
    with out.open("w") as fh:
        rc = subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=sys.stderr).returncode
    if rc:
        sys.exit(f"l1_coupling_pex.py: klt extract exited {rc}")
    report = json.loads(out.read_text())
    assert report["provenance"]["klt_version"] == klt_version, "not the klt version asked for"
    record = build_record(directory, report, Path(supplements).resolve() / PINNED_RECORD)
    check_supplements(record)
    (directory / RECORD).write_text(json.dumps(record, indent=1) + "\n")
    print_summary(record)
    return 0


def check_record(directory):
    directory = Path(directory).resolve()
    record = json.loads((directory / RECORD).read_text())
    assert record["stream"]["content_hash"] == sha(GDS.read_bytes()), "record does not bind the shipped stream"
    report_path = ROOT / record["extraction"]["file"]
    assert record["extraction"]["file"] == (directory / REPORT).relative_to(ROOT).as_posix()
    assert record["extraction"]["content_hash"] == sha(report_path.read_bytes()), "raw report moved"
    report = json.loads(report_path.read_text())
    assert report["provenance"]["input"]["content_hash"] == record["stream"]["content_hash"]
    check_supplements(record)
    assert build_record(directory, report, ROOT / record["supplements"]["record"]) == record, \
        "record does not follow from the raw report"
    print_summary(record)
    return 0


def print_summary(record):
    s = record["summary"]
    print(f"L1 lane coupling on stream {record['stream']['content_hash'][7:15]} with klt "
          f"{record['tool']['klt_version']}: {s['adjacent_pairs']} adjacent pairs at "
          f"{s['c_coupling_ff_min']:.1f} to {s['c_coupling_ff_max']:.1f} fF against a route ground C of "
          f"{s['c_route_pf'] * 1000:.1f} fF; supplements {record['supplements']['record']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--output", help="new UTC-stamped layout/records/<stamp> directory to write")
    ap.add_argument("--klt-version", help="klt to run the extraction with (the repo pin is not moved)")
    ap.add_argument("--supplements", help="the pinned l1_route_pex.py record directory this run is read beside")
    ap.add_argument("--check-record", help="verify a committed record against the shipped stream (PDK-free)")
    args = ap.parse_args()
    if bool(args.output) == bool(args.check_record):
        ap.error("give exactly one of -o DIR or --check-record DIR")
    if args.check_record:
        return check_record(args.check_record)
    if not (args.klt_version and args.supplements):
        ap.error("-o DIR needs --klt-version VERSION and --supplements DIR")
    return run(args.output, args.klt_version, args.supplements)


if __name__ == "__main__":
    sys.exit(main())
