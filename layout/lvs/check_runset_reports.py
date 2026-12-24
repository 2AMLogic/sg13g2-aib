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
DIODE_COUNTS = {"aib_io_tx": 2, "aib_io_rx": 2, "aib_io_tx_clk": 4,
                "aib_io_rx_clk": 4, "aib_io_column": 96}


def read_comparison(request_path, report_path, top, layout, reference, diode_count):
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
    assert census["reference"]["DIODEVDD_2KV"] == diode_count
    assert census["reference_source"]["DIODEVDD_2KV"] == diode_count
    assert report["provenance"]["runset"]["strict_top_port_mode"]
    return report


def check_cell(top, diode_count, layout=GDS):
    ref = HERE / f"{top}.ref.spice"
    report = read_comparison(HERE / f"{top}.request.json", HERE / f"{top}.runset.report.json",
                             top, layout, ref, diode_count)
    assert report["status"] == "match"
    for counts in report["counts"].values():
        assert counts["layout"] == counts["reference"] == counts["matched"] > 0
    pins = next(line.split()[2:] for line in ref.read_text().splitlines()
                if line.upper().startswith(f".SUBCKT {top.upper()} "))
    pairs = [(p["layout"], p["reference"]) for p in report["net_correspondence"] if p["pin"]]
    assert sorted(pairs) == sorted((p, p) for p in pins)


def check_seeded_defects():
    neg = HERE / "neg"
    report = read_comparison(neg / "aib_io_column.neg.request.json",
                             neg / "aib_io_column.neg.runset.report.json", "aib_io_column",
                             GDS, neg / "aib_io_column.rewired.ref.spice", 96)
    assert report["status"] == "mismatch"
    assert any(m["category"] == "device.unmatched" and
               m["device"]["reference"] == "T0ESD_MCLAMP_F0" for m in report["mismatches"])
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
