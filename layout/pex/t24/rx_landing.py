"""Measure the redrawn landing on GDS and solve its electrostatic field with the TopMetal1 VDDIO return.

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

sys.path.insert(0, str(HERE.parents[1]))
from check_io_column import label_clusters, metal_clusters
from gen_data_rx import SHELVES, io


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

    for i, layer in enumerate(spec["plates"], 1):
        full, other, pad = regions[i]
        exposed = pad - other - regions[i - 1][1]
        if i + 1 < len(regions):
            exposed -= regions[i + 1][1]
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


def vddio_return(layout, cell, opening, spec):
    """Read the TM1 conductor connected to the labelled M3 supply."""
    l2n, layers = metal_clusters(layout, cell)
    labels = label_clusters(layout, cell, l2n, layers)
    x0, y0, x1, y1 = opening
    pad = l2n.probe_net(layers["TM2"], db.DPoint((x0 + x1) / 2, (y0 + y1) / 2))
    (tag,) = [s.text for s in cell.shapes(layout.layer(*io.LAY["TM1lbl"])).each()
              if s.is_text() and s.text.string == "VDDIO"]
    supply = l2n.probe_net(layers["TM1"], db.DPoint(tag.x * layout.dbu, tag.y * layout.dbu))
    if pad is None or supply is None or pad.cluster_id == supply.cluster_id:
        raise ValueError("separate PAD and VDDIO conductors are required")
    if labels.get(supply.cluster_id) != {"VDDIO"}:
        raise ValueError("TopMetal1 return does not connect to the labelled VDDIO rail")

    rail = l2n.shapes_of_net(supply, layers["TM1"], True).merged()
    for adjacent in ("M5", "TM2"):
        if not (rail & l2n.shapes_of_net(pad, layers[adjacent], True)).is_empty():
            raise ValueError(f"TopMetal1 VDDIO overlaps PAD on {adjacent}, duplicating deck coupling")

    boxes = [p.bbox() for p in rail.decompose_trapezoids_to_region().each() if p.is_box()]
    if not boxes or sum(b.area() for b in boxes) != rail.area():
        raise ValueError("expected a Manhattan TopMetal1 VDDIO return")
    rects = [b.to_dtype(layout.dbu) for b in sorted(boxes, key=lambda b: (b.bottom, b.left))]
    return {
        "layer": "TopMetal1",
        "z_um": next(layer["z_um"] for layer in spec["plates"] if layer["name"] == "TopMetal1"),
        "rectangles_xy_um": [[r.left, r.bottom, r.right, r.top] for r in rects],
    }


def return_electrode(rail):
    first, *rest = rail["rectangles_xy_um"]
    conductor = field.solid(first, *rail["z_um"])
    for rect in rest:
        conductor += field.solid(rect, *rail["z_um"])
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
    rail = None if args.isolated else vddio_return(layout, layout.cell(spec["top"]), opening, spec)
    meshes = [(2, True), (1, False), (1, True)]
    if rail is not None:
        meshes.append((0.65, True))
    runs = [
        field.solve_electrode(
            electrode(plates, filled), plates[-1]["z_um"][1], opening, spec["dielectrics"], 160, h, filled,
            vddio=return_electrode(rail) if rail is not None else None,
        )
        for h, filled in meshes
    ]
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
        result.update(vddio_return=rail, pad_vddio_ff=runs[-1]["pad_vddio_ff"])
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
