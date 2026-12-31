#!/usr/bin/env python3
"""Generator for the AIB I/O cell and I/O column stream (layout/aib_io_column.gds).

Direct geometry on IHP SG13G2 base layers through klayout.db, with the PDK's
fixed diodevdd_2kv cell copied from the committed LVS positive control. Run with the pinned klt environment, from the repo root:

    uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" python -I \
        layout/gen_io_column.py -o layout/aib_io_column.gds

Everything that is drawn derives from the schematics' derived netlists in
design/ (device type, W, L, ng and the net each terminal sits on); the device
table below repeats those numbers and `check_against_netlists()` fails the run
if design/*.spice and this table disagree.

`--check` runs that comparison, the L1 route plan and its compensation capacitors and exits: it needs no klayout
and no PDK (plain `python3 -I layout/gen_io_column.py --check`), which is how the CI
evidence job runs it, so the table cannot drift from the netlists and the 24 lanes cannot
drift from equal length between regenerations. The geometry path runs the same checks first
and then imports klayout.

Cells written: aib_io_tx, aib_io_rx (data unit, 55 x 100 um, the #398 supply-referenced
receiver), aib_io_rx_inv (the committed inverter receiver the clock pair uses),
aib_io_tx_clk, aib_io_rx_clk (clk | clkb pairs), aib_io_column_tx, aib_io_column_rx and
the top cell aib_io_column. The top cell also draws the L1 on-die loopback route (#182): one
TopMetal2 path per lane from TX pad k to RX pad k, all 24 lanes the same drawn length, and one
compensation capacitor per lane from the lane net to VSS, all tapped at one path distance.

Intra-cell routing is done by a small deterministic maze router (Metal2
vertical-preferred, Metal3 horizontal-preferred, 0.8 um grid) so the stream is
reproducible. Nothing here is DRC, LVS or extraction clean by claim: those are
separate checks (see layout/README.md). Over each VDDIO/VSS rail a TopMetal1
power strap runs edge to edge as well (`power_strap`, #609), so the switching
current of the column no longer crosses the Metal3 rail's 2.56 ohm per slot alone.
"""
import argparse
import heapq
import math
import os
import re

DBU = 0.001

# GDS layer/datatype, from the PDK's sg13g2.lyp.
LAY = dict(
    Activ=(1, 0), GatPoly=(5, 0), Cont=(6, 0), nSD=(7, 0), M1=(8, 0), Pas=(9, 0),
    M2=(10, 0), pSD=(14, 0), SalBlock=(28, 0), V2=(29, 0), M3=(30, 0), NWell=(31, 0),
    Sub=(40, 0), dfpad=(41, 0), V3=(49, 0), M4=(50, 0), V4=(66, 0), M5=(67, 0),
    Ext=(111, 0), TV1=(125, 0), TM1=(126, 0), PolyRes=(128, 0),
    TV2=(133, 0), TM2=(134, 0), MIM=(36, 0), Vmim=(129, 0),
    V1=(19, 0), Bnd=(189, 0),
    M2lbl=(10, 25), M3lbl=(30, 25), TM1lbl=(126, 25), SlotText=(126, 1),
    M2pin=(10, 2), M3pin=(30, 2), TM1pin=(126, 2),
)

# Unit cell: pitch x depth (DR-0007, T-22, T-23).
CELL_W = 55.0
CELL_H = 100.0

# Router grid.
OX, OY, P = 1.2, 1.6, 0.8
NCOL = 67              # columns 0..66 -> x 1.2 .. 54.0
ROW_LO, ROW_HI = 3, 66  # routable rows -> y 4.0 .. 54.4
WIRE = 0.3             # M2/M3 wire width
VIA = 0.19             # Via1/Via2 size
LANDING = 0.4          # isolated Via1 landing on M2; M2.d minimum area 0.144 um2
ENDCAP = 0.06          # M1 beyond the end contact of a stripe; M1.c1 endcap 0.05
TAP_M1 = 0.31          # bulk-tap Metal1 half-width; M1.c1 endcap 0.05 around 0.17 contact offsets
PSD_HALO = 0.31        # pSD around a PFET; pSD.i enclosure of the gate 0.30
LU_TIE_REACH = 20.0    # LU.a: P+Activ inside NWell within 20 um of an nSD-NWell tie

VSS_RAIL_ROW = 1       # rows 0..2
VDD_RAIL_ROW = 64      # rows 63..65
TRACK_ROWS = {"OE": 60, "PUN": 61, "PD": 62}  # TX shared control tracks (M3)

# Power straps over the rails (#609). Every cell's switching current ran on the 1.6 um
# Metal3 rail alone: 2.56 ohm per slot and 61 ohm end to end, and with all 24 wires
# switching, a lane's arrival moved with its distance from the feed (layout/pex/README.md,
# "The T-15 column-skew bench"). A TopMetal1 band (0.018 ohm/sq in the pinned deck, against
# Metal3's 0.088) now runs edge to edge over each rail in the routing area, where TopMetal1
# was unused below the pad, joined to the rail by one Via3/Via4/TopVia1 stack per cell, and
# continues by abutment as the rails do. The bands stop 1.8 um (TM1.b's 1.64 um and
# margin) short of the pad's TopMetal1. The stack sits between the Via2s every unit
# lands on its rails. The VDDIO stack is staggered: its TopVia1 row is inside the band,
# its Via3 row on the rail. The rail feed is still undefined (DR-0038);
# column_rail_probe.py measures both conductors.
STRAP_W = 20.0                      # TopMetal1 band width over each rail (10 um left the worst corner 4% under the limit)
STRAP_X0, STRAP_N, STRAP_PITCH = 28.4, 9, 1.2   # the stack: first cut centre, cut count, pitch
STACK_CUT, STACK_TV1 = 0.19, 0.42   # Via3/Via4 and TopVia1 cut size, as the pad stack draws them
TM1_SPACE = 1.64                    # TM1.b, TopMetal1 to the pad's TopMetal1
VDD_TV1_INSET = 0.73                # the VDDIO TopVia1 row below the band's top edge: TV1.d and margin

# Pad (DR-0007: pad >= 30 um wide, no devices under it, cell beside the pad).
PAD_OPEN = (8.0, 56.0, 38.0, 86.0)     # passivation opening, 30 x 30 um
PAD_UPPER = (5.4, 53.4, 40.6, 88.6)    # M5/TM1/TM2 and dfpad, 2.60 um beyond Passiv
PAD_PLATE = (6.5, 54.2, 39.2, 87.4)    # M3/M4 landing under the pad stack

# L1 on-die loopback route (spec/test-configuration.md, #182, operator ruling 2026-12-12 option a):
# one TopMetal2 path per lane, TX pad k to RX pad k for all 24 slots, emulating CH-3MM-RC.
L1_SQUARES = 1500.0      # CH-3MM-RC: 16.5 ohm at the RSTM2 typical 11 mohm/sq
L1_S = 2.0               # TopMetal2 space, TM2.b
L1_TOOTH_MARGIN = 0.5    # the shortest tooth stands the width plus the space plus this above
                         # its band, so every tooth is at least a pitch tall
L1_MARGIN = 4.0          # the outermost right stub, beyond the RX column edge
L1_EXIT = 7.5            # every pad stub runs this far before it turns (Pad.fR asks 7.0)
L1_W_STEP = 0.001        # route width granularity (the plan solves the width, L1_SQUARES wide)

# L1 line-C compensation (spec/test-configuration.md, "L1: on-die loopback": an added explicit
# capacitor when the route alone is short of CH-3MM-RC's 0.60 pF line; the route alone reads
# 0.386 pF, layout/records/20261224T044801Z). One cap_cmim per lane, all 24 alike, from the lane
# net to VSS, every one tapped at the same path distance from the TX plate edge: the midpoint
# of the lane, where one lumped capacitor stands for the distributed line. The lanes are nested
# and each straight run of one lane lies at another lane's path distance (TX stub 7.5 to
# 329.5 um, right stub 101.6 to 549.9 um, lower band 30 to 1431 um long), so the midpoint is
# the only segment-free choice: on lanes 0..8 it lands on the straight band after the last
# tooth, on the others in the meander comb, on a tooth, a band-level link or a tooth-top link.
# The midpoint itself leaves lane 9's TopVia2 0.26 um short of its link, so the tap is the
# nearest path distance at which every lane's TopVia2 is enclosed by its own band (`l1_cap_tap`).
# The plates follow the PDK's cap_cmim PyCell (sg13g2_pycell_lib/ihp/cmim_code.py): MIM w x l,
# Metal5 around it by Mim_c, a TopMetal1 island over Vmim cuts of TV1_a at the PyCell's 0.84 um
# spacing, inset Mim_d and enclosed TV1_d. MIM.e keeps TopMetal1 outside a plate 0.60 um from
# it, so the island is reached only from above: one TopVia2 from the lane's own band. The island
# is two cut rows by two columns, 2.52 um square, so it stays within a tooth or link; the plate
# is 3.0 um tall, so it lies in the lane's own band region whatever the tap lands on, under no
# other lane's TopMetal2. The bottom plate drops through Via4 / Metal4 / Via3 to a Metal3 track
# that joins a VSS trunk outside the column, which meets the VSS rail's right end. The lane net
# gains the island alone, so the route and its R are unchanged.
L1_CAP_W = 46580           # MIM length along the band, nm; with the route's extracted C it makes 0.60 pF
L1_CAP_L = 3000            # MIM height across the band, nm
L1_CAP_ROWS, L1_CAP_COLS = 2, 2     # Vmim cut rows across the band, columns along it
L1_TAP_STEP, L1_TAP_REACH = 10, 20000   # the tap search's step and how far from the midpoint it looks, nm
CMIM_AREA_FF_UM2 = 1.5     # cornerCAP.lib cap_typ cap_carea, cmim_core's CJ
CMIM_PERIM_FF_UM = 0.04    # cmim_core's CJSW, 40E-18
MIM_ENC = 600              # Mim.c, Metal5 enclosure of MIM
MIM_CUT_INSET = 360        # Mim.d, MIM enclosure of its via
MIM_CUT, MIM_CUT_PITCH = 420, 1260   # the PyCell draws the Vmim cuts at TV1_a, 0.84 apart
ISLAND_ENC = 420           # TV1.d, the island's enclosure of every cut
L1_TAP_VIA = 900           # TV2.a, the fixed TopVia2 size
L1_TAP_ENC = 500           # TV2.c / TV2.d, TopMetal1 and TopMetal2 enclosure of TopVia2
VSS_CUT, VSS_CUT_PITCH = 190, 600     # Vn.a, the Via3 / Via4 cut size; the pitch leaves Vn.b room
VSS_LANDING = 1400         # Metal4 between the two cuts under the bottom plate, Mn.e around a cut
VSS_TRACK_W = 2000         # the Metal3 track, the trunk and the rail connector
L1_VSS_TRUNK_X = 2656000   # the trunk, outside the column and under the lanes' right stubs


def gx(i):
    return round(OX + P * i, 3)


def gy(j):
    return round(OY + P * j, 3)


def col_of(x):
    return int(round((x - OX) / P))


def row_of(y):
    return int(round((y - OY) / P))


def r3(v):
    return round(v, 3)


# --------------------------------------------------------------------------
# Device table: repeated from design/*.spice, verified against them.
# (name, type, w, l, ng, {pin: net})
# --------------------------------------------------------------------------
TX_DEVICES = [
    ("Mi1p", "pmos", 2.0, 0.13, 1, dict(D="OEB", G="OE", S="VDDIO")),
    ("Mi1n", "nmos", 1.0, 0.13, 1, dict(D="OEB", G="OE", S="VSS")),
    ("Mnd1p", "pmos", 2.68, 0.13, 1, dict(D="GP", G="DIN", S="VDDIO")),
    ("Mnd2p", "pmos", 2.68, 0.13, 1, dict(D="GP", G="OE", S="VDDIO")),
    ("Mnd1n", "nmos", 2.0, 0.13, 2, dict(D="GP", G="DIN", S="NA")),
    ("Mnd2n", "nmos", 2.0, 0.13, 2, dict(D="NA", G="OE", S="VSS")),
    ("Mnr1p", "pmos", 2.0, 0.13, 6, dict(D="NB", G="DIN", S="VDDIO")),
    ("Mnr2p", "pmos", 2.0, 0.13, 6, dict(D="GN", G="OEB", S="NB")),
    ("Mnr1n", "nmos", 0.8, 0.13, 2, dict(D="GN", G="DIN", S="VSS")),
    ("Mnr2n", "nmos", 0.8, 0.13, 2, dict(D="GN", G="OEB", S="VSS")),
    ("Mp", "pmos", 1.0, 0.13, 54, dict(D="DP", G="GP", S="VDDIO")),
    ("Mn", "nmos", 1.0, 0.13, 22, dict(D="DN", G="GN", S="VSS")),
    ("Mpu", "pmos", 2.0, 0.13, 1, dict(D="PUX", G="PUN", S="VDDIO")),
    ("Mpd", "nmos", 1.0, 0.13, 1, dict(D="PDX", G="PD", S="VSS")),
]
TX_RES = [
    ("Rpu", 0.5, 24.0, "PUX", "PAD"),
    ("Rpd", 0.5, 24.0, "PAD", "PDX"),
    ("Rsp", 10.0, 0.5, "DP", "PAD"),     # DR-0017 series legs: driver drain -> PAD
    ("Rsn", 10.0, 0.5, "DN", "PAD"),
]
RX_INV_DEVICES = [
    ("Mi1p", "pmos", 1.25, 0.13, 2, dict(D="N1", G="PADI", S="VDDIO")),
    ("Mi1n", "nmos", 0.5, 0.13, 2, dict(D="N1", G="PADI", S="VSS")),
    ("Mi2p", "pmos", 2.0, 0.13, 2, dict(D="DOUT", G="N1", S="VDDIO")),
    ("Mi2n", "nmos", 1.0, 0.13, 2, dict(D="DOUT", G="N1", S="VSS")),
]
# The adopted data receiver (#398, the #386 study's rx__vref): NMOS input pair against a
# matched rppd VDDIO/2 divider, PMOS mirror load, ~100 uA tail, restore inverter at half
# the committed width. DR-0042 (#591) adds a balanced PMOS pair from VDDIO beside the NMOS
# pair (Mpp, Mpn): with the pad low Mpp is a full-overdrive pull-up on d1, where the
# mirror's few microamperes closed the DOUT sampling eye once the extracted wire
# capacitance was on d1 and d2. Table w is the drawn finger width; the netlists carry
# w*ng total.
RX_DATA_DEVICES = [
    ("Mtail", "nmos", 1.0, 0.5, 2, dict(D="s1", G="VDDIO", S="VSS")),
    ("Mnp", "nmos", 0.5, 0.5, 2, dict(D="d1", G="PADI", S="s1")),
    ("Mnn", "nmos", 0.5, 0.5, 2, dict(D="d2", G="vrn", S="s1")),
    ("Mpp", "pmos", 0.75, 0.25, 1, dict(D="d1", G="PADI", S="VDDIO")),
    ("Mpn", "pmos", 0.75, 0.25, 1, dict(D="d2", G="vrn", S="VDDIO")),
    ("Mlp", "pmos", 1.0, 0.25, 4, dict(D="d2", G="d2", S="VDDIO")),
    ("Mln", "pmos", 1.0, 0.25, 4, dict(D="d1", G="d2", S="VDDIO")),
    ("Mi2p", "pmos", 2.0, 0.13, 1, dict(D="DOUT", G="d1", S="VDDIO")),
    ("Mi2n", "nmos", 1.0, 0.13, 1, dict(D="DOUT", G="d1", S="VSS")),
]
RX_DATA_RES = [
    ("Rdiv1", 0.5, 48.0, "VDDIO", "vrn"),   # the matched VDDIO/2 divider
    ("Rdiv2", 0.5, 48.0, "vrn", "VSS"),
]
# aib_pad_esd: diodes (anode, cathode), clamp, series resistor.
ESD_DIODES = {"Dp1": "PAD", "Dp2": "PADI"}
# Secondary NMOS-side element: grounded-gate NMOS junction (D=PADI, G=S=B=VSS), not a diode.
ESD_MN1 = ("Mn1", "nmos", 2.0, 0.13, 10, dict(D="PAD", G="VSS", S="VSS"))
ESD_MN2 = ("Mn2", "nmos", 1.0, 0.13, 1, dict(D="PADI", G="VSS", S="VSS"))
ESD_CLAMP = ("Mclamp", "nmos", 2.0, 0.35, 20, dict(D="VDDIO", G="VSS", S="VSS"))
ESD_RES = ("Resd", 2.0, 1.0, "PAD", "PADI")
# Table w is the drawn finger width for every device. The netlists carry the
# total width (w_finger * ng; the IHP model derives a finger as w/ng), and the
# check compares w * ng against that total for every device.


# DR-0043 option A, data RX only. MOS widths are per drawn finger.
DATA_PAD_MN1 = ("Mn1", "nmos", 2.34, 0.13, 8, dict(D="PAD", G="VSS", S="VSS"))
DATA_PAD_MP2 = ("Mp2", "pmos", 0.5, 0.13, 2, dict(D="PADI", G="VDDIO", S="VDDIO"))
DATA_PAD_RES = ("Resd", 1.0, 3.0, "PAD", "PADI")


def check_against_netlists(design_dir, data_rx="dr0034"):
    """Fail if the device table above drifts from the derived design/*.spice."""
    def parse(path):
        devs = {}
        for line in open(path):
            m = re.match(r"^X(\w+)\s+(.*)$", line.strip())
            if not m:
                continue
            toks = m.group(2).split()
            kv = {t.split("=")[0]: t.split("=")[1] for t in toks if "=" in t}
            nodes = [t for t in toks if "=" not in t]
            devs[m.group(1)] = (nodes, kv)
        return devs

    def num(s):
        return float(s.rstrip("u")) if s.endswith("u") else float(s)

    def chk_mos(devs, table, fix=None):
        for name, typ, w, l, ng, nets in table:
            nodes, kv = devs["" + name]
            model = nodes[-1]
            assert model.endswith(typ), (name, model)
            n = nodes[:-1]
            got = dict(D=n[0], G=n[1], S=n[2])
            for pin in "DGS":
                exp = nets[pin]
                if fix and exp in fix:
                    exp = fix[exp]
                assert got[pin] == exp, (name, pin, got[pin], exp)
            w_net = w * ng
            assert abs(num(kv["w"]) - w_net) < 1e-9 and abs(num(kv["l"]) - l) < 1e-9, name
            assert int(kv["ng"]) == ng, name

    chk_mos(parse(os.path.join(design_dir, "aib_tx_data.spice")), TX_DEVICES)
    # receive split (#398): the clock-pair unit draws the committed inverter receiver
    # (aib_rx_inv.spice); the data unit draws the adopted supply-referenced cell
    # (aib_rx_data.spice). PADI is the layout-side input net behind the ESD series
    # resistor (the cells' own PAD), N1/M1 the first-stage output node.
    chk_mos(parse(os.path.join(design_dir, "aib_rx_inv.spice")), RX_INV_DEVICES,
            fix={"PADI": "PAD", "N1": "M1"})
    chk_mos(parse(os.path.join(design_dir, "aib_rx_data.spice")), RX_DATA_DEVICES,
            fix={"PADI": "PAD"})
    rxres = parse(os.path.join(design_dir, "aib_rx_data.spice"))
    for name, w, l, a, b in RX_DATA_RES:
        nodes, kv = rxres[name]
        assert nodes[:2] == [a, b], name
        assert abs(num(kv["w"]) - w) < 1e-9 and abs(num(kv["l"]) - l) < 1e-9, name
    esd = parse(os.path.join(design_dir, "aib_pad_esd.spice"))
    nodes, kv = esd["Mclamp"]
    assert nodes[:3] == ["VDDIO", "VSS", "VSS"] and int(kv["ng"]) == ESD_CLAMP[4]
    assert abs(num(kv["w"]) - ESD_CLAMP[2] * ESD_CLAMP[4]) < 1e-9 and abs(num(kv["l"]) - ESD_CLAMP[3]) < 1e-9
    for name, anode in ESD_DIODES.items():
        nodes, kv = esd[name]
        assert nodes == ["VDDIO", anode, "VSS", "diodevdd_2kv"] and kv == {"m": "1"}, name
    for tbl, drain in ((ESD_MN1, "PAD"), (ESD_MN2, "PADI")):
        nodes, kv = esd[tbl[0]]
        assert nodes[:4] == [drain, "VSS", "VSS", "VSS"] and nodes[4].endswith(tbl[1]), tbl[0]
        assert abs(num(kv["w"]) - tbl[2] * tbl[4]) < 1e-9 and abs(num(kv["l"]) - tbl[3]) < 1e-9, tbl[0]
        assert int(kv["ng"]) == tbl[4], tbl[0]
    rname, rw, rl, ra, rb = ESD_RES
    nodes, kv = esd[rname]
    assert nodes[:2] == [ra, rb], rname
    assert abs(num(kv["w"]) - rw) < 1e-9 and abs(num(kv["l"]) - rl) < 1e-9, rname
    if data_rx == "dr0043":
        pad = parse(os.path.join(design_dir, "aib_rx_pad.spice"))
        assert set(pad) == {"Dp1", "Mn1", "Mclamp", "Resd", "Mp2"}
        assert pad["Dp1"] == esd["Dp1"]
        chk_mos(pad, (DATA_PAD_MN1, DATA_PAD_MP2, ESD_CLAMP))
        for name, bulk in (("Mn1", "VSS"), ("Mclamp", "VSS"), ("Mp2", "VDDIO")):
            assert pad[name][0][3] == bulk and pad[name][1]["m"] == "1", name
        name, w, l, a, b = DATA_PAD_RES
        nodes, kv = pad[name]
        assert nodes == [a, b, "VSS", "rppd"] and kv["m"] == "1" and kv["b"] == "0", name
        assert abs(num(kv["w"]) - w) < 1e-9 and abs(num(kv["l"]) - l) < 1e-9, name
    tx = parse(os.path.join(design_dir, "aib_tx_data.spice"))
    for name, w, l, a, b in TX_RES:
        nodes, kv = tx[name]
        assert nodes[:2] == [a, b] and abs(num(kv["w"]) - w) < 1e-9 and abs(num(kv["l"]) - l) < 1e-9, name


# --------------------------------------------------------------------------
# Drawing helpers
# --------------------------------------------------------------------------
class Draw:
    def __init__(self, layout, cell):
        self.ly = layout
        self.cell = cell
        self._li = {}

    def li(self, name):
        if name not in self._li:
            l, d = LAY[name]
            self._li[name] = self.ly.layer(l, d)
        return self._li[name]

    def rect(self, layer, x0, y0, x1, y1):
        k = 1.0 / DBU
        self.cell.shapes(self.li(layer)).insert(
            db.Box(int(round(x0 * k)), int(round(y0 * k)), int(round(x1 * k)), int(round(y1 * k))))

    def rect_c(self, layer, cx, cy, hw, hh=None):
        hh = hw if hh is None else hh
        self.rect(layer, cx - hw, cy - hh, cx + hw, cy + hh)

    def text(self, layer, x, y, s):
        k = 1.0 / DBU
        self.cell.shapes(self.li(layer)).insert(db.Text(s, int(round(x * k)), int(round(y * k))))


class Term:
    """A device terminal's Metal1 shape, reduced to router access nodes."""

    def __init__(self, net, nodes, tag):
        self.net = net
        self.nodes = nodes     # list of (col,row) grid nodes with M1 under them
        self.tag = tag


class Ctx:
    """Per-unit-cell drawing state: terminals and router anchors."""

    def __init__(self, d):
        self.d = d
        self.terms = []
        self.anchors = {}      # net -> list of (layer 0/1, col, row)

    def add_term(self, t):
        self.terms.append(t)

    def anchor(self, net, layer, col, row):
        self.anchors.setdefault(net, []).append((layer, col, row))


def nodes_in_bar(x0, x1, yc):
    """Grid nodes whose via fits inside a horizontal M1 bar [x0,x1] at height yc (on a grid row).

    Returns (nodes, extra_rect). If no column fits, the bar is extended to the nearest column."""
    row = row_of(yc)
    assert abs(gy(row) - yc) < 1e-6, ("bar not on a grid row", yc)
    cols = [c for c in range(NCOL) if gx(c) - 0.15 >= x0 - 1e-9 and gx(c) + 0.15 <= x1 + 1e-9]
    if cols:
        return [(c, row) for c in cols], None
    cm = col_of((x0 + x1) / 2)
    gxc = gx(cm)
    return [(cm, row)], (min(x0, gxc - 0.15), max(x1, gxc + 0.15))


def mos(ctx, kind, w, l, ng, x0, rs, nets, name, gate_row=None, drain_extra=0.0, single_tap_row=False):
    """Multi-finger MOS. Fingers run vertically, S/D regions alternate (S first).

    x0: left edge of Activ. rs: grid row of the source bus (Metal1, horizontal).
    Gate lands on a Cont/Metal1 pad on a grid node left of the device; the bulk tap
    (ntap/ptap) sits on a grid node right of it. Returns (right_x, top_row)."""
    d = ctx.d
    pitch = l + 0.44
    ys = gy(rs)
    y0 = r3(ys + 0.4)
    ax1 = r3(x0 + ng * pitch + 0.30)
    d.rect("Activ", x0, y0, ax1, y0 + w)
    top_poly = y0 + w + 0.18 + 0.13
    for j in range(ng):
        g0 = r3(x0 + 0.37 + pitch * j)
        d.rect("GatPoly", g0, y0 - 0.18, g0 + l, top_poly)
    bar_y0, bar_y1 = y0 + w + 0.18, top_poly
    g_first = r3(x0 + 0.37)
    g_last = r3(x0 + 0.37 + pitch * (ng - 1) + l)
    d.rect("GatPoly", g_first, bar_y0, g_last, bar_y1)
    # Contacts and M1 stripes.
    n = int((w - 0.14 + 0.18 + 1e-9) // 0.34)
    span = n * 0.16 + (n - 1) * 0.18
    cy0 = r3(y0 + (w - span) / 2)
    rd = int(math.ceil((bar_y1 + 0.2 + 0.15 - OY) / P - 1e-9))
    yd = gy(rd)
    s_x, d_x = [], []
    for i in range(ng + 1):
        cx = r3(x0 + 0.07 + pitch * i)
        for k in range(n):
            d.rect("Cont", cx, cy0 + 0.34 * k, cx + 0.16, cy0 + 0.34 * k + 0.16)
        if i % 2 == 0:
            d.rect("M1", cx, ys - 0.15, cx + 0.16, r3(cy0 + span + ENDCAP))
            s_x.append(cx)
        else:
            d.rect("M1", cx, r3(cy0 - ENDCAP), cx + 0.16, yd + 0.15)
            d_x.append(cx)
    for bus_y, xs, pin in ((ys, s_x, "S"), (yd, d_x, "D")):
        bx0, bx1 = xs[0], xs[-1] + 0.16
        nodes, ext = nodes_in_bar(bx0, bx1, bus_y)
        if ext:
            bx0, bx1 = ext
        extra = drain_extra if pin == "D" else 0.0
        d.rect("M1", bx0, bus_y - 0.15, bx1, bus_y + 0.15 + extra)
        ctx.add_term(Term(nets[pin], nodes, f"{name}.{pin}"))
    # Implants and well.
    if kind == "pmos":
        d.rect("pSD", x0 - PSD_HALO, r3(y0 - PSD_HALO), ax1 + PSD_HALO, r3(y0 + w + PSD_HALO))
    # Gate landing on a grid node left of the device.
    gc = int(math.floor((x0 - 0.9 - OX) / P))
    gr = gate_row if gate_row is not None else row_of((bar_y0 + bar_y1) / 2)
    gxx, gyy = gx(gc), gy(gr)
    bc = (bar_y0 + bar_y1) / 2
    d.rect("GatPoly", gxx - 0.065, bar_y0, g_first + 0.001, bar_y1)          # neck along the bar
    d.rect("GatPoly", gxx - 0.17, min(bc, gyy), gxx + 0.17, max(bc, gyy))  # vertical neck, as wide as the landing
    d.rect_c("GatPoly", gxx, gyy, 0.17)
    d.rect_c("Cont", gxx, gyy, 0.08)
    d.rect_c("M1", gxx, gyy, 0.15)
    ctx.add_term(Term(nets["G"], [(gc, gr)], f"{name}.G"))
    # Bulk tap on a grid node right of the device.
    tc = int(math.ceil((ax1 + 0.9 + 0.39 - OX) / P))
    tr = row_of(y0 + w / 2)
    txx, tyy = gx(tc), gy(tr)

    def tap(cx):
        # Mn1's auxiliary tap abuts the recommended bond keepout. Its south
        # contact row needs 0.07 µm active enclosure above the 0.16 µm cut.
        top = tyy - 0.02 if single_tap_row else tyy + 0.39
        d.rect("Activ", cx - 0.39, tyy - 0.39, cx + 0.39, top)
        for dx in (-0.17, 0.17):
            for dy in ((-0.17,) if single_tap_row else (-0.17, 0.17)):
                d.rect_c("Cont", cx + dx, tyy + dy, 0.08)
        d.rect_c("M1", cx, tyy, TAP_M1)

    tap(txx)
    if kind == "pmos":
        wx0, wx1 = x0 - 0.31, txx + 0.39 + 0.31
        wy0 = min(y0 - 0.31, tyy - 0.39 - 0.31)
        wy1 = max(y0 + w + 0.31, tyy + 0.39 + 0.31)
        if txx - 0.39 - x0 > LU_TIE_REACH - 2.0:
            # LU.a: the far end of a wide device is beyond the reach of the right-hand tie,
            # so it gets a second one on the gate-landing column.
            assert tr != gr, ("left bulk tap lands on the gate landing", name)
            tap(gxx)
            # Each tap needs its own route; nodes in a single Term are alternatives.
            ctx.add_term(Term("VDDIO", [(gc, tr)], f"{name}.B_left"))
            wx0 = min(wx0, gxx - 0.39 - 0.31)
        d.rect("NWell", wx0, wy0, wx1, wy1)
        # These are ordinary ohmic body ties. A PDK "well" text marks a separate ntap1 device.
        ctx.add_term(Term("VDDIO", [(tc, tr)], f"{name}.B"))
    else:
        d.rect_c("pSD", txx, tyy, 0.57)
        d.rect_c("Sub", txx, tyy, 0.39)
        ctx.add_term(Term("VSS", [(tc, tr)], f"{name}.B"))
    return r3(txx + 0.5 + (0.31 if kind == "pmos" else 0)), rd


def rppd(ctx, name, w, l, x0, row, net_a, net_b, strap_rows=None):
    """Horizontal P+ poly resistor (rppd) body x0..x0+l at grid row `row`; heads at both ends."""
    d = ctx.d
    yc = gy(row)
    hl = 0.43
    d.rect("GatPoly", x0 - hl, yc - w / 2, x0 + l + hl, yc + w / 2)
    d.rect("PolyRes", x0, yc - w / 2, x0 + l, yc + w / 2)
    d.rect("SalBlock", x0, yc - w / 2 - 0.2, x0 + l, yc + w / 2 + 0.2)
    ext = (x0 - hl - 0.18, yc - w / 2 - 0.18, x0 + l + hl + 0.18, yc + w / 2 + 0.18)
    d.rect("pSD", *ext)
    d.rect("Ext", *ext)
    n = int((w - 0.14 + 0.18 + 1e-9) // 0.34)
    span = n * 0.16 + (n - 1) * 0.18
    for side, net in (("L", net_a), ("R", net_b)):
        cx = (x0 - 0.2 - 0.16) if side == "L" else (x0 + l + 0.2)
        for k in range(n):
            cyk = yc - span / 2 + 0.34 * k
            d.rect("Cont", cx, cyk, cx + 0.16, cyk + 0.16)
        mx0, mx1 = cx - 0.15, cx + 0.31
        my = max(span / 2 + 0.07, 0.3)
        c = col_of(cx + 0.08)
        xs = gx(c)
        if strap_rows:
            r0, r1 = strap_rows
            hx0, hx1 = min(xs - 0.15, mx0), max(xs + 0.15, mx1)
            d.rect("M1", hx0, yc - my, hx1, yc + my)
            for rr in range(r0, r1 + 1):
                d.rect_c("V1", xs, gy(rr), VIA / 2)
            ctx.add_term(Term(net, [(c, rr) for rr in range(r0, r1 + 1)], f"{name}.{side}"))
        else:
            d.rect("M1", mx0, yc - my, mx1, yc + my)
            # M1 stub to the nearest grid column on the same row.
            d.rect("M1", min(xs - 0.15, mx0), yc - 0.15, max(xs + 0.15, mx1), yc + 0.15)
            ctx.add_term(Term(net, [(c, row)], f"{name}.{side}"))
    return x0 + l + hl + 0.5


def pad_diodes(ctx, router, primitive, *, secondary=True):
    """Place the two fixed PDK cells around the pad and bring their pins to the routing grid.

    The PDK pins are M2 for VDD and PAD, M1 for VSS. Dp1 is rotated above
    the pad, putting its PAD pin over the landing for a direct Via2 array.
    Dp2 is upright to its right. Both n-well pins strap directly to the M3 rail.
    """
    d = ctx.d
    placements = [(db.Trans.R90, 40.0, 89.0)]
    vdd_pins = [(0, 98.4)]
    vss_pins = [(48, 91.0)]
    if secondary:
        placements.append((db.Trans.R0, 43.5, 58.0))
        vdd_pins.append((65, 64.0))
        vss_pins.append((60, 58.7))
    for angle, x, y in placements:
        d.cell.insert(db.CellInstArray(primitive.cell_index(),
                                      db.Trans(angle, round(x / DBU), round(y / DBU))))
    # Dp1 anode: M2 pin overlaps the north edge of the M3 landing.
    for i in range(13):
        d.rect_c("V2", 12.0 + 1.6 * i, 87.14, VIA / 2)
    # Dp1 VDD exits west, clear of both interdigitated M2 electrodes.
    d.rect("M2", 0.8, 97.6, 9.0, 98.4)
    for col, pin_y in vdd_pins:
        x = gx(col)
        d.rect("M2", x - 0.4, gy(VDD_RAIL_ROW) - 0.4, x + 0.4, pin_y)
        for row in range(VDD_RAIL_ROW, ROW_HI + 1):
            router.own("VDDIO", 0, col, row)
        # Router.emit places Via2s at the nodes shared with the M3 rail.
    # VSS pins and the protected secondary anode reach the ordinary router.
    for col, pin_y in vss_pins:
        x = gx(col)
        d.rect("M1", x - 0.18, gy(ROW_HI) - 0.15, x + 0.18, pin_y)
        ctx.add_term(Term("VSS", [(col, ROW_HI)], "ESD.VSS"))
    if not secondary:
        return
    col = 52
    x, y = gx(col), gy(ROW_HI)
    d.rect("M2", x - 0.25, y - 0.25, x + 0.25, 67.0)
    d.rect_c("M1", x, y, 0.2)
    ctx.add_term(Term(ESD_DIODES["Dp2"], [(col, ROW_HI)], "Dp2.PAD"))


# --------------------------------------------------------------------------
# Router
# --------------------------------------------------------------------------
class Router:
    def __init__(self):
        self.owner = {}                     # (layer, c, r) -> net
        self.used_via1 = {}                 # (c, r) -> net
        self.failed = []

    def own(self, net, layer, c, r):
        self.owner[(layer, c, r)] = net

    def free(self, net, layer, c, r):
        if not (0 <= c < NCOL and 0 <= r <= ROW_HI):
            return False
        o = self.owner.get((layer, c, r))
        return o is None or o == net

    def route_net(self, net, terms, anchors):
        tree = set()
        for a in anchors:
            tree.add(a)
            self.own(net, *a)
        pending = list(terms)
        if not tree:
            if len(pending) < 2:
                return
            # Seed the tree with the terminal closest to the others' centroid.
            cs = [n for t in pending for n in t.nodes]
            mc = sum(c for c, _ in cs) / len(cs)
            mr = sum(r for _, r in cs) / len(cs)
            first = pending.pop(0)
            best = min(first.nodes, key=lambda n: abs(n[0] - mc) + abs(n[1] - mr))
            self.seed(net, best, tree)
        # Order remaining terminals nearest-first to the tree.
        while pending:
            pending.sort(key=lambda t: min(abs(n[0] - m[0]) + abs(n[1] - m[1])
                                           for n in t.nodes for m in list(tree)[:400]))
            t = pending.pop(0)
            res = self.dijkstra(net, t, tree)
            if res is None:
                self.failed.append((net, t.tag, [(n, self.owner.get((0,)+n)) for n in t.nodes][:6]))
                continue
            path, src = res
            self.used_via1[(src[1], src[2])] = net
            for node in path:
                self.own(net, *node)
                tree.add(node)

    def seed(self, net, node, tree):
        n = (0, node[0], node[1])
        self.own(net, *n)
        self.used_via1[node] = net
        tree.add(n)

    def dijkstra(self, net, term, tree):
        pq = []
        dist = {}
        prev = {}
        for (c, r) in term.nodes:
            n = (0, c, r)
            if self.free(net, 0, c, r):
                dist[n] = 0.0
                heapq.heappush(pq, (0.0, n))
        while pq:
            dd, n = heapq.heappop(pq)
            if dd > dist.get(n, 1e18):
                continue
            if n in tree:
                path = [n]
                while n in prev:
                    n = prev[n]
                    path.append(n)
                return path, path[-1]
            L, c, r = n
            cand = []
            for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                horiz = dr == 0
                pref = (L == 1) == horiz         # M3 horizontal, M2 vertical
                cand.append(((L, c + dc, r + dr), 1.0 if pref else 2.5))
            cand.append((((1 - L), c, r), 4.0))
            for m, cost in cand:
                if not self.free(net, *m):
                    continue
                if not (ROW_LO - 3 <= m[2] <= ROW_HI):
                    continue
                nd = dd + cost
                if nd < dist.get(m, 1e18) - 1e-12:
                    dist[m] = nd
                    prev[m] = n
                    heapq.heappush(pq, (nd, m))
        return None

    def emit(self, d):
        """Write wires/vias for every owned node connected by the recorded paths."""
        # Re-derive geometry from node ownership: neighbours of the same net on the same
        # layer are joined; a node owned on both layers gets a Via2.
        keys = set(self.owner)
        for (L, c, r), net in self.owner.items():
            x, y = gx(c), gy(r)
            lay = "M2" if L == 0 else "M3"
            for dc, dr in ((1, 0), (0, 1)):
                m = (L, c + dc, r + dr)
                if self.owner.get(m) == net:
                    d.rect(lay, x - WIRE / 2, y - WIRE / 2, gx(c + dc) + WIRE / 2, gy(r + dr) + WIRE / 2)
            if (1 - L, c, r) in keys and self.owner[(1 - L, c, r)] == net and L == 0:
                d.rect_c("V2", x, y, VIA / 2)
                d.rect_c("M2", x, y, LANDING / 2)
                d.rect_c("M3", x, y, WIRE / 2)
        for (c, r), net in self.used_via1.items():
            x, y = gx(c), gy(r)
            d.rect_c("V1", x, y, VIA / 2)
            d.rect_c("M2", x, y, LANDING / 2)


# --------------------------------------------------------------------------
# Unit cells
# --------------------------------------------------------------------------
def power_strap(ctx, net, band_y0, band_y1, rail_y, stack):
    """A TopMetal1 power band over the rail `net` and the stack that joins them (#609).

    The band runs edge to edge (`band_y0..band_y1`) and carries the rail's name on
    `TM1lbl`, beside the rail's own `M3lbl`. `rail_y` is the rail's centre, where the
    Via3 row lands. `stack` is (topvia1_y, metal4_y, metal5_y): the TopVia1 and Via4 row
    and the y span of the two landings that enclose it and the Via3 row.
    """
    d = ctx.d
    d.rect("TM1", 0, band_y0, CELL_W, band_y1)
    d.text("TM1lbl", 1.0, (band_y0 + band_y1) / 2, net)
    x0, x1 = STRAP_X0 - 0.6, r3(STRAP_X0 + STRAP_PITCH * (STRAP_N - 1) + 0.6)
    tv1_y, m4, m5 = stack
    d.rect("M4", x0, m4[0], x1, m4[1])
    d.rect("M5", x0, m5[0], x1, m5[1])
    for i in range(STRAP_N):
        x = r3(STRAP_X0 + STRAP_PITCH * i)
        d.rect_c("V3", x, rail_y, STACK_CUT / 2)
        d.rect_c("V4", x, tv1_y, STACK_CUT / 2)
        d.rect_c("TV1", x, tv1_y, STACK_TV1 / 2)


def rails_and_pad(ctx, router, tx, *, shelves=()):
    d = ctx.d
    # Cell boundary.
    d.rect("Bnd", 0, 0, CELL_W, CELL_H)
    # VSS / VDDIO rails (Metal3, 1.6 um, edge to edge so abutted cells share them).
    for net, row in (("VSS", VSS_RAIL_ROW), ("VDDIO", VDD_RAIL_ROW)):
        d.rect("M3", 0, gy(row) - 0.8, CELL_W, gy(row) + 0.8)
        d.text("M3lbl", 1.0, gy(row), net)
        for r in (row - 1, row, row + 1):
            for c in range(NCOL):
                router.own(net, 1, c, r)
                ctx.anchor(net, 1, c, r)
    # Control tracks (TX only): 0.3 wide Metal3 across the cell.
    if tx:
        for net, row in TRACK_ROWS.items():
            d.rect("M3", 0, gy(row) - 0.15, CELL_W, gy(row) + 0.15)
            d.text("M3lbl", 1.0, gy(row), net)
            for c in range(NCOL):
                router.own(net, 1, c, row)
                ctx.anchor(net, 1, c, row)
    # Power straps (#609). The VDDIO band hangs below the pad's TopMetal1 by TM1.b and
    # keeps its TopVia1 row inside itself, so its Via3 row on the rail is the one offset;
    # the Metal4 landing bridges the two rows and stops 0.8 short of the pad's Metal4
    # plate (M4.f, 0.60 for a parallel run past 10 um). The VSS stack is straight.
    vdd_top = r3(PAD_UPPER[1] - TM1_SPACE - 0.16)
    tv1_y = r3(vdd_top - VDD_TV1_INSET)
    power_strap(ctx, "VDDIO", r3(vdd_top - STRAP_W), vdd_top, gy(VDD_RAIL_ROW),
                (tv1_y, (r3(tv1_y - 0.47), r3(PAD_PLATE[1] - 0.8)), (r3(tv1_y - 0.47), r3(tv1_y + 0.43))))
    power_strap(ctx, "VSS", 0.0, STRAP_W, gy(VSS_RAIL_ROW),
                (gy(VSS_RAIL_ROW), (gy(VSS_RAIL_ROW) - 1.1, gy(VSS_RAIL_ROW) + 1.1),
                 (gy(VSS_RAIL_ROW) - 1.1, gy(VSS_RAIL_ROW) + 1.1)))
    # Pad stack: M3/M4/M5 plates and via arrays up to the exposed TopMetal2.
    px0, py0, px1, py1 = PAD_PLATE
    for lay in ("M3", "M4"):
        if shelves:
            for rectangle, _, _, _ in shelves:
                d.rect(lay, *rectangle)
        else:
            d.rect(lay, px0, py0, px1, py1)

    def varray(layer, size, pitch):
        nx = int((px1 - px0 - 1.2) // pitch) + 1
        ny = int((py1 - py0 - 1.2) // pitch) + 1
        for i in range(nx):
            for j in range(ny):
                x = px0 + 0.6 + pitch * i
                y = py0 + 0.6 + pitch * j
                d.rect(layer, x, y, x + size, y + size)
    for layer in ("V3", "V4"):
        if shelves:
            for _, x0, y0, columns in shelves:
                for i in range(columns):
                    for j in range(3):
                        d.rect_c(layer, x0 + i * 0.5, y0 + j * 0.5, VIA / 2)
        else:
            varray(layer, 0.19, 1.2)
    varray("TV1", 0.42, 1.2)
    # Pad.kR keeps each 0.90 um cut outside the bond opening. The four
    # centered rows leave 0.25 um to Passiv and 1.45 um of metal enclosure.
    x0, y0, x1, y1 = PAD_OPEN
    for i in range(12):
        offset = 1.80 + 2.4 * i
        for x in (x0 - 0.70, x1 + 0.70):
            d.rect_c("TV2", x, y0 + offset, 0.45)
        for y in (y0 - 0.70, y1 + 0.70):
            d.rect_c("TV2", x0 + offset, y, 0.45)
    for layer in ("M5", "TM1", "TM2", "dfpad"):
        d.rect(layer, *PAD_UPPER)
    d.rect("Pas", *PAD_OPEN)
    d.text("TM1lbl", (PAD_UPPER[0] + PAD_UPPER[2]) / 2, (PAD_UPPER[1] + PAD_UPPER[3]) / 2, "PAD")
    if shelves:
        px0, py0, px1, _ = shelves[0][0]
    for c in range(NCOL):
        if px0 + 0.15 <= gx(c) <= px1 - 0.15:
            for r in range(ROW_HI, ROW_HI + 1):
                if gy(r) >= py0 + 0.15:
                    router.own("PAD", 1, c, r)
                    ctx.anchor("PAD", 1, c, r)


def add_pin(ctx, router, net, col):
    """Bottom-edge Metal2 pin stub at grid column `col` up to the first routable row."""
    d = ctx.d
    x = gx(col)
    d.rect("M2", x - WIRE / 2, 0, x + WIRE / 2, gy(ROW_LO) + WIRE / 2)
    d.rect("M2pin", x - WIRE / 2, 0, x + WIRE / 2, 1.0)
    d.text("M2lbl", x, 0.5, net)
    for r in range(0, ROW_LO + 1):
        router.own(net, 0, col, r)
    ctx.anchor(net, 0, col, ROW_LO)


def build_unit(layout, primitive, name, tx, rxbuild=None):
    cell = layout.create_cell(name)
    d = Draw(layout, cell)
    ctx = Ctx(d)
    router = Router()
    rails_and_pad(ctx, router, tx)

    # --- ESD block (aib_pad_esd) --------------------------------------------
    # Type, W, L, ng, size and nets come from the checked device table; only the
    # placement (x, source row, gate row) is local to the drawing.
    pad_diodes(ctx, router, primitive)

    def put_esd_mos(entry, x0, rs, grow, drain_extra=0.0):
        nm, typ, w, l, ng, nets = entry
        return mos(ctx, typ, w, l, ng, x0, rs, nets, nm, gate_row=grow, drain_extra=drain_extra)

    band_row = 5
    # Mn1: grounded-gate nmos (D=PAD, G=S=B=VSS), the PAD-to-VSS drain-junction diode.
    put_esd_mos(ESD_MN1, 4.4, band_row + 5, band_row + 8, drain_extra=2.0 if tx else 0.0)
    # Clamp -- drawn with its own l, longer than the logic devices'.
    put_esd_mos(ESD_CLAMP, 24.65, band_row + 1, band_row + 6)
    # Resd and the secondary grounded-gate NMOS.
    rname, rw, rl, ra, rb = ESD_RES
    rppd(ctx, rname, rw, rl, 24.85, band_row + 15, ra, rb)
    put_esd_mos(ESD_MN2, 51.0, band_row + 8, band_row + 11)
    if tx:
        build_tx(ctx, router)
    else:
        (rxbuild or build_rx_data)(ctx, router)
    route_unit(ctx, router)
    return cell


def route_unit(ctx, router):
    allt = {}
    for t in ctx.terms:
        allt.setdefault(t.net, []).append(t)
    for t in ctx.terms:
        if len(t.nodes) <= 3:
            for (c, r) in t.nodes:
                router.own(t.net, 0, c, r)
    order = ["VDDIO", "VSS", "PAD"] + sorted(n for n in allt if n not in ("PAD", "VDDIO", "VSS"))
    for net in order:
        if net not in allt:
            continue
        router.route_net(net, allt[net], ctx.anchors.get(net, []))
    router.emit(ctx.d)
    if router.failed:
        raise ValueError(f"{ctx.d.cell.name}: unrouted terminals {router.failed}")


def wide_bus(ctx, router, net, layer, c0, c1, r0, r1):
    lay = "M2" if layer == 0 else "M3"
    ctx.d.rect(lay, gx(c0) - WIRE / 2, gy(r0) - WIRE / 2, gx(c1) + WIRE / 2, gy(r1) + WIRE / 2)
    for c in range(c0, c1 + 1):
        for r in range(r0, r1 + 1):
            router.own(net, layer, c, r)
            ctx.anchor(net, layer, c, r)


def via_grid(d, layer, c0, c1, r0, r1):
    for c in range(c0, c1 + 1):
        for r in range(r0, r1 + 1):
            d.rect_c(layer, gx(c), gy(r), VIA / 2)


def build_tx(ctx, router):
    dev = {n: (t, w, l, ng, nets) for n, t, w, l, ng, nets in TX_DEVICES}
    res = {n: (w, l, a, b) for n, w, l, a, b in TX_RES}
    add_pin(ctx, router, "DIN", col_of(4.0))

    def put(nm, x, row, grow=None, drain_extra=0.0):
        t, w, l, ng, nets = dev[nm]
        return mos(ctx, t, w, l, ng, r3(x), row, nets, nm, gate_row=grow, drain_extra=drain_extra)[0]

    def put_res(nm, x, row, strap_rows=None):
        w, l, a, b = res[nm]
        return rppd(ctx, nm, w, l, x, row, a, b, strap_rows=strap_rows)

    put("Mp", 5.0, 25, 27, drain_extra=2.0)
    put("Mn", 28.0, 33, drain_extra=2.0)
    # Row 33 holds the four predriver pmos, then Mn at x = 28.0. The ng = 4
    # pull-ups Mnr1p / Mnr2p (#164) are 1.14 um wider each, so with the 2.0 um
    # device gap this row used, Mnr2p's nwell bulk tap landed on Mn and shorted
    # DN to VDDIO through a 0.01 um metal1 overlap (#187). The #713 resize
    # (ng = 6 pull-ups, one-finger Mnd1p / Mnd2p) lengthens the chain by a
    # further 1.14 um: Mnd1p starts at x = 5.1 and the gaps behind it close to
    # 1.0 um, so the last bulk tap stays on the grid column it had, clear of Mn.
    x = 3.9
    for nm, gap in (("Mnd1p", 1.2), ("Mnd2p", 1.0), ("Mnr1p", 1.0), ("Mnr2p", 1.0)):
        x = put(nm, x + gap, 33)
    x = 3.5
    for nm in ("Mnd1n", "Mnd2n", "Mnr1n", "Mnr2n"):
        x = put(nm, x + 2.0, 44)
    x = 3.0
    for nm in ("Mi1p", "Mi1n", "Mpu", "Mpd"):
        x = put(nm, x + 1.5, 53)
    put_res("Rpu", 28.0, 56)
    put_res("Rpd", 28.0, 58)
    put_res("Rsp", 45.0, 41, strap_rows=(35, 47))
    put_res("Rsn", 50.5, 41, strap_rows=(35, 47))

    d = ctx.d
    # Wide M2/M3 output buses for DP, DN and PAD (T-08 post-layout resistance).
    # DP: Mp drain (c=22..40, r=28..30) -> Rsp.L (c=53..54, r=28..47).
    wide_bus(ctx, router, "DP", 0, 22, 40, 28, 30)
    via_grid(d, "V1", 22, 40, 28, 30)
    wide_bus(ctx, router, "DP", 1, 22, 54, 28, 30)
    via_grid(d, "V2", 22, 40, 28, 30)
    wide_bus(ctx, router, "DP", 0, 53, 54, 28, 47)
    via_grid(d, "V2", 53, 54, 28, 30)

    # DN: Mn drain (c=35..48, r=36..38) -> Rsn.L (c=60..61, r=35..47).
    wide_bus(ctx, router, "DN", 0, 35, 48, 36, 38)
    via_grid(d, "V1", 35, 48, 36, 38)
    wide_bus(ctx, router, "DN", 1, 35, 61, 36, 38)
    via_grid(d, "V2", 35, 48, 36, 38)
    wide_bus(ctx, router, "DN", 0, 60, 61, 35, 47)
    via_grid(d, "V2", 60, 61, 36, 38)

    # PAD: Rsp.R / Rsn.R -> PAD_PLATE (r=66) and ESD (Mn1.D, Resd.L).
    wide_bus(ctx, router, "PAD", 0, 56, 58, 13, 66)
    wide_bus(ctx, router, "PAD", 1, 46, 58, 66, 66)
    via_grid(d, "V2", 56, 58, 66, 66)
    wide_bus(ctx, router, "PAD", 0, 63, 64, 35, 47)
    wide_bus(ctx, router, "PAD", 1, 56, 64, 41, 43)
    via_grid(d, "V2", 56, 58, 41, 43)
    via_grid(d, "V2", 63, 64, 41, 43)
    wide_bus(ctx, router, "PAD", 1, 6, 58, 13, 15)
    via_grid(d, "V2", 56, 58, 13, 15)
    wide_bus(ctx, router, "PAD", 0, 6, 10, 14, 15)
    via_grid(d, "V1", 6, 10, 14, 15)
    via_grid(d, "V2", 6, 10, 14, 15)
    wide_bus(ctx, router, "PAD", 0, 29, 29, 13, 20)
    via_grid(d, "V2", 29, 29, 13, 15)
    via_grid(d, "V1", 29, 29, 20, 20)


def build_rx_inv(ctx, router):
    """The clock-pair unit: the committed inverter receiver as drawn before the #398 split."""
    # Bring the clock RX pad feed under the M3 landing on M2. This places
    # the Via2 inside the plate and removes the short M3 exit (Pad.fR).
    wide_bus(ctx, router, "PAD", 0, col_of(3.6), col_of(6.8), ROW_HI, ROW_HI)
    dev = {n: (t, w, l, ng, nets) for n, t, w, l, ng, nets in RX_INV_DEVICES}
    add_pin(ctx, router, "DOUT", col_of(4.0))
    x = 3.5
    for nm in ("Mi1p", "Mi2p"):
        t, w, l, ng, nets = dev[nm]
        x = mos(ctx, t, w, l, ng, r3(x + 2.0), 33, nets, nm)[0]
    x = 3.5
    for nm in ("Mi1n", "Mi2n"):
        t, w, l, ng, nets = dev[nm]
        x = mos(ctx, t, w, l, ng, r3(x + 2.0), 44, nets, nm)[0]


def build_rx_data(ctx, router, *, input_pair=("Mnp", "Mnn")):
    """The data unit: the adopted supply-referenced receiver (#398). The divider runs the
    full cell width below the ESD band; the pair/mirror/restore stack sits above it."""
    dev = {n: (t, w, l, ng, nets) for n, t, w, l, ng, nets in RX_DATA_DEVICES}
    res = {n: (w, l, a, b) for n, w, l, a, b in RX_DATA_RES}
    add_pin(ctx, router, "DOUT", col_of(4.0))

    def put(nm, x, row):
        t, w, l, ng, nets = dev[nm]
        return mos(ctx, t, w, l, ng, r3(x), row, nets, nm)[0]

    rppd(ctx, "Rdiv1", *res["Rdiv1"][:2], 3.5, 23, res["Rdiv1"][2], res["Rdiv1"][3])
    rppd(ctx, "Rdiv2", *res["Rdiv2"][:2], 3.5, 25, res["Rdiv2"][2], res["Rdiv2"][3])
    # The mirror row: load, restore PMOS, then the DR-0042 pair east of it.
    x = 3.5
    for nm in ("Mlp", "Mln", "Mi2p", "Mpp", "Mpn"):
        x = put(nm, x + 2.0, 29) + 0.6
    x = 3.5
    x = put("Mtail", x, 33) + 2.0
    for transistor in input_pair:
        x = put(transistor, x, 36) + 2.0
    put("Mi2n", x, 40)


def place(parent, child, slot, mirrored, width):
    """Instance of a 55 um unit/pair `child` at pitch slot `slot` (mirrored about its own
    vertical centre line when `mirrored`)."""
    k = 1.0 / DBU
    x = int(round(slot * CELL_W * k))
    if mirrored:
        w = int(round(width * k))
        t = db.Trans(db.Trans.M90, x + w, 0)
    else:
        t = db.Trans(db.Trans.R0, x, 0)
    parent.insert(db.CellInstArray(child.cell_index(), t))


def named_port(d, layer, x, y, name):
    # A coincident landing presents the metal and its name at this hierarchy level.
    d.rect_c(layer, x, y, 0.10)
    d.text(layer + "lbl", x, y, name)


def shared_ports(d, tx):
    for net, row in (("VSS", VSS_RAIL_ROW), ("VDDIO", VDD_RAIL_ROW)):
        named_port(d, "M3", 1.0, gy(row), net)
    if tx:
        for net, row in TRACK_ROWS.items():
            named_port(d, "M3", 1.0, gy(row), net)


def slot_ports(d, slot, mirrored, pad_number, signal, signal_number, pad_port=True):
    def local_x(x):
        return slot * CELL_W + (CELL_W - x if mirrored else x)

    def numbered(net, index):
        return f"{net}${index}" if index else net

    if pad_port:
        named_port(d, "TM1", local_x((PAD_UPPER[0] + PAD_UPPER[2]) / 2),
                   (PAD_UPPER[1] + PAD_UPPER[3]) / 2, numbered("PAD", pad_number))
    named_port(d, "M2", local_x(gx(col_of(4.0))), 0.5, numbered(signal, signal_number))


def build_pair(layout, name, unit):
    """clk | clkb pair of two unit cells; slot parity follows the column (left cell mirrored)."""
    cell = layout.create_cell(name)
    place(cell, unit, 0, True, CELL_W)
    place(cell, unit, 1, False, CELL_W)
    d = Draw(layout, cell)
    tx = name == "aib_io_tx_clk"
    shared_ports(d, tx)
    for slot in (0, 1):
        slot_ports(d, slot, slot == 0, slot, "DIN" if tx else "DOUT", slot if tx else 1 - slot)
    d.rect("Bnd", 0, 0, 2 * CELL_W, CELL_H)
    return cell


def build_column(layout, name, unit, pair, role):
    """24 slots: 11 data, clk/clkb pair, 9 data, 2 spare (DR-0016). Slot k is mirrored when k is
    odd, so the column is mirror-symmetric about its centre (slot k <-> slot 23-k).

    Wires 0..21 run monotonically along the column -- data bits 0..19 on wires 0..19 and the two
    spares as wires 20, 21 -- with both spares adjacent at the high-slot end (DR-0016: the shift
    always runs toward the spares, so repairing a fault at bit `pos` must be a two-cell move of
    bits `pos..19`, which only a monotonic run of wires gives). The clk/clkb pair sits at the
    centre of the 22 I/O cells, which is the matched span of the clock tree (DR-0010 Amendment,
    2026-11-01). Only the slot assignment is asymmetric: every non-clock slot holds the same unit
    cell at the same parity, so the drawn geometry is mirror-symmetric either way."""
    cell = layout.create_cell(name)
    n_slots = 11 + 2 + 9 + 2
    d = Draw(layout, cell)
    names = ([f"D{i}" for i in range(11)] + ["CLK", "CLKB"]
             + [f"D{i}" for i in range(11, 20)] + ["SP0", "SP1"])
    k = 0
    while k < n_slots:
        if k == 11:
            place(cell, pair, 11, True, 2 * CELL_W)
            k += 2
            continue
        place(cell, unit, k, k % 2 == 1, CELL_W)
        k += 1
    for k, nm in enumerate(names):
        d.text("SlotText", k * CELL_W + CELL_W / 2, CELL_H / 2, f"{role}_{nm}")
    return cell


def pad_centre_x(slot):
    return slot * CELL_W + (CELL_W - (PAD_UPPER[0] + PAD_UPPER[2]) / 2 if slot % 2 else
                            (PAD_UPPER[0] + PAD_UPPER[2]) / 2)


def l1_plan():
    """The 24 L1 lanes: (width_nm, [lane]), every lane the same drawn TopMetal2 length.

    Lane k is one path from TX pad k to RX pad k (24 slots apart) with no via: up from the TX
    pad, right along its own band above the pads, down around the right end of the RX column,
    left below the cells and up into the RX pad. The bands nest (lane 0 highest and outermost,
    lane 23 lowest and innermost), which is what keeps 24 such paths from crossing on one
    layer; it also makes each lane longer than the one inside it, so lanes 1..23 carry a series
    meander on their band whose teeth bring them to lane 0's length. The tallest tooth lifts
    every band above it, which the loop solves. All arithmetic is in integer nm, so the lengths
    are exactly equal after rounding; the width is solved so each lane draws L1_SQUARES squares.
    """
    n_lane, nm = 24, 1000
    s = int(round(L1_S * nm))
    cx = int(round((PAD_UPPER[0] + PAD_UPPER[2]) / 2 * nm))
    a = [int(round(pad_centre_x(k) * nm)) for k in range(n_lane)]
    w = 4.0
    for _ in range(20):
        width = int(round(w * nm)) // 2 * 2     # even, so the half-width is a whole nm
        p = width + s
        hmin = width + s + int(round(L1_TOOTH_MARGIN * nm))
        step = 6 * p + int(round(2 * CELL_W * nm))
        lanes = [dict(k=k, a=a[k], b=a[k] + int(round(24 * CELL_W * nm)),
                      x=int(round((48 * CELL_W + L1_MARGIN) * nm)) + (23 - k) * p, teeth=[])
                 for k in range(n_lane)]
        for k in range(1, n_lane):
            lane = lanes[k]
            n0 = (k * step + 2 * (lane["a"] - (k * int(round(CELL_W * nm)) + cx))
                  + 2 * sum(l["teeth"][0] for l in lanes[1:k]))
            n_box = (lane["x"] - lane["a"] - 2 * width - 2 * s) // p + 1
            n_lim = (n0 + 2 * hmin) // (hmin + s // 2)
            n = min(n_box, n_lim)
            n -= n % 2
            assert n >= 4, ("L1 comb does not fit lane", k)
            tall = -(-n0 // (n - 2))
            base, extra = divmod(n0 + tall, n - 1)
            assert base >= hmin and base + bool(extra) <= tall, ("L1 comb teeth", k)
            lane["teeth"] = [tall] + [base + (1 if i < extra else 0) for i in range(n - 1)]
        y = round((PAD_UPPER[3] + L1_EXIT) * nm)
        for k in range(n_lane - 1, -1, -1):
            lanes[k]["y"] = y
            if k:
                y += p + lanes[k]["teeth"][0]
        for lane in lanes:
            lane["yl"] = -s - width - (23 - lane["k"]) * p
        length = [lane_length(lane, width) for lane in lanes]
        w = round(length[0] / nm / L1_SQUARES / L1_W_STEP) * L1_W_STEP
    return width, lanes


def lane_rects(lane, width):
    """The lane's TopMetal2 rectangles in integer nm (x0, y0, x1, y1), tiling the path without
    overlap: the two pad stubs, then the upper band carrying the meander, the right stub and the
    lower band. The meander is in series: the band stops at the first tooth and resumes after
    the last, the teeth stand on the band level, and each gap is bridged by one link,
    alternately at a tooth top and at the band level, so the current must climb every tooth."""
    w2 = width // 2
    y, yl, x, a, b = lane["y"], lane["yl"], lane["x"], lane["a"], lane["b"]
    # The line starts at the plate edges; the plates themselves are the bond pads, not the line.
    pt, pb = round(PAD_UPPER[3] * 1000), round(PAD_UPPER[1] * 1000)
    r = [(a - w2, pt, a + w2, y), (b - w2, yl + width, b + w2, pb)]
    p = width + int(round(L1_S * 1000))
    teeth = lane["teeth"]
    x0 = a + width + int(round(L1_S * 1000))
    r.append((a - w2, y, x0 + w2 if teeth else x + w2, y + width))
    for i, tooth in enumerate(teeth):
        cx = x0 + i * p
        r.append((cx - w2, y + width, cx + w2, y + width + tooth))
        if i % 2 == 0:
            top = y + width + min(tooth, teeth[i + 1])
            r.append((cx + w2, top - width, cx + p - w2, top))          # link at the tooth top
        elif i + 1 < len(teeth):
            r.append((cx - w2, y, cx + p + w2, y + width))              # link at the band level
    if teeth:
        r.append((x0 + (len(teeth) - 1) * p - w2, y, x + w2, y + width))
    r += [(x - w2, yl + width, x + w2, y), (b - w2, yl, x + w2, yl + width)]
    return r


def lane_length(lane, width):
    """Drawn length of one lane in nm: its wire area divided by the width (exact: every
    rectangle is one width thick)."""
    return sum((x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in lane_rects(lane, width)) // width


def check_l1_plan(width, lanes):
    """Fail unless the plan is what the route claims: equal lengths, L1_SQUARES squares, and no
    two lanes closer than L1_S anywhere. Stdlib only, like check_against_netlists."""
    tooth_min = width + int(round(L1_S * 1000)) + int(round(L1_TOOTH_MARGIN * 1000))
    assert all(t >= tooth_min for l in lanes for t in l["teeth"]), "an L1 tooth is shorter than a pitch"
    lengths = [lane_length(l, width) for l in lanes]
    assert max(lengths) == min(lengths), ("L1 lanes differ in drawn length", lengths)
    squares = lengths[0] / width
    assert abs(squares - L1_SQUARES) < 0.01 * L1_SQUARES, ("L1 squares", squares)
    s = int(round(L1_S * 1000))
    grid = {}
    for i, lane in enumerate(lanes):
        for x0, y0, x1, y1 in lane_rects(lane, width):
            assert x1 > x0 and y1 > y0
            for gx_ in range((x0 - s) // 20000, (x1 + s) // 20000 + 1):
                for gy_ in range((y0 - s) // 20000, (y1 + s) // 20000 + 1):
                    grid.setdefault((gx_, gy_), []).append((i, x0, y0, x1, y1))
    for cells in grid.values():
        for ii, (i, ax0, ay0, ax1, ay1) in enumerate(cells):
            for j, bx0, by0, bx1, by1 in cells[ii + 1:]:
                if i != j:
                    assert max(ax0 - bx1, bx0 - ax1, ay0 - by1, by0 - ay1) >= s - 1, \
                        ("L1 lanes too close", i, j)
    return lengths[0] / width


def draw_l1_route(d, width, lanes):
    """Draw every lane; each pad stub is run on to the pad centre so it overlaps its plate."""
    yc = (PAD_UPPER[1] + PAD_UPPER[3]) / 2
    for lane in lanes:
        rects = lane_rects(lane, width)
        for i, (x0, y0, x1, y1) in enumerate(rects):
            if i == 0:
                y0 = yc * 1000
            elif i == 1:
                y1 = yc * 1000
            d.rect("TM2", x0 / 1000.0, y0 / 1000.0, x1 / 1000.0, y1 / 1000.0)


def lane_series(lane, width):
    """`lane_rects` in the order the current crosses them, TX plate edge to RX plate edge:
    [(x0, y0, x1, y1, side)], `side` the side of the rectangle the current enters by. The comb
    alternates a tooth and the link that leaves it, at a tooth top or at the band level."""
    w, w2 = width, width // 2
    y, yl, x, a, b = lane["y"], lane["yl"], lane["x"], lane["a"], lane["b"]
    pt, pb = round(PAD_UPPER[3] * 1000), round(PAD_UPPER[1] * 1000)
    p = w + int(round(L1_S * 1000))
    teeth = lane["teeth"]
    x0 = a + w + int(round(L1_S * 1000))
    out = [(a - w2, pt, a + w2, y, "bottom"),
           (a - w2, y, (x0 + w2) if teeth else (x + w2), y + w, "left")]
    for i, tooth in enumerate(teeth):
        cx = x0 + i * p
        if i % 2 == 0:
            top = y + w + min(tooth, teeth[i + 1])
            out += [(cx - w2, y + w, cx + w2, y + w + tooth, "bottom"),
                    (cx + w2, top - w, cx + p - w2, top, "left")]
        else:
            out.append((cx - w2, y + w, cx + w2, y + w + tooth, "top"))
            if i + 1 < len(teeth):
                out.append((cx - w2, y, cx + p + w2, y + w, "left"))
    if teeth:
        out.append((x0 + (len(teeth) - 1) * p - w2, y, x + w2, y + w, "left"))
    out += [(x - w2, yl + w, x + w2, y, "top"),
            (b - w2, yl, x + w2, yl + w, "right"),
            (b - w2, yl + w, b + w2, pb, "bottom")]
    return out


def lane_arc(lane, width, s):
    """(x, y, index) in nm of the point at path distance `s` from the TX plate edge, on the
    rectangle's centreline. The rectangles of `lane_series` count in order, each by its area
    over the width -- the accounting of `lane_length`, so a lane ends at exactly its drawn
    length -- then by the distance from the entered end inside the rectangle that holds `s`."""
    for i, (x0, y0, x1, y1, side) in enumerate(lane_series(lane, width)):
        length = (x1 - x0) * (y1 - y0) // width
        if s < length:
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            dx, dy = {"bottom": (cx, y0 + s), "top": (cx, y1 - s),
                      "left": (x0 + s, cy), "right": (x1 - s, cy)}[side]
            return dx, dy, i
        s -= length
    raise AssertionError(("path distance beyond the lane", lane["k"]))


def cmim_cap_ff(w, l):
    """The drawn cap_cmim's capacitance by the PDK model the extractor uses (cmim_core)."""
    return CMIM_AREA_FF_UM2 * (w / 1000.0) * (l / 1000.0) + CMIM_PERIM_FF_UM * 2 * (w + l) / 1000.0


def cmim_plates(w, l, rows, cols):
    """The cap_cmim plate set of drawn size w x l (nm), the way the PDK's cap_cmim PyCell lays it
    out, origin at the MIM's lower-left corner: {layer: [(x0, y0, x1, y1), ...]}. Metal5 encloses
    the MIM by Mim_c. The Vmim cuts are TV1_a squares at the PyCell's 0.84 um spacing, inset
    Mim_d and centred in the plate, `rows` of them across the band and `cols` along it; the
    TopMetal1 island lies TV1_d beyond the outer cuts, so it is centred on the plate and never
    leaves it."""
    over, pitch, cut, enc = MIM_CUT_INSET, MIM_CUT_PITCH, MIM_CUT, ISLAND_ENC

    def run(n):
        return n * pitch - (pitch - cut) + 2 * over

    assert run(cols) <= w and run(rows) <= l, ("the Vmim array does not fit the plate", w, l)
    xs = [over + (w - run(cols)) // 2 + pitch * i for i in range(cols)]
    ys = [over + (l - run(rows)) // 2 + pitch * j for j in range(rows)]
    island = (xs[0] - enc, ys[0] - enc, xs[-1] + cut + enc, ys[-1] + cut + enc)
    assert 0 <= island[0] and 0 <= island[1] and island[2] <= w and island[3] <= l, "the island leaves the plate"
    return dict(MIM=[(0, 0, w, l)],
                M5=[(-MIM_ENC, -MIM_ENC, w + MIM_ENC, l + MIM_ENC)],
                Vmim=[(x, y, x + cut, y + cut) for y in ys for x in xs],
                TM1=[island])


def tap_box(x, y):
    """The TopVia2 of a tap at (x, y) with the enclosure TV2.c asks of the TopMetal2 above it."""
    e = L1_TAP_VIA // 2 + L1_TAP_ENC
    return (x - e, y - e, x + e, y + e)


def covers(rects, box):
    """Whether the closed rectangles cover the closed box: exact, a sweep over the rectangles'
    x-edges inside the box, each slab having to be covered in y by the rectangles spanning it."""
    x0, y0, x1, y1 = box
    xs = sorted({x for r in rects for x in (r[0], r[2]) if x0 < x < x1} | {x0, x1})
    for a, b in zip(xs, xs[1:]):
        y = y0
        for lo, hi in sorted((max(y0, r[1]), min(y1, r[3])) for r in rects if r[0] <= a and b <= r[2]):
            if lo > y:
                break
            y = max(y, hi)
        if y < y1:
            return False
    return True


def overlap(p, q):
    return p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3]


def gap(p, q):
    return max(p[0] - q[2], q[0] - p[2], p[1] - q[3], q[1] - p[3])


def l1_cap_plan(width, lanes, tap):
    """[(k, x, y, plates)] for taps at path distance `tap` from the TX plate edge: (x, y) in nm
    the centre of the lane's MIM and of the TopVia2 that taps it."""
    return [(lane["k"], *lane_arc(lane, width, tap)[:2],
             cmim_plates(L1_CAP_W, L1_CAP_L, L1_CAP_ROWS, L1_CAP_COLS)) for lane in lanes]


def cap_stacks(plan):
    """Per lane, in nm: the TopMetal1 island, the MIM and the Metal5 around a tap's centre."""
    half = L1_CAP_W // 2
    out = []
    for k, x, y, plates in plan:
        ox, oy = x - half, y - L1_CAP_L // 2
        out.append(dict(k=k,
                        island=(ox + plates["TM1"][0][0], oy + plates["TM1"][0][1],
                                ox + plates["TM1"][0][2], oy + plates["TM1"][0][3]),
                        mim=(ox, oy, ox + L1_CAP_W, oy + L1_CAP_L),
                        m5=(ox - MIM_ENC, oy - MIM_ENC, ox + L1_CAP_W + MIM_ENC, oy + L1_CAP_L + MIM_ENC)))
    return out


def cap_plan_ok(width, lanes, tap):
    """Whether taps at path distance `tap` hold: every lane's TopMetal2 encloses its TopVia2,
    and no two lanes' capacitors lie under one another's band or closer than the deck asks
    (MIM to MIM by Mim.b, Metal5 to Metal5 by Mn.f, island to island by TM1.b, an island to
    another lane's MIM by MIM.e)."""
    plan = l1_cap_plan(width, lanes, tap)
    stacks = cap_stacks(plan)
    for lane, (k, x, y, _) in zip(lanes, plan):
        if not covers(lane_rects(lane, width), tap_box(x, y)):
            return False
    for i, a in enumerate(stacks):
        for b in stacks:
            if a is not b and any(overlap(a[key], r) for key in ("island", "mim", "m5") for r in lane_rects(lanes[b["k"]], width)):
                return False
        for b in stacks[i + 1:]:
            if any(gap(a[p], b[q]) < lim for p, q, lim in
                   (("mim", "mim", 600), ("m5", "m5", 600), ("island", "island", 1640),
                    ("island", "mim", 600), ("mim", "island", 600))):
                return False
    return True


def l1_cap_tap(width, lanes):
    """The path distance of every compensation capacitor's tap from the TX plate edge, in nm:
    the lane's midpoint, or the nearest distance (in L1_TAP_STEP) at which `cap_plan_ok` holds."""
    mid = lane_length(lanes[0], width) // 2
    for n in range(0, L1_TAP_REACH // L1_TAP_STEP + 1):
        for sign in ((1,) if n == 0 else (1, -1)):
            tap = mid + sign * n * L1_TAP_STEP
            if cap_plan_ok(width, lanes, tap):
                return tap
    raise AssertionError(("no path distance near the midpoint holds a capacitor plan", L1_TAP_REACH))


def check_l1_caps(width, lanes, plan):
    """Fail unless the capacitor plan is what it claims. Stdlib only, like check_l1_plan."""
    tap = l1_cap_tap(width, lanes)
    assert plan == l1_cap_plan(width, lanes, tap), "the plan is not the one at the common path distance"
    assert abs(tap - lane_length(lanes[0], width) // 2) <= L1_TAP_REACH
    stacks = cap_stacks(plan)
    for lane, (k, x, y, plates) in zip(lanes, plan):
        assert lane["k"] == k and plates == plan[0][3], ("the capacitors are not all alike", k)
        series = lane_series(lane, width)
        assert sorted(r[:4] for r in series) == sorted(lane_rects(lane, width)), ("lane_series is not lane_rects", k)
        assert sum((x1 - x0) * (y1 - y0) for x0, y0, x1, y1, _ in series) // width == lane_length(lane, width)
        island, via = stacks[k]["island"], (x - L1_TAP_VIA // 2, y - L1_TAP_VIA // 2, x + L1_TAP_VIA // 2, y + L1_TAP_VIA // 2)
        e = L1_TAP_ENC
        assert covers(lane_rects(lane, width), tap_box(x, y)), ("TopVia2 leaves the lane", k)
        assert island[0] <= via[0] - e and island[1] <= via[1] - e and via[2] + e <= island[2] \
            and via[3] + e <= island[3], ("the island does not enclose TopVia2", k)
    assert cap_plan_ok(width, lanes, tap), "two lanes' capacitors conflict"
    # The VSS network: the trunk stands outside the column beyond every plate, the connector
    # overlaps the rail, and the trunk spans the rail up to the highest lane's track.
    rail_y = round(gy(VSS_RAIL_ROW) * 1000)
    ys = [y for _, _, y, _ in plan]
    assert L1_VSS_TRUNK_X > 48 * CELL_W * 1000 and L1_VSS_TRUNK_X > max(x for _, x, _, _ in plan) + L1_CAP_W // 2, \
        "the VSS trunk is inside the column or under a plate"
    assert rail_y + VSS_TRACK_W // 2 >= round((gy(VSS_RAIL_ROW) + 0.8) * 1000), "the connector does not meet the rail"
    assert rail_y - VSS_TRACK_W // 2 <= min(ys) - VSS_TRACK_W // 2, "the trunk's foot is above the lowest track"
    assert VSS_LANDING // 2 - (VSS_CUT_PITCH // 2 + VSS_CUT // 2) >= 240, "Metal4 does not enclose its Via3 by Mn.e"
    assert VSS_CUT_PITCH - VSS_CUT >= 220, "the VSS cuts are closer than Vn.b"
    return cmim_cap_ff(L1_CAP_W, L1_CAP_L)


def draw_l1_caps(d, width, lanes, plan):
    """Draw the compensation capacitors and the VSS network under their bottom plates."""
    k_ = 1000.0
    trunk_x1 = L1_VSS_TRUNK_X + VSS_TRACK_W
    rail_y = round(gy(VSS_RAIL_ROW) * 1000)
    top = max(y for _, _, y, _ in plan) + VSS_TRACK_W // 2
    # The VSS rail ends at the column's right edge; the connector overlaps its last 2 um and
    # the trunk runs up outside the column, past the lowest lane's track to the highest.
    d.rect("M3", (48 * CELL_W * 1000 - VSS_TRACK_W) / k_, (rail_y - VSS_TRACK_W // 2) / k_,
           trunk_x1 / k_, (rail_y + VSS_TRACK_W // 2) / k_)
    d.rect("M3", L1_VSS_TRUNK_X / k_, (rail_y - VSS_TRACK_W // 2) / k_, trunk_x1 / k_, top / k_)
    for _, x, y, plates in plan:
        ox, oy = x - L1_CAP_W // 2, y - L1_CAP_L // 2
        for layer, rects in plates.items():
            for x0, y0, x1, y1 in rects:
                d.rect(layer, (ox + x0) / k_, (oy + y0) / k_, (ox + x1) / k_, (oy + y1) / k_)
        d.rect_c("TV2", x / k_, y / k_, L1_TAP_VIA / 2000.0)
        for dx in (-1, 1):
            for dy in (-1, 1):
                cx, cy = x + dx * VSS_CUT_PITCH // 2, y + dy * VSS_CUT_PITCH // 2
                d.rect_c("V4", cx / k_, cy / k_, VSS_CUT / 2000.0)
                d.rect_c("V3", cx / k_, cy / k_, VSS_CUT / 2000.0)
        d.rect_c("M4", x / k_, y / k_, VSS_LANDING / 2000.0)
        d.rect("M3", (x - VSS_TRACK_W // 2) / k_, (y - VSS_TRACK_W // 2) / k_,
               trunk_x1 / k_, (y + VSS_TRACK_W // 2) / k_)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--output", help="override the revision-specific GDS path")
    ap.add_argument("--check", action="store_true",
                    help="verify the device table against design/*.spice, the L1 route plan (24 lanes "
                         "of equal length) and its compensation capacitors (one per lane, at one path "
                         "distance) and exit 0; stdlib-only (klayout is imported only on the "
                         "geometry path), no layout is allocated and nothing is written")
    ap.add_argument("--data-rx", choices=("dr0034", "dr0043"), default="dr0034",
                    help="select the data pad revision for the column (the released stream uses dr0034)")
    args = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    check_against_netlists(os.path.join(here, "..", "design"), args.data_rx)
    width, lanes = l1_plan()
    squares = check_l1_plan(width, lanes)
    tap = l1_cap_tap(width, lanes)
    plan = l1_cap_plan(width, lanes, tap)
    cap_ff = check_l1_caps(width, lanes, plan)
    if args.check:
        return
    print(f"L1 route: width {width / 1000:g} um, {len(lanes)} lanes, {squares:.2f} squares each; "
          f"{len(lanes)} compensation capacitors of {L1_CAP_W / 1000:g} x {L1_CAP_L / 1000:g} um, "
          f"{cap_ff:.3f} fF each by cmim_core, tapped {tap / 1000:g} um from the TX plate edge "
          f"({100 * tap / lane_length(lanes[0], width):.2f} % of the lane)")
    global db
    import klayout.db as db
    layout = db.Layout()
    layout.dbu = DBU
    control = db.Layout()
    control.read(os.path.join(here, "lvs", "pdk_diodevdd_2kv.ctl.gds"))
    primitive = layout.create_cell("diodevdd_2kv")
    primitive.copy_tree(control.cell("diodevdd_2kv"))
    tx = build_unit(layout, primitive, "aib_io_tx", True)
    if args.data_rx == "dr0043":
        import sys
        sys.path.insert(0, here)
        from gen_data_rx import build
        rx = build(layout, primitive)
    else:
        rx = build_unit(layout, primitive, "aib_io_rx", False, build_rx_data)
    rxi = build_unit(layout, primitive, "aib_io_rx_inv", False, build_rx_inv)
    txp = build_pair(layout, "aib_io_tx_clk", tx)
    rxp = build_pair(layout, "aib_io_rx_clk", rxi)
    ctx_ = build_column(layout, "aib_io_column_tx", tx, txp, "TX")
    crx = build_column(layout, "aib_io_column_rx", rx, rxp, "RX")
    top = layout.create_cell("aib_io_column")
    top.insert(db.CellInstArray(ctx_.cell_index(), db.Trans(db.Trans.R0, 0, 0)))
    top.insert(db.CellInstArray(crx.cell_index(), db.Trans(db.Trans.R0, int(round(24 * CELL_W / DBU)), 0)))
    d = Draw(layout, top)
    shared_ports(d, True)
    for slot in range(48):
        # The central pair itself is mirrored: local slot 1 is first and
        # mirrored, local slot 0 is second and upright (same parity as data).
        tx_slot = slot < 24
        # The L1 route joins RX pad k to TX pad k on TopMetal2, so an RX pad of the column is an
        # internal node of lane k and carries no port of its own: one port, PAD k, per lane.
        slot_ports(d, slot, slot % 2 == 1, slot, "DIN" if tx_slot else "DOUT", slot % 24,
                   pad_port=tx_slot)
    draw_l1_route(d, width, lanes)
    draw_l1_caps(d, width, lanes, plan)
    opts = db.SaveLayoutOptions()
    opts.format = 'GDS2'
    opts.gds2_write_timestamps = False
    opts.gds2_libname = 'aib_io_column'
    output = 'aib_io_column_dr0043.gds' if args.data_rx == 'dr0043' else 'aib_io_column.gds'
    layout.write(args.output or os.path.join('layout', output), opts)


if __name__ == "__main__":
    main()
