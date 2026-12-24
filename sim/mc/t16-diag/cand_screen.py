#!/usr/bin/env python3
"""T-16 candidate screen: the nominal skew of a bench copy of one cell with one resize, at
the corners that bind on either side of the T-16 window.

Local debug probes (issue #609 diagnosis): one `ngspice -b` per (candidate, corner), no
Monte Carlo, non-mismatch sections, read with sim/mc/t16-diag/stage_probe.py's measurements.
Every candidate is a bench copy of the design cell with `w`/`ng` changed on named instances
only (nodes, model, l and m as design/ has them); design/ itself is not touched. The Monte
Carlo reading of the candidates this screen leaves standing is the fleet request
`request_t16_screen.json`.

    source sim/harness/env.sh
    python3 -I sim/mc/t16-diag/cand_screen.py base nand_p1.5x xmn30 --json out.json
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
sys.path.insert(0, str(HERE))
import pvt_full  # noqa: E402
from stage_probe import CARDS, PROBES, read  # noqa: E402

PDK = Path(os.environ.get("PDK_ROOT", "")) / "ihp-sg13g2/libs.tech/ngspice"
CELLS = {n: (ROOT / "design" / f"{n}.spice").read_text() for n in ("aib_tx_data", "aib_rx_data", "aib_rx_inv")}
NAND_PULLUP = {"1.5x": {"XMnd1p": ("6u", 3), "XMnd2p": ("6u", 3)}, "2x": {"XMnd1p": ("8u", 4), "XMnd2p": ("8u", 4)},
               "3x": {"XMnd1p": ("12u", 6), "XMnd2p": ("12u", 6)}}
NAND_ALL_2X = {**NAND_PULLUP["2x"], "XMnd1n": ("8u", 4), "XMnd2n": ("8u", 4)}
NOR_ALL_2X = {"XMnr1p": ("16u", 8), "XMnr2p": ("16u", 8), "XMnr1n": ("4u", 4), "XMnr2n": ("4u", 4)}

# candidate -> {cell: {instance: (total width, finger count)}}
CANDS = {
    "base": {},
    "nand_p1.5x": {"aib_tx_data": NAND_PULLUP["1.5x"]},
    "nand_p2x": {"aib_tx_data": NAND_PULLUP["2x"]},
    "nand_p3x": {"aib_tx_data": NAND_PULLUP["3x"]},
    "nand_2x": {"aib_tx_data": NAND_ALL_2X},
    "predrv_2x": {"aib_tx_data": {**NAND_ALL_2X, **NOR_ALL_2X}},
    "predrv_4x": {"aib_tx_data": {k: (f"{2 * int(w[:-1])}u", 2 * ng) for k, (w, ng) in {**NAND_ALL_2X, **NOR_ALL_2X}.items()}},
    "xmn16": {"aib_tx_data": {"XMn": ("16u", 16)}},
    "xmn30": {"aib_tx_data": {"XMn": ("30u", 30)}},
    "rxinv_2x": {"aib_rx_inv": {"XMi1n": ("2u", 2), "XMi1p": ("5u", 2)}},
    "rxdata_in2x": {"aib_rx_data": {"XMnp": ("2u", 2), "XMnn": ("2u", 2)}},
}
# the two missing corners and the tightest on the negative side (DR-0037, bounded margins)
CORNERS = (("ss", 1.08, 125), ("ss", 1.08, 27), ("ff", 1.08, 125), ("ff", 1.08, -40), ("sf", 1.08, -40))


def cell_copy(cell: str, resize: dict) -> str:
    out, hits = [], 0
    for l in CELLS[cell].splitlines():
        if not l.strip() or l.startswith("*"):
            continue
        tok = l.split()
        if tok[0] == ".subckt":
            l = ".subckt " + tok[1] + "_c " + " ".join(tok[2:])
        elif tok[0] in resize:
            w, ng = resize[tok[0]]
            l = " ".join(f"w={w}" if t.startswith("w=") else f"ng={ng}" if t.startswith("ng=") else t for t in tok)
            hits += 1
        out.append(l)
    if hits != len(resize):
        raise SystemExit(f"{cell}: resize anchors matched {hits} times, expected {len(resize)}")
    return "\n".join(out) + "\n"


def deck(proc: str, vdd: float, temp: int, cand: str) -> str:
    res, dio = pvt_full.PROCESS[proc]
    out = []
    for l in (ROOT / "sim/mc/tb_t16.cir").read_text().splitlines():
        if not l.strip() or l.startswith("*"):
            continue
        if l.startswith(".include ../../spec"):
            l = f".include {ROOT}/spec/channel/channel_rc.cir"
        elif l.startswith(".include ../../design"):
            cell = l.split("/")[-1].removesuffix(".spice")
            out.append(cell_copy(cell, CANDS[cand].get(cell, {})) if cell in CANDS[cand]
                       else f".include {ROOT}/design/{cell}.spice")
            continue
        elif l.startswith(".include ../harness"):
            l = f".include {ROOT}/sim/harness/channel_link.inc"
        elif l.startswith(".include edge_lane.inc"):
            lane = (ROOT / "sim/mc/edge_lane.inc").read_text()
            for cell in CANDS[cand]:
                lane = lane.replace(f" {cell}\n", f" {cell}_c\n")
            out.append(lane)
            continue
        elif l.startswith("Vdd_"):
            l = l.replace("DC 1.2", f"DC {vdd}")
        out.append(l)
    meas = "\n".join(f".meas tran {n} WHEN v({node})=0 {edge}=1" for n, node, edge in CARDS)
    return (f".lib {PDK}/models/{pvt_full.LIB_MOS.rsplit('/', 1)[-1]} {pvt_full.mos_section(proc)}\n"
            f".lib {PDK}/models/{pvt_full.LIB_RES.rsplit('/', 1)[-1]} {res}\n"
            f".lib {PDK}/models/{pvt_full.LIB_DIO.rsplit('/', 1)[-1]} {dio}\n.temp {temp}\n"
            + "\n".join(out) + "\n" + PROBES + meas + "\n.control\n"
            + "".join(f"pre_osdi {PDK}/osdi/{m}.osdi\n" for m in pvt_full.OSDI)
            + "tran 2p 5n 0 5p\n.endc\n.end\n")


def probe(cand: str, proc: str, vdd: float, temp: int, work: Path) -> dict:
    work = work / f"{cand}_{proc}_{vdd}_{temp}".replace(".", "p").replace("-", "m")
    work.mkdir(parents=True, exist_ok=True)
    (work / "tb.cir").write_text(deck(proc, vdd, temp, cand))
    p = subprocess.run(["ngspice", "-b", "tb.cir"], cwd=work, capture_output=True, text=True,
                       timeout=600, env=dict(os.environ, OMP_NUM_THREADS="1"))
    (work / "ngspice.log").write_text(p.stdout + p.stderr)
    r = {k: float(v) for k, v in re.findall(r"^(t_\w+)\s*=\s*([-\d.e+]+)", p.stdout, re.M)}
    if p.returncode or len(r) != len(CARDS):
        raise SystemExit(f"{cand} {proc}/{vdd}/{temp}: ngspice rc={p.returncode}, {len(r)} of {len(CARDS)} "
                         f"measurements; see {work / 'ngspice.log'}")
    d = read(r)
    return {"skew_ps": d["skew_ps"],
            "fall_minus_rise_rx_pad_ps": round(d["clk_fall"]["rx_pad"] - d["clk_rise"]["rx_pad"], 3),
            "gp_fall": d["clk_rise"]["gp"], "gp_rise": d["clk_fall"]["gp"],
            "gn_fall": d["clk_rise"]["gn"], "gn_rise": d["clk_fall"]["gn"]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("candidates", nargs="*", default=list(CANDS), metavar="CANDIDATE")
    ap.add_argument("--json", type=Path, help="also write the whole screen to this file")
    ap.add_argument("--work", type=Path, default=Path(os.environ.get("TMPDIR", "/tmp")) / "t16-cand-screen")
    a = ap.parse_args()
    if not os.environ.get("PDK_ROOT"):
        raise SystemExit("source sim/harness/env.sh first (PDK_ROOT)")
    bad = [c for c in a.candidates if c not in CANDS]
    if bad:
        raise SystemExit(f"unknown candidate(s) {bad}; known: {list(CANDS)}")
    table = {}
    for cand in a.candidates:
        table[cand] = {f"{p}/{v}V/{t}C": probe(cand, p, v, t, a.work) for p, v, t in CORNERS}
        print(f"== {cand}")
        for k, r in table[cand].items():
            print(f"   {k:16s} skew={r['skew_ps']:+.2f}  fall-rise={r['fall_minus_rise_rx_pad_ps']:+.2f}  "
                  f"GP fall {r['gp_fall']:.1f} rise {r['gp_rise']:.1f}   GN fall {r['gn_fall']:.1f} rise {r['gn_rise']:.1f}")
    if a.json:
        a.json.write_text(json.dumps({"kind": "local single-corner probes, nominal devices, no Monte Carlo",
                                      "candidates": {c: CANDS[c] for c in a.candidates}, "readings": table},
                                     indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
