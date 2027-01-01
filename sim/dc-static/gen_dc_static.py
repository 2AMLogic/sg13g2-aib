#!/usr/bin/env python3
"""Generate the sim/dc-static `klt sim` requests from one description.

Stdlib only. `python3 -I sim/dc-static/gen_dc_static.py [--check]` writes (or
checks) the three committed requests in sim/dc-static/:

  request.json           the T1 item 5 dc-static set on tb_dc_static.cir
  request_t24_neg.json   the one-corner T-24 clock-pin negative control (tb_t24_neg.cir)
  request_esd_diode.json the DR-0018 pad-diode extraction on tb_esd_diode.cir

The generated JSON is committed and never hand-edited (#203: a hand copy of a
request with the netlist swapped had nothing checking that its steps stayed
equal, so an edit for item 5 could leave the copy measuring the old set). The
ESD-diode request is three step shapes over the five DUTs of tb_esd_diode.cir,
not 35 hand-written blocks.

Every pad-capacitance step, the graded T-24 one and the report-only diode ones
alike, is `gen_common.cap_ac`: its single-point AC sweep and the
current-to-femtofarad conversion that reads it are built from one frequency
there (#513). Only the `max=100` fF limit at the T-24 call site grades.

All 45-corner requests share one PVT-FULL grid, and it comes from
`sim/pvt_full.py` (the repo's one encoding of spec/target-spec.md): 5 MOS
corners x VDDIO 1.08/1.20/1.32 V x -40/27/125 C, each process corner bundling
the matching MOS, poly-resistor and diode sections. Unlike sim/mc the MOS
sections are the plain `mos_<corner>` ones — these are not Monte Carlo runs, so
per-instance mismatch is not wanted.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import pvt_full  # noqa: E402  (the one PVT-FULL corner-bundle definition)
import gen_common  # noqa: E402  (write-or-check; the one pad-capacitance AC measurement)

LIBM = pvt_full.LIB_MOS
# Host rule (one submit may wait for fleet capacity rather than fail) and
# sim/dc-static/README.md "Run it with --wait-for-capacity 600".
CAPACITY_WAIT_S = 600

OP = {"kind": "op", "args": ""}
AC1K = {"kind": "ac", "args": "lin 1 1k 1k"}
# Pad bias as a fraction of VDDIO: 0, VDDIO/2, VDDIO. The tag is the fraction
# in tenths, which is what the step and measurement names carry.
PAD_BIAS = (("0", 0), ("5", 0.5), ("10", 1))


def corners() -> dict:
    """The PVT-FULL grid on the plain `mos_<corner>` sections (no mismatch)."""
    return pvt_full.corners(("vddio",), style="explicit")


def meas(name: str, expr: str, unit: str, **limits) -> dict:
    m = {"name": name, "expr": expr, "unit": unit}
    if limits:
        m["limits"] = limits
    return m


def step(name: str, analysis: dict, alter: dict, measurements: list) -> dict:
    return {"name": name, "analysis": analysis, "alter": alter, "measurements": measurements}


# --- the item 5 dc-static set (tb_dc_static.cir) ---
# Limits come straight from spec/target-spec.md; see README "Rows and
# measurements" for the row -> step mapping.
VOH = meas("t06_voh_droop_v", "v(vddio)-v(pad_h)", "V", max=0.1)
VOL = meas("t06_vol_v", "v(pad_l)", "V", max=0.1)
IPIN = meas("t07_t28_ipin_a", "abs(i(vacp))", "A", max=1e-06)


def dc_steps(cap_probe: str, cap_controls: dict, leakage_measurements: list) -> list:
    """Shared DC family. Item 5 uses a separate RX meter, PEX one meter per pad."""
    cap_ac, cap_ff = gen_common.cap_ac(cap_probe.lower())
    cpin = meas("t24_cpin_ff", cap_ff, "fF", max=100)
    return [
        # T-06 unloaded, then T-06/T-08 at the 1 mA Builder-chosen load.
        step("drv_nl", OP, {"Ih": 0, "Il": 0}, [VOH, VOL]),
        step("drv_ld", OP, {"Ih": 0.001, "Il": 0.001},
             [VOH, VOL,
              meas("t08_rout_up_ohm", "(v(vddio)-v(pad_h))/1e-3", "ohm", min=40, max=80),
              meas("t08_rout_dn_ohm", "v(pad_l)/1e-3", "ohm", min=40, max=80)]),
        # T-07/T-28 tristate leakage, pulls off, at the three pad biases.
        *[step(f"lk_{tag}", OP, {"Vpf": v, "Vpunf": 1, "Vpdf": 0}, leakage_measurements)
          for tag, v in PAD_BIAS],
        # T-28 weak pulls, one at a time, at VDDIO/2.
        step("pu_on", OP, {"Vpf": 0.5, "Vpunf": 0, "Vpdf": 0},
             [meas("t28_rpu_ohm", "0.5*v(vddio)/i(vacp)", "ohm", min=10000.0, max=20000.0)]),
        step("pd_on", OP, {"Vpf": 0.5, "Vpunf": 1, "Vpdf": 1},
             [meas("t28_rpd_ohm", "-0.5*v(vddio)/i(vacp)", "ohm", min=10000.0, max=20000.0)]),
        # T-24 pin capacitance at the three pad biases.
        *[step(f"cap_{tag}", cap_ac, {"Vpf": v, **cap_controls, f"{cap_probe}.ac": 1}, [cpin])
          for tag, v in PAD_BIAS],
        # T-11 hysteresis: the two sweep directions, combined by the top measurement.
        step("rx_up", {"kind": "dc", "args": "Vfr 0 1 0.001"}, {},
             [{"name": "vth_up", "spice": ".meas dc vth_up WHEN v(dnorm)=0.5 RISE=1", "unit": "frac"},
              {"name": "vddio_v", "expr": "v(vddio)[0]", "unit": "V"}]),
        step("rx_dn", {"kind": "dc", "args": "Vfr 1 0 -0.001"}, {},
             [{"name": "vth_dn", "spice": ".meas dc vth_dn WHEN v(dnorm)=0.5 FALL=1", "unit": "frac"}]),
    ]


RX_IPIN = meas("t07_rx_ipin_a", "abs(i(vacrx))", "A", max=1e-06)
DC_STEPS = dc_steps("Vacrx", {}, [IPIN, RX_IPIN])
DC_TOP = [meas("t11_hyst_mv", "abs(rx_up.vth_up-rx_dn.vth_dn)*rx_up.vddio_v*1000", "mV", max=60)]

# --- the T-24 forwarded-clock pins (tb_pin.cir: aib_rx_clk behind one ESD cell per pin) ---
# Deliberately outside dc_steps(): the PEX legs are built from dc_steps() and have one
# meter on a data pad, so a clock step there would report the data pin under a clock name.
CLOCK_PINS = (("clk", "Vacclk"), ("clkb", "Vacclkb"))


def clock_cap_steps() -> list:
    """T-24 at CLK_PAD and CLKB_PAD: the data pin's method, at the same three pad biases."""
    steps = []
    for pin, probe in CLOCK_PINS:
        cap_ac, cap_ff = gen_common.cap_ac(probe.lower())
        cpin = meas(f"t24_{pin}_cpin_ff", cap_ff, "fF", max=100)
        steps += [step(f"cap_{pin}_{tag}", cap_ac, {"Vpf": v, f"{probe}.ac": 1}, [cpin])
                  for tag, v in PAD_BIAS]
    return steps


# --- the T-24 negative control (tb_t24_neg.cir) ---
# One corner (ff/1.08 V/125 C): the data pin's binding corner, within 0.1 fF of the clock pins' worst.
def t24_neg_request() -> dict:
    """The clock steps at one corner on the bench that adds a capacitor to CLK_PAD."""
    r = request("tb_t24_neg.cir", clock_cap_steps())
    r["corners"] = pvt_full.corners(("vddio",), style="explicit", only=("ff",),
                                    supply_v=[1.08], temperature_c=[125])
    return r


# --- the DR-0018 pad-diode extraction (tb_esd_diode.cir) ---
# DUT letter -> the rail the diode is referenced to, which fixes the forward
# direction: a "vdd" device (anode on the pad) conducts with the pad above
# VDDIO, so it is biased at Vf=1 and the overdrive is positive; a "vss" device
# (cathode on the pad) is biased at Vf=0 with a negative overdrive.
ESD_DUTS = {"a": "vdd",   # diodevdd_2kv
            "b": "vss",   # diodevss_2kv
            "c": "vdd",   # diodevdd_4kv
            "d": "vss",   # diodevss_4kv
            "e": "vdd"}   # dpantenna 4.5u x 4.5u, the DR-0017 XDp1 baseline
ESD_OVERDRIVE = (("2v", 2.0), ("3v", 3.0))


def esd_bias(dut: str, value) -> dict:
    """All five pad-bias sources, with only `dut` carrying `value`."""
    return {f"Vf{d}": (value if d == dut else 0) for d in ESD_DUTS}


def esd_overdrive(dut: str, volts: float) -> dict:
    """All five forward-overdrive sources, with only `dut` carrying `volts`."""
    return {f"Vo{d}": (volts if d == dut else 0) for d in ESD_DUTS}


def esd_steps() -> list:
    steps = []
    for dut in ESD_DUTS:  # pad capacitance vs bias, one ac stimulus per step
        cap_ac, cap_ff = gen_common.cap_ac(f"vac{dut}")
        for tag, v in PAD_BIAS:
            steps.append(step(f"cap_{dut}_{tag}", cap_ac,
                              {**esd_bias(dut, v), f"Vac{dut}.ac": 1},
                              [meas(f"cpad_{dut}_{tag}_ff", cap_ff, "fF")]))
    for dut, rail in ESD_DUTS.items():  # forward current and dynamic resistance
        fwd_bias = 1 if rail == "vdd" else 0
        sign = 1 if rail == "vdd" else -1
        for tag, volts in ESD_OVERDRIVE:
            alter = {**esd_bias(dut, fwd_bias), **esd_overdrive(dut, sign * volts)}
            steps.append(step(f"fwd_{dut}_{tag}", OP, dict(alter),
                              [meas(f"ifwd_{dut}_{tag}_a", f"abs(i(vac{dut}))", "A")]))
            steps.append(step(f"rdyn_{dut}_{tag}", AC1K, {**alter, f"Vac{dut}.ac": 1},
                              [meas(f"rdyn_{dut}_{tag}_ohm", f"1/real(-i(vac{dut}))", "ohm")]))
    return steps


def request(netlist: str, steps: list, top: list = None, osdi: bool = True) -> dict:
    r = {"engine": "ngspice", "netlist": netlist,
         "models": {"pdk": "ihp-sg13g2", "lib": LIBM},
         "corners": corners(),
         "analysis_steps": steps}
    if top is not None:
        r["measurements"] = top
    # fail_on_diagnostic grades a corner whose operating point did not converge
    # as inconclusive, never pass/fail.
    r["options"] = {"stage_model_inputs": True, "fail_on_diagnostic": ["nonconvergence"],
                    "timeout_s": 60, "keep_artifacts": False}
    if osdi:
        r["options"]["osdi_preload"] = pvt_full.osdi_preload()
    r["backend"] = "batch"
    r["batch"] = {"capacity_wait_s": CAPACITY_WAIT_S}
    return r


def requests() -> dict:
    return {
        "request.json": request("tb_dc_static.cir", DC_STEPS + clock_cap_steps(), DC_TOP),
        "request_t24_neg.json": t24_neg_request(),
        # The ESD bench instantiates the library diodes directly; it includes no
        # design/ cell, so it needs no OSDI compact models.
        "request_esd_diode.json": request("tb_esd_diode.cir", esd_steps(), osdi=False),
    }


def main() -> int:
    outputs = {name: json.dumps(req, indent=2) + "\n" for name, req in requests().items()}
    return gen_common.write_or_check(outputs, base=HERE,
                                     description=__doc__.splitlines()[0])


if __name__ == "__main__":
    sys.exit(main())
