# DR-0034: a conducting secondary clamp at PADI (`diodevdd_2kv` replaces the antenna diode `XDp2`)

**Status**: proposed; ratified by the merge of the pull request that carries it
(DR-0001, issue #196). The choice is the operator ruling of 2026-11-23 (`/fleet:decide`
round 20261121-r19, r19-q314, option `a`) recorded at the top of issue #196: *size `XDp2` to
conduct, then re-close T-24 and T-16 on the numbers*. This record states what was adopted,
and fixes every bound the re-checks are graded against before they run. The builder does not
ratify it.
**Numbering**: DR-0034. Checked at build time against `origin/main` @ `06541ba` and the open
pull requests: `0032` is held by #485 and `0033` by #188, as `0019` is by #168 and `0021` by
#201. Evidence written under this number keeps it if the record is renumbered (DR-0031's rule).
**Rows**: T-16, T-24, T-25. **Amends**: DR-0031's secondary stage only (its `XDp2`). No spec row
or limit changes. T-22 and T-23 are not touched: the cell stays in the 55 µm class as design
intent, and the layout that would measure it is not redrawn here (#435).

## Context

DR-0031 adopted `diodevdd_2kv` as the primary pad diode `XDp1` and ran the T-25 `SIM` leg on
the implemented data RX pad. Every pad-side bound passed; the receiver-isolation screen
failed. In `sim/esd-transient/records/20261203T175539Z/`, peak `V(PADI)` on the positive pulse
is **6.346 V powered / 5.146 V unpowered** against 3.5 V. The cause is one device:
`XDp2 PADI VDDIO dpantenna l=2u w=2u` is a 2 µm × 2 µm antenna diode, about 27 kΩ of series
resistance on its model card (DR-0031, review round 1). Nothing conducts at PADI on a positive
pulse, so PADI charges through `XResd` (about 165 Ω) to the pad value inside the 601 ps pulse.
The negative pulse passes because `XMn2`'s drain-body junction conducts (PADI −1.009 /
−1.010 V).

The operator's option `a` accepts the cost of a real secondary clamp and asks for the two
rows it loads to be re-closed by measurement: "Gives up T-24 capacitance a second time (a
2kv-class diode at PADI adds ~26-34 fF to the receiver pin ...) and re-opens the #251 T-16
sizing ... both re-closings are measured, not assumed."

**The two T-24 baselines are different pads, and this record re-checks the second one.**

| Number | What was measured | Where |
|---|---|---|
| 108.9 fF (DR-0018) and 110.89 fF | The **composite** pad: ESD, the tristated TX driver and the receiver on one node, before `tb_pin.cir` split them | `sim/dc-static/records/20261123T211634Z/tb_pin.cir`, `Xesd_p`, `Xtx_p` and `Xrx_p` on `pad_p` |
| 55.80 fF (DR-0031) | The **data RX pad alone**: ESD and the `aib_rx_data` input, as the layout assembles it (`layout/lvs/gen_reference.py`: RX = pad + ESD + receiver) | `sim/dc-static/records/20261203T200536Z/`, `cap_10.t24_cpin_ff` at ff/1.08 V/125 °C |

The implemented assembly puts the driver's output capacitance on the TX pad, not the RX pad,
so the ruling's "108.9 fF already at the fallback column" is not the loading this change
adds to. The re-check below starts from 55.80 fF.

## Decision

1. **`XDp2` becomes `diodevdd_2kv`**, anode PADI, cathode VDDIO:
   `XDp2 VDDIO PADI VSS diodevdd_2kv m=1`, in the committed `design/aib_pad_esd.sch` /
   `.spice`. **Source**: the PDK device list, `libs.tech/ngspice/models/sg13g2_esd.lib`
   (IHP-Open-PDK `v0.3.0`, the pin in `sim/pdk.json`): `.subckt diodevdd_2kv VDD PAD VSS`
   with `.param DEV_A=35 ... m=1`. It is the cell and the size `XDp1` already uses, the device
   DR-0008 sized, and the one DR-0018 measured: 22.8 / 26.3 / 34.0 fF at pad bias 0 /
   VDDIO/2 / VDDIO, 8.4-8.6 Ω forward dynamic resistance. Its substrate diode
   (`dsub_2kv`, VSS to VDDIO) is inside the subcircuit and does not load PADI.
   Nothing else in the cell changes: `XResd` stays `w=2u l=1u` (#251), `XMn2`, `XMn1` and
   `XMclamp` stay as committed. `design/aib_pad_esd_2kv.spice` (the DR-0018 evidence variant,
   `XResd l=2u`) and the generated `sim/esd-transient/pad_sensed.inc` take the same `XDp2` so
   each bench still matches the committed cell.
2. **Why the shipped size, fixed before the run.** The clamp has to hold PADI 3.5 V or
   below while the pad sits at its DR-0031 crest, through `XResd` = 164.6 Ω
   (`rppd` `w=2u l=1u`: two 35 Ω·µm contacts on 2 µm plus 0.5 square at 260 Ω/sq). On the
   `diodevdd_mod` card at `area = 35`: `rs = 289.6 / 35 = 8.27 Ω`, `is = 4.911e-19 × 35`,
   `isr = 5.422e-15 × 35`, `n = 1.04`. Solving `I = (V(PAD) − V(PADI)) / 164.6 Ω` against the
   recorded crests (6.384 V powered, 5.185 V unpowered) at 27 °C, with the junction knee
   taken once as the diffusion term alone and once as the recombination term alone, brackets
   the crest: **`V(PADI)` 2.34-2.70 V powered and 1.14-1.50 V unpowered**, carrying
   22-25 mA through `XResd`. The worst edge of the bracket leaves 0.80 V to the 3.5 V bound.
   Failing the bound would need about 130 Ω of clamp resistance at 17 mA; this device
   presents 8.3 Ω and a 0.9-1.3 V knee. A smaller `DEV_A` (about 0.75 fF per unit at VDDIO/2, DR-0018) would
   shed capacitance at the cost of that margin; it is not the PDK cell as DR-0008 sized it
   and is not chosen here (DR-0018, option b: "a different decision, not a compensation").
   If the T-24 re-check shows the target needs it, that is a further decision with these
   numbers beside it.
3. **Columns held. No limit changes.**
   - **T-25**: every bound is DR-0031 §5, unchanged and restated here so the run is graded
     against a text that predates it. Same bench (`sim/esd-transient/`), same pulse (0.5 A
     triangular current into PAD, 200 ps rise, 1 ps plateau, 400 ps fall, one event per
     polarity per supply state, VDDIO powered at 1.20 V and unpowered at 0 V), same nominal
     corner (mos_tt, 1.20 V, 27 °C; the row's grid column is `n/a`):
     **receiver isolation, peak `|V(PADI)|` ≤ 3.5 V either polarity** — the bound this
     change exists to meet; peak `|V(PAD)|` ≤ 7.0 V positive and ≤ 3.0 V negative;
     protected-branch peak `|I(PADI)|` ≤ 0.05 A either polarity on the copy that holds PADI
     at 0 V; recovery ratio `|V(PAD)|` 1 ns after the crest over its own peak ≤ 0.40 either
     polarity. The 3.5 V figure is an engineering screen, not a device limit (DR-0031,
     review round 2): the receiver gate oxide limit is tighter, and passing it shows the
     secondary stage absorbs the isolation, not that the receiver is safe.
   - **T-24**: held at the **100 fF target**, as DR-0031 decision 2 binds it for this cell.
     The 200 fF fallback is the row's fallback column and is **not activated** by this
     record. The re-check quantity is the data RX pad schematic estimate of
     `sim/dc-static/` (small-signal admittance at 500 MHz on the pad at 0, VDDIO/2 and
     VDDIO, ESD and `aib_rx_data` input, 45 corners), read against its 55.80 fF maximum.
   - **T-16**: held at the **0.03 UI target** (the eight data-to-clock edges inside
     470-530 ps); the 0.06 UI fallback (440-560 ps) is reported and **not activated**.
   - **T-22 / T-23**: unchanged in intent (55 µm class). The new diode's well footprint
     (`sub_A = 225 µm²`, the same as `XDp1`'s) is a cost of the #435 redraw, not a reading
     here.
4. **The T-25 run.** `run_esd_transient.sh` on the committed netlist, a new immutable
   record. Beyond DR-0031's measurements the stressed copy reports `XDp2`'s own current at
   each crest (a series ammeter, as the other four pad devices already have), because a
   conducting secondary clamp is the claim: the record must show the current in it. The
   `XResd` current on the stressed copy, 1.98 mA before this change, is report-only and is
   expected near 22-25 mA. The model check is unchanged: `mc_dio_fwd` and `mc_dio_fwd_novdd`
   sweep this very card at this very size, so they now cover both pad diodes.
5. **The T-24 re-check.** `run_dc_static.sh nominal` on the committed netlist (45 corners,
   the batch fleet). The record gives the new maximum against the 100 fF target and the
   increment over 55.80 fF. This is the schematic estimate, not the row's total: DR-0031's
   arithmetic adds about 22.3 fF for the pad landing's bottom plate alone before fringe,
   routing and package. This record states the measured increment and repeats that
   arithmetic; it does not claim the total.
6. **The T-16 re-check**, following the #251 sizing study's request and corner conventions
   on the committed channel bench (`sim/channel-eye/tb_ch_spread.cir`: the implemented TX,
   `aib_rx_data` on the data lanes, `aib_rx_inv` on the clock lanes, cells included from
   `design/`). T-16's eight edges are each graded 470-530 ps; **the row's margin is the
   smallest of `min(t − 470 ps, 530 ps − t)` over the eight edges and every unit**, and its
   binding unit is the one that gives it.
   - *Deck mode.* The new diode sits on the receiver side of `XResd`, so it can only act on
     the channel when the receiver is electrically attached. The physical-connection grid runs with
     `ch_device_load=1`, the physical receiver connection the T-15/T-16 mismatch benches
     use, which is also the #251 study's connection. The declared-load deck
     (`ch_device_load=0`: a linear 100 fF at the far pin, the receiver sensing a copy) is
     run on the screen, for comparison.
   - *Baseline.* The same screen runs on the pre-change cell (`design/aib_pad_esd.spice` @
     `06541ba`) so the change is measured against its alternative in the same deck, image
     and fleet rather than inferred. That record is written before the netlist changes,
     which is the only way it can pin the old cell in its closure. It is supporting
     evidence; it is cited nowhere as a row.
   - *Screen*: the #251 screen corners, `mos_ss` and `mos_fs`, 1.08 V, −40 and 125 °C, the
     declared +20 % channel corner (`kr = kc = 1.2`), in both deck modes: 8 units per
     netlist. It exists to size the change on all eight edges.
   - *Grid*: the #251 finalist's validation grid, PVT-FULL once at each of the four
     (kr, kc) pairs in {0.8, 1.2}²: 180 units, `ch_device_load=1`. It gives the margin in
     the physical receiver connection; it is not the closing record (see the amendment
     below).
   The row's single-instance `SIM` leg over the modeled channel is attributed to no
   committed record (see the amendment below): neither this grid nor the declared-load
   spread can carry it. It is CH only and it is not the `SIM-MC` leg.
7. **Fail branch.** If any of T-24, T-25 or T-16 fails the bound stated here, the records
   are committed as they ran and the measurements go back to the operator through
   `loom-daemon operator-decision apply`, with the ruled-against options beside them. No
   bound, limit or column in this record is edited after a run to fit a result.

## Result

All three records below are **simulated** and were produced after the Decision above was
committed: that commit is the first on the branch that carries this record and predates every
record this section cites (the commit list is in the pull request). No bound in the Decision
was edited afterwards. **No row fails its bound.**

### T-25 passes its receiver-isolation bound (`sim/esd-transient/records/20261205T073253Z/`)

The DR-0031 bench on the new cell, same pulse, same bounds, klt exit 0, 16 graded
measurements and none failing, zero simulator diagnostics.

| Measurement | Powered | Unpowered | Bound | Verdict |
|---|---:|---:|---:|---|
| PADI maximum, positive pulse | **+2.338 V** | **+1.138 V** | magnitude ≤ 3.5 V | **pass** |
| PADI minimum, negative pulse | −1.009 V | −1.009 V | magnitude ≤ 3.5 V | pass |
| PAD maximum, positive pulse | +6.191 V | +4.992 V | magnitude ≤ 7.0 V | pass |
| PAD minimum, negative pulse | −1.721 V | −1.722 V | magnitude ≤ 3.0 V | pass |
| Protected-branch peak, positive / negative | 36.885 / 10.417 mA | 29.978 / 10.414 mA | ≤ 50 mA | pass |
| PAD recovery ratio, positive / negative | 0.3059 / 0.1776 | 0.1390 / 0.1814 | ≤ 0.40 | pass |

PADI's positive peak was 6.346 V powered and 5.146 V unpowered; it is now 1.16 V and
2.36 V inside the screen. **The clamp conducts:** `XDp2` carries 23.401 mA powered and
23.403 mA unpowered at the crest, `XResd` 23.413 / 23.414 mA, and `XDp1` 476.4 mA instead
of 499.5 mA; the three PAD-terminal currents still sum to the applied 500 mA. That is why
the positive PAD peak fell by 0.19 V in both supply states. §2's bracket (22-25 mA, 2.34-2.70 V
powered, 1.14-1.50 V unpowered) held: the run sits at its diffusion-knee edge. The model
check did not move (6.39 V, 5.19 V, −1.73 V at 0.5 A).

### T-24's schematic estimate passes the 100 fF target (`sim/dc-static/records/20261205T073331Z/`)

45 corners on the batch fleet. All 135 T-24 measurements pass; T-06, T-07, T-08, T-11 and
T-28 are unchanged to the digit.

| Pad bias | Before (fF) | After (fF) | Increment | Margin to 100 fF |
|---|---:|---:|---:|---:|
| 0 | 41.91 | 62.23 | +20.3 | 37.77 |
| VDDIO/2 | 46.43 | 69.95 | +23.5 | 30.05 |
| VDDIO | 55.80 | **86.57** | +30.8 | **13.43** |

The maximum binds at ff / 1.08 V / 125 °C at full bias, as before. The increment is the
DR-0018 extraction of this device (22.8 / 26.3 / 34.0 fF) less the removed 2 µm antenna
diode (about 3.6 fF on its card): the measured cost of the ruling's "26-34 fF", net.

**This is not the row's total, and the total does not close on this arithmetic.** Repeating
DR-0031's first-order sum with the measured number: 86.57 fF + about 22.3 fF for the pad
landing's bottom plate alone is **about 108.9 fF** before fringe, routing and package, over
the 100 fF target and inside the 200 fF fallback. The total remains unmeasured (T-24's
standing gap: no pad model exists, no extraction, no clock-pin sweep) and no column is
moved here. The lever, if #435's extraction confirms it, is in §2: about 0.75 fF per unit of
`DEV_A` at VDDIO/2, against the 0.80 V of PADI margin.

### T-16 holds the 0.03 UI target (physical-connection grid `sim/channel-eye/records/20261205T075053Z-t16-xdp2-grid/`; closing record below)

The physical-connection grid (not the closing record, see the paragraph after the cost table): PVT-FULL at each of the four (kr, kc) pairs, 180 units, physical
receiver connection. klt exit 0, 180 of 180 corners, all 1440 T-16 measurements pass. The
eight edges span **493.422-505.870 ps**; the worst margin is **23.42 ps against the 30 ps
target** (53.42 ps against the 60 ps fallback edge), at `mos_ss` / 1.32 V / 27 °C,
kr = 0.8, kc = 1.2, `t16_df_cf_long`. Per pair:

| (kr, kc) | Worst margin | Binding unit and edge |
|---|---:|---|
| 0.8 / 0.8 | 24.13 ps | `mos_ff` / 1.08 V / −40 °C, `t16_df_cr_short` |
| 0.8 / 1.2 | **23.42 ps** | `mos_ss` / 1.32 V / 27 °C, `t16_df_cf_long` |
| 1.2 / 0.8 | 24.32 ps | `mos_ff` / 1.08 V / −40 °C, `t16_df_cr_short` |
| 1.2 / 1.2 | 23.74 ps | `mos_ss` / 1.32 V / 125 °C, `t16_df_cf_long` |

**The change itself, measured against its alternative.** The screen pair, the same deck,
fleet image and corner list with only `XDp2` different:

| Screen corner set | Worst margin, before | after | Cost of the new `XDp2` |
|---|---:|---:|---:|
| Declared load (`ch_device_load=0`) | 25.14 ps | 24.57 ps | 0.57 ps |
| Physical load (`ch_device_load=1`) | 25.41 ps | 24.27 ps | 1.14 ps |

Every falling-data edge arrives earlier and every rising-data edge later: by 0.12-0.58 ps
per edge with the declared load and 0.20-1.14 ps with the physical one. The mechanism is
the capacitance `XDp2` adds at PADI behind `XResd`, seen by two different receivers
(`aib_rx_data` on the data lanes, `aib_rx_inv` on the clock lanes). The grid was run on the
new cell only, so 23.42 ps is its own margin, not a difference; the cost is the screen's
1.14 ps. For context, the historical #251 finalist (antenna-diode pad, earlier receiver,
the #251 deck) recorded 19.92 ps.

The physical-load grid, `sim/channel-eye/records/20261205T075053Z-t16-xdp2-grid/`
(`ch_device_load=1`, `cfar=0`, 180/180 units, worst T-16 margin 23.42 ps), is **not** the
closing record: its far pin carries only the cell's own 62-87 fF (T-24), lighter than
T-12's ratified model, which carries `cfar=0.1p`. Its signoff citation is withdrawn and
T-16's item 5 `SIM` leg is a declared gap in the manifest.

The declared-load spread `sim/channel-eye/records/20261205T111232Z-ch-spread/`
(`ch_device_load=0`, `cfar=100f`, 180/180 corners, worst T-16 margin 23.0 ps) does **not**
replace it as the `SIM` leg. In that fixture `channel_link.inc` sets the far pin to a linear
100 fF and the receiver senses a copy of it (`Epin rxp gnd far gnd 1`), so the receiver and
its ESD admittance, `XDp2` included, load the line with nothing. Item 6 above states that the
diode acts only when the receiver is attached, so a record that removes the device cannot
bound the device's cost on T-16. The same applies to the other declared-load record,
`20261205T112338Z-ch/`. The leg needs a 180-unit grid in the form of `tb_ch_landing.cir` (the
cells attached, plus the landing, to the declared total); none is committed, and it is not
claimed here.

What the load caveat is worth at the binding corner is measured, not estimated:
`sim/channel-eye/records/20261208T052926Z-t16-landing/` (one corner, CH, simulated, cited as
no row) reads **22.978 ps at the 108.9 fF pin-plus-landing total**, 0.022 ps below the declared
fixture's 23.000 ps, and still passing. The declared-load records' T-17 -0.414 %, T-18 and T-26
values are not covered by that record and remain unquantified at this load. `spec/channel-model.md`
states the same record; its remark that the physical-load grid is "the record T-16 is cited from"
described the citation withdrawn above. The record's own README
(`.../20261208T052926Z-t16-landing/README.md`, lines 5 and 91) still says T-16's `SIM` leg is cited
from the grid; it is a frozen record file (`check_sim_append_only.py`), so that statement is
superseded here, not edited. The pin-plus-landing total itself (about 109 fF) remains
an estimate against T-24's 100 fF and T-12's 0.1 pF; no extraction exists.
The pooled T-16 mismatch statistics, their per-corner reading and the controls are in
DR-0031 "Promoted-pad requalification" and DR-0035 / DR-0037; item 6 remains unmet.

The 2026-12-05 #435 mismatch runs on this cell passed their pooled nominal gates, but both of their
controls missed the seeded degradation; DR-0035 replaced the control and #518 re-ran both rows
(DR-0037). Those records stay committed as evidence; the citation question is DR-0031's.

## What is not shown

- **No `MEAS`.** No ESD tester access exists; every number here is simulated and labelled
  so.
- **No CDM level.** A 0.5 A transient is not a CDM classification, and the "2kv" library
  name is not read as one (DR-0008). T-25's CDM ≥ 70 V half stays unmeasured.
- **Device survival is not judged.** The pad-side peaks are consistency checks against the
  conduction models, not a result against SG13G2 absolute-maximum limits, which the PDK
  documents in `v0.3.0` do not state (DR-0008).
- **Model limits.** `diodevdd_2kv` forward conduction is credited; the gate-grounded
  snapback path of `XMn1`/`XMclamp` is neither credited nor verified (DR-0031 §3). Ideal
  stiff rails: no bond-wire or package inductance, no floating-rail charge sharing. One
  corner, by the row's `n/a` grid.
- **Receiver safety is not a conclusion.** Passing the 3.5 V screen with a gate-oxide limit
  near 1.65 V says the clamp holds PADI near VDDIO plus a diode knee; what that knee is
  worth at the receiver gate under the real, sub-nanosecond tester waveform is not modelled.
- **No `LAYOUT` leg.** No current-path width check, no ESD rules in the DRC deck
  (`2AMLogic/klayout-tools#3854`). The layout still carries the antenna diodes; LVS and PEX
  are not re-run here (#435).
- **T-24 is the schematic estimate** on the data RX pad only: no pad landing, routing,
  package, or clock-pin sweep. T-12's 100 fF is the *total* far-end load.
- **T-16 scope.** The single-instance result covers CH only: no TC (test-configuration, loopback) value. The mismatch (`SIM-MC`) records
  and their control results are listed in DR-0031, "Promoted-pad requalification".
  #498 resolved the earlier T-01 boundary count on this cell. The corrected declared-load
  runs (`20261205T112338Z-ch/` and `20261205T111232Z-ch-spread/`) read 57.0 on both lanes
  throughout their nominal and spread grids.
