# DR-0035: the T-15 / T-16 negative controls seed the receiver pad node (1.5 pF)

**Status**: proposed, for ratification by the merge of PR #495 (DR-0001, issue #493).
**Numbering**: DR-0035. Checked at build time against `origin/main` @ `12f028b` and the open
pull requests: `0019` is held by #168, `0021` by the branch for #177, `0032` by #485 and
`0033` by #188. Evidence written under this number keeps it if the record is renumbered
(DR-0031's rule).
**Rows**: T-15, T-16 (`SIM-MC`). **Amends**: the seeded defect introduced in `415a6f2`
and spells out how DR-0013's statistical convention applies to these PVT-FULL rows.

## Context

The T-15 / T-16 Monte Carlo campaigns grade a signed skew with `target_sigma` 7 each side and
prove the bench can fail by running a negative control beside the nominal: a copy of the lane
with a seeded degradation, joined by `klt yield-samples` and graded by `klt yield`, whose
`detected` verdict needs the control's yield interval to separate from the nominal's. Since
`415a6f2` (2026-11-10) that degradation has been an extra 500 fF at `rxi`, the receiver input
node behind `XResd`. It detected on every campaign through 2026-11-23: +64.3 ps on T-15 with
663 of 900 draws outside, -65.5 ps on T-16 with 900 of 900.

PR #374 (DR-0031) gave the benches the implemented `aib_tx_data`, which drives PAD directly
instead of through a second `XResd`. On that bench the same control no longer detects. The
#435 re-run as reported in issue #493 (records `20261205T092659Z-t15` / `-t16`, on the
`3cb704eb` pad, not on `main`) read a control mean of +22.5 ps with 0 of 900 draws outside on
T-15 and -17.2 ps with 4 of 900 on T-16, both `not_detected`, while the nominal rows passed. A
control that does not detect cannot show the bench is sensitive to the degradation it is meant
to catch.

Both benches time the mid-rail crossing of the RX pad node `rxp`. A capacitor at `rxi` loads
that node only through `XResd` (about 165 Ω), and with the TX on PAD the pad is driven at a
few tens of ohms, so the pad sees a smaller and smaller share of a growing capacitor. A
capacitor on `rxp` loads the measured node directly.

## Decision

1. **The seeded defect of both controls is an extra 1.5 pF at the degraded lane's receiver
   pad node**: `Cdeg rxp 0 1.5p` in `lane_deg` (`sim/mc/edge_lane_deg.inc`). That is 2.5x the
   0.6 pF of distributed channel capacitance (0.20 pF/mm over 3 mm) and 15x the 0.1 pF far-end
   load the channel model declares at the receiver pin (T-24's 100 fF target,
   `spec/channel-model.md`), so it is a deliberately gross seeded defect, not a
   channel-scale or pin-scale one. The node is the one both benches measure, so
   the control is a lane-to-lane asymmetry of the quantity the rows grade.
   **Why a lumped capacitor and not a scaled mechanism.** The window convention is borrowed
   from `gf180-gate-driver` DR-0025, whose control instead scales the graded mechanism itself
   (`mismatch_scale: 2.5`, plus `mismatch_scale: 0` for determinism). That control does not
   depend on where the TX drives or which node is timed, so the TX-on-PAD rewiring could not
   have defeated it; the lumped C here did depend on it, and that is the defect this
   decision repairs. The lumped C is kept because it continues the 2026-11 control (`415a6f2`),
   gives a defect of explicit size at the measured node that one sweep can fix, and keeps the
   nominal requests unchanged. It is a choice of convenience, not a claim that it is the
   stronger design. The no-Monte-Carlo sizing sweep in §2 provides the deterministic
   reference for each bench. With both added capacitors at zero, the healthy skews are
   +2.586 ps (T-15) and +1.189 ps (T-16). Each shift in the table is relative to that
   bench's reference. Each setting ran once, so the sweep does not test zero spread
   across repeated draws with mismatch disabled as the sibling control does.
2. **The size comes from a sweep, fixed before the campaign.** The rule: the smallest sweep
   point at which both rows clear their limit by at least 2x at the sizing corner (mos_tt,
   1.20 V on every rail, 27 °C, no Monte Carlo). The sweep is
   `sim/mc/records/20261205T103000Z-ctl-sizing/` (batch jobs `klt-sim-1899b96ec670`,
   `klt-sim-65cdba018697`; klt 0.9.0, 0 errored units):

   | seeded node | extra capacitance | T-15 shift (limit ±60 ps) | T-16 shift (limit ±30 ps) |
   |---|---:|---:|---:|
   | `rxp` (adopted) | 0.25 pF | +21.0 ps | -17.9 ps |
   | `rxp` | 0.5 pF | +43.2 ps (0.72x) | -36.4 ps (1.21x) |
   | `rxp` | 1 pF | +85.9 ps (1.43x) | -73.3 ps (2.44x) |
   | `rxp` | **1.5 pF** | **+124.2 ps (2.07x)** | **-108.4 ps (3.61x)** |
   | `rxp` | 2 pF | +162.5 ps (2.71x) | -142.3 ps (4.74x) |
   | `rxp` | 4 pF | +320.9 ps (5.35x) | -278.2 ps (9.27x) |
   | `rxi` (the 2026-11 node) | 0.5 pF | +18.8 ps | -16.2 ps |
   | `rxi` | 2 pF | +27.6 ps | -23.5 ps |
   | `rxi` | 8 pF | +31.7 ps | -26.5 ps |

   Shift is the degraded lane's value minus the healthy lane at the same corner (+2.6 ps on
   T-15, +1.2 ps on T-16).
3. **The sweep is part of the bench.** `gen_mc.py` derives `tb_t15_ctl_sizing.cir` and
   `tb_t16_ctl_sizing.cir` from the two control decks and `edge_lane_deg.inc`, each change one
   anchored substitution, and writes the two sizing requests. An edit to the control lane or a
   control bench that is not carried into the sweep fails `gen_mc.py --check` in CI, so the
   committed sweep stays a sweep of the bench the controls run (the `tb_t10_ctl` pattern,
   #202).
4. **Apply the 7σ mismatch gate at every PVT-FULL corner.** For each corner, estimate
   its mean µ and sample standard deviation s (n−1) from that corner's nominal draws.
   The smaller of (µ − 7s) − lower limit and upper limit − (µ + 7s) is the window
   margin. Every corner needs a margin of at least zero. The smallest margin identifies
   the binding statistical corner. Report the observed draw extrema and control detection
   alongside the grade. The limits are ±60 ps for T-15 and ±30 ps for T-16 at 1 Gb/s.
   The requests enable per-instance mismatch only in the MOS sections. They select
   fixed resistor and diode sections at each process corner, and the reports mark
   resistor and diode mismatch as unconfirmed. The TX drives PAD through the
   `rppd` resistors `XRsp` and `XRsn`. The pad cells also contain `XResd` and
   protection diodes. Their local variation is absent from the estimated spread.
   In particular, T-15's +19.83 ps pair margin leaves the effect of that variation
   unquantified (#524).
   T-10 reports a per-corner mean ± 3σ window (`sim/mc/README.md`, `per_corner.md`),
   but its row status came from the pooled `klt yield` σ-to-spec; making the per-corner
   window binding is new in this decision.
   The binding grade is **computed by `sim/mc/gen_per_corner.py`** (`check_skew_grade`, run in
   CI against the committed reports), not by `klt sim`: the four requests do not declare
   `monte_carlo.window_scope: "per_corner"` with `k_sigma`, so every
   `by_corner[].sigma_window` in the four archived reports is null. Their coverage
   lists `target_sigma` as an unrecognized limit key. Both nominal reports read
   `pass_partial`. Both control reports read `fail` because their draws exceed the
   skew limits. The separate `klt yield` verdict for each control is `detected`.
   Issue #518 tracks a re-run with native per-corner windows.
   **The 7σ edge is an extrapolation under an assumed Gaussian tail.** µ ± 7s and its
   chi-square bound both assume each corner's draws are normal out to 7σ, while 20 to 40
   draws span only about ±2.5σ and cannot test the tail. The pooled normality reading of the
   T-15 record is `rejected` (pooled draws mix corner means, so that reading says little about
   a single corner). `gen_per_corner.py` therefore reports a per-corner Anderson-Darling
   statistic A*² (mean and σ estimated, 5 % critical value 0.752) beside every window in
   `per_corner.md`: it rejects normality at 1 of 45 corners on T-15 and 3 of 45 on T-16, about
   what 5 % would give by chance, so the corner-level Gaussian reading is not contradicted,
   and T-15's pass stands on it. It does not and cannot validate the 7σ tail itself.
   **The point estimates from 20 (T-15) or 40 (T-16) draws per corner determine the grade.**
   The one-sided bound below reports sampling uncertainty. At n = 40 the standard error
   of s is about 11 %, so the 7σ edge is uncertain by about ±3.4 ps, as large as
   T-16's whole −3.37 ps margin. Under a one-sided 95 % chi-square upper bound on s
   (`gen_per_corner.py` prints it), T-15 still passes at every corner (smallest margin
   +7.68 ps), and T-16 misses at 19 of 45 corners, a 20th within 0.6 ps of the gate. The
   verdict that T-16's gate is unmet holds under either reading; **the count of corners that
   miss does not**, so no corner is named as the gap and the point-estimate count is a
   diagnostic. The sibling precedent runs this gate natively at n = 1000 per corner for k = 3
   (`gf180-gate-driver` DR-0025, `7bab92cd`); this repo has none at k = 7 with n = 20 to 40,
   which is why the bound is shown and #518 asks for a larger n per corner.
   A pooled distribution mixes changes in the PVT means with local mismatch, so its
   capability score and confidence interval are diagnostic. The corner windows are
   sample estimates. The observed draw counts and the pooled confidence interval each
   describe their own sample and scope.

**Rejected:**

- *A larger capacitor at `rxi`.* Its shift converges instead of growing: +31.7 ps on T-15 at
  8 pF, 16x the 2026-11 size and still inside the limit. At the sizing corner no size up to
  8 pF detects (no other corner was swept at `rxi`), which is why the node changed and not just
  the value.
- *A weaker driver on the degraded lane.* Not rejected as out of scope: `lane` instantiates
  `aib_tx_data` under the same `mos_*_mismatch` models, so TX-side asymmetry is inside what
  T-15 / T-16 grade, and a control lane is bench apparatus, not a design claim. It is not
  chosen because the passive load on the timed node is the one defect whose size could be
  swept and fixed before the campaign with a single knob that does not depend on the driver
  model, and it is the same family as the 2026-11 control it replaces. A driver-strength
  control remains a valid second control; this record does not add one.
- *Moving the measurement to `rxi`.* It would redefine the nominal rows, which are not this
  decision's to change.

## Result

Both campaigns were re-run on the batch fleet at the committed seeds and counts (T-15: 20
draws x 45 corners, seeds 4415 / 4416; T-16: 40 and 20 draws x 45 corners, seeds 4420 /
4421), on `main` at `12f028b`: the DR-0034 pad (`aib_pad_esd.spice` `415582ef`, `XDp1` and
`XDp2` = `diodevdd_2kv`), the implemented TX on PAD, 0 errored draws in all four reports,
runner klt 0.9.0.

| | T-15 (`records/20261205T103200Z-t15/`) | T-16 (`records/20261205T103200Z-t16/`) |
|---|---|---|
| Nominal draws | 0 of 900 outside ±60 ps, worst +17.0 ps | 0 of 1800 outside ±30 ps, worst +13.3 ps |
| Per-corner 7σ gate | **pass**, 45 of 45 corners. Binding corner `ss/1.080V/125C`, upper edge +40.17 ps, margin +19.83 ps | **unmet** at the point estimates (point-estimate binding corner `ss/1.080V/-40C`, upper edge +33.37 ps, margin −3.37 ps, 6.20σ to spec; that margin is inside the ±3.4 ps uncertainty of the edge, and 19 of 45 corners miss at a one-sided 95 % bound on s, §4) |
| Pooled diagnostics | mean +2.0 ps, sigma 5.6 ps, sigma-to-spec 10.37 (lower bound 9.88) | mean +1.2 ps, sigma 3.7 ps, sigma-to-spec 7.69 (lower bound 7.43) |
| Control | **detected**: 900 of 900 draws outside ±60 ps; mean +134.1 ps, sigma 26.0 ps, range +81.8 to +212.4 ps | **detected**: 900 of 900 draws outside ±30 ps; mean -109.0 ps, sigma 17.8 ps, range -164.8 to -72.9 ps |
| Corner with the smallest absolute control mean | `ff/1.320V/-40C`, mean +85.3 ps (1.42x) | `ff/1.320V/-40C`, mean -78.6 ps (2.62x) |
| Corner with the largest absolute control mean | `ss/1.080V/125C`, mean +202.7 ps | `ss/1.080V/125C`, mean -150.6 ps |
| Batch jobs | `klt-sim-115634f82117`, `-e3550ade212a`, `-f0c417e165ae`; control `-2f93890d6e44`, `-7a7efc12421e`, `-fe039301f8e1` | `klt-sim-02b89437717a`, `-498a7513d0f6`, `-56e324f8b763`, `-57cf9a73483a`, `-6a8c7315e7d0`, `-7e31c0f24bf3`; control `-5d6a150b4af2`, `-e00f3235b74d`, `-f94984e82be3` |

The margin holds over the grid: every control draw at every corner is outside its limit, and
the corner with the smallest absolute control mean still clears it by 1.42x (T-15) and 2.62x (T-16) on its mean.
The two corner rows rank corners by the absolute control mean, not by the shift defined above
(degraded minus healthy at the same corner). The `least_shifted_*` and `most_shifted_*` keys of
the two `record.json` files carry the same ranking. Ranked by T-16 shift, the largest is
`ss/1.080V/27C` (-155.0 ps, against -154.2 ps at 125 C); T-15's extrema do not move.

Against the 2026-11-23 records (antenna-diode pad, TX behind a second `XResd`: T-15 mean
-1.3 ps / sigma 5.4 ps, T-16 -0.3 ps / 3.4 ps) both nominal means stay within their limits (T-15 -1.3 to +2.0 ps, T-16 -0.3 to +1.2 ps) and T-16's
sigma-to-spec lower bound moved from 8.38 to 7.43. Four inputs changed at once between the
two campaigns (the pad diode, `XResd`, the TX connection and `XDp2`), so the comparison cannot
say which moved it. The T-16 SIM-MC signoff gap records the unmet per-corner gate and
points at #518. See [the generated per-corner results](../../sim/mc/per_corner.md).

**T-13 / T-14: connectivity only** (issue #493, item 3). Their controls (#136, PR #168,
decks at `ed250dc`) seed 2 pF on the measured TX pad node itself, with no resistor between the
seeded node and the timed one; that placement was checked in the decks and is all this record
claims for them. A single-corner direct-drive probe was run locally while this decision was
written, but it was not recorded and is not committed evidence, so no shift value from it is
quoted here. Whether those controls detect on the current wiring is left to their own
campaigns (#136, #447), and this record carries no change into either.

## What is not shown

- What `detected` covers. The seeded defect is a passive load on the timed node, so a
  `detected` control shows the bench catches a lane-to-lane *load* asymmetry at `rxp`. It does
  not show the bench catches the threshold, device or driver mismatch the rows grade, and it
  does not by itself bound the smallest such mismatch the nominal gate would miss.
- The smallest defect either bench detects. The `rxp` sweep runs from 0.25 pF to 4 pF, and
  1.5 pF is the first sampled point that meets the joint 2x rule; the sweep only brackets the
  threshold between 1 pF and 1.5 pF and runs no step between them.
- Any behaviour of the real receiver input node beyond the sweep: `rxi` is where the
  receiver's own loading sits, and this record says only that, at the sizing corner and up to
  8 pF, an `rxi` capacitor behind `XResd` did not detect.
- The channel R/C spread (the campaigns run the nominal channel only, as before) and any
  post-layout leg. Every T-15 / T-16 result here is a simulation on the nominal 3 mm channel
  model; AIB 1.2 §2.1.3.3 Table 7 (tDS 0.06 UI, tDCS 0.03 UI at the far-side input) is the
  interface benchmark, and no measured per-corner 7σ pad-skew value for a named part was
  found to compare against.
- Array coverage of T-15. The bench times one falling lane against one rising lane, so the
  +19.83 ps margin describes that pair; it is not shown how the pair statistic bounds skew
  across the 20-lane array and the other edge combinations. Tracked in #520.
- Process Monte Carlo. The requests vary mismatch at five fixed process corners, not process
  variation, which item 6 of the evidence tiers also asks for. Tracked in #520.
- Resistor and diode mismatch, for both T-15 and T-16. The requests enable per-instance
  mismatch in the MOS sections only, so local variation of `XRsp`, `XRsn`, `XResd` and the pad
  diodes is absent from the graded spread (§4). Tracked in #524.
