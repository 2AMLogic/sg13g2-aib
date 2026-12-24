#!/usr/bin/env python3
"""Local diagnostic for the T-15 column-skew bench (item 6, issue #541).

Lane-to-lane skew across the 20 data lanes of the drawn I/O column when every slot
switches together, with the `VDDIO`/`VSS` rails modelled as the layout draws them: the
Metal3 strips and, since #609, the TopMetal1 power strap over each, in parallel. Each
invocation simulates one corner. `layout/pex/README.md` ("The T-15 column-skew bench")
quotes its output and states what it does not show.

Why the column is composed here rather than extracted. Under the pinned grader no
extraction of the assembled column yields a usable rail (README, same section): the
default star gives every device terminal its own leg to one ideal hub, so no lane
sees rail impedance; `--distributed-rc` spreads the net's series-sum resistance
along a chain through every terminal, which puts the Metal1/Metal2 terminal stubs
in series along the rail; `--resistance-graph` falls back to the legacy scalar. So
the lanes are the drawn cells `klt pex` extracts (`aib_io_tx`, `aib_io_rx`, and the
clk pair cells for the two centre slots), each with its own parasitics, and the rail
between them is built in the bench from what the stream draws: the strip's and the
strap's measured widths, the slot pitch and the deck's own sheet resistances. Nothing is
restated: the slot order and both widths are read from the stream
benches/extraction.json names, the sheet resistances from the pinned deck, the pin
lists and the extraction arguments from that manifest as well -- through the one
translation of it into `klt pex` arguments, `extraction_args.py`, which `run_pex.sh`
and `t24_reference_probe.py` use too -- and the PVT bundle from sim/pvt_full.py.

The strap joins its rail by one via stack per cell, so its resistance between two cells'
pins is in parallel with the strip's there; the stack's own resistance, a few milliohms
over nine cuts, and the cell's own piece of strap are in that cell's extracted netlist.

Feed assumptions, all declared. `layout/` defines no feed or power strap (DR-0038),
so three feeds are probed, each with zero feed impedance: one end, the centre, and
both ends. The TX and RX columns are fed at the same position and are otherwise
independent (two dies across the link). All 24 wires switch in every pattern.
CLK and SP0 follow D0, CLKB switches in the opposite direction to CLK, and SP1
follows D1. Every input swings between ground and the selected supply voltage.
Each wire has its own channel and a 5 fF receiver output load. The rails carry no
capacitance of their own beyond what each extracted cell brings to its own pins.

From the repo root, with `PDK_ROOT` set (`sim/README.md`) and ngspice on PATH, in
the pinned grader's environment (it supplies klayout and the deck):

    uvx --from klayout-tools==$(cat signoff/KLT_VERSION) python -I \\
        layout/pex/column_rail_probe.py [--process tt] [--supply-v 1.2] [--temperature 27]

`--selftest` exercises the bench builder on a synthetic plan: no klayout, PDK, klt
or ngspice.

`--write-plan` measures what the `klt pex` column leg (`gen_pex_benches.py`, `column_skew`)
is built from and writes it to benches/column_plan.json: the slot order and pitch, the rail
width, the deck's sheet resistance and the stream's sha256. The generator is PDK-free and
klayout-free, so it cannot measure the stream itself; it rebuilds the bench from the plan and
`--check` fails when the stream's hash moves, which is when the plan has to be written again.
`stimulus`, `wire_lane`, `polarities` and `rail_ladder` are that leg's switching and rail
model too, imported by the generator so the probe and the committed bench cannot disagree.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(HERE))
import extraction_args  # noqa: E402  (benches/extraction.json -> `klt pex` arguments; stdlib only)
import pvt_full  # noqa: E402  (the one PVT-FULL bundle definition; stdlib only)

COLUMN_CELL = "aib_io_column_tx"      # both columns carry the same slot order
UNIT_CELL = "aib_io_tx"
SLOT_LABEL, RAIL_LABEL, RAIL_LAYER = (126, 1), (30, 25), (30, 0)   # TM1lbl, M3lbl, Metal3
STRAP_LABEL, STRAP_LAYER = (126, 25), (126, 0)                     # TM1lbl, TopMetal1
METAL3 = 2          # klayout_tools/decks/sg13g2.py PARASITICS.metals, in stack order Metal1..TopMetal2
TOPMETAL1 = 5       # the strap's level in the same stack
RAILS = ("VDDIO", "VSS")
DATA_LANES, SLOTS = 20, 24
PAIR_SLOTS = (11, 12)          # the clk | clkb pair sits at the column centre (DR-0010)
PLAN = "benches/column_plan.json"   # the measured plan the `klt pex` column leg is built from
WIRES = [f"D{i}" for i in range(DATA_LANES)] + ["CLK", "CLKB", "SP0", "SP1"]
FEEDS = ("end", "centre", "both")
PATTERNS = ("all_rise", "all_fall", "alternate")
EDGE_NS, TRAN_NS = 2.0, 6.0    # one edge at 2 ns, 100 ps ramp, as sim/mc's single-edge benches
EXTRACTION_RECORD = HERE / "records/20261224T045053Z"


# --- the stream -----------------------------------------------------------------
def _layout(db, stream: Path):
    ly = db.Layout()
    ly.read(str(stream))
    return ly


def slot_plan(db, stream: Path) -> dict:
    """{"pitch_um", "slots": {slot: (wire, attach_x_um)}} of the column in `stream`, as drawn.

    The slot labels `<role>_<wire>` sit at each slot's centre. The clk | clkb pair
    is one two-slot cell, so its rail pin attaches at the column centre.
    """
    ly = _layout(db, stream)
    labels = sorted((s.text.x * ly.dbu, s.text.string.split("_", 1)[1])
                    for s in ly.cell(COLUMN_CELL).each_shape(ly.find_layer(*SLOT_LABEL)) if s.is_text())
    wires = [w for _, w in labels]
    if sorted(wires) != sorted(WIRES):
        raise SystemExit(f"column_rail_probe: the column carries {sorted(wires)}, not {sorted(WIRES)}")
    plan = {slot: (wire, x) for slot, (x, wire) in enumerate(labels) if slot not in PAIR_SLOTS}
    plan[PAIR_SLOTS[0]] = ("CLK|CLKB", (labels[11][0] + labels[12][0]) / 2)
    return {"pitch_um": labels[1][0] - labels[0][0], "slots": plan}


def rail_width_um(db, stream: Path) -> float:
    """The area-equivalent width of the unit cell's `VDDIO` rail, as drawn on Metal3.

    The strip is the full-cell-width Metal3 polygon carrying the cell's `VDDIO`
    label (layout/gen_io_column.py, `rails_and_pad`): its area over its length, so
    the router anchors that widen it are counted and a bounding box is not read
    as a rectangle.
    """
    ly = _layout(db, stream)
    cell = ly.cell(UNIT_CELL)
    label_y = [s.text.y for s in cell.each_shape(ly.find_layer(*RAIL_LABEL))
               if s.is_text() and s.text.string == "VDDIO"]
    right = cell.bbox().right
    strips = [p for p in db.Region(cell.begin_shapes_rec(ly.find_layer(*RAIL_LAYER))).merged().each()
              if p.bbox().left <= 0 and p.bbox().right >= right
              and any(p.bbox().bottom <= y <= p.bbox().top for y in label_y)]
    if len(label_y) != 1 or len(strips) != 1:
        raise SystemExit(f"column_rail_probe: {len(strips)} full-width Metal3 polygons carry the "
                         f"{len(label_y)} VDDIO label(s) in {UNIT_CELL}")
    return strips[0].area() * ly.dbu / strips[0].bbox().width()


def strap_width_um(db, stream: Path, net: str) -> float:
    """The area-equivalent width of the unit cell's `net` power strap, as drawn on TopMetal1.

    The strap is the full-cell-width TopMetal1 polygon carrying the `net` label
    (layout/gen_io_column.py, `power_strap`): it runs over the Metal3 rail, edge to edge
    like it, and joins it through one Via3/Via4/TopVia1 stack per cell, so between two
    cells' pins the two conductors carry the rail's current in parallel. Its area over its
    length, as `rail_width_um` reads the strip.
    """
    ly = _layout(db, stream)
    cell = ly.cell(UNIT_CELL)
    label_y = [s.text.y for s in cell.each_shape(ly.find_layer(*STRAP_LABEL))
               if s.is_text() and s.text.string == net]
    right = cell.bbox().right
    bands = [p for p in db.Region(cell.begin_shapes_rec(ly.find_layer(*STRAP_LAYER))).merged().each()
             if p.bbox().left <= 0 and p.bbox().right >= right
             and any(p.bbox().bottom <= y <= p.bbox().top for y in label_y)]
    if len(label_y) != 1 or len(bands) != 1:
        raise SystemExit(f"column_rail_probe: {len(bands)} full-width TopMetal1 polygons carry the "
                         f"{len(label_y)} {net} label(s) in {UNIT_CELL}")
    return bands[0].area() * ly.dbu / bands[0].bbox().width()


def metal3_sheet_ohm_sq() -> float:
    """The pinned deck's own Metal3 sheet resistance."""
    from klayout_tools.decks import sg13g2
    return sg13g2.PARASITICS.metals[METAL3].sheet_res_ohm_sq


def topmetal1_sheet_ohm_sq() -> float:
    """The pinned deck's own TopMetal1 sheet resistance."""
    from klayout_tools.decks import sg13g2
    return sg13g2.PARASITICS.metals[TOPMETAL1].sheet_res_ohm_sq


def rail_ohm_per_um(width: float, sheet: float, strap_width: float = 0.0, strap_sheet: float = 0.0) -> float:
    """One rail's resistance per um of column: the Metal3 strip in parallel with its TopMetal1 strap.

    A strap of zero width is no strap: the strip alone, as before the straps were drawn (#609).
    """
    conductance = width / sheet + (strap_width / strap_sheet if strap_width else 0.0)
    return 1.0 / conductance


def plan_ohm_per_slot(plan: dict, net: str) -> float:
    """What one slot of `net`'s rail measures on the plan: strip and strap in parallel."""
    return rail_ohm_per_um(plan["rail_width_um"], plan["metal3_sheet_ohm_sq"],
                           plan.get("strap_width_um", {}).get(net, 0.0),
                           plan.get("topmetal1_sheet_ohm_sq", 0.0)) * plan["pitch_um"]


def plan_strap(plan: dict, net: str) -> tuple:
    """The plan's (strap width, strap sheet resistance) of `net`'s rail; (0, 0) when the stream draws none."""
    return plan.get("strap_width_um", {}).get(net, 0.0), plan.get("topmetal1_sheet_ohm_sq", 0.0)


def measured_plan(plan: dict, width: float, sheet: float, stream: Path, klt_version: str,
                  strap_width: dict = None, strap_sheet: float = None) -> dict:
    """The `klt pex` column leg's plan as measured on `stream`: the shape of benches/column_plan.json.

    The slot order and attach points as drawn, the rail strip's width and the strap's, the
    deck's two sheet resistances, and the stream's own sha256 -- the one field a klayout-free
    reader can check against the stream, which is how gen_pex_benches.py --check knows the
    plan is stale. `strap_width` is {net: um} over RAILS; absent means the stream draws no strap.
    """
    return {"_comment": "Measured on the stream by column_rail_probe.py --write-plan; "
                        "gen_pex_benches.py builds the column_skew leg from it and --check "
                        "fails when layout_sha256 is no longer the stream's",
            "layout_sha256": hashlib.sha256(stream.read_bytes()).hexdigest(),
            "klt_version": klt_version,
            "pitch_um": plan["pitch_um"],
            "slots": [{"slot": slot, "wire": wire, "attach_x_um": x}
                      for slot, (wire, x) in sorted(plan["slots"].items())],
            "rail_width_um": width,
            "metal3_sheet_ohm_sq": sheet,
            "strap_width_um": strap_width or {net: 0.0 for net in RAILS},
            "topmetal1_sheet_ohm_sq": strap_sheet if strap_sheet is not None else 0.0}


def plan_of(db, stream: Path, klt_version: str) -> dict:
    """The plan measured on `stream` with klayout and the pinned deck: what --write-plan records."""
    return measured_plan(slot_plan(db, stream), rail_width_um(db, stream), metal3_sheet_ohm_sq(),
                         stream, klt_version,
                         {net: strap_width_um(db, stream, net) for net in RAILS}, topmetal1_sheet_ohm_sq())


def klt_version() -> str:
    """The klt this process runs under, whose deck the sheet resistance came from."""
    import importlib.metadata
    try:
        return importlib.metadata.version("klayout-tools")
    except importlib.metadata.PackageNotFoundError:
        return None


def check_plan(measured: dict, plan: dict) -> str:
    """Why `plan` is not what the stream measures, or "" when it is.

    The stream's hash first, since that is the one field a reader without klayout can
    check; then the geometry, for a plan written by an older probe or a different deck.
    """
    if plan.get("layout_sha256") != measured["layout_sha256"]:
        return "layout_sha256 is not the stream's"
    for key in ("pitch_um", "slots", "metal3_sheet_ohm_sq", "strap_width_um", "topmetal1_sheet_ohm_sq"):
        if plan.get(key) != measured[key]:
            return f"{key} differs"
    if abs(plan.get("rail_width_um", 0) - measured["rail_width_um"]) > 1e-9 * measured["rail_width_um"]:
        return "rail_width_um differs"
    return ""


def write_plan() -> int:
    """Measure the stream and write benches/column_plan.json for gen_pex_benches.py."""
    import klayout.db as db
    extraction = json.loads((HERE / "benches/extraction.json").read_text())
    plan = plan_of(db, extraction_args.layout(extraction), klt_version())
    path = HERE / PLAN
    path.write_text(json.dumps(plan, indent=2) + "\n")
    strip = plan["metal3_sheet_ohm_sq"] * plan["pitch_um"] / plan["rail_width_um"]
    straps = ", ".join(f"{net} {plan['strap_width_um'][net]:g} um" for net in RAILS)
    print(f"column_rail_probe: wrote {PLAN}: {len(plan['slots'])} slots at a {plan['pitch_um']:g} um "
          f"pitch, rail {plan['rail_width_um']:.4f} um wide ({strip:.4g} ohm per slot on Metal3 alone), "
          f"sheet {plan['metal3_sheet_ohm_sq']:g} ohm/sq; TopMetal1 straps {straps} at "
          f"{plan['topmetal1_sheet_ohm_sq']:g} ohm/sq, {plan_ohm_per_slot(plan, 'VDDIO'):.4g} ohm per slot "
          f"with the strap; stream {plan['layout_sha256'][:8]}..., deck klt {plan['klt_version']}")
    return 0


# --- the bench ------------------------------------------------------------------
def rail_ladder(attach_x: dict, column_um: float, width: float, sheet: float, strap=(0.0, 0.0)) -> list:
    """[(node_a, node_b, ohms)]: one rail from column end to end, a node per cell pin.

    The resistance between two attach points is the strip between them at
    `rail_ohm_per_um` -- the Metal3 strip in parallel with its TopMetal1 strap, `strap`
    being (width, sheet resistance), a zero width meaning none -- so sheet x (distance /
    width) when there is no strap; the stubs from the column ends to the first and last
    cell are included.
    """
    nodes = [("end0", 0.0)] + sorted(attach_x.items(), key=lambda kv: kv[1]) + [("end1", column_um)]
    per_um = rail_ohm_per_um(width, sheet, *strap)
    return [(a, b, per_um * (xb - xa)) for (a, xa), (b, xb) in zip(nodes, nodes[1:])]


def wire_lane(wire: str) -> int:
    """The data lane a slot's switching follows: D<i> is lane i, SP0 follows D0 and SP1 D1."""
    return int(wire[2:] if wire.startswith("SP") else wire[1:])


def stimulus(pattern: str, lane: int) -> tuple:
    """(supply-scaled source node, crossing) for the given lane's edge."""
    if pattern == "all_rise" or (pattern == "alternate" and lane % 2 == 0):
        return "d_up", "RISE"
    return "d_dn", "FALL"


def polarities(pattern: str) -> dict:
    """{wire: 1 | 0} over the 24 wires: 1 switches with the rising edge, 0 with the falling one.

    The switching assumption of every deck here: a spare follows its data lane, the clock
    follows D0 and clkb switches opposite to the clock.
    """
    pol = {w: int(stimulus(pattern, wire_lane(w))[0] == "d_up")
           for w in WIRES if not w.startswith("CLK")}
    pol["CLK"] = pol["D0"]
    pol["CLKB"] = 1 - pol["CLK"]
    return pol


def feed_taps(feed: str) -> tuple:
    """The rail nodes the ideal supply is connected to under `feed` (each of VDDIO and VSS)."""
    return {"end": ("end0",), "centre": (f"s{PAIR_SLOTS[0]}",), "both": ("end0", "end1")}[feed]


def lane_slots(slots: dict) -> dict:
    """{lane: slot} of the data wires in `slots`, a {slot: wire} map of the column."""
    lanes = {int(w[1:]): s for s, w in slots.items() if re.fullmatch(r"D\d+", w)}
    if sorted(lanes) != list(range(DATA_LANES)):
        raise SystemExit(f"column_rail_probe: data lanes {sorted(lanes)}, expected 0..{DATA_LANES - 1}")
    return lanes


def cell_bindings(pattern: str, slot: int, wire: str, side: str, din_of=None) -> tuple:
    """(cell, {pin: net}) of the drawn cell at `slot` on side `tx` or `rx`.

    A TX cell's DIN nets are the supply-scaled stimulus its lane's edge selects under
    `pattern`; `din_of(wire)` names them instead, for a bench whose request steps set the
    switching (`gen_pex_benches.py`, the `klt pex` column leg).
    """
    bind = {"PAD": f"{side}p{slot}", "OE": "vsup", "PD": "0", "PUN": "vsup",
            "VDDIO": f"VDDIO_{side}_s{slot}", "VSS": f"VSS_{side}_s{slot}"}
    pol = polarities(pattern)
    din = (lambda w: din_of(w)) if din_of else (lambda w: "d_up" if pol[w] else "d_dn")
    if wire == "CLK|CLKB":
        clkb_slot = PAIR_SLOTS[1]
        # In the LVS references, PAD (CLK) pairs with TX DIN and RX DOUT$1.
        bind.update({"PAD$1": f"{side}p{clkb_slot}", "DIN": din("CLK"), "DIN$1": din("CLKB"),
                     "DOUT": f"dout{clkb_slot}", "DOUT$1": f"dout{slot}"})
        return f"aib_io_{side}_clk", bind
    bind.update({"DIN": din(wire), "DOUT": f"dout{slot}"})
    return f"aib_io_{side}", bind


def bench(plan: dict, rail_w: float, sheet: float, feed: str, pattern: str,
          supply_v: float, temperature_c: int, netlists: dict, pins: dict,
          channel: str, models: str, osdi: list, straps: dict = None) -> str:
    """The ngspice deck. `netlists`/`pins`: per drawn cell its extracted netlist and its
    pin order (benches/extraction.json, the LVS reference order the extraction keeps).
    `straps`: {net: (strap width um, strap sheet resistance)}; absent, the plan's own."""
    straps = straps if straps is not None else {net: plan_strap(plan, net) for net in RAILS}
    lanes = lane_slots({slot: wire for slot, (wire, _) in plan["slots"].items()})
    attach = {f"s{slot}": x for slot, (_, x) in plan["slots"].items()}
    column_um = plan["pitch_um"] * SLOTS
    ramp = f"{EDGE_NS:g}n 0 {EDGE_NS + 0.1:g}n 1 {TRAN_NS:g}n 1)"
    ramp_dn = f"{EDGE_NS:g}n 1 {EDGE_NS + 0.1:g}n 0 {TRAN_NS:g}n 0)"
    L = ["* column_rail_probe.py: the drawn I/O column, composed (layout/pex/README.md)",
         models, channel, f".temp {temperature_c}", f"Vsup vsup 0 DC {supply_v:g}",
         f"Vp_up p_up 0 dc 0 pwl(0 0 {ramp})", f"Vp_dn p_dn 0 dc 1 pwl(0 1 {ramp_dn})",
         "Bd_up d_up 0 V=v(p_up)*v(vsup)", "Bd_dn d_dn 0 V=v(p_dn)*v(vsup)",
         "* the substrate at AC ground, as layout/pex/README.md notes for an extracted netlist",
         "Vvsubs vsubs 0 DC 0"]
    for side in ("tx", "rx"):
        for net in RAILS:
            L += [f"R{net}_{side}_{a}_{b} {net}_{side}_{a} {net}_{side}_{b} {ohm:.6g}"
                  for a, b, ohm in rail_ladder(attach, column_um, rail_w, sheet, straps[net])]
        for tap in feed_taps(feed):
            L += [f"Vf_VDDIO_{side}_{tap} vsup VDDIO_{side}_{tap} DC 0",
                  f"Vf_VSS_{side}_{tap} VSS_{side}_{tap} 0 DC 0"]
    for slot, (wire, _) in sorted(plan["slots"].items()):
        for side in ("tx", "rx"):
            cell, bind = cell_bindings(pattern, slot, wire, side)
            L.append(f"X{side}{slot} " + " ".join(bind[p] for p in pins[cell]) + f" {cell}")
    for slot in range(SLOTS):
        L += [f"Xlnk{slot} txp{slot} rxp{slot} 0 link", f"Cdout{slot} dout{slot} 0 5f"]
    L.append("* zero-crossing probes against each lane's own receiver supplies")
    L += [f"Bds{lane} ds{lane} 0 V=v(rxp{slot})-0.5*(v(VDDIO_rx_s{slot})+v(VSS_rx_s{slot}))"
          for lane, slot in sorted(lanes.items())]
    L += [f".include {netlists[c]}" for c in sorted(netlists)]
    L += [".control"] + [f"pre_osdi {o}" for o in osdi] + [f"tran 5p {TRAN_NS:g}n"]
    L += [f"meas tran t_d{lane} WHEN v(ds{lane})=0 {stimulus(pattern, lane)[1]}=1"
          for lane in sorted(lanes)]
    far = f"s{lanes[DATA_LANES - 1]}"        # D19's slot, the lane farthest from slot 0
    window = f"FROM={EDGE_NS - 0.2:g}n TO={EDGE_NS + 2:g}n"
    L += [f"meas tran vddio_min MIN v(VDDIO_tx_{far}) {window}",
          f"meas tran vss_max MAX v(VSS_tx_{far}) {window}",
          "quit", ".endc", ".end"]
    return "\n".join(L) + "\n"


def measure(deck: str, ngspice: str) -> dict:
    """Run one deck: {"arrivals_ps": [D0..D19], "spread_ps", "vddio_min_v", "vss_max_v"}."""
    with tempfile.TemporaryDirectory(prefix="column-rail-probe-") as work:
        path = Path(work) / "deck.cir"
        path.write_text(deck)
        run = subprocess.run([ngspice, "-b", str(path)], capture_output=True, text=True, timeout=900)
    got = {m.group(1): float(m.group(2)) for m in re.finditer(
        r"^(t_d\d+|vddio_min|vss_max)\s+=\s+([-\d.e+]+)", run.stdout, re.M)}
    times = {int(k[3:]): v * 1e12 for k, v in got.items() if k.startswith("t_d")}
    if len(times) != DATA_LANES:
        raise SystemExit(f"column_rail_probe: {len(times)} of {DATA_LANES} lanes crossed\n"
                         + "\n".join((run.stdout + "\n" + run.stderr).splitlines()[-20:]))
    t0 = min(times.values())
    return {"arrivals_ps": [round(times[i] - t0, 2) for i in range(DATA_LANES)],
            "spread_ps": round(max(times.values()) - t0, 2),
            "vddio_min_v": got["vddio_min"], "vss_max_v": got["vss_max"]}


# --- what runs ------------------------------------------------------------------
def extract(work: Path, klt: list, extraction: dict) -> tuple:
    """Extract each cell with the manifest options and verify its stream and netlist hashes."""
    stream_hash = "sha256:" + hashlib.sha256(extraction_args.layout(extraction).read_bytes()).hexdigest()
    netlists, pins = {}, {}
    for top in sorted(extraction["tops"]):
        report_path = EXTRACTION_RECORD / f"{top}.extract.report.json"
        report = json.loads(report_path.read_text())
        if report["provenance"]["input"]["content_hash"] != stream_hash:
            raise SystemExit(f"column_rail_probe: {report_path.name} in {EXTRACTION_RECORD.name} "
                             f"describes a different stream from {stream_hash}")
        expected = report["extraction"]["netlist_sha256"]
        out = work / f"{top}.spice"
        run = subprocess.run(klt + ["pex", *extraction_args.single_top(extraction, top),
                                    "--extract-only", "--outdir", str(work / "klt" / top),
                                    "-o", str(out)],
                             capture_output=True, text=True, timeout=900)
        if run.returncode not in (0, 3, 4) or not out.exists():
            raise SystemExit(f"column_rail_probe: {top} extraction failed (exit {run.returncode})\n"
                             + run.stderr[-2000:])
        digest = hashlib.sha256(out.read_bytes()).hexdigest()
        if digest != expected:
            raise SystemExit(f"column_rail_probe: {top} extracts to {digest[:8]}..., not the netlist "
                             f"recorded in {EXTRACTION_RECORD.name} ({expected[:8]}...)")
        netlists[top], pins[top] = str(out), extraction["tops"][top]["pins"]
    return netlists, pins


def corner_decks(process: str) -> tuple:
    """(models text, channel text, osdi list) for one PVT bundle of sim/pvt_full.py."""
    pdk = Path(os.environ["PDK_ROOT"]) / "ihp-sg13g2"
    bundle = next(p for p in pvt_full.process(only=[process]) if p["name"] == f"mos_{process}")
    models = [f".lib {pdk / pvt_full.LIB_MOS} {bundle['sections'][0]}"]
    models += [f".lib {pdk / s['lib']} {s['section']}" for s in bundle["sections"][1:]]
    channel = [f".include {ROOT / 'spec/channel/channel_rc.cir'}",
               ".param ch_kr=1 ch_kc=1 ch_device_load=1",      # sim/mc/tb_t15_arr.cir's card
               f".include {ROOT / 'sim/harness/channel_link.inc'}"]
    osdi = [str(Path(pvt_full.OSDI_DIR.replace("$PDK_ROOT", os.environ["PDK_ROOT"])) / (o + ".osdi"))
            for o in pvt_full.OSDI]
    return "\n".join(models), "\n".join(channel), osdi


def run(args) -> int:
    import klayout.db as db
    if args.supply_v not in pvt_full.SUPPLY_V or args.temperature not in pvt_full.TEMPERATURE_C:
        raise SystemExit("column_rail_probe: --supply-v and --temperature must be PVT-FULL points")
    extraction = json.loads((HERE / "benches/extraction.json").read_text())
    stream = extraction_args.layout(extraction)
    plan, width = slot_plan(db, stream), rail_width_um(db, stream)
    sheet = metal3_sheet_ohm_sq()
    straps = {net: strap_width_um(db, stream, net) for net in RAILS}
    # The committed plan is what the `klt pex` column leg was built from; this run has
    # just measured the same stream, so it is also the check that the plan is current.
    path = HERE / PLAN
    if path.exists():
        why = check_plan(measured_plan(plan, width, sheet, stream, klt_version(), straps,
                                       topmetal1_sheet_ohm_sq()),
                         json.loads(path.read_text()))
        if why:
            raise SystemExit(f"column_rail_probe: {PLAN} is stale ({why}); run --write-plan "
                             "and gen_pex_benches.py before the column leg is run again")
        print(f"plan: {PLAN} is what the stream measures")
    strap_sheet = topmetal1_sheet_ohm_sq()
    print(f"rail: Metal3 strip {width:.4f} um wide (area over length) at a {plan['pitch_um']:g} um "
          f"slot pitch, sheet {sheet:g} ohm/sq -> {sheet * plan['pitch_um'] / width:.4g} ohm per slot alone")
    for net in RAILS:
        per_slot = rail_ohm_per_um(width, sheet, straps[net], strap_sheet) * plan["pitch_um"]
        print(f"rail {net}: TopMetal1 strap {straps[net]:g} um wide, sheet {strap_sheet:g} ohm/sq; "
              f"strip and strap in parallel {per_slot:.4g} ohm per slot, {per_slot * SLOTS:.4g} ohm end to end")
    print("slots: " + " ".join(wire for _, (wire, _) in sorted(plan["slots"].items())))
    print(f"corner: {args.process} / {args.supply_v:g} V / {args.temperature:g} C; arrivals in ps "
          f"from the earliest lane, D0..D19; VDDIO min and VSS max at D19's slot")
    print(f"{'feed':8s} {'pattern':10s} {'spread ps':>9s} {'VDDIO min':>9s} {'VSS max':>8s}  arrivals ps")
    models, channel, osdi = corner_decks(args.process)
    with tempfile.TemporaryDirectory(prefix="column-rail-probe-") as tmp:
        netlists, pins = extract(Path(tmp), [str(Path(sys.executable).with_name("klt"))], extraction)
        for feed in args.feeds:
            for pattern in args.patterns:
                deck = bench(plan, width, sheet, feed, pattern, args.supply_v, args.temperature,
                             netlists, pins, channel, models, osdi,
                             {net: (straps[net], strap_sheet) for net in RAILS})
                r = measure(deck, args.ngspice)
                print(f"{feed:8s} {pattern:10s} {r['spread_ps']:9.2f} {r['vddio_min_v']:9.4f} "
                      f"{r['vss_max_v']:8.4f}  {r['arrivals_ps']}", flush=True)
    return 0


# --- the offline self-test ------------------------------------------------------
def selftest() -> int:
    """The bench builder on a synthetic 24-slot plan: no klayout, PDK, klt or ngspice."""
    pitch, width, sheet = 55.0, 1.8896, 0.088
    plan = {"pitch_um": pitch, "slots": {}}
    order = WIRES[:11] + ["CLK", "CLKB"] + WIRES[11:20] + ["SP0", "SP1"]
    for slot, wire in enumerate(order):
        if slot not in PAIR_SLOTS:
            plan["slots"][slot] = (wire, pitch * slot + pitch / 2)
    plan["slots"][PAIR_SLOTS[0]] = ("CLK|CLKB", pitch * 12)
    extraction = json.loads((HERE / "benches/extraction.json").read_text())
    pins = {cell: top["pins"] for cell, top in extraction["tops"].items()}
    netlists = {c: f"/nonexistent/{c}.spice" for c in pins}
    os.environ["PDK_ROOT"] = "/nonexistent"       # only path arithmetic reads it here
    models, channel, osdi = corner_decks("tt")
    taps = {"end": 1, "centre": 1, "both": 2}
    sources = {"all_rise": ("d_up", "d_up"), "all_fall": ("d_dn", "d_dn"),
               "alternate": ("d_up", "d_dn")}
    lanes = [order.index(f"D{lane}") for lane in range(DATA_LANES)]
    for feed in FEEDS:
        for pattern in PATTERNS:
            deck = bench(plan, width, sheet, feed, pattern, 1.2, 27, netlists, pins,
                         channel, models, osdi)
            lines = deck.splitlines()
            xs = [ln.split() for ln in lines if ln.startswith("X")]
            cards = {t[0]: t[1:] for t in xs}
            assert len(xs) == len(cards) == 2 * (SLOTS - 1) + SLOTS, (feed, pattern, len(xs))
            assert "Vsup vsup 0 DC 1.2" in lines
            assert "Bd_up d_up 0 V=v(p_up)*v(vsup)" in lines
            assert "Bd_dn d_dn 0 V=v(p_dn)*v(vsup)" in lines
            for slot in range(SLOTS):
                assert cards[f"Xlnk{slot}"] == [f"txp{slot}", f"rxp{slot}", "0", "link"]
            assert [ln for ln in lines if ln.startswith("Cdout")] == [
                f"Cdout{slot} dout{slot} 0 5f" for slot in range(SLOTS)]
            for lane, slot in list(enumerate(lanes)) + [(0, 22), (1, 23)]:
                source = sources[pattern][lane % 2]
                assert cards[f"Xtx{slot}"] == [source, "vsup", f"txp{slot}", "0", "vsup",
                                               f"VDDIO_tx_s{slot}", f"VSS_tx_s{slot}", "aib_io_tx"]
                assert cards[f"Xrx{slot}"] == [f"dout{slot}", f"rxp{slot}", f"VDDIO_rx_s{slot}",
                                               f"VSS_rx_s{slot}", "aib_io_rx"]
            clk = sources[pattern][0]
            clkb = "d_up" if pattern == "all_fall" else "d_dn"
            assert cards["Xtx11"] == [clk, clkb, "vsup", "txp11", "txp12", "0", "vsup",
                                      "VDDIO_tx_s11", "VSS_tx_s11", "aib_io_tx_clk"]
            assert cards["Xrx11"] == ["dout12", "dout11", "rxp11", "rxp12",
                                      "VDDIO_rx_s11", "VSS_rx_s11", "aib_io_rx_clk"]
            edges = ["RISE" if sources[pattern][lane % 2] == "d_up" else "FALL"
                     for lane in range(DATA_LANES)]
            assert [ln for ln in lines if ln.startswith("meas tran t_d")] == [
                f"meas tran t_d{lane} WHEN v(ds{lane})=0 {edge}=1" for lane, edge in enumerate(edges)]
            assert sum(1 for ln in lines if ln.startswith("Vf_")) == 2 * 2 * taps[feed]
            want = sheet * pitch * SLOTS / width
            for net in ("VDDIO", "VSS"):
                r = sum(float(ln.split()[3]) for ln in lines if ln.startswith(f"R{net}_tx_"))
                assert abs(r - want) < 1e-5 * want, (r, want)   # the whole strip, once (6-digit cards)
    ladder = rail_ladder({f"s{k}": pitch * k + pitch / 2 for k in range(SLOTS)}, pitch * SLOTS, width, sheet)
    assert abs(sum(r for *_, r in ladder) - sheet * pitch * SLOTS / width) < 1e-9
    assert abs(ladder[1][2] - sheet * pitch / width) < 1e-9 and abs(ladder[0][2] - sheet * pitch / width / 2) < 1e-9
    # The strap (#609): the deck's rails are the strip in parallel with it, per net, and a
    # strap of zero width leaves the strip alone -- the pre-strap stream's ladder.
    assert abs(rail_ohm_per_um(width, sheet) - sheet / width) < 1e-15
    assert abs(rail_ohm_per_um(width, sheet, 0.0, 0.018) - sheet / width) < 1e-15
    strap_sheet, strapped = 0.018, 10.0
    deck = bench(plan, width, sheet, "end", "all_rise", 1.2, 27, netlists, pins, channel, models, osdi,
                 {"VDDIO": (strapped, strap_sheet), "VSS": (strapped, strap_sheet)})
    want_strap = pitch * SLOTS / (width / sheet + strapped / strap_sheet)
    for net in RAILS:
        r = sum(float(ln.split()[3]) for ln in deck.splitlines() if ln.startswith(f"R{net}_tx_"))
        assert abs(r - want_strap) < 1e-5 * want_strap, (net, r, want_strap)
        assert want_strap < 0.05 * sheet * pitch * SLOTS / width
    mixed = bench(plan, width, sheet, "end", "all_rise", 1.2, 27, netlists, pins, channel, models, osdi,
                  {"VDDIO": (strapped, strap_sheet), "VSS": (0.0, strap_sheet)}).splitlines()
    r_vss = sum(float(ln.split()[3]) for ln in mixed if ln.startswith("RVSS_tx_"))
    assert abs(r_vss - sheet * pitch * SLOTS / width) < 1e-5 * sheet * pitch * SLOTS / width, r_vss
    keyed = {"pitch_um": pitch, "rail_width_um": width, "metal3_sheet_ohm_sq": sheet,
             "strap_width_um": {"VDDIO": strapped, "VSS": 0.0}, "topmetal1_sheet_ohm_sq": strap_sheet}
    assert abs(plan_ohm_per_slot(keyed, "VDDIO") - pitch / (width / sheet + strapped / strap_sheet)) < 1e-12
    assert abs(plan_ohm_per_slot(keyed, "VSS") - sheet * pitch / width) < 1e-12 and plan_strap({}, "VSS") == (0.0, 0.0)
    print("column_rail_probe: selftest ok")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--process", default="tt", choices=("tt", "ss", "ff", "sf", "fs"))
    ap.add_argument("--supply-v", type=float, default=1.2)
    ap.add_argument("--temperature", type=int, default=27)
    ap.add_argument("--feeds", nargs="+", choices=FEEDS, default=list(FEEDS))
    ap.add_argument("--patterns", nargs="+", choices=PATTERNS, default=list(PATTERNS))
    ap.add_argument("--ngspice", default="ngspice")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--write-plan", action="store_true",
                    help="measure the stream and write benches/column_plan.json, then stop")
    args = ap.parse_args(argv)
    if args.write_plan:
        return write_plan()
    return selftest() if args.selftest else run(args)


if __name__ == "__main__":
    sys.exit(main())
