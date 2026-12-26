#!/usr/bin/env python3
"""Check the promoted pad's committed PDK-runset comparisons without running the PDK."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "ci"))
from manifest_pins import sha  # noqa: E402

GDS = HERE.parent / "aib_io_column.gds"
DECK = (ROOT / "sim/build/pdk/ihp-sg13g2/libs.tech/klayout/tech/lvs/sg13g2.lvs").resolve()
# The column's 24 L1 pad joins (#182) put each lane's TX and RX `diodevdd_2kv` on the same three
# nets (VDDIO, the joined pad, VSS), so the runset's parallel-device combination merges them:
# 96 drawn diodes compare as 72 devices on both sides.
DIODE_COUNTS = {"aib_io_tx": 2, "aib_io_rx": 2, "aib_io_tx_clk": 4,
                "aib_io_rx_clk": 4, "aib_io_column": 72}
# The column's 24 L1 compensation capacitors (#182): one cap_cmim per lane, lane net to VSS, in
# the top cell only. The runset extracts them from MIM over Metal5 with Vmim to a TopMetal1
# island; none share both terminals, so none combine.
CAP_COUNTS = {"aib_io_column": 24}


def read_comparison(request_path, report_path, top, layout, reference, diode_count,
                    reference_diode_count=None, cap_count=0, reference_cap_count=None):
    request = json.loads(request_path.read_text())
    report = json.loads(report_path.read_text())
    directory = request_path.parent
    assert request["layout"]["top"] == request["reference"]["top"] == report["top"] == top
    assert request["engine"] == report["engine"] == "klayout-runset"
    assert (directory / request["layout"]["file"]).resolve() == layout
    assert report["layout"] == {"scope": "repo", "path": layout.relative_to(ROOT).as_posix()}
    assert (directory / request["reference"]["netlist"]).resolve() == reference
    assert report["reference"] == request["reference"]["netlist"]
    assert report["deck_file"] == request["deck_file"]
    assert (directory / request["deck_file"]).resolve() == DECK
    assert report["deck_vars"] == request["deck_vars"]
    for role, path in (("layout", layout), ("reference", reference)):
        assert report["environment"][f"{role}_sha256"] == sha(path.read_bytes()).removeprefix("sha256:")
    census = report["device_census"]
    assert census["layout"]["diodevdd_2kv"] == diode_count
    ref_diodes = diode_count if reference_diode_count is None else reference_diode_count
    assert census["reference"]["DIODEVDD_2KV"] == ref_diodes
    assert census["reference_source"]["DIODEVDD_2KV"] == ref_diodes
    assert census["layout"].get("cap_cmim", 0) == cap_count, ("layout cap_cmim", cap_count)
    ref_caps = cap_count if reference_cap_count is None else reference_cap_count
    assert census["reference"].get("CAP_CMIM", 0) == ref_caps, ("reference cap_cmim", ref_caps)
    assert census["reference_source"].get("CAP_CMIM", 0) == ref_caps
    assert report["provenance"]["runset"]["strict_top_port_mode"]
    return report


def check_cell(top, diode_count, layout=GDS):
    ref = HERE / f"{top}.ref.spice"
    report = read_comparison(HERE / f"{top}.request.json", HERE / f"{top}.runset.report.json",
                             top, layout, ref, diode_count, cap_count=CAP_COUNTS.get(top, 0))
    assert report["status"] == "match"
    for counts in report["counts"].values():
        assert counts["layout"] == counts["reference"] == counts["matched"] > 0
    pins = next(line.split()[2:] for line in ref.read_text().splitlines()
                if line.upper().startswith(f".SUBCKT {top.upper()} "))
    pairs = [(p["layout"], p["reference"]) for p in report["net_correspondence"] if p["pin"]]
    assert sorted(pairs) == sorted((p, p) for p in pins)
    if top == "aib_io_column":
        # The L1 route (#182) joins RX pad k to TX pad k, so a lane is one net with one port:
        # 24 DIN + 24 DOUT + OE + 24 PAD + PD, PUN, VDDIO, VSS, and no port for a joined RX pad.
        assert [p for p in pins if p.startswith("PAD")] == ["PAD"] + [f"PAD${i}" for i in range(1, 24)]


def check_seeded_defects():
    neg = HERE / "neg"
    report = read_comparison(neg / "aib_io_column.neg.request.json",
                             neg / "aib_io_column.neg.runset.report.json", "aib_io_column",
                             GDS, neg / "aib_io_column.rewired.ref.spice", 72, cap_count=24)
    assert report["status"] == "mismatch"
    assert any(m["category"] == "device.unmatched" and
               m["device"]["reference"] == "T0ESD_MCLAMP_F0" for m in report["mismatches"])
    # The 24 L1 pad joins (#182): a lane the reference leaves on its own pad, or builds on
    # another lane's pad, must not compare clean. The missing join shows as the reference-only
    # port and the lane-0 devices without a counterpart; the swapped one as lane 0's series
    # resistor paired with different terminal connectivity.
    for name, caught in (
            ("missing_join", lambda r: any(m["category"] == "pin.unmatched" and m["net"]["reference"] == "PAD$24"
                                          for m in r["mismatches"])
             and {m["device"]["reference"] for m in r["mismatches"] if m["category"] == "device.unmatched"}
             >= {"R0ESD_DP1", "R0ESD_MN1_F0"}),
            ("swapped_join", lambda r: any(m["category"] == "device.connectivity"
                                           and m["device"]["reference"] == "R0ESD_RESD" for m in r["mismatches"]))):
        report = read_comparison(neg / f"aib_io_column.{name}.request.json",
                                 neg / f"aib_io_column.{name}.runset.report.json", "aib_io_column",
                                 GDS, neg / f"aib_io_column.{name}.ref.spice", 72,
                                 reference_diode_count=73 if name == "missing_join" else None, cap_count=24)
        assert report["status"] == "mismatch" and caught(report), name
    # The missing capacitor (#182): the reference leaves lane 0's cap_cmim out, so the layout's
    # has no counterpart and lane 0's pad net and VSS pair with different connectivity.
    report = read_comparison(neg / "aib_io_column.missing_cap.request.json",
                             neg / "aib_io_column.missing_cap.runset.report.json", "aib_io_column",
                             GDS, neg / "aib_io_column.missing_cap.ref.spice", 72, cap_count=24,
                             reference_cap_count=23)
    assert report["status"] == "mismatch"
    assert any(m["category"] == "device.unmatched" and m["side"] == "layout" and m["device"]["class"] == "cap_cmim"
               for m in report["mismatches"])
    assert {m["net"]["layout"] for m in report["mismatches"] if m["category"] == "net.unmatched"} == {"PAD", "VSS"}
    control = "pdk_diodevdd_2kv"
    report = read_comparison(neg / f"{control}.swapped.request.json",
                             neg / f"{control}.swapped.report.json", control,
                             neg / f"{control}.swapped.gds", HERE / f"{control}.ref.spice", 1)
    assert report["status"] == "mismatch"
    swaps = {(m["net"]["layout"], m["net"]["reference"]) for m in report["mismatches"]
             if m["category"] == "port.name_mismatch"}
    assert swaps == {("PAD", "VSS"), ("VSS", "PAD")}


if __name__ == "__main__":
    for cell, diodes in DIODE_COUNTS.items():
        check_cell(cell, diodes)
    check_cell("pdk_diodevdd_2kv", 1, HERE / "pdk_diodevdd_2kv.ctl.gds")
    check_seeded_defects()
