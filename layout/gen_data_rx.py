"""Draw the DR-0043 data receiver as a drop-in, four-pin 55 × 100 µm cell."""

import argparse
from pathlib import Path
import sys


LAYOUT = Path(__file__).resolve().parent
sys.path.insert(0, str(LAYOUT))
import gen_io_column as io

# The bond opening and all three upper plates use the column dimensions.
# Each M3/M4 shelf has a 3-row V3/V4 array (first cut centre and column count).
SHELVES = (
    ((7.8, 54.2, 17.6, 55.8), 8.15, 54.45, 19),
    ((11.6, 85.8, 32.8, 87.4), 11.95, 86.05, 42),
)


def build(layout, primary):
    import klayout.db as db

    io.db = db
    cell = layout.create_cell("aib_io_rx")
    ctx = io.Ctx(io.Draw(layout, cell))
    router = io.Router()
    io.rails_and_pad(ctx, router, False, shelves=SHELVES)
    io.pad_diodes(ctx, router, primary, secondary=False)

    def transistor(device, x, row, gate_row=None, single_tap_row=False):
        name, kind, width, length, fingers, nets = device
        io.mos(
            ctx,
            kind,
            width,
            length,
            fingers,
            x,
            row,
            nets,
            name,
            gate_row=gate_row,
            single_tap_row=single_tap_row,
        )

    transistor(io.DATA_PAD_MN1, 9.2, 52, gate_row=54, single_tap_row=True)
    transistor(io.ESD_CLAMP, 24.65, 6, gate_row=11)
    name, width, length, pad, padi = io.DATA_PAD_RES
    io.rppd(ctx, name, width, length, 16.85, 58, pad, padi)
    transistor(io.DATA_PAD_MP2, 21.7, 43)
    io.build_rx_data(ctx, router, input_pair=("Mnn", "Mnp"))
    primary_return(ctx)
    mn1_buses(ctx, router)
    io.route_unit(ctx, router)
    supply_pickups(ctx.d)
    return cell


def primary_return(ctx):
    d = ctx.d
    # Collect Dp1 cathode along the M2 terminal, climb immediately to TM1.
    for layer in ("M3", "M4", "M5", "TM1"):
        d.rect(layer, 7.4, 96.6, 32.8, 99.0)
    for i in range(48):
        for j in range(4):
            x, y = 8.0 + 0.5 * i, 96.9 + 0.5 * j
            for layer in ("V2", "V3", "V4"):
                d.rect_c(layer, x, y, 0.095)
    for i in range(24):
        for j in range(2):
            d.rect_c("TV1", 8.4 + i, 97.35 + 0.92 * j, 0.21)
    d.rect("TM1", 0.8, 96.6, 9.0, 99.0)
    d.rect("TM1", 0.8, 48.0, 3.6, 99.0)
    # More contacts between the M2 anode and the M3 landing.
    for i in range(13):
        d.rect_c("V2", 12.8 + 1.6 * i, 87.14, 0.095)


def mn1_buses(ctx, router):
    d = ctx.d
    # Via1/2 landing on the PAD drain comb, and a short M4 feed crossing the VDDIO rail.
    coords = (8.0, 46.36, 15.1, 49.68)
    for layer in ("M1", "M2", "M3"):
        d.rect(layer, *coords)
    d.rect("M4", 8.0, 46.36, 15.1, 54.6)
    # Widen the four drain fingers up to their M1 collector.
    for i in (1, 3, 5, 7):
        x = 9.35 + i * 0.57
        d.rect("M1", x - 0.21, 43.68, x + 0.21, 47.25)
    # Stagger additional Via2 cuts between the router's 0.8 um grid points.
    for i in range(8):
        for j in range(4):
            d.rect_c("V2", 8.8 + 0.8 * i, 46.8 + 0.8 * j, 0.095)
    for c in range(9, 18):
        for r in range(56, 61):
            for layer in (0, 1):
                router.own("PAD", layer, c, r)
                ctx.anchor("PAD", layer, c, r)
    for i in range(13):
        for j in range(6):
            x, y = 8.28 + 0.55 * i, 46.6 + 0.55 * j
            d.rect_c("V3", x, y, 0.095)
            # The router already places a Via1 on this drain connection.
            if abs(x - 10.0) >= 0.5 or abs(y - 47.2) >= 0.5:
                d.rect_c("V1", x, y, 0.095)
    # Close the body and source return alongside the fingers. This additional
    # substrate tap goes to the lower VSS strap on M5.
    tap = (8.2, 38.7, 18.8, 42.4)
    for layer in ("Activ", "Sub", "M1", "M4"):
        d.rect(layer, *tap)
    d.rect("M2", 8.2, 38.9, 18.8, 42.4)
    d.rect("M3", 8.2, 38.9, 18.8, 42.4)
    d.rect("pSD", 8.0, 38.5, 19.0, 42.6)
    for i in range(26):
        for j in range(8):
            d.rect_c("Cont", 8.46 + i * 0.39, 39.0 + j * 0.39, 0.08)
    d.rect("M1", 9.2, 41.5, 16.1, 43.28)
    for i in range(19):
        for j in range(6):
            for layer in ("V1", "V3", "V4"):
                d.rect_c(layer, 8.5 + i * 0.54, 39.2 + j * 0.54, 0.095)
    for c in range(9, 23):
        for r in range(47, 52):
            for layer in (0, 1):
                router.own("VSS", layer, c, r)
                ctx.anchor("VSS", layer, c, r)
    d.rect("M5", 7.0, 14.7, 23.2, 42.4)
    for i in range(15):
        for j in range(4):
            d.rect_c("TV1", 7.7 + i, 15.6 + j, 0.21)


def supply_pickups(d):
    """Connect the named Metal3 rail ports to the primary return and local substrate pickup."""
    for layer in ("M3", "M4"):
        d.rect(layer, 0.25, 44.6, 7.15, 53.75)
    d.rect("M5", 0.25, 44.6, 7.15, 52.75)
    d.rect("M5", 0.25, 52.75, 4.55, 98.95)
    d.rect("M5", 0.25, 96.6, 8.1, 98.95)
    for i in range(14):
        for j in range(16):
            for layer in ("V3", "V4"):
                d.rect_c(layer, 0.55 + 0.48 * i, 45.1 + 0.48 * j, 0.095)
    for i in range(7):
        for j in range(7):
            d.rect_c("TV1", 0.8 + 0.89 * i, 45.25 + 0.89 * j, 0.21)
    for layer in ("M3", "M4"):
        d.rect(layer, 0.25, 0.3, 16.15, 4.3)
    d.rect("M5", 0.25, 0.3, 16.15, 15.5)
    for i in range(32):
        for j in range(8):
            for layer in ("V3", "V4"):
                d.rect_c(layer, 0.65 + 0.48 * i, 0.65 + 0.48 * j, 0.095)
    for i in range(17):
        for j in range(4):
            d.rect_c("TV1", 1.0 + 0.89 * i, 1.0 + 0.89 * j, 0.21)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument(
        "--check", action="store_true", help="verify the drawn device table against the netlists"
    )
    args = parser.parse_args()
    io.check_against_netlists(LAYOUT.parent / "design", "dr0043")
    if args.check:
        return
    if args.output is None:
        parser.error("provide an output GDS or --check")
    import klayout.db as db

    io.db = db
    layout = db.Layout()
    layout.dbu = io.DBU
    library = db.Layout()
    library.read(str(LAYOUT / "lvs" / "pdk_diodevdd_2kv.ctl.gds"))
    primary = layout.create_cell("diodevdd_2kv")
    primary.copy_tree(library.cell("diodevdd_2kv"))
    build(layout, primary)
    options = db.SaveLayoutOptions()
    options.gds2_write_timestamps = False
    options.gds2_libname = "rx_trial"
    layout.write(str(args.output), options)


if __name__ == "__main__":
    main()
