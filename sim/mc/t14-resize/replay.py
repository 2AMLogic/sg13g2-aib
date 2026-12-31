#!/usr/bin/env python3
"""Stage a candidate record's netlists, decks and requests so it replays without its branch.

    python3 -I sim/mc/t14-resize/replay.py t13|t14 <empty dir>

Stdlib only. The record decks `.include ../../design/...`, which from `sim/mc` is the
SHIPPED design, not the candidate. This copies the record's archived netlists to
`<dir>/design/` and its decks and requests to `<dir>/sim/mc/`, after checking every file
against the sha256 in `record.json`; run `klt sim` from `<dir>/sim/mc`.
"""
import hashlib
import json
import sys
from pathlib import Path

MC = Path(__file__).resolve().parents[1]
RECORDS = {
    "t13": "records/20261231T160019Z-t13-resize",
    "t14": "records/20261231T160019Z-t14-resize",
}


def layout(row: str) -> dict:
    """{path under the staging root: record file} for one row."""
    names = {f"design/{n}": n for n in ("aib_tx_data.spice", "aib_tx_clk.spice", "aib_pad_esd.spice")}
    for n in (f"tb_{row}.cir", f"tb_{row}_ctl.cir", f"request_{row}.json", f"request_{row}_ctl.json"):
        names[f"sim/mc/{n}"] = n
    return names


def stage(row: str, out: Path) -> None:
    rec = MC / RECORDS[row]
    pins = json.loads((rec / "record.json").read_text())["inputs_sha256"]
    for dest, name in layout(row).items():
        data = (rec / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != pins[name]:
            raise SystemExit(f"{rec.name}/{name}: sha256 differs from record.json")
        target = out / dest
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in RECORDS:
        raise SystemExit(__doc__)
    out = Path(sys.argv[2])
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty")
    stage(sys.argv[1], out)
