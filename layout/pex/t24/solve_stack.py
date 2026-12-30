"""Solve the isolated, equipotential five-plate landing above grounded silicon.

Run with klayout, netgen-mesher and ngsolve (versions in the result). Coordinates
throughout the mesh are micrometres. Integrating epsilon_r |grad V|^2 at 1 V
gives C / epsilon_0 in micrometres, or C in fF after multiplying by 0.00885419.
"""
import hashlib
import json
import math
from pathlib import Path

import klayout.db as db
import netgen
from netgen.occ import Box, Glue, OCCGeometry, Z
import ngsolve as ng

HERE = Path(__file__).resolve().parent
GDS = HERE.parents[1] / "aib_io_column.gds"
STACKUP = HERE / "stackup.json"


def plate_geometry(layout, spec):
    cell = layout.cell(spec["top"])

    def boxes(layer):
        return [s.box for s in cell.shapes(layout.layer(*layer)).each() if s.is_box()]

    opening, = boxes(spec["opening_layer"])
    plate_boxes = []
    plates = []
    for layer in spec["plates"]:
        plate, = [b for b in boxes(layer["gds"]) if (b & opening) == opening]
        plate_boxes.append(plate)
        rect = plate.to_dtype(layout.dbu)
        deck_ff = rect.area() * layer["area_ff_um2"] + rect.perimeter() * layer["perim_ff_um"]
        plates.append({"layer": layer["name"], "xy_um": [rect.left, rect.bottom, rect.right, rect.top],
                       "z_um": layer["z_um"], "deck_ff": deck_ff})
    via_counts = []
    for lower, upper, layer in zip(plate_boxes[:-1], plate_boxes[1:], spec["via_layers_bottom_to_top"], strict=True):
        cuts = [b for b in boxes(layer) if b.overlaps(lower) or b.overlaps(upper)]
        if not cuts or any((b & lower & upper) != b for b in cuts):
            raise ValueError(f"via layer {layer} falls outside the overlap of the pad plates")
        via_counts.append(len(cuts))
    rect = opening.to_dtype(layout.dbu)
    return plates, [rect.left, rect.bottom, rect.right, rect.top], via_counts


def solid(xy, z0, z1):
    x0, y0, x1, y1 = xy
    return Box((x0, y0, z0), (x1, y1, z1))


def solve(plates, opening, dielectrics, extent, maxh, filled):
    # The open model omits plugs. Filling every inter-plate overlap encloses
    # all plugs and gives a second estimate of their effect on the fringe.
    electrode = solid(plates[0]["xy_um"], *plates[0]["z_um"])
    for below, above in zip(plates, plates[1:]):
        if filled:
            a, b = below["xy_um"], above["xy_um"]
            overlap = [max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])]
            electrode += solid(overlap, below["z_um"][1], above["z_um"][0])
        electrode += solid(above["xy_um"], *above["z_um"])
    return solve_electrode(electrode, plates[-1]["z_um"][1], opening, dielectrics, extent, maxh, filled)


def solve_electrode(electrode, top_z, opening, dielectrics, extent, maxh, filled, *, vddio=None):
    """Solve the landing at 1 V, with optional coupling to a separate VDDIO electrode."""
    electrode.faces.name = "pad"
    electrode.faces.maxh = maxh

    cx, cy = (opening[0] + opening[2]) / 2, (opening[1] + opening[3]) / 2
    domain = [cx - extent, cy - extent, cx + extent, cy + extent]
    oxide = solid(domain, *dielectrics["oxide"]["z_um"])
    oxide.faces.Min(Z).name = "substrate"
    nitride = solid(domain, *dielectrics["nitride"]["z_um"])
    pass_top = dielectrics["nitride"]["z_um"][1]
    window = solid(opening, top_z, pass_top)
    # The exposed face bounds air inside the opening. It vanishes from the
    # oxide cut, so impose the pad potential on the air side here.
    window.faces.Min(Z).name = "pad"
    window.faces.Min(Z).maxh = maxh
    bulk_oxide = oxide - electrode - window
    boundaries = "pad|substrate"
    if vddio is not None:
        vddio.faces.name = "vddio"
        vddio.faces.maxh = maxh
        bulk_oxide -= vddio
        boundaries += "|vddio"
    regions = [bulk_oxide.mat("oxide"), (nitride - window).mat("nitride"),
               (solid(domain, pass_top, extent) + window).mat("air")]
    mesh = ng.Mesh(OCCGeometry(Glue(regions)).GenerateMesh(maxh=extent / 4, grading=0.4))
    # Check *all* conductor surfaces, including the floor of the air window,
    # inherited their boundary condition through the Boolean operations.
    pad_area = ng.Integrate(1, mesh, definedon=mesh.Boundaries("pad"))
    if not math.isclose(pad_area, sum(f.mass for f in electrode.faces), rel_tol=1e-8):
        raise ValueError(f"incomplete pad boundary ({pad_area} um^2)")
    ground_area = ng.Integrate(1, mesh, definedon=mesh.Boundaries("substrate"))
    if not math.isclose(ground_area, (2 * extent) ** 2, rel_tol=1e-8):
        raise ValueError("incomplete substrate boundary")
    if vddio is not None:
        supply_area = ng.Integrate(1, mesh, definedon=mesh.Boundaries("vddio"))
        if not math.isclose(supply_area, sum(f.mass for f in vddio.faces), rel_tol=1e-8):
            raise ValueError(f"incomplete VDDIO boundary ({supply_area} um^2)")
    space = ng.H1(mesh, order=2, dirichlet=boundaries)
    u, v = space.TnT()
    er = mesh.MaterialCF({k: mat["er"] for k, mat in dielectrics.items()})
    stiffness = ng.BilinearForm(er * ng.grad(u) * ng.grad(v) * ng.dx, symmetric=True)
    pre = ng.Preconditioner(stiffness, "bddc")
    stiffness.Assemble()

    def excite(name):
        potential = ng.GridFunction(space)
        potential.Set(mesh.BoundaryCF({name: 1}, default=0), definedon=mesh.Boundaries(boundaries))
        inverse = ng.CGSolver(stiffness.mat, pre.mat, tol=1e-10, maxiter=1000)
        potential.vec.data -= inverse * (stiffness.mat * potential.vec)
        if inverse.GetSteps() >= 1000:
            raise ValueError(f"field solve did not converge for {name}")
        return potential

    pad = excite("pad")
    cap = ng.Integrate(er * ng.grad(pad) * ng.grad(pad), mesh) * 0.0088541878128
    result = {"domain_half_width_and_height_um": extent, "pad_maxh_um": maxh,
              "filled_via_gaps": filled, "pad_surface_um2": pad_area, "elements": mesh.ne, "dofs": space.ndof,
              "capacitance_ff": cap}
    if vddio is not None:
        supply = excite("vddio")
        # The cross term of the Maxwell matrix is the negative mutual capacitance.
        mutual = -ng.Integrate(er * ng.grad(pad) * ng.grad(supply), mesh) * 0.0088541878128
        if not 0 < mutual < cap:
            raise ValueError(f"invalid PAD–VDDIO capacitance ({mutual} fF)")
        result.update(vddio_surface_um2=supply_area, pad_vddio_ff=mutual, pad_substrate_ff=cap - mutual)
    return result


def main():
    spec = json.loads(STACKUP.read_text())
    layout = db.Layout()
    layout.read(str(GDS))
    plates, opening, via_counts = plate_geometry(layout, spec)
    # Compare domain size, then refine both models of the via gaps.
    runs = [solve(plates, opening, spec["dielectrics"], extent, h, filled)
            for extent, h, filled in [(80, 4, False), (160, 4, False),
                                      (160, 2, False), (160, 1, False),
                                      (160, 2, True), (160, 1, True)]]
    result = {"ngsolve": ng.__version__, "netgen": netgen.__version__,
              "gds_sha256": hashlib.sha256(GDS.read_bytes()).hexdigest(),
              "stackup_sha256": hashlib.sha256(STACKUP.read_bytes()).hexdigest(),
              "opening_xy_um": opening, "plates": plates, "via_counts": via_counts, "runs": runs,
              "deck_ff": sum(p["deck_ff"] for p in plates), "field_ff": runs[-1]["capacitance_ff"]}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
