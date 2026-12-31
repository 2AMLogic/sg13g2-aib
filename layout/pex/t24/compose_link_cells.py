"""Restore the shipped protection in the three extracted TX and clock cells for CH."""

import argparse
import json
from pathlib import Path

CELLS = {"aib_io_rx_clk": 2, "aib_io_tx": 1, "aib_io_tx_clk": 2}


def restore(raw, cell, pad_count, field):
    lines = raw.splitlines()
    diodes = []
    pads = set()
    for line in lines:
        if not line.startswith("X") or not line.endswith("rppd l=1U w=2U"):
            continue
        # The released isolation resistor uniquely identifies PAD and PADI
        # on each half of a pair, including the unnamed internal PEX nets.
        a, b = [terminal.split("__t")[0] for terminal in line.split()[1:3]]
        pad, protected = (a, b) if a.startswith("PAD") else (b, a)
        if pad in pads or pad not in {"PAD", "PAD|PAD$1"} or not protected.startswith(r"\$"):
            raise ValueError(f"unexpected {cell} protection terminals {a} {b}")
        i = len(pads)
        pads.add(pad)
        diodes += [
            f"XDp1_{i} VDDIO {pad} VSS diodevdd_2kv m=1",
            f"XDp2_{i} VDDIO {protected} VSS diodevdd_2kv m=1",
        ]
        (index,) = [
            j for j, cap in enumerate(lines) if cap.startswith("C") and cap.split()[1:3] == [pad, "vsubs"]
        ]
        capacitor = lines[index].split()
        corrected = float(capacitor[3]) * 1e15 - field["deck_ff"] + field["field_ff"]
        if corrected <= 0:
            raise ValueError(f"nonpositive corrected {cell} {pad} shunt")
        capacitor[3] = f"{corrected:.10g}f"
        lines[index] = " ".join(capacitor)
    if len(pads) != pad_count or "diodevdd_2kv" in raw:
        raise ValueError(f"expected {pad_count} released pad networks in {cell}")
    end = lines.index(f".ENDS {cell}")
    lines[end:end] = diodes
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extractions", type=Path, help="directory containing CELL/raw.spice for each cell")
    parser.add_argument("field", type=Path, help="DR-0034 shipped landing field.json")
    args = parser.parse_args()
    field = json.loads(args.field.read_text())
    for cell, count in CELLS.items():
        print(restore((args.extractions / cell / "raw.spice").read_text(), cell, count, field), end="")
