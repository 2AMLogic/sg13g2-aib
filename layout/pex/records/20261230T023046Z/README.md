# DR-0043 data RX redraw

This record uses an isolated landing. See the [supply-coupled correction](../20261230T075017Z/README.md) for the supply-coupled channel replay, and the [all-VDDIO-metal correction](../20261230T122800Z/README.md) for the current pin load and disposition.

**Superseded for pin load.** The pin figures here, including the 1.13606 fF margin, use the isolated landing and the earlier landing partition. The correction record changes the partition to remove substrate area only under other nets. The numbers and replay below describe commit `0b33b9b95bbe9278be5962c61ab6fdb5267ebf93`; run the replay and its `sha256sum -c` there.

The 500 MHz pin measurement passes all 135 PVT/bias readings. The worst is **98.86394 fF**, leaving **1.13606 fF** at FF, 1.08 V, 125 °C and PAD = VDDIO. The local rail-port test passes all 16 DR-0031/0034 pulse bounds. Feeding the same circuit through the existing column rails exceeds the PAD bounds. The candidate is available for integration and review. The shipped column still has an open T-24. [Disposition](../../../../spec/decisions/0043-data-rx-pin-load.md)

## Layout and circuit identity

| Stream | SHA-256 | Foundry-runset LVS |
| --- | --- | --- |
| [Four-pin unit](rx.gds) | `44cd431335d6fc330261aafa06b56ed75ea3f3214d970ce70b9fd611a7f2a4e7` | 16 devices, 9 nets, 4 pins match |
| [48-slot column](../../../aib_io_column_dr0043.gds) | `333025aac767b4dcf6ca3e0890fc6fbd66d1fddaf39133ecd485bca720ab8f9a` | 877 devices, 431 nets, 77 pins match |

The 55 × 100 µm cell keeps the DR-0042 receiver, a full PDK primary diode, the rail clamp, the 30 × 30 µm bond opening and the three upper landing plates. Narrow north and south M3/M4 shelves carry the primary and grounded-gate NMOS (Mn1) currents. Mn1 has eight 2.34 µm fingers. A 1 × 3 µm isolation resistor feeds PADI. The released secondary PDK diode and grounded-gate Mn2 are replaced by two 0.5 µm PMOS fingers. Their drain-to-well junction at PADI provides the secondary clamp with gate, source and body at VDDIO. The input-pair placement reverses to shorten its route. In the assembled column all 22 data/spare RX instances use this design. The two forwarded-clock receivers use the released pad. The integrated data unit has zero geometric XOR against the archived unit, and the TX, clock TX and clock RX cells have zero geometric XOR against the release. [Layout generator](../../../gen_data_rx.py) · [xschem source](../../../../design/aib_rx_pad.sch)

The plain-element references come from the independently netlisted protection and receiver schematics. The IHP runset matched both hierarchies with strict top-port mode and zero mismatches. A negative control tying one extracted-reference Mp2 gate to VSS produced four LVS mismatch findings. [Unit LVS](lvs-report.json) · [Column LVS](column/lvs-report.json)

The unit has zero markers in the main DRC tables and two recommended `Pad.d1R` active-to-bond spacing markers in the maximum deck. The assembled column has zero in the sealed pad tables and zero in the four mandatory maximum-deck regression rules. Its **336** `Pad.d1R` markers meet the existing column ceiling. The first assembly had 358. A single-row auxiliary substrate tap beside Mn1 clears the additional marker in each data/spare cell. The dedicated high-current pickup retains all 208 contacts. Fresh extraction of the final unit produces the same raw SPICE bytes (SHA-256 `7c7e7066ef69737a15e548f8fecc7536ec4f14206492d3dc5fb57dc8571f2feb`), field-corrected shunt, access resistances and simulation include files as the ones used in the channel run. [Unit DRC](drc.json) · [Column maximum deck](column/max-drc.json) · [Column pad regression](column/pad-drc.json)

## Complete pin at 500 MHz

| PAD bias | Min over PVT (fF) | TT, 1.20 V, 27 °C (fF) | Max over PVT (fF) |
| --- | ---: | ---: | ---: |
| 0 | 83.95392 | 85.33655 | 86.79338 |
| VDDIO/2 | 87.63947 | 89.08966 | 90.86214 |
| VDDIO | 92.51683 | 95.06160 | 98.86394 |

Each bias is a separate AC solve on the complete nonlinear circuit. A 1 V small-signal source at PAD measures the quadrature input current divided by angular frequency. The bench ties global `vsubs` to VSS. MOS/diffusion geometry, device capacitances, route shunts and coupling capacitors come from the extraction. The curated deck omits the recognized-by-LVS primary PDK diode. Its three-terminal model is inserted once at its drawn terminals. The secondary PMOS is already in the extraction. [Bench](pin.cir) · [Request](pin.json) · [45-corner report](pin-report.json.gz)

The raw PAD-to-substrate shunt is 52.090137 fF. Removing the complete isolated plate sum (38.548188 fF) would also remove part of the wiring or coupled area. The GDS partition keeps overlaps with other shapes on the same and adjacent layers and uses the change in union perimeter. It replaces **37.254984 fF** of that shunt with the filled-gap 3-D field result **18.536023 fF**, leaving **33.371175 fF** on CPAD. All other shunts and all explicit coupling remain. The fine open-gap result is 18.430360 fF and the coarse filled-gap result is 18.667946 fF. These are estimates with the pinned stack and grounded-substrate boundary. The 1.136 fF margin is a model result. [Field geometry and convergence](field.json) · [Raw extraction](raw.spice) · [Composed RX](rx.spice)

The full released RX DC-static bench independently repeats the same 135 pin capacitances. All 45 corners also pass its pin-leakage and hysteresis checks. Peak absolute leakage is **0.159766 µA** and peak hysteresis is **0.00216 mV**. [DC-static replay deck](dc/dc.cir) · [Full DC-static report](dc/dc-report.json.gz)

## Current paths and transient protection

The sheet solve reads all seven drawn metal layers, six via levels, the 30 × 30 µm bond opening, the primary diode's native M2 electrodes and the named 0.2 µm M3 supply ports. It takes sheet and cut resistances from the PDK typical ITF. It counts 28 drain, 35 source and 208 dedicated substrate pickup contacts on the Mn1 path. It gives no parallel-return credit to the two contacts of the small auxiliary tap. Reduction of the connected metal network preserves the terminal currents. The computed network replaces the extracted Mn1 terminal legs. The primary uses its native diode model up to the M2 electrode. Its VDDIO path contributes 0.6303 Ω. The MOS bulk uses the contacted substrate node. The model does not resolve silicon spreading between that node and the intrinsic junction, package inductance, heating, current crowding inside the PDK devices or oxide damage. [Drawn access network](access.json) · [Composition](../../t24/compose_rx.py)

The 0.5 A test uses both specified polarities and supply states. One full extracted copy lets PADI float. A second identically stressed copy meters the current into a protected-side short. Ideal series ammeters record the primary, Mn1, isolation resistor and secondary branches. At the powered positive crest the primary carries 493.19 mA and the secondary 5.50 mA. At the negative crest Mn1 carries 498.81 mA. The separate DC sweeps reach +0.5 A through the primary at 6.39 V powered and 5.19 V unpowered, and −0.5 A through the extracted Mn1 at −1.92 V. [Pulse deck](pulse.cir) · [Measured branches and all limits](pulse-report.json.gz)

| Local M3 supply | Peak +PAD (≤7 V) | Peak −PAD magnitude (≤3 V) | Peak +PADI / −PADI magnitude (≤3.5 V) | Protected current + / − (≤50 mA) | Late/peak + / − (≤0.40) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1.20 V | 6.914883 V | 2.982403 V | 2.248007 / 2.920218 V | 8.107 / 3.496 mA | 0.2560 / 0.1078 |
| 0 V | 5.716157 V | 2.982354 V | 1.048052 / 2.919798 V | 6.714 / 3.496 mA | 0.0997 / 0.1086 |

### Column feed sensitivity

The released rail plan puts 20 µm of TM1 in parallel with 1.6 µm of M3 at 0.04856 Ω per 55 µm pitch. The site of the external rail feed is unspecified. This first, lumped sensitivity test inserts the tabulated resistance into **each** rail of each DUT copy. It uses a quiet column and zero package impedance. The 21-pitch case represents the far data lane with a single end feed. The 10- and 13-pitch paths in parallel represent the worst interior position with both ends driven. The duplicate meter is shorted to its own local return. [Rail model](../../column_rail_probe.py) · [Independent feed cases](column-feed/pulse-report.json.gz)

| Additional resistance per rail | Powered +PAD | Powered −PAD magnitude | Pulse bounds |
| --- | ---: | ---: | --- |
| 0.025 Ω | 6.927344 V | 2.994897 V | pass |
| 0.035 Ω | 6.932328 V | 2.999894 V | pass |
| 0.040 Ω | 6.934820 V | 3.002393 V | fail, negative PAD |
| 1 pitch, 0.04856 Ω | 6.939087 V | 3.006671 V | fail, negative PAD |
| Both ends, 0.27448 Ω | 7.051657 V | 3.119554 V | fail |
| One end, 1.01979 Ω | 7.422581 V | 3.491771 V | fail |

Both remote-feed cases also exceed the unpowered negative PAD bound. They pass the protected-node, protected-current and relief checks. The observed 35–40 mΩ transition applies to the named pulse and model. A released implementation needs a defined supply feed and a new check of that physical path.

### Distributed feed at the actual abutting rail faces

A second test lets the pulse arrive along M3 and TM1 on both sides of the stressed layout. It retains the local M3 nodes for the receiver and directly solves both rail faces, the primary electrodes, Mn1 and its pickups in the same GDS sheet network. Quiet data slots use those same rail conductances, scaled in series between ideal equipotential faces. The two clock slots have **zero** through-resistance in this optimistic sensitivity. Neighbour switching and package R/L are excluded. It also tests the limit of stiff supplies at the faces themselves. [Rail-face conductances](rail-edges/access.json) · [Equivalent quiet slots and probe wiring](rail-edges/pulse.cir) · [Complete report](rail-edges/pulse-report.json.gz)

| Supply connection | Powered +PAD | Powered −PAD magnitude | Unpowered −PAD magnitude | Result |
| --- | ---: | ---: | ---: | --- |
| Stiff at both faces of the RX | 6.830069 V | 2.893939 V | 2.893894 V | 16 bounds pass |
| Both ends of the bank, interior D10 | 6.960713 V | **3.019773 V** | **3.019740 V** | negative PAD exceeds 3 V by 19.8 mV |
| One bank end, mirrored far D19 | **7.309914 V** | **3.359337 V** | **3.359379 V** | positive PAD exceeds 7 V by 310 mV, negative PAD exceeds 3 V by 359 mV |

D10 sees ten quiet data cells on one side and eleven on the other after idealizing the clock pair. The far D19 sees 19 complete data cells toward its fed face. A billion equivalent slots approximates the open end, and one millionth of a pitch approximates the stiff face. Protected-node, protected-current and relief limits pass in all three cases. The feed-sensitive negative miss persists when current enters through the actual straps and bypasses the named M3 port.

## 1 Gb/s CH-3MM-RC

The PRBS-7 comparison covers 127 steady-state bits per complementary data lane. Both data channels connect the far node directly to the extracted four-pin RX with `cfar=0`. Each clock channel retains the T-12 100 fF termination and senses the far node through a unity voltage follower into the extracted clock receiver. Device models and field-corrected landings are restored to the TX and clock extractions. The three raw extracted netlist hashes, restored diode counts and composed include hash are pinned in [the link cell record](link-cells.json). Each data load enters the transmission line once. The clock-pin load has its own qualification under #661. The request crosses 45 PVT points with nominal R/C and the four independent combinations of 0.8× and 1.2× line R and C. [Channel deck](link.cir) · [Request and original grading expressions](link.json)

**203/225 channel cases returned all 98 requested measurements** and 203/203 passed every graded limit. The other 22 cases are ungraded. Coverage by process is TT 45/45, SS 45/45, FF 45/45, SF 45/45, FS 23/45.

For the measured cases, T-16 spans **490.087–509.738 ps** against 470–530 ps. The lower margin is 20.087 ps at SS / 1.08 V / 125 °C / R×0.8, C×1.2 (`t16_df_cf_long`). The upper margin is 20.262 ps at SS / 1.08 V / 27 °C / R×1.2, C×1.2 (`t16_dr_cr_short`). The minimum 0.40 UI eye is **±535.431 mV** at SS / 1.08 V / 125 °C / R×1.2, C×1.2, 445.431 mV beyond the ±90 mV limit. The narrowest certified eye at ±90 mV is 0.85 UI at SS / 1.08 V / 125 °C / R×0.8, C×1.2.

The 1,160 s per-corner wall-clock limit expired on contended local workers. The incomplete corners require a replay before a full-PVT timing or eye margin can be claimed. [Complete simulator output](link-report.json.gz) · [Coverage, margins, and individual retries](link-coverage.json)

## Replay

Run from the repository root with the pinned IHP-Open-PDK v0.3.0 and PSP103 OSDI modules installed. The electrical runs used ngspice 47 and klt 0.10.0 on the local parallel backend of a shared dispatch host, so these reports are supplementary evidence and not the record of a PVT claim. The builder reported the AWS Batch submit interface unavailable and kept no error or job id. The replay below uses the fleet; a [later fleet attempt](../20261230T075017Z/README.md#evidence-status-local-runs-supplementary-only) records its errors. LVS used klt 0.10.9, the native KLayout 0.30.12 application and Python KLayout 0.30.14. [PDK and model installation](../../../../sim/README.md)

```bash
set -e
source sim/harness/env.sh
r=layout/pex/records/20261230T023046Z
study=layout/pex/t24
sha256sum -c "$r/SHA256SUMS"
work=$(mktemp -d)
K=(uv run --no-project --with klayout-tools==0.10.0 --with klayout==0.30.14 klt)
L=(uv run --no-project --with klayout-tools==0.10.9 --with klayout==0.30.14 klt)
G=(uv run --no-project --with klayout==0.30.14 python -I)

"${K[@]}" netlist --rcfile design/xschemrc design/aib_rx_pad.sch -o design/aib_rx_pad.spice --check
"${G[@]}" layout/gen_data_rx.py "$work/rx.gds"
cmp "$work/rx.gds" "$r/rx.gds"
"${G[@]}" layout/gen_io_column.py --data-rx dr0043 -o "$work/column.gds"
cmp "$work/column.gds" layout/aib_io_column_dr0043.gds
"${G[@]}" layout/check_io_column.py --data-rx dr0043 "$work/column.gds"
"${G[@]}" layout/check_pad_drc.py "$work/column.gds" > "$work/pad-drc.json"
python3 -I layout/check_max_drc.py "$work/column.gds" -o "$work/max-drc.json"
drc="$PDK_ROOT/ihp-sg13g2/libs.tech/klayout/tech/drc"
for rule in ihp-sg13g2.drc rule_decks/sg13g2_maximal.drc; do
    klayout -b -r "$drc/$rule" -rd "input=$work/rx.gds" -rd "report=$work/${rule##*/}.lyrdb" \
        -rd topcell=aib_io_rx -rd run_mode=flat
done

python3 -I "$study/rx_reference.py" > "$work/rx.ref.spice"
python3 -I "$study/rx_reference.py" --column > "$work/column.ref.spice"
cmp "$work/rx.ref.spice" "$r/rx.ref.spice"
cmp "$work/column.ref.spice" "$r/column/column.ref.spice"
"${L[@]}" lvs "$r/lvs.json" --format json > "$work/lvs.json"
"${L[@]}" lvs "$r/column/lvs.json" --format json > "$work/column-lvs.json"

mapfile -t options < <(python3 -I layout/pex/extraction_args.py options aib_io_rx)
rc=0
"${K[@]}" pex "$r/rx.gds" "${options[@]}" --critical-net-all --extract-only \
    --outdir "$work/extract" -o "$work/raw.spice" --format json > "$work/extraction.json" || rc=$?
test "$rc" -eq 4  # extract-only supplies a netlist and grades no simulation row
cmp "$r/raw.spice" "$work/raw.spice"

export OPENBLAS_NUM_THREADS=1
uv run --no-project --python 3.12 --with ngsolve==6.2.2608 --with klayout==0.30.14 \
    python -I "$study/rx_landing.py" "$r/rx.gds" --isolated > "$work/field.json"
uv run --no-project --with scipy==1.18.1 --with klayout==0.30.14 python -I "$study/rx_access.py" \
    "$r/rx.gds" --feed metal3 > "$work/access.json"
cmp "$work/access.json" "$r/access.json"
python3 -I "$study/compose_rx.py" "$r" "$work/access.json" --field "$work/field.json" \
    --check "$r/rx.spice" > "$work/rx.spice"
python3 -I "$study/compose_rx.py" "$r" "$work/access.json" --field "$work/field.json" --pulse \
    --check "$r/rx_pulse.spice" > "$work/rx_pulse.spice"

uv run --no-project --with scipy==1.18.1 --with klayout==0.30.14 python -I "$study/rx_access.py" \
    "$r/rx.gds" --feed edges > "$work/edges.json"
cmp "$work/edges.json" "$r/rail-edges/access.json"
python3 -I "$study/compose_rx.py" "$r" "$work/edges.json" --field "$work/field.json" --pulse \
    --check "$r/rail-edges/rx_pulse.spice" > "$work/edge-pulse.spice"

for cell in aib_io_rx_clk aib_io_tx aib_io_tx_clk; do
    mkdir -p "$work/$cell"
    mapfile -t options < <(python3 -I layout/pex/extraction_args.py options "$cell")
    rc=0
    "${K[@]}" pex layout/aib_io_column.gds "${options[@]}" --extract-only \
        --outdir "$work/$cell/extract" -o "$work/$cell/raw.spice" --format json \
        > "$work/$cell/extraction.json" || rc=$?
    test "$rc" -eq 4
done
python3 -I "$study/compose_link_cells.py" "$work" layout/pex/records/20261229T091612Z/field.json \
    > "$work/drivers.spice"
cmp "$work/drivers.spice" "$r/drivers.spice"
```

The composition checks above compare the fresh field-derived capacitor against the record within 0.05 fF. Each request resolves its bench and device includes relative to its record. Use local storage for simulator scratch. A transient that completes with a measured limit violation returns klt exit 3. The completeness checker verifies every requested measurement.

```bash
for spec in pin:45:45 dc/dc:45:45 pulse:1:1 column-feed/pulse:6:3 rail-edges/pulse:3:3 link:225:1; do
    IFS=: read -r name count units <<< "$spec"
    extra=()
    if [ "$name" = link ]; then extra=(--timeout-s 2400); fi
    out="$work/${name//\//-}-report.json.gz"
    rc=0
    "${K[@]}" sim "$r/$name.json" --backend batch --wait-for-capacity 600 --max-units-per-job "$units" "${extra[@]}" \
        -o "$work/${name//\//-}" \
        --portable-paths --report-out "$out" --format json > "$work/stdout.json" || rc=$?
    test "$rc" -eq 0 || test "$rc" -eq 3
    python3 -I sim/harness/check_report_complete.py "$out" --request "$r/$name.json" --corners "$count"
done
python3 -I sim/harness/row_summary.py "$work/link-report.json.gz" --request "$r/link.json" --label ch
```
