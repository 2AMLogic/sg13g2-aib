#!/usr/bin/env python3
"""Write (or --check) the assembled I/O-cell reference netlists for `klt lvs` (T1 item 4, analog).

The item 1 netlists in design/ are per-block subcircuits (aib_pad_esd, aib_tx_data, aib_rx_data,
and the clk/clkb pairs). The layout cells are assembled (pad + ESD + driver or receiver), so no
single item 1 subckt is the LVS reference. This script composes the existing subckts, flattens
them and writes `klt lvs` plain-element SPICE, one file per layout cell. Nothing is edited by
hand and design/*.spice is read only; each output carries the sha256 of every source it was
built from, and --check fails if the committed files differ from a fresh build.

The negative controls in neg/ are written here too (see `neg`): each is a copy of a source with
exactly one seeded defect, so it must differ from that source in that line and nothing else.
They were hand-copied and rebuilt by hand on every regeneration until #202; deriving them keeps
them in step with a source that moves.

Assembly (mirrors layout/README.md "Assembly choice"): the bond pad is the PAD of aib_pad_esd.
TX: driver output on PAD, PADI left on the secondary diodes and Mn2 only. RX: receiver input
on PADI, behind the series resistor.

The analog references use the SG13G2 PDK runset dialect. MOS widths are
per finger (the design netlists give total width), rppd has three terminals,
and each diodevdd_2kv is one three-terminal device (B E C). The positive
control pdk_diodevdd_2kv.ref.spice uses the same card for XDp1 alone.

From the repo root:
    python3 -I layout/lvs/gen_reference.py [--check]
"""
import hashlib
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "sim"))
sys.path.insert(0, os.path.join(ROOT, "layout"))
import gen_common  # noqa: E402  (write_or_check and the seeded-defect substitution)
from gen_io_column import L1_CAP_L, L1_CAP_W  # noqa: E402  (the L1 compensation capacitor's drawn size)
DESIGN = os.path.join(ROOT, "design")
OUT = os.path.join(ROOT, "layout", "lvs")
PNR_V = os.path.join(ROOT, "layout", "pnr", ".klt", "place-and-route", "aib_channel_dir.v")
SOURCES = ["aib_pad_esd", "aib_tx_data", "aib_rx_data", "aib_rx_inv", "aib_tx_clk", "aib_rx_clk"]
CLK_DIN = ("DIN", "DIN$1")      # the DIN label that shares a unit with PAD, PAD$1 in the drawn tx pair
CLK_DOUT = ("DOUT$1", "DOUT")    # same for the rx pair
SUFFIX = {"f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3}


def val(s):
    m = re.fullmatch(r"([0-9.]+(?:e[-+]?\d+)?)([fpnumk]?)", s.strip().lower())
    return float(m.group(1)) * SUFFIX.get(m.group(2), 1.0)


def um(x):
    return f"{x * 1e6:.6g}U"


def parse(path):
    """-> {subckt: (pins, [(inst, nodes, model, params)])}; the X-lines of an xschem netlist."""
    subs, cur = {}, None
    for line in open(path):
        line = line.strip()
        if line.lower().startswith(".subckt"):
            t = line.split()
            cur = (t[1], t[2:], [])
        elif line.lower().startswith(".ends"):
            subs[cur[0]] = (cur[1], cur[2])
            cur = None
        elif cur and line.startswith("X"):
            t = line.split()
            kv = dict(x.split("=", 1) for x in t[1:] if "=" in x)
            pos = [x for x in t[1:] if "=" not in x]
            cur[2].append((t[0][1:], pos[:-1], pos[-1], kv))
    return subs


def load():
    subs = {}
    for n in SOURCES:
        subs.update(parse(os.path.join(DESIGN, n + ".spice")))
    return subs


def rppd_ohms(w, l):
    # SG13G2 rppd symbol value with b = 0, m = 1: end term + 260 ohm/sq body, width-corrected.
    return 70.0e-6 / w + 260.0 * l / (w + 6.0e-9)


def device(path, model, nodes, p):
    name = path.replace("/", "_")
    if model in ("sg13_lv_nmos", "sg13_lv_pmos"):
        d, g, s, b = nodes
        ng = int(p["ng"])
        wf = val(p["w"]) / ng                       # IHP models: w is the total, w/ng per finger
        return "\n".join(
            f"M{name}_f{i} {d} {g} {s} {b} {model} L={um(val(p['l']))} W={um(wf)}" for i in range(ng))
    if model == "rppd":
        a, b, sub = nodes
        w, l = val(p["w"]), val(p["l"])
        return f"R{name} {a} {b} {sub} rppd r={rppd_ohms(w, l):.1f} L={um(l)} W={um(w)}"
    if model in ("dantenna", "dpantenna"):
        a, c = nodes[:2]
        w, l = val(p["w"]), val(p["l"])
        return f"D{name} {a} {c} {model} A={w * l * 1e12:.6g}P P={um(2 * (w + l))}"
    if model == "diodevdd_2kv":
        vdd, pad, sub = nodes
        # custom_reader.lvs binds the three terminals of a diodev* card as B E C.
        return f"D{name} {vdd} {pad} {sub} diodevdd_2kv m={p['m']}"
    raise SystemExit(f"unsupported device model {model!r} at {path}")


def flatten(subs, top, conn, path=""):
    """Instantiate subckt `top` with its pins bound by `conn`; internal nets get a path prefix."""
    pins, insts = subs[top]
    netmap = dict(zip(pins, conn))
    out = []
    for inst, nodes, model, params in insts:
        def net(n):
            return netmap.get(n) or (n if n in ("0",) else (path + n))
        real = [net(n) for n in nodes]
        if model in subs:
            out += flatten(subs, model, real, path + inst + "/")
        else:
            out.append(device(path + inst, model, real, params))
    return out


def src_hashes():
    return [(n, hashlib.sha256(open(os.path.join(DESIGN, n + ".spice"), "rb").read()).hexdigest())
            for n in SOURCES]


def cell(subs, name, pins, parts, extra=()):
    """parts: [(label, subckt, {pin: net})]; the label keeps instance and internal net names unique.
    `extra` are plain-element lines that stand beside the parts, after them."""
    lines = ["* Generated by layout/lvs/gen_reference.py -- DO NOT EDIT BY HAND.",
             "* SG13G2 PDK runset dialect; each pad diode is one physical diodevdd_2kv.",
             "* Plain-element form for `klt lvs`; flattened from the item 1 netlists:"]
    lines += [f"*   design/{n}.spice sha256:{h}" for n, h in src_hashes()]
    lines.append(f".SUBCKT {name} " + " ".join(pins))
    for label, sub, bind in parts:
        lines += flatten(subs, sub, [bind[p] for p in subs[sub][0]], label + "/")
    lines += list(extra)
    lines.append(".ENDS")
    return "\n".join(lines) + "\n"


def control(subs):
    """The positive control for the PDK primitive: aib_pad_esd's XDp1 alone, its own nodes as the
    top pins, in the PDK's LVS dialect. It is compared on layout/lvs/pdk_diodevdd_2kv.ctl.gds with
    engine klayout-runset (README, "DR-0031")."""
    inst, nodes, model, params = next(i for i in subs["aib_pad_esd"][1] if i[0] == "Dp1")
    lines = ["* Generated by layout/lvs/gen_reference.py -- DO NOT EDIT BY HAND.",
             "* Positive control for the PDK diodevdd_2kv primitive (#523, DR-0031 item 4.analog):",
             "* design/aib_pad_esd.spice's XDp1 alone, in the PDK's own LVS dialect (one",
             "* three-terminal device, B E C), for engine klayout-runset on pdk_diodevdd_2kv.ctl.gds.",
             "* Built from the item 1 netlists:"]
    lines += [f"*   design/{n}.spice sha256:{h}" for n, h in src_hashes()]
    lines.append(".SUBCKT pdk_diodevdd_2kv " + " ".join(nodes))
    lines.append(device(inst, model, nodes, params))
    lines.append(".ENDS")
    return "\n".join(lines) + "\n"


def esd(k, pad, padi, protection="aib_pad_esd"):
    return (k + "esd", protection, dict(PAD=pad, PADI=padi, VDDIO="VDDIO", VSS="VSS"))


def tx(k, din, pad):
    return (k + "tx", "aib_tx_data", dict(DIN=din, OE="OE", PUN="PUN", PD="PD", PAD=pad,
                                          VDDIO="VDDIO", VSS="VSS"))


def rx(k, pad, dout):
    return (k + "rx", "aib_rx_data", dict(PAD=pad, DOUT=dout, VDDIO="VDDIO", VSS="VSS"))


def inv(k, pad, dout):
    # the #398 receive split: the clock legs keep the committed inverter receiver
    return (k + "inv", "aib_rx_inv", dict(PAD=pad, DOUT=dout, VDDIO="VDDIO", VSS="VSS"))


def column(subs, rx_pad=None, capacitor=None, *, data_protection="aib_pad_esd"):
    """The whole analog stream. Ports follow physical slot order: TX 0..23, RX 24..47.

    The L1 route (#182) joins RX pad k to TX pad k on TopMetal2 for all 24 lanes, so RX slot i
    is built on the TX pad's net and names no port of its own. `rx_pad(i)` overrides that net
    for the join negative controls: a lane left on its own pad is a missing join, one built on
    another lane's pad is a swapped join.

    Each lane also carries its L1 compensation capacitor (#182), one cap_cmim from the lane
    net to VSS with the size gen_io_column draws; `capacitor(i)` says whether lane i has one,
    and is where the missing-capacitor control drops it.
    """
    sfx = lambda b, i: b if i == 0 else f"{b}${i}"
    rx_pad = rx_pad or (lambda i: sfx("PAD", i))
    parts, pads = [], [sfx("PAD", i) for i in range(24)]
    for i in range(24):
        pad = sfx("PAD", i)
        parts += [esd(f"t{i}", pad, f"PADI_T{i}"), tx(f"t{i}", sfx("DIN", i), pad)]
    for i in range(24):
        pad = rx_pad(i)
        if pad not in pads:
            pads.append(pad)
        unit = inv if i in (11, 12) else rx
        protection = "aib_pad_esd" if unit is inv else data_protection
        parts += [esd(f"r{i}", pad, f"PADI_R{i}", protection), unit(f"r{i}", f"PADI_R{i}", sfx("DOUT", i))]
    pads.sort(key=lambda n: (len(n), n))
    cpins = ([sfx("DIN", i) for i in range(24)] + [sfx("DOUT", i) for i in range(24)] + ["OE"] +
             pads + ["PD", "PUN", "VDDIO", "VSS"])
    has_cap = capacitor or (lambda i: True)
    caps = [f"Cl{i} {sfx('PAD', i)} VSS cap_cmim w={um(L1_CAP_W * 1e-9)} l={um(L1_CAP_L * 1e-9)} m=1"
            for i in range(24) if has_cap(i)]
    return cell(subs, "aib_io_column", cpins, parts, caps)


def column_join(subs, rx_pad):
    """A join control differs from the column reference in RX slot 0's pad net only."""
    return column(subs, lambda i: rx_pad(i) if i == 0 else f"PAD${i}")


def neg(column_text, pdk_control, subs):
    """The neg/ negative controls: one copy of the current source per seeded defect.

    A control shows that the compare catches its one defect. If the source moves and the copy
    does not, the copy differs in more than the defect and the mismatch no longer isolates
    anything, so each is derived from its current source here.

    The analog column is taken from the reference just built (not from the committed file), so a
    stale aib_io_column.ref.spice cannot leak into its control. The digital one copies the routed
    netlist, which is the layout side's own as-built reference.
    """
    return {
        # analog column: the gate of one clamp finger moves from VSS to VDDIO. The anchor stops
        # at the device class, because the defect is the gate net and nothing else: a clamp
        # resize is meant to flow straight through into the control, while a rewiring of its
        # other terminals is not, and fails here.
        "neg/aib_io_column.rewired.ref.spice": gen_common.seed(
            column_text,
            "Mt0esd_Mclamp_f0 VDDIO VSS VSS VSS sg13_lv_nmos ",
            "Mt0esd_Mclamp_f0 VDDIO VDDIO VSS VSS sg13_lv_nmos ",
            "neg/aib_io_column.rewired.ref.spice"),
        # PDK primitive control: the anode strip (E) and the substrate ring (C) are exchanged,
        # the diode a pad would have if its PAD and VSS labels were swapped. The anchor stops at
        # the model so a size change flows through and only the wiring is the defect.
        "neg/pdk_diodevdd_2kv.rewired.ref.spice": gen_common.seed(
            pdk_control,
            "DDp1 VDDIO PAD VSS diodevdd_2kv",
            "DDp1 VDDIO VSS PAD diodevdd_2kv",
            "neg/pdk_diodevdd_2kv.rewired.ref.spice"),
        # analog column, missing join: RX slot 0 is built on a pad net of its own again, as
        # before the L1 route, so the layout's lane 0 conductor has no counterpart.
        "neg/aib_io_column.missing_join.ref.spice": column_join(subs, lambda i: "PAD$24"),
        # analog column, swapped join: RX slot 0 is built on lane 1's pad instead of lane 0's.
        "neg/aib_io_column.swapped_join.ref.spice": column_join(subs, lambda i: "PAD$1"),
        # analog column, missing capacitor: lane 0's L1 compensation capacitor is left out of the
        # reference, so the layout's has no counterpart (the lane keeps its pad join).
        "neg/aib_io_column.missing_cap.ref.spice": column(subs, capacitor=lambda i: i != 0),
        # digital data path: one mux input is rewired from the TX wire to the RX wire
        "neg/aib_channel_dir.rewired.v": gen_common.seed(
            open(PNR_V).read(), "    .A1(tx_wire[0]),\n", "    .A1(rx_wire[0]),\n",
            "neg/aib_channel_dir.rewired.v"),
    }


def build():
    """-> {path relative to layout/lvs/: text}."""
    subs = load()
    files = {}
    txpins = ["DIN", "OE", "PAD", "PD", "PUN", "VDDIO", "VSS"]
    files["aib_io_tx"] = cell(subs, "aib_io_tx", txpins, [esd("", "PAD", "PADI"), tx("", "DIN", "PAD")])
    files["aib_io_rx"] = cell(subs, "aib_io_rx", ["DOUT", "PAD", "VDDIO", "VSS"],
                              [esd("", "PAD", "PADI"), rx("", "PADI", "DOUT")])
    # The top-level texts on the pair name both pad/core signal ports.
    files["aib_io_tx_clk"] = cell(
        subs, "aib_io_tx_clk", ["DIN", "DIN$1", "OE", "PAD", "PAD$1", "PD", "PUN", "VDDIO", "VSS"],
        [esd("a", "PAD", "PADI_A"), tx("a", CLK_DIN[0], "PAD"), esd("b", "PAD$1", "PADI_B"),
         tx("b", CLK_DIN[1], "PAD$1")])
    files["aib_io_rx_clk"] = cell(
        subs, "aib_io_rx_clk", ["DOUT", "DOUT$1", "PAD", "PAD$1", "VDDIO", "VSS"],
        [esd("a", "PAD", "PADI_A"), inv("a", "PADI_A", CLK_DOUT[0]), esd("b", "PAD$1", "PADI_B"),
         inv("b", "PADI_B", CLK_DOUT[1])])
    files["aib_io_column"] = column(subs)
    files["pdk_diodevdd_2kv"] = control(subs)
    out = {name + ".ref.spice": text for name, text in files.items()}
    out.update(neg(files["aib_io_column"], files["pdk_diodevdd_2kv"], subs))
    return out


def main():
    return gen_common.write_or_check(build(), base=OUT,
                                     description=__doc__.splitlines()[0])


if __name__ == "__main__":
    sys.exit(main())
