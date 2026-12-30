#!/usr/bin/env python3
"""Structural self-checks on layout/aib_io_column.gds (the T-22/DR-0007/DR-0010 structure,
and the DR-0016 slot order).

Run with the pinned klt environment from the repo root:
    uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" python -I layout/check_io_column.py layout/aib_io_column.gds
Exit 0 only if every check passes. These are structural checks, not DRC.

Add --record layout/stats/io_column_slots.json to also write the slot record the item 8
report cites for T-03 (measurements/row-evidence.json): the data, clock and spare slot counts
of each column, bound to the stream by its sha256.

    python3 -I layout/check_io_column.py --check-record layout/stats/io_column_slots.json
verifies a committed slot record without klayout or the PDK, and is what CI runs: the record
must name the shipped stream and its sha256 (a regenerated stream leaves it stale, the #248
shape check_evidence_pins.py covers for manifest citations), and every count and verdict must
follow from the slot labels the record lists.
"""
import argparse
import hashlib
import importlib.metadata
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_io_column import L1_CAP_L, L1_CAP_W, l1_cap_plan, l1_cap_tap, l1_plan  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STREAM = "layout/aib_io_column.gds"
COLUMNS = ("aib_io_column_tx", "aib_io_column_rx")
SLOT_KIND = "io_column_slots"
SLOT_REQUIRED = ("schema_version", "kind", "basis", "scope", "stream", "tool", "columns", "status")

PITCH, DEPTH, SLOTS = 55.0, 100.0, 24
DEVICE_LAYERS = [(1, 0), (5, 0), (6, 0), (8, 0), (31, 0), (14, 0)]
PAD_OPEN = (8.0, 56.0, 38.0, 86.0)
PAD_UPPER = (5.4, 53.4, 40.6, 88.6)   # the dfpad / TopMetal2 bond plate
TM2_MIN_WIDTH_UM = 2.0                # SG13G2 v0.3.0, rule TM2.a
PAS_C_ENCLOSURE_UM = 2.10  # SG13G2 v0.3.0, rule Pas.c
RAIL_LABELS = ("VSS", "VDDIO")
# Column slot labels (TM1lbl, 126/1), one per slot: `<role>_<wire>`. DR-0016 numbers the wires
# 0..21 -- data bits 0..19 on wires 0..19, the two spares as wires 20, 21.
SLOT_LBL = (126, 1)
SLOT_LBL_RE = re.compile(r"^(?:TX|RX)_(D(?:1[0-9]|[0-9])|SP[01]|CLKB?)$")
N_DATA, N_SPARE = 20, 2
WIRE_OF = dict([(f"D{i}", i) for i in range(N_DATA)]
               + [(f"SP{i}", N_DATA + i) for i in range(N_SPARE)])
# The slot labels one column carries, whichever slot each sits in: 20 data, 2 spares, CLK, CLKB.
SLOT_WIRES = sorted([f"D{i}" for i in range(N_DATA)] + [f"SP{i}" for i in range(N_SPARE)] + ["CLK", "CLKB"])


def metal_clusters(ly, cell):
    """Extract the cell's interconnect from Metal1 through TopMetal2."""
    import klayout.db as db

    stack = (("M1", 8), ("V1", 19), ("M2", 10), ("V2", 29), ("M3", 30),
             ("V3", 49), ("M4", 50), ("V4", 66), ("M5", 67),
             ("TV1", 125), ("TM1", 126), ("TV2", 133), ("TM2", 134))
    l2n = db.LayoutToNetlist(db.RecursiveShapeIterator(ly, cell, []))
    r = {key: l2n.make_layer(ly.layer(number, 0), key) for key, number in stack}
    for metal in ("M1", "M2", "M3", "M4", "M5", "TM1", "TM2"):
        l2n.connect(r[metal])
    for (lower, _), (upper, _) in zip(stack, stack[1:]):
        l2n.connect(r[lower], r[upper])
    l2n.extract_netlist()
    return l2n, r


def cluster_at(l2n, r, x, y):
    """Cluster id of the metal at (x, y) um, probed on Metal1 (the terminal layer); None if no metal."""
    n = l2n.probe_net(r["M1"], db.DPoint(x, y))
    return None if n is None else n.cluster_id


def label_clusters(ly, cell, l2n, r):
    """{cluster id: set of label strings} for the Metal2/Metal3 label purposes, whatever net they name."""
    import klayout.db as db

    out = {}
    for layer, key in (((10, 25), "M2"), ((30, 25), "M3")):
        idx = ly.find_layer(*layer)
        if idx is None:
            continue
        it = cell.begin_shapes_rec(idx)
        while not it.at_end():
            sh = it.shape()
            if sh.is_text():
                t = sh.text.transformed(it.trans())
                n = l2n.probe_net(r[key], db.DPoint(t.x * ly.dbu, t.y * ly.dbu))
                if n is not None:
                    out.setdefault(n.cluster_id, set()).add(t.string)
            it.next()
    return out


def slot_labels(ly, cell):
    """[(slot index, wire name)] of one column's slot labels, ordered along the column.

    The unit cells carry their own `PAD` label on the same layer and purpose, so only the
    `<role>_<wire>` texts `build_column` writes once per slot are read here; the slot index comes
    from the label's x, not from the order the shapes happen to appear in the stream."""
    idx = ly.find_layer(*SLOT_LBL)
    if idx is None:
        return []
    out = []
    it = cell.begin_shapes_rec(idx)
    while not it.at_end():
        sh = it.shape()
        if sh.is_text():
            t = sh.text.transformed(it.trans())
            m = SLOT_LBL_RE.match(t.string)
            if m:
                out.append((int(t.x * ly.dbu // PITCH), m.group(1)))
        it.next()
    out.sort()
    return out


def slot_census(order):
    """Counts by role of one column's slot labels in slot order, with the verdict T-03 reads."""
    return {"order": list(order),
            "slots": len(order),
            "data": sum(n.startswith("D") for n in order),
            "clock": sum(n in ("CLK", "CLKB") for n in order),
            "spare": sum(n.startswith("SP") for n in order),
            "status": "pass" if sorted(order) == SLOT_WIRES else "fail"}


def package_version(name):
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def make_slot_record(digest, columns, tool):
    """What --record commits: each column's census, bound to the stream by its sha256."""
    return {
        "schema_version": 1,
        "kind": SLOT_KIND,
        "record": "io-column-slots-layout-measured",
        "basis": "layout-measured: the TM1lbl slot labels of the committed column stream, read by "
                 "layout/check_io_column.py; pre-extraction. The record says which wire each of "
                 "the 24 slots of each column carries and nothing more: DRC and LVS of this stream "
                 "are graded in their own records (layout/records/, layout/lvs/)",
        "scope": "CH (the channel the die provides: 20 TX + 20 RX data wires in one balanced "
                 "column); TC covers whatever subset the shuttle seat holds (DR-0003)",
        "stream": {"path": STREAM, "scope": "repo", "content_hash": "sha256:" + digest},
        "tool": tool,
        "columns": columns,
        "status": "pass" if all(c["status"] == "pass" for c in columns.values()) else "fail",
    }


def check_slot_record(record, digest):
    """Raise ValueError naming the first way the record disagrees with the stream or itself."""
    for key in SLOT_REQUIRED:
        if key not in record:
            raise ValueError(f"record has no {key}")
    if record["kind"] != SLOT_KIND:
        raise ValueError(f"kind is {record['kind']!r}, not {SLOT_KIND!r}")
    stream = record["stream"]
    if not isinstance(stream, dict) or (stream.get("path"), stream.get("scope")) != (STREAM, "repo"):
        raise ValueError(f"stream must name the repo-scoped {STREAM}, found {stream!r}")
    if stream.get("content_hash") != "sha256:" + digest:
        raise ValueError(f"stale: the record describes stream {str(stream.get('content_hash'))[:15]}, "
                         f"the shipped stream hashes to sha256:{digest[:8]}; re-run with --record")
    columns = record["columns"]
    found = sorted(columns) if isinstance(columns, dict) else columns
    if not isinstance(columns, dict) or found != sorted(COLUMNS):
        raise ValueError(f"columns must be exactly {list(COLUMNS)}, found {found!r}")
    for name, col in columns.items():
        order = col.get("order") if isinstance(col, dict) else None
        if not isinstance(order, list) or not all(isinstance(n, str) for n in order):
            raise ValueError(f"{name}: order must list the slot labels in slot order")
        want = slot_census(order)
        for key in ("slots", "data", "clock", "spare", "status"):
            if col.get(key) != want[key]:
                raise ValueError(f"{name}: {key} is {col.get(key)!r}, but its {len(order)} slot labels give {want[key]!r}")
    status = "pass" if all(c["status"] == "pass" for c in columns.values()) else "fail"
    read = ", ".join(f"{name} {col['status']}" for name, col in columns.items())
    if record["status"] != status:
        raise ValueError(f"status is {record['status']!r}, but the columns read {read}")


def main(argv=None):
    global db
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stream", nargs="?", type=Path, help=f"stream to check (default: <root>/{STREAM})")
    ap.add_argument("--root", type=Path, default=ROOT,
                    help="repository root the record's paths resolve against (default: this checkout)")
    ap.add_argument("--data-rx", choices=("dr0034", "dr0043"), default="dr0034",
                    help="check the selected data RX protection and landing")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--record", type=Path, help="also write the slot record here")
    mode.add_argument("--check-record", type=Path,
                      help="verify a committed slot record against the stream and itself instead, "
                           "without klayout or the PDK")
    args = ap.parse_args(argv)
    stream = args.stream if args.stream else args.root / STREAM
    try:
        digest = hashlib.sha256(stream.read_bytes()).hexdigest()
    except OSError as exc:
        ap.error(f"cannot read the stream {stream}: {exc.strerror}")
    record_path = args.check_record or args.record
    if record_path is not None and not record_path.is_absolute():
        record_path = args.root / record_path
    if args.check_record:
        try:
            record = json.loads(record_path.read_text())
            check_slot_record(record, digest)
        except (OSError, TypeError, ValueError) as exc:
            sys.exit(f"check_io_column.py: {exc}")
        print(f"slot record {args.check_record} matches stream {digest[:8]}: " + ", ".join(
            f"{name} {col['data']} data + {col['clock']} clock + {col['spare']} spare in {col['slots']} slots"
            for name, col in record["columns"].items()))
        return 0
    if args.record and stream.resolve() != (args.root / STREAM).resolve():
        ap.error(f"--record describes {STREAM}; it takes no other stream")
    # klayout is imported here, and only here: --check-record reads committed JSON alone.
    import klayout.db as db
    ly = db.Layout()
    ly.read(stream)
    k = 1000
    ok = True

    def check(name, cond, detail=""):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + name + (" " + detail if detail else ""))
        ok = ok and cond

    for cn in ("aib_io_tx", "aib_io_rx", "aib_io_rx_inv"):
        bb = ly.cell(cn).dbbox()
        check(f"{cn} bbox is {PITCH} x {DEPTH} um", (bb.width(), bb.height()) == (PITCH, DEPTH), str(bb))
        check(f"{cn} area per wire <= 5500 um2", bb.width() * bb.height() <= 5500.0)
        opening = db.Region(ly.cell(cn).begin_shapes_rec(ly.layer(9, 0)))
        expected = db.Region(db.Box(*[round(v * k) for v in PAD_OPEN]))
        check(f"{cn}: 30 x 30 um passivation opening at the specified landing",
              (opening ^ expected).is_empty())
        # No device layer shape under the pad opening (DR-0007, Pad.jR).
        for li in DEVICE_LAYERS:
            idx = ly.find_layer(*li)
            if idx is None:
                continue
            reg = db.Region(ly.cell(cn).begin_shapes_rec(idx))
            under = reg & opening
            check(f"{cn}: nothing on layer {li[0]}/{li[1]} under the pad opening", under.is_empty())
    # Wire connectivity of the unit cells, including the shapes no label names (a short between
    # an unlabelled terminal and a rail is invisible to a check that walks labelled nets only).
    for cn in ("aib_io_tx", "aib_io_rx", "aib_io_rx_inv"):
        cell = ly.cell(cn)
        l2n, r = metal_clusters(ly, cell)
        # Pad.eR (7 um) is absent from the pinned decks. Measure only exits
        # of the PAD net: unrelated rails can also cross the dfpad boundary.
        marker = db.Region(cell.begin_shapes_rec(ly.layer(41, 0)))
        split_landing = cn == "aib_io_rx" and args.data_rx == "dr0043"
        probe = db.DPoint(12.0, 55.0) if split_landing else db.DPoint(23, 71)
        pad_net = l2n.probe_net(r["M3"], probe)
        check(f"{cn}: M3 landing has a PAD conductor", pad_net is not None)
        if split_landing:
            north = l2n.probe_net(r["M3"], db.DPoint(20.0, 86.5))
            top = l2n.probe_net(r["TM2"], db.DPoint(23, 71))
            check(f"{cn}: both M3 shelves reach the bond opening",
                  all(n is not None for n in (north, pad_net, top))
                  and north.cluster_id == pad_net.cluster_id == top.cluster_id)
        if pad_net is not None:
            for key in ("M1", "M2", "M3", "M4", "M5", "TM1", "TM2"):
                metal = l2n.shapes_of_net(pad_net, r[key], True)
                exits = ((metal - marker).edges() & (metal & marker).edges()).merged()
                narrow = [edge.length() for edge in exits.each()
                          if edge.length() < round(7.0 / ly.dbu)]
                # DR-0009 records one narrow M2 feed per unit and one TX M3 feed.
                allowed = int(key == "M2" or (key == "M3" and cn == "aib_io_tx"))
                check(f"{cn}: {key} Pad.eR exit-width regression",
                      len(narrow) <= allowed and all(w >= round(0.30 / ly.dbu) for w in narrow),
                      f"{len(narrow)} exits below 7 um")
        labels = label_clusters(ly, cell, l2n, r)
        multi = sorted("/".join(sorted(v)) for v in labels.values() if len(v) > 1)
        check(f"{cn}: no two differently labelled nets share a metal cluster", not multi, ",".join(multi))
        rail_clusters = {c for c, v in labels.items() if v & set(RAIL_LABELS)}
        if cn == "aib_io_tx":
            # Mp's two well taps must each reach the labelled VDDIO rail via
            # metal and cuts. The NWell itself cannot bridge a floating plate.
            for x, y in ((3.6, 22.4), (38.0, 22.4)):
                cluster = cluster_at(l2n, r, x, y)
                check(f"{cn}: Mp well tap at ({x}, {y}) um connected to VDDIO",
                      labels.get(cluster) == {"VDDIO"})
        bad = []
        divider = []   # aib_io_rx only: the two long VDDIO/2 divider legs (#398), rail-tied by design
        res = db.Region(cell.begin_shapes_rec(ly.find_layer(128, 0)))
        for poly in res.each():
            bx = poly.bbox()
            yc = bx.center().y * ly.dbu
            ends = [cluster_at(l2n, r, bx.left * ly.dbu - 0.28, yc), cluster_at(l2n, r, bx.right * ly.dbu + 0.28, yc)]
            if cn == "aib_io_rx" and (bx.width() * ly.dbu) > 40:
                divider.append(ends)
                continue
            if None in ends or ends[0] == ends[1] or rail_clusters & set(ends):
                bad.append(f"({bx.left * ly.dbu:.2f},{yc:.2f})")
        check(f"{cn}: each resistor's two ends are on separate metal clusters, neither on a rail",
              not bad, " ".join(bad))
        if cn == "aib_io_rx":
            # the #398 receiver's matched divider: exactly two long legs, one ending on the
            # VDDIO rail, one on VSS, sharing one unlabelled middle cluster (vrn). Those two
            # legs are the only resistors allowed to land on a rail.
            def lab(c):
                return labels.get(c, set())
            vdd = [e for e in divider if any(lab(x) & {"VDDIO"} for x in e)]
            vss = [e for e in divider if any(lab(x) & {"VSS"} for x in e)]
            mids = frozenset(x for e in divider for x in e if not (lab(x) & set(RAIL_LABELS)))
            check(f"{cn}: the divider is two long resistor legs VDDIO--vrn--VSS",
                  len(divider) == 2 and all(None not in e for e in divider)
                  and len(vdd) == 1 and len(vss) == 1 and len(mids) == 1,
                  f"{len(divider)} legs")
        esd = [inst for inst in cell.each_inst() if inst.cell.name == "diodevdd_2kv"]
        expected_diodes = 1 if split_landing else 2
        check(f"{cn}: {expected_diodes} physical diodevdd_2kv instances", len(esd) == expected_diodes)
        anodes = set()
        for inst in esd:
            clusters = {}
            for pin in inst.cell.each_shape(ly.layer(63, 0)):
                if not pin.is_text() or pin.text.string not in {"PAD", "VDD", "VSS"}:
                    continue
                t = pin.text.transformed(inst.trans)
                layer = "M1" if t.string == "VSS" else "M2"
                net = l2n.probe_net(r[layer], db.DPoint(t.x * ly.dbu, t.y * ly.dbu))
                clusters[t.string] = None if net is None else net.cluster_id
            check(f"{cn}: diode {inst.trans} has separate anode and supply terminals",
                  set(clusters) == {"PAD", "VDD", "VSS"} and len(set(clusters.values())) == 3
                  and None not in clusters.values()
                  and labels.get(clusters["VDD"]) == {"VDDIO"}
                  and labels.get(clusters["VSS"]) == {"VSS"})
            anodes.add(clusters.get("PAD"))
        if split_landing:
            # M1 at Mp2's centre drain stripe, independent of the LVS device recognizer.
            anodes.add(cluster_at(l2n, r, 22.42, 36.7))
        res_width = 1000 if split_landing else 2000
        esd_res = [poly.bbox() for poly in res.each() if poly.bbox().height() == res_width
                   and (not split_landing or poly.bbox().width() == 3000)]
        check(f"{cn}: protection junctions land on opposite sides of Resd", len(esd_res) == 1
              and anodes == {cluster_at(l2n, r, x, esd_res[0].center().y * ly.dbu)
                             for x in (esd_res[0].left * ly.dbu - 0.28,
                                       esd_res[0].right * ly.dbu + 0.28)})
    census = {}
    for col in COLUMNS:
        c = ly.cell(col)
        bb = c.dbbox()
        check(f"{col} length is {SLOTS} x {PITCH} um", abs(bb.width() - SLOTS * PITCH) < 1e-6, f"{bb.width()} um")
        # Mirror symmetry about the column centre, layer by layer (flattened).
        cx = int(SLOTS * PITCH / 2 * k)
        bad = []
        for li in ly.layer_indexes():
            info = ly.get_info(li)
            if info.layer == 63 or info.datatype in (1, 25):   # text / label purposes name positions
                continue
            reg = db.Region(c.begin_shapes_rec(li))
            # mirror about the vertical centre line: x -> 2*cx - x
            mir = reg.transformed(db.Trans(db.Trans.M90, 2 * cx, 0))
            if not (reg ^ mir).is_empty():
                bad.append(f"{info.layer}/{info.datatype}")
        check(f"{col} is mirror-symmetric about its centre", not bad, ",".join(bad))
        # Abutment: the unioned prBoundary is one gap-free rectangle of the expected size.
        idx = ly.find_layer(189, 0)
        bnd = db.Region(c.begin_shapes_rec(idx)).merged()
        check(f"{col} cell boundaries abut without gap or overlap",
              bnd.count() == 1 and bnd.bbox().width() == int(SLOTS * PITCH * k),
              f"{bnd.count()} polygon(s)")
        # Slot order (DR-0016, DR-0010 Amendment 2026-11-01). The geometry above is symmetric
        # whatever wire sits in which slot, so nothing checked so far can see a spare drawn at
        # the wrong end; these four read the labels that say which slot carries which wire.
        labs = slot_labels(ly, c)
        order = [nm for _, nm in labs]
        census[col] = slot_census(order)
        check(f"{col}: exactly one slot label per slot, slots 0..{SLOTS - 1}",
              [s for s, _ in labs] == list(range(SLOTS)), str([s for s, _ in labs]))
        check(f"{col}: {N_DATA} data + {N_SPARE} spare + CLK + CLKB slot labels",
              census[col]["status"] == "pass", ",".join(order))
        sp = [i for i, nm in enumerate(order) if nm.startswith("SP")]
        check(f"{col}: the two spares are adjacent and at one end of the column (DR-0016)",
              len(sp) == N_SPARE and sp == list(range(sp[0], sp[0] + N_SPARE))
              and (sp[0] == 0 or sp[-1] == SLOTS - 1), str(sp))
        clk = [i for i, nm in enumerate(order) if nm.startswith("CLK")]
        check(f"{col}: CLK/CLKB occupy the two centre slots (DR-0010 Amendment: the matched span "
              f"is the 22 I/O cells)", clk == [SLOTS // 2 - 1, SLOTS // 2], str(clk))
        # A monotonic run is what makes a repair a two-cell move: DR-0016 shifts bits pos..19 two
        # wires toward the spares, so wire k + 2 must be two slots away from wire k.
        wires = [WIRE_OF[nm] for nm in order if nm in WIRE_OF]
        rng = list(range(N_DATA + N_SPARE))
        check(f"{col}: wires 0..{N_DATA + N_SPARE - 1} run monotonically along the column "
              f"(DR-0016 two-wire shift)", wires in (rng, rng[::-1]), str(wires))
    # Written from the census alone, pass or fail, before any later check can return early: the
    # record says what the slot labels are, and the exit code below is the whole structure's.
    if args.record:
        record = make_slot_record(digest, census, {"script": "layout/check_io_column.py",
                                                   "klt_version": package_version("klayout-tools"),
                                                   "klayout_version": getattr(db, "__version__", None)})
        record_path.parent.mkdir(parents=True, exist_ok=True)
        record_path.write_text(json.dumps(record, indent=2) + "\n")
        print(f"wrote {args.record}: status {record['status']}, " + ", ".join(
            f"{name} {col['data']} data + {col['clock']} clock + {col['spare']} spare"
            for name, col in census.items()))
    # T-22 uses the cell bounding box. The bond-pad openings on mirrored
    # slots have their own centre spacing and Pad.bR edge clearance (DR-0007).
    column = ly.cell("aib_io_column")
    openings = db.Region(column.begin_shapes_rec(ly.layer(9, 0)))
    boxes = sorted((p.bbox() for p in openings.each()), key=lambda b: b.left)
    spacings = [(b.center().x - a.center().x) * ly.dbu for a, b in zip(boxes, boxes[1:])]
    clearances = [(b.left - a.right) * ly.dbu for a, b in zip(boxes, boxes[1:])]
    check("aib_io_column: one bond-pad opening per slot and at least 8.4 um between edges",
          len(boxes) == 2 * SLOTS and min(clearances, default=0) >= 8.4,
          f"centre spacings {sorted(set(spacings))} um, minimum edge clearance "
          f"{min(clearances, default=0):g} um")
    tm2 = db.Region(column.begin_shapes_rec(ly.layer(134, 0))).merged()
    marker = db.Region(column.begin_shapes_rec(ly.layer(41, 0))).merged()
    # Every bond plate carries TopMetal2 (Pad.i); the TopMetal2 beyond the plates is the L1
    # route, which the connectivity checks below account for lane by lane.
    check("aib_io_column: each TopMetal2 bond plate has matching dfpad recognition",
          marker.count() == 2 * SLOTS and (marker - tm2).is_empty())
    cuts = db.Region(column.begin_shapes_rec(ly.layer(133, 0)))
    check("aib_io_column: no TopVia2 intersects a bond opening (Pad.kR)",
          (cuts & openings).is_empty())
    metal1_top = db.Region(column.begin_shapes_rec(ly.layer(126, 0)))
    metal5 = db.Region(column.begin_shapes_rec(ly.layer(67, 0)))
    # The manual specifies TopMetal1, the v0.3.0 maximum deck tests Metal5.
    # Pad.gR is about the pad stack's own cuts; the 24 L1 capacitor taps (#182) are TopVia2 off
    # the bond plates by design and are accounted for below, with their lanes.
    check("aib_io_column: both Pad.gR landing layers enclose every pad-stack TopVia2 inside dfpad by 1.40 um",
          ((cuts & marker).sized(round(1.40 / ly.dbu)) - (marker & metal1_top & metal5)).is_empty())
    active = db.Region(column.begin_shapes_rec(ly.layer(1, 0)))
    check("aib_io_column: pad-to-Activ clearance stays at least the measured 3.42 um",
          openings.separation_check(active, round(3.42 / ly.dbu)).is_empty(),
          "(Pad.d1R recommends 11.20 um)")
    enclosure = round(PAS_C_ENCLOSURE_UM / ly.dbu)
    check("aib_io_column: TopMetal2 encloses every opening by at least 2.10 um",
          (openings.sized(enclosure) - tm2).is_empty())

    # The L1 loopback route (#182) joins TX pad k to RX pad k (24 slots apart) on TopMetal2,
    # one lane per wire. Each pad's TopMetal1 and TopMetal2 plates must still be one conductor
    # through TopVia2, each lane must touch exactly its own two plates, and the 24 lanes must be
    # 24 distinct conductors of equal drawn length.
    l2n = db.LayoutToNetlist(db.RecursiveShapeIterator(ly, column, []))
    tm1 = l2n.make_layer(ly.layer(126, 0), "TopMetal1")
    tv2 = l2n.make_layer(ly.layer(133, 0), "TopVia2")
    tm2_net = l2n.make_layer(ly.layer(134, 0), "TopMetal2")
    l2n.connect(tm1)
    l2n.connect(tv2)
    l2n.connect(tm2_net)
    l2n.connect(tm1, tv2)
    l2n.connect(tv2, tm2_net)
    l2n.extract_netlist()
    def pad_net(layer, box):
        return l2n.probe_net(layer, box.center().to_dtype(ly.dbu))

    def key(net):
        return None if net is None else (net.circuit().name, net.cluster_id)

    check("aib_io_column: every TopMetal2 pad plate connects through TopVia2 to its TopMetal1 plate",
          all(key(pad_net(tm1, b)) is not None and key(pad_net(tm1, b)) == key(pad_net(tm2_net, b))
              for b in boxes), f"{len(boxes)} pads")

    # The route width is read from the stream: the stripe above TX pad 0, in the strip between
    # the plate top and the lowest lane band, is one route width wide and nothing else is there.
    plate_top = round(PAD_UPPER[3] / ly.dbu)
    cx0 = boxes[0].center().x
    probe = db.Region(db.Box(cx0 - round(5.0 / ly.dbu), plate_top + round(0.5 / ly.dbu),
                             cx0 + round(5.0 / ly.dbu), plate_top + round(1.5 / ly.dbu)))
    stripe = (tm2 & probe).merged()
    if not (stripe.count() == 1 and stripe.bbox().height() == probe.bbox().height()):
        check("aib_io_column: L1 route width is readable above TX pad 0", False, str(stripe.bbox()))
        return 1
    route_w = stripe.bbox().width() / k
    route = (tm2 - marker).merged()
    check("aib_io_column: L1 route is nowhere wider than its width and meets TopMetal2 minimum width",
          route.sized(-round(route_w / 2 / ly.dbu) - 10).is_empty()
          and route.width_check(round(TM2_MIN_WIDTH_UM / ly.dbu) - 1).is_empty(), f"width {route_w:g} um")
    lanes = []
    for lane in range(SLOTS):
        c_tx, c_rx = boxes[lane], boxes[SLOTS + lane]
        probes = [pad_net(tm1, c_tx), pad_net(tm2_net, c_tx),
                  pad_net(tm1, c_rx), pad_net(tm2_net, c_rx)]
        keys = {(p.circuit().name, p.cluster_id) for p in probes}
        shapes = l2n.shapes_of_net(probes[1], tm2_net, True)
        plates = (shapes & marker).merged()
        own = (marker.interacting(db.Region(c_tx)) + marker.interacting(db.Region(c_rx))).merged()
        lanes.append((keys, plates, own, (shapes - marker).merged()))
    check("aib_io_column: L1 joins each TX pad to its paired RX pad with every plate on the lane conductor",
          all(len(l[0]) == 1 for l in lanes), f"{sum(len(l[0]) == 1 for l in lanes)} of {SLOTS} lanes")
    check("aib_io_column: no two L1 lanes share a conductor",
          len({next(iter(l[0])) for l in lanes}) == SLOTS)
    foreign = [i for i, l in enumerate(lanes) if not (l[1] ^ l[2]).is_empty()]
    check("aib_io_column: each L1 lane touches only its own two bond plates", not foreign,
          ",".join(map(str, foreign)))
    areas = [l[3].area() for l in lanes]
    lane_length_nm = areas[0] * ly.dbu * ly.dbu / route_w * 1000   # nm, once the lengths check passes
    check("aib_io_column: all 24 L1 lanes have equal drawn route length", len(set(areas)) == 1,
          f"{areas[0] * ly.dbu * ly.dbu / route_w:.3f} um at {route_w:g} um width")
    check("aib_io_column: no L1 route shape lies over a bond opening", (route & openings).is_empty())

    # The L1 compensation capacitors (#182): one cap_cmim per lane, from the lane net to VSS, all
    # 24 alike and each tapped at one path distance from the TX plate edge. Where the taps are is
    # the generator's plan (gen_io_column.l1_cap_plan; `gen_io_column.py --check` is what holds it
    # to one path distance, which no walk of the stream could re-derive through the meanders);
    # the stream is read against that plan.
    width, lanes = l1_plan()
    plan = l1_cap_plan(width, lanes, l1_cap_tap(width, lanes))
    mim = db.Region(column.begin_shapes_rec(ly.layer(36, 0))).merged()
    vmim = db.Region(column.begin_shapes_rec(ly.layer(129, 0)))
    plates = sorted((p.bbox() for p in mim.each()), key=lambda b: (b.left, b.bottom))
    drawn = (round(L1_CAP_W / 1000.0 / ly.dbu), round(L1_CAP_L / 1000.0 / ly.dbu))
    check("aib_io_column: 24 cap_cmim plates of one drawn size",
          len(plates) == SLOTS and {(b.width(), b.height()) for b in plates} == {drawn},
          f"{len(plates)} plates, sizes {sorted({(b.width() * ly.dbu, b.height() * ly.dbu) for b in plates})} um")
    taps = [(x, y) for _, x, y, _ in plan]
    # One plate centred on each planned tap: the same path distance on every lane.
    centres = sorted(((b.center().x * ly.dbu, b.center().y * ly.dbu) for b in plates), key=lambda c: (round(c[0], 3), round(c[1], 3)))
    planned = sorted(((x / 1000.0, y / 1000.0) for x, y in taps), key=lambda c: (round(c[0], 3), round(c[1], 3)))
    tap_nm = l1_cap_tap(width, lanes)
    check("aib_io_column: every cap_cmim is centred on its lane's planned tap, all at one path distance",
          all(abs(a[0] - b[0]) < 1e-3 and abs(a[1] - b[1]) < 1e-3 for a, b in zip(centres, planned)),
          f"tap {tap_nm / 1000:.3f} um from the TX plate edge on all 24 lanes "
          f"({100 * tap_nm / lane_length_nm:.2f} % of the lane)")
    tap_cuts = (cuts - marker).merged()
    tap_boxes = sorted((db.Box(round(x / 1000.0 / ly.dbu) - round(0.45 / ly.dbu), round(y / 1000.0 / ly.dbu) - round(0.45 / ly.dbu),
                               round(x / 1000.0 / ly.dbu) + round(0.45 / ly.dbu), round(y / 1000.0 / ly.dbu) + round(0.45 / ly.dbu))
                        for x, y in taps), key=lambda b: (b.left, b.bottom))
    check("aib_io_column: exactly one TopVia2 per lane off the bond plates, at its planned tap",
          tap_cuts.count() == SLOTS
          and sorted((p.bbox() for p in tap_cuts.each()), key=lambda b: (b.left, b.bottom)) == tap_boxes,
          f"{tap_cuts.count()} tap cuts")
    check("aib_io_column: each cap_cmim's TopMetal1 island lies inside its plate (MIM.e) and encloses its Vmim cuts",
          (metal1_top.interacting(mim) - mim).is_empty()
          and (vmim.sized(round(0.42 / ly.dbu)) - metal1_top).is_empty() and vmim.inside(mim).count() == vmim.count())
    # Connectivity: the top plate is the lane's own conductor, through Vmim, the island and the
    # tap's TopVia2; the bottom plate is VSS through Via4, Metal4, Via3 and the Metal3 network.
    l2c = db.LayoutToNetlist(db.RecursiveShapeIterator(ly, column, []))
    layers = {"M2": 10, "V2": 29, "M3": 30, "V3": 49, "M4": 50, "V4": 66, "M5": 67, "MIM": 36,
              "Vmim": 129, "TM1": 126, "TV2": 133, "TM2": 134}
    c = {key: l2c.make_layer(ly.layer(number, 0), key) for key, number in layers.items()}
    for metal in ("M2", "M3", "M4", "M5", "MIM", "TM1", "TM2"):
        l2c.connect(c[metal])
    # The plates are two electrodes: Metal5 is under the MIM dielectric, not on it.
    for lower, upper in (("M2", "V2"), ("V2", "M3"), ("M3", "V3"), ("V3", "M4"), ("M4", "V4"), ("V4", "M5"),
                         ("MIM", "Vmim"), ("Vmim", "TM1"), ("TM1", "TV2"), ("TV2", "TM2")):
        l2c.connect(c[lower], c[upper])
    l2c.extract_netlist()
    labels = label_clusters(ly, column, l2c, c)
    tops, bottoms, shorts = set(), set(), []
    for lane, (k, x, y, _) in enumerate(plan):
        lane_key = key(l2c.probe_net(c["TM2"], boxes[lane].center().to_dtype(ly.dbu)))
        plate = db.DPoint(x / 1000.0, y / 1000.0)
        top = l2c.probe_net(c["MIM"], plate)
        under = db.DPoint(x / 1000.0, y / 1000.0 + (L1_CAP_L / 2 + 300) / 1000.0)
        bottom = l2c.probe_net(c["M5"], under)
        tops.add(key(top))
        bottoms.add(bottom.cluster_id if bottom else None)
        if key(top) != lane_key or key(bottom) == lane_key or labels.get(bottom.cluster_id) != {"VSS"}:
            shorts.append(k)
    check("aib_io_column: every cap_cmim's top plate is its lane's own conductor, one per lane",
          len(tops) == SLOTS and None not in tops
          and not any(key(l2c.probe_net(c["TM2"], b.center().to_dtype(ly.dbu))) not in tops for b in boxes[:SLOTS]),
          f"{len(tops)} distinct top-plate nets")
    check("aib_io_column: every cap_cmim's bottom plate is on VSS and on no lane",
          len(bottoms) == 1 and None not in bottoms and all(labels.get(b) == {"VSS"} for b in bottoms) and not shorts,
          "lanes " + ",".join(map(str, shorts)) if shorts else f"one bottom net, VSS; {vmim.count()} Vmim cuts")
    return 0 if ok else 1



if __name__ == "__main__":
    sys.exit(main())
