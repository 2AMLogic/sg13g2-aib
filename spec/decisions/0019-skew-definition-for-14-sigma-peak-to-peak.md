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
one-sided maximum of 150 ps.

## Decision

- **Per draw**, the skew is the **signed** difference of the mid-rail (50 %) crossing times of two
  edges in one transient: lane B minus lane A for the data-to-data rows (A rises, the complement
  lane B falls, launched together); for the data-to-clock rows, the data-to-clock delay minus
  the nominal centre alignment (0.5 UI).
- **Limits** are +-bound (T-13 +-0.04 UI, T-14 +-0.02 UI; T-15/T-16 as recorded), applied to the
  signed value.
- **Tail**: `target_sigma` 7 on each side, so the two-sided span is 14 sigma peak-to-peak. A row
  passes the gate when the `klt yield` lower confidence bound on sigma-to-spec is at least 7.
- **Population**: the 45-corner PVT-FULL grid is pooled for the recorded gate, as for T-10
  (`klt yield` reports a worst-case envelope, not a distribution anyone sampled). The pooled
  score is **not** a per-corner bound: the corners differ by a deterministic shift, so the
  pooled sigma mixes corner-mean spread into the mismatch spread. Every graded row therefore
  also records its **binding corner** and a per-corner sigma-to-spec (point estimate, no
  confidence bound) in `sim/mc/per_corner.md`, and the two readings are reported side by side.
  On the committed samples they disagree in both directions: T-13 pooled 6.08, lowest corner
  12.02; T-14 pooled 5.75, lowest corner 5.03; T-16 pooled 8.67, lowest corner 6.18
  (`sf/1.080V/27C`). Which reading decides a row's pass/fail is **open for the operator**: this
  record does not choose the per-corner gate, because that would turn the recorded T-16 pass
  into a fail and change the T-13 disposition, and no spec row or limit is moved here.
  Normality is rejected on the pooled draws, so a sigma distance is a scoring convention, not
  a tail probability.

## Rejected

- **Absolute value per draw**: hides the sign (a systematic offset and a symmetric spread look
  alike) and halves the tail the row names.
- **A single 14 sigma one-sided line**: it would ask 14 sigma of one side for a quantity whose
  limit is two-sided; 7 + 7 keeps each limit at the sigma `target_sigma` carries.

## Consequences

- T-13 and T-14 are measured with this definition (`sim/mc/records/*-t13`, `*-t14`).
- T-15 and T-16 were recorded under the same definition. Their per-corner reading is in
  `sim/mc/per_corner.md`; whether T-16 re-grades follows the population decision above.
- If the PO reads the line differently, the DR changes first, then the requests, and the
  affected rows re-run in a separate issue; no recorded result is edited.
