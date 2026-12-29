#!/usr/bin/env python3
"""Generate the T1 item 6 Monte Carlo `klt sim` requests (nominal + negative control).

Stdlib only. `python3 -I sim/mc/gen_mc.py [--check]` writes (or checks) one
`request_<row>.json` and `request_<row>_ctl.json` per campaign in sim/mc/, plus the
T-10 control bench `tb_t10_ctl.cir` (see `tb_t10_ctl`), the T-13 / T-14 control benches
`tb_t1{3,4}_ctl.cir` (see `tx_ctl`), the T-15 / T-16 control benches
`tb_t1{5,6}_ctl.cir` (see `lane_ctl`) and the T-15 / T-16 negative-control sizing sweep
(`tb_t1{5,6}_ctl_sizing.cir`, `request_t1{5,6}_ctl_sizing.json`; see `sizing_deck`). The
45-corner PVT-FULL grid comes
from `sim/pvt_full.py` (the repo's one encoding of spec/target-spec.md), on the PDK's
`mos_<corner>_mismatch` sections so
per-instance mismatch is live.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE / "capture_window"))
sys.path.insert(0, str(HERE.parent))
import gen_t19  # noqa: E402  (T-19 bench constants and measurement cards)
import pvt_full  # noqa: E402  (the one PVT-FULL corner-bundle definition)
import gen_common  # noqa: E402  (write_or_check and the seeded-defect substitution)
LIBM = pvt_full.LIB_MOS


def corners(supplies=("vddio",), stat=False, *, res_mismatch=False) -> dict:
    """The PVT-FULL grid on the PDK's `mos_*_mismatch` sections (per-instance mismatch live).

    `stat` is the process-Monte-Carlo grid instead (#520): the one typical-mean bundle
    `mos_tt_stat` + `res_typ_stat` + `dio_tt_stat` over the 3 supplies x 3 temperatures.
    """
    return pvt_full.corners(supplies, style="explicit", mismatch=not stat, stat=stat,
                            res_mismatch=res_mismatch)


# row id -> (netlist, control netlist, analysis step list, MC n, seed)
ROWS = {}


def envelope(netlist: str, corners_block: dict, steps: list, top: list, mc,
             timeout_s: int = 10, batch: dict | None = None) -> dict:
    """One `klt sim` request: the batch-fleet envelope every campaign shares.

    `mc` is the `monte_carlo` block, or None for a request with no Monte Carlo (the
    single-corner sizing sweep), which then carries no `monte_carlo` key at all. `batch`
    adds a row's own shard plan to the `batch` block; the capacity wait is every
    campaign's.
    """
    return {
        "engine": "ngspice",
        "netlist": netlist,
        "models": {"pdk": "ihp-sg13g2", "lib": LIBM},
        "corners": corners_block,
        **({"monte_carlo": mc} if mc else {}),
        "analysis_steps": steps,
        "measurements": top,
        "options": {"stage_model_inputs": True, "fail_on_diagnostic": ["nonconvergence"],
                    "timeout_s": timeout_s, "keep_artifacts": False,
                    "osdi_preload": pvt_full.osdi_preload()},
        "backend": "batch",
        "batch": {"capacity_wait_s": 1800, **(batch or {})},
    }


def request(row: str, ctl: bool, *, res_mismatch=False) -> dict:
    spec = ROWS[row]
    steps = spec.get("ctl_steps") if ctl else None
    if steps is None:
        steps = spec["steps"]
    mc = {"n": spec["n_ctl" if ctl else "n"], "seed": spec["seed_ctl" if ctl else "seed"],
          "vary": spec.get("vary", "mismatch")}
    if "window" in spec:
        # The per-corner k-sigma window, graded natively by `klt sim` at every corner
        # (`by_corner[].sigma_window`, `failing_corners`): the declaration DR-0035
        # section 4 found missing from the 2026-12-05 reports (#518).
        mc.update(k_sigma=spec["window"], window_scope="per_corner")
    return envelope(
        spec["ctl_netlist"] if ctl else spec["netlist"],
        corners(spec.get("supplies", ("vddio",)), spec.get("stat", False), res_mismatch=res_mismatch),
        steps, spec["top"], mc, spec.get("timeout_s", 10), spec.get("batch"))


ROWS["t10"] = {
    "netlist": "tb_t10.cir", "ctl_netlist": "tb_t10_ctl.cir", "n": 120, "n_ctl": 20, "seed": 4410, "seed_ctl": 4411,
    "steps": [{"name": "rx_up", "analysis": {"kind": "dc", "args": "Vfr 0.3 0.7 0.0005"}, "alter": {},
               "measurements": [
                   {"name": "vth_frac", "spice": ".meas dc vth_frac WHEN v(dnorm)=0.5 RISE=1", "unit": "frac"},
                   {"name": "vddio_v", "expr": "v(vddio)[0]", "unit": "V"},
                   {"name": "ivdd_a", "spice": ".meas dc ivdd_a FIND i(vddio) AT=0.5", "unit": "A"}]}],
    # The degraded cell (input-pair NMOS 4x narrower) crosses at fr 0.66-0.75 over the grid
    # (#386 study, records/20261121T091822Z-mc), outside the committed 0.3-0.7 window, so the
    # control widens its sweep; the nominal bench keeps the committed window. One stated
    # deviation, carried by the study and now by this row.
    "ctl_steps": [{"name": "rx_up", "analysis": {"kind": "dc", "args": "Vfr 0.15 0.95 0.0005"}, "alter": {},
                   "measurements": [
                       {"name": "vth_frac", "spice": ".meas dc vth_frac WHEN v(dnorm)=0.5 RISE=1", "unit": "frac"},
                       {"name": "vddio_v", "expr": "v(vddio)[0]", "unit": "V"}]}],
    "top": [{"name": "t10_offset_mv", "expr": "(rx_up.vth_frac-0.5)*rx_up.vddio_v*1000", "unit": "mV",
             "limits": {"min": -60, "max": 60, "target_sigma": 3}}],
    # At most this many shard jobs in flight at once (klt's batch.max_concurrent_jobs), the
    # pacing T-16 states: under a cap each shard's capacity wait starts with its own launch,
    # where every shard at once draws on one run-wide deadline.
    "batch": {"max_concurrent_jobs": 6},
}


# T-10 negative control bench. tb_t10.cir includes design/aib_rx_data.spice as drawn; the
# control inlines a copy of that cell instead and narrows its input-pair NMOS, which is the
# one seeded degradation the control exists to detect. Derived from the design cell rather
# than hand-copied (#202) so a resize of the receiver cannot leave the control on the old
# device sizes while still claiming to isolate the narrowing. Since the #398 adoption the
# design cell is the supply-referenced stage (the #386 study's rx__vref); its input-pair NMOS
# (Mnp, gate PAD) is the degraded device, the same defect the study's control seeded.
T10_CTL_HEADER = """\
* T-10 negative control: the receiver's input-pair NMOS is made 4x narrower
* (w=0.25u ng=1 instead of w=1u ng=2), a seeded design degradation that must move the
* threshold out of the +-60 mV bound. A bench copy, not design evidence; the
* design cell is NOT included here.
"""
T10_INCLUDE = ".include ../../design/aib_rx_data.spice"
T10_NMOS = "XMnp d1 PAD s1 VSS sg13_lv_nmos w={} l=0.5u ng={} m=1"


def tb_t10_ctl() -> str:
    """tb_t10.cir with the design cell inlined in place of its .include and the receiver's
    input-pair NMOS narrowed from w=1u ng=2 to w=0.25u ng=1. The other devices are
    copied verbatim, so they follow design/aib_rx_data.spice."""
    what = "tb_t10_ctl.cir"
    cell = "\n".join(line for line in (ROOT / "design" / "aib_rx_data.spice").read_text().splitlines()
                     if not line.startswith("*"))     # the design cell's own comments and PININFO
    cell = gen_common.seed(cell, T10_NMOS.format("1u", 2), T10_NMOS.format("0.25u", 1), what)
    lines = (HERE / "tb_t10.cir").read_text().splitlines()
    head = 0
    while head < len(lines) and lines[head].startswith("*"):
        head += 1                                     # the nominal header; the control has its own
    return T10_CTL_HEADER + gen_common.seed("\n".join(lines[head:]), T10_INCLUDE, cell, what) + "\n"


# T-15 and T-16 negative control benches. Each is the nominal bench with `edge_lane_deg.inc`
# in place of `edge_lane.inc` and one lane instance switched to `lane_deg`, the seeded
# degradation the control exists to detect. Derived from the nominal bench (#506) rather than
# kept as a second hand-edited copy, as through 2707563, which made one fixture edit in all
# four decks: a later edit that reached the nominal and missed the control would move the
# yield comparison by something other than the seeded defect, with nothing stale to say so.
# Everything else is copied verbatim, so the control follows the nominal bench.
LANE_CTL_INCLUDE = (".include edge_lane.inc", ".include edge_lane_deg.inc")
# row -> (the defect as the control's header names it, the lane instance switched to `lane_deg`)
LANE_CTL = {
    "t15": ("lane B receiver degraded", "Xb db doutb rxb vdd_btx vdd_brx"),
    "t16": ("data-lane receiver degraded", "Xa da douta rxa vdd_atx vdd_arx"),
}


def _seed_card(lines: list[str], old: str, new: str, what: str) -> list[str]:
    """`lines` with the single complete SPICE card `old` replaced by `new`, failing if it
    matches != 1 time so a commented-out card or an extended token/filename cannot satisfy
    the anchor."""
    n = lines.count(old)
    if n != 1:
        raise SystemExit(f"{what}: anchor {old!r} matched {n} times in its source, expected 1")
    return [new if line == old else line for line in lines]


def lane_ctl(row: str) -> str:
    """The nominal bench of `row` as its negative control: the header's first line renamed
    to the control and suffixed with the defect, `edge_lane_deg.inc` included in place of
    `edge_lane.inc`, and the one lane instance switched to `lane_deg`. The rest is copied
    verbatim, so the control follows the nominal bench."""
    spec = ROWS[row]
    what = spec["ctl_netlist"]
    defect, lane = LANE_CTL[row]
    lines = (HERE / spec["netlist"]).read_text().splitlines()
    prefix = f"* {spec['netlist']} -- "
    if not lines or not lines[0].startswith(prefix):
        raise SystemExit(f"{what}: anchor {prefix!r} matched 0 times at start of first line, expected 1")
    head = f"* {what} -- {lines[0].removeprefix(prefix)}; NEGATIVE CONTROL: {defect}"
    body = _seed_card(lines[1:], *LANE_CTL_INCLUDE, what)
    body = _seed_card(body, f"{lane} lane", f"{lane} lane_deg", what)
    return "\n".join([head, *body]) + "\n"


EDGE_SUPPLIES = ("vdd_atx", "vdd_arx", "vdd_btx", "vdd_brx", "vdd_ctx", "vdd_crx")


def edge_step(meas_card: str, name: str) -> list:
    return [{"name": "edge", "analysis": {"kind": "tran", "args": "2p 5n 0 5p"}, "alter": {},
             "measurements": [{"name": name, "spice": meas_card, "unit": "s"}]}]


# Single-edge RX-input skew benches (#137). The skew is the signed difference of two lane
# crossings of the RX input at mid-rail (data lane A rising vs complement lane B falling for
# T-15; data A rising vs the center-aligned clock csig=rxc-rxcb rising for T-16). Limits are the
# row's bound with target_sigma 7 each side (sim/mc/README.md, "Assumptions for ratification").
#
# Per-corner draw counts (#518, DR-0035 section 4). `window` declares the 7-sigma window to
# `klt sim` at every corner; n is chosen so the one-sided 95 % chi-square upper bound on each
# corner's sigma moves the 7-sigma edge by less than the margin the row grades (from the
# 2026-12-05 draws, `sim/mc/README.md` "The negative controls on the promoted pad"):
# T-16's binding margin is -3.37 ps and needs 1.14 ps at n = 1000, the sibling precedent's
# count (gf180-gate-driver DR-0025); T-15's is +19.83 ps and needs 2.97 ps at n = 200. The
# seeds are the recorded ones, so each corner's first 20 (T-15) or 40 (T-16) draws are the
# 2026-12-05 record's draws. `batch` is the shard plan that keeps a campaign to a handful of
# fleet launches: a stated whole-job bound in place of the serial one (klt 0.10
# `batch.job_timeout_s`), which at `timeout_s` 10 would cap a job near 348 units, a cap
# that splits the units, and at most that many shard jobs in flight so each launch waits
# for fleet capacity on its own budget.
ROWS["t15"] = {
    "netlist": "tb_t15.cir", "ctl_netlist": "tb_t15_ctl.cir", "n": 200, "n_ctl": 20, "seed": 4415, "seed_ctl": 4416,
    "supplies": EDGE_SUPPLIES, "window": 7,
    "batch": {"job_timeout_s": 3300, "max_units_per_job": 9000},
    "steps": edge_step(".meas tran skew TRIG v(dsa) VAL=0 RISE=1 TARG v(dsb) VAL=0 FALL=1", "skew"),
    "top": [{"name": "t15_skew_ps", "expr": "edge.skew*1e12", "unit": "ps",
             "limits": {"min": -60, "max": 60, "target_sigma": 7}}],
}
ROWS["t16"] = {
    "netlist": "tb_t16.cir", "ctl_netlist": "tb_t16_ctl.cir", "n": 1000, "n_ctl": 20, "seed": 4420, "seed_ctl": 4421,
    "supplies": EDGE_SUPPLIES, "window": 7,
    "batch": {"job_timeout_s": 3300, "max_units_per_job": 7500, "max_concurrent_jobs": 3},
    "steps": edge_step(".meas tran dly TRIG v(dsa) VAL=0 RISE=1 TARG v(csig) VAL=0 RISE=1", "dly"),
    "top": [{"name": "t16_dev_from_half_ui_ps", "expr": "(edge.dly-0.5e-9)*1e12", "unit": "ps",
             "limits": {"min": -30, "max": 30, "target_sigma": 7}}],
}


# Single-edge TX-output skew benches (#136). Same measurement as T-15/T-16 but at the TX pad node
# (near-side output: driver + pad ESD, no channel, no receiver). T-13: lane A rises vs complement lane
# B falls; T-14: data A rises vs the center-aligned clock pair (padc - padcb) rises 500 ps later.
# Limits are the row's bound (0.04 / 0.02 UI at 1 Gb/s = 40 / 20 ps) with target_sigma 7 each side.
ROWS["t13"] = {
    "netlist": "tb_t13.cir", "ctl_netlist": "tb_t13_ctl.cir", "n": 20, "n_ctl": 20, "seed": 4413, "seed_ctl": 4414,
    "supplies": ("vdd_atx", "vdd_btx"),
    "steps": edge_step(".meas tran skew TRIG v(dsa) VAL=0 RISE=1 TARG v(dsb) VAL=0 FALL=1", "skew"),
    "top": [{"name": "t13_skew_ps", "expr": "edge.skew*1e12", "unit": "ps",
             "limits": {"min": -40, "max": 40, "target_sigma": 7}}],
}
ROWS["t14"] = {
    "netlist": "tb_t14.cir", "ctl_netlist": "tb_t14_ctl.cir", "n": 20, "n_ctl": 20, "seed": 4418, "seed_ctl": 4419,
    "supplies": ("vdd_atx", "vdd_ctx"),
    "steps": edge_step(".meas tran dly TRIG v(dsa) VAL=0 RISE=1 TARG v(csig) VAL=0 RISE=1", "dly"),
    "top": [{"name": "t14_dev_from_half_ui_ps", "expr": "(edge.dly-0.5e-9)*1e12", "unit": "ps",
             "limits": {"min": -20, "max": 20, "target_sigma": 7}}],
}

TX_CTL = {
    "t13": (
        "* tb_t13_ctl.cir -- T-13 data-to-data skew at the TX output; NEGATIVE CONTROL: lane B pad loaded with an extra 2 pF (not design evidence)",
        "padb",
    ),
    "t14": (
        "* tb_t14_ctl.cir -- T-14 data-to-clock skew at the TX output; NEGATIVE CONTROL: data lane pad loaded with an extra 2 pF (not design evidence)",
        "pada",
    ),
}


def tx_ctl(row: str) -> str:
    """The nominal bench of `row` as its negative control: the header's first line replaced
    with the control header and a 2 pF capacitor appended on the degraded TX pad node. The
    body is copied verbatim, so the control follows the nominal bench."""
    spec = ROWS[row]
    what = spec["ctl_netlist"]
    header, pad = TX_CTL[row]
    lines = (HERE / spec["netlist"]).read_text().splitlines()
    prefix = f"* {spec['netlist']} -- "
    if not lines or not lines[0].startswith(prefix):
        raise SystemExit(f"{what}: anchor {prefix!r} matched 0 times at start of first line, expected 1")
    body = lines[1:]
    pad_esd_matches = sum(
        1
        for line in body
        if not line.lstrip().startswith("*")
        and (tok := line.split())
        and tok[0][0] in "Xx"
        and tok[-1] == "aib_pad_esd"
        and len(tok) > 2
        and tok[1] == pad
    )
    if pad_esd_matches != 1:
        raise SystemExit(f"{what}: aib_pad_esd pad anchor {pad!r} matched {pad_esd_matches} times in its source, expected 1")
    if any(not line.lstrip().startswith("*") and (tok := line.split()) and tok[0].lower() == "cdeg" for line in body):
        raise SystemExit(f"{what}: source {spec['netlist']} already defines Cdeg")
    if any(not line.lstrip().startswith("*") and (tok := line.split()) and tok[0].lower() == ".end" for line in body):
        raise SystemExit(f"{what}: source {spec['netlist']} contains .end; cannot append Cdeg")
    return "\n".join([header, *body, f"Cdeg {pad} 0 2p"]) + "\n"

# --- T-15 process Monte Carlo and four-lane edge coverage (#520) -----------------------------
# Two more requests close the item 6 coverage gaps #495 left open, both on the nominal channel
# (CH-3MM-RC) and the DR-0035 pad, neither with a negative control of its own (the DR-0035 control
# stays the detection evidence for the bench they reuse).
#   t15_proc  tb_t15.cir unchanged, process-statistical sections (`mos_tt_stat`, `res_typ_stat`,
#             `dio_tt_stat`; the PDK's one process-Monte-Carlo set, typical mean) with
#             `vary: "process"`, over the 9 PVT-FULL supply x temperature points. Global
#             parameters only: every lane in a draw sees the same process point, mismatch is
#             off (the _stat sections carry no per-instance subcircuits; #495 has it).
#   t15_arr   tb_t15_arr.cir (`t15_arr_deck`): two rising and two falling lanes, so one draw
#             yields the rise/rise, fall/fall and two rise/fall pair skews, on the 45-corner
#             mismatch grid of the #495 record.
EDGE_PAIRS = (("rf", "dsa", "RISE", "dsb", "FALL"),     # the #495 pair: falling B minus rising A
              ("rf2", "dsa2", "RISE", "dsb2", "FALL"),  # a second, independent rise/fall pair
              ("rr", "dsa", "RISE", "dsa2", "RISE"),    # rising minus rising
              ("ff", "dsb", "FALL", "dsb2", "FALL"))    # falling minus falling
ARR_CARDS = (
    "Vpa pa 0 dc 0 pwl(0 0 2n 0 2.1n 1 6n 1)",
    "Vpb pb 0 dc 1 pwl(0 1 2n 1 2.1n 0 6n 0)",
    "Bda da 0 V = v(pa)*v(vdd_atx)",
    "Bdb db 0 V = v(pb)*v(vdd_btx)",
    "Bda2 da2 0 V = v(pa)*v(vdd_atx)",
    "Bdb2 db2 0 V = v(pb)*v(vdd_btx)",
    "Xa da douta rxa vdd_atx vdd_arx lane",
    "Xb db doutb rxb vdd_btx vdd_brx lane",
    "Xa2 da2 douta2 rxa2 vdd_atx vdd_arx lane",
    "Xb2 db2 doutb2 rxb2 vdd_btx vdd_brx lane",
    "Bdsa dsa 0 V = v(rxa) - 0.5*v(vdd_arx)",
    "Bdsb dsb 0 V = v(rxb) - 0.5*v(vdd_brx)",
    "Bdsa2 dsa2 0 V = v(rxa2) - 0.5*v(vdd_arx)",
    "Bdsb2 dsb2 0 V = v(rxb2) - 0.5*v(vdd_brx)",
)


def t15_arr_deck() -> str:
    """tb_t15_arr.cir: the T-15 bench's cell, channel and supply cards (copied from tb_t15.cir
    up to its last supply source, so a change there reaches this bench) plus four lanes.
    Lanes A and A2 (rising) share the `atx`/`arx` rails and B and B2 (falling) the `btx`/`brx`
    rails; each lane has its own mismatch draw."""
    lines = (HERE / "tb_t15.cir").read_text().splitlines()
    last = [i for i, l in enumerate(lines) if l.startswith("Vdd_crx ")]
    if len(last) != 1 or lines[0].split(" -- ")[0] != "* tb_t15.cir":
        raise SystemExit("tb_t15_arr.cir: tb_t15.cir lost its Vdd_crx card or its header anchor")
    head = ("* tb_t15_arr.cir -- T-15 skew over four lanes: A and A2 rise, B and B2 fall at 2 ns "
            "(#520). Pairs: rf = B-A, rf2 = B2-A2, rr = A2-A, ff = B2-B. Generated by gen_mc.py; do not edit.")
    return "\n".join([head, *lines[1:last[0] + 1], *ARR_CARDS]) + "\n"


ROWS["t15_proc"] = {
    "netlist": "tb_t15.cir", "n": 100, "seed": 4430, "vary": "process", "stat": True,
    "supplies": EDGE_SUPPLIES, "steps": ROWS["t15"]["steps"], "top": ROWS["t15"]["top"],
}
ROWS["t15_arr"] = {
    "netlist": "tb_t15_arr.cir", "n": 20, "seed": 4431,
    "supplies": EDGE_SUPPLIES,
    "steps": [{"name": "edge", "analysis": {"kind": "tran", "args": "2p 5n 0 5p"}, "alter": {},
               "measurements": [{"name": n, "unit": "s",
                                 "spice": f".meas tran {n} TRIG v({a}) VAL=0 {ea}=1 TARG v({b}) VAL=0 {eb}=1"}
                                for n, a, ea, b, eb in EDGE_PAIRS]}],
    "top": [{"name": f"t15_{n}_ps", "expr": f"edge.{n}*1e12", "unit": "ps",
             "limits": {"min": -60, "max": 60, "target_sigma": 7}} for n, *_ in EDGE_PAIRS],
}


# --- T-15 / T-16 negative-control sizing sweep (#493, DR-0035) --------------------------
# The two skew controls seed one extra capacitor in `lane_deg` (edge_lane_deg.inc). Its node
# and size come from a sweep, not a guess: `tb_t1{5,6}_ctl_sizing.cir` is the control bench
# with that capacitor on two parameters, and the two sizing requests sweep them at one PVT
# corner (mos_tt, 1.20 V, 27 C, no Monte Carlo) through `corners.params`:
#   cdeg_rxi   extra capacitance at the receiver input node rxi, behind XResd -- the node the
#              2026-11-10 controls seeded (500 fF)
#   cpad_rxp   extra capacitance at the receiver pad node rxp, the node both benches measure
# (0, 0) is the healthy lane. The sweep decks are derived from the control decks, each
# change one anchored substitution (`gen_common.seed`), so an edit to `lane_deg` or to a
# control bench that is not carried here fails --check (the tb_t10_ctl pattern, #202): the
# sizing record stays a sweep of the bench the controls run. Which point the controls were
# sized at is sim/mc/README.md, "The negative controls on the promoted pad".
SIZING_ROWS = ("t15", "t16")
DEG_CAP = "Cdeg  rxp 0 1.5p"
SIZING_CAPS = ("Cxi   rxi 0 {cdeg_rxi}", "Cxp   rxp 0 {cpad_rxp}")
# (cdeg_rxi, cpad_rxp) in pF: the healthy lane, the old node at 1x to 16x its 2026-11 size,
# then the measured node.
SIZING_PF = ((0, 0), (0.5, 0), (1, 0), (2, 0), (4, 0), (8, 0),
             (0, 0.25), (0, 0.5), (0, 1), (0, 1.5), (0, 2), (0, 3), (0, 4))
SIZING_HEADER = """{subject}
* NEGATIVE-CONTROL SIZING SWEEP (not design evidence, not a graded record): {ctl} with the
* degraded lane's seeded capacitor (`{cap}` in edge_lane_deg.inc) on two parameters, swept by
* corners.params at one corner:
*   cdeg_rxi  extra capacitance at the receiver input node rxi, behind XResd (the node the
*             2026-11-10 control seeded, 500 fF)
*   cpad_rxp  extra capacitance at the receiver pad node rxp, the node the bench measures
* (cdeg_rxi, cpad_rxp) = (0, 0) is the healthy lane. Generated by gen_mc.py; do not edit."""


def sizing_deck(row: str, ctl_text: str) -> str:
    """`ctl_text` (the freshly generated `tb_<row>_ctl.cir`, never the file on disk, which a
    regeneration has not yet rewritten) with `lane_deg` inlined and its seeded capacitor on two
    parameters."""
    what = f"tb_{row}_ctl_sizing.cir"
    ctl = ROWS[row]["ctl_netlist"]
    lane = "\n".join(line for line in (HERE / "edge_lane_deg.inc").read_text().splitlines()
                     if not line.startswith("*"))           # the control lane's own header
    lane = gen_common.seed(lane, ".include edge_lane.inc\n", "", what)
    lane = gen_common.seed(lane, ".subckt lane_deg ", ".subckt lane_deg_sizing ", what)
    lane = gen_common.seed(lane, ".ends lane_deg", ".ends lane_deg_sizing", what)
    lane = gen_common.seed(lane, DEG_CAP, "\n".join(SIZING_CAPS), what)
    lines = ctl_text.splitlines()
    head = 0
    while head < len(lines) and lines[head].startswith("*"):
        head += 1                                     # the control header; the sweep has its own
    subject = lines[0].split("; NEGATIVE CONTROL")[0].replace(ctl, what, 1)
    deck = SIZING_HEADER.format(subject=subject, ctl=ctl, cap=DEG_CAP) + "\n" \
        + gen_common.seed("\n".join(lines[head:]), ".include edge_lane_deg.inc",
                          ".include edge_lane.inc\n.param cdeg_rxi=0 cpad_rxp=0", what)
    deck = gen_common.seed(deck, " lane_deg\n", " lane_deg_sizing\n", what)
    return deck + "\n" + lane + "\n"


def sizing_request(row: str) -> dict:
    """The control bench at one PVT corner, `corners.params` over the two seeded nodes."""
    spec = ROWS[row]
    block = pvt_full.corners(spec["supplies"], style="explicit", only=("tt",),
                             supply_v=[1.2], temperature_c=[27])
    block["params"] = {name: [v * 1e-12 if v else 0 for v in values]
                       for name, values in zip(("cdeg_rxi", "cpad_rxp"), zip(*SIZING_PF))}
    return envelope(f"tb_{row}_ctl_sizing.cir", block, spec["steps"], spec["top"], None)


# T-19 receiver capture window (#138): swept-offset single transient, see capture_window/gen_t19.py.
# One-sided aperture limit (a width; the row has no lower bound) with target_sigma 7, the one-sided
# reading of the 14 sigma peak-to-peak used for the other STAT rows (README, Assumptions).
ROWS["t19"] = {
    "dir": "capture_window",
    "netlist": "tb_t19.cir", "ctl_netlist": "tb_t19_ctl.cir", "n": 20, "n_ctl": 20, "seed": 4430, "seed_ctl": 4431,
    "supplies": ("vdd_rx",), "timeout_s": 60,
    # 900 draws at 58 per job is 16 shards: paced like T-10 (gen_common.FLEET_MAX_CONCURRENT_JOBS).
    "batch": {"max_concurrent_jobs": gen_common.FLEET_MAX_CONCURRENT_JOBS},
    "steps": [{"name": "cw", "analysis": {"kind": "tran", "args": f"5p {gen_t19.ns(gen_t19.T_END_PS)} 0 20p"},
               "alter": {},
               "measurements": [{"name": k, "spice": v, "unit": "s" if k in ("dr", "df") else "V"}
                                for k, v in gen_t19.steps().items()]}],
    "top": [{"name": "t19_aperture_ps", "expr": "(cw.ys-cw.xs)*1000+(cw.df-cw.dr)*1e12", "unit": "ps",
             "limits": {"max": 150, "target_sigma": 7}},
            {"name": "t19_setup_ps", "expr": f"-((cw.xs-{gen_t19.DELTA_PS / 2000})*1000+cw.dr*1e12)", "unit": "ps"},
            {"name": "t19_hold_ps", "expr": f"(cw.ys-{gen_t19.DELTA_PS / 2000})*1000+cw.df*1e12", "unit": "ps"}],
}


def outputs() -> dict:
    """path -> text for every file this script writes."""
    out = {}
    for row in ROWS:
        for ctl in (False, True):
            if ctl and "ctl_netlist" not in ROWS[row]:
                continue
            p = HERE / ROWS[row].get("dir", ".") / f"request_{row}{'_ctl' if ctl else ''}.json"
            out[p] = json.dumps(request(row, ctl), indent=2) + "\n"
    out[HERE / "tb_t10_ctl.cir"] = tb_t10_ctl()
    out[HERE / "tb_t15_arr.cir"] = t15_arr_deck()
    # Reuse the graded MOS-only campaigns, including seeds, limits and draw counts.
    for row in ("t15", "t16"):
        out[HERE / f"request_{row}_rmm.json"] = json.dumps(request(row, False, res_mismatch=True), indent=2) + "\n"
    for row in TX_CTL:
        out[HERE / ROWS[row]["ctl_netlist"]] = tx_ctl(row)
    for row in LANE_CTL:
        out[HERE / ROWS[row]["ctl_netlist"]] = lane_ctl(row)
    for row in SIZING_ROWS:
        out[HERE / f"tb_{row}_ctl_sizing.cir"] = sizing_deck(row, out[HERE / ROWS[row]["ctl_netlist"]])
        out[HERE / f"request_{row}_ctl_sizing.json"] = json.dumps(sizing_request(row), indent=2) + "\n"
    return out


def main() -> int:
    return gen_common.write_or_check(outputs(), description=__doc__.splitlines()[0])


if __name__ == "__main__":
    sys.exit(main())
