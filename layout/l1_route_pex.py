#!/usr/bin/env python3
"""Record (or --check-record) the pinned-tool R/C extraction of the 24 L1 loopback lanes.

The L1 route (#182, spec/test-configuration.md "L1: on-die loopback") is one TopMetal2 path per
lane, TX pad k to RX pad k. This runs the pinned `klt extract --parasitics` on the committed
column once, for every lane net, and once more on a scratch copy of the stream without its
MIM layers, and writes an append-only record beside the two raw reports:

    uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" python -I layout/l1_route_pex.py \
        -o layout/records/<utc-stamp>
    python3 -I layout/l1_route_pex.py --check-record layout/records/<utc-stamp>

`--check-record` is PDK-free and reads committed files only: the record must bind the shipped
stream, the pinned klt, and its two raw reports, and every verdict, with the capacitor each
lane counts, must follow from them (#635's checker item: a self-consistent record with a
non-zero capacitor is accepted, one whose verdict does not follow is refused).

What is measured, and what is not. The pinned extractor's `--parasitics` is a first-order
lumped model: one series R and one ground C per net from the curated deck's sheet-resistance
and capacitance table at its `nominal` corner, quasi-static, with no inductance. The RSTM2
process spread is not a deck corner, so R at min and max sheet resistance is the extracted
typical R scaled by the PDK's RSTM2 min/typ and max/typ. `--parasitics-top-cell-only` splits
each lane into the route drawn in the top cell and everything inside the two cells (bond
pads, ESD and driver or receiver), which are reported separately: the line budget of
CH-3MM-RC is compared against the route alone plus the explicit compensation capacitor, and
the cell contributions are listed so the total can be reconciled with the real endpoints.
Out-of-band values are recorded as failures; nothing is relaxed here.

The compensation capacitor (#182) is one cap_cmim per lane, drawn by gen_io_column.py. Its
value is read from the same extraction: the curated deck recognises the device and gives each
one `c_f` by its own model (cmim_core: 1.5 fF/um2 of area plus 0.04 fF/um of perimeter at the
nominal corner), which is cross-checked against the generator's figure for the drawn plate.
The MIM and Vmim layers are device-recognition-only in that deck, so the route's ground C has
no term for the plates; that is verified rather than assumed, by extracting once more a
scratch copy of the stream with the two layers deleted: every lane's route R and C must be
identical with and without them, so the capacitor is counted exactly once.
"""
import argparse
import json
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "ci"))
sys.path.insert(0, str(ROOT / "layout"))
from manifest_pins import sha  # noqa: E402
from gen_io_column import L1_CAP_L, L1_CAP_W, cmim_cap_ff, l1_cap_tap, l1_plan, lane_length  # noqa: E402

GDS = ROOT / "layout" / "aib_io_column.gds"
REPORT = "l1_lanes.extract.report.json"
REPORT_NO_MIM = "l1_lanes.no_mim.extract.report.json"
RECORD = "l1_route_extraction.json"
CAP_LAYERS = ((36, 0), (129, 0))    # MIM and Vmim: deleted from the scratch copy of the stream
CAP_MODEL = ("cmim_core (capacitors_mod.lib): CJ = cap_carea, 1.5 fF/um2 at the nominal corner of "
             "cornerCAP.lib (0.9x and 1.1x at its capacitive corners), CJSW = 40 aF/um")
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


def verdicts(r_typ, c_route, c_total, capacitor):
    r_min = r_typ * RSTM2_MOHM_PER_SQ["min"] / RSTM2_MOHM_PER_SQ["typ"]
    r_max = r_typ * RSTM2_MOHM_PER_SQ["max"] / RSTM2_MOHM_PER_SQ["typ"]
    c_line = c_route + capacitor["c_pf"]
    failures = []
    if not in_band(r_typ, R_BAND_OHM):
        failures.append("R_TYP_OUT_OF_BAND")
    if not in_band(c_line, C_BAND_PF):
        failures.append("C_LINE_BELOW_BAND" if c_line < C_BAND_PF[0] else "C_LINE_ABOVE_BAND")
    return dict(r_ohm_typ=round(r_typ, 4), r_ohm_min=round(r_min, 4), r_ohm_max=round(r_max, 4),
                r_typ_in_band=in_band(r_typ, R_BAND_OHM), r_min_in_band=in_band(r_min, R_BAND_OHM),
                r_max_in_band=in_band(r_max, R_BAND_OHM),
                c_route_pf=round(c_route, 6), c_compensation_pf=capacitor["c_pf"],
                c_compensation_min_pf=round(capacitor["c_pf"] * 0.9, 6),
                c_compensation_max_pf=round(capacitor["c_pf"] * 1.1, 6),
                c_line_pf=round(c_line, 6), c_line_in_band=in_band(c_line, C_BAND_PF),
                c_line_min_pf=round(c_route + 0.9 * capacitor["c_pf"], 6),
                c_line_max_pf=round(c_route + 1.1 * capacitor["c_pf"], 6),
                c_cells_pf=round(c_total - c_route, 6), c_total_pf=round(c_total, 6),
                status="fail" if failures else "pass", failures=failures)


def capacitors(report):
    """{lane: {c_pf, area_um2, perimeter_um, device}}: the extraction's cap_cmim devices, by the
    lane each one sits on (its `b` terminal), cross-checked against the generator's figure for
    the drawn plate. The deck's c_f is the value used; the model figure must agree with it."""
    out = {}
    drawn = cmim_cap_ff(L1_CAP_W, L1_CAP_L)
    for dev in report["devices"]:
        if dev["class"] != "cap_cmim":
            continue
        k = lane_of(dev["nets"]["b"])
        assert k not in out, ("two cap_cmim on one lane", k)
        c_pf = dev["params"]["c_f"] / 1e-12
        assert abs(c_pf * 1e3 - drawn) < 1e-3, ("the deck's c_f is not the generator's model figure", c_pf, drawn)
        assert abs(dev["params"]["area_um2"] - L1_CAP_W * L1_CAP_L / 1e6) < 1e-6 \
            and abs(dev["params"]["perimeter_um"] - 2 * (L1_CAP_W + L1_CAP_L) / 1e3) < 1e-6, "not the drawn plate"
        out[k] = dict(c_pf=c_pf, area_um2=dev["params"]["area_um2"], perimeter_um=dev["params"]["perimeter_um"],
                      device=dev["name"])
    return out


def mim_free_difference(report, report_no_mim):
    """Per lane, the route R and C with the MIM plates minus without: what the extractor charges
    to the lane nets for the plates themselves. Empty when the two reports disagree on lanes."""
    by_lane = lambda r: {lane_of(n["net"]): n for n in r["parasitics"]["nets"]}  # noqa: E731
    a, b = by_lane(report), by_lane(report_no_mim)
    assert sorted(a) == sorted(b), "the two extractions cover different lanes"
    return {k: dict(dr_ohm=round(a[k]["resistance_ohm_top_cell"] - b[k]["resistance_ohm_top_cell"], 6),
                    dc_ff=round(a[k]["capacitance_ff_top_cell"] - b[k]["capacitance_ff_top_cell"], 6))
            for k in sorted(a)}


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


_TAP = None


def tap_of_plan():
    """(tap path distance in nm, lane length in nm) of the generator's capacitor plan, solved
    once per process: the search near the midpoint is the slow part of the plan."""
    global _TAP
    if _TAP is None:
        width, lanes = l1_plan()
        _TAP = (l1_cap_tap(width, lanes), lane_length(lanes[0], width))
    return _TAP


def build_record(directory, report, report_no_mim):
    prov = report["provenance"]
    caps = capacitors(report)
    assert report_no_mim["device_counts"].get("cap_cmim", 0) == 0, "the scratch copy still carries cap_cmim"
    plates = mim_free_difference(report, report_no_mim)
    lanes = []
    for net in report["parasitics"]["nets"]:
        k = lane_of(net["net"])
        assert 0 <= k < len(WIRES) and not any(l["lane"] == k for l in lanes), net["net"]
        assert net["inductance_nh"] == 0.0 and report["parasitics"]["l_count"] == 0, "inductance modelled"
        assert k in caps, ("lane without a compensation capacitor", k)
        lanes.append(dict(lane=k, wire=WIRES[k], net=net["net"], net_id=net["net_id"],
                          terminals=len(net["terminals"]), inductance_nh=None,
                          inductance_note="the pinned extractor is quasi-static RC: no inductance is modelled or extracted",
                          **verdicts(net["resistance_ohm_top_cell"], net["capacitance_ff_top_cell"] / 1000.0,
                                     net["capacitance_ff"] / 1000.0, caps[k]),
                          plates_in_ground_c=plates[k]))
    lanes.sort(key=lambda l: l["lane"])
    assert [l["lane"] for l in lanes] == list(range(len(WIRES))), "not every lane was extracted"
    assert sorted(caps) == list(range(len(WIRES))), "not every lane carries a capacitor"
    tap, lane_nm = tap_of_plan()
    recognition = {(l["layer"], l["datatype"]): l["shapes"] for l in report["device_recognition_only_layers"]}
    no_mim = (Path(directory) / REPORT_NO_MIM)
    return {
        "schema_version": 2,
        "kind": "l1_route_extraction",
        "summary": summarize(lanes),
        "stream": {"path": GDS.relative_to(ROOT).as_posix(), "scope": "repo",
                   "content_hash": sha(GDS.read_bytes())},
        "extraction": {"file": (Path(directory) / REPORT).relative_to(ROOT).as_posix(), "scope": "repo",
                       "content_hash": sha((Path(directory) / REPORT).read_bytes())},
        "extraction_no_mim": {
            "file": no_mim.relative_to(ROOT).as_posix(), "scope": "repo",
            "content_hash": sha(no_mim.read_bytes()),
            "input_content_hash": report_no_mim["provenance"]["input"]["content_hash"],
            "stream": "the shipped stream with layers 36/0 (MIM) and 129/0 (Vmim) deleted from every cell, "
                      "written to a scratch file for the run and not committed"},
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
                   "c_total_note": "the CH-3MM-RC line budget is met by the route plus one explicit "
                                   "compensation capacitor per lane; the cells' own capacitance is reported "
                                   "apart and is not credited to the line (the L1 bench runs cfar=0)"},
        "capacitor": {
            "device": "cap_cmim, one per lane from the lane net to VSS, drawn by layout/gen_io_column.py",
            "count": len(caps), "plate_um": [L1_CAP_W / 1000.0, L1_CAP_L / 1000.0],
            "c_pf": caps[0]["c_pf"], "c_source": "the extraction's cap_cmim c_f: the deck's own model, " + CAP_MODEL,
            "c_pf_generator_model": round(cmim_cap_ff(L1_CAP_W, L1_CAP_L) / 1000.0, 6),
            "c_corners_pf": [round(0.9 * caps[0]["c_pf"], 6), round(1.1 * caps[0]["c_pf"], 6)],
            "c_corners_note": "cap_carea's 0.9x / 1.1x capacitive corners, reported apart as RSTM2's spread is",
            "tap": {"path_distance_from_tx_um": tap / 1000.0, "lane_fraction": round(tap / lane_nm, 6),
                    "note": "the same path distance on every lane, the nearest to the lane midpoint at which "
                            "every tap's TopVia2 is enclosed by its own band (gen_io_column.l1_cap_tap)"},
            "counted_once_check": {
                "recognition_only_layers": [{"layer": l, "datatype": d, "shapes": recognition.get((l, d))}
                                            for l, d in CAP_LAYERS],
                "route_change_with_plates": "per lane, the route's R and C with the plates minus without "
                                            "(extraction_no_mim); zero on every lane means the plates add "
                                            "nothing to the route's ground C, so c_f is their only count",
                "plates_in_ground_c": "none" if all(p["dc_ff"] == 0.0 and p["dr_ohm"] == 0.0 for p in plates.values())
                else "YES: the route C moved with the plates",
            },
        },
        "scope": "TC (test configuration): the L1 route emulates the channel, it is not the channel",
        "lanes": lanes,
    }


def extract(pin, stream, out):
    cmd = ["uvx", "--from", f"klayout-tools=={pin}", *shlex.split(COMMAND.replace("layout/aib_io_column.gds", str(stream)))]
    with out.open("w") as fh:
        rc = subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=sys.stderr).returncode
    if rc:
        sys.exit(f"l1_route_pex.py: klt extract exited {rc}")
    return json.loads(out.read_text())


def run(directory):
    pin = (ROOT / "signoff" / "KLT_VERSION").read_text().strip()
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    out, out_no_mim = directory / REPORT, directory / REPORT_NO_MIM
    for path in (out, out_no_mim):
        if path.exists():
            sys.exit(f"l1_route_pex.py: {path} exists; records are append-only, use a new directory")
    report = extract(pin, GDS, out)
    # The scratch copy: the shipped stream without its MIM and Vmim layers.
    import klayout.db as db
    ly = db.Layout()
    ly.read(str(GDS))
    for layer, datatype in CAP_LAYERS:
        idx = ly.find_layer(layer, datatype)
        if idx is not None:
            ly.delete_layer(idx)
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp) / "aib_io_column.no_mim.gds"
        ly.write(str(scratch))
        report_no_mim = extract(pin, scratch, out_no_mim)
    record = build_record(directory, report, report_no_mim)
    (directory / RECORD).write_text(json.dumps(record, indent=1) + "\n")
    print_record(record)
    return 0


def verify_record(record, report, report_no_mim, record_path):
    """The record must bind the shipped stream, the pinned klt and both raw reports, and follow
    from them: every lane's verdict, the capacitor's value and its being counted once."""
    directory = record_path.parent
    pin = (ROOT / "signoff" / "KLT_VERSION").read_text().strip()
    assert record["stream"]["content_hash"] == sha(GDS.read_bytes()), "record does not bind the shipped stream"
    for key, name in (("extraction", REPORT), ("extraction_no_mim", REPORT_NO_MIM)):
        assert record[key]["file"] == (directory / name).relative_to(ROOT).as_posix(), f"{key} report moved"
        assert record[key]["content_hash"] == sha((directory / name).read_bytes()), f"{key} raw report changed"
    assert report["provenance"]["input"]["content_hash"] == record["stream"]["content_hash"], \
        "the raw report was not extracted from the shipped stream"
    assert report_no_mim["provenance"]["input"]["content_hash"] == record["extraction_no_mim"]["input_content_hash"], \
        "the no-MIM raw report was not extracted from the recorded scratch stream"
    assert record["tool"]["klt_version"] == report["provenance"]["klt_version"] == pin, "not the pinned klt"
    assert report_no_mim["provenance"]["klt_version"] == pin, "the no-MIM extraction is not the pinned klt"
    fresh = build_record(directory, report, report_no_mim)
    for key in ("capacitor", "summary", "lanes", "stream", "extraction", "extraction_no_mim", "tool", "target"):
        assert fresh[key] == record[key], f"record does not follow from the raw reports: {key}"
    return fresh


def check_record(directory):
    directory = Path(directory).resolve()
    path = directory / RECORD
    record = json.loads(path.read_text())
    report = json.loads((directory / REPORT).read_text())
    report_no_mim = json.loads((directory / REPORT_NO_MIM).read_text())
    verify_record(record, report, report_no_mim, path)
    print(f"L1 route extraction record binds stream {record['stream']['content_hash'][7:15]} with klt "
          f"{record['tool']['klt_version']}: {record['summary']}")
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
