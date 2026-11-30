# DR-0019: per-draw skew definition for the "14 sigma peak-to-peak" rows

**Status**: proposed; ratified by the merge of the pull request that carries it
(DR-0001, issue #136).
**Rows**: T-13, T-14, T-15, T-16. **Amends**: nothing. No spec row or limit changes.

## Context

The skew rows of `spec/target-spec.md` are **STAT** (DR-0013) and their bound is read at
"14 sigma peak-to-peak". The spec does not say how one Monte Carlo draw yields a skew number or
how a peak-to-peak line maps to a `target_sigma` in `klt yield`. `sim/mc/README.md` has carried
a reading ("Assumptions for ratification") since the T-15/T-16 records (`415a6f2`); this record
ratifies it, so T-13/T-14 and T-15/T-16 use one definition.

T-19 separately measures the receiver capture aperture (setup plus hold) against a
one-sided maximum of 150 ps; setup plus hold is an aperture width rather than a signed
two-edge crossing difference and is outside this record's scope.

## Decision

- **Per draw (ratified observable)**:
  - **Data-to-data rows (T-13, T-15)**: the **signed** difference of mid-rail (`0.5 * VDD`)
    crossing times in one transient, lane B falling minus lane A rising, launched together.
  - **Data-to-clock rows (T-14, T-16)**: the **signed** difference from the data pad's
    mid-rail (`0.5 * VDD`) crossing to the complementary clock pair's differential zero
    crossing (`V(clk) - V(clkb) = 0`), minus the imposed nominal centre-alignment offset
    (0.5 UI = 500 ps at 1 Gb/s), matching `sim/mc/tb_t14.cir` and `sim/mc/tb_t16.cir`.
- **Request limits and parameterization**: `klt yield` requests apply two-sided `+-bound`
  limits (T-13 `+-0.04 UI` / `+-40 ps`, T-14 `+-0.02 UI` / `+-20 ps`, T-15 `+-0.06 UI` /
  `+-60 ps`, T-16 `+-0.03 UI` / `+-30 ps` at 1 Gb/s) to the signed per-draw value with
  `target_sigma` set to 7 on each side (a 14-sigma two-sided span of `2 * bound`). How that
  two-sided `+-bound` span reconciles with the one-sided subtraction in `spec/target-spec.md`
  ("Timing budget") and DR-0006 for T-20 is not decided here and remains open for T-20 closure.
- **Population and provisional row dispositions**: `klt yield` evaluates a pooled 45-corner
  PVT-FULL distribution and reports a 95 % lower confidence bound on pooled sigma-to-spec,
  which `yield.json` and `measurements/row-evidence.json` record mechanically, as for T-10.
  Because the corners differ by deterministic mean shifts, pooling folds between-corner shift
  into variance and averages within-corner variances; it is **not** a worst-corner bound, and
  Anderson-Darling rejects normality on the pooled draws (so sigma distance is a scoring
  metric rather than a physical tail probability). Every row therefore also reports per-corner
  `(B - |mu_c|) / s_c` point estimates and the binding corner side by side in
  `sim/mc/per_corner.md` (T-13: pooled 6.08, lowest corner 12.02; T-14: pooled 5.75, lowest
  corner 5.03; T-15: pooled 10.91, lowest corner 13.69; T-16: pooled 8.67, lowest corner
  6.18 at `sf/1.080V/27C` from 40 draws without a per-corner confidence bound). **This record
  ratifies the signed per-draw observable and request parameterization only, and explicitly
  leaves the population acceptance criterion (pooled vs per-corner confidence gate) and final
  pass/fail closure dispositions of T-13 through T-16 provisional** pending a separate
  grading-population decision record.

## Rejected

- **Absolute value per draw**: hides the sign (a systematic offset and a symmetric spread look
  alike) and halves the tail the row names.
- **A single 14 sigma one-sided line on `+-bound`**: it would ask 14 sigma on each side (28
  sigma across `+-bound`) in `klt yield`; reconciliation with T-20's one-sided budget span is
  tracked separately rather than via asymmetric one-sided `klt yield` limits.
- **Ratifying pooled `klt yield` pass/fail as a worst-corner guarantee**: pooling can penalize
  a row whose corners all sit above 7 sigma individually (T-13) while hiding a binding corner
  below 7 sigma (T-16 at `sf/1.080V/27C`).

## Consequences

- T-13 (`sim/mc/records/20261112T080126Z-t13/`) and T-14 (`sim/mc/records/20261112T080126Z-t14/`)
  record historical pre-layout FAIL baselines under this observable on the pre-`e47bb80`
  `aib_pad_esd` cell (`XResd` `l=2u` before `e47bb80` shortened it to `l=1u`), carried on
  `scripts/ci/netlist_closure_allowlist.json` until #447 re-runs and re-cites both rows on the
  current pad cell. Those single-pair unloaded-pad MOS-mismatch benches (one edge-polarity
  pair) do not establish current-pad skew, channel-loaded near-side skew, the opposite DDR
  clock/data edge polarity, resistor/diode mismatch, or 20-wire TC array skew.
- T-15 (`sim/mc/records/20261123T093311Z-t15/`) and T-16 (`sim/mc/records/20261123T093311Z-t16/`)
  use the same observable on the current split cells (#398). T-15 exceeds 7 on both the
  pooled lower bound (10.4) and the lowest per-corner point estimate (13.69). T-16 meets the
  mechanical pooled `klt yield` score (8.67, lower bound 8.4) while its binding corner
  (`sf/1.080V/27C`) has a point estimate of 6.18; its recorded `pass` in `row-evidence.json`
  establishes only the pooled score and remains provisional until the population rule is
  ratified.
- When a subsequent decision record settles the PVT-FULL population confidence rule (or
  reconciles the T-20 budget span), `measurements/row-evidence.json` and any new requests
  update accordingly in a separate issue; no committed simulation record is edited.
