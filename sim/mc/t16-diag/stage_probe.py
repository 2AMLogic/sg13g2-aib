#!/usr/bin/env python3
"""T-16 stage probe: one operating point of the T-16 bench with every stage crossing measured.

Local debug probe (issue #609 diagnosis): ONE `ngspice -b` per invocation, no Monte Carlo,
the non-mismatch corner sections, so the nominal skew and the half-rail crossing of every
stage from DIN to the RX pad are read at one corner. The 45-corner grid of this deck is the
fleet request `request_t16_stages.json`; this script is for looking at one corner by hand.

    source sim/harness/env.sh
    python3 -I sim/mc/t16-diag/stage_probe.py ss 1.08 125            # one corner, table on stdout
    python3 -I sim/mc/t16-diag/stage_probe.py ss 1.08 125 --json out.json

Times are in ps after the stimulus midpoint (data 2.05 ns, clock 2.55 ns). Each probe node is
a B-source copy of the stage node against half its own rail, so every card reads VAL=0.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "sim"))
import pvt_full  # noqa: E402
sys.path.insert(0, str(HERE))
from gen_t16_diag import cell_copy  # noqa: E402

PDK = Path(os.environ.get("PDK_ROOT", "")) / "ihp-sg13g2/libs.tech/ngspice"

PROBES = """
Bdsc   dsc   0 V = v(rxc) - 0.5*v(vdd_crx)
Bdscn  dscn  0 V = v(rxcb) - 0.5*v(vdd_crx)
Bnda   nda   0 V = v(da) - 0.5*v(vdd_atx)
Bndc   ndc   0 V = v(dcp) - 0.5*v(vdd_ctx)
Bndcn  ndcn  0 V = v(dcn) - 0.5*v(vdd_ctx)
Btpa   tpa   0 V = v(xa.txp) - 0.5*v(vdd_atx)
Btpc   tpc   0 V = v(xcp.txp) - 0.5*v(vdd_ctx)
Btpcn  tpcn  0 V = v(xcn.txp) - 0.5*v(vdd_ctx)
Bgpa   gpa   0 V = v(xa.xtx.gp) - 0.5*v(vdd_atx)
Bgna   gna   0 V = v(xa.xtx.gn) - 0.5*v(vdd_atx)
Bgpc   gpc   0 V = v(xcp.xtx.gp) - 0.5*v(vdd_ctx)
Bgnc   gnc   0 V = v(xcp.xtx.gn) - 0.5*v(vdd_ctx)
Bgpcn  gpcn  0 V = v(xcn.xtx.gp) - 0.5*v(vdd_ctx)
Bgncn  gncn  0 V = v(xcn.xtx.gn) - 0.5*v(vdd_ctx)
Bdpa   dpa   0 V = v(xa.xtx.dp) - 0.5*v(vdd_atx)
Bdna   dna   0 V = v(xa.xtx.dn) - 0.5*v(vdd_atx)
Bdpc   dpc   0 V = v(xcp.xtx.dp) - 0.5*v(vdd_ctx)
Bdnc   dnc   0 V = v(xcp.xtx.dn) - 0.5*v(vdd_ctx)
Bdpcn  dpcn  0 V = v(xcn.xtx.dp) - 0.5*v(vdd_ctx)
Bdncn  dncn  0 V = v(xcn.xtx.dn) - 0.5*v(vdd_ctx)
"""
# measurement, probe node, edge: data lane a rises, clock lane c rises, clock lane cn falls
CARDS = [("t_din", "nda", "RISE"), ("t_dinc", "ndc", "RISE"), ("t_dincn", "ndcn", "FALL"),
         ("t_gpa", "gpa", "FALL"), ("t_gna", "gna", "FALL"),
         ("t_gpc", "gpc", "FALL"), ("t_gnc", "gnc", "FALL"),
         ("t_gpcn", "gpcn", "RISE"), ("t_gncn", "gncn", "RISE"),
         ("t_dpa", "dpa", "RISE"), ("t_dpc", "dpc", "RISE"), ("t_dpcn", "dpcn", "FALL"),
         ("t_tpa", "tpa", "RISE"), ("t_tpc", "tpc", "RISE"), ("t_tpcn", "tpcn", "FALL"),
         ("t_dsa", "dsa", "RISE"), ("t_dsc", "dsc", "RISE"), ("t_dscn", "dscn", "FALL"),
         ("t_csig", "csig", "RISE")]


def deck(proc: str, vdd: float, temp: int, resize: dict | None = None) -> str:
    """The probe deck; `resize` ({cell: {instance: (w, ng)}}) swaps in resized bench copies."""
    resize = resize or {}
    res, dio = pvt_full.PROCESS[proc]
    sec = pvt_full.mos_section(proc)                       # the non-mismatch section: nominal devices
    out = []
    for l in (ROOT / "sim/mc/tb_t16.cir").read_text().splitlines():
        if not l.strip() or l.startswith("*"):
            continue
        if l.startswith(".include ../../spec"):
            l = f".include {ROOT}/spec/channel/channel_rc.cir"
        elif l.startswith(".include ../../design"):
            cell = l.split("/")[-1].removesuffix(".spice")
            out.append(cell_copy(cell, "c", resize=resize[cell]) if cell in resize
                       else f".include {ROOT}/design/{cell}.spice")
            continue
        elif l.startswith(".include ../harness"):
            l = f".include {ROOT}/sim/harness/channel_link.inc"
        elif l.startswith(".include edge_lane.inc"):
            lane = (ROOT / "sim/mc/edge_lane.inc").read_text()
            for cell in resize:
                if f" {cell}\n" not in lane:
                    raise SystemExit(f"sim/mc/edge_lane.inc: no lane instantiates {cell}")
                lane = lane.replace(f" {cell}\n", f" {cell}_c\n")
            out.append(lane)
            continue
        elif l.startswith("Vdd_"):
            l = l.replace("DC 1.2", f"DC {vdd}")
        out.append(l)
    meas = "\n".join(f".meas tran {n} WHEN v({node})=0 {edge}=1" for n, node, edge in CARDS)
    return (f".lib {PDK}/models/{pvt_full.LIB_MOS.rsplit('/', 1)[-1]} {sec}\n"
            f".lib {PDK}/models/{pvt_full.LIB_RES.rsplit('/', 1)[-1]} {res}\n"
            f".lib {PDK}/models/{pvt_full.LIB_DIO.rsplit('/', 1)[-1]} {dio}\n.temp {temp}\n"
            + "\n".join(out) + "\n" + PROBES + meas + "\n.control\n"
            + "".join(f"pre_osdi {PDK}/osdi/{m}.osdi\n" for m in pvt_full.OSDI)
            + "tran 2p 5n 0 5p\n.endc\n.end\n")


def run(proc: str, vdd: float, temp: int, work: Path, resize: dict | None = None) -> dict:
    work.mkdir(parents=True, exist_ok=True)
    (work / "tb.cir").write_text(deck(proc, vdd, temp, resize))
    p = subprocess.run(["ngspice", "-b", "tb.cir"], cwd=work, capture_output=True, text=True,
                       timeout=600, env=dict(os.environ, OMP_NUM_THREADS="1"))
    (work / "ngspice.log").write_text(p.stdout + p.stderr)
    r = {k: float(v) for k, v in re.findall(r"^(t_\w+)\s*=\s*([-\d.e+]+)", p.stdout, re.M)}
    if p.returncode or len(r) != len(CARDS):
        raise SystemExit(f"probe {proc}/{vdd}/{temp}: ngspice rc={p.returncode}, {len(r)} of {len(CARDS)} "
                         f"measurements; see {work / 'ngspice.log'}")
    return r


DATA, CLK = 2.05e-9, 2.55e-9          # the stimulus midpoints (tb_t16.cir ramps)


def read(r: dict, t0: float = DATA) -> dict:
    ps = lambda k, b=t0: round((r[k] - b) * 1e12, 3)  # noqa: E731
    lane = lambda d, g, n, dr, tp, rx: {"din": ps(d), "gp": ps(g), "gn": ps(n), "drain": ps(dr),  # noqa: E731
                                        "tx_pad": ps(tp), "rx_pad": ps(rx)}
    ps_c = lambda k: round((r[k] - CLK) * 1e12, 3)  # noqa: E731
    lane_c = lambda d, g, n, dr, tp, rx: {"din": ps_c(d), "gp": ps_c(g), "gn": ps_c(n), "drain": ps_c(dr),  # noqa: E731
                                          "tx_pad": ps_c(tp), "rx_pad": ps_c(rx)}
    return {"skew_ps": round((r["t_csig"] - r["t_dsa"] - 0.5e-9) * 1e12, 3),
            "data_rise": lane("t_din", "t_gpa", "t_gna", "t_dpa", "t_tpa", "t_dsa"),
            "clk_rise": lane_c("t_dinc", "t_gpc", "t_gnc", "t_dpc", "t_tpc", "t_dsc"),
            "clk_fall": lane_c("t_dincn", "t_gpcn", "t_gncn", "t_dpcn", "t_tpcn", "t_dscn"),
            "csig_zero": ps_c("t_csig")}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("process", choices=tuple(pvt_full.PROCESS))
    ap.add_argument("supply_v", type=float, choices=pvt_full.SUPPLY_V)
    ap.add_argument("temperature_c", type=int, choices=pvt_full.TEMPERATURE_C)
    ap.add_argument("--json", type=Path, help="also write the reading to this file")
    ap.add_argument("--work", type=Path, default=Path(os.environ.get("TMPDIR", "/tmp")) / "t16-stage-probe")
    a = ap.parse_args()
    if not os.environ.get("PDK_ROOT"):
        raise SystemExit("source sim/harness/env.sh first (PDK_ROOT)")
    r = run(a.process, a.supply_v, a.temperature_c, a.work)
    out = {"corner": f"{a.process}/{a.supply_v}V/{a.temperature_c}C", "kind": "local single-corner probe, "
           "nominal devices (non-mismatch sections), no Monte Carlo", **read(r, 2.05e-9)}
    if a.json:
        a.json.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
