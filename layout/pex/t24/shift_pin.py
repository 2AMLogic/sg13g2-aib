"""Re-derive the pin table for a change in capacitance from PAD to AC-grounded nodes.

In the pin bench VDDIO and vsubs are AC grounds, so such a change adds the same
value to every archived reading. Verify with single-corner probes.
"""

import argparse
import gzip
import json
from pathlib import Path
import re

BIASES = {"cap_0": "0", "cap_5": "VDDIO/2", "cap_10": "VDDIO"}


def grounded_ff(netlist):
    """PAD capacitance held by the two field-adjusted cards."""
    return sum(float(v) for v in re.findall(
        r"^(?:CPAD PAD vsubs|Clanding_vddio PAD VDDIO) (\S+)f$", netlist, re.M))


def shift(report, delta_ff, limit_ff=100.0):
    rows, over, worst = {}, 0, None
    for name in BIASES:
        readings = []
        for corner in report["corners"]:
            (m,) = [m for m in corner["measurements"] if m["name"] == f"{name}.t24_cpin_ff"]
            readings.append((m["value"] + delta_ff, corner["corner_id"]))
        tt = [v for v, c in readings if c == "tt/1.200V/27C"]
        rows[name] = dict(min_ff=min(readings)[0], tt_ff=tt[0], max_ff=max(readings)[0],
                          within=sum(v <= limit_ff for v, _ in readings), count=len(readings))
        over += rows[name]["count"] - rows[name]["within"]
        worst = max([max(readings), worst] if worst else [max(readings)])
    return dict(delta_ff=delta_ff, rows=rows, over_limit=over, worst_ff=worst[0], worst_corner=worst[1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("old", type=Path, help="composed netlist used by the report")
    parser.add_argument("new", type=Path, help="corrected composed netlist")
    args = parser.parse_args()
    report = json.loads(gzip.decompress(args.report.read_bytes()))
    delta = grounded_ff(args.new.read_text()) - grounded_ff(args.old.read_text())
    print(json.dumps(shift(report, delta), indent=2))
