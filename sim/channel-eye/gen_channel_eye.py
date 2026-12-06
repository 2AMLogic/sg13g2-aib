#!/usr/bin/env python3
"""Generate the channel-eye stimulus include and the `klt sim` requests.

Stdlib only. Usage (from anywhere):
  python3 -I sim/channel-eye/gen_channel_eye.py          # write the generated files
  python3 -I sim/channel-eye/gen_channel_eye.py --check  # exit 1 if they are stale

Generated: prbs7_stim.inc, request_ch_1g.json, request_ch_spread_1g.json,
request_tc_1g.json, request_t16_xdp2_screen.json, request_t16_xdp2_grid.json.

Timing: UI 1000 ps (1 Gb/s DDR, 500 MHz forwarded clock). The stimulus is the cyclic
PRBS-7 sequence (x^7 + x^6 + 1) with the last WARM bits prepended, so the waveform is
periodic from t = 0 and every measurement window of 127 UI sees each 7-bit pattern once.
Data bit i occupies [i UI, (i+1) UI) with a TR-long ramp starting at i UI; the clock
toggles at (i + 0.5) UI (center aligned), so the nominal data-to-clock offset is UI/2.
T-01 is the exception: it counts receiver output edges, which lag the launched ones, in
the shorter window `edge_lag_window()` derives from the pattern.
T-09 is the other: it bounds each excursion above / below the pin level separately, so the
longest one is counted on the uniform grid `analysis.linearize` resamples the plot onto.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import pvt_full  # noqa: E402  (the one PVT-FULL corner-bundle definition)
import gen_common  # noqa: E402  (write_or_check and the PWL stimulus builders)
UI_PS = 1000
TR_PS = 100
WARM = 14                 # warm-up bits (cyclic prefix), excluded from every window
PERIOD = 127
NBITS = WARM + PERIOD     # 141 UI total
END_PS = NBITS * UI_PS    # stimulus end time, held out to by every PWL card
T0_NS, T1_NS = WARM * UI_PS // 1000, NBITS * UI_PS // 1000
N_WIRES = 20              # data wires per forwarded clock (T-03)
EYE_STEP_PS = 50          # 0.05 UI phase step of the eye-window search
EYE_WIN_PS = 400          # 0.40 UI (T-18)
EYE_H_V = 0.09            # +-90 mV (T-18)
SUPPLIES = ["vdd_atx", "vdd_arx", "vdd_btx", "vdd_brx", "vdd_ctx", "vdd_crx"]
RX = {"a": "vdd_arx", "b": "vdd_brx", "c": "vdd_crx", "cb": "vdd_crx"}
PINS = {"a": "rxa", "b": "rxb", "c": "rxc", "cb": "rxcb"}
# T-12: the declared +-20 % channel R/C spread, as the zipped (kr, kc) axis of one request.
# `corners.params` is zipped by index, not crossed, so the four combinations are spelled out.
# R and C spread independently and which combination binds differs by row, so all four are
# run: the two diagonal corners alone cannot bound a row whose worst case is off-diagonal.
CH_SPREAD = [(0.8, 0.8), (0.8, 1.2), (1.2, 0.8), (1.2, 1.2)]
# The batch fleet refuses a submit whose per-job unit cap exceeds what its whole-job ceiling
# allows (`batch_max_units_per_job_invalid`). The rule is the fleet's own, quoted from that
# refusal: max_units_per_job = floor((max_job_seconds - 120) / options.timeout_s), i.e. a
# 120 s per-job overhead off a 3600 s ceiling. Neither constant is queryable from the client,
# so they are pinned here rather than rediscovered by a rejected submit each time (the
# ceiling is undocumented: 2AMLogic/klayout-tools#4675, still open). The ceiling itself
# assumes the units of a job run serially while the runner runs them concurrently, which is
# why a correct job shape has to be bought with a shorter timeout: #5544, also open.
FLEET_JOB_CEILING_S = 3600
FLEET_JOB_OVERHEAD_S = 120
SPREAD_TIMEOUT_S = 400                                  # ~18x the measured ~22 s per corner
SPREAD_UNITS_PER_JOB = (FLEET_JOB_CEILING_S - FLEET_JOB_OVERHEAD_S) // SPREAD_TIMEOUT_S
# T-01 (#494). The DOUT crossing of an edge launched at bit i lands at i UI + lag, and the
# lag (channel, then receiver) depends on corner and polarity: 0.26 ns for the fastest rise,
# 1.17 ns for the slowest fall over 24 probed corners (mos_ss and mos_ff, 1.08 and 1.32 V,
# -40/27/125 C, kr = kc 0.8 and 1.2). A count window bounded by bit edges reads 63, 64 or 65
# with the netlist unchanged once a crossing lands within a timestep of a boundary. The full
# period [T0, T1) does that at mos_ss / 1.08 V / 27 C, kr = kc = 0.8, where the fall lag is
# 1.00 ns: the fall launched at bit 13 crosses at 14.000 ns and the same phase again at
# 141.000 ns (#435's spread record read 65 on lane A). T-01 therefore counts in the window
# `edge_lag_window()` derives, whose boundaries no crossing can reach, against the edges the
# pattern launches inside it. The lag range is a property of the channel and the cells in ns:
# a UI_PS change moves the bit edges under it and the window follows.
T01_LAG_MIN_NS = 0.05
T01_LAG_MAX_NS = 1.5      # 0.33 ns above the slowest lag probed; the derived window holds to any lag under 2 UI
T01_MARGIN_NS = 0.025     # five solver steps of the tran card's 5 ps maximum, either side

# T-09 (#501). AIB 1.2 sec. 4.2 Table 18 bounds each excursion: at most TOD = 0.4 ns above
# VOA = 0.25 x VOS. The bench summed them instead (`.meas ... INTEG u(v(pin) - 1.25 v(rx))`
# over the window): two 0.25 ns excursions read 0.5 ns against the 0.4 ns limit, and the L2
# record 20261205T113137Z-tc failed at 0.96-1.92 ns with the longest excursion unknown.
# A sum is a linear functional of the waveform and a run length is not; ngspice vectors have
# no gather and no running extremum, so the run is counted on a uniform grid instead.
# `analysis.linearize` resamples the plot at the tran card's output step (TRAN_STEP_PS); the
# window-gated indicator is then one 0/1 sample per step, and sortorder() lists the zero
# samples in index order. Every run of ones lies between two consecutive zeros -- the samples
# outside the window are zeros too, so an excursion already open at a window edge is cut
# there -- and the longest run is the largest gap between consecutive zero indices, less one
# sample. One scalar per pin and polarity, in seconds, against the same limit as before.
# The other expressions keep the solver's own points: linearize makes the resampled copy the
# current plot, and its linear interpolation lowers an RX peak by about 1 % and moves the T-18
# windows (measured at mos_tt / 1.20 V / 27 C on the DR-0034 cell), so they read the original
# plot through its name, the way klt's own decks read `noise1.<vector>`.
T09_VOA = 0.25            # the peak limit, and the level (x the RX supply) the duration counts from
T09_TOD_S = 0.4e-9        # the duration limit, per excursion
T09_EDGE_TOL_S = 1e-15    # far below one sample: settles a sample that lands on a window edge
TRAN_STEP_PS = 2          # the tran card's output step, the grid linearize resamples onto
NATIVE_PLOT = "tran1"     # the solver's own points, once linearize has made its copy current


def native(vector):
    """`vector` as read from the solver's own plot rather than the linearized copy."""
    return f"{NATIVE_PLOT}.{vector}"


def t09_longest_expr(pin, rx, over):
    """Seconds the pin spends in its longest excursion beyond the T-09 level inside the window.

    Read on the linearized current plot, where `time` is uniform at TRAN_STEP_PS. With n
    samples and the gated indicator ind, `key = ind*(1 + t_end) + time` sorts every zero
    below every one and keeps both blocks in index order, so the first z entries of
    `sortorder(key)` are the indices of the zeros in order (z = n minus the number of
    ones). The run between two consecutive zeros is their index gap less one.
    """
    s = f"(v({pin})-{1 + T09_VOA:g}*v({rx}))" if over else f"(-{T09_VOA:g}*v({rx})-v({pin}))"
    ind = (f"({s} gt 0)*(time ge {T0_NS}e-9-{T09_EDGE_TOL_S:g})*(time lt {T1_NS}e-9-{T09_EDGE_TOL_S:g})")
    n = "length(time)"
    key = f"({ind}*(1+time[{n}-1])+time)"
    zeros = f"floor({n}-{n}*mean({ind})+0.5)"
    so = f"sortorder({key})"
    return f"(vecmax({so}[1,{zeros}-1]-{so}[0,{zeros}-2])-1)*{TRAN_STEP_PS}e-12"


def prbs7():
    s, out, seen = 0x7F, [], set()
    for _ in range(PERIOD):
        seen.add(s)
        out.append(s & 1)
        s = (s >> 1) | (((s ^ (s >> 1)) & 1) << 6)  # taps 7,6 (Fibonacci)
    assert len(seen) == PERIOD and s == 0x7F, "not a maximal-length sequence"
    return out


def stream():
    p = prbs7()
    return [p[(i - WARM) % PERIOD] for i in range(NBITS)]


def transitions(bits):
    """[(i, 'rise'|'fall', run_len_before)] for i >= 1."""
    out, run = [], 1
    for i in range(1, len(bits)):
        if bits[i] != bits[i - 1]:
            out.append((i, "rise" if bits[i] else "fall", run))
            run = 1
        else:
            run += 1
    return out


def edge_lag_window(bits=None):
    """(start ns, end ns, count): where T-01 counts DOUT edges, and how many the pattern launches there.

    The window is the widest inside [T0, T1] whose boundaries are bit edges no crossing can
    reach: an edge launched at e crosses in [e + T01_LAG_MIN_NS, e + T01_LAG_MAX_NS], and a
    boundary must sit T01_MARGIN_NS clear of that whole interval for every edge, so that each
    edge is counted or missed the same way whatever the corner. Lane B launches the
    complement edge for edge, so one window and one count serve both lanes.
    """
    bits = stream() if bits is None else bits
    edges = [i * UI_PS / 1000 for i in range(1, len(bits)) if bits[i] != bits[i - 1]]
    safe = lambda k: all(e + T01_LAG_MAX_NS <= k - T01_MARGIN_NS or e + T01_LAG_MIN_NS >= k + T01_MARGIN_NS
                         for e in edges)
    clear = [k for k in (b * UI_PS / 1000 for b in range(WARM, NBITS + 1)) if safe(k)]
    if len(clear) < 2:
        raise ValueError("T-01: fewer than two bit edges are clear of every crossing; "
                         "lower T01_LAG_MAX_NS or lengthen the pattern's runs")
    start, end = clear[0], clear[-1]
    return start, end, sum(1 for e in edges if start <= e < end)


def stim_include():
    b = stream()
    data = [(0, b[0])] + [(i * UI_PS, b[i]) for i in range(1, NBITS) if b[i] != b[i - 1]]
    comp = [(t, 1 - v) for t, v in data]
    clk = [(0, 0)] + [(j * UI_PS + UI_PS // 2, 1 if j % 2 == 0 else 0) for j in range(NBITS)]
    clkb = [(t, 1 - v) for t, v in clk]
    lines = [
        "* prbs7_stim.inc -- GENERATED by gen_channel_eye.py; do not edit.",
        f"* PRBS-7 (x^7+x^6+1), cyclic, {WARM} warm-up bits + {PERIOD}; UI {UI_PS} ps, ramp {TR_PS} ps.",
        "* Normalised 0..1 levels; tb_body.inc scales them by the TX supply.",
    ]
    for name, node, pts in (("pa", "pa", data), ("pb", "pb", comp), ("pc", "pc", clk), ("pcb", "pcb", clkb)):
        # pts[0] carries the level at t = 0 (its time is always 0); the rest are edge starts.
        ramp = gen_common.level_pwl(pts[1:], TR_PS, END_PS, init=pts[0][1])
        lines.append(f"V{name} {node} 0 dc 0 pwl({gen_common.pwl(ramp)})")
    return "\n".join(lines) + "\n"


def skew_pairs():
    """Measurement edge selections: (name, card) for T-15; edge dicts for T-16.

    A T-16 dict carries what the selection loop computes -- name, bit index `i`, data
    polarity `pol` with crossing count `n`, clock polarity `cpol` with crossing count
    `cn` -- plus the measurement `card` rendered from those fields (#388).
    """
    b = stream()
    tr = [t for t in transitions(b) if 15 <= t[0] <= 130]
    rises_before = lambda i: sum(1 for t in transitions(b) if t[1] == "rise" and t[0] <= i)
    falls_before = lambda i: sum(1 for t in transitions(b) if t[1] == "fall" and t[0] <= i)
    pick = lambda pol, long_: sorted((t for t in tr if t[1] == pol), key=lambda t: (-t[2] if long_ else t[2], t[0]))
    t15, t16 = [], []
    for pol in ("rise", "fall"):
        for ctx, long_ in (("long", True), ("short", False)):
            i = pick(pol, long_)[0][0]
            n = rises_before(i) if pol == "rise" else falls_before(i)
            other = "FALL" if pol == "rise" else "RISE"
            t15.append((f"t15_a{pol[0]}_b{other[0].lower()}_{ctx}",
                        f".meas tran t15_a{pol[0]}_b{other[0].lower()}_{ctx} TRIG v(dsa) VAL=0 {pol.upper()}={n} "
                        f"TARG v(dsb) VAL=0 {other}={n}"))
    for pol in ("rise", "fall"):
        for par in (0, 1):
            for ctx, long_ in (("long", True), ("short", False)):
                c = [t for t in pick(pol, long_) if t[0] % 2 == par]
                i = c[0][0]
                cpol = "RISE" if i % 2 == 0 else "FALL"
                e = {"name": f"t16_d{pol[0]}_c{cpol[0].lower()}_{ctx}", "pol": pol.upper(), "i": i,
                     "n": rises_before(i) if pol == "rise" else falls_before(i),
                     "cpol": cpol, "cn": i // 2 + 1 if i % 2 == 0 else (i + 1) // 2}
                e["card"] = (f".meas tran {e['name']} TRIG v(dsa) VAL=0 {e['pol']}={e['n']} "
                             f"TARG v(csig) VAL=0 {e['cpol']}={e['cn']}")
                t16.append(e)
    return t15, t16


def window_gate(s):
    t = native("time")
    ph = f"(({t}*1e12)%1000)"
    e = s + EYE_WIN_PS
    phase = f"({ph} ge {s})*({ph} lt {e})" if e <= UI_PS else f"(({ph} ge {s})+({ph} lt {e - UI_PS}))"
    return f"({t} ge {T0_NS}e-9)*({t} lt {T1_NS}e-9)*{phase}"


def meas(name, **kw):
    kw["name"] = name
    return kw


def measurements(kind):
    ch = kind == "ch"
    m = []
    lim = lambda **k: {"limits": k} if ch else {}
    start, end, n_edges = edge_lag_window()
    for lane, rx in (("a", "vdd_arx"), ("b", "vdd_brx")):
        x = f"({native(f'v(dout{lane})')}-0.5*{native(f'v({rx})')} gt 0)"
        n = f"length({native('time')})"
        t = f"{native('time')}[1,{n}-1]"
        gate = f"({t} ge {start:g}e-9)*({t} lt {end:g}e-9)"
        m.append(meas(f"t01_dout_edges_{lane}", spec_row="T-01", unit="count",
                      expr=f"mean(abs({x}[1,{n}-1]-{x}[0,{n}-2])*{gate})*({n}-1)",
                      **lim(min=n_edges - 0.5, max=n_edges + 0.5)))
    if ch:  # T-18 is CH only (test-configuration.md: L2 and L1 cannot observe an eye)
        wins = list(range(0, UI_PS, EYE_STEP_PS))
        eye = f"abs({native('v(rxa)')}-0.5*{native('v(vdd_arx)')})"
        for k, s in enumerate(wins):
            m.append(meas(f"eye_win_{k:02d}", unit="V", spec_row="T-18",
                          expr=f"vecmin({eye}+10*(1-{window_gate(s)}))"))
        for k in range(1, len(wins)):
            prev = "eye_win_00" if k == 1 else f"eye_mx_{k - 1:02d}"
            nm = "eye_h_best_v" if k == len(wins) - 1 else f"eye_mx_{k:02d}"
            m.append(meas(nm, unit="V", spec_row="T-18", expr=f"({prev}+eye_win_{k:02d}+abs({prev}-eye_win_{k:02d}))/2"))
        m.append(meas("t18_eye_windows_open", unit="count", spec_row="T-18",
                      expr="(" + "+".join(f"(eye_win_{k:02d} ge {EYE_H_V})" for k in range(len(wins))) + ")",
                      limits={"min": 1}))
        m.append(meas("t18_eye_height_ok_v", unit="V", spec_row="T-18", expr="eye_h_best_v",
                      limits={"min": EYE_H_V}))
    for lane, pin in PINS.items():
        rx = RX[lane]
        top, vd = f"vecmax({native(f'v({pin})')})", f"vecmax({native(f'v({rx})')})"
        m.append(meas(f"t09_over_{lane}", unit="ratio", spec_row="T-09", expr=f"({top}-{vd})/{vd}",
                      limits={"max": T09_VOA}))
        m.append(meas(f"t09_under_{lane}", unit="ratio", spec_row="T-09", expr=f"(0-vecmin({native(f'v({pin})')}))/{vd}",
                      limits={"max": T09_VOA}))
        for tag, over in (("over", True), ("under", False)):
            m.append(meas(f"t09_longest_{tag}_{lane}", unit="s", spec_row="T-09",
                          expr=t09_longest_expr(pin, rx, over), limits={"max": T09_TOD_S}))
    p = lambda a: f"v({a})*i({a})"
    e = (f"-({p('vdd_atx')}+{p('vdd_arx')}+({p('vdd_ctx')}+{p('vdd_crx')})/{N_WIRES})/{PERIOD}")
    m.append(meas("t26_energy_per_bit_simulated_j", unit="J", spec_row="T-26",
                  spice=f".meas tran t26_energy_per_bit_simulated_j INTEG par('{e}') FROM={T0_NS}n TO={T1_NS}n",
                  **lim(max=1e-12)))
    for nm, srcs in (("e_lane_a_tx_j", ["vdd_atx"]), ("e_lane_a_rx_j", ["vdd_arx"]),
                     ("e_clock_lane_j", ["vdd_ctx", "vdd_crx"])):
        pw = "+".join(p(s) for s in srcs)
        m.append(meas(nm, unit="J", spec_row="T-26",
                      spice=f".meas tran {nm} INTEG par('-({pw})') FROM={T0_NS}n TO={T1_NS}n"))
    if ch:  # T-15 / T-16: single-instance half only; the array and Monte Carlo half is #44
        t15, t16 = skew_pairs()
        for nm, card in t15:
            m.append(meas(nm, unit="s", spec_row="T-15", spice=card, limits={"min": -0.06e-9, "max": 0.06e-9}))
        for e in t16:
            m.append(meas(e["name"], unit="s", spec_row="T-16", spice=e["card"],
                          limits={"min": 0.5e-9 - 0.03e-9, "max": 0.5e-9 + 0.03e-9}))
    return m


def request(kind):
    return {
        "engine": "ngspice",
        "models": {"pdk": "ihp-sg13g2", "lib": pvt_full.LIB_MOS},
        "netlist": f"tb_{kind}.cir",
        "backend": "batch",
        "corners": pvt_full.corners(SUPPLIES),
        "analysis": {"kind": "tran", "args": f"{TRAN_STEP_PS}p {T1_NS}n 0 5p", "linearize": True},
        "measurements": measurements(kind),
        # measured ~8 s of ngspice per ns of stimulus at mos_tt/1.2 V/27 C: ~1100 s per corner
        "options": {"osdi_preload": pvt_full.osdi_preload(),
                    "timeout_s": 2400},
    }


def spread_request():
    """CH at the declared +-20 % channel R/C spread (T-12): PVT-FULL x the four (kr, kc) pairs.

    The same `request("ch")` builder, so the measurements, limits, stimulus and analysis
    cannot drift from the nominal request -- only the netlist and the added parameter axis
    differ. `tb_ch_spread.cir` lifts the model's `kr`/`kc` to top-level `.param`, which is
    the only thing `corners.params` can target. 45 PVT corners x 4 parameter rows = 180 units.
    """
    r = request("ch")
    r["netlist"] = "tb_ch_spread.cir"
    r["corners"] = dict(r["corners"],
                        params={"ch_kr": [kr for kr, _ in CH_SPREAD],
                                "ch_kc": [kc for _, kc in CH_SPREAD]})
    # Why this request is re-timed: the per-job cap above means the nominal request's
    # 2400 s allows one unit per job, so this grid would be 180 separate capacity grants.
    # On a busy fleet those launch at a crawl -- measured 4 of 180 in 17 min, ETA 9 h. The
    # 2400 s figure predates the Mn1 cell change and is superseded anyway: a full four-lane
    # corner is about 22 s (sim/README.md, channel-eye "Measured"). SPREAD_TIMEOUT_S keeps
    # ~18x margin on that while letting one job carry SPREAD_UNITS_PER_JOB corners, which
    # turns the same 180 units into 23 jobs; that run launched at 3.1/min. Only this request
    # is re-timed -- the nominal one keeps 2400 s, the value its committed records were run
    # with.
    r["options"] = dict(r["options"], timeout_s=SPREAD_TIMEOUT_S)
    return r


# --- DR-0034 (issue #196): the T-16 re-check with the conducting secondary clamp ---------
# Corner and request conventions of the #251 sizing study
# (records/20261118T220000Z-t16-sizing/README.md): a screen at its four corners over the
# declared +20 % channel R/C corner to size a change on all eight T-16 edges, then its
# finalist's validation grid, PVT-FULL once per (kr, kc) pair, for the margin of record.
# The screen runs in both receiver deck modes (sim/harness/channel_link.inc):
# ch_device_load=0 is the declared 100 fF linear far-end load with the receiver sensing a
# copy of the pin, 1 is the physical RX and ESD attached -- the mode the T-15/T-16 mismatch
# benches use, and the only one in which a device behind XResd loads the line. The grid of
# record is the physical connection.
T16_SCREEN_PVT = dict(only=("ss", "fs"), supply_v=[1.08], temperature_c=[-40, 125])
T16_SCREEN_SPREAD = (1.2, 1.2)
T16_SCREEN_LOADS = (0, 1)
T16_GRID_LOAD = 1


def t16_request(pvt: dict, rows: list) -> dict:
    """`request("ch")` on tb_ch_spread.cir with a zipped (kr, kc, device-load) parameter axis.

    The same `request("ch")` builder as the nominal and spread requests, so the
    measurements, limits, stimulus and analysis cannot drift. `corners.params` zips its
    lists by index: each (kr, kc, ch_device_load) triple in `rows` is one parameter row
    applied to the whole PVT grid `pvt` selects (`pvt_full.corners` keyword arguments; the
    full 45-corner grid when empty).
    """
    r = request("ch")
    r["netlist"] = "tb_ch_spread.cir"
    r["corners"] = dict(pvt_full.corners(SUPPLIES, **pvt),
                        params={"ch_kr": [kr for kr, _, _ in rows],
                                "ch_kc": [kc for _, kc, _ in rows],
                                "ch_device_load": [load for _, _, load in rows]})
    r["options"] = dict(r["options"], timeout_s=SPREAD_TIMEOUT_S)
    return r


def t16_requests() -> dict:
    kr, kc = T16_SCREEN_SPREAD
    return {
        "request_t16_xdp2_screen.json": t16_request(
            T16_SCREEN_PVT, [(kr, kc, load) for load in T16_SCREEN_LOADS]),
        "request_t16_xdp2_grid.json": t16_request(
            {}, [(kr, kc, T16_GRID_LOAD) for kr, kc in CH_SPREAD]),
    }


def outputs():
    o = {"prbs7_stim.inc": stim_include()}
    for k in ("ch", "tc"):
        o[f"request_{k}_1g.json"] = json.dumps(request(k), indent=2) + "\n"
    o["request_ch_spread_1g.json"] = json.dumps(spread_request(), indent=2) + "\n"
    o.update({name: json.dumps(req, indent=2) + "\n" for name, req in t16_requests().items()})
    return o


def main(argv):
    return gen_common.write_or_check(outputs(), argv, base=HERE,
                                     description=__doc__.splitlines()[0])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
