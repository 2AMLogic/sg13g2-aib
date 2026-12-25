# DR-0014: finer forwarded-clock alignment (proposal)

**Status**: **proposed**. Not ratified; ratification follows the process in
[DR-0001](0001-spec-structure-and-ratification.md) and is a human merge. **Rows**:
T-20, T-21, D-4, D-5 are *named*, none is changed. This record is documentation only.

**Re-pinned 2026-12-06 (#508, split from #9).** The sibling evidence is now cited at
the merge of `2AMLogic/sg13g2-dll` PR #8, `13aecff`, no longer at that PR's open
snapshot `f947de6`. Citations, gap descriptions and the comparisons that rest on them
are updated in place below. No T-20 or T-21 limit changes, no candidate is selected,
and T-20, T-21 and the timing budget read as they did at the baseline `7a0f57e`
(checked at the re-pin).

## Context

T-21 asks for a step of at most 1/8 UI (16 steps per forwarded-clock period) and a
worst-case placement error of at most 0.0625 UI (half a step plus phase-spacing
error). Half of a 1/8 UI step is already 0.0625 UI, so the row passes only with
**zero** spacing error ([dll-interface.md](../dll-interface.md) D-5). The sibling
DLL canary's merged spec does not give zero spacing error either: its
[row 4][s-r4] allows 2 %, 5 % or 1 % of the period by column. The ruling on #9 keeps
the timing target and asks for a finer-alignment proposal to be compared, not decided.

This record compares candidates against the unchanged T-20 / T-21 and names what
is unknown. **It is budget arithmetic, not feasibility evidence, and it selects no
topology.** All figures below are hand arithmetic from tables; nothing here is
simulated.

## Pinned sources

| Source | Pin | State at the pin |
|---|---|---|
| This repo, ratified baseline | `7a0f57e` (merge of this repo's PR #8) | T-20, T-21, DR-0006, DR-0011 accepted |
| `2AMLogic/sg13g2-dll`, PR #8, merged | merge `13aecff` (2026-10-20T23:03:07Z), final head `1527353` | `spec/target-spec.md` and records `0001`–`0007` on `main`; the two commits carry identical `spec/` and `sim/` trees |
| `2AMLogic/sg13g2-dll`, PR #8 | head `f947de6` | **Historical**: the open snapshot the 2026-10-20 text of this record compared, proposing `spec/target-spec.md` and DR-001..004 on a 3.3 V rail |
| `2AMLogic/sg13g2-dll`, main | `e1a0747` | **Historical**: the 2026-10-20 text's main pin; `spec/` holds a stub README and, relevant to this question, the consumer-requirements record `spec/decisions/0002-consumer-requirements-aib.md`, status *proposed*; the tree also holds `spec/decisions/0003-sim-harness-reuse.md`, not used here |

Ratification is the sibling's human merge and is **independent of, and unchanged
by,** this record. At the pin every sibling number below is a **specified** number: a
limit or a definition in the merged text, never a simulated result (`sim/` there holds
results under `harness-example/` and `pdk-smoke/` only, none for a spec row). That
text labels itself *proposed* ([`target-spec.md` L3–L4][s-status]) and names the
human-reviewed merge of `0001` as its ratification
([`spec/README.md` L17–L18][s-readme]); PR #8 was merged by `rjwalters`, and the
sibling later opened `2AMLogic/sg13g2-dll#41` (2026-10-27) to ratify the spec by a
two-key path. This record calls the sibling's rows *merged* and asserts nothing about
their ratification.

Links are to lines at `13aecff`. Re-read the pin before relying on any row; this
record's figures go stale when it moves. The sibling's `main` has moved since; the
later re-comparison at `381d989` is
[dll-interface.md § Re-comparison 2026-11-13][aib-recomp] and
[DR-0020](0020-dll-recomparison-t21.md). Those revisions are not read here.

### What the merge changed against `f947de6`

| Sibling change | Lines at the pin | Effect in this record |
|---|---|---|
| Rail 3.3 V thick-oxide → **1.2 V thin-oxide** (`sg13_lv_*`), ±10 % (1.08–1.32 V); consumer G4 accepted | [`0007` decision 1][d7-d1], [decision 5][d7-d5]; [row 9][s-r9] | Rail gap **closed** (Gaps) |
| Corner set → `cornerMOSlv.lib` × 1.08 / 1.20 / 1.32 V × −40 / 27 / 125 °C, the 3.63 V corner gone; jitter corners tt/1.20 V/27 °C, ss/1.08 V/125 °C, ff/1.32 V/−40 °C | [`0007` decision 2][d7-d2]; [row 6][s-r6] | Corner-coverage reading (open definition 4): the same grid as this repo's PVT-FULL; the 42-point jitter gap is unchanged |
| The 500 MHz fallback carries **±20 %** (400–600 MHz) | [`0007` decision 3][d7-d3]; [row 2][s-r2] | Frequency-and-range gap **closed** at this repo's target rate point (Gaps) |
| 8 phases at target and 16 at stretch **kept**; this repo's 16-at-target ask declined, citing this record | [`0007` decision 4][d7-d4]; [row 3 note][s-r3n] | Position-count reading unchanged (Candidates) |
| Locked predicate 1 % → **2 % of T** (1 % when the stretch column is graded) | [`0007` call E][d7-cle]; [predicate][s-lock] | Open definition 4 |
| Lock time counted from the later of enable and the first input edge; a lock-status output (row 12) and a 20 fF load on every tap added | [row 7][s-r7]; [`0007` decision 6][d7-d6], [decision 7][d7-d7] | No requirement here changes; the 20 fF load enters the power row (Candidates) |
| Records renumbered DR-001..004 → `0001`, `0004`, `0005`, `0006`, with `0007` added; the over-delay supervisor became a window detector on existing taps | [`0005` part 3][d5-p3]; [`0007` call D][d7-cld] | Citations renamed; false-lock gap reworded (Gaps) |

**Which sibling column applies.** The sibling's columns are keyed to its own `f0`
([row 1][s-r1]: 1 GHz target, 500 MHz fallback, 2 GHz stretch). This repo's target
rate point is a 500 MHz forwarded clock, so the sibling's **fallback** column is the
one graded at that frequency, and since `0007` decision 3 it carries the 400–600 MHz
range this repo needs. Each sibling figure below keeps its column label; where a figure
is read at this repo's target rate point, the fallback-column value is the applicable
one. The full column mapping is in
[dll-interface.md § Re-comparison 2026-11-13][aib-recomp].

## Arithmetic (target: 1 Gb/s DDR, clock 500 MHz, UI = 1000 ps, clock period 2000 ps)

Placement error is taken **as T-21 defines it**: half a step plus phase-spacing error.

| Positions per clock period | Nominal step | Half step | Left of the 62.5 ps allocation for spacing error (and anything else) |
|---|---|---|---|
| 8 | 250 ps (1/4 UI) | 125 ps | none: half a step alone exceeds 62.5 ps (this is T-21's *fallback* grade) |
| 16 (T-21 today) | 125 ps (1/8 UI) | 62.5 ps | **0 ps** |
| 32 (uniform) | 62.5 ps (1/16 UI) | 31.25 ps | **31.25 ps** = 0.03125 UI = 1.5625 % of the period |

32 positions is the existing stretch-column step of T-21 (≤ 1/16 UI) and D-4, pulled
forward to the target rate; the stretch column itself is untouched. The 31.25 ps
is the whole remainder: it must hold the spacing error **and** any calibration
residual (below). Doubling the count does not by itself meet the budget; it only
makes a non-zero spacing error possible.

Against the sibling's specified spacing limits ([row 4][s-r4] at the pin), taken as a
percentage of a 2000 ps period and added to a 31.25 ps half step:

| Sibling spacing-error limit (percent of period) | In ps at 2000 ps | Placement error at 32 positions | Against 62.5 ps |
|---|---|---|---|
| 2 % (target column) | 40 ps | 71.25 ps | **over** by 8.75 ps |
| 1 % (stretch column) | 20 ps | 51.25 ps | inside, 11.25 ps left |
| 5 % (fallback column, the one graded at 500 MHz) | 100 ps | 131.25 ps | over |

At 16 positions any non-zero spacing error is over. At this repo's target rate point
the applicable limit is the fallback column's 5 %: 100 ps on its own, over the 62.5 ps
bound before any half step is added. The 2 % and 1 % rows say what would have to hold
at the sibling's own target and stretch points. This is a table-against-table reading,
with the caveats in the next section; it says what would have to be true, not that it
is.

## Sampling-margin budget re-derived (T-20)

The chain in [target-spec.md](../target-spec.md) §Timing budget, in ps at 1 Gb/s:
400 (far-end eye) − 150 (capture aperture, T-19) − 30 (data-to-clock skew, T-16) −
62.5 (placement, T-21) − 50 (clock-path jitter, T-21) = **107.5 ps = 0.1075 UI**. Only
the placement line depends on the step count; the other four are the same for 16 and
32 positions. So for a candidate with placement error *p* (ps) and the other lines
unchanged, margin = 170 − *p* ps, and T-20 (≥ 100 ps) holds for *p* ≤ 70 ps. T-21's
own bound (62.5 ps) is 7.5 ps tighter than T-20 needs; the slack is in the budget, not
in T-21.

Sibling percentages in the table are [row 4][s-r4]'s columns at the pin: 2 % target,
5 % fallback, 1 % stretch.

| Candidate | Placement *p* = half step + spacing | Margin = 170 − *p* | Against T-20 (≥ 100 ps) |
|---|---|---|---|
| 16 positions, zero spacing error (T-21 as written) | 62.5 ps | 107.5 ps (0.1075 UI) | inside by 7.5 ps |
| 16 positions, sibling 2 % (40 ps) | 102.5 ps | 67.5 ps (0.0675 UI) | under by 32.5 ps |
| 32 positions, zero spacing, zero residual | 31.25 ps | 138.75 ps (0.13875 UI) | inside by 38.75 ps |
| 32 positions, sibling 1 % (20 ps) | 51.25 ps | 118.75 ps (0.11875 UI) | inside by 18.75 ps |
| 32 positions, sibling 2 % (40 ps) | 71.25 ps | 98.75 ps (0.09875 UI) | **under by 1.25 ps** |
| 32 positions, sibling 5 % (100 ps) | 131.25 ps | 38.75 ps (0.03875 UI) | under by 61.25 ps |

Two readings follow, both from the table and neither a result:

- With the sibling's 2 % spacing target at 32 positions the margin is about 0.099 UI,
  just under the T-20 target of 0.10 UI, and the calibration residual (open
  definition 2) would come on top of it. 32 positions with a 2 % spacing error does
  **not** close T-20 by itself. T-20 alone allows spacing error plus calibration
  residual up to 38.75 ps; T-21's placement bound allows 31.25 ps. The 2 % figure
  (40 ps) is over both.
- The jitter line is 0.050 UI for **all** contributors in the clock path (forwarded
  clock, buffers, DLL), of which T-21 gives the DLL 0.030 UI (30 ps). The sibling's
  target-column limit, 2 ps rms × 14 = 28 ps, would fit that 30 ps with 2 ps to spare
  (definition caveat in open definition 3); that is its limit at 1 GHz. Its fallback
  column, the one graded at 500 MHz, allows 5 ps rms, which is 70 ps at 14 σ: a line
  meeting only that limit need not meet T-21's 30 ps, or the whole 50 ps line. Both
  are limits, and no jitter result exists at the pin. The other 0.020 UI (20 ps) is
  not split among contributors by any row; it is not re-derived here and is an
  unknown. Any excess over 50 ps in total
  moves the margin one for one, and the 7.5 ps of T-20 slack at 16 zero-error
  positions is the only buffer; a 32-position line with a small spacing error has more.

Lines unchanged by the candidate: far-end eye, capture aperture, data-to-clock skew.
Lines that move: placement (the step and spacing terms, plus a calibration residual
if one is counted), and jitter if a longer or interpolated chain adds to it.

## Open definitions (must be reconciled before any fit is claimed)

1. **Adjacent-step spacing versus absolute phase placement.** The sibling's
   [row 4][s-r4] bounds each *adjacent-tap spacing* against T/8 (so a DNL-style
   figure for an 8-tap line); its [row 5][s-r5] bounds the *static* error of the last
   tap against one period. T-21 bounds the *placement* error of the selected position
   against the ideal sampling instant. Three different quantities:
   - If calibration (AIB 1.2 §3.2.3.3) sweeps the positions and picks the best one,
     the worst case is set by the *largest adjacent gap*: half of it is an
     alternative reading of "half a step plus spacing error" that would loosen the
     spacing budget (a spacing error up to one full step would then fit). T-21 as
     ratified adds the full spacing error to half the step; this record keeps that
     reading and records the alternative as a question for a future record, not as
     an adopted relaxation.
   - Accumulated (INL-like) phase error across positions matters if the code is
     held while temperature or supply drifts after calibration, or if monotonicity
     is not guaranteed. T-21 does not say.
   - The sibling's spacing row is a mean over 64 cycles of a *locked, ideal-input*
     run; its Monte Carlo spacing is "a separate recorded result", not graded
     ([row 4][s-r4]). T-21 is a PVT-FULL row, and T-19/T-13..T-16 are statistical
     (DR-0013). Whether spacing mismatch is a corner effect or a tail (14 σ)
     quantity is undecided.
2. **Calibration residual.** The 31.25 ps remainder has no line for the calibration
   step's own resolution (the decision granularity of the sweep that picks a
   position, and a one-code dither). T-21 and the DR-0006 allocation do not list
   one. Unknown; must be given a value or shown to be inside the spacing term.
3. **Jitter definition.** T-21 allows 0.03 UI peak-to-peak DLL-added jitter (30 ps),
   which at 14 σ is about 2.1 ps rms. The sibling limits added jitter to 2 ps rms at
   its target column, 5 ps at fallback and 1 ps at stretch, "simulated" by a
   transient-noise method with its own estimator ([row 6][s-r6],
   ["Jitter method"][s-jit]); `0007` call G adds that a method record, validated on a
   case, precedes the first jitter result. At its target column 2 ps rms × 14 is
   28 ps, inside by 2 ps; at its fallback column 5 ps rms × 14 is 70 ps, over. The
   two must be shown to use one definition (bandwidth, estimator, 14 σ) before any
   margin is claimed; the sibling's own record says the same (`0002`, row J:
   "Accepted only with a shared definition"). A finer step does not change this line
   but a longer or interpolated chain may add to it: unmeasured.
4. **Calibration versus lock, and corner coverage.** The sibling's row 5 (static
   phase error) is not a requirement here (D-12) because alignment is found by
   sweeping. Two further comparisons:
   - *Lock time.* The sibling's [row 7][s-r7] limit is ≤ 1 µs from enable at its
     target column (≤ 5 µs at fallback), counted from the later of enable and the
     first input rising edge to the first success of its lock predicate that
     persists to 2 µs, from the worst start state of row 8; T-21 allows ≤ 10 µs. The
     sibling's limit is inside T-21 by 10× at its target and 2× at its fallback, the
     column at this repo's target rate point, and for the phase counts of its row 3.
     T-21 does not define "locked"; the sibling's predicate (2 % of T on each of 64
     consecutive cycles, 1 % when the stretch column is graded, and a 5 mV
     control-voltage window) is its own. Lock time for a 32-tap or interpolated line
     is not argued by either side: unknown.
   - *Corner coverage.* The sibling grades spacing ([row 4][s-r4], post-layout),
     static error ([row 5][s-r5]) and lock time ([row 7][s-r7]) over its 45 corners,
     at the pin `mos_tt/ss/ff/sf/fs` of `cornerMOSlv.lib` × 1.08 / 1.20 / 1.32 V ×
     −40 / 27 / 125 °C ([`0007` decision 2][d7-d2]), but jitter ([row 6][s-r6]) at
     **3** corners only (tt/1.20 V/27 °C, ss/1.08 V/125 °C, ff/1.32 V/−40 °C). T-21
     is PVT-FULL, 45 points of this repo's 1.2 V product (DR-0012), for every
     sub-limit including jitter. Since the rail change the two 45-point sets are the
     same grid, so the rail difference the 2026-10-20 text recorded is gone; the
     jitter gap is still 42 points. Open.

## Candidates compared (none selected)

| | A. 16 positions (T-21 today) | B. 32 uniform taps from one delay line | C. fewer taps plus a finer interpolation stage (or equivalent), 32 effective positions | D. relax T-21 |
|---|---|---|---|---|
| Meets the T-21 numbers | only with zero spacing error | with spacing error ≤ 31.25 ps less calibration residual | same bound on the *effective* position error | not applicable |
| Taps/cells vs the sibling's phase count ([row 3][s-r3]: 8 target, 4 fallback, 16 stretch) | 2× (1×) cells and tap loads | 4× (2×) cells and tap loads | 8 or 16 taps plus an added stage; the stage is outside the sibling's scope | none |
| Lock/false-lock argument | sibling's `0005` states the criterion and a three-part mechanism and leaves the full argument to a later record ([L8–L9][d5-open]); 16 phases is its stretch count | longer chain for the same period: delay-range limit and start-up state need a new argument | the lock loop is unchanged; the interpolator adds its own linearity question | none |
| New circuit class in this repo | no | no (if the sibling provides it) | yes: interpolation sits outside the DLL canary's scope, and this repo may not design a DLL | no |
| Cost | n/a | cell count, tap-load and power scale with tap count; the sibling's 5 mW is its target-column limit for 8 taps, now including a buffer driving 20 fF on each, and is called loose at 1.2 V ([row 10][s-r10], [`0007`][d7-touch]). **Unmeasured, no figure available** | interpolator area, power, linearity and jitter: **unmeasured** | none |
| Status | fails with any real spacing | open | open | **rejected** (below) |

The cell ratios in the second row are against the sibling's target and stretch counts
(8, 16). Its fallback column, the one at this repo's target rate point, specifies 4
phases, so A alone is 4× that count.

D is rejected here, not weighed: agents do not relax a ratified row to make a result
pass (CLAUDE.md), and the ruling preserves T-20 and T-21.

## Gaps and named unknowns

- **Frequency and range.** T-21 needs lock around 500 MHz (±20 %: 400–600 MHz). At the
  pin the sibling's fallback column carries that range: [row 2][s-r2] grades ±20 %
  around 500 MHz, "accepted in 0007; was ±10 %"
  ([`0007` decision 3][d7-d3]). **Closed at this repo's target rate point, as a
  requirement**; no lock at any frequency is simulated at the pin. Two parts remain:
  this repo's own fallback rate point (250 MHz) has no sibling column ([row 1][s-r1]
  stops at 500 MHz), and one range spanning 500 MHz and 1 GHz is declined as a 2:1
  span ([`0002` G1][d2-g1]; [`0007` decision 3][d7-d3]). Neither changes the
  arithmetic above. (Originally G1, `2AMLogic/sg13g2-dll#10`, closed.)
- **Rail and interface.** **Closed at the pin, as a requirement** (G4). The sibling
  specifies 1.2 V thin-oxide (`sg13_lv_*`), 1.08 / 1.20 / 1.32 V, ±10 %
  ([`0007` decision 1][d7-d1], [decision 5][d7-d5]; [row 9][s-r9]): the rail of this
  repo's D-10 (DR-0012), so neither side now proposes the 3.3 V rail or the level
  conversion it would have forced; **no level conversion is authorized or costed by
  this record**, before or after the merge. Not evidence of timing fit: `0007`'s
  speed argument is an inverter comparison from `pdk-smoke`, and `0004` hands the
  delay range to sizing with "no simulation exists yet" ([L40–L46][d4-range]). The
  3.3 V choice stays in the sibling's `0001` as superseded history.
- **False lock.** The sibling's three-part exclusion is `0005` at the pin (DR-003 at
  `f947de6`). It states the criterion and the mechanism and leaves the full argument
  to a later record ([L8–L9][d5-open]); `0007` call D changed part 3 from a tap at
  nominal 1.5 T to a half-period window detector on existing taps
  ([L32–L41][d5-p3]). `0002` G2 says the delay-range limit and the start-up state
  "must be argued for the 16-phase line" ([L83–L86][d2-g2fx]); at the pin no record
  does. A 32-tap or interpolated line needs it restated; unreviewed here.
- **Validation.** (Plan: "Bounded validation plan" above.) No simulation of any
  candidate exists. At the pin the sibling's delay line is drawn on `sg13_lv_*`
  ([`0004` decision 1][d4-lv]) and its delay range is "a requirement on sizing, not a
  claim that the topology meets it; no simulation exists yet" ([`0004`][d4-range]).
  The `hv` delay cell reaching 1 GHz, which the 2026-10-20 text quoted as unsimulated,
  is kept in the sibling's `0001` as superseded history ([L21–L47][d1-hist]). Matched
  post-layout extraction of tap spacing, which [row 4][s-r4] makes the graded result,
  is unverified (`0001`, Open question, [L96–L99][d1-open]). The consumer rows
  T-19/T-21 would need `SIM-MC` that is not yet scoped.
- **Duty-cycle correction (G3)** remains conditional on T-17 and is not touched; the
  sibling declines it as out of scope, to be revisited "only if the consumer's
  simulation shows it is needed" ([`0002` G3][d2-g3]).

## Bounded validation plan (future work; nothing here is authorized or run)

Ordered, each step gated on the one before. Sizes are counts, or **unknown** where no
basis exists; none is a quote.

1. **Analysis only, no simulator.** Extend the table above into a
   worksheet: per-position placement error from the sibling's recorded spacing
   figures (once the sibling records per-position data; its merged [row 4][s-r4]
   sets a limit and records none), a stated calibration residual, and the jitter
   split. Cost: hand or spreadsheet work, no corners. Output: the largest spacing
   error plus residual that holds T-20, with the 38.75 ps and 31.25 ps limits above
   as the check. Unknown: per-position data does not exist yet.
2. **Definitions reconciled in text** (open definitions 1–4): spacing versus
   placement, residual, one jitter estimator, lock predicate. Cost: a sibling
   exchange per `2am/REUSE.md`; no simulation.
3. **Single-corner behavioural check** (one `klt sim` unit, local): the 16- and
   32-position placement-error arithmetic against a behavioural delay line with
   injected spacing error, tt/1.2 V/27 °C. Size: two position counts × a handful of
   injected-error values, a few runs. Does not test a circuit.
4. **Corner sweep of the sibling's cell, if one exists**: spacing and jitter over
   the 45-point set of DR-0012, the same grid as the sibling's corner set since
   `0007` decision 2. Size: 45 corners × positions (16 or 32) for spacing (a
   `klt sim` corner request, batch backend);
   jitter by transient noise is the expensive part and its cost per corner is
   **unknown** (the sibling limited itself to 3 corners because of it).
5. **Monte Carlo of spacing** for the statistical T-19/T-21 reading (DR-0013):
   sample count and runtime **unknown**; `SIM-MC` is not yet scoped here.
6. **Post-layout extracted re-run** of steps 4 and 5: only after layout exists in
   the sibling; layout size and extraction cost **unknown**.

Steps 3 to 6 need their own authorization. Steps 1 and 2 are analysis and
correspondence only, but this record still does not start them.

## Decision

Proposed, for independent ratification: **keep T-20 and T-21 unchanged and carry
the 32-position bound only as a reference comparison** (what a finer alignment would
have to meet, not a requirement and not a topology). T-21 (16 steps) and D-4 are
unchanged until a human ratifies a change through DR-0001; nothing here adopts 32
positions as the working requirement. Until a candidate meets the bound in a simulation at PVT-FULL, the
alignment block remains an ideal block in RTL and testbenches (dll-interface.md,
"consumes: edge") and **no fit is claimed**.

At the pin the sibling's `0007` decision 4 declines 16 phases at its target and,
citing this record, leaves the next move to this repo. That changes nothing here:
the frequency-range and rail gaps are closed as requirements, no gap is closed by a
simulation, and this record still selects nothing.

## Not authorized by this record

Numerical ratification, any change to T-20/T-21 or an accepted record,
circuit/RTL/layout work, a simulation campaign, spending, a `consumes:` edge or a
`reuse.lock.json` change, level-conversion, a DLL or interpolator design in this
repo, and any change to the sibling's spec (its PR #8 before the merge, its `main`
since). The gaps (finer-than-8 positions at the
500 MHz point, one jitter definition, spacing as a per-position figure, corner
coverage of jitter, the false-lock argument for a longer chain) were posted on the
sibling's spec review of PR #8 on 2026-10-20, at head `f947de6` with its `main` at
`e1a0747`, as a comment that requests no merge or relaxation:
https://github.com/2AMLogic/sg13g2-dll/pull/8#issuecomment-6282704215
That head is **historical**: the PR's final head was `1527353` and it merged as
`13aecff`. The comment is not a compatibility receipt. State of the five gaps at the
pin, each a requirement or its absence, not a result:

| Posted gap | State at the pin |
|---|---|
| Positions finer than 8 at the 500 MHz point | Declined at the sibling's target: 8 kept, 16 at stretch only ([`0007` decision 4][d7-d4]) |
| One jitter definition | Open: the sibling fixes its own method and requires a validated method record before the first result ([`0007` call G][d7-clg]); its `0002` keeps the fit "not claimed" until both share a definition ([Jitter][d2-jit]) |
| Spacing as a per-position figure | Not adopted: [row 4][s-r4] still bounds adjacent-tap spacing as a 64-cycle average |
| Corner coverage of jitter | Unchanged: 3 corners, now on the 1.2 V rail ([row 6][s-r6]) |
| False-lock argument for a longer chain | Deferred: `0005` leaves the full argument to a later record ([L8–L9][d5-open]) |

## Alternatives rejected

- **Relaxing T-21** (D above): barred.
- **Treating "32 positions" as a closed fit** because 31.25 ps remains: it is only
  budget space, with the spacing term, calibration residual and jitter definition
  all open.
- **Adopting the sibling's 3.3 V rail by implication** (its `f947de6` proposal,
  withdrawn by `0007` decision 1 at the pin): it would have imported an unbudgeted
  level conversion into the clock path.

All line references above are to `2AMLogic/sg13g2-dll` at `13aecff`, the merge of its
PR #8, except the one to this repo's own interface record.

[aib-recomp]: ../dll-interface.md#re-comparison-2026-11-13-381d989
[s-status]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/target-spec.md#L3-L4
[s-readme]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/README.md#L17-L18
[s-lock]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/target-spec.md#L20-L36
[s-r1]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/target-spec.md#L42
[s-r2]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/target-spec.md#L43
[s-r3]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/target-spec.md#L44
[s-r3n]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/target-spec.md#L58-L61
[s-r4]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/target-spec.md#L45
[s-r5]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/target-spec.md#L46
[s-r6]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/target-spec.md#L47
[s-r7]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/target-spec.md#L48
[s-r9]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/target-spec.md#L50
[s-r10]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/target-spec.md#L51
[s-jit]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/target-spec.md#L86-L95
[d7-d1]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0007-rail-1p2v-thin-oxide.md#L18
[d7-d2]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0007-rail-1p2v-thin-oxide.md#L19
[d7-d3]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0007-rail-1p2v-thin-oxide.md#L20
[d7-d4]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0007-rail-1p2v-thin-oxide.md#L21
[d7-d5]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0007-rail-1p2v-thin-oxide.md#L22
[d7-d6]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0007-rail-1p2v-thin-oxide.md#L23
[d7-d7]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0007-rail-1p2v-thin-oxide.md#L24
[d7-touch]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0007-rail-1p2v-thin-oxide.md#L63-L75
[d7-cld]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0007-rail-1p2v-thin-oxide.md#L95-L98
[d7-cle]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0007-rail-1p2v-thin-oxide.md#L99-L102
[d7-clg]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0007-rail-1p2v-thin-oxide.md#L103-L105
[d2-g1]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0002-consumer-requirements-aib.md#L25
[d2-g2fx]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0002-consumer-requirements-aib.md#L83-L86
[d2-g3]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0002-consumer-requirements-aib.md#L27
[d2-jit]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0002-consumer-requirements-aib.md#L99-L108
[d1-hist]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0001-spec-ratification.md#L21-L47
[d1-open]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0001-spec-ratification.md#L96-L99
[d4-lv]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0004-delay-cell-topology.md#L13-L14
[d4-range]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0004-delay-cell-topology.md#L40-L46
[d5-open]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0005-false-lock-exclusion.md#L8-L9
[d5-p3]: https://github.com/2AMLogic/sg13g2-dll/blob/13aecff077295b7e77e842bae527c2674f71f8a1/spec/decisions/0005-false-lock-exclusion.md#L32-L41
