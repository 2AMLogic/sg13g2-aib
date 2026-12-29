"""Compose a data RX estimate at each common PVT point and bias (output CSV).

The isolated diode results approximate each diode seeing the forced pad voltage.
The nominal SPICE comparison in the record measures this approximation with the
secondary diode on the protected side of the series resistor.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

PEX = Path(__file__).resolve().parent.parent
ROOT = PEX.parents[1]
PINS = PEX / "records/20261228T045443Z/aib_io_rx.pex.report.json"
DIODE = ROOT / "sim/dc-static/records/20261110T084631Z/esd-diode-report.json"
sys.path.insert(0, str(ROOT / "sim"))
import pvt_full  # noqa: E402


def estimates(field, writer):
    pin_record = json.loads(PINS.read_text())
    if "sha256:" + field["gds_sha256"] != pin_record["provenance"]["input"]["content_hash"]:
        raise ValueError("field and pin extractions differ in stream")
    pins = {(r["corner_id"], r["measurement"]): r["extracted_value"]
            for r in pin_record["delta"] if r["measurement"].endswith(".t24_cpin_ff")
            and r["extracted_status"] in ("pass", "fail")}
    diodes = {(c["corner_id"], m["name"]): m["value"]
              for c in json.loads(DIODE.read_text())["corners"] if c["status"] == "pass"
              for m in c["measurements"] if m["step"].startswith("cap_a_") and m["status"] == "pass"}
    writer.writerow(("corner_id", "pad_vddio_fraction", "raw_rx_ff", "one_diode_ff",
                     "stack_delta_ff", "estimated_rx_ff", "margin_to_100_ff"))
    stack_delta = field["field_ff"] - field["deck_ff"]
    for proc in pvt_full.PROCESS:
        for vdd in pvt_full.SUPPLY_V:
            for temp in pvt_full.TEMPERATURE_C:
                corner = f"{proc}/{vdd:.3f}V/{temp}C"
                for frac, suffix in [(0, "0"), (0.5, "5"), (1, "10")]:
                    raw = pins[corner, f"cap_{suffix}.t24_cpin_ff"]
                    diode = diodes[corner, f"cap_a_{suffix}.cpad_a_{suffix}_ff"]
                    total = raw + 2 * diode + stack_delta
                    writer.writerow((corner, frac, raw, diode, f"{stack_delta:.4f}",
                                     f"{total:.4f}", f"{100 - total:.4f}"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("field", type=Path, help="JSON output from solve_stack.py")
    args = parser.parse_args()
    estimates(json.loads(args.field.read_text()), csv.writer(sys.stdout, lineterminator="\n"))
