#!/usr/bin/env python3
"""Generate the T-14 diagnosis decks and their `klt sim` requests (issue #706).

Stdlib only. `python3 -I sim/mc/t14-diag/gen_t14_diag.py [--check]` writes (or checks)

  tb_t14_knobs.cir / request_t14_knobs.json    nominal devices, 45 PVT-FULL corners: the T-14
                                               bench with its subject replicated once per
                                               one-device-group resize, plus the base
                                               variant's stage crossings.
  tb_t14_mc.cir / request_t14_mc.json          MOS mismatch, 45 corners x 20 draws: the base
                                               bench, the mismatch-off attribution variants
                                               and the combined resizes chosen from the knob
                                               responses, under one Monte Carlo, with the
                                               T-13 edge pair read off the clock cells.
  tb_t14_t16screen.cir / request_t14_t16screen.json  MOS mismatch, the T-16 bench at 1.08 V x
                                               100 draws: the design and two candidates.

Not a graded record and not design evidence: the variant cells are bench copies with the
stated changes, derived from design/ and sim/mc/tb_t14.cir by anchored substitution, so a
design or bench edit that moves an anchor fails here instead of measuring a stale deck.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MC = HERE.parent          # sim/mc
SIM = MC.parent           # sim
ROOT = SIM.parent         # repo root
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(MC))
import gen_common  # noqa: E402
import gen_mc  # noqa: E402
import pvt_full  # noqa: E402
sys.path.insert(0, str(MC / "t16-diag"))
import gen_t16_diag  # noqa: E402  (lane replication for the T-16 side-effect screen)

DIAG_SEED = 4491   # not one of the recorded campaign seeds (4410..4431) or the T-16 screen's 4490

# device group -> (instances in aib_tx_data, total width in um, fingers) as designed
GROUPS = {
    "nandp": (("XMnd1p", "XMnd2p"), 4.0, 2),   # turns the output PMOS off
    "nandn": (("XMnd1n", "XMnd2n"), 4.0, 2),   # turns the output PMOS on
    "norp": (("XMnr1p", "XMnr2p"), 8.0, 4),    # turns the output NMOS on
    "norn": (("XMnr1n", "XMnr2n"), 2.0, 2),    # turns the output NMOS off
    "outp": (("XMp",), 54.0, 54),
    "outn": (("XMn",), 22.0, 22),
    "rsp": (("XRsp",), 10.0, None),
    "rsn": (("XRsn",), 10.0, None),
}
MOS_PREDRIVE = ("XMi1p", "XMi1n", "XMnd1p", "XMnd2p", "XMnd1n", "XMnd2n",
                "XMnr1p", "XMnr2p", "XMnr1n", "XMnr2n", "XMpu", "XMpd")
MOS_OUTPUT = ("XMp", "XMn")
ESD = ("XMn1", "XMclamp", "XMn2")

KNOB_SCALES = (0.67, 1.5)
KNOB_VARIANTS = {"v0": {}}
KNOB_VARIANTS.update({f"{g}{int(s * 100)}": {"scale": {g: s}} for g in GROUPS for s in KNOB_SCALES})

# Monte Carlo variants: name -> {"scale": {group: width scale}, "mm_off": {cell: instances}}.
# m0 is the design; m1..m3 switch mismatch off in one device group; c1..c4 are the combined
# resizes chosen from the knob responses (`summarize.py knobs`).
MC_VARIANTS = {
    "m0": {},
    "m1": {"mm_off": {"aib_tx_data": MOS_PREDRIVE}},
    "m2": {"mm_off": {"aib_tx_data": MOS_OUTPUT}},
    "m3": {"mm_off": {"aib_pad_esd": ESD}},
    "c1": {"scale": {"nandp": 0.67, "norp": 1.5}},
    "c2": {"scale": {"nandp": 0.67, "norp": 1.5, "norn": 0.8}},
    "c3": {"scale": {"nandp": 0.67, "norp": 1.5, "norn": 0.67, "outn": 0.67}},
    "c4": {"scale": {"nandp": 0.67, "norp": 1.5, "norn": 0.8, "outn": 0.67, "outp": 0.8}},
}


def cards(path: Path) -> list:
    return [l for l in path.read_text().splitlines() if l.strip() and not l.startswith("*")]


def width(total: float, fingers, scale: float) -> tuple:
    """A scaled (width string, finger count), the finger width kept near the designed one."""
    if fingers is None:
        return f"{total * scale:.3g}u", None
    ng = max(1, round(fingers * scale))
    return f"{total * scale:.3g}u", ng


def cell_copy(cell: str, v: str, mm_off: tuple = (), scale: dict | None = None) -> str:
    """design/<cell>.spice as `<cell>_<v>`, with `mm_ok=0` on the `mm_off` instances and the
    widths of the `scale` groups changed."""
    resize = {}
    for g, s in (scale or {}).items():
        names, total, fingers = GROUPS[g]
        resize.update({n: width(total, fingers, s) for n in names})
    out, hits, res = [], 0, 0
    for l in cards(ROOT / "design" / f"{cell}.spice"):
        tok = l.split()
        if tok[0] == ".subckt":
            l = f".subckt {cell}_{v} " + " ".join(tok[2:])
        else:
            if tok[0] in resize:
                w, ng = resize[tok[0]]
                l = " ".join(f"w={w}" if t.startswith("w=") else f"ng={ng}" if ng and t.startswith("ng=") else t
                             for t in l.split())
                res += 1
            if tok[0] in mm_off:
                l += " mm_ok=0"
                hits += 1
        out.append(l)
    if hits != len(mm_off) or res != len(resize):
        raise SystemExit(f"{cell}_{v}: anchors matched mm_ok {hits}/{len(mm_off)}, resize {res}/{len(resize)}")
    return "\n".join(out) + "\n"


def clk_copy(v: str) -> str:
    """aib_tx_clk's own subckt (not its embedded copy of aib_tx_data) on the variant's cell."""
    text = (ROOT / "design" / "aib_tx_clk.spice").read_text()
    body = text[text.index(".subckt aib_tx_clk "):]
    body = body[:body.index(".ends")] + f".ends\n"
    body = gen_common.seed(body, ".subckt aib_tx_clk ", f".subckt aib_tx_clk_{v} ", "aib_tx_clk")
    return gen_common.seed(body, " VSS aib_tx_data\n", f" VSS aib_tx_data_{v}\n", "aib_tx_clk", expected=2)


BENCH_INSTANCES = """Xa da vdd_atx vdd_atx 0 pada vdd_atx 0 aib_tx_data
Xesda pada padi_a vdd_atx 0 aib_pad_esd
Xc dcp dcn vdd_ctx vdd_ctx 0 padc padcb vdd_ctx 0 aib_tx_clk
Xesdc padc padi_c vdd_ctx 0 aib_pad_esd
Xesdcb padcb padi_cb vdd_ctx 0 aib_pad_esd
Bdsa dsa 0 V = v(pada) - 0.5*v(vdd_atx)
Bcs csig 0 V = v(padc) - v(padcb)
"""


def bench_parts() -> tuple:
    """(stimulus lines) of tb_t14.cir, whose instance block must be the one replicated here."""
    text = (MC / "tb_t14.cir").read_text()
    live = "\n".join(l for l in text.splitlines() if l.strip() and not l.startswith("*")) + "\n"
    if BENCH_INSTANCES not in live:
        raise SystemExit("tb_t14.cir: the subject instances differ from BENCH_INSTANCES")
    return tuple(l for l in live.splitlines() if l.startswith(("Vpa ", "Vpc ", "Vpcb ")))


def t13_probes(variants: dict) -> str:
    """The T-13 edge pair on the clock cells: `clk` rising and `clkb` falling together are
    tb_t13.cir's lane A rising and lane B falling (same cell, same pad load)."""
    return "".join(f"Bdsp_{v} dsp_{v} 0 V = v(padc_{v}) - 0.5*v(vdd_ctx_{v})\n"
                   f"Bdsn_{v} dsn_{v} 0 V = v(padcb_{v}) - 0.5*v(vdd_ctx_{v})\n" for v in variants)


def t13_meas(v: str) -> dict:
    return {"name": f"t13_{v}", "unit": "s",
            "spice": f".meas tran t13_{v} TRIG v(dsp_{v}) VAL=0 RISE=1 TARG v(dsn_{v}) VAL=0 FALL=1"}


def t16_screen() -> dict:
    """The T-16 bench (channel and receivers) with the design and two of the T-14 resizes,
    on gen_t16_diag.py's lane replication, at the 1.08 V supply."""
    names = ("m0", "c1", "c2")
    variants = {}
    for v in names:
        resize = {}
        for g, sc in MC_VARIANTS[v].get("scale", {}).items():
            instances, total, fingers = GROUPS[g]
            resize.update({n: width(total, fingers, sc) for n in instances})
        variants[v] = ({"aib_tx_data": {"resize": resize}} if resize else {}, v)
    texts, cells = gen_t16_diag.lane_bodies(variants)
    deck16 = gen_t16_diag.deck(
        "tb_t14_t16screen.cir", "T-16 side effect of the T-14 resize candidates (issue #706; not a graded "
        "record). Generated by t14-diag/gen_t14_diag.py; do not edit.", texts, cells)
    env = gen_t16_diag.envelope(
        "tb_t14_t16screen.cir", [gen_t16_diag.dly(v) for v in names], [gen_t16_diag.skew(v) for v in names],
        [f"{s}_{v}" for v in names for s in gen_mc.EDGE_SUPPLIES], only=None, supply_v=[1.08],
        temperature_c=None, mc={"n": 100, "seed": DIAG_SEED, "vary": "mismatch"},
        batch={"job_timeout_s": 3300, "max_units_per_job": 500, "max_concurrent_jobs": 3})
    env["options"]["timeout_s"] = 600
    return {HERE / "tb_t14_t16screen.cir": deck16,
            HERE / "request_t14_t16screen.json": json.dumps(env, indent=2) + "\n"}


def deck(name: str, header: str, variants: dict) -> str:
    stim = bench_parts()
    cells, body = [], []
    for v, spec in variants.items():
        off = spec.get("mm_off", {})
        cells.append(cell_copy("aib_tx_data", v, off.get("aib_tx_data", ()), spec.get("scale")))
        cells.append(cell_copy("aib_pad_esd", v, off.get("aib_pad_esd", ())))
        cells.append(clk_copy(v))
        a, c = f"vdd_atx_{v}", f"vdd_ctx_{v}"
        body += [f"Vdd_atx_{v} {a} 0 DC 1.2", f"Vdd_ctx_{v} {c} 0 DC 1.2",
                 f"Bda_{v} da_{v} 0 V = v(pa)*v({a})",
                 f"Bdcp_{v} dcp_{v} 0 V = v(pc)*v({c})",
                 f"Bdcn_{v} dcn_{v} 0 V = v(pcb)*v({c})",
                 f"Xa_{v} da_{v} {a} {a} 0 pada_{v} {a} 0 aib_tx_data_{v}",
                 f"Xesda_{v} pada_{v} padia_{v} {a} 0 aib_pad_esd_{v}",
                 f"Xc_{v} dcp_{v} dcn_{v} {c} {c} 0 padc_{v} padcb_{v} {c} 0 aib_tx_clk_{v}",
                 f"Xesdc_{v} padc_{v} padic_{v} {c} 0 aib_pad_esd_{v}",
                 f"Xesdcb_{v} padcb_{v} padicb_{v} {c} 0 aib_pad_esd_{v}",
                 f"Bdsa_{v} dsa_{v} 0 V = v(pada_{v}) - 0.5*v({a})",
                 f"Bcs_{v} csig_{v} 0 V = v(padc_{v}) - v(padcb_{v})"]
    return "\n".join([f"* {name} -- {header} Generated by gen_t14_diag.py; do not edit.",
                      *"".join(cells).splitlines(), "", *stim, "", *body]) + "\n"


# Stage crossings of the base variant: the data lane (rising pad) and the two clock lanes
# (clk rising pad, clkb falling pad). Each is the time of the node's half-rail crossing.
STAGE_LANES = {"d": ("xa_v0", "pada_v0", "vdd_atx_v0", "RISE"),
               "c": ("xc_v0.xclk", "padc_v0", "vdd_ctx_v0", "RISE"),
               "cb": ("xc_v0.xclkb", "padcb_v0", "vdd_ctx_v0", "FALL")}
STAGE_PROBES, STAGE_CARDS = [], []
for _k, (_x, _pad, _rail, _e) in STAGE_LANES.items():
    _inv = "FALL" if _e == "RISE" else "RISE"
    for _node, _src, _edge in (("gp", f"{_x}.gp", _inv), ("gn", f"{_x}.gn", _inv),
                               ("dp", f"{_x}.dp", _e), ("dn", f"{_x}.dn", _e), ("pad", _pad, _e)):
        STAGE_PROBES.append(f"Bs_{_node}_{_k} s_{_node}_{_k} 0 V = v({_src}) - 0.5*v({_rail})")
        STAGE_CARDS.append((f"t_{_node}_{_k}", f"s_{_node}_{_k}", _edge))


def meas(v: str) -> dict:
    return {"name": f"dly_{v}", "unit": "s",
            "spice": f".meas tran dly_{v} TRIG v(dsa_{v}) VAL=0 RISE=1 TARG v(csig_{v}) VAL=0 RISE=1"}


def request(netlist: str, variants: dict, *, mc=None, extra=(), batch=None) -> str:
    supplies = [f"{s}_{v}" for v in variants for s in ("vdd_atx", "vdd_ctx")]
    step = [{"name": "edge", "analysis": {"kind": "tran", "args": "2p 5n 0 5p"}, "alter": {},
             "measurements": [meas(v) for v in variants] + list(extra)}]
    top = [{"name": f"skew_{v}", "expr": f"(edge.dly_{v}-0.5e-9)*1e12", "unit": "ps"} for v in variants]
    env = gen_mc.envelope(netlist, pvt_full.corners(supplies, style="explicit", mismatch=bool(mc)),
                          step, top, mc, timeout_s=600, batch=batch)
    return json.dumps(env, indent=2) + "\n"


def outputs() -> dict:
    stage_meas = [{"name": n, "unit": "s", "spice": f".meas tran {n} WHEN v({node})=0 {edge}=1"}
                  for n, node, edge in STAGE_CARDS]
    out = {
        HERE / "tb_t14_knobs.cir": deck(
            "tb_t14_knobs.cir", "T-14 one-group resize responses (issue #706; not a graded record): "
            + ", ".join(KNOB_VARIANTS) + ".", KNOB_VARIANTS) + "\n".join(STAGE_PROBES) + "\n",
        HERE / "request_t14_knobs.json": request("tb_t14_knobs.cir", KNOB_VARIANTS, extra=stage_meas),
    }
    out[HERE / "tb_t14_mc.cir"] = deck(
        "tb_t14_mc.cir", "T-14 mismatch attribution and resize screen (issue #706; not a graded record).",
        MC_VARIANTS) + t13_probes(MC_VARIANTS)
    out[HERE / "request_t14_mc.json"] = request(
        "tb_t14_mc.cir", MC_VARIANTS, extra=[t13_meas(v) for v in MC_VARIANTS], mc={"n": 20, "seed": DIAG_SEED, "vary": "mismatch"},
        batch={"job_timeout_s": 3300, "max_units_per_job": 300, "max_concurrent_jobs": 3})
    out.update(t16_screen())
    return out


if __name__ == "__main__":
    sys.exit(gen_common.write_or_check(outputs(), description=__doc__.splitlines()[0]))
