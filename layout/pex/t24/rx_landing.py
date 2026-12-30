"""Measure the redrawn landing on GDS and solve its electrostatic field with the VDDIO metal around it.

The area/perimeter removed from the deck PAD shunt is measured in context.
Where adjacent-level metal could already have redirected charge to an explicit
coupling capacitor, retain the full overlap in the circuit.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import klayout.db as db

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import solve_stack as field
from landing_partition import exposed_region

sys.path.insert(0, str(HERE.parents[1]))
from check_io_column import metal_clusters
from gen_data_rx import SHELVES, io

SHORT = {"Metal3": "M3", "Metal4": "M4", "Metal5": "M5", "TopMetal1": "TM1", "TopMetal2": "TM2"}
# Heights from the pinned sg13g2_for_EM.xs, as in stackup.json (which starts at Metal3).
SUPPLY_Z_UM = {"M1": (1.04, 1.46), "M2": (2.0, 2.49), "M3": (3.03, 3.52), "M4": (4.06, 4.55),
               "M5": (5.09, 5.58), "TM1": (6.43, 8.43)}
# klayout-tools 0.10.0 SG13G2 metal_overlaps, M1-M2 upwards.
CROSSOVER_FF_UM2 = (0.067225, 0.067225, 0.067225, 0.067225, 0.042708, 0.012965)


def measure(layout, spec):
    cell = layout.cell(spec["top"])
    (opening,) = [s.box for s in cell.shapes(layout.layer(*spec["opening_layer"])).each() if s.is_box()]
    plates, accounting = [], []
    conductor_layers = [io.LAY["M2"], *(layer["gds"] for layer in spec["plates"])]
    # Keep other shapes even where they overlap a rectangle in the landing.
    # Flattening before removing the rectangles would lose this information.
    regions = []
    for index, gds_layer in enumerate(conductor_layers):
        layer = layout.layer(*gds_layer)
        full = db.Region(cell.begin_shapes_rec(layer))
        rectangles = [s[0] for s in SHELVES] if index in (1, 2) else [io.PAD_UPPER]
        expected = {db.DBox(*xy).to_itype(layout.dbu) for xy in rectangles} if index else set()
        others, landing = db.Region(), db.Region()
        found = []
        for shape in cell.shapes(layer).each():
            if shape.is_box() and shape.box in expected:
                found.append(shape.box)
                landing.insert(shape.box)
            elif shape.is_box() or shape.is_path() or shape.is_polygon():
                others.insert(shape.polygon)
        for instance in cell.each_inst():
            others += db.Region(instance.cell.begin_shapes_rec(layer)).transformed(instance.trans)
        if (
            len(found) != len(expected)
            or set(found) != expected
            or not ((landing + others) ^ full).is_empty()
        ):
            raise ValueError(f"cannot partition the landing on {gds_layer}")
        regions.append((full.merged(), others.merged(), landing))
        for box in sorted(found, key=lambda b: b.bottom):
            layer_spec = spec["plates"][index - 1]
            r = box.to_dtype(layout.dbu)
            plates.append(
                dict(
                    layer=layer_spec["name"],
                    xy_um=[r.left, r.bottom, r.right, r.top],
                    z_um=layer_spec["z_um"],
                    deck_ff=r.area() * layer_spec["area_ff_um2"] + r.perimeter() * layer_spec["perim_ff_um"],
                )
            )

    names = ["M2", *(SHORT[layer["name"]] for layer in spec["plates"])]
    l2n, layers = metal_clusters(layout, cell)
    pad_cluster = probe_pad(l2n, layers, opening)
    pad_net = {name: l2n.shapes_of_net(pad_cluster, layers[name], True).merged() for name in names}
    for i, layer in enumerate(spec["plates"], 1):
        full, other, pad = regions[i]
        neighbours = [j for j in (i - 1, i + 1) if j < len(regions)]
        exposed = exposed_region(
            pad - other, [regions[j][1] for j in neighbours], [pad_net[names[j]] for j in neighbours]
        )
        area = exposed.area() * layout.dbu**2
        perimeter = (full.perimeter() - other.perimeter()) * layout.dbu
        accounting.append(
            dict(
                layer=layer["name"],
                area_um2=area,
                perimeter_um=perimeter,
                deck_ff=area * layer["area_ff_um2"] + perimeter * layer["perim_ff_um"],
            )
        )
    r = opening.to_dtype(layout.dbu)
    return plates, accounting, [r.left, r.bottom, r.right, r.top]


def probe_pad(l2n, layers, opening):
    r = opening.to_dtype(l2n.internal_layout().dbu)
    pad = l2n.probe_net(layers["TM2"], r.center())
    if pad is None:
        raise ValueError("no PAD conductor under the bond opening")
    return pad


def supply_metal(layout, cell, opening, net, spec):
    """All Metal1..TopMetal1 rectangles of the labelled supply, plus its deck crossover to the landing."""
    l2n, layers = metal_clusters(layout, cell)
    pad = probe_pad(l2n, layers, opening)
    tags = [(key, s.text) for key, layer in (("TM1", io.LAY["TM1lbl"]), ("M3", io.LAY["M3lbl"]))
            for s in cell.shapes(layout.layer(*layer)).each() if s.is_text() and s.text.string == net]
    clusters = {}
    for key, tag in tags:
        found = l2n.probe_net(layers[key], db.DPoint(tag.x * layout.dbu, tag.y * layout.dbu))
        if found is not None:
            clusters[found.cluster_id] = found
    if len(clusters) != 1 or pad.cluster_id in clusters:
        raise ValueError(f"expected one {net} conductor, separate from PAD")
    (supply,) = clusters.values()

    rectangles = {}
    for name in SUPPLY_Z_UM:
        region = l2n.shapes_of_net(supply, layers[name], True).merged()
        boxes = [p.bbox() for p in region.decompose_trapezoids_to_region().each() if p.is_box()]
        if sum(b.area() for b in boxes) != region.area():
            raise ValueError(f"expected Manhattan {net} metal on {name}")
        if boxes:
            rects = [b.to_dtype(layout.dbu) for b in sorted(boxes, key=lambda b: (b.bottom, b.left))]
            rectangles[name] = [[r.left, r.bottom, r.right, r.top] for r in rects]
    return rectangles


def landing_crossover(plates, rectangles, dbu):
    """Deck crossover capacitance the extraction already places between the landing and this supply."""
    def region(rects):
        out = db.Region()
        for xy in rects:
            out.insert(db.DBox(*xy).to_itype(dbu))
        return out.merged()

    order = list(SUPPLY_Z_UM) + ["TM2"]
    total = 0
    for layer in spec_layers(plates):
        i = order.index(layer)
        pad = region(p["xy_um"] for p in plates if SHORT[p["layer"]] == layer)
        for j in (i - 1, i + 1):
            if 0 <= j < len(order) and order[j] in rectangles:
                area = (pad & region(rectangles[order[j]])).area() * dbu**2
                total += area * CROSSOVER_FF_UM2[min(i, j)]
    return total


def spec_layers(plates):
    return sorted({SHORT[p["layer"]] for p in plates})


def supply_electrode(rectangles, filled):
    """One electrode for the supply metal; optionally fill every adjacent-level overlap (via bound)."""
    solids = [field.solid(xy, *SUPPLY_Z_UM[name]) for name, rects in rectangles.items() for xy in rects]
    if filled:
        names = list(SUPPLY_Z_UM)
        for lower, upper in zip(names, names[1:]):
            for a in rectangles.get(lower, []):
                for b in rectangles.get(upper, []):
                    xy = [max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])]
                    if xy[0] < xy[2] and xy[1] < xy[3]:
                        solids.append(field.solid(xy, SUPPLY_Z_UM[lower][1], SUPPLY_Z_UM[upper][0]))
    conductor = solids[0]
    for solid in solids[1:]:
        conductor += solid
    return conductor


def electrode(plates, filled):
    conductor = field.solid(plates[0]["xy_um"], *plates[0]["z_um"])
    for above in plates[1:]:
        conductor += field.solid(above["xy_um"], *above["z_um"])
        lower_faces = [p["z_um"][1] for p in plates if p["z_um"][1] < above["z_um"][0]]
        if not filled or not lower_faces:
            continue
        lower_z = max(lower_faces)
        for below in (p for p in plates if p["z_um"][1] == lower_z):
            a, b = below["xy_um"], above["xy_um"]
            xy = [max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])]
            if xy[0] < xy[2] and xy[1] < xy[3]:
                conductor += field.solid(xy, lower_z, above["z_um"][0])
    return conductor


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stream", type=Path)
    parser.add_argument("--isolated", action="store_true", help="replay the historical isolated landing")
    args = parser.parse_args()
    spec = json.loads(field.STACKUP.read_text())
    layout = db.Layout()
    layout.read(str(args.stream))
    plates, accounting, opening = measure(layout, spec)
    cell = layout.cell(spec["top"])
    box = db.DBox(*opening).to_itype(layout.dbu)
    rail = None if args.isolated else supply_metal(layout, cell, box, "VDDIO", spec)
    meshes = [(2, True), (1, False), (1, True)]
    if rail is not None:
        meshes = [(2, True), (1, True), (0.65, True)]
    runs = []
    for h, filled in meshes:
        runs.append(field.solve_electrode(
            electrode(plates, filled), plates[-1]["z_um"][1], opening, spec["dielectrics"], 160, h, filled,
            vddio=supply_electrode(rail, filled) if rail is not None else None,
        ))
        print(json.dumps(runs[-1]), file=sys.stderr, flush=True)
    if rail is not None:
        # Bound on the other supply: hold VSS with VDDIO and compare the total at the same mesh.
        vss = supply_metal(layout, cell, box, "VSS", spec)
        both = {name: rail.get(name, []) + vss.get(name, []) for name in SUPPLY_Z_UM if name in rail or name in vss}
        h, filled = meshes[0]
        with_vss = field.solve_electrode(
            electrode(plates, filled), plates[-1]["z_um"][1], opening, spec["dielectrics"], 160, h, filled,
            vddio=supply_electrode(both, filled),
        )
    result = dict(
        ngsolve=field.ng.__version__,
        netgen=field.netgen.__version__,
        gds_sha256=hashlib.sha256(args.stream.read_bytes()).hexdigest(),
        stackup_sha256=hashlib.sha256(field.STACKUP.read_bytes()).hexdigest(),
        opening_xy_um=opening,
        plates=plates,
        marginal_deck=accounting,
        runs=runs,
        isolated_deck_ff=sum(p["deck_ff"] for p in plates),
        deck_ff=sum(p["deck_ff"] for p in accounting),
        field_ff=runs[-1]["capacitance_ff"],
    )
    if rail is not None:
        (same_mesh,) = [r for r in runs if (r["pad_maxh_um"], r["filled_via_gaps"]) == meshes[0]]
        result.update(
            vddio_return=rail,
            pad_vddio_ff=runs[-1]["pad_vddio_ff"],
            landing_crossover_ff=landing_crossover(plates, rail, layout.dbu),
            vss_bound=dict(run=with_vss, increment_ff=with_vss["capacitance_ff"] - same_mesh["capacitance_ff"]),
        )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
