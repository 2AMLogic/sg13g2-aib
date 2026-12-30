# DR-0043 — Data receiver pin load and the T-12 termination

**Status** — Option A was selected and implemented as a versioned candidate. The
supply-coupled model exceeds the 100 fF limit by **9.092 fF** at the binding corner.
T-24 remains open. Release requires a decision on the pin load and the physical
supply feed. [Corrected candidate evidence](../../layout/pex/records/20261230T122800Z/README.md)

**Evidence status.** The candidate's electrical numbers below come from local runs on a
shared dispatch host. They are supplementary and await a fleet replay; a submission on
2026-12-30 failed to launch.
[Errors and job ids](../../layout/pex/records/20261230T075017Z/README.md#evidence-status-local-runs-supplementary-only)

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
secondary behind a higher isolation resistance. The unit and 48-slot assembly
match their independently generated schematic references in strict foundry LVS.
The assembly meets the released 336-marker bond-spacing ceiling.
[Physical record](../../layout/pex/records/20261230T023046Z/README.md#layout-and-circuit-identity)

The landing field model includes all VDDIO metal from Metal1 to TopMetal1.
Sixty-one of the 135 PVT and bias readings exceed 100 fF: all 45 at full-supply
PAD bias and 16 at half supply. The maximum is **109.092 fF** at FF / 1.08 V /
125 °C and PAD = VDDIO, a **9.092 fF deficit**. TT / 1.20 V / 27 °C measures
95.565, 99.318 and 105.290 fF at PAD biases of zero, half supply and full supply.
These values are derived from the archived local pin report and confirmed by two
single-corner probes. [Pin evidence](../../layout/pex/records/20261230T122800Z/README.md)

The pulse and channel results below used the earlier field model, which held only
the TopMetal1 VDDIO return.

The corrected channel replay connects this receiver directly to each data far
end. Three of 11 selected channel cases returned complete measurements and
passed every graded limit. The other eight timed out. Full-PVT coverage for the
corrected load remains open. The 208 complete cases from the first two campaigns
used the isolated landing. [Corrected channel replay](../../layout/pex/records/20261230T075017Z/README.md#channel) · [Isolated-landing campaign](../../layout/pex/records/20261230T023046Z/README.md#1-gbs-ch-3mm-rc)

At the local M3 power ports, all 16 pulse checks pass. The negative PAD crest has the
smallest voltage margin, **17.640 mV**. Adding 35 mΩ per rail passes and 40 mΩ fails on
that crest. In the lumped sensitivity, feeding the local M3 ports through the DR-0038
rail resistance gives **7.051 V / 3.119 V** for two end feeds and **7.422 V / 3.492 V**
for one end feed. Both exceed the 7 V positive and 3 V negative bounds.

A separate sheet-network test feeds the two abutting rail faces of the stressed
unit through the drawn quiet data cells, with idealised clock slots. Even this feed
reaches **3.020 V** at D10 with both bank ends driven and **3.359 V** at D19 with
one end driven. At D19 the powered positive PAD also reaches 7.310 V.
The column supply feed is unspecified under DR-0038.
[Corrected pulse results](../../layout/pex/records/20261230T075017Z/README.md#protection) · [DR-0038 column feed assumptions](0038-t15-item6-coverage-disposition.md)

**Operator decision requested on #687.** Choose a further receiver redraw under
the existing 100 fF budget or issue a separate ruling on the 200 fF fallback and
the corresponding T-12 termination. A release also needs a supply-feed boundary
with allowable feed and return impedance at the most remote data RX. Qualify the
implemented current path and complete channel PVT/R/C coverage for the chosen
design. T-24 stays open. [Issue and decision history](https://github.com/2AMLogic/sg13g2-aib/issues/687)
