# design

## synth/: gate-level netlist of `aib_channel_dir` (T1 item 1, digital)

`klt synthesize` of `rtl/aib_channel_dir.v` onto `sg13g2_stdcell` at the slow corner
`slow_1p08V_125C` (exact shipped point: 1.08 V, 125 C). The top is the DR-0024 wrapper
(#246): two `tx_remap` ahead of `aib_datapath #(.N(22))` and two `rx_remap` behind it, so
the netlist contains the T-05 remap. One corner only: a corner changes cell sizing, and
timing is item 5, not this item. No timing, area or power claim is made from it.

| File | What |
|---|---|
| `synth/aib_channel_dir.synth.json` | the `klt synthesize` request (the five RTL sources) |
| `synth/aib_channel_dir.report.json` | the report it produced (verbatim) |
| `synth/aib_channel_dir.sta_clk.json`, `.sta_rx_clk.json` | the item 5 `klt sta` requests on this netlist, one per clock (netlist estimate) |
| `synth/aib_channel_dir.sta_clk_input.json`, `.sta_clk_input_neg.json` | the post-route input-path `klt sta` request and its negative control (DR-0024 point 3, #247; see `signoff/README.md`) |
| `synth/.klt/synthesize/<run_id>/` | the netlist `aib_channel_dir_synth.v`, Yosys script `synth_aib_channel_dir.ys`, ABC script `abc_stime_capture.script` and constraints `aib_channel_dir_abc.constr` |

**Revision.** The first synthesis with the T-05 remap used RTL from `e3bd0f8` for #247.
The current netlist uses the RTL from `4bd0166`, which renamed the digital loopback
select from `l1` to `dig_loop` for #181. `rtl/shift_redundancy.v` (last commit
`3ca54aa4913076cbca5de4c19fa19a0ac6419277`) is instantiated through `rtl/aib_channel_dir.v`.
The run holds 682 instances (176 flops: 22 wires x 4 x {TX, RX}) and no latch, combinational
loop or multi-driven net; abc's own pre-layout estimate puts `tx_remap` at 803 ps and
`rx_remap` at 831 ps, the two longest combinational blocks. The first remap synthesis
replaced the 262-instance `aib_datapath` netlist (N = 20, run `run-2080128096…`) in
all signoff citations.

**Regenerate and check** (needs the PDK and `yosys`; see `signoff/README.md`):

```bash
export PDK_ROOT=<path containing ihp-sg13g2>
uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" klt synthesize \
  design/synth/aib_channel_dir.synth.json --pdk ihp-sg13g2 --format json \
  > design/synth/aib_channel_dir.report.json
# Keep only aib_channel_dir_synth.v, synth_aib_channel_dir.ys, aib_channel_dir_abc.constr
# and abc_stime_capture.script in the new run directory. Remove older run directories.
python3 -I scripts/ci/check_design_sources.py --regenerate
```

Consistency of a committed report with a fresh run:
`klt synthesize <request> --pdk ihp-sg13g2 --check <report> --rerun` (exit 0 = match).
A re-run writes a new `.klt/synthesize/run-*` directory; delete it.

## Analog I/O-cell sources (T1 item 1, analog)

Analog design sources for the I/O-cell partition (T1 item 1, analog). Thin-oxide
SG13G2 devices only (T-06), unterminated outputs (T-07).

| Cell | Role | Spec rows it is built toward |
|---|---|---|
| `aib_tx_data` | tristate full-swing data driver, selectable weak pull-up / pull-down | T-06, T-07, T-08, T-28 |
| `aib_rx_data` | single-ended supply-referenced data receiver, no hysteresis (the #398 adoption; see below) | T-10, T-11 |
| `aib_tx_clk` | clk/clkb forwarded-clock driver: two `aib_tx_data` | T-04 |
| `aib_rx_clk` | clk/clkb forwarded-clock receiver: two `aib_rx_inv` | T-04 |
| `aib_rx_inv` | single-ended inverter receiver, no hysteresis — the committed receiver both clock legs keep | T-04 |
| `aib_pad_esd` | diode pair + rail clamp at the pad, series resistor, secondary diodes | T-24, T-25 |

Each cell is a `.sch` plus `.sym`; the `.spice` next to it is derived with
`klt netlist`, never raw `xschem`. `xschemrc` carries the PDK search path.

**What this directory claims: the sources exist and the netlists are fresh.** The output
stage and the primary ESD diode were sized in issue #130 against the dc-static PVT-FULL run
(`sim/dc-static/records/20261108T004350Z/`); every other size not named below is still a
first-cut placeholder. `w` is the total width over `ng` fingers; every finger is at or above
the 0.15 um minimum.

Sizing set in #130 (details and probe table in `sim/dc-static/README.md`):

- `aib_tx_data`: `XMp` 54u/54 and `XMn` 22u/22 each drive PAD through a series `rppd`
  (`XRsp`, `XRsn`, `w=10u l=0.5u`, about 18 ohm). The MOS Ron alone spreads 2.1-2.4x over
  PVT-FULL, wider than T-08's 2x window, so no width closes it; the poly leg compresses it.
- `aib_tx_data` (#142): the predriver NOR pull-up `XMnr1p`/`XMnr2p` is 8u/ng=4 (was 4u/ng=2).
  The fall edge charged the 22u `XMn` gate through two series PMOS and ran about 41 ps slower
  than the rise. With the balanced predriver, the earlier pad passed T-16 at 45/45 corners.
- `aib_pad_esd`: `XDp1` is the PDK pad diode `diodevdd_2kv` (`sg13g2_esd.lib`, shipped
  `DEV_A=35`; was the 4.5u x 4.5u `dpantenna`), adopted by DR-0031 (issue #196, operator
  ruling q210). `XDp2`, the secondary clamp at PADI, is the same PDK pad diode (was the
  2u x 2u `dpantenna`), adopted by DR-0034 (issue #196, operator ruling q314). The T-24 total
  pin-load target is 100 fF. The pre-layout data RX (ESD and receiver) measures
  64.57 / 72.60 / 87.54 fF worst case at 0 / half / full VDDIO, binding at full bias, FF,
  1.08 V, 125 °C (`sim/dc-static/records/20261228T013832Z/`, the DR-0042 receiver; 62.23 /
  69.95 / 86.57 fF before the pair, `20261205T073331Z/`): inside the 100 fF target across
  PVT-FULL as the schematic estimate, 20.3 / 23.5 / 30.8 fF of it the secondary clamp and
  2.34 / 2.65 / 0.97 fF the pair. On the
  same pad, the positive 0.5 A T-25 pulse takes PADI to 2.338 V powered and 1.138 V unpowered
  against 3.5 V, with 23.4 mA in `XDp2` (`sim/esd-transient/records/20261205T073253Z/`);
  it took 6.346 V and 5.146 V on the antenna diode. Across the four channel R/C pairs,
  T-16 has 23.42 ps of margin with the physical receiver connected (`ch_device_load=1`,
  no landing) and 23.00 ps with the declared 100 fF load (`ch_device_load=0`).
  [DR-0034](../spec/decisions/0034-secondary-diode-xdp2.md) links both grids. Item 5 cites the declared 100 fF spread.
  `XResd` is `w=2u l=1u` (#251). The `l=2u` in `design/aib_pad_esd_2kv.spice`
  predates it. Layout is stale against this cell (#523).
- `aib_pad_esd` (#251): `XResd` is `w=2u l=1u` (was `l=2u`). On the earlier antenna-diode pad, the channel-bench T-16 margin at the
  declared kr = kc = 1.2 corner was 1.331 ps; with this change the worst margin over PVT-FULL x the four
  (kr, kc) spread pairs is 19.92 ps. T-08 (min margin bound 42.86 ohm) and T-24 (worst 96.42 fF) are unchanged
  in the dc-static runs (before DR-0031's diode change). `XResd` is the receiver-isolation element; DR-0031's
  transient measures the isolation (`sim/esd-transient/`). `design/aib_pad_esd_2kv.spice` keeps `l=2u` as
  committed DR-0018 evidence. Evidence: `sim/channel-eye/records/20261118T220000Z-t16-sizing/README.md`. The committed
  layout draws `Resd` at this netlist size since the #387 regeneration (2 um wide, 1 um long;
  DRC `layout/records/20261120T202314Z`). The archived LVS connectivity match used the antenna-diode reference.
  All four per-cell comparisons mismatch with the DR-0031 references. LVS reports
  `device.geometry_not_compared` for `rppd`. The CI evidence job verifies the drawn
  resistor size by comparing the generator table against this netlist on every push
  (`python3 -I layout/gen_io_column.py --check`).

The December 8 T-16 timing screen used a historical total load of 108.9 fF,
based on the 86.57 fF data RX estimate and 22.3 fF for the earlier landing.
At that load the binding corner retained 22.98 ps of margin.
[T-16 landing screen](../sim/channel-eye/records/20261208T052926Z-t16-landing/README.md)

The December 25 T-24 schematic sweep peaks at 87.54 fF on the data RX pin and
83.96 fF on each clock RX pin. Adding 14.1 fF for the redrawn landing gives a
first-order data-pin estimate of about 101.6 fF before fringe, routing and package.
T-24 remains open pending extraction (#551). [DC sweep](../sim/dc-static/records/20261225T202230Z/rows.json)
and [DR-0031 landing estimate](../spec/decisions/0031-adopt-diodevdd-2kv-and-t25-transient.md).

DR-0017 states the original T-24/T-25 trade. The forwarded-clock alignment (DLL) is out of scope.

## Receive split (#398): the data lanes take the supply-referenced receiver

`aib_rx_data` is the **supply-referenced input stage** selected by the #386 sizing study
(study cell `rx__vref`, `sim/rx-threshold-study/records/20261121T084734Z-screen/cand_cells.inc`, device sizes adopted
verbatim): an NMOS input pair (the pad vs `vrn`, a matched `rppd` VDDIO/2 divider —
`Rdiv1`/`Rdiv2`, 0.5 um x 48 um each), a PMOS mirror load (`Mlp` diode-connected, `Mln`
4 um/0.25 um ng=4), a ~100 uA tail (`Mtail` 2 um/0.5 um, gate VDDIO), and a restore
inverter at half the committed width (`Mi2` 2 um/1 um, l=0.13 um, ng=1). Comparing the pad
against a divider that tracks the same supply turns the PVT N/P strength skew — the
mechanism that put 13 of 45 corners outside +-60 mV on the committed inverter cell — into a
near common-mode current change.

**Why the split.** The study measured the candidate in both clock legs
(`records/20261121T104210Z-clk/`, variant c): at the binding corner `mos_ss/1.080V/-40C`
the opposite-edge separations invert (`t02_cr_df` +624 ps relative to 500 ps), ~8x the
committed cell's worst, because the stage's output slew is asymmetric (d1 charges through
the mirror but discharges through the input pair). So `aib_rx_clk` keeps the committed
inverter in both legs — as its own cell `aib_rx_inv` now, with the sizes unchanged from the
cell as first committed (#35) — and `aib_rx_data` carries the adopted stage for the data
lanes (and the spares, which are data-lane spares). The study's variant-d measured exactly
this split; the landed re-run reproduces it (below).

**Recorded results on the #398 receiver split.** The channel, clock-path and RX skew
simulations below used the antenna-diode pad. The DR-0031 data RX peaked at 55.80 fF on T-24.
The [promoted-pad evidence review](../spec/decisions/0031-adopt-diodevdd-2kv-and-t25-transient.md#evidence-review-2026-12-12--promoted-pad-channel-clock-and-skew)
compares channel, clock and mismatch records on both later pads. On both pads, the T-15 and T-16
controls with 500 fF behind `XResd` missed the seed.

| Quantity | Result | Record |
|---|---|---|
| T-10 threshold, 45 corners x 120 draws, seed 4410 | `klt yield` **pass**, +-60 mV / 3 sigma; pooled mean +3.9 mV, sigma 7.5 mV, worst draw +32.4 mV; **0 of 5400 draws and 0 of 45 corners outside the limits**; sigma-to-spec 7.46 (lower bound 7.32); control (input-pair NMOS 4x narrower) detected, 0/900. On the DR-0042 cell with the balanced PMOS pair (#591); the 2026-11-23 record on the cell before the pair read mean +2.7 mV, sigma 9.6 mV, sigma-to-spec 5.96 | `sim/mc/records/20261228T002336Z-t10/` (superseded: `20261123T092848Z-t10/`) |
| T-11 hysteresis | <= 1.7 uV (binding `sf/mixed/125C`), pass 45/45 | `sim/dc-static/records/20261123T091724Z/` |
| T-24 pin capacitance | 76.3-92.4 fF over the three biases (binding 92.4 fF at VDDIO, `ss/mixed/125C`), pass 45/45 | same |
| T-15 / T-16 RX-input skew (mismatch) | pass, unchanged by the split (T-16 pooled mean -0.3 ps, sigma 3.4 ps, worst -15.1 ps vs -30) | `sim/mc/records/20261123T093311Z-t15/`, `...-t16/` |
| T-16 at the nominal channel | pass 45/45 (binding +9.5 ps-class margins, `mos_sf/mixed/-40C`), with T-01/T-09/T-18/T-26 | `sim/channel-eye/records/20261123T093440Z-ch/` |
| t02 clock-path separations | the split's cost: `t02_cr_df` 586.8-1089.8 ps, `t02_df_cf` -139.5..392.1 ps at the RX outputs | `sim/clock-path/records/20261123T091724Z/` |
| T-19 capture aperture, 45 corners x 20 draws, seed 4430 | `klt yield` **pass** on the DR-0042 cell, one-sided 150 ps / 7 sigma: pooled mean 24.4 ps, sigma 11.8 ps, worst draw 66.1 ps, **0 of 900 draws over the limit**, no window saturation; sigma-to-spec 10.63 (lower bound 10.14); control (1500 ps clock edge) detected, 26 of 900 over. **Failed on the cell before the pair** (151 of 900 over, 8 corner means 156-442 ps, window saturation at `ss/1.080V/-40C`; `sim/mc/records/20261123T094302Z-t19/`) | `sim/mc/records/20261228T041846Z-t19/` |

**Costs the ratification sees** (all simulated, labelled as such):

- **Standing divider + tail current.** Measured on the committed T-10 request itself
  (`rx_up.ivdd_a`, |i(VDDIO)| at the switching point, i.e. with the input at the threshold
  — at VDDIO/2 by construction of the bench): at tt / 1.2 V / 27 C the 120 draws span
  **64.1-94.3 uA, mean 80.4 uA** — midpoint DC power **1.2 V x 80.4 uA = 96.5 uW per
  receiver**. Over the 45-corner grid the 5400 draws span 34.0-179.1 uA (grand mean
  82.9 uA; mismatch live; the DR-0042 record, `sim/mc/records/20261228T002336Z-t10/`;
  the 2026-11-23 record on the cell before the pair read 81.3 uA and 97.6 uW). This is the architecture's standing
  midpoint cost, **2.12 mW** across the 20+2 data and spare lanes at tt / 1.2 V / 27 C
  (~2.1-2.2 mW); rail-idle power would need a rail-input measurement, which this record is
  not.
- **Energy per bit (T-26, SIMULATED).** The split raises the lane energy per bit
  `t26_energy_per_bit_simulated_j` from 0.354-0.634 pJ/bit (the same-day pre-split record
  `sim/channel-eye/records/20261123T001529Z-ch/`) to **0.387-0.741 pJ/bit** (+9.4 % to
  +22.3 % per corner over the same 45 corners); the RX lane's own energy
  rises from 0.845-2.24 pJ to 5.12-18.4 pJ per 127-bit integration (0.0403-0.145 pJ/bit),
  the divider + tail current dominating. Labelled SIMULATED; no measurement exists.
- **Mismatch coverage.** The committed T-10 Monte Carlo varies MOS mismatch only
  (`mos_*_mismatch` sections); the divider is a pair of corner-section `rppd` resistors
  with **no independent resistor-pair mismatch in this model set** — the same coverage as
  the pre-adoption record and the study. Documented here and in the record.

**Two-edge timing disposition (the DDR sampling decision).** A passing T-16 at the RX pins
does not establish margin at the receiver outputs, so the four signed t02 separations were
read per corner from the #398 antenna-diode clock-path record (all values at the RX **outputs**;
`t02_dr_cr` a, `t02_df_cf` b, `t02_cr_df` c, `t02_cf_dr` d; UI 1000 ps, nominal 500 each).
With one legal forwarded-clock phase phi per operating condition — both clock edges shifted
together, the alignment's one degree of freedom — the DDR margins are
min(a+phi, c-phi) on the rising-data eye and min(b+phi, d-phi) on the falling-data eye:

- A common phase exists at **all 45 corners**; the required phi* spans **+80.7..+327.4 ps**
  of added clock delay relative to nominal center alignment (the DLL/interface budget the
  spec's forwarded-clock alignment question carries; DR-0020/#195 compare it against the
  sibling SG13G2 DLL canary).
- The **falling-data eye binds at every corner** (the adopted stage's late falling edge:
  data fall-vs-rise output-delay mismatch up to +624.1 ps at `mos_ss/1.080V/-40C`).
- Limiting corner **`mos_ss/1.080V/-40C`**: phi* = +327.4 ps leaves **762.4 ps** of
  rising-eye margin and **187.9 ps** of falling-eye margin (the grid's worst; the best
  corner keeps 481.6 ps).
- **Decision: the output stage stays as adopted, and the T-19 cost is recorded, not
  hidden.** By the issue's stated test — one legal phase per operating condition against the
  existing budget, read from the four separations — the phase exists at all 45 corners and the
  binding 187.9 ps clears the 150 ps budget with 37.9 ps. The T-19 re-run on the adopted cell
  (`sim/mc/records/20261123T094302Z-t19/`) adds the measured aperture: **the T-19 row itself
  fails** (151 of 900 draws over 150 ps; 8 of 45 corners' means 156-442 ps, hold-dominated;
  at `ss/1.080V/-40C` the capture boundary leaves the bench's sweep window), because the same
  asymmetric output edge that shifts the t02 separations keeps the D pin moving through the
  half-width restore inverter. Cross-checking the two records corner by corner: at every corner
  where T-19's window contains the boundary, the measured rising-setup and falling-hold fit
  inside the separation margins (worst phase-window width 599 ps at `ss/1.080V/27C`), so the
  phase choice stands; the row's own 150 ps budget is what the cell misses. **#190 (rise/fall
  symmetry of this cell) carries the output-stage revision and the T-19 re-run that closes
  it**; the worst mixed-lane falling-data separation (t02_df_cf = -139.5 ps, the ordering
  inversion) is included in the four separations above.

#190's rise/fall symmetry question now applies to this data path: the disposition above is
the pre-#190 reading, and a #190 resize re-measures it. The spec's T-10 row, its +-80 mV
fallback, the manifest's row set and every limit are untouched by this adoption.

**2026-12-28, the DR-0042 cell.** The balanced PMOS pair DR-0042 added for the extracted T-01
failure (#591, PR #646) removes the slow `d1` fall this section attributes the T-19 failure to
(`t02_cr_df` 1200.6 -> 621.3 ps at its max, the `t02_df_cf` inversion gone), and the T-19 re-run
on that cell at the same bench, seeds and counts passes: 0 of 900 draws over 150 ps, sigma-to-spec
10.63 against 7, no window saturation (`sim/mc/records/20261228T041846Z-t19/`). T-19 was not a
DR-0042 target and its decision record does not claim it; the record is the measurement. The
slew sensitivity (#198) is still unmeasured, and the disposition above is unchanged.

## DR-0043 data RX pad candidate

`aib_rx_pad.sch` and its generated `.spice` implement the DR-0043 data-only option.
The unit connects PADI to the usual `aib_rx_data`. The other pad types in the versioned
column use `aib_pad_esd`. [Schematic and physical record](../layout/pex/records/20261230T023046Z/README.md#layout-and-circuit-identity) · [Corrected electrical evidence](../layout/pex/records/20261230T075017Z/README.md)

## Regenerate and check

From the repo root, with the pinned grader (`signoff/KLT_VERSION`):

```bash
K="uvx --from klayout-tools==$(cat signoff/KLT_VERSION) klt"
$K netlist --rcfile design/xschemrc design/aib_tx_data.sch -o design/aib_tx_data.spice          # write
$K netlist --rcfile design/xschemrc design/aib_tx_data.sch -o design/aib_tx_data.spice --check  # exit 0 = fresh
```

xschem writes absolute `** sch_path:` comments; strip the checkout prefix after
writing so the committed file is repo-relative (`--check` ignores those
comments). Re-attest with the recipe in `signoff/README.md`.
