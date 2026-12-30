"""Reduce the drawn RX pad and rail metals, cuts and contacts to terminal resistors.

Voltages live at rectangular metal-cell centres. The transverse face width
and the distance between centres set each sheet resistance. A Dirichlet to
Neumann reduction preserves the DC terminal currents for arbitrary terminal
voltages. The PDK diode owns the conductors inside its native M2 electrodes.
"""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re

import klayout.db as db
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import splu

METAL = [8, 10, 30, 50, 67, 126, 134]
CUT = [19, 29, 49, 66, 125, 133]
METAL_NAMES = ["Metal1", "Metal2", "Metal3", "Metal4", "Metal5", "TopMetal1", "TopMetal2"]
VIA_NAMES = ["Via1", "Via2", "Via3", "Via4", "TopVia1", "TopVia2"]
GROUPS = [("pad", "dp_pad", "mn_pad"), ("vddio", "dp_vdd"), ("vss", "mn_src", "mn_bulk")]


def grid_axis(coordinates, pitch):
    boundaries = sorted(set(coordinates))
    points = []
    for start, stop in zip(boundaries, boundaries[1:]):
        count = math.ceil((stop - start) / pitch)
        points.extend(start + (stop - start) * i // count for i in range(count))
    return np.array([*points, boundaries[-1]])


def mesh_sheet(region, electrodes, pitch, sheet_ohm, offset, add_edges):
    boxes = [p.bbox() for p in region.merged().decompose_trapezoids_to_region().each() if p.is_box()]
    if sum(b.area() for b in boxes) != region.area():
        raise ValueError("non-Manhattan metal in sheet solve")
    boundaries = boxes + electrodes
    x = grid_axis([v for b in boundaries for v in (b.left, b.right)], pitch)
    y = grid_axis([v for b in boundaries for v in (b.bottom, b.top)], pitch)
    metal = np.zeros((len(y) - 1, len(x) - 1), dtype=bool)
    for b in boxes:
        left, right = np.searchsorted(x, [b.left, b.right])
        bottom, top = np.searchsorted(y, [b.bottom, b.top])
        metal[bottom:top, left:right] = True
    nodes = np.full(metal.shape, -1)
    nodes[metal] = np.arange(offset, offset + metal.sum())
    dx, dy = np.diff(x), np.diff(y)
    j, i = np.where(metal[:, :-1] & metal[:, 1:])
    add_edges(nodes[j, i], nodes[j, i + 1], sheet_ohm * (dx[i] + dx[i + 1]) / (2 * dy[j]))
    j, i = np.where(metal[:-1, :] & metal[1:, :])
    add_edges(nodes[j, i], nodes[j + 1, i], sheet_ohm * (dy[j] + dy[j + 1]) / (2 * dx[i]))
    return (x, y, nodes), offset + metal.sum()


def cut_node(mesh, box):
    x, y, nodes = mesh
    p = box.center()
    node = nodes[np.searchsorted(y, p.y, side="right") - 1, np.searchsorted(x, p.x, side="right") - 1]
    if node < 0:
        raise ValueError(f"cut {box} does not contact a conductor")
    return node


def reduce_terminals(laplacian, labels, groups):
    _, components = connected_components(laplacian, directed=False)
    result = {}
    if len({components[labels[group[0]]] for group in groups}) != len(groups):
        raise ValueError("PAD and supply paths must be separate metal components")
    for group in groups:
        terminal = np.array([labels[t] for t in group])
        component = components[terminal[0]]
        if not np.all(components[terminal] == component):
            raise ValueError(f"disconnected current path on {group}")
        internal = np.setdiff1d(np.flatnonzero(components == component), terminal)
        cross = laplacian[internal][:, terminal]
        solve = splu(laplacian[internal][:, internal].tocsc()).solve
        admittance = laplacian[terminal][:, terminal].toarray() - cross.T @ solve(cross.toarray())
        if not np.allclose(admittance.sum(axis=1), 0, atol=1e-6):
            raise ValueError(f"current imbalance at {group}")
        result[group[0]] = {
            f"{a} {b}": round(-1 / admittance[i, j], 8)
            for i, a in enumerate(group)
            for j, b in enumerate(group)
            if i < j and admittance[i, j] < -1e-8
        }
    return result


def access(stream, itf, pitch_nm, feed):
    layout = db.Layout()
    layout.read(str(stream))
    cell = layout.cell("aib_io_rx")
    dbu = layout.dbu
    pitch = round(pitch_nm / (1000 * dbu))
    if pitch < 1:
        raise ValueError("pitch must span at least one database unit")

    def box(*xy):
        return db.DBox(*xy).to_itype(dbu)

    def boxes(layer):
        return sorted({s.box for s in cell.shapes(layout.layer(layer, 0)).each() if s.is_box()})

    material = itf.read_text()

    def resistance(kind, name, key):
        (value,) = re.findall(rf"^{kind}\s+{name}\s+\{{[^}}]*\b{key}=([\d.]+)", material, re.M)
        return float(value)

    (primary,) = list(cell.each_inst())
    if primary.cell.name != "diodevdd_2kv":
        raise ValueError("expected the single PDK primary")
    pins = sorted(
        (s.box.transformed(primary.trans) for s in primary.cell.shapes(layout.layer(10, 2)).each()),
        key=lambda b: b.bottom,
    )
    pad_pin, vdd_pin = pins
    (opening,) = boxes(9)
    # shared_ports places 0.20 µm squares on M3 at x=1, centred on each rail.
    ports = {
        "pad": [(134, opening)],
        "dp_pad": [(10, pad_pin)],
        "dp_vdd": [(10, vdd_pin)],
        "vddio": [(30, box(0.9, 52.7, 1.1, 52.9))],
        "vss": [(30, box(0.9, 2.3, 1.1, 2.5))],
    }
    groups = list(GROUPS)
    # At an idealised abutment face M3 and TM1 are equipotential over their width.
    if feed == "edges":
        cell_width = 55.0
        for i, (rail, tm1, m3) in enumerate(
            (("vddio", (31.6, 51.6), (52.0, 53.6)), ("vss", (0.0, 20.0), (1.6, 3.2))), 1
        ):
            faces = []
            for side, x0, x1 in (("left", 0, 0.005), ("right", cell_width - 0.005, cell_width)):
                name = f"{rail}_{side}"
                faces.append(name)
                ports[name] = [(level, box(x0, lo, x1, hi)) for level, (lo, hi) in ((30, m3), (126, tm1))]
            groups[i] = (*groups[i], *faces)

    contacts = {"mn_pad": [], "mn_src": [], "mn_bulk": []}
    active = box(9.2, 43.6, 14.06, 45.94)
    pickup = box(8.2, 38.7, 18.8, 42.4)
    for cut in boxes(6):
        p = cut.center()
        if active.contains(p):
            stripe = round((p.x * dbu - 9.35) / 0.57)
            contacts["mn_pad" if stripe % 2 else "mn_src"].append(cut)
        elif pickup.contains(p):
            contacts["mn_bulk"].append(cut)
    counts = {key: len(cuts) for key, cuts in contacts.items()}
    if counts != {"mn_pad": 28, "mn_src": 35, "mn_bulk": 208}:
        raise ValueError(f"unexpected Mn1 contact census {counts}")

    edges, meshes = [], {}

    def add_edges(a, b, ohm):
        edges.append((np.asarray(a), np.asarray(b), np.asarray(ohm)))

    node_count = 0
    for layer, name in zip(METAL, METAL_NAMES, strict=True):
        region = db.Region(cell.shapes(layout.layer(layer, 0)))
        if layer == 10:
            for electrode in pins:
                region.insert(electrode)
        electrodes = [rect for faces in ports.values() for level, rect in faces if level == layer]
        sheet = resistance("CONDUCTOR", name, "RPSQ")
        meshes[layer], node_count = mesh_sheet(region, electrodes, pitch, sheet, node_count, add_edges)
    for i, name in enumerate(VIA_NAMES):
        cuts = boxes(CUT[i])
        add_edges(
            [cut_node(meshes[METAL[i]], b) for b in cuts],
            [cut_node(meshes[METAL[i + 1]], b) for b in cuts],
            np.full(len(cuts), resistance("VIA", name, "RPV")),
        )
    # Contract each actual electrode exactly, without an artificial low resistor.
    representatives = np.arange(node_count + len(contacts))
    labels = {}
    for name, faces in ports.items():
        faces_nodes = []
        for layer, rect in faces:
            x, y, nodes = meshes[layer]
            left, right = np.searchsorted(x, [rect.left, rect.right])
            bottom, top = np.searchsorted(y, [rect.bottom, rect.top])
            ids = nodes[bottom:top, left:right].ravel()
            if not len(ids) or np.any(ids < 0):
                raise ValueError(f"electrode {name} is outside the metal")
            faces_nodes.append(ids)
        ids = np.concatenate(faces_nodes)
        representatives[ids] = ids[0]
        labels[name] = ids[0]
    for name, cuts in contacts.items():
        labels[name] = node_count
        add_edges(
            np.full(len(cuts), node_count),
            [cut_node(meshes[8], b) for b in cuts],
            np.full(len(cuts), resistance("VIA", "ContIntActiv", "RPV")),
        )
        node_count += 1

    a, b, ohm = (np.concatenate(v) for v in zip(*edges))
    a, b = representatives[a], representatives[b]
    # An edge inside a contracted electrode carries zero current. Exclude it
    # before summation to avoid subtracting large, nearly equal diagonal terms.
    outside = a != b
    a, b, g = a[outside], b[outside], 1 / ohm[outside]
    matrix = coo_matrix(
        (np.r_[g, g, -g, -g], (np.r_[a, b, a, b], np.r_[a, b, b, a])), shape=(node_count, node_count)
    ).tocsr()
    matrix.eliminate_zeros()
    return dict(
        gds_sha256=hashlib.sha256(stream.read_bytes()).hexdigest(),
        itf_sha256=hashlib.sha256(itf.read_bytes()).hexdigest(),
        feed=feed,
        mesh_max_um=pitch * dbu,
        contact_count=counts,
        resistors_ohm=reduce_terminals(matrix, labels, groups),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stream", type=Path)
    parser.add_argument("--feed", choices=["metal3", "edges"], required=True)
    parser.add_argument("--pitch-nm", type=int, default=120)
    args = parser.parse_args()
    itf = Path(os.environ["PDK_ROOT"]) / "ihp-sg13g2/libs.tech/parasitics/itf/sg13g2_typ.itf"
    print(json.dumps(access(args.stream, itf, args.pitch_nm, args.feed), indent=2))
