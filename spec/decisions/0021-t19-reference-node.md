# DR-0021: Reference T-19's capture aperture to the RX pins

**Status**: **proposed**. Ratification requires a human merge under
[DR-0001](0001-spec-structure-and-ratification.md).
**Rows**: T-19 and T-20. This decision amends [DR-0006](0006-timing-budget.md)
by referring T-19 to the RX pins and defining T-20 as the symmetric window
about one placed sampling phase. It also clarifies the L1 shmoo in
[DR-0009](0009-test-configuration-and-loopbacks.md). Even with aligned receiver centres, the
allocated eye, aperture, two-boundary pin skew, jitter and signed placement
error leave **0.015 UI** against the 0.10 UI target. The actual common
window requires the signed interval endpoints from every lane.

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
`aib_rx_data`. The November 23 results predate that change. The December 28
re-run on the changed cell recorded a D-pin pass on the same bench. An RX-pin
result for the changed cell remains open.

## Pinned sources

All timing results here are **simulated, pre-layout**. The channel-eye and
clock-path records use the modeled CH-3MM-RC channel (scope CH). The T-19
Monte Carlo benches drive the receiver-cell input and the flop clock with
ideal 100 ps edges from 0 to the corner's VDDIO, centred on VDDIO/2. In all three
`tb_t19.cir` decks, `Bpad` drives `Xrx` directly. The node called `pad` there
corresponds to `rxi` in the [November 11 channel bench](../../sim/channel-eye/records/20261111T235838Z-ch/tb_body.inc).
That bench connects external `rxa` to `rxi` through `Xesdr`. The pad model
at `8107ae0` has a series `XResd` from PAD to PADI and secondary clamps
at PADI. The T-19 decks omit this network and the clock receiver.

| Receiver | Source in this repository | Evidence |
|---|---|---|
| Adopted (`4b73f7c`) | `design/aib_rx_data.spice`, `design/aib_rx_clk.spice`, `design/README.md` | Supply-referenced data path, inverter clock legs and the output-stage disposition |
| Adopted | `sim/mc/records/20261123T094302Z-t19/` | D-pin aperture, per-draw results, sweep saturation and recorded failure |
| Adopted | `sim/clock-path/records/20261123T091724Z/` | Edge separations at the RX outputs |
| DR-0042 | `sim/mc/records/20261228T041846Z-t19/` | D-pin re-run on the changed data cell; recorded pass |
| DR-0042 | `sim/channel-eye/records/20261228T043326Z-ch-spread/`, `sim/clock-path/records/20261228T023238Z/` | Current-cell channel spread and clock separations |
| DR-0034 pad, before DR-0042 | `sim/channel-eye/records/20261205T112338Z-ch/`, `sim/channel-eye/records/20261205T111232Z-ch-spread/` | T-16/T-18 at the pins, single instance |
| DR-0034 pad | `sim/mc/records/20261208T151641Z-t16/` | T-16's Monte Carlo leg at the pins (recorded failure) |
| Earlier inverter (`8107ae0`) | `sim/mc/records/20261112T082047Z-t19/` | D-pin aperture and per-draw cell-input-to-D delays for the matched-cell calculation |
| Earlier inverter | `sim/clock-path/records/20261113T095936Z/`, `sim/channel-eye/records/20261111T235838Z-ch/` | The original 0.103 UI observation and its pin-side comparison |

## Decision

### 1. T-19's aperture is referred to the RX pins

Grade the setup and hold window at the data and forwarded-clock pins
(`rxa`, `rxc`/`rxcb`). This includes the delays from those pins to the
flop's D and sampling-clock inputs. Drive and probe the external pins
before protection. Include the full `aib_pad_esd` network on the data path
and on each forwarded-clock leg, with the actual receiver and capture loads.
Reference data to its crossing of half the local RX VDDIO and clock to the
differential crossing of `rxc` and `rxcb`. T-18 grades the 0.40 UI eye
against its ±90 mV mask at the data pin. Both graded quantities pass at
all 45 corners in the nominal-channel record. T-16 checks eight
data-to-clock intervals at the pins, including opposite-direction edges.
The pin-side records use the DR-0034 pad. T-16's row is graded
**fail**: its single-instance channel leg passes 1440/1440 checks over the
channel spread, but its MOS mismatch leg has a minimum 7-σ window margin of
−2.22 ps at the DR-0037 bound (−1.18 ps on the point estimate, ≥ 0 required,
`sim/mc/records/20261208T151641Z-t16/`). The channel-eye
records from December 5 predate DR-0042's change to `aib_rx_data`
(DR-0042 decision 3). The December 28 channel and clock-path re-runs on DR-0042
provide current-cell evidence up to the pins. The argument here is that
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
the active flop. Record the fixed DLL reference tap used for this characterization
and its common delay `p0` as in decision 6. These are the two pin-referred
requirements for each pairing at that tap. Use the flop's setup and hold for
that pairing under the capture deadline in decision 5.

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
from different rows **of the same lane**. Retain the signed setup and hold
for each pairing. Adding a delay δ to both data polarities on one lane
adds δ to its setup and subtracts δ from its hold. Its aperture and its pin
skew stay the same, while both sampling endpoints move by δ relative to the
other lanes. Decision 6 uses those endpoints to find the common phase.

**Earlier matched-cell case.** For this calculation only, start the delays
at the receiver-cell inputs, after pad protection. Assume `c_r = d_r`,
`c_f = d_f` and the same flop setup and hold in every row. With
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
requires the actual paths and loads in the same mismatch trial. Matching
cells leaves the PAD-to-PADI rise and fall delays on each path unknown.

### 3. T-19 evidence for the adopted receiver and the earlier inverter

All three D-pin T-19 records use 20 mismatch draws at each of 45 PVT corners. The bench
measures rising-data setup and falling-data hold on one posedge
`sg13g2_dfrbpq_1`, with an ideal clock at the flop. The aperture in each
`report.json.gz` is `t19_aperture_ps` at the D-pin 50 % crossing.

| Simulated result at 1 Gb/s | Earlier inverter (Nov 12) | Adopted receiver (Nov 23) | DR-0042 receiver (Dec 28) |
|---|---|---|---|
| Largest reported D-pin value | 68.60 ps | **541.2365 ps**, hold clipped | 66.11 ps |
| Reported D-pin values over 150 ps | 0 of 900 | **151 of 900**, all hold-clipped | 0 of 900 |
| Recorded pooled D-pin σ-to-spec (historical target 7) | 9.78 | 0.47 | 10.63 (lower bound 10.14) |
| Derived receiver-cell-input aperture, matched cells | 99.52 ps worst, 0 of 900 over 150 ps | Open | Open |
| Pooled cell-input σ-to-spec, matched cells | 5.78 | Open | Open |
| Cell-input 7σ margin at the 95 % upper bound on σ, conditional on normality | 3 of 45 below zero, worst −22.51 ps | Open | Open |
| External RX-pin aperture | Open | Open | Open |

On the **adopted receiver**, the sweep infers each boundary midway between
two offsets 10 ps apart. For hold, `cw.ys` is the first capturing offset.
In **405 of 900 draws across 24 of 45 corners**, it equals the first offset
tested (−400 ps). There is no preceding failing offset to bracket hold. This
includes the 541.2365 ps maximum, all 151 values over 150 ps and every draw
in the eight above-limit corner means, including the 442.1 ps mean at
`ss`/1.08 V/27 °C. The largest value among the remaining **495 draws is
32.8338 ps**. The clipped draws establish neither a physical violation nor
a pass. Dropping them would bias the corner and pooled statistics.

The November 23 record retains its **fail** verdict. Under
[DR-0042 decision 3](0042-t01-receiver-change.md), item 8 displays its two
D-pin observations as historical, supporting evidence. Item 6 declares a
gap and current T-19 reads **not-yet-measured**. The December 28 D-pin
re-run now records a pass on DR-0042 with no sweep saturation and a detected
control (26 of 900 degraded draws over the limit). Its pooled normality test
rejects. This is supporting evidence for the repaired data cell; the ideal
clock, omitted pad networks, single capture pairing and first-crossing
observation leave the RX-pin gate in this decision open.

The November 12 record itself reports only the D-pin aperture (68.60 ps worst).
Its bench has no clock receiver, and it reports no pin-referred value. For the
**earlier inverter only**, the matched-cell calculation estimates the
aperture at the receiver-cell inputs. Applying decision 2 draw by draw gives
`t19_aperture_ps + 2·abs(cw.dr − cw.df)` with all delays in ps. Δ_rx ran from
−1.44 to +19.52 ps. The cell-input mean was 42.5 ps, σ was 18.6 ps and the
worst was **99.52 ps** at `sf`/1.08 V/125 °C (60.48 + 2 × 19.52). The pooled
score (150 − 42.5) / 18.6 = **5.78** mixes mismatch with shifts between PVT
corners. The record rejects normality for the pooled D-pin draws. The derived
cell-input estimates also reject it (adjusted Anderson–Darling statistic 6.16, 5 %
critical value 0.752, using `sim/mc/gen_per_corner.py`). Neither pooled score
establishes a 7σ tail. The estimate uses the first pairing's measured setup
and hold for the other three and ties the clock delays to the data delays in
each draw. Each setup and hold threshold has ±5 ps sweep quantisation.

T-19 is a one-sided **STAT** row under DR-0013. For the pin-referred campaign,
this decision proposes applying the confidence rule of DR-0037 (which covers
T-15/T-16) to T-19. Compute the four-pairing aperture per draw, then grade
each PVT-FULL corner separately for each required stimulus condition (rate,
CH or each claimed TC loopback, and waveform condition). At 1 Gb/s require
`150 ps − mean − 7·s·f(n) ≥ 0`, using the population's sample standard deviation
and `f(n) = sqrt((n−1)/χ²₀.₀₅(n−1))`, the one-sided 95 % upper bound factor
on σ under a supported normal model. This bound covers σ alone. Report the
point margin alongside it. The tail is the upper 7σ edge (one-sided normal
exceedance probability about 1.28 × 10⁻¹²), evaluated against the aperture
limit at the claimed rate. A finite sample's empirical yield or largest draw
alone cannot establish that tail.

Apply the adjusted Anderson–Darling test in `sim/mc/gen_per_corner.py` to
the aperture draws **within each corner**. Report A*² and the 5 % cutoff
of 0.752. If A*² exceeds 0.752, or the test cannot be evaluated, retain any
computable margins as diagnostics and keep an item 6 gap for that corner. A positive
margin cannot clear the gap. For a supported alternative to normality,
passing requires a justified one-sided 95 % upper bound on the probability
of exceeding the aperture limit of at most Φ(−7), including sweep
uncertainty. Establish a failure using a supported lower bound above that
probability. Otherwise the population stays open.

**Sweep resolution.** Use the per-pairing signed brackets in decision 5.
For each draw, sum the largest setup lower bound and the largest hold lower
bound to get the aperture's lower bound. Repeat with the upper bounds.
Report the point and bounded margins and A*² on the aperture midpoints.
If the sweep resolution leaves support for the tail model uncertain, refine
the sweep before grading.

For a supported normal model, enclose the bounded margin over all apertures
consistent with the brackets. Let `a_i` be each draw's aperture midpoint and
`r_i` its half-width. The mean can move by at most `mean(r)`. The sample
standard deviation can move by at most `b = sqrt(sum(r_i²)/(n−1))` because
subtracting the mean can only shorten the vector of draw errors. With
`s = stdev(a)`, `k = 7·f(n)` and the 150 ps limit at 1 Gb/s, one conservative
interval for the margin in ps is

```
lower = 150 − mean(a) − mean(r) − k·(s + b)
upper = 150 − mean(a) + mean(r) − k·max(0, s − b)
```

Pass the corner if the lower bound is nonnegative. Fail it if the upper
bound is negative. Otherwise refine the brackets on the same draws and
recompute the margins and model check. Keep the corner open in item 6
until the verdict is resolved. A tighter enclosure may be used if it
covers every consistent set of draws. Using only the largest aperture
in every draw can miss a larger spread when individual draws move in
opposite directions.

For the historical matched-cell estimate, `n = 20` and `f(n) = 1.37041`.
All 45 point margins clear zero. The three negative bounded margins occur
at 1.08 V. Both margins below are conditional on the normal model.

| Corner (1.08 V) | Point margin (ps) | Bounded margin (ps) |
|---|---:|---:|
| sf, −40 °C | +0.65 | −22.51 |
| sf, 27 °C | +7.17 | −16.20 |
| ss, −40 °C | +15.44 | −11.07 |

The per-corner test rejects normality in **35 of 45** corners. All 35 have
positive conditional bounded margins. For example, at `ss`/1.08 V/125 °C,
A*² is 0.9915 despite a +6.96 ps margin. The three negative margins are
among the ten corners where the test did not reject. These diagnostics
describe the historical cell-input estimate only.

At `sf`/1.08 V/125 °C the 20 midpoint estimates give A*² = 0.6554 and a
bounded margin of +3.528 ps. Within the two 10 ps brackets, increasing
setup and hold by 2 ps each in every draw adds 4 ps to each aperture.
This preserves the spread and A*² but moves the margin to −0.472 ps.
With `r_i = 10 ps` the conservative interval above spans −104.89 to
+77.95 ps, so the midpoint result alone would leave this corner open.

For the current-cell campaign, use pilot corner spreads and the smallest
positive design margin to preselect draws **per corner**. Require the
uncertainty allowance `7·s·(f(n)−1)` to fit inside that margin. A negative
point margin already misses under the normal model. Record the draw count,
both margins, the margin interval and any clipped boundaries for every
corner. A clipped draw requires a bracketed re-run before grading the corner.

**Shared-process Monte Carlo.** In addition to the 45 fixed-corner local
mismatch populations, use the separate typical-mean process bundle
(`mos_tt_stat`, `res_typ_stat`, `dio_tt_stat`, `vary: process` in
`sim/pvt_full.py`). At each of the nine independent combinations of
1.08/1.20/1.32 V and −40/27/125 °C, and separately for each required stimulus
condition above, take independent global-process trials, sharing each trial's
process parameters across the data, both clock legs and the capture and
transfer flops. Keep all four pairings of a lane on the same draw and reduce
them to one aperture bracket by the max-setup plus max-hold rule. Each
population consists of those per-trial apertures at that voltage, temperature
and stimulus. In a multi-lane fixture grade each lane separately, with one
aperture per global-process draw in its population. Do not pool across
populations or count the four pairings or correlated lanes as independent
samples. The pinned PDK's process sections exclude local mismatch;
keep it off in this process-only leg and grade it separately at the five
fixed process corners. Fixed corners cannot substitute for process draws.

Preselect the number of trials for each process population using its own
pilot spread and the same uncertainty allowance `7·s·(f(n)−1)` above.
For each population require **the same one-sided 7σ gate**
(`150 ps − mean − 7·s·f(n) ≥ 0` at 1 Gb/s), the same Anderson–Darling
cutoff, and the same lower/upper sweep-bracket margin interval. A supported
normal model and nonnegative lower margin give a pass; a supported normal
model and negative upper margin give a fail. A straddling interval requires
refinement on the same draws. Missing or unbracketed draws, an unresolved
tail model, or insufficient model or sweep resolution leave that population
open. Apply the same alternative-tail rule above if normality is rejected.
Record seeds and draw
IDs, model sections, varied and fixed parameters, draw counts, aperture
brackets, both margins, A*², and the bound interval at every point.

The process-only distribution measures shared variation, and the mismatch
leg measures local variation conditional on fixed process. Any supported
joint process-plus-mismatch model must retain the same trial structure and
gate at each of the nine voltage/temperature points. Separate leg passes
do not establish a joint tail; document any unmodeled joint variation and
any missing family models (including ESD-diode variation and the process
model caveats in DR-0038/DR-0039). Keep a required but unresolved source in
the item 6 gap until supported by a model or a justified conservative tail
bound. Refer any disposition of unsupported coverage to the operator.
Do not assume zero variation or independence to fill it.

**Process gate example at 1 Gb/s.** For a single stimulus condition, suppose
each of the nine process populations has 20 draws with mean aperture 100 ps
and a supported normal model. The following three have distinct spreads
and uniform aperture bracket half-widths `r`. The other six each have
`s = 1 ps` with negligible bracket uncertainty. All times and margins
are in ps.

| VDDIO (V) | Temperature (°C) | s | r | Point margin | Bounded margin | Lower margin | Upper margin | Grade |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1.08 | −40 | 4 | 0 | 22 | 11.63 | 11.63 | 11.63 | pass |
| 1.08 | 27 | 6 | 0 | 8 | −7.56 | −7.56 | −7.56 | fail |
| 1.08 | 125 | 5 | 1 | 15 | 2.04 | −8.81 | 12.88 | open |

This process leg fails because of the supported failure at 1.08 V/27 °C,
even though another point needs refinement. Pooling all 180 draws first
would give a positive σ margin and mask that failure.

**Row grade.** Any supported failure on the current RX-pin design fails
T-19, even if another corner or variation leg is missing. For example, a
bracketed mismatch failure gives **fail** in item 8 while item 6 retains
the missing process coverage. With no such failure, report
**not-yet-measured** if any required coverage is open. Pass only when
every required corner and variation leg passes.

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
The data input compares the protected cell-input voltage with the resistive
VDDIO/2 reference.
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

### 5. D-pin re-run, sizing study and RX-pin closure

The November 23 record identified slow switching at `d1` through the restore
inverter as a possible cause of large reported hold values. The clipped sweep
cannot establish its contribution to the aperture. [DR-0042](0042-t01-receiver-change.md)
diagnoses the transition on T-01 and repairs it with a balanced PMOS pair.
The December 28 re-run established the repaired cell's D-pin result;
the RX-pin effect remains unmeasured.

- **#591** owns that repair and completed the D-pin Monte Carlo re-run on
  the changed cell on December 28.
- **#190** owns the rise/fall symmetry and sizing study. Its scope excludes
  the falling-edge capture flop, slew sensitivity and TC. #198 investigates
  historical slew sensitivity.
- **#670** owns the full RX-pin campaign, including the falling-edge path in
  `rtl/aib_rx_slice.v`, both data polarities, CH and TC. It can reuse #190
  evidence for matching revisions and conditions. Report the loopback used
  for TC and retain any uncovered conditions as gaps.

Declare the input slews, amplitudes and common modes for each bench at its
stimulus nodes. For the pin campaign use decision 4.

**Capture criterion and deadline.** Use the sequence in
[`rtl/aib_rx_slice.v`](../../rtl/aib_rx_slice.v): `r0` captures on rising E0,
`r1` on falling E1, and the output registers `p0/p1` transfer those samples
on the next rising E2. Observe the loaded capture-flop Q that drives its
transfer register. Start each setup and hold trial with Q in the opposite
logic state from the intended bit. Define a valid 1 as Q ≥ 0.9 times the
local logic supply and a valid 0 as Q ≤ 0.1 times that supply (use stricter
receiving-cell input levels if required). The deadline for each capture is
the **actual** associated transfer-flop rising-clock crossing `t_transfer`
less its setup allowance. For rising-edge capture this is nominally two UI
later, for falling-edge capture one UI later. Use the observed times at the
loaded flops, with actual rise/fall clock delays and the tested rate; neither
nominal interval replaces the observed deadline.

Use a conservative upper bound on the transfer flop's signed setup `su_T`
and hold `h_T` under the same corner, slew, load and mismatch/process draw.
Measure those transfer input timing requirements with the applicable data
transitions and actual clock slew at the loaded transfer flop, taking the
upper ends of the resolved timing brackets, or establish bounds that cover
those conditions and draw. Retain that characterization with the aperture.
Include any Q-to-transfer-D interconnect in the observation at transfer D.
With the transfer clock referred to its local mid-rail crossing, the
required bit must already be valid at transfer D by
`t_transfer − max(0, su_T)` and remain in the valid voltage range until
`t_transfer + max(0, h_T)`. Q must settle early enough to meet this same
interval at transfer D. Verify that E2 transferred the corresponding bit
before any subsequent transfer edge. A wrong
level, late correct level or loss of validity during this interval is a
capture failure. A first threshold crossing anywhere in the transient is
insufficient. Record the level thresholds, observed capture and transfer
edges, transfer timing bounds, deadline, last settling time and transfer
result at both ends of each bracket. Missing timing bounds or unevaluable
waveforms leave the draw open.

For example, at 1 Gb/s suppose E0 arrives at 10 ps, E1 at 1025 ps and E2
at the transfer register at 2010 ps. With `su_T = 100 ps`, `h_T = 40 ps`
and a 1.2 V logic rail, the input must be ≥1.08 V for a 1 or ≤0.12 V for a 0
through the entire interval [1910, 2050] ps. These examples use the
observed valid-range interval at transfer D.

| Capture edge | Bit | First mid-rail crossing (ps) | Settled valid (ps) | Valid through (ps) | Transferred bit | Capture verdict |
|---|---:|---:|---:|---:|---:|---|
| rise | 1 | 900 | 910 | 2060 | 1 | capture |
| fall | 1 | 1875 | 1925 | 2060 | 1 | fail |
| fall | 0 | 1800 | 1890 | 2060 | 0 | capture |
| rise | 0 | 800 | 910 | 2049 | 0 | fail |
| fall | 0 | 1800 | 1890 | 2060 | 1 | fail |

The second trial has a mid-rail crossing before the deadline and the
correct transferred bit, but settles after the required valid time.

Apply this criterion identically to every setup and hold test on both clock
edges and both data polarities, including characterization at the D and
clock inputs if using the separate-path method in decision 2. Use the
capture and transfer loads and the same cycle timing of the pin campaign.
For every draw and pairing, record adjacent failing and capturing offsets
for setup and hold.
Express both ends of each bracket as signed pin requirements in decision 2's
coordinates. For a phase sweep these are `x` for setup and `W − x` for hold.
The capturing sample gives the upper requirement and the failing sample
the lower one. For separate path measurements, propagate both ends through
the signed delay equations, including any delay uncertainty. If either
transition lacks a bracket, extend the sweep and repeat the draw. The 24
affected November 23 corners need that evidence to support a physical
aperture claim. Include a negative control on the pin bench with a known
timing degradation (for example a deliberately slowed clock edge), exercised
with the same capture predicate, loads, stimulus and variation legs. Predeclare
the seeded defect and detection criterion, require the checker to detect the
resulting widened aperture or missed capture deadline, and preserve nominal
and control outcomes. Include a late-Q control for each clock edge and data
polarity, where Q settles after the deadline despite eventually reaching the
right level. An undetected control or an unresolved aperture-control bracket
leaves the affected coverage open until the bench and control are resolved.
This work is independent of #198's historical slew question. Check any
further revision's impact on T-10
threshold, T-11 hysteresis and T-24 input capacitance
(which also loads the channel for T-12). A sizing change propagates
to the layout, LVS references and signoff evidence under T-30.

### 6. Timing allocations and verification

T-19 retains its target/fallback/stretch limits of 0.150/0.250/0.150 UI.
For T-20, the DLL adds one delay `p` to both received clock edges. Index
`i` spans lanes and received bits, covering both data polarities and both
clock edges at the same operating condition. In each bit's waveform context,
record the absolute data-pin crossings into and out of its data level at
half the local RX VDDIO. These mid-rail crossings are the opening `O_i`
and closing `Q_i`. Record that bit's associated unshifted RX differential
clock crossing `t_i` from the same waveform on the same time axis.
For a run of repeated bits use the data transitions bounding the run, keeping
each bit's own clock crossing; include the entire pattern.

**Clock-phase reference.** Let `p` be the selected common delay in the
unshifted RX-clock coordinate, and identify the fixed reference tap used to
characterize T-19, with deterministic common delay `p0` in that coordinate.
The effective pin sampling instant is `t_i + p`. If the active clock path
in decision 2 includes `p0`, record its signed requirements as
`s_i_ref` and `h_i_ref`. They bound additional delay `p − p0` by
`[O_i + s_i_ref − t_i, Q_i − h_i_ref − t_i]`.
To express those brackets as bounds on `p` once, translate both ends of
each setup bracket by `+p0` and each hold bracket by `−p0`:

```
s_i = s_i_ref + p0
h_i = h_i_ref − p0
```

Use the signed translated requirements `s_i` and `h_i` for the remainder
of this decision. The aperture is invariant to removing a common delay
from both edge paths, because the two maxima change by opposite amounts.
Equivalently, retain the original brackets and grade the selected phase
`p − p0` against the corresponding interval. For an unshifted clock
characterization use `p0 = 0`. Record the tap and calibrated delay, including
its phase branch (unwrap by clock cycle consistently). Any edge-dependent
delay, changed clock waveform or changed transfer timing between actual taps
must be measured or bounded in the appropriate pairing; a common-coordinate
translation accounts for the common phase only. Include jitter and
placement uncertainty only where absent from the characterization.

With the translated setup and hold requirements referred to the mid-rail
data crossings, the allowed common delay is

```
[O_i + s_i − t_i, Q_i − h_i − t_i]
```

T-18 grades the ±90 mV voltage mask separately. Its folded window minima
discard the per-bit timestamps, so extract the crossings from the underlying
waveforms with the bit and cycle identified. If using that bit's corresponding
mask crossings `O_mask_i` and `Q_mask_i`, translate each signed setup bound
by `O_i − O_mask_i` and each signed hold bound by `Q_mask_i − Q_i`. This
preserves the absolute sampling limits `O_i + s_i` and `Q_i − h_i`.

Set `o_i = O_i − t_i` and `q_i = Q_i − t_i`. Use endpoints already relative
to that observed crossing directly. The observed `t_i` includes the
displacement of each clock edge from nominal DDR spacing. For the guaranteed
interval use the signed upper requirements from each pairing's resolved
brackets in decision 5. The common sampling interval has endpoints

```
L = max_i(o_i + s_i)
R = min_i(q_i − h_i)
```

Adding signed setup and subtracting signed hold can move either endpoint
in either direction. For example, a −15 ps hold extends the closing by
15 ps. Retain both ends of each bracket. If the guaranteed width misses
the target but the lower requirements would allow it at the same phase
and placement bound, refine the sweeps before grading the analysis.
These endpoints include receiver-to-receiver displacement. Count the pin
skew and duty distortion already in the crossing-relative endpoints once.
Move the opening later by the early clock excursion and the closing earlier
by the late excursion. Their sum is the peak-to-peak jitter `J`. Call the
resulting endpoints `L′` and `R′`. At the selected phase
`p`, grade the **full symmetric window**
`2·max(0, min(p − L′, R′ − p))`. Use the selected DLL phase with its
placement error included. When only a placement bound is available, take
the minimum over the allowed displacements. #194 must show at least 0.10 UI at one
phase across all lanes and both edges at each required corner and confirm
it end to end. Use CH for the claim and report TC separately.

This rule supersedes the single 0.0625 UI placement subtraction in #194
for both the analysis and the end-to-end shmoo. From a centred interval,
a ±0.0625 UI placement bound costs **0.125 UI** of full symmetric width.
For a measured phase use its two clearances directly. For each leg,
retain the signed endpoints and account only for uncertainty absent from
that leg. The shmoo already includes the deterministic eye, skew and
receiver timing. Follow the [L1 procedure](../test-configuration.md#l1-on-die-loopback)
for the separate TC observation.

**Clock displacement at 1 Gb/s.** Hold the absolute pin eyes fixed at
[−200, 200] and [800, 1200] ps. Each pairing needs 60 ps setup and 60 ps
hold. The rising crossing stays at 0 ps. With 25 ps jitter on each side
and ±62.5 ps placement about the midpoint, all times below are in ps.

| Falling crossing | L′ | R′ | Midpoint | Guaranteed symmetric width |
|---:|---:|---:|---:|---:|
| 1000 | −115 | 115 | 0 | 105 |
| 1020 | −115 | 95 | −10 | 85 |

The 20 ps late crossing moves the falling edge's allowed delay interval
20 ps earlier. Even after recentring, the nearer clearance at either
placement limit drops from 52.5 to 42.5 ps, changing a pass to a fail.

**Data-voltage reference at 1 Gb/s.** Use 100 ps linear edges between
0 and 1.2 V, mid-rail crossings at −10 and 410 ps, and a received clock
crossing at 200 ps. Setup and hold are each 70 ps from mid-rail. For either
bit value, the ±90 mV mask crossings lie 7.5 ps inside the mid-rail
crossings. Both pairs of endpoints enclose the [0, 400] ps mask window.
At the same selected delay of 0 ps, with ±25 ps jitter and ±62.5 ps placement,
the guaranteed widths are as follows.

| Data reference | Opening (ps) | Closing (ps) | Setup (ps) | Hold (ps) | Guaranteed width (ps) |
|---|---:|---:|---:|---:|---:|
| Mid-rail | −10 | 410 | 70 | 70 | 105 |
| Mask with mid-rail timing | −2.5 | 402.5 | 70 | 70 | 90 |
| Mask with translated timing | −2.5 | 402.5 | 62.5 | 62.5 | 105 |

Mixing the references loses 15 ps of calculated width and reverses the
grade at the 100 ps target. Using either consistent reference gives the
same physical window.

**DLL reference at 1 Gb/s.** Use a mid-rail eye from −200 to +200 ps
about its observed clock crossing and the same eye relative to the other
edge. With the clock path's common reference delay removed, setup and hold
are both 60 ps. Apply ±25 ps jitter and select delay `p = +10 ps` with
a ±50 ps placement bound. A reference tap adding `p0` changes the measured
setup to `60 − p0` and hold to `60 + p0`. All times are ps.

| Reference delay p0 | Measured setup | Measured hold | L′ additional | R′ additional | Selected additional delay | Guaranteed width |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 60 | 60 | −115 | 115 | 10 | 110 |
| 80 | −20 | 140 | −195 | 35 | −70 | 110 |
| −40 | 100 | 20 | −75 | 155 | 50 | 110 |

All three coordinates give the same 110 ps width, hence pass at 100 ps.
Using the absolute selected delay of +10 ps against the 80 ps reference
interval would instead report zero guaranteed width. For a selected delay
of +20 ps and a ±50 ps placement bound, the correct width in all three
coordinates is 90 ps and fails. A change of reference must preserve both
grades.

For planning, suppose the lanes have aligned receiver interval centres, a
0.400 UI pin-eye allocation and a 0.150 UI aperture. If pin offsets span
the full ±0.030 UI T-16 limits, their additional width cost is 0.060 UI. After
0.050 UI peak-to-peak jitter the common interval is 0.140 UI wide. Its
midpoint has 0.070 UI clearance on either side. A signed T-21 placement
error of up to ±0.0625 UI about that midpoint leaves **0.0075 UI** on the
nearer side, hence **0.015 UI** of guaranteed symmetric width in this
example. Without a bound on relative receiver displacement, the scalar
T-16 and T-19 limits alone guarantee no positive common width.

For example, take two 400 ps pin eyes offset by −30 and +30 ps. Each
receiver initially needs 100 ps setup and 50 ps hold. Add data delay δ
to each indicated lane, keeping its aperture at 150 ps. These are example
intervals in ps, using 50 ps peak-to-peak jitter and ±62.5 ps placement
from the jitter-adjusted midpoint.

| δ on lane A | δ on lane B | L | R | Guaranteed symmetric width |
|---:|---:|---:|---:|---:|
| 0 | 0 | 130 | 320 | 15 |
| 10 | 10 | 140 | 330 | 15 |
| 0 | 10 | 140 | 320 | 5 |
| 0 | 20 | 150 | 320 | 0 |

DR-0006's historical 0.1075 UI calculation charges 0.030 UI of skew and
one 0.0625 UI placement term. The 0.0775 UI example in DR-0019 doubles
the skew charge but still charges placement once. With the symmetric
convention, even **zero**
additional skew leaves only `0.400 − 0.150 − 0.050 − 2 × 0.0625 = 0.075 UI`.
Meeting 0.10 UI at those allocations would require a skew cost ≤ −0.025 UI,
which is infeasible. The other terms must recover at least 0.025 UI with
zero skew, or 0.085 UI with 0.060 UI skew, even before any differential
receiver displacement.

T-02 grades the exchange format in RTL. T-04 grades the forwarded-clock
arrangement with the netlist connectivity check. Their analog edge
separations and crossing levels are report-only (DR-0026, DR-0027).

## Alternatives rejected

- **Add a receiver budget line or charge the loss to T-21.** The pin reference
  includes the receiver paths within T-19. Charging them again would deduct
  the same receiver timing twice. Lane-dependent interval shifts enter T-20
  through the endpoints in decision 6.
- **Use one pairing, or halve the loss by re-centring an alternating pattern.**
  Either choice can miss the pairing that sets the opposite bound. Even in
  the matched-cell case the full DDR stream pays the asymmetry on both sides.
- **Use the earlier inverter's estimate or the full 0.103 UI for the adopted
  data receiver.** The former assumes matching cell delays
  at 100 ps slew and omits the pad networks. The latter includes pre-pin
  effects. The current receiver needs pin timing through its distinct paths.
- **Add a numerical analog bound to T-02 or T-04.** Their graded criteria
  are format and connectivity. T-16, T-19 and T-20 carry the DDR timing limits.

## Consequences

The T-19 `SIM-MC` result used in the budget must cover both sampling edges
and report the aperture at the RX pins. The pre-DR-0042 D-pin record retains its archived
**fail** verdict with unbracketed hold in every above-limit draw. The
December 28 D-pin re-run on DR-0042 recorded pass. The current RX-pin
result is open. #591 completed the D-pin re-run, #190 tracks the sizing
study and #670 the full pin-referred campaign. The November 12 estimate describes
the earlier receiver-cell inputs under matched-delay assumptions.

With aligned receiver centres and the other terms at allocation, opposite
T-16 offsets leave **15 ps** of symmetric width against the required 100 ps
at 1 Gb/s. T-20 remains **not-yet-measured**.

Issue #194 tracks the common-phase analysis and end-to-end confirmation.
Its verification requires the pin-referred T-19 result and the other timing
inputs, including the separate T-21 DLL evidence in
[DR-0020](0020-dll-recomparison-t21.md).
