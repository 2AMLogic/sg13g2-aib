#!/usr/bin/env python3
"""Write the positive-control layout for the PDK's diodevdd_2kv primitive (#523, DR-0031 item 4).

layout/lvs/pdk_diodevdd_2kv.ctl.gds is one instance of the PDK's own diodevdd_2kv cell
(ihp-sg13g2 v0.3.0, sg13g2_pr.gds) under the top cell pdk_diodevdd_2kv; no shape is drawn.

The PDK cell names its three pins with texts on Text (63/0): VDD over the n+ ring's Metal2
pin, PAD over the p+ strip's Metal2 pin and VSS over the p+ substrate ring's Metal1 pin.
Its LVS runset (sg13g2.lvs) does not name nets from 63/0; it reads metal1 and metal2 texts
at datatype 25 (rule_decks/layers_definitions.lvs). So each of the three PDK texts is
promoted to one label on the datatype-25 layer of the pin shape it lies in, under the net
the design netlist binds that pin to. sg13g2_esd.lib declares `.subckt diodevdd_2kv VDD PAD
VSS` and design/aib_pad_esd.spice instantiates `XDp1 VDDIO PAD VSS diodevdd_2kv`, so VDD is
VDDIO. pdk_diodevdd_2kv.request.json then compares that stream against the matching card,
which checks the extractor's B/E/C assignment against the PDK's own pin names, by name.

Run with the pinned klt environment (klayout.db and the PDK are both needed):
    source sim/harness/env.sh
    uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" python -I \
        layout/lvs/gen_pdk_control.py -o layout/lvs/pdk_diodevdd_2kv.ctl.gds
--check rebuilds the stream and exits 1 if the committed file differs. The PDK is
--pdk-root, then $PDK_ROOT, then the repo-local fetch (sim/build/pdk).
"""
import argparse
import os
import re
import sys
import tempfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "layout", "lvs", "pdk_diodevdd_2kv.ctl.gds")
PDK_CELL = "diodevdd_2kv"
TOP = "pdk_diodevdd_2kv"
TEXT = (63, 0)                    # the PDK cell's own pin-name texts
PINS = ((8, 2), (10, 2))          # Metal1.pin, Metal2.pin
LABEL_DATATYPE = 25               # what the sg13g2 LVS runset reads (labels(8, 25), labels(10, 25))
LABEL_SIZE_UM = 1.0
# sg13g2_esd.lib .subckt diodevdd_2kv VDD PAD VSS, bound by design/aib_pad_esd.spice
# XDp1 VDDIO PAD VSS diodevdd_2kv m=1: the k-th subcircuit pin is the k-th node.
SUBCKT_PINS = ("VDD", "PAD", "VSS")
NETS = ("VDDIO", "PAD", "VSS")


def pdk_root(explicit):
    for cand in (explicit, os.environ.get("PDK_ROOT"), os.path.join(ROOT, "sim", "build", "pdk")):
        if cand and os.path.isfile(os.path.join(cand, "ihp-sg13g2", "libs.ref", "sg13g2_pr", "gds",
                                                "sg13g2_pr.gds")):
            return cand
    raise SystemExit("no ihp-sg13g2 install found: pass --pdk-root, set PDK_ROOT or run "
                     "sim/harness/common/fetch-pdk.sh")


def check_netlist():
    """The control's labels are the XDp1 binding; fail if that line moves."""
    for line in open(os.path.join(ROOT, "design", "aib_pad_esd.spice")):
        m = re.match(r"^XDp1\s+(.*?)\s+diodevdd_2kv\b", line.strip())
        if m and m.group(1).split() == list(NETS):
            return
    raise SystemExit(f"design/aib_pad_esd.spice: XDp1 is no longer {' '.join(NETS)} diodevdd_2kv")


def build(kdb, gds, swap_pad_vss=False):
    ly = kdb.Layout()
    ly.read(gds)
    src = ly.cell(PDK_CELL)
    if src is None:
        raise SystemExit(f"{PDK_CELL} not found in {gds}")
    # Each PDK pin-name text, and the one pin shape it lies in.
    labels = []
    for shape in src.shapes(ly.layer(*TEXT)).each():
        text = shape.text
        if text.string not in SUBCKT_PINS:
            continue
        pos = text.position()
        hits = [(pin, s) for pin in PINS for s in src.shapes(ly.layer(*pin)).each()
                if s.bbox().contains(pos)]
        if len(hits) != 1:
            raise SystemExit(f"{PDK_CELL}: text {text.string} at {pos} lies in {len(hits)} pin "
                             "shapes, expected 1")
        labels.append((text.string, hits[0][0], pos))
    if sorted(l[0] for l in labels) != sorted(SUBCKT_PINS):
        raise SystemExit(f"{PDK_CELL}: pin texts {sorted(l[0] for l in labels)} are not "
                         f"{sorted(SUBCKT_PINS)}")
    if len({(l[1], l[2]) for l in labels}) != 3:
        raise SystemExit(f"{PDK_CELL}: the three pin texts do not sit on three distinct pins")

    out = kdb.Layout()
    out.dbu = 0.001
    dst = out.create_cell(PDK_CELL)
    for li in ly.layer_indexes():
        if src.shapes(li).size():
            dst.shapes(out.layer(ly.get_info(li))).insert(src.shapes(li))
    top = out.create_cell(TOP)
    top.insert(kdb.CellInstArray(dst.cell_index(), kdb.Trans()))
    for pin_name, pin, pos in labels:
        net = NETS[SUBCKT_PINS.index(pin_name)]
        if swap_pad_vss:
            net = {"PAD": "VSS", "VSS": "PAD"}.get(net, net)
        label = kdb.Text(net, pos.x, pos.y)
        label.size = int(round(LABEL_SIZE_UM / out.dbu))
        top.shapes(out.layer(pin[0], LABEL_DATATYPE)).insert(label)
    return out


def write(layout, path):
    opts = kdb.SaveLayoutOptions()
    opts.format = "GDS2"
    opts.gds2_write_timestamps = False
    opts.gds2_libname = "aib_lvs_pdk_control"
    layout.write(path, opts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--output")
    ap.add_argument("--swap-pad-vss", action="store_true",
                    help="exchange only the two promoted labels for the layout-side negative control")
    ap.add_argument("--pdk-root", default=None)
    ap.add_argument("--check", action="store_true",
                    help="rebuild and exit 1 if the committed stream differs; writes nothing")
    args = ap.parse_args()
    if args.output is None:
        args.output = (os.path.join(os.path.dirname(OUT), "neg", "pdk_diodevdd_2kv.swapped.gds")
                       if args.swap_pad_vss else OUT)
    check_netlist()
    global kdb
    import klayout.db as kdb
    gds = os.path.join(pdk_root(args.pdk_root), "ihp-sg13g2", "libs.ref", "sg13g2_pr", "gds",
                       "sg13g2_pr.gds")
    layout = build(kdb, gds, args.swap_pad_vss)
    if args.check:
        with tempfile.NamedTemporaryFile(suffix=".gds", delete=False) as tmp:
            tmp_path = tmp.name
        try:
            write(layout, tmp_path)
            fresh = open(tmp_path, "rb").read()
        finally:
            os.unlink(tmp_path)
        committed = open(args.output, "rb").read() if os.path.isfile(args.output) else b""
        if fresh != committed:
            print(f"STALE: {os.path.relpath(args.output, ROOT)}", file=sys.stderr)
            return 1
        return 0
    write(layout, args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
