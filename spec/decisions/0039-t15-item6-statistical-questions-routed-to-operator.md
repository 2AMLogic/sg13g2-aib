# DR-0039: T-15 item 6 — off-typical process sigma, the MOS sampling scale and the frozen pmos `muew` are stated and routed to the operator

**Status**: proposed, for ratification by the merge of the pull request that carries it
(DR-0001; a partial increment of issue #542). The builder does not ratify it. It decides
none of the three questions. Each is stated with its finding, what is measured, what is
not, and its route, and the route is filed as one ranked decision for the operator in
[#542](https://github.com/2AMLogic/sg13g2-aib/issues/542). **That ruling is pending as
this record is written**, so the record does not say which option was taken; an addendum
will.
**Numbering**: DR-0039. Checked at build time against `origin/main` @ `2c19235` (latest
record `0038`, merged) and the open pull requests #527, #496, #201 and #107, none of which
adds a record: `0039` is free. Evidence written under this number keeps it if the record
is renumbered (DR-0031's rule).
**Rows**: T-15 (`SIM-MC`). **Amends**: nothing. No Target, Fallback or Stretch cell moves,
no limit is relaxed and no recorded result changes. **No sigma, tolerance or threshold is
introduced**: every figure below is quoted from DR-0038, read from the pinned library, or
a commit identifier. **Relates to**: DR-0038 (decision 2, carried forward unchanged),
DR-0037, DR-0013.

## Context

DR-0038 decision 2 declared process sigma off typical mean not covered, because PDK
`v0.3.0` does not define it. It also recorded two properties of the typical-mean process
Monte Carlo that the T-15 figures inherit: ngspice samples each MOS process parameter at
|`_norm`|·`a` rather than at the library's stated `a`, and a malformed `gauss(` call
freezes pmos `muew` at nominal. It named #542 as the owner of the off-typical sigma and
of both caveats. This record is that owner's statement.

No simulation was run for it. The library facts were re-read on 2026-12-10 in the pinned
install (`.fetched-version` 0.3.0), whose `sg13g2_moslv_stat.lib`, `cornerMOSlv.lib`,
`cornerRES.lib` and `cornerDIO.lib` are byte-identical to tag `v0.3.0` of
`IHP-GmbH/IHP-Open-PDK` (commit `5cccb161`). The ratios DR-0038 quotes reproduce from
`sg13g2_moslv_stat.lib` and `cornerMOSlv.lib` by arithmetic. Every measured figure is
DR-0038's, from its two committed probes and the two #520 records.

## Decision

1. **Off-typical process sigma is unevidenceable under the pinned PDK. The operator rules
   whether to accept the declared gap or seek evidence from the PDK maintainers.**
   - *Finding* (DR-0038 decision 2, unchanged). The PDK defines one process distribution,
     about the typical mean (`mos_tt_stat`, `res_typ_stat`, `dio_tt_stat`).
     `cornerMOSlv.lib` labels `ss` worst case and `ff` best case and says to use only the
     typical mean file for Monte Carlo. The fixed corners are correlated parameter sets at
     no fixed multiple of `a` from tt, not sigma points. No process distribution centred
     at another corner is defined.
   - *Measured.* The typical-mean process run: nine sample standard deviations, 1.54 to
     2.90 ps at 100 draws per point. The four-lane mismatch statistics at all 45 corners.
     From these, the **break-even thresholds**: a process sigma at a fixed corner would
     have to reach **5.81 ps** or **2.16x** the typical-mean value at the same supply and
     temperature before any pair's 7σ margin is consumed, or **3.78 ps** and **1.30x**
     with the mismatch sigma at its one-sided 95 % upper bound. These tolerances assume
     independent, additive contributions from global process variation and per-instance
     mismatch to pair skew at a fixed mean. Their variances add under that assumption.
     Correlation adds twice their covariance to the skew variance and changes the
     break-even threshold.
     The **1.30x** ratio divides the **3.78 ps** rise/rise tolerance at `ss`, 1.080 V,
     −40 °C by **2.90 ps** from the `tt` fall-minus-rise process bench at the same
     supply and temperature. That denominator is an opposite-edge proxy. With
     per-instance mismatch disabled in that bench, a shared process shift cancels in
     the skew between identical same-edge lanes. The thresholds quantify how much
     margin an unknown off-typical process sigma could consume.
   - *Unmeasured.* The process sigma at `ss`, `ff`, `sf` or `fs` in any form, and so
     whether the tolerance covers it. The proxy for how spread changes between
     corners, the ss/tt per-instance mismatch-sigma ratio, runs 0.92 to 1.52 for
     rise/rise. The 1.30x tolerance lies inside that range, so the proxy does not
     settle the question.
   - *Route.* Operator ruling, filed on #542. The operator may accept the limitation
     and close #542 with the declared gap still blocking T1 signoff. Grading T-15
     item 6 as met requires qualifying evidence against the ratified claim. The
     evidence route requires input from the PDK maintainers. DR-0038 rejects deriving
     the missing sigma by re-centring or scaling the pinned distribution.

2. **The MOS sampling scale is recorded as a property of the model as ngspice samples
   it. Whether the PDK intends it is unanswered and is put to its maintainers.**
   - *Finding* (DR-0038 decision 2, unchanged). `sg13g2_moslv_stat.lib` writes every
     process parameter as `gauss(<p>_norm, a, num_sigmas)`, and ngspice's `gauss` applies
     `a` relative to the nominal, so the sampled spread is |`_norm`|·`a`. The tt `_norm`
     is not 1 for 11 of the 17 lv-nmos parameters and 9 of the 17 lv-pmos ones. Summed in
     quadrature over each device's parameters (an unweighted parameter RSS, not a delay
     sensitivity) the sampled-to-stated ratio is 1.56 for pmos and 0.96 for nmos. pmos
     `dphibw` (`a` 1.4858, `_norm` −1.58) is about 96 % of the sampled pmos sum, pmos
     `ctl` has the largest |`_norm`| (1.957) at about 2.4 % of it, and the smallest pmos
     scaling is `thesatl` (0.551). The two ratios reproduce from the pinned files as
     1.56209 and 0.95710.
   - *Library observations, read on 2026-12-10.* Neither says what the PDK intends.
     - The library's own notes pull two ways. `sg13g2_moslv_stat.lib` says *values are
       one-sigma deviations (1/3 of min-max)*, which reads `a` as an absolute deviation.
       `cornerMOSlv.lib` says *default of all parameters should be 1.0* and *deviations
       from 1.0 are used to fit statistical results*, which makes `_norm` a fitted
       nominal. No file says whether a spread proportional to that nominal is meant.
     - The PDK ships the same statistical section twice, and the two copies disagree.
       `libs.tech/xyce/models/` carries the same `mos_tt_stat` section, and its two files
       repeat the nmos values for all 17 pmos parameters, deviations and nominals alike,
       where the ngspice copy has separate pmos values for 11 of them. So the PDK's
       stated pmos `a` is not one number. No record in this repo reads the Xyce copy;
       every record uses ngspice.
   - *Measured.* `sim/mc/probe_gauss_semantics.cir` (DR-0038: seeded, ngspice-47, 2000
     draws at nominal 2.0 and `a` 0.1): `gauss` σ 0.197, `agauss` σ 0.100. The 1.54 to
     2.90 ps spread is the model as ngspice samples it, which is what the Monte Carlo
     records. No net direction is claimed for it.
   - *Unmeasured.* Whether the scaling is intended; what the spread would be at the
     stated `a`; and any net effect of the difference on lane skew.
   - *Route.* A question for the PDK maintainers, carried in the same decision: the
     operator rules whether anyone asks. Until it is answered, every T-15 figure that uses
     MOS process parameters keeps the DR-0038 caveat, and no record is rescaled.

3. **The frozen pmos `muew` is a defect of the pinned release that is already corrected
   upstream. Its timing effect stays unmeasured while the pin is `v0.3.0`.**
   - *Finding* (DR-0038 decision 2, unchanged). `sg13g2_moslv_stat.lib:63` writes pmos
     `muew` as `gauss(sg13g2_lv_pmos_muew_norm, 0.0235  num_sigmas)`, without the comma
     the other 33 `gauss(` calls in the file carry, and ngspice reads the two-argument
     form as a frozen value. It is the only non-3-argument `gauss(` in the six pinned
     ngspice `*stat*.lib` files. The `-proc` record selects `mos_tt_stat`, the only
     tracked request that does, so there `muew` is held at its nominal (1.0520). The
     `-arr` record varies `mos_<corner>_mismatch`, which include no `*stat*.lib`: `muew`
     is not drawn there and takes its fixed corner value.
   - *New fact, read on 2026-12-10 from `IHP-GmbH/IHP-Open-PDK`; not installed and not
     simulated here.* At tag `v.0.4.0` (commit `266cbed6`, released 2026-11-19) and on
     `main` (`e73adb40`), line 63 of
     `ihp-sg13g2/libs.tech/ngspice/models/sg13g2_moslv_stat.lib` carries the comma, and
     that line is the file's only change from `v0.3.0`. The defect needs no upstream
     report: it is fixed in a release this repo does not pin.
   - *Measured.* Two DC source values (`sim/mc/probe_muew_frozen.cir`, seeded, ngspice-47,
     2000 draws): σ 3.4e-14 about 1.0520 for the line as shipped, against σ ≈ 0.025 (the
     expected 0.0247) for the well-formed form. Setting the sampled pmos `muew` variance
     to zero moves the unweighted pmos parameter-RSS ratio from 1.56209 to 1.56201.
   - *Unmeasured.* The sign and size of any change in lane skew or the 7σ margin. The
     probe is not a timing measurement. No direction is claimed for the T-15 margins, and
     the "margins read high" claim in #542's scope note 2 stays withdrawn, as the
     curation recorded. A paired timing comparison would measure it, and this issue runs
     none: a locally corrected line is a model the PDK does not ship (DR-0038).
   - *Route.* A declared caveat on the typical-mean record for as long as the pin is
     `v0.3.0`. Picking up the fix is a PDK pin bump, which is not a one-line change (next
     decision). The pin is the operator's decision and is an option in the same ranked
     decision.

4. **What the newest release changes, and what it does not.** `v.0.4.0` leaves the first
   two questions where they were. Its `cornerMOSlv.lib` is byte-identical to the pinned
   file, so `mos_tt_stat` is still the only `_stat` section, and its
   `sg13g2_moslv_stat.lib` differs only at line 63, so every `gauss` call and `a` value
   is unchanged. The resistors' statistical section is still the typical one, renamed
   `res_stat`. The Xyce copies are byte-identical to the pinned ones. So a pin bump would
   sample `muew` and change nothing else about decisions 1 and 2. It would also move files
   that `sim/pdk.json` says every committed record was generated against:
   `sg13g2_moslv_mod.lib`, `sg13g2_moslv_mod_mismatch.lib`, `resistors_stat.lib` and
   `cornerRES.lib`, where the `res_typ_stat` section the `-proc` request selects is
   `res_stat`.

5. **The T-15 gap names this record and says the route is pending.** `spec_rows."6.analog"`
   T-15 keeps the `Item 6 statistical coverage open` prefix that `sim/mc/gen_per_corner.py`
   reads (`check_skew_grade`). Its process-sigma clause now cites DR-0039 for the three
   questions and says their route is pending the operator's ruling on #542. The row still
   cites nothing under item 6: a row cannot both cite evidence and declare a gap. The
   follow-up addendum records the ruling and updates the gap text. The grade stays
   unmet while the gap stands. `signoff/README.md` and `sim/mc/README.md` point here
   where they name #542.

## Alternatives rejected

- **Deriving an off-typical sigma**: from the `ss`/`ff` spread, by re-centring the PDK's
  `gauss` calls, or by scaling the typical-mean sigma by a chosen factor. DR-0038
  rejected all three. The corners are not sigma points and nothing in the PDK supports a
  factor.
- **Reading the tolerance as a result.** The 1.30x tolerance lies inside its own proxy
  range, so the records cannot show that it holds.
- **Correcting the `muew` line or the `gauss` calls in a local copy and recording the
  run.** DR-0038: the result would be a simulation of a model the PDK does not ship. The
  corrected line exists upstream, so recording it belongs with a pin bump, not with a
  local edit.
- **Reporting the `muew` line upstream**, as #542's curation proposed. It is already
  corrected in `v.0.4.0`; the open choice is the pin, not a bug report.
- **Three operator decisions, one per question.** They share one axis, whether item 6
  waits on the PDK and for what, and one hold covers one decision: a second ruling on
  the same issue would lift the first.
- **Ending #542 on the pull request that carries this record.** The issue holds the
  pending decision, and ending it there would take the ruling off the open queue. The
  pull request is a partial increment; the issue stays open until the ruling is recorded.

## Result

None. This record adds no measurement and changes no figure.

## What this record does not show

- The process sigma at `ss`, `ff`, `sf` or `fs` in any form (as DR-0038).
- Whether the PDK intends the |`_norm`| sampling scale, or what the T-15 spread would be
  at the stated `a`.
- The sign or size of the frozen `muew` effect on lane skew or the 7σ margin.
- The operator's choice. The decision on #542 is pending; an addendum will state it.
- Anything simulated under PDK `v.0.4.0`. Its files were read, not run.

## Effects on other work

- #541 (the extracted column-skew bench) and #524 (resistor and diode mismatch) are not
  touched, and DR-0038 decision 1 stands as it is.
- For #524 only: `v.0.4.0` also ships a `res_stat_mismatch` section beside the renamed
  `res_stat`. Whether it provides the resistor mismatch #524 asks for was not traced.

## Addendum 2026-12-10, written at `main` `70ec627`: the operator ruled for option `a`; the three caveats are declared signoff gaps

Everything above stays as written. It was written while the ruling was pending, as the header
says: the header, decision 5 and "What this record does not show" call the ruling pending, and
the *Route* of each of decisions 1 to 3 was open. This addendum supersedes those statements
and nothing else. It takes no new decision, adds no measurement and changes no figure.
**Status**: proposed, for ratification by the merge of the pull request that carries it
(DR-0001). PR #547 (merge `cf226bb`) has landed this record with the gap text decision 5
describes.

### The ruling

The operator ruled on 2026-12-10, in an attended `/fleet:decide` round `20261210-r35`
(question `r35-q31`), for **option `a`**. The ruling, as
[recorded on #542](https://github.com/2AMLogic/sg13g2-aib/issues/542#issuecomment-7599606682):

> **Ruling (`a`)**: Accept the three `T-15` item 6 statistical caveats under PDK `v0.3.0`
> (missing off-typical process sigma, `|_norm|*a` MOS deviation scaling, and frozen `pmos`
> `muew`) as declared signoff gaps in `DR-0039` and `signoff/block-manifest.json` (preserving
> the `Item 6 statistical coverage open` prefix and `DR-0038` tolerances; any `v0.4.0` PDK pin
> bump is a separate decision/issue).

The [resolution record](https://github.com/2AMLogic/sg13g2-aib/issues/542#issuecomment-7599611502)
beside it binds the ruling to the decision and the proposal scope as filed, with effect
`proceed`. The decision was filed on #542 as three ranked options, `a` recommended:

1. **`a`. Accept as declared under PDK v0.3.0; #542 ends on the ruling and any pin bump is a
   separate decision.** Chosen.
2. **`b`. Hold T-15 item 6 open pending PDK-maintainer evidence.** Ruled against.
3. **`c`. Move the PDK pin to v.0.4.0 and re-run the T-15 process Monte Carlo before
   deciding.** Ruled against.

What the ruling gives up, in the filed options' own terms: `b` was the only route that could
replace the declaration with data, at the cost of a wait on an outside party with no deadline;
`c` would have sampled `muew` on a shipped model, but it says nothing about the off-typical
sigma or the intended scale, and it moves model files every committed record was generated
against.

### What the ruling settles

1. **Off-typical process sigma (decision 1): a declared gap, not waited on.** The PDK defines
   no process distribution about a fixed corner, so the sigma at `ss`, `ff`, `sf` or `fs` is
   unevidenceable under `v0.3.0` and **stays unmeasured**. The evidence route, input from the
   PDK maintainers, was option `b`, so nobody asks on this issue's behalf. DR-0038's
   **break-even tolerances are unchanged and are quoted, not measured**: a process sigma at a
   fixed corner would have to reach **5.81 ps** or **2.16x** the typical-mean value at the same
   supply and temperature before any pair's 7σ margin is consumed, or **3.78 ps** and
   **1.30x** with the mismatch sigma at its one-sided 95 % upper bound. They say how much
   margin an unknown sigma could consume. They are not a value for it: the 1.30x tolerance
   still lies inside its own proxy range of 0.92 to 1.52, so no record shows that it holds.
2. **The MOS sampling scale (decision 2): a caveat that stays on the record.** Every T-15
   figure that uses MOS process parameters keeps the DR-0038 caveat. ngspice samples at
   |`_norm`|·`a`, the 1.54 to 2.90 ps spread is the model as ngspice samples it, and no net
   direction is claimed. Whether the PDK intends the scale **remains unanswered**: the option
   under which a maintainer would have been asked was ruled against. No record is rescaled.
3. **The frozen pmos `muew` (decision 3): a declared caveat, and the pin does not move.** It
   stays a caveat on the typical-mean record for as long as the pin is `v0.3.0`. Option `c`
   was ruled against, and the ruling makes a `v.0.4.0` pin bump a separate decision, raised as
   its own issue if wanted. #558 now tracks it, so the T-15 gap names an open issue; filing it
   does not move the pin. The sign and size of the effect on lane skew or
   the 7σ margin **remain unmeasured**, and no direction is claimed.

### Effect on the T-15 gap and the sign-off

- The process-sigma clause of the T-15 gap in `signoff/block-manifest.json`
  (`spec_rows."6.analog"`) states the ruling, quotes DR-0038's tolerances as tolerances and
  cites this addendum. The `Item 6 statistical coverage open` prefix is unchanged, and the row
  still cites nothing under item 6.
- The grade does not move: `6.analog` reads `unmet` / `check_failed` before and after, in the
  record regenerated with the pinned grader (`signoff/KLT_VERSION`, 0.10.0). Declared gaps
  keep blocking T1 signoff, as decision 1's route said: #542 ends on the ruling, the gap does
  not.
- Layout-dependent column skew (DR-0038 decision 1) is not part of the ruling and stays
  declared.
- DR-0038 decisions 2 and 3 name #542 as the owner and the open tracker of these questions,
  and the two READMEs did the same. The ruling is recorded, so #542 has no open work left.
  `signoff/README.md` and `sim/mc/README.md` now say so and point here.

### What the addendum does not change

No sigma, tolerance or threshold is introduced: every measured figure above is DR-0038's,
repeated from decision 1, and the rest are commit identifiers and the grader version. No
Target, Fallback or Stretch cell moves. No recorded result is edited, the two #520 records
and the two probes included. Nothing was simulated, and no PDK file was changed or installed.

### What this record still does not show

- The process sigma at `ss`, `ff`, `sf` or `fs` in any form, and whether the tolerances cover
  it.
- Whether the PDK intends the |`_norm`|·`a` sampling scale, or what the T-15 spread would be
  at the stated `a`.
- The sign or size of the frozen `muew` effect on lane skew or the 7σ margin.
- Anything simulated under PDK `v.0.4.0`.
