# DR-0043 — Data receiver pin load and the T-12 termination

**Status** — Option A was selected for implementation. The redesigned data RX meets 100 fF at
every specified bias and PVT point. The released column still fails T-24. Promotion requires
an operator decision on the physical supply feed.
[Candidate layout and measurements](../../layout/pex/records/20261230T023046Z/README.md)

## Decision history

The December 29 decision round `decide-20261229T1805Z` auto-selected option A under
`--yolo` (72%, question `y-sg13g2-aib-687`). The maintainer lifted the operator hold and
Champion approved the redesign within the existing limits. The decision log records
an automated selection. The 100 fF limit and the 100 fF T-12 total-load budget still bind.
The 200 fF fallback would require a separate ruling.
[Selection and maintainer action](https://github.com/2AMLogic/sg13g2-aib/issues/687#issuecomment-8197099728) · [Champion review](https://github.com/2AMLogic/sg13g2-aib/issues/687#issuecomment-8197585852)

## Released baseline

On the shipped `f9d84ab6…` stream the 45-corner data RX pin estimate is **128.4–156.4 fF**.
The binding case is FF, 1.08 V, 125 °C with PAD at VDDIO. At TT, 1.20 V, 27 °C the corrected
circuit measures 131.0, 137.4 and 149.0 fF with PAD at 0, half supply and full supply.
The test restores the two shipped PDK ESD models to the extracted unit and replaces the
deck's isolated five-plate contribution with a 3-D field solution. The maximum deficit is
56.4 fF. Removing the entire 24.3 fF landing from that estimate would still leave 132.1 fF.
A redesign targeting 100 fF therefore needs savings outside the landing.
[Pin-current simulation, field solve and PVT estimate](../../layout/pex/records/20261229T091612Z/README.md)

## Alternatives considered on December 29

1. **Retain the 100 fF target and redesign the cell.** The worst estimate allocates 68.1 fF
   to the two diodes and 24.3 fF to the landing, leaving 7.7 fF for the receiver and wiring.
   Changing the clamp size trades pin capacitance against the 0.5 A T-25 isolation margin.
   DR-0034 adopted the full PDK cell at both locations. A replacement needs a realizable
   layout, T-25 powered and unpowered checks, and new append-only PVT-FULL pin and link
   records on the redrawn stream. A change to the bond opening also affects #611.
   [DR-0034](0034-secondary-diode-xdp2.md)
2. **Evaluate the 200 fF fallback for this receiver.** The estimate leaves 43.6 fF to
   that threshold. T-12 assumes 100 fF for the **entire** far-end load. Its declared
   termination underloads this data pin by an estimated 28.4–56.4 fF. Qualifying the
   larger load requires channel timing and eye results over PVT and the declared R/C
   spread. On a directly connected corrected receiver, use `cfar=0`. A linear-load
   sensitivity study can instead replace the 100 fF termination while the receiver senses
   a voltage copy. Each clock pin needs its own load (#661). The operator would need to
   identify the accepted T-24 bound and the corresponding T-12 claim in the ruling.
   [T-12 channel model](../channel-model.md)

## Implemented option A and disposition

The new four-pin `aib_io_rx` retains the primary PDK diode and uses a rail-tied PMOS
secondary behind a higher isolation resistance. The edge shelves, local return buses and
M3 rail pickups are drawn. The unit and 48-slot assembly both match their independently
generated schematic references in strict foundry LVS. The worst data pin is **98.86394 fF**
at FF / 1.08 V / 125 °C and PAD = VDDIO, **1.13606 fF** inside the limit. Every one of
the 135 cases measures the assembled nonlinear pin at 500 MHz. [Pin evidence](../../layout/pex/records/20261230T023046Z/README.md#complete-pin-at-500-mhz)

**203/225 channel cases returned all 98 requested measurements** and 203/203 passed every graded limit. The initial run timed out at 22 cases. Coverage by process is TT 45/45, SS 45/45, FF 45/45, SF 45/45, FS 23/45. For the measured cases, T-16 spans **490.087–509.738 ps** against 470–530 ps. The lower margin is 20.087 ps at SS / 1.08 V / 125 °C / R×0.8, C×1.2 (`t16_df_cf_long`). The upper margin is 20.262 ps at SS / 1.08 V / 27 °C / R×1.2, C×1.2 (`t16_dr_cr_short`). The minimum 0.40 UI eye is **±535.431 mV** at SS / 1.08 V / 125 °C / R×1.2, C×1.2, 445.431 mV beyond the ±90 mV limit. The narrowest certified eye at ±90 mV is 0.85 UI at SS / 1.08 V / 125 °C / R×0.8, C×1.2. [Channel record and remaining corners](../../layout/pex/records/20261230T023046Z/README.md#1-gbs-ch-3mm-rc)

The five FS / 1.20 V / 125 °C cases completed on retry. Across both records **208/208 fully measured cases pass every graded limit**. The other 17 cases remain ungraded. T-16 spans 490.087–509.738 ps against 470–530 ps. The worst 0.40 UI eye is ±535.431 mV and the minimum width at ±90 mV is 0.85 UI. [Five recovered channel cases](../../layout/pex/records/20261230T042035Z/README.md)

At the local M3 power ports, all 16 pulse checks pass. The negative PAD crest has the
smallest voltage margin, **17.597 mV**. Adding 35 mΩ per rail passes and 40 mΩ fails on
that crest. In the lumped sensitivity, feeding the local M3 ports through the DR-0038
rail resistance gives **7.052 V / 3.120 V** for two end feeds and **7.423 V / 3.492 V**
for one end feed. Both exceed the 7 V positive and 3 V negative bounds.

A separate sheet-network test feeds the two abutting rail faces of the stressed
unit through the drawn quiet data cells, with idealised clock slots. Even this feed
reaches **3.020 V** at D10 with both bank ends driven and **3.359 V** at D19 with
one end driven. The column supply feed is unspecified under DR-0038.
[Distributed feed test](../../layout/pex/records/20261230T023046Z/README.md#distributed-feed-at-the-actual-abutting-rail-faces) · [DR-0038 column feed assumptions](0038-t15-item6-coverage-disposition.md)

The final assembly meets the released 336-marker bond-spacing ceiling. The local pulse
test and both end-feed tests use the final cell's geometry-derived electrical network.
[Physical checks and currents](../../layout/pex/records/20261230T023046Z/README.md#layout-and-circuit-identity)

**Operator decision requested on #687.** Choose the power-delivery boundary for a
released column, including the allowable feed and return impedance at the most remote
data RX. A distributed low-resistance feed or a
further pad/current-path redraw must be checked on its implemented geometry with the
existing limits. The reviewed design is available as a versioned column. T-24 stays
open in signoff pending a qualified release. [Issue and decision history](https://github.com/2AMLogic/sg13g2-aib/issues/687)
