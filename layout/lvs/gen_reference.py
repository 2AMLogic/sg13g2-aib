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

For devices supported by klt's sg13g2 deck, the reference uses its extracted forms: MOS class nfet/pfet, one device per gate
finger (design netlists carry the total w, so a finger is w/ng; klt extract also emits fingers), rppd as the 3-terminal
bulk-bearing X card klt extracts (R value from the SG13G2 symbol; klt lvs does not compare it), dantenna/dpantenna as D with A = w*l, P = 2(w+l).

diodevdd_2kv has two forms. The cell references (dialect "klt", engine klayout) keep two simulation-model placeholder cards:
that engine's reader takes no three-terminal D card and its deck recognises no ESD device (#523). The PDK's own LVS dialect
(dialect "pdk", engine klayout-runset on the PDK's sg13g2.lvs) is one three-terminal device, B E C, on the X card's own nodes.
The positive control pdk_diodevdd_2kv.ref.spice is aib_pad_esd's XDp1 alone in that dialect.

From the repo root:
    python3 -I layout/lvs/gen_reference.py [--check]
"""
import hashlib
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "sim"))
import gen_common  # noqa: E402  (write_or_check and the seeded-defect substitution)
DESIGN = os.path.join(ROOT, "design")
OUT = os.path.join(ROOT, "layout", "lvs")
PNR_V = os.path.join(ROOT, "layout", "pnr", ".klt", "place-and-route", "aib_channel_dir.v")
SOURCES = ["aib_pad_esd", "aib_tx_data", "aib_rx_data", "aib_rx_inv", "aib_tx_clk", "aib_rx_clk"]
CLK_DIN = ("DIN$1", "DIN")      # the DIN label that shares a unit with PAD, PAD$1 in the drawn tx pair
CLK_DOUT = ("DOUT$1", "DOUT")    # same for the rx pair
PAD_OF_DIN = {0: 1, 1: 3, 2: 5, 3: 7, 4: 9, 5: 11, 6: 13, 7: 15, 8: 17, 9: 19, 10: 21, 11: 23, 12: 0, 13: 2, 14: 4, 15: 6, 16: 8, 17: 10, 18: 12, 19: 14, 20: 16, 21: 18, 22: 20, 23: 22}
PAD_OF_DOUT = {0: 24, 1: 26, 2: 27, 3: 28, 4: 29, 5: 31, 6: 32, 7: 33, 8: 34, 9: 35, 10: 36, 11: 37, 12: 38, 13: 39, 14: 40, 15: 41, 16: 42, 17: 43, 18: 44, 19: 45, 20: 46, 21: 47, 22: 25, 23: 30}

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


def device(path, model, nodes, p, dialect="klt"):
    name = path.replace("/", "_")
    if model in ("sg13_lv_nmos", "sg13_lv_pmos"):
        d, g, s, b = nodes
        cls = "nfet" if model.endswith("nmos") else "pfet"
        ng = int(p["ng"])
        wf = val(p["w"]) / ng                       # IHP models: w is the total, w/ng per finger
        return "\n".join(
            f"M{name}_f{i} {d} {g} {s} {b} {cls} L={um(val(p['l']))} W={um(wf)}" for i in range(ng))
    if model == "rppd":
        a, b, sub = nodes
        w, l = val(p["w"]), val(p["l"])
        return f"X{name} {a} {b} {sub} rppd r={rppd_ohms(w, l):.1f} L={um(l)} W={um(w)}"
    if model in ("dantenna", "dpantenna"):
        a, c = nodes[:2]
        w, l = val(p["w"]), val(p["l"])
        return f"D{name} {a} {c} {model} A={w * l * 1e12:.6g}P P={um(2 * (w + l))}"
    if model == "diodevdd_2kv":
        vdd, pad, sub = nodes
        if dialect == "pdk":
            # The PDK's own LVS form: custom_reader.lvs reads a `diodev*` D card as a
            # three-terminal bjt3 with terminals B E C, and esd_extraction.lvs extracts the
            # device with B on the n+ ring (cathode), E on the p+ strip (anode) and C on the
            # p+ substrate ring. One device carries both ngspice branches: E-B is the PAD-to-
            # VDDIO diode, C-B the VSS-to-VDDIO well diode. m is the design instance's multiplier,
            # emitted unchanged; the runset checks it against the extracted area, and the two
            # coincide only at 1 (the shipped cell); a null device_parameter_coverage in the report
            # means the JSON omits the detail, not that no parameter is checked.
            return f"D{name} {vdd} {pad} {sub} diodevdd_2kv m={p['m']}"
        # The klt engine's reader rejects a three-terminal D card ("'D' element must have two
        # nodes") and its deck extracts no ESD device, so these two ngspice branches are all it
        # can carry; the compare cannot see the promoted device either way (#523). The
        # geometric area/perimeter are the subckt's own shipped constants (DEV_A=35 DEV_P=58.08,
        # sub_A=224.9559 sub_P=81.12), not design sizes.
        return (f"D{name} {pad} {vdd} diodevdd_mod A=35P P=58.08U\n"
                f"D{name}_dsub {sub} {vdd} dsub_2kv_mod A=224.956P P=81.12U")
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


def cell(subs, name, pins, parts):
    """parts: [(label, subckt, {pin: net})]; the label keeps instance and internal net names unique."""
    lines = ["* Generated by layout/lvs/gen_reference.py -- DO NOT EDIT BY HAND.",
             "* diodevdd_2kv uses two simulation-model placeholder cards. Physical LVS support is open (#435).",
             "* Plain-element form for `klt lvs`; flattened from the item 1 netlists:"]
    lines += [f"*   design/{n}.spice sha256:{h}" for n, h in src_hashes()]
    lines.append(f".SUBCKT {name} " + " ".join(pins))
    for label, sub, bind in parts:
        lines += flatten(subs, sub, [bind[p] for p in subs[sub][0]], label + "/")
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
    lines.append(device(inst, model, nodes, params, dialect="pdk"))
    lines.append(".ENDS")
    return "\n".join(lines) + "\n"


def neg(column, pdk_control):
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
            column,
            "Mt0esd_Mclamp_f0 VDDIO VSS VSS VSS nfet ",
            "Mt0esd_Mclamp_f0 VDDIO VDDIO VSS VSS nfet ",
            "neg/aib_io_column.rewired.ref.spice"),
        # PDK primitive control: the anode strip (E) and the substrate ring (C) are exchanged,
        # the diode a pad would have if its PAD and VSS labels were swapped. The anchor stops at
        # the model so a size change flows through and only the wiring is the defect.
        "neg/pdk_diodevdd_2kv.rewired.ref.spice": gen_common.seed(
            pdk_control,
            "DDp1 VDDIO PAD VSS diodevdd_2kv",
            "DDp1 VDDIO VSS PAD diodevdd_2kv",
            "neg/pdk_diodevdd_2kv.rewired.ref.spice"),
        # digital data path: one mux input is rewired from the TX wire to the RX wire
        "neg/aib_channel_dir.rewired.v": gen_common.seed(
            open(PNR_V).read(), "    .A1(tx_wire[0]),\n", "    .A1(rx_wire[0]),\n",
            "neg/aib_channel_dir.rewired.v"),
    }


def build():
    """-> {path relative to layout/lvs/: text}."""
    subs = load()
    esd = lambda k, pad, padi: (k + "esd", "aib_pad_esd", dict(PAD=pad, PADI=padi, VDDIO="VDDIO", VSS="VSS"))
    tx = lambda k, din, pad: (k + "tx", "aib_tx_data", dict(DIN=din, OE="OE", PUN="PUN", PD="PD", PAD=pad,
                                               VDDIO="VDDIO", VSS="VSS"))
    rx = lambda k, pad, dout: (k + "rx", "aib_rx_data", dict(PAD=pad, DOUT=dout, VDDIO="VDDIO", VSS="VSS"))
    # the #398 receive split: the clock legs keep the committed inverter receiver
    inv = lambda k, pad, dout: (k + "inv", "aib_rx_inv", dict(PAD=pad, DOUT=dout, VDDIO="VDDIO", VSS="VSS"))
    files = {}
    txpins = ["DIN", "OE", "PAD", "PD", "PUN", "VDDIO", "VSS"]
    files["aib_io_tx"] = cell(subs, "aib_io_tx", txpins, [esd("", "PAD", "PADI"), tx("", "DIN", "PAD")])
    files["aib_io_rx"] = cell(subs, "aib_io_rx", ["DOUT", "PAD", "VDDIO", "VSS"],
                              [esd("", "PAD", "PADI"), rx("", "PADI", "DOUT")])
    # clk/clkb pair: two units sharing OE/PUN/PD and the rails. klt names the repeated labels
    # DIN, DIN$1 and PAD, PAD$1 in its own extraction order, which is not stable: it is re-read from
    # the extracted pair after any layout change (CLK_PAD_OF_*, read from the compare of the drawn pair).
    files["aib_io_tx_clk"] = cell(
        subs, "aib_io_tx_clk", ["DIN", "DIN$1", "OE", "PAD", "PAD$1", "PD", "PUN", "VDDIO", "VSS"],
        [esd("a", "PAD", "PADI_A"), tx("a", CLK_DIN[0], "PAD"), esd("b", "PAD$1", "PADI_B"),
         tx("b", CLK_DIN[1], "PAD$1")])
    files["aib_io_rx_clk"] = cell(
        subs, "aib_io_rx_clk", ["DOUT", "DOUT$1", "PAD", "PAD$1", "VDDIO", "VSS"],
        [esd("a", "PAD", "PADI_A"), inv("a", "PADI_A", CLK_DOUT[0]), esd("b", "PAD$1", "PADI_B"),
         inv("b", "PADI_B", CLK_DOUT[1])])
    # Whole analog partition (top aib_io_column): 24 TX units then 24 RX units on shared OE/PUN/PD
    # and the rails. klt labels the repeated pins DIN, DIN$1, ... / DOUT, ... / PAD, PAD$1, ... in
    # its own extraction order, which does not follow the slot order, so which DIN$i shares a unit
    # with which PAD$k is read once from the extracted column netlist (PAD_OF_*) and fixed here.
    # That is bookkeeping between identical units, not an electrical claim: the cell-level
    # compares test each unit's wiring, and this compare tests that the 48 units are replicated
    # and tied to the shared nets as drawn. The numbering is klt's, not a stable contract.
    sfx = lambda b, i: b if i == 0 else f"{b}${i}"
    parts = []
    for i in range(24):
        pad = sfx("PAD", PAD_OF_DIN[i])
        parts += [esd(f"t{i}", pad, f"PADI_T{i}"), tx(f"t{i}", sfx("DIN", i), pad)]
    for i in range(24):
        pad = sfx("PAD", PAD_OF_DOUT[i])
        # the last two DOUTs are the clk/clkb pair (klt's numbering, PAD_OF_DOUT): those two
        # units carry the committed inverter receiver (#398 split); the rest the adopted
        # supply-referenced data receiver.
        unit = inv if i >= 22 else rx
        parts += [esd(f"r{i}", pad, f"PADI_R{i}"), unit(f"r{i}", f"PADI_R{i}", sfx("DOUT", i))]
    cpins = ([sfx("DIN", i) for i in range(24)] + [sfx("DOUT", i) for i in range(24)] + ["OE"] +
             [sfx("PAD", i) for i in range(48)] + ["PD", "PUN", "VDDIO", "VSS"])
    files["aib_io_column"] = cell(subs, "aib_io_column", cpins, parts)
    files["pdk_diodevdd_2kv"] = control(subs)
    out = {name + ".ref.spice": text for name, text in files.items()}
    out.update(neg(files["aib_io_column"], files["pdk_diodevdd_2kv"]))
    return out


def main():
    return gen_common.write_or_check(build(), base=OUT,
                                     description=__doc__.splitlines()[0])


if __name__ == "__main__":
    sys.exit(main())
