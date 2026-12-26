# DR-0021: Reference T-19's capture aperture to the RX pins

**Status**: **proposed**. Ratification requires a human merge under
[DR-0001](0001-spec-structure-and-ratification.md).
**Rows**: T-19 and T-20. This decision amends [DR-0006](0006-timing-budget.md)
by naming the reference node for the 0.150 UI capture aperture. With one
sampling phase, the T-16 limits permit a two-boundary skew cost of 0.060 UI.
With the other terms at their allocations, that leaves **0.0775 UI**, 22.5 ps short of
T-20 at 1 Gb/s. The original 0.1075 UI allocation assumes a 0.030 UI cost.

## Context

T-18 measures the valid eye at the RX data pin, and T-16 grades data-to-clock
skew at the RX pins. DR-0006 budgeted T-19 between that eye and the sampling
flop, but left its reference node implicit. Issue #177 arose when the original
clock-path simulation found 397.4 ps and 602.6 ps between opposite-direction
edges at the RX **outputs** at `mos_sf`/1.08 V/−40 °C. The 102.6 ps displacement
from 500 ps (0.103 UI) includes the transmitter, pads, channel and receiver.

Two receiver designs enter the evidence. The November 12–13 records used
two-inverter cells for both data and clock. In #398 the data path adopted a
supply-referenced receiver. The two clock legs kept the inverter as
`aib_rx_inv`. The November 23 records characterize this split.

"Adopted" below means that split as first adopted (`4b73f7c`).
[DR-0042](0042-t01-receiver-change.md) has since added a balanced PMOS pair to
`aib_rx_data`. The November 23 results predate that change, and no T-19 result
for the changed cell is recorded.

## Pinned sources

All timing results here are **simulated, pre-layout**. The channel-eye and
clock-path records use the modeled CH-3MM-RC channel (scope CH). The T-19
Monte Carlo benches drive the RX pad and the flop clock with ideal 100 ps
edges from 0 to the corner's VDDIO, centred on VDDIO/2. Applying these
cell-level results to CH or TC requires comparable waveforms at the pins.

| Receiver | Source in this repository | Evidence |
|---|---|---|
| Adopted (`4b73f7c`) | `design/aib_rx_data.spice`, `design/aib_rx_clk.spice`, `design/README.md` | Supply-referenced data path, inverter clock legs and the output-stage disposition |
| Adopted | `sim/mc/records/20261123T094302Z-t19/` | D-pin aperture, per-draw results, sweep saturation and recorded failure |
| Adopted | `sim/clock-path/records/20261123T091724Z/` | Edge separations at the RX outputs |
| DR-0034 pad, before DR-0042 | `sim/channel-eye/records/20261205T112338Z-ch/`, `sim/channel-eye/records/20261205T111232Z-ch-spread/` | T-16/T-18 at the pins, single instance |
| DR-0034 pad | `sim/mc/records/20261208T151641Z-t16/` | T-16's Monte Carlo leg at the pins (recorded failure) |
| Earlier inverter (`8107ae0`) | `sim/mc/records/20261112T082047Z-t19/` | D-pin aperture and per-draw pad-to-D delays for the matched-cell calculation |
| Earlier inverter | `sim/clock-path/records/20261113T095936Z/`, `sim/channel-eye/records/20261111T235838Z-ch/` | The original 0.103 UI observation and its pin-side comparison |

## Decision

### 1. T-19's aperture is referred to the RX pins

Grade the setup and hold window at the data and forwarded-clock pins
(`rxa`, `rxc`/`rxcb`). This includes the delays from those pins to the
flop's D and sampling-clock inputs. T-18 checks the 0.40 UI eye at the data
pin. T-16 checks eight data-to-clock intervals at the pins, including
opposite-direction edges. The current pin-side records are on the DR-0034 pad.
T-18 passes 1845/1845 checks on the nominal channel. T-16's row is graded
**fail**: its single-instance channel leg passes 1440/1440 checks over the
channel spread, but its MOS mismatch leg has a minimum 7-σ window margin of
−2.22 ps at the DR-0037 bound (−1.18 ps on the point estimate, ≥ 0 required,
`sim/mc/records/20261208T151641Z-t16/`). The channel-eye
records predate DR-0042's change to `aib_rx_data`, so they are not evidence
about the current receiver (DR-0042 decision 3). The argument here is that
T-16 and T-18 own the effects up to the pins, whether or not those rows pass.
T-17 already accounts for
TX clock duty-cycle distortion. Charging the whole 0.103 UI observed across
the earlier lane to T-19 would count effects upstream of the RX pins twice.

### 2. One sampling phase must satisfy both data polarities and both clock edges

Let a valid window open at time zero and close at `W` at the data pin. A
clock edge at time `x` at its pin reaches the sampling flop at `x + c_e`,
where `c_e` is the delay for that clock edge. The opening and closing data
edges reach D at `d_open` and `W + d_close`. For a given pairing the setup
and hold requirements at the flop therefore give

```
x ≥ t_su + d_open − c_e
x ≤ W − (t_h + c_e − d_close)
```

Use the data delays `d_r`, `d_f` and the clock delays `c_r`, `c_f` for their
respective rising and falling edges, including the sampling clock path to
the active flop. These are the two pin-referred requirements for each pairing.
Use the flop's setup and hold for that pairing in its row.

| Data bit (opens / closes) | Sampling clock | Setup from opening edge | Hold to closing edge |
|---|---|---|---|
| 1 (rise / fall) | rise | `t_su + d_r − c_r` | `t_h + c_r − d_f` |
| 1 (rise / fall) | fall | `t_su + d_r − c_f` | `t_h + c_f − d_f` |
| 0 (fall / rise) | fall | `t_su + d_f − c_f` | `t_h + c_f − d_r` |
| 0 (fall / rise) | rise | `t_su + d_f − c_r` | `t_h + c_r − d_r` |

T-21 sets one phase for both clock edges. With nominal DDR spacing at the
pins (pin-side skew and duty distortion have their own rows), `x` must lie
in the intersection of all four intervals. Thus the aperture at each draw is
the **maximum setup column plus the maximum hold column**, which can come
from different rows. A common data-to-clock delay offset moves the required
phase. Moving the phase cannot widen the intersection.

**Earlier matched-cell case.** The historical calculation assumes
`c_r = d_r`, `c_f = d_f` and the same flop setup and hold in every row. With
`Δ_rx = d_r − d_f`, the largest setup and hold each gain `|Δ_rx|`.
For positive Δ_rx the falling-clock 1 sets setup and the rising-clock 1
sets hold. For negative Δ_rx the rising-clock 0 sets setup and the
falling-clock 0 sets hold. This gives **`t_su + t_h + 2·|Δ_rx|`** for the
earlier inverter model. For separate instances and pairing-independent flop
timing the expression is `t_su + t_h + D + C`, with `D = |d_r − d_f|` and
`C = |c_r − c_f|`. Reusing the data draw sets `C = D`. At a fixed corner
and data/flop draw this gives zero clock mismatch variance, while an independent
clock draw contributes `Var(C)`. Treating the estimate as evidence of clock
coverage is optimistic. The substitution also makes the two delay terms
perfectly correlated. For example, with fixed flop timing and equal variances
`s²` for D and C, the variance of `2D` is `4s²` and that of independent
`D + C` is `2s²`. The sign of the error in the pooled score therefore depends
on the missing clock distribution and the correlations. A pin-referred grade
requires both instances and their actual loads in the same mismatch trial.

### 3. T-19 evidence for the adopted receiver and the earlier inverter

Both T-19 records use 20 mismatch draws at each of 45 PVT corners. The bench
measures rising-data setup and falling-data hold on one posedge
`sg13g2_dfrbpq_1`, with an ideal clock at the flop. The aperture in each
`report.json.gz` is `t19_aperture_ps` at the D-pin 50 % crossing.

| Simulated result at 1 Gb/s | Earlier inverter (Nov 12) | Adopted receiver (Nov 23) |
|---|---|---|
| Largest recorded D-pin aperture | 68.60 ps | **541.2365 ps** |
| D-pin draws over 150 ps | 0 of 900 | **151 of 900** |
| Recorded pooled D-pin σ-to-spec (historical target 7) | 9.78 | 0.47 |
| RX-pin aperture (not a recorded result) | Derived estimate: 99.52 ps worst, 0 of 900 over 150 ps, under the matched-cell assumptions | Open pending split-path evidence |
| Pooled RX-pin σ-to-spec (derived diagnostic) | 5.78 under the matched-cell assumptions | Open |
| RX-pin per-corner 7σ margin at the 95 % upper bound on σ (≥ 0 required) | Matched-cell estimate misses at 3 of 45 corners, worst −22.51 ps | Open |

On the **adopted receiver**, eight corner means exceed 150 ps. The worst
readable mean is 442.1 ps at `ss`/1.08 V/27 °C, dominated by hold.
At `ss`/1.08 V/−40 °C the capture boundary leaves the −400 to +100 ps sweep
window for some draws. The recorded maximum and failure count describe that
sweep. A wider sweep at this corner is needed to bound the aperture.
The November 23 record retains its **fail** verdict. Under
[DR-0042 decision 3](0042-t01-receiver-change.md), item 8 displays its two
D-pin observations as historical, supporting evidence. Item 6 declares a
gap and current T-19 reads **not-yet-measured**. Even a passing D-pin re-run
would leave the inverter clock legs and the other capture pairings untested.

The November 12 record itself reports only the D-pin aperture (68.60 ps worst).
Its bench has no clock receiver, and it reports no pin-referred value. For the
**earlier inverter only**, this decision derives one from the record's per-draw
results. Applying decision 2 draw by draw gives
`t19_aperture_ps + 2·abs(cw.dr − cw.df)` with all delays in ps. Δ_rx ran from
−1.44 to +19.52 ps. The pin-referred mean was 42.5 ps, σ was 18.6 ps and the
worst was **99.52 ps** at `sf`/1.08 V/125 °C (60.48 + 2 × 19.52). The pooled
score (150 − 42.5) / 18.6 = **5.78** mixes mismatch with shifts between PVT
corners. The record rejects normality for the pooled D-pin draws. The derived
pin estimates also reject it (adjusted Anderson–Darling statistic 6.16, 5 %
critical value 0.752, using `sim/mc/gen_per_corner.py`). Neither pooled score
establishes a 7σ tail. The estimate uses the first pairing's measured setup
and hold for the other three and ties the clock delays to the data delays in
each draw. Each setup and hold threshold has ±5 ps sweep quantisation.

T-19 is a one-sided **STAT** row under DR-0013. For the pin-referred campaign,
this decision proposes applying the confidence rule of DR-0037 (which covers
T-15/T-16) to T-19. Compute the four-pairing aperture per draw, then grade
each PVT-FULL corner separately. At 1 Gb/s require
`150 ps − mean − 7·s·f(n) ≥ 0`, using the corner's sample standard deviation
and `f(n) = sqrt((n−1)/χ²₀.₀₅(n−1))`, the one-sided 95 % upper bound factor
on σ under the normal mismatch model. This bound covers σ alone. Report the
point margin alongside it and check the distribution within each corner.

For the historical matched-cell estimate, `n = 20` and `f(n) = 1.37041`.
All 45 point margins clear zero. The three misses at the bound occur at 1.08 V.

| Corner (1.08 V) | Point margin (ps) | Bounded margin (ps) |
|---|---:|---:|
| sf, −40 °C | +0.65 | −22.51 |
| sf, 27 °C | +7.17 | −16.20 |
| ss, −40 °C | +15.44 | −11.07 |

For the current-cell campaign, use pilot corner spreads and the smallest
positive design margin to preselect draws **per corner**. Require the
uncertainty allowance `7·s·(f(n)−1)` to fit inside that margin. A negative
point margin already misses. Record the draw count, both margins and any
clipped boundaries for every corner. The historical pooled yield sample-size
calculation does not size this campaign.

### 4. The earlier 0.103 UI observation motivates a slew measurement

In the November 13 CH-3MM-RC clock-path record, the TX-pad contribution was
20.7 ps at `mos_sf`/1.08 V/−40 °C. The approximately 82 ps left after that
subtraction spans the channel, pad structures and receiver. In the November
12 inverter Monte Carlo record, Δ_rx at the same corner was 10.54–19.11 ps.
Combining those figures leaves **63–71 ps** unattributed across the two
benches. The Monte Carlo bench used an ideal 100 ps input ramp, and neither
historical record measured the channel's slew at the RX pin. #198 tracks
that slew measurement and attribution. As a sensitivity check on the historical
matched-cell model, substituting an 82 ps receiver asymmetry would give about
233 ps (68.6 + 2 × 82). Neither record establishes that attribution.

The November 23 clock-path record gives end-to-end separations for the
adopted split. For example, `t02_df_cf` reaches −139.5 ps at the RX outputs
at `mos_ss`/1.08 V/−40 °C. These separations inform phase placement.
The data input compares the pad voltage with the resistive VDDIO/2 reference.
At a given slew, changing pad swing or common mode changes the input
overdrive and can change both delays. For each claimed CH or TC condition,
record the waveforms at `rxa`, `rxc` and `rxcb`. Give the rise/fall slew
with its voltage thresholds, high and low levels, peak-to-peak swing and
midpoint relative to the receiver's reference. For the clock pair also report its
common-mode voltage at the differential crossing. Use the corresponding
channel or loopback waveforms, or sweep stimuli covering their observed
ranges. Measure all four pairings either by sweeping relative phase at the
pins or by measuring the separate paths and flop boundaries in decision 2
under the same stimulus, corner and mismatch draw.

### 5. #591 re-runs the D-pin bench and #190 covers the RX pins

The November 23 record attributes its hold-dominated D-pin failure to the slow
`d1` transition through the restore inverter. `d1` is the input stage's output,
and its pull-up is limited by the PMOS mirror current at starved bias.
[DR-0042](0042-t01-receiver-change.md) diagnoses that mechanism on T-01,
rejects skewing the restore inverter and repairs `d1` with a balanced PMOS
pair. Its effect on T-19 has not been measured.

- **#591** owns that repair and the re-runs it implies, including the T-19
  Monte Carlo on the changed cell.
- **#190** (rise/fall symmetry and T-19 closure) owns what remains: the
  pin-referred result under decision 2, and any further sizing change if T-19
  still fails on the repaired cell.

Declare the pad slews, amplitudes and common modes for both re-runs as in
decision 4. The sweep window must contain both capture boundaries for every draw
at every PVT-FULL corner. The November 23 window of −400 to +100 ps did not at
`ss`/1.08 V/−40 °C, so the aperture is unmeasured at that corner and the
record's pooled σ-to-spec, which includes the clipped draws, is descriptive
only. This work is independent of #198's historical slew question. Check any
further revision's impact on T-10 threshold, T-11 hysteresis and T-24 input capacitance
(which also loads the channel for T-12). A sizing change propagates
to the layout, LVS references and signoff evidence under T-30.

### 6. Timing allocations and verification

T-19 retains its target/fallback/stretch limits of 0.150/0.250/0.150 UI.
For T-20, intersect the valid intervals of all lanes and both DDR edges at
one phase per corner. For equal-width eyes displaced by signed pin offsets
`e`, the common width is `W − (max e − min e)`. A common displacement
only shifts the phase. Opposite displacements at the T-16 limits of ±0.030 UI
can consume **0.060 UI**. Use that two-boundary cost when budgeting from the
limits alone. A smaller charge requires joint pin timing at the same corner,
with any skew already present in T-18's common eye counted once (DR-0019).

At the allocated values for the other terms, the conservative budget is
`0.400 − 0.150 − 0.060 − 0.0625 − 0.050 = 0.0775 UI`. To reach 0.10 UI,
the additional skew cost may be at most **0.0375 UI**. DR-0006's 0.1075 UI
planning figure assumes a 0.030 UI cost. Neither that cost nor the actual
sampling margin has been demonstrated.

T-02 grades the exchange format in RTL. T-04 grades the forwarded-clock
arrangement with the netlist connectivity check. Their analog edge
separations and crossing levels are report-only (DR-0026, DR-0027).

## Alternatives rejected

- **Add a receiver budget line or charge the loss to T-21.** The pin reference
  includes the receiver paths within T-19. Charging them again would deduct
  the same receiver timing twice. A single T-21 phase
  can place the sampling edge only within the intersection in decision 2.
- **Use one pairing, or halve the loss by re-centring an alternating pattern.**
  Either choice can miss the pairing that sets the opposite bound. Even in
  the matched-cell case the full DDR stream pays the asymmetry on both sides.
- **Use the earlier inverter's estimate or the full 0.103 UI for the adopted
  data receiver.** The former misses the STAT gate and assumes matching clock
  and data delays at 100 ps slew. The latter includes pre-pin effects. The
  current receiver needs pin timing through its distinct data and clock paths.
- **Add a numerical analog bound to T-02 or T-04.** Their graded criteria
  are format and connectivity. T-16, T-19 and T-20 carry the DDR timing limits.

## Consequences

The T-19 `SIM-MC` result used in the budget must cover both sampling edges
and report the aperture at the RX pins. The adopted design has a recorded
D-pin failure on the pre-DR-0042 cell, no result on the current cell and an
open pin-referred result. #591 tracks the D-pin re-run and #190 the
pin-referred closure. The estimate derived from the November 12 record remains
historical context for the inverter receiver. It misses the proposed per-corner
bound at three corners.

At the T-16 limits the two-boundary budget leaves **0.0775 UI**, or 77.5 ps
at 1 Gb/s against the required 100 ps. T-20 remains **not-yet-measured**.
Issue #194 tracks the common-phase analysis and end-to-end confirmation.
Its verification requires the pin-referred T-19 result and the other timing
inputs, including the separate T-21 DLL evidence in
[DR-0020](0020-dll-recomparison-t21.md).
