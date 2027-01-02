#!/usr/bin/env python3
"""Write (or --check) the `klt pex` benches, DUTs and requests for T1 item 7 (analog).

`klt pex` re-runs a `klt sim` testbench against the netlist extracted from the
layout and reports a per-corner, per-spec-row schematic-vs-extracted delta. It
takes the testbench in a shape the item 5 benches are not in, for two reasons
measured in layout/pex/README.md:

  1. every testbench body must carry **exactly one** `.include`, naming the
     schematic DUT -- `sim/dc-static/tb_dc_static.cir` carries six;
  2. one `--top` is extracted per run, and the drawn cells merge the pad/ESD
     structure into the driver (`aib_io_tx`) or the receiver (`aib_io_rx`),
     which the item 5 benches instantiate as separate subcircuits.

So this script writes, per extracted top:

  benches/<top>.dut.spice            the schematic assembly for that cell:
                                     a `.subckt` with the same pin list and order
                                     as layout/lvs/<top>.ref.spice, calling the
                                     item 1 cells, followed by those cells' own
                                     text inlined verbatim from design/. One
                                     self-contained file, so the bench that
                                     includes it has exactly one `.include`.
  benches/tb_dc_static_<top>.cir     the bench body: that single `.include`, the
                                     supply, and the stimulus of the item 5
                                     sub-benches this leg can carry.
  benches/request_dc_static_<top>.json  the `klt sim` request, with the corner
                                     grid, step set, measurement names and limits
                                     imported from sim/dc-static/gen_dc_static.py
                                     (and the OSDI preload list from the one
                                     PVT-FULL table, sim/pvt_full.py) rather than
                                     restated -- so a change to the item 5 set
                                     shows up here as a --check failure instead
                                     of silently diverging.

Nothing in design/ or sim/ is read for anything but its text, and nothing is
hand-copied: --check rebuilds every file and fails on any difference.

The delta campaign ran under klt 0.10.0 (`records/20261210T210852Z/`): both legs
produce extracted-side measurements, and layout/pex/README.md states what they do
and do not measure. The same files were the reproduction for the two klt 0.9.0
defects that blocked it (`records/20261113T130846Z/`).

From the repo root:
    python3 -I layout/pex/gen_pex_benches.py [--check]
"""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DESIGN = ROOT / "design"
BENCHES = HERE / "benches"

sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT / "sim" / "dc-static"))
import gen_common  # noqa: E402  (the one write-or-check implementation; the fleet job budget; the balanced extreme)
import gen_dc_static as dc  # noqa: E402  (path set above; stdlib-only module)
import pvt_full  # noqa: E402  (the one PVT-FULL corner-bundle definition)
sys.path.insert(0, str(ROOT / "sim" / "channel-eye"))
sys.path.insert(0, str(ROOT / "sim" / "clock-path"))
sys.path.insert(0, str(HERE))
import gen_channel_eye as ce  # noqa: E402  (the CH link bench's request builder)
import gen_clock_path as cp  # noqa: E402  (the clock-path link bench's request builder)
import column_rail_probe as column  # noqa: E402  (the T-15 column bench's rail and switching model; stdlib only)

# --- the drawn cells, as layout/README.md "Assembly choice" assembles them ----
# The pin list and order are NOT restated here: they are read from
# layout/lvs/<top>.ref.spice by `ref_pins`, which is what
# `klt extract --pins --rename-declared-pins` reproduces on the extracted side.
# A pin-order difference is what `klt pex` reports as pin_order_mismatch.
# parts: (instance, item 1 subckt, {subckt pin: net}). PADI is internal to both
# drawn cells: the TX leaves it on the secondary diodes, the RX takes its input
# there, behind the ESD series resistor.
TOPS = {
    "aib_io_tx": {
        "sources": ["aib_pad_esd", "aib_tx_data"],
        "parts": [
            ("Xesd", "aib_pad_esd", {"PAD": "PAD", "PADI": "PADI",
                                     "VDDIO": "VDDIO", "VSS": "VSS"}),
            ("Xtx", "aib_tx_data", {"DIN": "DIN", "OE": "OE", "PUN": "PUN", "PD": "PD",
                                    "PAD": "PAD", "VDDIO": "VDDIO", "VSS": "VSS"}),
        ],
    },
    "aib_io_rx": {
        "sources": ["aib_pad_esd", "aib_rx_data"],
        "parts": [
            ("Xesd", "aib_pad_esd", {"PAD": "PAD", "PADI": "PADI",
                                     "VDDIO": "VDDIO", "VSS": "VSS"}),
            ("Xrx", "aib_rx_data", {"PAD": "PADI", "DOUT": "DOUT",
                                    "VDDIO": "VDDIO", "VSS": "VSS"}),
        ],
    },
    # The clk | clkb pair cells: two units sharing OE/PUN/PD and the rails
    # (layout/lvs/gen_reference.py, "Assembly choice"). The clock legs keep the
    # committed inverter receiver (#398). The pair exports distinct port labels:
    # TX PAD carries DIN and PAD$1 carries DIN$1; RX PAD drives DOUT$1.
    "aib_io_tx_clk": {
        "sources": ["aib_pad_esd", "aib_tx_data"],
        "parts": [
            ("Xaesd", "aib_pad_esd", {"PAD": "PAD", "PADI": "PADI_A",
                                      "VDDIO": "VDDIO", "VSS": "VSS"}),
            ("Xatx", "aib_tx_data", {"DIN": "DIN", "OE": "OE", "PUN": "PUN", "PD": "PD",
                                     "PAD": "PAD", "VDDIO": "VDDIO", "VSS": "VSS"}),
            ("Xbesd", "aib_pad_esd", {"PAD": "PAD$1", "PADI": "PADI_B",
                                      "VDDIO": "VDDIO", "VSS": "VSS"}),
            ("Xbtx", "aib_tx_data", {"DIN": "DIN$1", "OE": "OE", "PUN": "PUN", "PD": "PD",
                                     "PAD": "PAD$1", "VDDIO": "VDDIO", "VSS": "VSS"}),
        ],
    },
    "aib_io_rx_clk": {
        "sources": ["aib_pad_esd", "aib_rx_inv"],
        "parts": [
            ("Xaesd", "aib_pad_esd", {"PAD": "PAD", "PADI": "PADI_A",
                                      "VDDIO": "VDDIO", "VSS": "VSS"}),
            ("Xainv", "aib_rx_inv", {"PAD": "PADI_A", "DOUT": "DOUT$1",
                                     "VDDIO": "VDDIO", "VSS": "VSS"}),
            ("Xbesd", "aib_pad_esd", {"PAD": "PAD$1", "PADI": "PADI_B",
                                      "VDDIO": "VDDIO", "VSS": "VSS"}),
            ("Xbinv", "aib_rx_inv", {"PAD": "PADI_B", "DOUT": "DOUT",
                                     "VDDIO": "VDDIO", "VSS": "VSS"}),
        ],
    },
}

# Metal text purposes shared by the SG13G2 runset and the stream.
LABEL_LAYERS = {"metal0": [8, 25], "metal1": [10, 25], "metal2": [30, 25],
                "metal5": [126, 25], "metal6": [126, 25]}

# Every drawn cell the extraction leg covers. The two clk tops carry no pin
# leg: the benches that exercise them are link benches (sim/channel-eye,
# sim/clock-path), which hold both ends of a link. They are extracted by the
# link legs below, every cell in one multi-top run, and on their own by
# `klt pex --extract-only` (`run_pex.sh extract`).
EXTRACT_TOPS = ["aib_io_tx", "aib_io_rx", "aib_io_tx_clk", "aib_io_rx_clk"]

# The stream every extraction reads, relative to layout/pex/ (benches/extraction.json `layout`).
EXTRACTION_LAYOUT = "../aib_io_column.gds"


def subckt_pins(path: Path, name: str) -> list:
    """The declared pin list of `.subckt name` in an xschem-style netlist."""
    for line in path.read_text().splitlines():
        t = line.split()
        if len(t) > 1 and t[0].lower() == ".subckt" and t[1] == name:
            return t[2:]
    raise SystemExit(f"{path}: no .subckt {name}")


def ref_pins(top: str) -> list:
    """The pin list `klt extract --pins` must declare for `top`.

    Read the port order from the current schematic LVS reference.
    """
    path = ROOT / "layout" / "lvs" / f"{top}.ref.spice"
    for line in path.read_text().splitlines():
        t = line.split()
        if len(t) > 1 and t[0].upper() == ".SUBCKT" and t[1] == top:
            return t[2:]
    raise SystemExit(f"{path}: no .SUBCKT {top}")


def subckt_block(top: str) -> list:
    """The `.subckt <top> ... .ends` lines of the drawn cell `top`."""
    spec = TOPS[top]
    pins = ref_pins(top)
    lines = [f".subckt {top} " + " ".join(pins)]
    bound = set()
    for inst, sub, bind in spec["parts"]:
        sub_pins = subckt_pins(DESIGN / f"{sub}.spice", sub)
        missing = [p for p in sub_pins if p not in bind]
        if missing:
            raise SystemExit(f"{top}: {sub} pin(s) {missing} unbound -- design/ moved")
        bound.update(bind[p] for p in sub_pins)
        lines.append(f"{inst} " + " ".join(bind[p] for p in sub_pins) + f" {sub}")
    # Every declared pin must actually reach a device, or the extracted side and
    # this one are not the same circuit however well the pin lists line up.
    floating = [p for p in pins if p not in bound]
    if floating:
        raise SystemExit(f"{top}: declared pin(s) {floating} bound to nothing")
    lines.append(".ends")
    return lines


def source_lines(tops) -> list:
    """`* design/<n>.spice sha256:...` for every item 1 cell `tops` assemble, once each."""
    names = list(dict.fromkeys(n for t in tops for n in TOPS[t]["sources"]))
    return [f"*   design/{n}.spice sha256:"
            f"{hashlib.sha256((DESIGN / f'{n}.spice').read_bytes()).hexdigest()}"
            for n in names]


def source_text(tops) -> str:
    """The item 1 cells `tops` assemble, their text inlined verbatim, once each."""
    names = list(dict.fromkeys(n for t in tops for n in TOPS[t]["sources"]))
    return "".join((DESIGN / f"{n}.spice").read_text() for n in names)


def dut_text(top: str) -> str:
    """Schematic assembly of the wrapper and its item 1 cells."""
    srcs = [(n, DESIGN / f"{n}.spice") for n in TOPS[top]["sources"]]
    lines = [
        "* Generated by layout/pex/gen_pex_benches.py -- DO NOT EDIT BY HAND.",
        f"* Schematic assembly of {top} for `klt pex` (T1 item 7, analog).",
        f"* Pin order from layout/lvs/{top}.ref.spice. The archived LVS match",
        "* used the earlier antenna-diode reference (see layout/lvs/README.md).",
        "* Built from the item 1 netlists, whose text is inlined verbatim below:",
    ]
    lines += [f"*   design/{n}.spice sha256:"
              f"{hashlib.sha256(p.read_bytes()).hexdigest()}" for n, p in srcs]
    lines += subckt_block(top)
    body = "\n".join(lines) + "\n"
    return body + "".join(p.read_text() for _, p in srcs)


# --- the bench bodies ---------------------------------------------------------
# Each is the stimulus of the item 5 sub-benches this leg can carry, rewired onto
# one instance of the drawn cell. `sources` is the set of sources the request may
# `alter`; a step naming anything outside it is dropped from that leg (see
# `leg_steps`), which is how the row split below is enforced rather than asserted.
#
# Each PEX leg has one physical pad and one Vacp probe. The item 5 schematic
# uses separate TX and RX pads and drives its RX-only AC stimulus through Vacrx.
#     TX pad (aib_io_tx): T-06, T-08 (drive), T-07 (leakage), T-28 (weak pulls),
#                         T-24 (pad capacitance at the TX pin)
#     RX pad (aib_io_rx): T-07 (leakage), T-11 (hysteresis),
#                         T-24 (pad capacitance at the RX pin -- spec/target-spec.md
#                         binds T-24 "at the receiver pin", so this is its leg)
# The TX capacitance is supplementary. The RX pad is the T-24 measurement point.
#
# Substrate reference. The extraction returns every ground capacitor through one
# synthesized, SPICE-global net `vsubs`, which its own 1e12 ohm tie holds at DC
# only: at the 500 MHz AC point that tie is open, so a bench that states nothing
# leaves `vsubs` floating and the pin's capacitance returns through every other
# instance's pad -- the reading follows the bench, not the pin (#551). A leg
# that reads a capacitance therefore holds `vsubs` at bench VSS with one
# SUBSTRATE_TIE card, written into the sub-bench that reads it. The extraction
# itself is unchanged (--substrate-tie-ohms is not used): the reference is the
# bench's statement, and the extracted netlists stay the pinned extraction
# record's. layout/pex/README.md, "Substrate reference", says why VSS is the
# physical return. The column-skew bench states the same card (column_body).
SUBSTRATE_TIE = "Vvsubs vsubs 0 DC 0"
LEGS = {
    "aib_io_tx": {
        "sources": {"Ih", "Il", "Voef", "Vdinf", "Vpunf", "Vpdf", "Vpf", "Vacp.ac"},
        "rows": ["T-06", "T-07", "T-08", "T-24", "T-28"],
        "body": """\
* T-06 / T-08: driver DC levels and output resistance at both rails, and
* T-07 / T-24 / T-28 on the tristated TX pad. One `aib_io_tx` instance per
* sub-bench: the drawn cell already contains the pad/ESD structure, so no
* separate aib_pad_esd is instantiated (that is the merge this leg exists for).
* Stimulus is sim/dc-static/tb_drive.cir and tb_pin.cir, rewired onto that cell;
* the RX input is measured on the separate RX leg (layout/pex/README.md).
Vddio vddio 0 dc 1.2

* -- drive: Ih sinks from the high-driving pad, Il sources into the low one --
Xtx_h vddio vddio pad_h 0 vddio vddio 0 aib_io_tx
Ih pad_h 0 dc 0
Xtx_l 0 vddio pad_l 0 vddio vddio 0 aib_io_tx
Il vddio pad_l dc 0

* -- tristated pin: controls as fractions of VDDIO, so one request tracks every
* supply corner. Default state: output disabled, DIN low, PUN high, PD low.
* Substrate reference for the T-24 reading, supplementary to the RX pin's: as
* in the RX bench, Vvsubs holds the extraction's vsubs at bench VSS at AC, so
* the reading is the pin's and not the bench's (#551).
Vvsubs vsubs 0 DC 0
Voef oef 0 dc 0
Vdinf dinf 0 dc 0
Vpunf punf 0 dc 1
Vpdf pdf 0 dc 0
Boe oe_p 0 V=v(oef)*v(vddio)
Bdin din_p 0 V=v(dinf)*v(vddio)
Bpun pun_p 0 V=v(punf)*v(vddio)
Bpd pd_p 0 V=v(pdf)*v(vddio)
Vpf pf 0 dc 0
Bpin pb 0 V=v(pf)*v(vddio)
Vacp pad_p pb dc 0 ac 0
Xtx_p din_p oe_p pad_p pd_p pun_p vddio 0 aib_io_tx
""",
    },
    "aib_io_rx": {
        "sources": {"Vpf", "Vacp.ac", "Vfr"},
        "rows": ["T-07", "T-11", "T-24"],
        "body": """\
* T-07 / T-24 on the tristated RX pad and T-11 receiver hysteresis, on one
* `aib_io_rx` instance per sub-bench. The drawn RX cell contains the pad/ESD
* structure and takes its input on PADI, behind the ESD series resistor, so the
* pad node here is the bond pad -- sim/dc-static/tb_rx_hyst.cir drove the
* receiver input directly, with no ESD in front of it.
Vddio vddio 0 dc 1.2

* -- tristated pin: the pad is forced through the zero-volt series source Vacp,
* whose current is the pin current and which carries the AC stimulus.
* Substrate reference: the extraction returns its ground capacitors through the
* global net vsubs, which its own 1e12 ohm tie holds at DC only. Vvsubs holds
* it at bench VSS at AC as well, so the pin capacitance is the pad's own and
* does not depend on what else in the bench shares vsubs (#551).
Vvsubs vsubs 0 DC 0
Vpf pf 0 dc 0
Bpin pb 0 V=v(pf)*v(vddio)
Vacp pad_p pb dc 0 ac 0
Xrx_p dout_p pad_p vddio 0 aib_io_rx

* -- hysteresis: the pad is swept as a fraction of VDDIO, up and then down;
* dnorm is the receiver output normalised to VDDIO so the 50 % crossing is a
* literal level in every supply corner.
Vfr fr 0 dc 0
Bpin_r pad_r 0 V=v(fr)*v(vddio)
Xrx_r dout_r pad_r vddio 0 aib_io_rx
Bdn dnorm 0 V=v(dout_r)/v(vddio)
""",
    },
    "aib_io_tx_clk": {
        "sources": {"Ih", "Il", "Ihb", "Ilb"},
        "rows": ["T-06", "T-08"],
        "body": """\
* T-06 / T-08 on the drawn forwarded-clock TX pair `aib_io_tx_clk`: two abutted
* `aib_io_tx` units sharing OE/PUN/PD and the VDDIO/VSS rails (unit A / PAD is
* CLK driven by DIN; unit B / PAD$1 is CLKB driven by DIN$1). Two instances
* exercise both pins on both rails in complementary differential drive:
* Xclk_a drives CLK (PAD) high and CLKB (PAD$1) low; Xclk_b drives CLKB high
* and CLK low.
Vddio vddio 0 dc 1.2

* -- polarity A: CLK (PAD) pull-up (pad_h), CLKB (PAD$1) pull-down (pad_l) --
Xclk_a vddio 0 vddio pad_h pad_l 0 vddio vddio 0 aib_io_tx_clk
Ih pad_h 0 dc 0
Il vddio pad_l dc 0

* -- polarity B: CLKB (PAD$1) pull-up (pad_hb), CLK (PAD) pull-down (pad_lb) --
Xclk_b 0 vddio vddio pad_lb pad_hb 0 vddio vddio 0 aib_io_tx_clk
Ihb pad_hb 0 dc 0
Ilb vddio pad_lb dc 0
""",
    },
}


# What each item 5 dc-static measurement needs the bench to provide, so a leg
# that cannot provide it drops the measurement instead of reporting a number
# taken on a circuit that does not implement the row. The TX cell has the
# driver and the weak pulls; the RX cell has neither, and only it has a
# receiver to sweep. Every name here is a key of dc.DC_STEPS / dc.DC_TOP: a
# measurement that is renamed or added upstream and not listed is an error, not
# a silent drop (see `_requires`).
MEASUREMENT_NEEDS = {
    "t06_voh_droop_v": {"Ih"},        # the high-driving pad
    "t06_vol_v": {"Il"},              # the low-driving pad
    "t08_rout_up_ohm": {"Ih"},
    "t08_rout_dn_ohm": {"Il"},
    "t07_t28_ipin_a": {"Vpf"},        # pin current through Vacp at a forced pad
    "t24_cpin_ff": {"Vacp.ac"},
    "t28_rpu_ohm": {"Vpunf"},         # needs a weak pull-up to switch on
    "t28_rpd_ohm": {"Vpdf"},
    "vth_up": {"Vfr"},                # the receiver input sweep
    "vth_dn": {"Vfr"},
    "vddio_v": set(),
    "t11_hyst_mv": {"Vfr"},
}


def _requires(name: str) -> set:
    try:
        return MEASUREMENT_NEEDS[name]
    except KeyError:
        raise SystemExit(
            f"measurement {name!r} is in the item 5 dc-static set but not in "
            "MEASUREMENT_NEEDS: say which bench sources it needs before it can "
            "be split across the TX and RX legs") from None


def leg_steps(top: str) -> tuple:
    """(steps, top-level measurements) of the item 5 dc-static set this leg carries.

    A measurement survives when this bench provides every source it needs
    (MEASUREMENT_NEEDS); a step survives when at least one of its measurements
    does, with its `alter` narrowed to the sources that exist here. So the RX leg
    keeps T-07 and T-24 at the three pad biases -- whose alter entries only
    restated a "pulls off" default the RX cell has no pulls to need -- and drops
    the two weak-pull steps outright rather than reporting the default state
    under a T-28 name. Importing the steps from gen_dc_static.py instead of
    restating them is what makes a change to the item 5 set a --check failure
    here.
    """
    have = LEGS[top]["sources"]
    steps = []
    # One meter serves leakage and capacitance on each extracted top. Disable
    # the TX pulls for its AC steps; the RX leg filters out the absent controls.
    for s in dc.dc_steps("Vacp", {"Vpunf": 1, "Vpdf": 0}, [dc.IPIN]):
        # A `dc` step sweeps a named source; without it the step cannot run at
        # all, however measurable its measurements look on their own (the TX leg
        # has no Vfr, so `rx_up` goes even though `vddio_v` needs nothing).
        if s["analysis"]["kind"] == "dc":
            sweep = s["analysis"].get("args", "").split()
            if not sweep or sweep[0] not in have:
                continue
        kept = [m for m in s["measurements"] if _requires(m["name"]) <= have]
        if not kept:
            continue
        steps.append({**s,
                      "alter": {k: v for k, v in s["alter"].items() if k in have},
                      "measurements": kept})
    if {"Ihb", "Ilb"} <= have:
        for base_name in ("drv_nl", "drv_ld"):
            src = next(s for s in steps if s["name"] == base_name)
            steps.append({
                **src,
                "name": f"{base_name}_b",
                "alter": {f"{k}b": v for k, v in src["alter"].items()},
                "measurements": [
                    {**m, "expr": m["expr"].replace("pad_h", "pad_hb").replace("pad_l", "pad_lb")}
                    for m in src["measurements"]
                ],
            })
    names = {(s["name"], m["name"]) for s in steps for m in s["measurements"]}
    tops = [m for m in dc.DC_TOP
            if _requires(m["name"]) <= have
            and all(tuple(ref.split(".", 1)) in names for ref in _step_refs(m["expr"]))]
    return steps, tops


def _step_refs(expr: str) -> list:
    """`step.measurement` references in a top-level measurement expression."""
    out, tok = [], ""
    for ch in expr + " ":
        if ch.isalnum() or ch in "_.":
            tok += ch
        else:
            if "." in tok and not tok[0].isdigit():
                out.append(tok)
            tok = ""
    return out


def substrate_ties(text: str) -> list:
    """The cards of a bench body that hold `vsubs` (`V<name> vsubs ...`), comments aside."""
    return [ln.strip() for ln in text.splitlines()
            if len(ln.split()) > 1 and ln.split()[0][0] in "Vv" and ln.split()[1] == "vsubs"]


def bench_text(top: str, dut: str = None) -> str:
    """One bench body: the single DUT `.include`, then this leg's stimulus.

    The `.include` is emitted here, never written into LEGS[...]["body"], so
    there is exactly one of them in every generated bench by construction --
    the rule `klt pex` hard-errors on (two or more, and it cannot tell which is
    the DUT) and the whole reason the item 5 benches cannot be handed to it.
    It is the line `klt pex` re-points at the extracted netlist.

    The substrate reference is checked the same way: a leg that reads T-24
    states exactly the one SUBSTRATE_TIE card, and no bench states another
    card on `vsubs`.
    """
    body = LEGS[top]["body"] if top in LEGS else link_body(top) if top in LINKS else column_body()
    head, _, rest = body.partition("\n\n")
    # Line-anchored, like klt's own: the inlined channel model's header quotes an
    # `.include` inside a comment, which is no directive.
    if any(ln.strip().lower().startswith((".include", ".inc ")) for ln in body.splitlines()):
        raise SystemExit(f"{top}: the bench body must not carry its own .include")
    ties = substrate_ties(body)
    wants = top in LEGS and "T-24" in LEGS[top]["rows"]
    allowed = ([SUBSTRATE_TIE],) if wants else ([], [SUBSTRATE_TIE])
    if ties not in allowed:
        raise SystemExit(f"{top}: substrate tie cards {ties}, but a leg that reads T-24 "
                         f"states exactly one {SUBSTRATE_TIE!r} and no bench states any other")
    return f'{head}\n.include "{dut or top + ".dut.spice"}"\n\n{rest}'


# --- the link legs: both ends of a link extracted in one run --------------------
# `--top` is repeatable since klt 0.10.0 (2AMLogic/klayout-tools#5494): each named
# cell is extracted on its own and the extractions are concatenated into the one
# netlist the bench's DUT `.include` is re-pointed at. A link bench -- TX, declared
# channel and RX in one netlist -- therefore runs with both ends extracted, which
# the one-top pin legs could not do (layout/pex/README.md, "One extracted top per
# run"). Three rules of that mode shape these files:
#
#   1. the one DUT file, link.dut.spice, declares a `.subckt` for every --top;
#   2. content both legs need is inlined into the bench body, never folded into
#      the DUT (which the extracted side replaces): the declared channel --
#      spec/channel/channel_rc.cir and sim/harness/channel_link.inc, inlined
#      verbatim, so no second channel is defined here -- and the family's own
#      stimulus, the text its generator writes;
#   3. one `--pins` set serves every top (`link_pins`).
#
# Each body is the family's schematic link bench with every cell swapped for the
# drawn cell that holds it: aib_tx_data + aib_pad_esd -> aib_io_tx, aib_pad_esd +
# aib_rx_data -> aib_io_rx, and the clock pair aib_tx_clk / aib_rx_clk -> the drawn
# pair cells. Supplies, stimulus and probes are those of the schematic bench. The
# request is the family builder's own (corner grid, analysis, measurement names,
# limits, T-01's reference stimulus), never restated.
LINK_DUT = "link.dut.spice"
CHANNEL_MODEL = ("spec/channel/channel_rc.cir", "sim/harness/channel_link.inc")
# run_pex.sh delta submits each leg with the cap the fleet's rule gives for its request's
# timeout_s: floor((3600 - 120) / timeout_s), over the FLEET_JOB_* pair sim/gen_common.py
# owns. So each link leg states how many corners share a job, and its timeout is the
# largest that still packs them. A job's own elapsed time bounds every corner in it,
# and the fleet's 8-core instances run that many at once. At 3 per job the slowest of the 15
# extracted jobs took (records/20261227T232055Z and records/20261228T134223Z,
# environment.remote.fleet[].elapsed_seconds):
#   channel_eye  327 s, so 6 per job at 580 s: 8 jobs a side (was 15)
#   clock_path    96 s, so 15 per job at 232 s: 3 jobs a side (was 15)
#   column_skew  941 s, so it stays at 3 per job at 1160 s: 15 jobs a side
# Every job needs its own admission against the fleet's shared vCPU budget, and on a
# contended fleet that wait, not the simulation, sets how long a campaign takes (#713).
# Each family's number is its LINKS row's `units_per_job`.
COLUMN_UNITS_PER_JOB = 3


def link_timeout_s(units_per_job: int) -> int:
    return ((gen_common.FLEET_JOB_CEILING_S - gen_common.FLEET_JOB_OVERHEAD_S)
            // units_per_job)


# The pin legs run the dc-static requests with their own 60 s timeout, which the same
# rule packs 58 to a job: run_pex.sh derives each leg's cap from its request's timeout_s,
# so a pin leg's whole PVT-FULL grid is one job per side, as sim/dc-static/run_dc_static.sh
# submits the schematic request (1.10-1.76 s per corner on the fleet,
# sim/dc-static/records/20261231T193431Z). At 3 per job a pin leg was 15
# jobs per side: 90 admissions against the fleet's shared vCPU budget for the three legs,
# where 6 carry the same 270 units (#713).
# Shards in flight at once per side of a link leg (klt's batch.max_concurrent_jobs).
# Unset, the 15 shards of a side all hold a launch reservation against the fleet's
# shared vCPU budget at one time and draw on ONE capacity_wait_s deadline from the
# start of the run, so on a contended fleet the later shards are lost_shard before
# any launch is admitted (2026-12-24, 12-25 and 12-27, layout/pex/README.md). Under a
# cap below the shard count each shard's wait starts with its own launch, so a shard
# waits out the whole capacity_wait_s whatever came before it, and the leg holds at
# most this many reservations. sim/mc/gen_mc.py states the same field for T-16.
# clock_path has only 3 shards a side, so its cap is 2. PEX_MAX_JOBS paces one run lower.
LINK_MAX_CONCURRENT_JOBS = 6


def link_max_jobs(units_per_job: int) -> int:
    return min(LINK_MAX_CONCURRENT_JOBS, -(-45 // units_per_job) - 1)


LINKS = {
    "channel_eye": {
        "family": "channel-eye",
        "bench": "sim/channel-eye/tb_ch.cir",
        "builder": lambda: ce.request("ch"),
        "rows": ["T-01", "T-09", "T-15", "T-16", "T-18", "T-26"],
        "units_per_job": 6,
        "head": """\
* CH-3MM-RC with both ends drawn cells: sim/channel-eye/tb_ch.cir for `klt pex`
* (T1 item 7, analog). Four lanes as in tb_body.inc -- A data (PRBS-7), B its
* complement, C the forwarded clock, CB clkb -- each TX the drawn aib_io_tx and
* each data RX the drawn aib_io_rx, so the pad/ESD structure each lane made with
* two instances is the one inside the drawn cell. The clock pair is the drawn
* aib_io_tx_clk / aib_io_rx_clk: two units sharing OE/PUN/PD and the rails, which
* is how tb_body.inc's two lane_clk instances tied them, with the committed
* inverter receiver (#398) as there.
* Rows: T-01, T-09, T-15, T-16, T-18, T-26. Claim scope: CH, the declared channel
* at nominal kr = kc = 1 with its declared far-end load (ch_device_load = 0), so
* the receiver senses a copy of the pin and the RX cell's extraction does not load
* the channel. No TC (wire-bond) rows here.""",
        "body": """\
* Supplies: one source per block so the energy of each is separable; corners.supply_v
* sweeps them together. Nominal value only here, `klt sim` alters it per corner.
Vdd_atx vdd_atx 0 DC 1.2
Vdd_arx vdd_arx 0 DC 1.2
Vdd_btx vdd_btx 0 DC 1.2
Vdd_brx vdd_brx 0 DC 1.2
Vdd_ctx vdd_ctx 0 DC 1.2
Vdd_crx vdd_crx 0 DC 1.2

* Ideal full-rail drivers scaled by the TX supply (stimulus; their current is not counted).
Bda  da  0 V = v(pa)*v(vdd_atx)
Bdb  db  0 V = v(pb)*v(vdd_btx)
Bdcp dcp 0 V = v(pc)*v(vdd_ctx)
Bdcn dcn 0 V = v(pcb)*v(vdd_ctx)

* One data lane: OE tied high (driving), PUN high (off), PD low (off). DOUT carries
* a declared 5 fF load (an RTL flop input; no PDK or layout value behind it).
* txp is the channel's near end and rxp its far end, both the drawn cells' PAD.
.subckt lane din dout rxp vtx vrx
Xtx  din vtx txp 0 vtx vtx 0 aib_io_tx
Xlnk txp rxp 0 link
Xrx  dout rxp vrx 0 aib_io_rx
Cdout dout 0 5f
.ends lane

Xa  da  douta  rxa  vdd_atx vdd_arx lane
Xb  db  doutb  rxb  vdd_btx vdd_brx lane

* The clock pair: TX unit A (PAD) carries DIN and unit B (PAD$1) carries DIN$1;
* RX unit A (PAD) drives DOUT$1 and unit B (PAD$1) drives DOUT -- the LVS
* references' pairing. Lane C is clk, CB clkb.
Xtxc dcp dcn vdd_ctx txpc txpcb 0 vdd_ctx vdd_ctx 0 aib_io_tx_clk
Xlc  txpc rxc 0 link
Xlcb txpcb rxcb 0 link
Xrxc doutcn doutcp rxc rxcb vdd_crx 0 aib_io_rx_clk
Cdoutcp doutcp 0 5f
Cdoutcn doutcn 0 5f

* Zero-crossing probes (no loading): data minus RX mid-rail, clock quasi-differential.
Bdsa dsa  0 V = v(rxa) - 0.5*v(vdd_arx)
Bdsb dsb  0 V = v(rxb) - 0.5*v(vdd_brx)
Bcs  csig 0 V = v(rxc) - v(rxcb)""",
    },
    "clock_path": {
        "family": "clock-path",
        "bench": "sim/clock-path/tb_clock_path.cir",
        "builder": cp.request,
        "rows": ["T-17"],
        "units_per_job": 15,
        "head": """\
* CH-3MM-RC clock path with both ends drawn cells: sim/clock-path/tb_clock_path.cir
* for `klt pex` (T1 item 7, analog): aib_tx_clk -> pad ESD -> declared channel ->
* pad ESD -> aib_rx_clk, plus one data lane for the DDR timing of T-02. The clock
* pair is the drawn aib_io_tx_clk / aib_io_rx_clk (two units sharing OE/PUN/PD and
* the rails, the committed inverter receiver, #398) and the data lane the drawn
* aib_io_tx / aib_io_rx, so each pad/ESD structure is the one inside its drawn
* cell. Unit A (PAD) is the clk lane and unit B (PAD$1) clkb, the LVS references'
* pairing.
* Rows: T-17 (DCD at the TX output, the cell pad node); T-04 and T-02 are
* report-only. In the schematic bench rxc/rxcb are the receivers' PADI nodes,
* behind the ESD series resistor; a drawn cell keeps that node internal, so here
* they are the RX pad pins and the two T-04 `pin` levels read the pad.
* Claim scope: CH, nominal kr = kc = 1. No TC (wire-bond) rows here.""",
        "body": """\
Vdd_tx vdd_tx 0 DC 1.2
Vdd_rx vdd_rx 0 DC 1.2

* ideal full-rail drivers scaled by the TX supply; OE and PUN high (driving, weak pull-up off), PD low
Bckp ckp 0 V = v(pc)*v(vdd_tx)
Bckn ckn 0 V = (1-v(pc))*v(vdd_tx)
Bdd  dd_ 0 V = v(pd_)*v(vdd_tx)
Boe  oe  0 V = v(vdd_tx)

* clock pair: TX pads txpc/txpcb drive the channel, RX pads rxc/rxcb, RX outputs cko/ckbo
Xtxc ckp ckn oe txpc txpcb 0 oe vdd_tx 0 aib_io_tx_clk
Xlc  txpc rxc 0 link
Xlcb txpcb rxcb 0 link
Xrxc ckbo cko rxc rxcb vdd_rx 0 aib_io_rx_clk
* data lane, same cells and channel: TX pad txpd, RX pad rxpd, RX output ddo
Xtxd dd_ oe txpd 0 oe vdd_tx 0 aib_io_tx
Xld  txpd rxpd 0 link
Xrxd ddo rxpd vdd_rx 0 aib_io_rx
* declared 5 fF on each RX output (an RTL flop input; no PDK or layout value behind it)
Ccko  cko  0 5f
Cckbo ckbo 0 5f
Cddo  ddo  0 5f

* zero-crossing probes
Bdtc  dtc  0 V = v(txpc)  - 0.5*v(vdd_tx)
Bdtcb dtcb 0 V = v(txpcb) - 0.5*v(vdd_tx)
Bcsp  csp  0 V = v(rxc) - v(rxcb)
Bdxp  dxp  0 V = v(rxc) - 0.5*v(vdd_rx)
Bcso  cso  0 V = v(cko) - v(ckbo)
Bdxo  dxo  0 V = v(cko) - 0.5*v(vdd_rx)
Bcsd  csd  0 V = v(ckp) - v(ckn)
Bdd0  ddo0 0 V = v(ddo) - 0.5*v(vdd_rx)""",
    },
}


def _inlined(rel: str) -> str:
    """A committed netlist file's text, behind the comment line that names and pins it."""
    p = ROOT / rel
    return (f"* ---- {rel}, inlined verbatim "
            f"(sha256:{hashlib.sha256(p.read_bytes()).hexdigest()}) ----\n" + p.read_text())


# --- the T-15 column-skew leg: the 24 drawn slots on their composed rails -----------------
# Item 6's T-15 bound is a conditional extrapolation over lane delays on ideal rails; the
# skew the shared VDDIO/VSS rails add across the physical column is the part DR-0038
# declares not covered (#541). Under the pin no extraction of the assembled column yields
# a usable rail (layout/pex/README.md, "The T-15 column-skew bench"), so the rail is
# composed here from the drawn strip and the TopMetal1 strap over it (#609), and the cells
# are the four drawn ones a link leg extracts, one instance per slot -- the multi-top rules
# of a link leg (LINK_DUT, link_pins). The plan (slot order, pitch, both widths, both sheet
# resistances) is measured on the stream by column_rail_probe.py --write-plan: this
# generator runs without klayout.
COLUMN = "column_skew"
COLUMN_PLAN = "column_plan.json"
COLUMN_ROWS = ["T-15"]
COLUMN_SUPPLY = "vsup"
# sim/mc's single-edge bench: the channel card (ch_device_load = 1) and the two stimulus
# cards this leg carries verbatim -- one edge at 2 ns, 100 ps ramp, normalised 0..1 levels.
COLUMN_STIMULUS = "sim/mc/tb_t15_arr.cir"
COLUMN_STIM_CARDS = ("Vpa", "Vpb")
COLUMN_TRAN = "5p 6n 0 5p"            # 6 ns at a 5 ps step, the probe's deck
COLUMN_RAIL_WINDOW = "FROM=1.8n TO=4n"   # around the edge, where the rails move
# The feed as an analysis step: every tap is a resistor, and a step sets each of the twelve
# to FEED_ON_OHM where it feeds the rail (1 mOhm: the probe's ideal feed) or FEED_OFF_OHM.
FEED_ON_OHM, FEED_OFF_OHM = 1e-3, 1e9
FEED_TAPS = ("end0", f"s{column.PAIR_SLOTS[0]}", "end1")   # every tap a feed may use


def column_wires(plan: dict) -> list:
    """The 24 wires in slot order, the clk | clkb pair as its two (plan JSON: a list of slots)."""
    return [w for s in plan["slots"] for w in s["wire"].split("|")]


FEED_SOURCE = {"VDDIO": COLUMN_SUPPLY, "VSS": "0"}   # where each rail is fed from: the supply, and ground


def feed_resistors(feed: str) -> dict:
    """{(net, side, tap): ohms} of the twelve feed resistors under `feed`: FEED_ON_OHM at a fed tap, FEED_OFF_OHM elsewhere.

    A VDDIO tap feeds from the supply, a VSS tap from ground (FEED_SOURCE), as the probe's
    zero-volt feed sources do.
    """
    return {(net, side, tap): FEED_ON_OHM if tap in column.feed_taps(feed) else FEED_OFF_OHM
            for net in FEED_SOURCE for side in ("tx", "rx") for tap in FEED_TAPS}


def column_feed_alter(feed: str) -> dict:
    """The `alter` of the twelve feed resistors under `feed`, by element name."""
    return {f"Rf_{net}_{side}_{tap}": ohm for (net, side, tap), ohm in feed_resistors(feed).items()}


def column_plan() -> dict:
    """benches/column_plan.json, refused when it is not the shipped stream's.

    The plan carries the stream's sha256, which is the one field this klayout-free
    generator can check: a stream that moved makes every generated file stale here, which
    is when the probe has to measure it again (`--write-plan`).
    """
    plan = json.loads((BENCHES / COLUMN_PLAN).read_text())
    stream = (HERE / EXTRACTION_LAYOUT).resolve()
    digest = hashlib.sha256(stream.read_bytes()).hexdigest()
    if plan.get("layout_sha256") != digest:
        raise SystemExit(f"{COLUMN_PLAN}: measured on a stream {str(plan.get('layout_sha256'))[:8]}..., "
                         f"but the shipped one is {digest[:8]}...; run column_rail_probe.py --write-plan")
    wires = column_wires(plan)
    if (sorted(wires) != sorted(column.WIRES) or len(plan["slots"]) != column.SLOTS - 1
            or len(wires) != len(column.WIRES)):
        raise SystemExit(f"{COLUMN_PLAN}: carries {len(plan['slots'])} attach points over {wires}, "
                         f"not the {column.SLOTS - 1} of the {len(column.WIRES)} wires of the column")
    return plan


def _stim_cards() -> list:
    """The cards COLUMN_STIM_CARDS of the committed single-edge bench, verbatim and in that order."""
    found = {}
    for ln in (ROOT / COLUMN_STIMULUS).read_text().splitlines():
        t = ln.split()
        if t and t[0] in COLUMN_STIM_CARDS:
            found[t[0]] = ln
    if sorted(found) != sorted(COLUMN_STIM_CARDS):
        raise SystemExit(f"{COLUMN_STIMULUS}: expected the cards {COLUMN_STIM_CARDS}, found {sorted(found)}")
    return [found[n] for n in COLUMN_STIM_CARDS]


def column_ladder(plan: dict, net: str) -> list:
    """[(node_a, node_b, ohms)] of `net`'s rail, column end to end, a node per cell pin
    (column_rail_probe.rail_ladder: the strip in parallel with the plan's strap)."""
    attach = {f"s{s['slot']}": s["attach_x_um"] for s in plan["slots"]}
    return column.rail_ladder(attach, plan["pitch_um"] * column.SLOTS,
                              plan["rail_width_um"], plan["metal3_sheet_ohm_sq"], column.plan_strap(plan, net))


def column_per_slot(plan: dict, net: str) -> float:
    """`net`'s rail between two slots, strip and strap in parallel (column_rail_probe.plan_ohm_per_slot)."""
    return column.plan_ohm_per_slot(plan, net)


def column_head(per_slot: dict) -> str:
    """What the bench is and every assumption it makes, as the head paragraph before the DUT `.include`."""
    rails = " and ".join(f"{net} {per_slot[net]:.4f}" for net in column.RAILS)
    return f"""\
* T-15 column skew with both ends drawn cells: the {column.SLOTS} slots of the I/O column on
* their rails, for `klt pex` (T1 item 6; the layout-dependent skew DR-0038 declares not
* covered). Each TX is the drawn aib_io_tx and each RX the drawn aib_io_rx, the clk | clkb
* pair the drawn aib_io_tx_clk / aib_io_rx_clk, in the slot order layout/gen_io_column.py
* draws (D0..D10, CLK|CLKB, D11..D19, SP0, SP1; benches/{COLUMN_PLAN}, measured on the
* stream). Between adjacent slots' rail pins sits the drawn rail, {rails} ohm per slot:
* the Metal3 strip in parallel with the TopMetal1 power strap over it
* (layout/gen_io_column.py, power_strap; #609), each at the deck's own sheet resistance,
* composed here because no extraction of the assembled column yields a usable rail under
* the pin (layout/pex/README.md, "The T-15 column-skew bench"). Every wire crosses the
* declared channel (ch_device_load = 1, as
* sim/mc's single-edge benches) to its receiver pad, with 5 fF on each receiver output, and
* switches at 2 ns with a 100 ps ramp between ground and the supply. The request's steps
* set where the rails are fed (one end, the centre, both ends; {FEED_ON_OHM:g} ohm, the
* probe's ideal feed) and which way each wire switches (all rise, all fall, alternate: CLK
* follows D0, CLKB switches opposite to CLK, SP0 follows D0 and SP1 follows D1). A lane
* arrives when its RX pad crosses its own receiver's mid-rail; T-15 is graded on the latest
* minus the earliest arrival over the 20 data lanes, which exceeds the pair limit exactly
* when some pair of lanes does. Row: T-15. No TC (wire-bond) rows here."""


def column_body() -> str:
    """The column bench body without its DUT `.include`: head, the declared channel, then the column."""
    plan = column_plan()
    per_slot = {net: column_per_slot(plan, net) for net in column.RAILS}
    wires = column_wires(plan)

    def din_of(wire: str) -> str:
        return f"din_{wire.lower()}"

    L = ["* Supplies: one ideal source for every cell of both columns and for the feeds; corners.supply_v sweeps it.",
         "Vsup vsup 0 DC 1.2", "",
         "* full-rail drivers scaled by the supply (stimulus; their current is not counted)",
         "Bd_up d_up 0 V = v(pa)*v(vsup)", "Bd_dn d_dn 0 V = v(pb)*v(vsup)",
         "* the substrate at AC ground, as layout/pex/README.md notes for an extracted netlist",
         "Vvsubs vsubs 0 DC 0", "",
         "* One polarity control per TX wire, set by the request's steps: 1 switches with the",
         "* rising edge, 0 with the falling one. The netlist defaults are the first step's."]
    for w in wires:
        L += [f"Vpol_{w.lower()} pol_{w.lower()} 0 DC {column.polarities('all_rise')[w]}",
              f"Bdin_{w.lower()} din_{w.lower()} 0 V = v(pol_{w.lower()})*v(d_up) + (1-v(pol_{w.lower()}))*v(d_dn)"]
    L.append("")
    for net in column.RAILS:
        L.append(f"* the {net} rail of each column: the drawn Metal3 strip in parallel with its TopMetal1 "
                 f"strap, {per_slot[net]:.6g} ohm per slot, a node per cell pin")
        for side in ("tx", "rx"):
            L += [f"R{net}_{side}_{a}_{b} {net}_{side}_{a} {net}_{side}_{b} {ohm:.10g}"
                  for a, b, ohm in column_ladder(plan, net)]
    L += ["", f"* the feeds: one resistor per tap, {FEED_ON_OHM:g} ohm where a step feeds the rail "
              f"and {FEED_OFF_OHM:g} ohm where it does not (netlist defaults: the one-end feed)"]
    L += [f"Rf_{net}_{side}_{tap} {FEED_SOURCE[net]} {net}_{side}_{tap} {_ohms(ohm)}"
          for (net, side, tap), ohm in feed_resistors("end").items()]
    L += ["", "* the cells and their channels; 5 fF on each receiver output (an RTL flop input; "
              "no PDK or layout value behind it)"]
    for s in plan["slots"]:
        slot, wire = s["slot"], s["wire"]
        for side in ("tx", "rx"):
            cell, bind = column.cell_bindings("all_rise", slot, wire, side, din_of)
            L.append(f"X{side}{slot} " + " ".join(bind[p] for p in ref_pins(cell)) + f" {cell}")
    # One channel and one load per wire, the pair cell's two included.
    L += [card for slot in range(column.SLOTS)
          for card in (f"Xlnk{slot} txp{slot} rxp{slot} 0 link", f"Cdout{slot} dout{slot} 0 5f")]
    L.append("* zero-crossing probes against each lane's own receiver supplies")
    L += [f"Bds{lane} ds{lane} 0 V = v(rxp{slot})-0.5*(v(VDDIO_rx_s{slot})+v(VSS_rx_s{slot}))"
          for lane, slot in sorted(column.lane_slots({s["slot"]: s["wire"] for s in plan["slots"]}).items())]
    model, link = CHANNEL_MODEL
    return (column_head(per_slot) + "\n\n"
            + _inlined(model) + _channel_param(COLUMN_STIMULUS) + _inlined(link)
            + "* ---- the single-edge stimulus of " + COLUMN_STIMULUS + ", its cards verbatim ----\n"
            + "\n".join(_stim_cards()) + "\n\n" + "\n".join(L) + "\n")


def _ohms(value: float) -> str:
    """A resistance as ngspice reads it without a scale suffix: 0.001, 1e9."""
    return f"{value:g}".replace("e+0", "e")


def column_step(feed: str, pattern: str) -> str:
    return f"{feed}_{pattern}"


def t15_limits() -> dict:
    """The channel-eye family's T-15 limits, read from its own measurement list, never restated."""
    limits = {json.dumps(m["limits"], sort_keys=True)
              for m in ce.measurements("ch") if m.get("spec_row") == "T-15"}
    if len(limits) != 1:
        raise SystemExit(f"the channel-eye family's T-15 measurements carry {len(limits)} different "
                         "limits sets; the column leg cannot import one of them")
    return json.loads(limits.pop())


def column_steps() -> list:
    """One transient per (feed, pattern).

    Every step sets all twelve feed resistors and all twenty-four polarity controls and
    resets the circuit first, so each transient starts from its own operating point and is
    fully determined by the corner's supply and its own `alter`. Without the reset a later
    step inherits the previous transient's solver state, and its crossings go missing.
    """
    plan = column_plan()
    wires = column_wires(plan)
    far = column.lane_slots({s["slot"]: s["wire"] for s in plan["slots"]})[column.DATA_LANES - 1]
    steps = []
    for feed in column.FEEDS:
        for pattern in column.PATTERNS:
            pol = column.polarities(pattern)
            meas = [{"name": f"t_d{lane}", "unit": "s",
                     "spice": f".meas tran t_d{lane} WHEN v(ds{lane})=0 {column.stimulus(pattern, lane)[1]}=1"}
                    for lane in range(column.DATA_LANES)]
            meas += [{"name": "vddio_min_d19", "unit": "V",
                      "spice": f".meas tran vddio_min_d19 MIN v(VDDIO_tx_s{far}) {COLUMN_RAIL_WINDOW}"},
                     {"name": "vss_max_d19", "unit": "V",
                      "spice": f".meas tran vss_max_d19 MAX v(VSS_tx_s{far}) {COLUMN_RAIL_WINDOW}"}]
            steps.append({"name": column_step(feed, pattern),
                          "analysis": {"kind": "tran", "args": COLUMN_TRAN},
                          "reset": True,
                          "alter": {**column_feed_alter(feed), **{f"Vpol_{w.lower()}": pol[w] for w in wires}},
                          "measurements": meas})
    return steps


def column_measurements() -> list:
    """T-15 per step: the latest minus the earliest data-lane arrival, graded at the family's limits."""
    out = []
    for feed in column.FEEDS:
        for pattern in column.PATTERNS:
            s = column_step(feed, pattern)
            t = [f"{s}.t_d{lane}" for lane in range(column.DATA_LANES)]
            hi, lo = gen_common.balanced_extreme("max", t), gen_common.balanced_extreme("min", t)
            out.append({"name": f"t15_column_{s}", "unit": "s", "spec_row": "T-15",
                        "expr": f"{hi} - {lo}", "limits": t15_limits()})
    return out


def column_request() -> dict:
    """The `klt sim` request of the column leg: PVT-FULL on one supply, nine steps, nine graded spreads."""
    return {"engine": "ngspice",
            "models": {"pdk": "ihp-sg13g2", "lib": pvt_full.LIB_MOS},
            "netlist": f"tb_link_{COLUMN}.cir",
            "backend": "batch",
            "corners": pvt_full.corners((COLUMN_SUPPLY,)),
            "analysis_steps": column_steps(),
            "measurements": column_measurements(),
            # No fail_on_diagnostic here, as in the link legs: on the extracted netlist a
            # step's operating point now and then needs a second homotopy after "Dynamic
            # gmin stepping failed" and recovers, and grading that nonconvergence would
            # mark a corner inconclusive whose crossings are all present.
            "options": {"osdi_preload": pvt_full.osdi_preload(), "timeout_s": link_timeout_s(COLUMN_UNITS_PER_JOB)},
            # Paced like the family link legs (LINK_MAX_CONCURRENT_JOBS): unpaced, the
            # 2026-12-28 05:38Z submit launched 12 of 15 extracted shards and lost the
            # 13th's single 600 s wait to batch_no_capacity (#591).
            "batch": {"capacity_wait_s": dc.CAPACITY_WAIT_S,
                      "max_concurrent_jobs": link_max_jobs(COLUMN_UNITS_PER_JOB)}}


def _channel_param(bench: str) -> str:
    """The schematic link bench's channel `.param` card, read from it, not restated."""
    found = re.findall(r"^\.param ch_\S+.*$", (ROOT / bench).read_text(), re.M)
    if len(found) != 1:
        raise SystemExit(f"{bench}: expected one channel .param card, found {len(found)}")
    return found[0] + "\n"


def link_body(name: str) -> str:
    """A link bench body without its DUT `.include`: head, then the inlined channel."""
    spec = LINKS[name]
    stim = ce.stim_include() if name == "channel_eye" else cp.stim_include()
    model, link = CHANNEL_MODEL
    return (spec["head"] + "\n\n"
            + _inlined(model) + _channel_param(spec["bench"]) + _inlined(link)
            + "* ---- the family's stimulus, the text its generator writes ----\n" + stim
            + "\n" + spec["body"])


def link_dut_text() -> str:
    """The one schematic DUT every link bench includes: a `.subckt` per drawn cell."""
    lines = [
        "* Generated by layout/pex/gen_pex_benches.py -- DO NOT EDIT BY HAND.",
        "* Schematic assembly of every drawn I/O cell for the link legs of `klt pex`",
        "* (T1 item 7, analog). `--top` is repeatable, and the one netlist those tops",
        "* extract into replaces this file on the extracted side, so every cell the",
        "* bench instantiates is declared here. Pin order from layout/lvs/<top>.ref.spice.",
        "* The archived LVS matches used the earlier antenna-diode reference",
        "* (see layout/lvs/README.md). Built from the item 1 netlists, whose text is",
        "* inlined verbatim below:",
    ]
    lines += source_lines(EXTRACT_TOPS)
    for top in EXTRACT_TOPS:
        lines += [f"* cell {top}"] + subckt_block(top)
    return "\n".join(lines) + "\n" + source_text(EXTRACT_TOPS)


def link_pins() -> list:
    """One `--pins` list for every drawn cell, in an order each `.SUBCKT` header keeps.

    A multi-top run takes one `--pins` set for all its tops, so the list holds
    every cell's pins and, filtered to one cell's own pins, reads in that cell's
    LVS reference order -- the order `klt pex` compares (pin_order_mismatch). It
    is the common supersequence a greedy merge finds, verified against every
    reference before it is written.
    """
    pins = []
    for top in EXTRACT_TOPS:
        ref = ref_pins(top)
        for i, p in enumerate(ref):
            if p in pins:
                continue
            placed = [pins.index(q) for q in ref[i + 1:] if q in pins]
            pins.insert(placed[0] if placed else len(pins), p)
    for top in EXTRACT_TOPS:
        ref = ref_pins(top)
        if [p for p in pins if p in ref] != ref:
            raise SystemExit(f"link_pins: {top}'s pin order {ref} is not kept by {pins}")
    return pins


def link_request(name: str) -> dict:
    """The family's own `klt sim` request, re-pointed at the link bench.

    Everything but `netlist` comes from the family builder: corner grid,
    analysis, measurement names, limits and T-01's reference stimulus, so a
    change under sim/ is a --check failure here. Only `timeout_s` is replaced,
    for the fleet packing rule (link_timeout_s),
    and the `batch` block states the capacity wait and the shard pacing
    (LINK_MAX_CONCURRENT_JOBS).
    """
    spec = LINKS[name]
    r = spec["builder"]()
    r["netlist"] = f"tb_link_{name}.cir"
    r["options"] = dict(r["options"], timeout_s=link_timeout_s(spec["units_per_job"]))
    # Key position follows the committed request, which records/20261227T232055Z pins by
    # sha256: the clock-path builder has always carried a `batch` block (updated in place),
    # while the channel-eye builder gained one in #591, after that record pinned this
    # request with the block last, so there it is re-appended rather than moved.
    if name == "channel_eye":
        r.pop("batch", None)
    r["batch"] = {"capacity_wait_s": dc.CAPACITY_WAIT_S,
                  "max_concurrent_jobs": link_max_jobs(spec["units_per_job"])}
    return r


def request(top: str) -> dict:
    """The `klt sim` request `klt pex` re-runs against both netlists.

    Only the bench name and this leg's subset of the item 5 steps and top-level
    measurements are stated here. The envelope -- model staging, the
    nonconvergence diagnostic policy, timeout, artifact retention, OSDI preload
    and batch routing -- is `dc.request`'s own, so a corner is graded under the
    same policy here as under 5.analog, and a change to that policy is made
    once. `tops or None` keeps the `measurements` key out of a leg that carries
    no top-level measurement (both TX legs).

    `osdi_preload` keeps the portable `$PDK_ROOT/...` spelling every committed
    request under sim/ uses. Per layout/pex/README.md, defect 1
    (2AMLogic/klayout-tools#5492), `klt pex` drops `options.osdi_preload` from
    the decks it drives when no backend is named: it resolves one from
    `$KLT_SIM_BACKEND` and then still runs the local ngspice. This request
    always states its `backend` (`dc.request` sets it, and
    test_pex_benches.py checks it on every leg), so the campaign never takes
    that path; no absolute-path copy is committed here and none is rewritten
    at run time.
    """
    steps, tops = leg_steps(top)
    return dc.request(f"tb_dc_static_{top}.cir", steps, top=tops or None)


def files() -> dict:
    """-> {path relative to layout/pex/: text}."""
    out = {}
    for top in LEGS:
        out[f"benches/{top}.dut.spice"] = dut_text(top)
        out[f"benches/tb_dc_static_{top}.cir"] = bench_text(top)
        out[f"benches/request_dc_static_{top}.json"] = (
            json.dumps(request(top), indent=2) + "\n")
    out[f"benches/{LINK_DUT}"] = link_dut_text()
    for name in LINKS:
        out[f"benches/tb_link_{name}.cir"] = bench_text(name, LINK_DUT)
        out[f"benches/request_link_{name}.json"] = (
            json.dumps(link_request(name), indent=2) + "\n")
    # The T-15 column-skew leg: the same four drawn cells and the one link DUT, so it is a
    # `links` entry run_pex.sh extracts like a link leg.
    out[f"benches/tb_link_{COLUMN}.cir"] = bench_text(COLUMN, LINK_DUT)
    out[f"benches/request_link_{COLUMN}.json"] = (
        json.dumps(column_request(), indent=2) + "\n")
    # The extraction arguments, in one machine-readable place: run_pex.sh reads
    # them so the committed record and the script cannot disagree about which
    # pins, label layers or tops a run used.
    out["benches/extraction.json"] = json.dumps(
        {"layout": EXTRACTION_LAYOUT,
         "deck": "sg13g2",
         "pdk": "ihp-sg13g2",
         "label_layers": LABEL_LAYERS,
         "tops": {t: {"pins": ref_pins(t),
                      "rows": LEGS[t]["rows"] if t in LEGS else []}
                  for t in EXTRACT_TOPS},
         # The link legs: every drawn cell in one multi-top run, one --pins set.
         "links": {**{name: {"tops": EXTRACT_TOPS, "pins": link_pins(),
                             "rows": spec["rows"]}
                    for name, spec in LINKS.items()},
                   COLUMN: {"tops": EXTRACT_TOPS, "pins": link_pins(), "rows": COLUMN_ROWS}}},
        indent=2) + "\n"
    return out


def main() -> int:
    return gen_common.write_or_check(files(), base=HERE,
                                     description=__doc__.splitlines()[0])


if __name__ == "__main__":
    sys.exit(main())
