#!/usr/bin/env python3
"""Generate the sim/esd-transient `klt sim` request from one description.

Stdlib only. `python3 -I sim/esd-transient/gen_esd_transient.py [--check]` writes (or
checks) the committed request, request.json, for tb_esd_transient.cir (issue #196: the
T-25 SIM leg, the 0.5 A ESD discharge transient, DR-0031).

T-25's grid column is n/a: this is a single-configuration bench, not a grid. The corners
object is the PVT-FULL bundle restricted to its nominal point (mos_tt, 1.20 V, 27 C --
`pvt_full.corners` with the documented single-corner overrides; the vddio source is not a
corner axis because the tran steps alter it between powered and unpowered). The run is
local (`backend: "local"`, one unit); no `--wait-for-capacity` and no fleet are involved.

Two tran steps alter Vddio between powered (1.2 V) and unpowered (0 V, the discharge
case); both pulse polarities fire inside each step and the per-measurement time windows
separate them (see the bench header). Pulse shape and the pass bounds below are fixed by
DR-0031 before the run; they are not edited after it.

Graded T-25 measurements, per step:
  - peak |V(PAD)| and peak |V(PADI)| per polarity (the clamp-path impedance and the
    isolation the secondary stage must absorb);
  - the protected-branch current on the second DUT with PADI held at 0 V;
  - the recovery ratio per polarity: |V(PAD)| 1 ns after the crest divided by the
    magnitude of the PAD excursion in the direction of the pulse.

Signed voltage extrema, XResd current extrema, the XMn2 drain junction current and
the signed branch currents at the two pulse crests are report-only. The pad-node
sum includes XDp1, XMn1 and XResd. XMclamp is measured separately at the rail.

DR-0034 (issue #196, ruling q314): XDp2 is the conducting secondary clamp, the same
diodevdd_2kv card and size as XDp1, so it carries its own series ammeter and its current
at each crest is reported (`xdp2_<polarity>_crest_a`): the claim of that change is that
the secondary stage conducts, and the record has to show the current in it.

The three mc_ steps carry no `spec_row`: they are the model check (the conduction models
the transient credits, measured at the sizes the committed netlist uses), reported, not
graded. Since DR-0034 the two diode sweeps cover both pad diodes, which are one card at
one size. The `pad_late_*_v` measurements feed the derived recovery ratios and grade nothing
themselves (no spec_row, and no `t25_` prefix for the runner's row map); each derived
ratio carries T-25 and its bound.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import pvt_full  # noqa: E402  (the one PVT-FULL corner-bundle definition)
import gen_common  # noqa: E402  (the one write-or-check implementation)

TRAN = {"kind": "tran", "args": "1p 55n 0 5p"}
# DR-0031 s5 bounds, stated before the run.
MAX_VPAD_POS = 7.0      # V, positive-pulse peak |V(PAD)|
MAX_VPAD_NEG = 3.0      # V, negative-pulse peak |V(PAD)|
MAX_VADI = 3.5          # V, |V(PADI)| either polarity
MAX_IPADI = 0.05        # A, protected-branch peak (10 % of the 0.5 A pulse)
MAX_RELIEF = 0.40       # ratio, |V(PAD)| 1 ns after its crest over its own peak

# Each interval spans the 200 ps rise, 1 ps plateau and 400 ps fall.
# Fields: polarity, start, end, source crest, recovery sample, extremum, PAD limit.
PULSES = (("pos", "1n", "1.601n", "1.2n", "2.2n", "MAX", MAX_VPAD_POS),
          ("neg", "51n", "51.601n", "51.2n", "52.2n", "MIN", MAX_VPAD_NEG))


def pulse_measurements(polarity, start, end, crest, recovery, extreme, pad_limit):
    """Keep the absolute stress screens separate from the signed pulse excursions."""
    window = f"FROM={start} TO={end}"
    mask = f"(time ge {start})*(time le {end})"
    measurements = []
    for name, vector, unit, limit in (
        ("vpad", "v(pad_t)", "V", pad_limit),
        ("vadi", "v(padi_f)", "V", MAX_VADI),
        ("ipadi", "i(vmeas_padi)", "A", MAX_IPADI),
    ):
        measurements.append({"name": f"t25_{name}_{polarity}_pk_{unit.lower()}",
                             "expr": f"vecmax(abs({vector})*{mask})", "unit": unit,
                             "spec_row": "T-25", "limits": {"max": limit}})

    def probe(name, unit, command):
        measurements.append({"name": name, "unit": unit,
                             "spice": f".meas tran {name} {command}"})

    for node, vector in (("pad", "v(pad_t)"), ("padi", "v(padi_f)")):
        probe(f"{node}_{polarity}_start_v", "V", f"FIND {vector} AT={start}")
        probe(f"{node}_{polarity}_extreme_v", "V", f"{extreme} {vector} {window}")
    probe(f"pad_late_{polarity}_v", "V", f"FIND v(pad_t) AT={recovery}")

    for op in ("min", "max"):
        probe(f"xresd_{polarity}_{op}_a", "A",
              f"{op.upper()} i(v.xpad.v_xresd) {window}")
    for device in SENSE_PINS:
        probe(f"{device}_{polarity}_crest_a", "A", f"FIND i(v.xpad.v_{device}) AT={crest}")
    # PSP103 exposes its two junction components as operating-point variables.
    for junction in ("ijd", "ijs"):
        probe(f"xmn2_{junction}_{polarity}_crest_a", "A",
              f"FIND @n.xpad.xmn2.nsg13_lv_nmos[{junction}] AT={crest}")
    return measurements


def tran_step(name: str, alter: dict) -> dict:
    """One supply state, both pulse polarities, DR-0031 bounds."""
    return {
        "name": name,
        "analysis": TRAN,
        "alter": alter,
        "measurements": [m for pulse in PULSES for m in pulse_measurements(*pulse)],
    }


def mc_step(name: str, alter: dict, analysis: dict) -> dict:
    """One DC sweep of a model-check DUT; reported, never graded."""
    return {"name": name, "analysis": analysis, "alter": alter,
            "measurements": []}


def steps() -> list:
    out = [tran_step("pwr", {"Vddio": 1.2}),
           tran_step("unpwr", {"Vddio": 0}),
           # Diode model check, powered and unpowered rail: first sweep voltage at which
           # the diode carries 0.5 A (the voltages where |i| >= 0.5 keep their value,
           # elsewhere a sentinel 1000 is added; the in-window minimum is the first
           # crossing).
           mc_step("mc_dio_fwd", {"Vddio": 1.2, "Vmc2r": 1.2},
                   {"kind": "dc", "args": "Vmc2 0 8 0.01"}),
           mc_step("mc_dio_fwd_novdd", {"Vddio": 0, "Vmc2r": 0},
                   {"kind": "dc", "args": "Vmc2 0 8 0.01"}),
           # XMn1's drain-body junction, negative-pulse direction (a positive pulse
           # reverse-biases it): sweep down, so the first crossing is the largest
           # (least negative) voltage with |i| >= 0.5 -- sentinel -1000 outside.
           mc_step("mc_xmn1_neg", {"Vddio": 0},
                   {"kind": "dc", "args": "Vmc1 0 -4 -0.01"}),
           ]
    # The mc_ measurements are appended to their steps so the resolved names are
    # <step>.<name> and carry no spec_row; the sweep-source branch current i(vN) is
    # saved by ngspice for a dc sweep. Each value is the first sweep point at which
    # the swept source carries 0.5 A.
    mc = {"mc_dio_fwd": ("mc_idiode_500ma_v",
                         "vecmin(v(pad_mc2)*(abs(i(vmc2)) ge 0.5)"
                         " + 1000*(abs(i(vmc2)) lt 0.5))"),
          "mc_dio_fwd_novdd": ("mc_idiode_novdd_500ma_v",
                               "vecmin(v(pad_mc2)*(abs(i(vmc2)) ge 0.5)"
                               " + 1000*(abs(i(vmc2)) lt 0.5))"),
          "mc_xmn1_neg": ("mc_ixmn1_neg_500ma_v",
                          "vecmax(v(pad_mc1)*(abs(i(vmc1)) ge 0.5)"
                          " - 1000*(abs(i(vmc1)) lt 0.5))")}
    for step in out:
        if step["name"] in mc:
            name, expr = mc[step["name"]]
            step["measurements"].append({"name": name, "expr": expr, "unit": "V"})
    return out


def derived() -> list:
    """The DR-0031 recovery ratios: |V(PAD)| 1 ns after the crest over the signed peak magnitude, per step
    and polarity. Top level (like dc-static's t11_hyst_mv), graded T-25; names carry
    the step because top-level measurement names are globally unique."""
    out = []
    for step in ("pwr", "unpwr"):
        for tag in ("pos", "neg"):
            out.append({
                "spec_row": "T-25",
                "name": f"t25_{step}_{tag}_relief",
                "expr": (f"abs({step}.pad_late_{tag}_v)"
                         f"/abs({step}.pad_{tag}_extreme_v)"),
                "unit": "ratio",
                "limits": {"max": MAX_RELIEF},
            })
    return out


def request() -> dict:
    return {
        "engine": "ngspice",
        "netlist": "tb_esd_transient.cir",
        "models": {"pdk": "ihp-sg13g2", "lib": pvt_full.LIB_MOS},
        "corners": pvt_full.corners((), style="explicit", only=("tt",),
                                    supply_v=[], temperature_c=[27]),
        "analysis_steps": steps(),
        "measurements": derived(),
        "options": {"stage_model_inputs": True, "fail_on_diagnostic": ["nonconvergence"],
                    "timeout_s": 600, "keep_artifacts": False,
                    "osdi_preload": pvt_full.osdi_preload()},
        "backend": "local",
    }


# Device, zero-based terminal index, and expected net. The sense-source polarity
# is positive into that terminal. XMclamp is on VDDIO, downstream of XDp1. XDp2 is the
# secondary clamp at PADI (DR-0034), on the protected side of XResd.
SENSE_PINS = {"xdp1": (1, "PAD"), "xmn1": (0, "PAD"),
              "xmclamp": (0, "VDDIO"), "xresd": (0, "PAD"), "xdp2": (1, "PADI"),
              "xmn2": (3, "VSS")}


def sensed_pad() -> str:
    """Insert ideal series ammeters in the committed ESD cell for the stressed DUT."""
    source = HERE.parents[1] / "design/aib_pad_esd.spice"
    out = ["* Generated by gen_esd_transient.py from design/aib_pad_esd.spice."]
    seen = set()
    for line in source.read_text().splitlines():
        fields = line.split()
        device = fields[0].lower() if fields else ""
        if device == ".subckt" and fields[1] == "aib_pad_esd":
            fields[1] = "aib_pad_esd_sensed"
            line = " ".join(fields)
        elif device in SENSE_PINS:
            pin, net = SENSE_PINS[device]
            if fields[pin + 1] != net or device in seen:
                raise ValueError(f"unexpected {device} terminal in {source}")
            seen.add(device)
            fields[pin + 1] = f"sense_{device}"
            out.append(f"V_{device} {net} {fields[pin + 1]} 0")
            line = " ".join(fields)
        out.append(line)
    if seen != SENSE_PINS.keys():
        raise ValueError(f"missing sense terminal(s): {SENSE_PINS.keys() - seen}")
    return "\n".join(out) + "\n"


def main() -> int:
    outputs = {"request.json": json.dumps(request(), indent=2) + "\n",
               "pad_sensed.inc": sensed_pad()}
    return gen_common.write_or_check(outputs, base=HERE, description=__doc__.splitlines()[0])


if __name__ == "__main__":
    sys.exit(main())
