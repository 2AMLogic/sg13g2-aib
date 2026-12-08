#!/usr/bin/env python3
"""Check the diodevdd_2kv positive and negative control reports (#523, DR-0031 item 4.analog).

Stdlib only; PDK-free. Usage: python3 -I layout/lvs/check_pdk_control.py

The PDK's LVS runset compares by topology and treats pin names as hints, so on one
three-terminal device it reports `match` for the seeded PAD/VSS swap as well
(neg/pdk_diodevdd_2kv.neg.report.json): `status` alone does not say which pin is which.
`net_correspondence`, the matched layout/reference net pairs, does. This fails unless the
positive report binds the committed stream and card by sha256, extracts one device on three
pins and pairs each pin with its own name, and the negative report binds its own files and
shows the swap. It re-runs nothing: `klt lvs --check` on each report, from its own
directory, is the live check, and it needs the PDK.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / ".." / ".." / "scripts" / "ci"))
import manifest_pins  # noqa: E402  (the one sha256-with-prefix helper, #283)

PINS = ("PAD", "VDDIO", "VSS")
SWAP = {"PAD": "VSS", "VDDIO": "VDDIO", "VSS": "PAD"}   # the seeded E/C exchange
CONTROLS = ((HERE / "pdk_diodevdd_2kv.report.json", HERE, {p: p for p in PINS}),
            (HERE / "neg" / "pdk_diodevdd_2kv.neg.report.json", HERE / "neg", SWAP))


def pin_pairs(report):
    """{layout net: reference net} over the matched pins."""
    return {p["layout"]: p["reference"] for p in report["net_correspondence"] if p["pin"]}


def check(path, base, want):
    report = json.load(open(path))
    name = path.relative_to(HERE) if HERE in path.parents else path
    errs = []
    if report["engine"] != "klayout-runset":
        errs.append(f"engine is {report['engine']}, expected klayout-runset")
    env = report["environment"]
    # a report records the bare digest; manifest_pins.sha is the prefixed form
    for field, f in (("layout_sha256", report["layout"]), ("reference_sha256", report["reference"])):
        if env[field] != manifest_pins.sha((base / f).read_bytes()).removeprefix("sha256:"):
            errs.append(f"{field} is not the sha256 of {f}")
    counts = report["counts"]
    if report["status"] != "match" or any(
            counts[k] != {"layout": 3, "reference": 3, "matched": 3} for k in ("nets", "pins")) or \
            counts["devices"] != {"layout": 1, "reference": 1, "matched": 1}:
        errs.append(f"status {report['status']}, counts {counts}")
    if pin_pairs(report) != want:
        errs.append(f"pins pair as {pin_pairs(report)}, expected {want}")
    return [f"{name}: {e}" for e in errs]


def main():
    errs = []
    for path, base, want in CONTROLS:
        errs += check(path, base, want)
    for e in errs:
        print("ERROR:", e, file=sys.stderr)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
