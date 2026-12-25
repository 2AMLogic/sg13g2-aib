# DR-0037: the per-corner 7σ mismatch gate binds on a one-sided 95 % bound on sigma

**Status**: proposed, for ratification by the merge of the pull request that carries it
(DR-0001, issue #518). The builder does not ratify it.
**Numbering**: DR-0037. Checked at build time against `origin/main` @ `86a7260` and the open
pull requests: `0036` is held by #533, as `0019` is by #168, `0021` by #201 and `0033` by #188.
Evidence written under this number keeps it if the record is renumbered (DR-0031's rule).
**Rows**: T-15, T-16 (`SIM-MC`). **Amends**: DR-0035 section 4, its decision 4, in one respect
only: which reading of a corner's sigma window the per-corner gate binds. The limits, the
seeds, the sigma convention and the recorded evidence are not changed; DR-0035's text stands
as ratified.

## Context

DR-0035 decision 4 grades every PVT-FULL corner on the point estimates of its mean and sigma:
the corner passes when its µ ± 7s window lies inside the row's limits. Section 4 of that
record showed what 20 (T-15) and 40 (T-16) draws per corner can and cannot say. The standard
error of s is about 1/sqrt(2n), 11 % at n = 40, and at k = 7 that moves the 7σ edge by 6.9 ps
at T-16's binding corner under a one-sided 95 % chi-square upper bound on s, twice the row's
-3.37 ps margin. The verdict (T-16 unmet) held under either reading; the count of corners
that miss did not (2 on the point estimates, 19 under the bound). The four requests did not
declare the window to `klt sim`, so the binding grade was the script's alone, and the sibling
precedent runs the same gate at n = 1000 per corner (`gf180-gate-driver` DR-0025). Issue #518
asked for the re-run and left the choice of the binding reading to a decision record.

## Decision

1. **Per-corner draw counts: 200 on T-15 and 1000 on T-16.** The count is chosen so that the
   one-sided 95 % upper bound on a corner's sigma moves the 7σ edge by less than the margin
   the row grades, read from the previous record: T-16's -3.37 ps needs n above about 140, and
   1000 is the sibling precedent's count, at which the bound moves the edge by 1.0 ps (sigma
   x 1.0383); T-15's +19.83 ps is met at 200 (2.6 ps, sigma x 1.0904). The seeds are the
   recorded ones (4415 / 4420, controls 4416 / 4421), so each corner's first 20 or 40 draws
   are the 2026-12-05 record's draws. **Why those seeds:** the re-run then reproduces the
   record it supersedes before it extends it, and nothing was selected. It does: all 1800 T-16
   and 900 T-15 draws and all 1800 control draws are bit-identical to it.
2. **The window is declared to `klt sim`.** All four requests carry
   `monte_carlo.window_scope: "per_corner"` with `k_sigma: 7`, so `klt sim` grades every
   corner's window itself (`by_corner[].sigma_window`, `failing_corners`) and the nominal
   report's own status carries the gate: the T-16 report reads `fail` (the T-15 report still reads
   `pass_partial` at the top level, with measurement status `pass`), where the 2026-12-05
   reports read `pass_partial` with every window null. `gen_per_corner.py`
   cross-checks each native window and the failing-corner list against what it computes from
   the same draws and fails on disagreement, so the binding grade is no longer the script's
   alone.
3. **The gate binds on the one-sided bound.** A corner passes when
   `min(µ − lower limit, upper limit − µ) − k · s · f(n) ≥ 0`, with
   `f(n) = sqrt((n − 1) / chi2(0.05, n − 1))` the factor that puts s at its one-sided 95 %
   upper confidence bound. The point-estimate margin is reported beside it and is a
   diagnostic. **Why the bound:** at k = 7 the window is seven times as sensitive to s as a
   3σ window, s is below the population sigma at half of all corners by construction, and a
   gate that claims the population window fits should hold at the upper confidence limit of
   the one quantity it is uncertain about. **What the 40-draw record showed about the point
   estimates:** the two corners it named, `ss/1.080V/-40C` and `sf/1.080V/27C`, are +1.40 ps
   and +5.05 ps inside the gate at 1000 draws (their 40-draw sigmas were 19 % and 27 % high),
   and the two that bind at 1000 draws sat +0.17 ps and +1.83 ps inside it at 40. A failing
   set that is a sampling artifact cannot name the corner a fix must target. **The
   consequence for n:** under the bound, a corner whose point margin is positive but smaller
   than the bound's width misses at the bound, and more draws are the one thing that resolve
   it. That is the intended pressure: a borderline corner is settled by n, not by argument.
4. **Both readings are recorded.** `record.json` carries the point-estimate grade
   (`result.per_corner`) and the bound grade (`result.per_corner_bound`), and
   `gen_per_corner.py` checks both against the draws, so a later decision to bind the other
   reading re-reads the same evidence without a re-run. `result.status` and the item 6 gap
   requirement follow `result.per_corner_bound` when a record carries it, and the point
   estimates otherwise; `gen_per_corner.py` enforces that.

**Rejected:**

- *Keeping the point-estimate gate.* It is anti-conservative at k = 7 for the reasons in
  decision 3, and the 2026-12-05 and 2026-12-08 T-16 records disagree on which corners fail
  while agreeing on the verdict. A gate is only useful if the corners it names are the ones
  to fix.
- *Adding the mean's uncertainty, or a two-sided bound on s.* DR-0035 section 4 defines the
  bound as the one-sided chi-square bound on s and issue #518 asks for that one. The mean's
  term (t times s / sqrt(n), 0.22 ps at n = 1000) is a fifth of the sigma term and is listed
  under "What is not shown".
- *More than 1000 draws on T-16.* The bound's width falls as 1/sqrt(n) (0.79 ps at 2000), and
  the two binding corners miss by 1.18 ps and 0.68 ps on the point estimates, so no count up
  to several thousand changes the reading; the compute doubles for no change in the verdict.
- *Editing DR-0035 section 4 in place.* It is the ratified reading of a committed record; the
  records stay as they are and this record states the change against new evidence.

## Result

Both campaigns were re-run on the batch fleet on `main` at `86a7260` with the same benches,
cells and seeds as 2026-12-05 (the nominal bench closure is byte-identical; the control's
`edge_lane_deg.inc` differs in its header comment only), with klt 0.10.0 as client and runner
(the fleet's sim image pins 0.10.0 and refuses the repo's 0.9.0 client, `batch_runner_version_mismatch`,
#525), 0 errored draws in all four reports:

| | T-15 (`records/20261208T151641Z-t15/`) | T-16 (`records/20261208T151641Z-t16/`) |
|---|---|---|
| Draws | 45 corners x 200, 0 of 9000 outside ±60 ps, worst +21.9 ps | 45 corners x 1000, 0 of 45000 outside ±30 ps, worst +20.3 ps |
| Per-corner 7σ gate, point estimates | **pass**, 45 of 45. Binding corner `ss/1.080V/125C`, window -20.41 to +37.02 ps, margin +22.98 ps | **unmet** at 2 of 45. Binding corner `ss/1.080V/125C`, window -23.40 to +31.18 ps, margin -1.18 ps; `ss/1.080V/27C` -0.68 ps |
| Per-corner 7σ gate, one-sided 95 % bound on s | **pass**, 45 of 45; smallest margin +20.38 ps at `ss/1.080V/125C` | **unmet** at the same 2 corners: -2.22 ps and -1.67 ps; `ss/1.080V/-40C` sits +0.44 ps above the gate |
| `klt sim`'s own per-corner windows | 45 pass, 0 fail | 43 pass, 2 fail (the same two corners); report status `fail` |
| Pooled diagnostics | mean +2.2 ps, sigma 5.6 ps, sigma-to-spec 10.32 (lower bound 10.17) | mean +1.1 ps, sigma 3.6 ps, sigma-to-spec 7.94 (lower bound 7.88) |
| Control | **detected**: 900 of 900 outside ±60 ps; mean +134.1 ps, sigma 26.0 ps, range +81.8 to +212.4 ps | **detected**: 900 of 900 outside ±30 ps; mean -109.0 ps, sigma 17.8 ps, range -164.8 to -72.9 ps |
| Batch jobs | `klt-sim-d64cfcbd0a40`; control `klt-sim-62b74d8987b3` | `klt-sim-8c32bc57a402`, `-32293cf5bfd6`, `-1dd47c461cae`, `-a3f0323df188`, `-1c398c4b28b3`, `-4132a5b0ed53`; control `klt-sim-bff132f46449` |

T-15 passes and T-16 fails under either reading, so binding the bound changes no verdict. What
the re-run changes is the corner count and the corners: T-16's 2026-12-05 count (2 on the point
estimates, 19 under the bound, inside the uncertainty of a 40-draw sigma) is 2 under either
reading at 1000 draws, and the two are `ss/1.080V/125C` and `ss/1.080V/27C`, both at the 1.08 V
supply; `ss/1.080V/-40C` is third at +1.40 ps. The low-supply ss corners are where the 7σ edge
meets the +30 ps limit, as DR-0035 found; which of them is named is now a measurement rather
than a sampling artifact. The controls reproduce the 2026-12-05 controls draw for draw. The
per-corner tables are in [sim/mc/per_corner.md](../../sim/mc/per_corner.md). The 2026-12-05
records stay committed as append-only evidence.

## What is not shown

- The 7σ tail. µ ± 7s and its bound assume each corner's draws are normal out to 7σ. At 1000
  draws a corner's draws reach ±4.7 sigma (T-15: ±3.7 at 200). Per-corner Anderson-Darling
  rejects normality at 1 of 45 corners on each row, about what 5 % gives by chance, and cannot
  test the tail beyond the draws. The window is an extrapolation, not a measured 7σ tail, under
  either reading.
- The mean's uncertainty. The bound covers s only; the window edge also depends on µ, whose
  standard error is s / sqrt(n) (0.22 ps at a 95 % one-sided bound at n = 1000, a fifth of the
  sigma term here).
- Resistor and diode mismatch, process Monte Carlo and array coverage, as for DR-0035 (#524,
  #520); every result is pre-layout and on the nominal channel.
- Anything about the real 7σ population of these corners beyond 1000 draws: the two binding
  margins are -1.18 ps and -0.68 ps on the point estimates, within one bound width of zero.
- Which klt version the repo will pin. The records were made with 0.10.0 because the fleet
  runs it; `signoff/KLT_VERSION` is 0.9.0 until #525 is decided.
