# Channel model

The channel this block is designed for, as a model every channel simulation
includes. **It is declared, not measured.** No die-to-die assembly exists in any
test this repo can run (CLAUDE.md), so every claim tagged CH in
[`target-spec.md`](target-spec.md) rests on this file. If a parameter below is
wrong, those claims move with it.

AIB 1.2 gives no trace model: its electrical table has a *Trace* column of eye
width only (§4.1 Table 17), and the interposer is outside its scope. The model
is therefore this repo's own, chosen in [DR-0005](decisions/0005-channel-model.md).

## The model: `CH-3MM-RC`

Source: [`channel/channel_rc.cir`](channel/channel_rc.cir), subcircuit
`chan_rlc tx rx gnd`, ten uniform RLC pi-sections. A different tool must
reproduce the parameters below, not the netlist's topology.

| Parameter | Value (target model) | Fallback model `CH-1MM` | Stretch model `CH-5MM` | Provenance |
|---|---|---|---|---|
| Length | 3 mm | 1 mm | 5 mm | README "few mm"; AIB 1.2 does not fix a length |
| R per mm | 5.5 Ω/mm | 5.5 | 5.5 | **Anchored in the PDK**: TopMetal2 sheet resistance RSTM2 typ 11 mΩ/sq (min 7.5, max 14.5), PDK-proc §2.13, over a 2 µm wide line = 500 squares/mm |
| C per mm (to ground, includes neighbor coupling) | 0.20 pF/mm | 0.20 | 0.20 | **Declared.** An order-of-magnitude value for a few-µm wide line over a ground plane; not read from AIB 1.2 or any interposer vendor. The PDK gives only an *area* term for the on-die analogue: TopMetal2–TopMetal1 CATOPMET2 typ 13 aF/µm² (PDK-proc §2.17), i.e. about 26 fF/mm for a 2 µm line, before fringing and coupling. The declared 0.20 pF/mm is deliberately larger than that on-die area term |
| L per mm | 0.5 nH/mm | 0.5 | 0.5 | **Declared**, same status as C |
| Far-end load at the RX pin (everything the channel sees besides the line) | 0.1 pF | 0.1 | 0.1 | **Declared**: the T-24 target of 100 fF for the receiver input, pad and ESD together |
| Spread corners | R and C each ×0.8 and ×1.2 | same | same | **Declared**; R tracks the PDK RSTM2 min/max (−32 %/+32 %) in spirit only |
| Crosstalk | not modeled in this version | | | DR-0005; the C per mm is meant to include neighbor coupling to a quiet neighbor |

Everything marked *Declared* is an assumption this repo chose and labels as such.
A measured or vendor value supersedes it only through a new decision record.

## December 8 landing-load screen

The declared 0.1 pF is T-24's **target**. The receiver pin is **estimated** above it:
DR-0031's first-order sum is about 108.9 fF, the data RX pad's then 86.57 fF schematic maximum
([`sim/dc-static/records/20261205T073331Z/`](../sim/dc-static/records/20261205T073331Z/))
plus about 22.3 fF for the pad landing's bottom plate alone, before fringe, routing and
package ([DR-0034](decisions/0034-secondary-diode-xdp2.md)). The current schematic sweep
([`sim/dc-static/records/20261225T202230Z/`](../sim/dc-static/records/20261225T202230Z/)) reads
87.54 fF on the data pin and 83.96 fF on each clock pin. The redrawn landing adds about 14.1 fF
by the same first-order method, giving about 101.6 fF on data RX before fringe, routing and package.
The [pin campaign](../layout/pex/records/20261228T045443Z/record.json) exceeds 100 fF on data RX
with the ESD diodes omitted. The clock RX pins still need extraction.

What the estimate costs a channel claim is measured at the T-16 binding corner, `mos_ss` /
1.32 V / 27 °C at `kr` 0.8, `kc` 1.2, on the physical receiver deck with the landing as its
own capacitance at the far pin
([`sim/channel-eye/records/20261208T052926Z-t16-landing/`](../sim/channel-eye/records/20261208T052926Z-t16-landing/),
**simulated**, CH; all eight T-16 edges inside 470-530 ps at every landing):

| Far-pin load at the binding corner | T-16 binding edge | Margin against 30 ps |
|---|---|---:|
| Physical receiver connection (`ch_device_load=1`), no landing, 78.954 fF by the T-24 metric here ([grid](../sim/channel-eye/records/20261205T075053Z-t16-xdp2-grid/rows.json)) | 493.422 ps | 23.422 ps |
| The cells plus 22.3 fF of landing: 101.25 fF | 493.076 ps | 23.076 ps |
| The cells plus 29.946 fF: the T-24 total at 108.9 fF | 492.978 ps | **22.978 ps** |
| Declared 100 fF total (`ch_device_load=0`), RX senses a voltage copy ([spread](../sim/channel-eye/records/20261205T111232Z-ch-spread/rows.json)) | 493.000 ps | 23.000 ps |

**No number moves.** T-16 passes at the estimated load with 22.98 ps against its 30 ps
target, and neither T-12's 0.1 pF nor T-24's 100 fF changes. Two things the table does
establish, for whoever cites the row:

- Both spread fixtures pass T-16 on the DR-0034 pad. Adding the landing to the
  physical receiver costs 0.35–0.44 ps of margin at this corner. The [item 5 manifest](../signoff/block-manifest.json)
  cites the declared 100 fF spread for T-16.
- The declared 0.1 pF is **not strictly the conservative fixture**. It bounds the 22.3 fF
  landing, whose 23.076 ps lies between the two committed fixtures, and at the full 108.9 fF
  the margin is 0.022 ps below it, 0.07 % of the bound.

## Data RX load on the shipped stream

The corrected on-die data receiver measures 131.0–149.0 fF at nominal PVT over three pad
biases. The 45-corner **estimate** is 128.4–156.4 fF. T-12's 100 fF termination therefore
underloads the modeled receiver by an estimated 28.4–56.4 fF. The December 8 screen reached
108.9 fF. Timing and eye results with the declared termination apply to that 100 fF channel.
Evaluation with the corrected receiver requires connecting it directly with `cfar=0`, or
replacing the declared termination for a linear-load sensitivity study. T-24 remains unmet
and the disposition is pending on #687.
[Pin evidence](../layout/pex/records/20261229T091612Z/README.md) ·
[DR-0043](decisions/0043-data-rx-pin-load.md)

## Derived quantities (arithmetic from the table, for review)

| Quantity | Value at 3 mm | Formula |
|---|---|---|
| Total R, C, L | 16.5 Ω, 0.60 pF, 1.5 nH | length × per-mm value |
| Characteristic impedance Z0 | 50 Ω | √(L/C) |
| Flight time | 10 ps/mm, 30 ps total | √(LC) × length |
| Total load on the driver | 0.70 pF | line C + far-end load |
| Source-match target (T-08) | 40–80 Ω | 0.8 × Z0 to 1.6 × Z0 |

At a 100–300 ps edge the flight time (30 ps) is a small fraction of the edge, so
the channel behaves as an RC line with an inductance that matters mainly for
overshoot at the unterminated far end (T-09). That is why L is kept in the model
and not dropped.

A first check that the file parses and behaves: with a 60 Ω source, a 100 ps
edge and the `CH-3MM-RC` defaults, one `ngspice` run of the subcircuit gave a
50 %-point delay of about 8 ps across the line and no overshoot beyond the supply.
That run is a parse and sanity check, not recorded evidence, and sets no spec
value.

## What a result on this model does and does not claim

- A CH row measured on `CH-3MM-RC` holds for *that model*. It is not a statement
  about an interposer, a silicon bridge, or any real routing.
- The three models give a length sensitivity, and the ±20 % R and C corners a
  parameter sensitivity. A row that passes at 3 mm but fails at 5 mm is reported
  as such; the 5 mm stretch is not a requirement.
- Test-configuration results use [`test-configuration.md`](test-configuration.md)'s
  loads, not this model, and are labelled TC.


The DR-0043 candidate connects the extracted, bias-dependent receiver directly to each
data far end with `cfar=0`. Clocks retain the declared 100 fF fixture. No channel
result is claimed for the supply-coupled receiver: PVT and R/C coverage awaits a
fleet replay. The original PVT and R/C campaign used an isolated landing.
[Corrected channel replay](../layout/pex/records/20261230T075017Z/README.md#channel) · [Original campaign](../layout/pex/records/20261230T023046Z/README.md#1-gbs-ch-3mm-rc)
