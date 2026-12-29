# T-24 data RX pin on the shipped stream

**T-24 fails at all three pad biases.** With the two ESD devices and the field-solved landing, the
500 MHz data RX pin measures 131.02, 137.40 and 148.96 fF in the nominal-corner simulation.
The estimate over 45 PVT corners spans 128.40–156.37 fF. The worst margin to the binding
100 fF is **−56.37 fF**, at full pad bias, FF, 1.08 V and 125 °C. This study covers the
on-die unit cell. Clock pins, the channel and package parasitics are outside its scope.

| Pad bias | Raw RX at TT (fF) | RX with both diodes, deck stack at TT (fF) | RX with both diodes, field stack at TT (fF) | Corrected RX estimate over PVT (fF) | Worst margin (fF) | Raw TX over PVT, supplementary (fF) |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 127.46 | 170.83 | 131.02 | 128.40–133.68 | −33.68 | 217.49–221.53 |
| VDDIO/2 | 128.01 | 177.20 | 137.40 | 134.58–140.94 | −40.94 | 217.53–221.20 |
| VDDIO | 127.83 | 188.76 | 148.96 | 144.20–156.37 | −56.37 | 220.43–224.10 |

The TT columns use `tt/1.200V/27C`. The TX column is the archived tristated-pad reading with
the curated deck's plate sum and omitted diodes. T-24 binds at the data receiver.
[Nominal ngspice report](rx-probe.json) · [135 corner/bias estimates](pvt-estimate.csv) ·
[Raw fleet pin reports](../20261228T045443Z/)

## Landing capacitance

KLayout reads the five metal rectangles enclosing the 30 × 30 µm opening in `aib_io_rx` on
GDS `f9d84ab672cb468d87ccb99f537070d3aef5746c2530e76f65c4d3351aefde51`. Metal3 and
Metal4 each measure 32.7 × 33.2 µm. Metal5, TopMetal1 and TopMetal2 each measure
35.2 × 35.2 µm. Applying the klt 0.10.0 SG13G2 nominal area and perimeter coefficients to
these rectangles gives 17.153 + 13.547 + 12.718 + 12.263 + 8.395 = **64.077 fF**.
The re-extracted PAD shunt is 77.798 fF. DR-0031's 14.1 fF estimate covered the exposed
area of the bottom plate and the overhang only.

NGSolve 6.2.2608 with Netgen 6.2.2608 solves the electrostatic potential in three dimensions
with quadratic tetrahedral elements. The stackup uses the pinned IHP v0.3.0 EM cross-section
for heights and its typical ITF for permittivity. It models planar oxide (relative
permittivity 4.1), a 0.4 µm nitride cap (6.6) and air (1), including the air opening onto
TopMetal2. All five electrodes are at 1 V, with a grounded silicon surface at z = 0 and zero
normal flux at the outer sides and top. Capacitance follows from the field energy at 1 V.
[Stackup input](../../t24/stackup.json) · [Geometry, versions, meshes and capacitances](field.json)

| Box half-width and height (µm) | Maximum element size on pad (µm) | Open inter-plate gaps (fF) | Filled inter-plate gaps (fF) |
|---:|---:|---:|---:|
| 80 | 4 | 24.317 | — |
| 160 | 4 | 24.346 | — |
| 160 | 2 | 24.274 | 24.434 |
| 160 | 1 | 24.172 | **24.274** |

The empty-gap calculation holds the separated plates at the same potential. Filling the
entire overlap at each gap encloses all 729 Via3, 729 Via4, 729 TopVia1 and 48 TopVia2 cuts
on the stream. The two geometries bracket the conductor volume of the physical via arrays.
Their fine-mesh results differ by 0.10 fF. Halving the surface mesh size moves the filled
result by 0.16 fF. The correction uses the larger fine-mesh value, **24.274 fF**.

This is a field reference for an isolated landing over a conducting plane. Neighbouring
metal, substrate impedance and process variation of the dielectric stack are outside the
field domain. Combining it with extracted routing approximates their joint shielding.

## ESD devices and pin current

The pinned extraction reproduces the fleet RX netlist SHA-256 `d289cd6d…` and its
52 devices. The reference carries two `diodevdd_2kv` instances and the extraction carries
zero. The replay copies exactly those two subcircuit cards from the archived schematic,
including the VDDIO cathodes, VSS substrate pins and `m=1`. Each PDK subcircuit uses its
shipped `DEV_A=35`. The primary anode goes to PAD. The secondary goes to the extracted
PADI hub (`\$6`), reached from PAD through the star legs and `X$50`, the 2 µm × 1 µm
`rppd` isolation resistor. The diode model is `sg13g2_esd.lib` from the checksum-pinned
PDK v0.3.0, SHA-256 `4a4fb26a87f64bc6ed807f161cc7b3afaeb8d5ca7230b08ebba728e805caa925`.

Three independent copies of the extracted unit share ideal rails and the grounded `vsubs`
reference. Each copy has its own 1 V AC source and pin-current measurement. The raw control
reproduces the three archived pin readings to the last reported digit. Adding the two PDK
models increases the nominal pin reading by 43.37, 49.19 and 60.94 fF. In the third copy
only the landing share of the PAD shunt changes. The new shunt is
77.798 − 64.077 + 24.274 = **37.996 fF**. The receiver devices, remaining routing shunts and
coupling capacitors stay in circuit. The terminal currents are measured once with ngspice 47
through klt 0.10.0. The simulator completed all three AC steps with zero diagnostics. klt
returned 3 because all nine readings exceed 100 fF. [Probe preparation](../../t24/prepare_pin.py)

## PVT estimate

Each CSV row joins the raw RX reading to the isolated 500 MHz PDK diode measurement by
**the same process, supply, temperature and pad bias**. The estimate is
`raw RX + 2 × isolated diode + (field stack − deck stack)`. The isolated-device campaign
used `dio_tt` throughout. In v0.3.0, `dio_ss`, `dio_tt` and `dio_ff` all include the same
`sg13g2_esd.lib` and the `diodevdd_2kv` card uses none of the corner-specific Schottky
parameters. Its variation here comes from temperature and bias.
At full bias the two diodes add an estimated 56.44–68.05 fF across PVT, against the
−39.80 fF stack correction. [Isolated-device fleet report](../../../../sim/dc-static/records/20261110T084631Z/esd-diode-report.json)

This composition approximates the secondary's AC voltage by the PAD voltage. At TT the
composition exceeds the circuit simulation, which includes `X$50`, by 0.034, 0.146 and
0.075 fF. These three differences quantify the approximation at TT only. The CSV contains
estimates at 45 corners. A new 45-corner simulation of the composed circuit requires a
batch-submit host runtime. [Fleet submit route](https://github.com/2AMLogic/2am/issues/9353)

## Replay

From the repo root, fetch the PDK and build its OSDI models as described in
[the sim harness](../../../../sim/README.md). The commands below use a fresh scratch directory.

```bash
set -e
source sim/harness/env.sh
work=$(mktemp -d)
study=layout/pex/t24
record=layout/pex/records/20261229T091612Z
K=(uv run --no-project --with klayout-tools==0.10.0 --with klayout==0.30.14 klt)

OPENBLAS_NUM_THREADS=1 uv run --no-project --python 3.12 --with ngsolve==6.2.2608 \
    --with klayout==0.30.14 python -I "$study/solve_stack.py" > "$work/field.json"

mapfile -t args < <(python3 -I layout/pex/extraction_args.py options aib_io_rx)
rc=0
"${K[@]}" pex layout/aib_io_column.gds "${args[@]}" --extract-only --outdir "$work/extract" \
    -o "$work/rx.spice" --format json > "$work/extraction.json" || rc=$?
test "$rc" -eq 4   # extraction only

python3 -I "$study/prepare_pin.py" "$work/rx.spice" "$record/field.json" "$work/pin"
rc=0
"${K[@]}" sim "$work/pin/probe.json" --outdir "$work/tt" --portable-paths \
    --report-out "$work/tt.json" --format json > /dev/null || rc=$?
test "$rc" -eq 3   # all nine readings exceed the bound
jq '.corners[0].measurements[] | [.name,.value]' "$work/tt.json"

python3 -I "$study/estimate_pvt.py" "$record/field.json" > "$work/estimate.csv"
cmp "$record/pvt-estimate.csv" "$work/estimate.csv"
```

To simulate all 45 corners on a batch-submit host, use the generated
`"$work/pin/pvt.json"` with `klt sim --backend batch --wait-for-capacity 600 --max-units-per-job 45`.
The full request retains the original pin campaign's PVT bundles and 100 fF limit.
