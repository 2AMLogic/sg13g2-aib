#!/usr/bin/env python3
"""Generate the T-16 diagnosis decks and their `klt sim` requests (issue #609).

Stdlib only. `python3 -I sim/mc/t16-diag/gen_t16_diag.py [--check]` writes (or checks)

  tb_t16_stages.cir / request_t16_stages.json    which edge and which stage set the two SS
                                                 misses: the T-16 bench (sim/mc/tb_t16.cir)
                                                 with its lane triple replicated side by
                                                 side in variants that each remove or swap
                                                 one stage, no Monte Carlo, over the
                                                 45-corner PVT-FULL grid, so one unit gives
                                                 the skew of every variant at one corner
                                                 and the base variant's stage timings.
  tb_t16_nomscreen.cir / request_t16_nomscreen.json  the nominal resize-candidate screen:
                                                 every candidate side by side, no Monte
                                                 Carlo, at the corners that bind on either
                                                 side.
  tb_t16_mmattrib.cir / request_t16_mmattrib.json  which device group carries the T-16 sigma
                                                 at the two missing corners: the bench
                                                 replicated in variants that each switch
                                                 per-instance mismatch off (`mm_ok=0`) in
                                                 one group of a bench copy of the cell,
                                                 under one Monte Carlo, so every variant
                                                 sees the same draws.

Not a graded record and not design evidence: the variant cells are bench copies with
one stated change each, derived from design/ and sim/mc/edge_lane.inc by anchored
substitution (sim/gen_common.py `seed`), so a design edit that moves an anchor fails
--check here instead of silently measuring a stale deck. The base variant (v0, m0) is
edge_lane.inc and design/ as they are.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MC = HERE.parent          # sim/mc
SIM = MC.parent           # sim
ROOT = SIM.parent         # repo root
sys.path.insert(0, str(SIM))
import gen_common  # noqa: E402  (seed, write_or_check)
import pvt_full  # noqa: E402  (the one PVT-FULL corner-bundle definition)

DIAG_SEED = 4490   # not one of the recorded campaign seeds (4410..4431)

# The two missing corners of DR-0037, by their (process, supply, temperature) axes.
MM_PROCESS = ("ss",)
MM_SUPPLY_V = [1.08]
MM_TEMPERATURE_C = [27, 125]
# the screen's corners: the two missing ones and the tightest on the negative side, each
# family at the binding supply (one process entry per point is not expressible, so the
# screen takes the product and the extra ff/sf points at 27 C and 125 C come with it)
SCREEN_PROCESS = ("ss", "ff", "sf")
SCREEN_SUPPLY_V = [1.08]
SCREEN_TEMPERATURE_C = [27, 125]

SUPPLIES = ("vdd_atx", "vdd_arx", "vdd_btx", "vdd_brx", "vdd_ctx", "vdd_crx")   # gen_mc.py EDGE_SUPPLIES


def _cards(path: Path) -> list:
    """A netlist's cards without its comments."""
    return [l for l in path.read_text().splitlines() if l.strip() and not l.startswith("*")]


def _swap(text: str, old: str, new: str, n: int, what: str) -> str:
    """`text` with `old` replaced by `new` exactly `n` times, else a loud failure."""
    if text.count(old) != n:
        raise SystemExit(f"{what}: anchor {old!r} matched {text.count(old)} times in its source, expected {n}")
    return text.replace(old, new)


LANE_TEXT = "\n".join(_cards(MC / "edge_lane.inc")) + "\n"
WHAT = "sim/mc/edge_lane.inc"


def lane_variants() -> dict:
    """variant -> (lane text, one-line statement of the change)."""
    out = {}
    out["v0"] = (LANE_TEXT, "the bench as it is (edge_lane.inc)")
    out["v1"] = (_swap(LANE_TEXT, "Xrxi  rxi dout vrx 0 aib_rx_inv", "Xrxi  rxi dout vrx 0 aib_rx_data", 1, WHAT),
                 "clock pair on aib_rx_data, the data lane's receiver")
    out["v2"] = (_swap(LANE_TEXT, "Xrx   rxi dout vrx 0 aib_rx_data", "Xrx   rxi dout vrx 0 aib_rx_inv", 1, WHAT),
                 "data lane on aib_rx_inv, the clock pair's receiver")
    v3 = _swap(_swap(LANE_TEXT, "Xrx   rxi dout vrx 0 aib_rx_data\n", "", 1, WHAT),
               "Xrxi  rxi dout vrx 0 aib_rx_inv\n", "", 1, WHAT)
    out["v3"] = (_swap(v3, "Cdout dout 0 5f\n", "Cdout dout 0 5f\nRdout dout 0 1G\n", 2, WHAT),
                 "no receiver on any lane: the RX pad carries its ESD cell only (the idle "
                 "DOUT node is closed to ground through 1 Gohm so it is not floating)")
    v4 = _swap(_swap(LANE_TEXT, "Xrx   rxi dout vrx 0 aib_rx_data", "Xrx   rxp dout vrx 0 aib_rx_data", 1, WHAT),
               "Xrxi  rxi dout vrx 0 aib_rx_inv", "Xrxi  rxp dout vrx 0 aib_rx_inv", 1, WHAT)
    out["v4"] = (_swap(v4, "Xesdr rxp rxi vrx 0 aib_pad_esd\n", "", 2, WHAT),
                 "no RX-side ESD cell: each receiver sits on the pad node directly")
    out["v5"] = (_swap(LANE_TEXT, "Xesdt txp txi vtx 0 aib_pad_esd\n", "", 2, WHAT), "no TX-side ESD cell")
    out["v6"] = (_swap(LANE_TEXT, "Xlnk  txp rxp 0 link", "Vlnk  txp rxp 0", 2, WHAT),
                 "no channel: TX pad wired to RX pad")
    return out


def rename(txt: str, v: str) -> str:
    txt = _swap(txt, ".subckt lane ", f".subckt lane_{v} ", 1, "rename")
    txt = _swap(txt, ".subckt lane_clk ", f".subckt lane_clk_{v} ", 1, "rename")
    txt = _swap(txt, ".ends lane\n", f".ends lane_{v}\n", 1, "rename")
    return _swap(txt, ".ends lane_clk\n", f".ends lane_clk_{v}\n", 1, "rename")


def cell_copy(name: str, suffix: str, mm_off: tuple = (), resize: dict | None = None) -> str:
    """design/<name>.spice as a bench copy named <name>_<suffix> with (a) `mm_ok=0` appended to
    every MOS card whose instance name is in `mm_off` (the PDK subckt parameter that sets the
    per-instance mismatch deviation to zero) and (b) `w`/`ng` replaced on every card whose
    instance is a key of `resize` ({instance: (total width, finger count)}; nodes, model, l
    and m stay as design/ has them). An anchor that matches the wrong number of cards fails."""
    out, hits, res = [], 0, 0
    resize = resize or {}
    for l in _cards(ROOT / "design" / f"{name}.spice"):
        tok = l.split()
        if tok[0] == ".subckt":
            l = f".subckt {name}_{suffix} " + " ".join(tok[2:])
        else:
            if tok[0] in mm_off and any(t.startswith("sg13_lv_") for t in tok):
                l += " mm_ok=0"
                hits += 1
            if tok[0] in resize:
                w, ng = resize[tok[0]]
                l = " ".join(f"w={w}" if t.startswith("w=") else f"ng={ng}" if t.startswith("ng=") else t for t in tok)
                res += 1
        out.append(l)
    if hits != len(mm_off) or res != len(resize):
        raise SystemExit(f"{name}_{suffix}: anchors matched mm_ok {hits}/{len(mm_off)}, resize {res}/{len(resize)}")
    return "\n".join(out) + "\n"


TX_PREDRIVE = ("XMi1p", "XMi1n", "XMnd1p", "XMnd2p", "XMnd1n", "XMnd2n",
               "XMnr1p", "XMnr2p", "XMnr1n", "XMnr2n", "XMpu", "XMpd")
TX_OUTPUT = ("XMp", "XMn")
RX_DATA = ("XMtail", "XMnp", "XMnn", "XMlp", "XMln", "XMi2p", "XMi2n")
RX_INV = ("XMi1p", "XMi1n", "XMi2p", "XMi2n")
ESD = ("XMn1", "XMclamp", "XMn2")
NAND_PULLUP = {"1.5x": {"XMnd1p": ("6u", 3), "XMnd2p": ("6u", 3)}, "2x": {"XMnd1p": ("8u", 4), "XMnd2p": ("8u", 4)},
               "3x": {"XMnd1p": ("12u", 6), "XMnd2p": ("12u", 6)}}
NAND_ALL_2X = {**NAND_PULLUP["2x"], "XMnd1n": ("8u", 4), "XMnd2n": ("8u", 4)}
NOR_ALL_2X = {"XMnr1p": ("16u", 8), "XMnr2p": ("16u", 8), "XMnr1n": ("4u", 4), "XMnr2n": ("4u", 4)}

# nominal screen candidate -> {cell: {instance: (total width, finger count)}}
RESIZE_CANDS = {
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
NOMSCREEN_VARIANTS = {f"r{i}": ({c: {"resize": r} for c, r in by_cell.items()}, name)
                      for i, (name, by_cell) in enumerate(RESIZE_CANDS.items())}

# variant -> ({cell: {"mm_off": instances, "resize": {instance: (w, ng)}}}, statement)
MM_VARIANTS = {
    "m0": ({}, "the bench as it is"),
    "m1": ({"aib_tx_data": {"mm_off": TX_PREDRIVE}}, "TX predriver mismatch off"),
    "m2": ({"aib_tx_data": {"mm_off": TX_OUTPUT}}, "TX output pair mismatch off"),
    "m3": ({"aib_rx_data": {"mm_off": RX_DATA}, "aib_rx_inv": {"mm_off": RX_INV}}, "receivers' mismatch off"),
    "m4": ({"aib_pad_esd": {"mm_off": ESD}}, "ESD cells' mismatch off"),
    "m5": ({"aib_tx_data": {"mm_off": TX_PREDRIVE + TX_OUTPUT}}, "all TX mismatch off"),
}
# resize candidates the nominal screen (sim/mc/t16-diag/README.md) left standing: the NAND
# pull-up that turns the output PMOS off, at the two sizes that bracket the SS re-centring
CAND_VARIANTS = {
    "c1": ({"aib_tx_data": {"resize": NAND_PULLUP["1.5x"]}}, "TX NAND pull-up XMnd1p/XMnd2p 4u/2 -> 6u/3"),
    "c2": ({"aib_tx_data": {"resize": NAND_PULLUP["2x"]}}, "TX NAND pull-up XMnd1p/XMnd2p 4u/2 -> 8u/4"),
}
SCREEN_VARIANTS = {**MM_VARIANTS, **CAND_VARIANTS}
MM_VARIANT_NAMES = tuple(MM_VARIANTS)


def lane_bodies(variants: dict) -> tuple:
    """(variant -> lane text, the bench copies of the cells every variant needs)."""
    texts, cells = {}, []
    for v, (by_cell, _) in variants.items():
        t = LANE_TEXT
        for cell, spec in by_cell.items():
            n = t.count(f" {cell}\n")          # once per lane that instantiates the cell
            if not n:
                raise SystemExit(f"{v}/{cell}: no lane in {WHAT} instantiates the cell")
            t = _swap(t, f" {cell}\n", f" {cell}_{v}\n", n, f"{v}/{cell}")
            cells.append(cell_copy(cell, v, spec.get("mm_off", ()), spec.get("resize")))
        texts[v] = t
    return texts, "\n".join(cells)


def deck(name: str, header: str, lane_texts: dict, cells: str) -> str:
    """The tb_t16.cir bench (its includes, param line and stimuli copied verbatim) with one
    lane triple, one set of rail sources and one set of stimuli per variant."""
    body = [l for l in (MC / "tb_t16.cir").read_text().splitlines()
            if l.strip() and not l.startswith("*")]
    head = [l.replace("../../spec/", "../../../spec/").replace("../../design/", "../../../design/")
            .replace("../harness/", "../../harness/")
            for l in body if l.startswith(".include") and not l.endswith("edge_lane.inc")]
    param = next(l for l in body if l.startswith(".param"))
    stim = [l for l in body if l.startswith(("Vpa ", "Vpc ", "Vpcb "))]
    supplies, lanes, inst, probes = [], [], [], []
    for v in lane_texts:
        supplies += [f"Vdd_{s.removeprefix("vdd_")}_{v} {s}_{v} 0 DC 1.2" for s in SUPPLIES]
        lanes += [f"Bda_{v} da_{v} 0 V = v(pa)*v(vdd_atx_{v})",
                  f"Bdcp_{v} dcp_{v} 0 V = v(pc)*v(vdd_ctx_{v})",
                  f"Bdcn_{v} dcn_{v} 0 V = v(pcb)*v(vdd_ctx_{v})"]
        inst += [f"Xa_{v} da_{v} douta_{v} rxa_{v} vdd_atx_{v} vdd_arx_{v} lane_{v}",
                 f"Xcp_{v} dcp_{v} doutcp_{v} rxc_{v} vdd_ctx_{v} vdd_crx_{v} lane_clk_{v}",
                 f"Xcn_{v} dcn_{v} doutcn_{v} rxcb_{v} vdd_ctx_{v} vdd_crx_{v} lane_clk_{v}"]
        probes += [f"Bdsa_{v} dsa_{v} 0 V = v(rxa_{v}) - 0.5*v(vdd_arx_{v})",
                   f"Bcs_{v} csig_{v} 0 V = v(rxc_{v}) - v(rxcb_{v})"]
    subckts = "\n\n".join(rename(t, v) for v, t in lane_texts.items())
    return "\n".join([f"* {name} -- {header}", *head, param, "", subckts, "",
                      *filter(None, cells.splitlines()), "",
                      *supplies, *stim, "", *lanes, "", *inst, "", *probes]) + "\n"


# The base variant's stage crossings: (measurement, node, edge). Data lane a rises, clock
# lane c rises and clock lane cn falls; GP and GN swing against their pad.
STAGE_CARDS = []
for _tag in ("a", "c", "cn"):
    _e = "FALL" if _tag == "cn" else "RISE"
    _rx = "dsa_v0" if _tag == "a" else f"ds{_tag}"
    _n = "" if _tag == "a" else _tag
    STAGE_CARDS += [(f"t_din{_n}", f"ndin{_n}", "RISE"), (f"t_gp{_n}", f"gp{_n}", "FALL" if _e == "RISE" else "RISE"),
                    (f"t_gn{_n}", f"gn{_n}", "FALL" if _e == "RISE" else "RISE"),
                    (f"t_dp{_n}", f"dp{_n}", _e), (f"t_txp{_n}", f"tp{_n}", _e), (f"t_rxp{_n}", _rx, _e)]
STAGE_CARDS += [("t_cs", "csig_v0", "RISE")]

STAGE_PROBES = [
    "Bndin  ndin  0 V = v(da_v0) - 0.5*v(vdd_atx_v0)",
    "Bndinc ndinc 0 V = v(dcp_v0) - 0.5*v(vdd_ctx_v0)",
    "Bndincn ndincn 0 V = v(dcn_v0) - 0.5*v(vdd_ctx_v0)",
    "Btpa  tpa  0 V = v(xa_v0.txp) - 0.5*v(vdd_atx_v0)",
    "Btpc  tpc  0 V = v(xcp_v0.txp) - 0.5*v(vdd_ctx_v0)",
    "Btpcn tpcn 0 V = v(xcn_v0.txp) - 0.5*v(vdd_ctx_v0)",
    "Bgpa  gpa  0 V = v(xa_v0.xtx.gp) - 0.5*v(vdd_atx_v0)",
    "Bgna  gna  0 V = v(xa_v0.xtx.gn) - 0.5*v(vdd_atx_v0)",
    "Bgpc  gpc  0 V = v(xcp_v0.xtx.gp) - 0.5*v(vdd_ctx_v0)",
    "Bgnc  gnc  0 V = v(xcp_v0.xtx.gn) - 0.5*v(vdd_ctx_v0)",
    "Bgpcn gpcn 0 V = v(xcn_v0.xtx.gp) - 0.5*v(vdd_ctx_v0)",
    "Bgncn gncn 0 V = v(xcn_v0.xtx.gn) - 0.5*v(vdd_ctx_v0)",
    "Bdpa  dpa  0 V = v(xa_v0.xtx.dp) - 0.5*v(vdd_atx_v0)",
    "Bdna  dna  0 V = v(xa_v0.xtx.dn) - 0.5*v(vdd_atx_v0)",
    "Bdpc  dpc  0 V = v(xcp_v0.xtx.dp) - 0.5*v(vdd_ctx_v0)",
    "Bdnc  dnc  0 V = v(xcp_v0.xtx.dn) - 0.5*v(vdd_ctx_v0)",
    "Bdpcn dpcn 0 V = v(xcn_v0.xtx.dp) - 0.5*v(vdd_ctx_v0)",
    "Bdncn dncn 0 V = v(xcn_v0.xtx.dn) - 0.5*v(vdd_ctx_v0)",
    "Bdsc  dsc  0 V = v(rxc_v0) - 0.5*v(vdd_crx_v0)",
    "Bdscn dscn 0 V = v(rxcb_v0) - 0.5*v(vdd_crx_v0)",
]


def dly(v: str) -> dict:
    return {"name": f"dly_{v}", "unit": "s",
            "spice": f".meas tran dly_{v} TRIG v(dsa_{v}) VAL=0 RISE=1 TARG v(csig_{v}) VAL=0 RISE=1"}


def skew(v: str) -> dict:
    return {"name": f"skew_{v}", "expr": f"(edge.dly_{v}-0.5e-9)*1e12", "unit": "ps"}


def envelope(netlist: str, measurements: list, top: list, supplies: list, *, only, supply_v,
             temperature_c, mc=None, batch=None) -> dict:
    return {
        "engine": "ngspice", "netlist": netlist,
        "models": {"pdk": "ihp-sg13g2", "lib": pvt_full.LIB_MOS},
        "corners": pvt_full.corners(supplies, style="explicit", mismatch=bool(mc), only=only,
                                    supply_v=supply_v, temperature_c=temperature_c),
        **({"monte_carlo": mc} if mc else {}),
        "analysis_steps": [{"name": "edge", "analysis": {"kind": "tran", "args": "2p 5n 0 5p"}, "alter": {},
                            "measurements": measurements}],
        "measurements": top,
        "options": {"stage_model_inputs": True, "fail_on_diagnostic": ["nonconvergence"],
                    "timeout_s": 60, "keep_artifacts": False, "osdi_preload": pvt_full.osdi_preload()},
        "backend": "batch", "batch": {"capacity_wait_s": 1800, **(batch or {})},
    }


STAGE_VARIANTS = tuple(lane_variants().items())


def outputs() -> dict:
    out = {}
    stages = deck("tb_t16_stages.cir",
                  "T-16 stage decomposition (issue #609; not a graded record): the bench's lane "
                  "triple, rails and stimuli replicated per variant, v0 the bench as it is. "
                  "Generated by t16-diag/gen_t16_diag.py; do not edit.", {v: t for v, (t, _) in STAGE_VARIANTS}, "")
    stages += "\n".join(STAGE_PROBES) + "\n"
    out[HERE / "tb_t16_stages.cir"] = stages
    meas = [dly(v) for v, _ in STAGE_VARIANTS]
    meas += [{"name": n, "unit": "s", "spice": f".meas tran {n} WHEN v({node})=0 {edge}=1"}
             for n, node, edge in STAGE_CARDS]
    out[HERE / "request_t16_stages.json"] = json.dumps(envelope(
        "tb_t16_stages.cir", meas, [skew(v) for v, _ in STAGE_VARIANTS],
        [f"{s}_{v}" for v, _ in STAGE_VARIANTS for s in SUPPLIES], only=None, supply_v=None,
        temperature_c=None), indent=2) + "\n"

    texts, cells = lane_bodies(NOMSCREEN_VARIANTS)
    out[HERE / "tb_t16_nomscreen.cir"] = deck(
        "tb_t16_nomscreen.cir",
        "T-16 nominal resize screen (issue #609; not a graded record): the bench's lane triple "
        "replicated per candidate of gen_t16_diag.py RESIZE_CANDS, in that order: "
        + ", ".join(f"{v}={s}" for v, (_, s) in NOMSCREEN_VARIANTS.items())
        + ". Generated by t16-diag/gen_t16_diag.py; do not edit.", texts, cells)
    out[HERE / "request_t16_nomscreen.json"] = json.dumps(envelope(
        "tb_t16_nomscreen.cir", [dly(v) for v in NOMSCREEN_VARIANTS], [skew(v) for v in NOMSCREEN_VARIANTS],
        [f"{s}_{v}" for v in NOMSCREEN_VARIANTS for s in SUPPLIES], only=SCREEN_PROCESS,
        supply_v=SCREEN_SUPPLY_V, temperature_c=[-40, *SCREEN_TEMPERATURE_C]), indent=2) + "\n"

    texts, cells = lane_bodies(MM_VARIANTS)
    attrib = deck("tb_t16_mmattrib.cir",
                  "T-16 sigma attribution (issue #609; not a graded record): the bench's lane "
                  "triple replicated per variant, each with per-instance mismatch off in one device "
                  "group of a bench copy of the cell. Generated by t16-diag/gen_t16_diag.py; do not edit.",
                  texts, cells)
    out[HERE / "tb_t16_mmattrib.cir"] = attrib
    out[HERE / "request_t16_mmattrib.json"] = json.dumps(envelope(
        "tb_t16_mmattrib.cir", [dly(v) for v in MM_VARIANT_NAMES], [skew(v) for v in MM_VARIANT_NAMES],
        [f"{s}_{v}" for v in MM_VARIANT_NAMES for s in SUPPLIES], only=MM_PROCESS, supply_v=MM_SUPPLY_V,
        temperature_c=MM_TEMPERATURE_C, mc={"n": 200, "seed": DIAG_SEED, "vary": "mismatch"},
        batch={"job_timeout_s": 3300, "max_units_per_job": 100, "max_concurrent_jobs": 4}), indent=2) + "\n"

    names = tuple(SCREEN_VARIANTS)
    texts, cells = lane_bodies(SCREEN_VARIANTS)
    screen = deck("tb_t16_screen.cir",
                  "T-16 Monte Carlo screen (issue #609; not a graded record): the attribution variants "
                  "m0..m5 and the resize candidates c1..c2 side by side under one Monte Carlo, at the "
                  "corners that bind on either side. Generated by t16-diag/gen_t16_diag.py; do not edit.",
                  texts, cells)
    out[HERE / "tb_t16_screen.cir"] = screen
    out[HERE / "request_t16_screen.json"] = json.dumps(envelope(
        "tb_t16_screen.cir", [dly(v) for v in names], [skew(v) for v in names],
        [f"{s}_{v}" for v in names for s in SUPPLIES], only=SCREEN_PROCESS, supply_v=SCREEN_SUPPLY_V,
        temperature_c=SCREEN_TEMPERATURE_C, mc={"n": 200, "seed": DIAG_SEED, "vary": "mismatch"},
        batch={"job_timeout_s": 3300, "max_units_per_job": 100, "max_concurrent_jobs": 6}), indent=2) + "\n"
    return out


def main() -> int:
    return gen_common.write_or_check(outputs(), description=__doc__.splitlines()[0])


if __name__ == "__main__":
    sys.exit(main())
