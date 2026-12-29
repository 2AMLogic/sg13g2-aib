# DR-0043 — Data receiver pin load and the T-12 termination

**Status** — Awaiting an operator ruling on #687. DR-0031's 100 fF target is binding and
T-24 is unmet. This record supplies the evidence for the choice. The 200 fF fallback
requires a separate justification.

On the shipped `f9d84ab6…` stream the 45-corner data RX pin estimate is **128.4–156.4 fF**.
The binding case is FF, 1.08 V, 125 °C with PAD at VDDIO. At TT, 1.20 V, 27 °C the corrected
circuit measures 131.0, 137.4 and 149.0 fF with PAD at 0, half supply and full supply.
The test restores the two shipped PDK ESD models to the extracted unit and replaces the
deck's isolated five-plate contribution with a 3-D field solution. The maximum deficit is
56.4 fF. Removing the entire 24.3 fF landing from that estimate would still leave 132.1 fF.
A redesign targeting 100 fF therefore needs savings outside the landing.
[Pin-current simulation, field solve and PVT estimate](../../layout/pex/records/20261229T091612Z/README.md)

## Disposition for the operator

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

Record the selected disposition and supporting evidence on [issue #687](https://github.com/2AMLogic/sg13g2-aib/issues/687).
