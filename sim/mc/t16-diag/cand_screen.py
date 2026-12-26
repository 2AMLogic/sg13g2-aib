#!/usr/bin/env python3
"""T-16 candidate probe: the nominal skew of a bench copy of one cell with one resize, at one
operating point.

Local debug probe (issue #609 diagnosis): ONE `ngspice -b` per invocation, one candidate at one
corner, no Monte Carlo, non-mismatch sections, read with stage_probe.py's deck and
measurements. The screen over all candidates and corners is the fleet request
`request_t16_nomscreen.json`; do not loop this script. The candidates are
gen_t16_diag.py's RESIZE_CANDS.

    source sim/harness/env.sh
    python3 -I sim/mc/t16-diag/cand_screen.py nand_p1.5x ss 1.08 125 [--json out.json]
"""
import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stage_probe  # noqa: E402  (puts sim/ on sys.path)
from gen_t16_diag import RESIZE_CANDS  # noqa: E402
import pvt_full  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("candidate", choices=tuple(RESIZE_CANDS))
    ap.add_argument("process", choices=tuple(pvt_full.PROCESS))
    ap.add_argument("supply_v", type=float, choices=pvt_full.SUPPLY_V)
    ap.add_argument("temperature_c", type=int, choices=pvt_full.TEMPERATURE_C)
    ap.add_argument("--json", type=Path, help="also write the reading to this file")
    ap.add_argument("--work", type=Path, default=Path(os.environ.get("TMPDIR", "/tmp")) / "t16-cand-probe")
    a = ap.parse_args()
    if not os.environ.get("PDK_ROOT"):
        raise SystemExit("source sim/harness/env.sh first (PDK_ROOT)")
    d = stage_probe.read(stage_probe.run(a.process, a.supply_v, a.temperature_c, a.work,
                                         RESIZE_CANDS[a.candidate]))
    out = {"candidate": a.candidate, "corner": f"{a.process}/{a.supply_v}V/{a.temperature_c}C",
           "kind": "local single-corner probe, nominal devices, no Monte Carlo",
           "skew_ps": d["skew_ps"],
           "fall_minus_rise_rx_pad_ps": round(d["clk_fall"]["rx_pad"] - d["clk_rise"]["rx_pad"], 3),
           "gp_fall": d["clk_rise"]["gp"], "gp_rise": d["clk_fall"]["gp"],
           "gn_fall": d["clk_rise"]["gn"], "gn_rise": d["clk_fall"]["gn"]}
    if a.json:
        a.json.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
