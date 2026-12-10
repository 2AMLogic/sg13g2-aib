# DR-0038: T-15 item 6 coverage — layout-dependent column skew and process sigma off typical mean are declared not covered, with their reasons

**Status**: proposed, for ratification by the merge of the pull request that carries it
(DR-0001, issue #535). The builder does not ratify it.
**Numbering**: DR-0038. Checked against `origin/main` @ `97c201e` (latest record `0037`; `0036`
and `0037` are merged) and the open pull requests: `0021` is held by #201 (`0019` is merged).
`0038` is free. Evidence written under this number keeps it if the record is renumbered
(DR-0031's rule).
**Rows**: T-15 (`SIM-MC`). **Amends**: nothing. No Target, Fallback or Stretch cell moves, no
limit is relaxed and no recorded result changes. **Relates to**: DR-0013 (the STAT rows),
DR-0010 (skew is verified on the extracted layout), DR-0035 (the per-corner 7σ gate).

## Context

Issue #520 recorded process Monte Carlo at typical mean over 9 PVT points
(`sim/mc/records/20261208T144647Z-t15-proc/`) and the four edge combinations on four independent
lanes over the 45-corner grid (`sim/mc/records/20261208T144647Z-t15-arr/`), and bounded a 20-lane
array by the pair statistic **under stated assumptions**: independent, identically distributed
lanes on ideal rails. That left two parts of item 6's T-15 coverage unquantified, and #535 asks
for a record that covers each or a stated reason it cannot be covered. This record is the stated
reason for both. It does not claim either effect is small. It says why neither has a number
today, what bounds what, and which issue owns the route to a number.

## Decision

1. **Layout-dependent skew across the physical 20-lane column is not covered; the manifest keeps
   declaring it, behind #226; the extracted bench is tracked by #541.** No extracted netlist of this block has ever been simulated: under
   the pinned grader (`signoff/KLT_VERSION` 0.9.0) every extracted leg of every top stops at
   netlist load, because `klt pex` writes the pad/ESD antenna diode as a `D` card that the SG13G2
   PDK defines only as a `.subckt` (`layout/pex/README.md`, defect 2; reproduced in
   `layout/pex/records/20261113T130846Z/`). Three things stand between that and a recorded
   column-skew number, and none is this record's to do (all checked 2026-12-08):
   - **The pin.** The defect is fixed upstream (klayout-tools PR 5506, merged 2026-11-16,
     `de3904cf`) and the fix is in release 0.10.0 (on PyPI since 2026-12-05); the
     one-extracted-`--top` limit that kept a link bench from existing is lifted in the same
     release (PR 5523, `05f70e2a`). The repo still pins 0.9.0. Moving the pin re-baselines the
     committed signoff outputs (the `sg13g2` deck hash changes in 0.10.0) and is an open operator
     decision (#525).
   - **The extracted leg.** #226 owns submitting the committed 45-corner requests and recording
     `delta[]` once a pinned grader can simulate an sg13g2 extraction; its criterion 6 keeps the
     two link families, `channel-eye` among them (which carries T-15), as declared gaps.
   - **The column campaign.** T-15's bench is a link bench (TX, channel and RX in one netlist),
     so a layout-dependent T-15 needs both ends extracted at several column positions with the
     lanes sharing the extracted rail, and the pad nets declared `--critical-net` so lateral
     coupling between neighbours at the 55 µm pitch is modelled (`layout/pex/README.md`,
     "Extraction model and what the numbers would and would not include"). That bench does not
     exist; committing one now, with nothing to validate it against, would be scaffolding
     presented as work.

   What the committed layout already says, and what it does not: the column **geometry** is
   mirror-symmetric about its centre (slot k and slot 23−k) and every non-clock slot holds the
   same unit cell at the same parity, verified layer by layer by `layout/check_io_column.py`
   (`layout/README.md`), so no *drawn* gradient runs along the on-cell data path. The
   `VDDIO`/`VSS` rails run across each cell edge to edge and join by abutment, so the rail
   impedance between a feed and lane *i* depends on where the feed enters (an end feed makes
   it grow with *i*; a centre or distributed feed does not). `layout/` defines no feed or power
   strap, so no dependence on *i* is derivable from the committed layout. A geometry-based
   end-feed estimate of the rail term, ΔT_i ≈ (dT/dVDD)·I_sw·R_rail·*i* with R_rail from the
   drawn rail width, the 55 µm pitch and the PDK sheet resistance, needs no extraction, and this
   record does not claim it is impossible. It does not record one because three inputs are not
   in the committed layout or records: the feed position (the end-feed case is a worst case
   this record would have to choose, and `layout/` defines none), the per-lane switching current
   (`rx_up.ivdd_a` is a standing current, not a simultaneous-switching one) and a timing
   sensitivity to a *local* rail drop rather than to the bench supply the 1.08/1.20/1.32 V
   records vary. A number built on a chosen feed and a chosen current would be a labelled
   estimate, not coverage, and #541 can record it as one. What it would still not cover is
   neighbour coupling at the column edges and the route from the data path to each lane's `DIN`
   stub, which only an extracted bench can. **Decision:** the T-15
   gap text names this part as not covered and #226, behind the pin decision #525, as its
   prerequisite. This record does not close the gap.

2. **Process sigma off typical mean is not covered, because the PDK does not define it; no sigma
   is invented.** Read in the pinned PDK `v0.3.0` (`sim/pdk.json`) on 2026-12-08:
   - `libs.tech/ngspice/models/cornerMOSlv.lib` holds eleven sections: `mos_tt`, `mos_ss`,
     `mos_ff`, `mos_sf`, `mos_fs`, a `_mismatch` section for each of the five, and `mos_tt_stat`.
     It says: *use only typical mean file (this file) for Monte Carlo simulations of process
     tolerance*. `cornerRES.lib` holds `res_typ_stat` and no other `_stat` (7 sections);
     `cornerDIO.lib` holds `dio_tt_stat` and none other (4 sections), and labels its corners
     *typical/mean = tt, −3 sigma = ss, +3 sigma = ff*.
   - `sg13g2_moslv_stat.lib`, `resistors_stat.lib` and `sg13g2_dschottky_nbl1_stat.lib` each
     define every process parameter as `gauss(<p>_norm, a, n)` (one exception, below: `sg13g2_moslv_stat.lib:63`), and each says: *values are
     one-sigma deviations (1/3 of min-max)*. Whether `a` is absolute or relative differs per
     library. In `sg13g2_moslv_stat.lib` and `sg13g2_dschottky_nbl1_stat.lib` `a` is absolute
     ((max−min)/6 reproduces it: `schottky_nbl1_is` 0.1783 against `a` 0.181), **but ngspice's
     `gauss` applies `a` relative to the nominal** (σ = |nom|·`a`; the `agauss` the PDK's
     `*_mismatch` libs use applies it absolutely), so those two sample at |`_norm`|·`a`. In
     `resistors_stat.lib` `a` is already relative ((max−min)/6/nominal reproduces it exactly:
     `rsh_rhigh` 113.33/1360 = 0.0833, `rsh_rppd` 8.667/260 = 0.0333, `rsh_rsil` 0.3267/7.0 =
     0.0467, and `_norm` is the nominal sheet resistance itself), so the poly resistors sample
     at the PDK's stated 1σ and show no anomaly. The probe is committed as `sim/mc/probe_gauss_semantics.cir` (one `ngspice -b`,
     2000 draws each at nom 2.0, `a` 0.1, ngspice-47, seeded with `setseed 1` so the output
     reproduces exactly: `gauss` σ 0.197, `agauss` σ 0.100, a 2x separation; an unseeded run varies
     by about ±0.005 around 0.20 and 0.10, and the EE ratification review's own probe gave 0.199
     and 0.095 at fewer draws). The tt `_norm` is not
     1 for 11 of the 17 lv-nmos parameters (only `vfbo`, `toxo`, `toxovo`, `cjorbot`, `cjorsti`
     and `cjorgat` are; e.g. `ctl` 1.2080, pmos `dphibw` −1.5800), so the σ the typical-mean Monte Carlo actually samples is |`_norm`|·`a`,
     not `a` (except pmos `muew`, below). For the MOS and Schottky parameters the sampled spread is therefore *wider* than the library's stated 1σ
     where |`_norm`| > 1 and narrower where |`_norm`| < 1; the direction per parameter
     is set by its `_norm`, and this record does not claim a net direction for the 1.54 to
     2.90 ps spread. That spread is the measured behaviour of the model as ngspice samples it,
     which is what the Monte Carlo records. What drives the pmos ratio is pmos `dphibw`
     (`a` 1.4858, `_norm` −1.58), about 96 % of the sampled RSS²; pmos `ctl` has the largest
     |`_norm`| (1.957) but only about 2.4 % of it, and the smallest pmos scaling is `thesatl`
     (0.551). Summed in quadrature over each device's parameters (an unweighted RSS, not a delay
     sensitivity) the sampled-to-stated ratio is 1.56 for pmos and 0.96 for nmos. Because the
     two devices move in opposite directions, **the 1.54 to 2.90 ps typical-mean spread, the
     +15.29 ps quadrature margin, the +38.57 ps process-Monte-Carlo margin the manifest gap and
     `sim/mc/README.md` quote, and the 2.16x / 1.30x tolerances below are each conditional on
     this scaling for the MOS and Schottky parameters: they describe a spread sampled at
     |`_norm`|·`a` there, not at the PDK's stated 1σ (the poly-resistor parameters are sampled at
     the stated 1σ), and are not "the process spread" of the PDK's own definition. The MOS
     scaling is quantified above (pmos 1.56, nmos 0.96); the Schottky scaling is
     1.28 (`schottky_nbl1_is` `_norm`, one parameter), not folded into those two.** The tolerances' inherited
     assumptions (below) therefore include it. Whether the scaling is intended by the PDK is
     owned by #542, whose scope is widened to cover it (see the comment there), together with the
     off-typical sigma.

   **One parameter is not sampled at all.** `sg13g2_moslv_stat.lib:63` writes pmos `muew` as
   `gauss(sg13g2_lv_pmos_muew_norm, 0.0235  num_sigmas)`, missing the comma every one of the
   other 16 lines in that file has. ngspice reads the malformed two-argument form as a frozen
   value: probed under the same ngspice-47 (2000 draws, `_norm` 1.0520, `a` 0.0235) it gave σ
   3.4e-14 about 1.0520, against σ ≈ 0.025 (the expected 0.0247) for the well-formed form. The
   probe is committed as `sim/mc/probe_muew_frozen.cir` (one `ngspice -b`, seeded `setseed 1`, so it
   reproduces exactly: 3.420342e-14 and 2.493945e-02). So pmos `muew` is held at
   nominal in the `-proc` draws, the only record that selects `mos_tt_stat`, where the line
   lives (`cornerMOSlv.lib:203`). The `-arr` record varies `mos_<corner>_mismatch` sections
   (`monte_carlo.vary: "mismatch"`), which include no `*stat*.lib`, so there `muew` is not a
   drawn parameter at all and takes its corner value; the freeze does not touch the `-arr`
   mismatch sigma, the +20.16 ps four-pair margin or the break-even figures built from them. A
   scan of all six pinned `*stat*.lib` files finds no other non-3-argument `gauss(`. Freezing
   one of 17 pmos parameters can only *narrow* the sampled process spread, so unlike the scaling
   above its direction is known: the 1.54 to 2.90 ps spread would read **wider** if `muew`
   varied as written. For the figures that fold the process sigma in, the +15.29 ps quadrature
   margin, the +38.57 ps margin and the 2.16x / 1.30x ratios, **this freeze alone** pushes them
   high (optimistic); it is about 0.01 % of the pmos RSS (1.5621 to 1.5622), so the effect is
   small, and no timing comparison was run to size it (the probe measures two DC sources, not lane
   delays). The |`_norm`|·`a` scaling above has no known net direction, so the **net direction of
   these figures is unknown**. The 5.81 ps
   and 3.78 ps break-even figures are **unchanged** by the frozen parameter: `break_even()` in
   `summarize_t15_coverage.py` is a threshold on the process sigma computed from the `-arr`
   mismatch sigma and the 7σ gate alone, with no process-sigma term (the ratios divide by the
   process sigma; the ps figures do not). The
   sampled-to-stated RSS does not move (pmos 1.5621 with all 17 parameters, 1.5622 with `muew`
   frozen; nmos 0.9571 and 0.9582), so the 1.56 and 0.96 above stand. The ratio tolerances' inherited
   assumptions include this frozen parameter beside the |`_norm`|·`a` scaling, and it is owned
   by #542.

   The PDK's process model is therefore one distribution about the typical mean, and its fixed
   corners are correlated worst- and best-case parameter sets (`cornerMOSlv.lib` labels `ss`
   worst case and `ff` best case). Their distance from tt is about 3·`a` only for five of the six
   `_norm` = 1.0 nmos parameters and five of the eight pmos ones; `vfbo` does not shift in
   either device, and of the other two pmos ones `dphiblw` does not shift at either corner and
   `thesatlw` not at `ss`. It depends on device and corner, computed as |corner − tt|/`a` over
   all 17 parameters of each of the two lv devices (34 in all; zero-shift parameters included, one convention throughout):
   0.00 to 4.57 for nmos at `ss`, 0.00 to 4.42 for nmos at `ff`, 0.00 to 3.89 for pmos at `ss`
   and 0.00 to 6.00 for pmos at `ff`. The zeros are the parameters a corner does not move
   (`vfbo` in both devices; pmos `dphiblw` at both corners and `thesatlw` at `ss`); with them
   excluded the smallest shifts are 1.57 and 1.43 (nmos `ss`, `ff`) and 2.17 and 2.11 (pmos
   `ss`, `ff`). No fixed multiple of `a` describes the corners. Only
   `cornerDIO.lib` itself labels its corners −3σ and +3σ. "The process
   sigma at ss" is not a quantity the model has. Nor is a process point near ss a draw the
   typical-mean Monte Carlo samples: the corner is a fixed, correlated shift of the parameters
   (not a common −3σ endpoint, per the distances above), while each Monte Carlo parameter is an
   independent `gauss` about the mean. No probability is claimed for an ss-like draw. The Monte Carlo samples the *uncorrelated*
   spread about the mean; the corner sets carry the *correlated* shift. The defensible
   construction is therefore the one below: the fixed-corner mean shift plus the typical-mean
   spread in quadrature. A sigma centred anywhere else would be a model this repo made up. **Decision:** none is made up. What bounds the row instead: the fixed
   corners bound the mean shift (mismatch Monte Carlo at 45 corners; smallest 7σ margin over the
   four pairs +20.16 ps) and the typical-mean record bounds the process spread as ngspice samples it (within-point
   sigma 1.54 to 2.90 ps at 100 draws per point). The quadrature estimate of the #520 record
   applies that typical-mean sigma at every fixed corner and leaves **+15.29 ps** (rise/rise at
   `ss/1.080V/-40C`). **What that estimate tolerates** (`sim/mc/summarize_t15_coverage.py`,
   `break_even_*`, recomputed from the committed reports): the process sigma at a fixed corner
   would have to reach **5.81 ps** (the smallest over the 180 pair × corner points; the second
   rise/fall pair at `ss/1.080V/125C`) or **2.16x** the typical-mean value at the same supply and
   temperature (the smallest ratio; rise/fall at `ss/1.080V/-40C`, 6.26 ps against 2.90 ps)
   before any pair's 7σ margin is consumed. With the mismatch sigma at the one-sided 95 % upper
   bound for 20 draws (the bound `margin_ub95` already applies to the gate) the tolerance is
   smaller: **3.78 ps** and **1.30x** (both rise/rise at `ss/1.080V/-40C`). That is a tolerance,
   not a measurement of the off-typical sigma, and it inherits the estimate's assumptions:
   global process independent of per-instance mismatch, 20 draws per mismatch point, and the
   typical-mean spread being the one ngspice samples (|`_norm`|·`a` for the MOS and Schottky parameters, above), not the stated 1σ.
   **No bound on the ratio follows from the records.** The one same-model proxy they hold is
   the per-instance mismatch sigma, which the `-arr` report gives at matched supply and
   temperature for ss and tt: the ss/tt ratio is 0.67 to 1.59 (rise/fall), 0.73 to 1.47
   (second rise/fall), 0.92 to 1.52 (rise/rise) and 0.62 to 1.53 (fall/fall) over the nine
   matched points per pair (`ss_over_tt_mismatch_sigma_ratio` in
   `sim/mc/summarize_t15_coverage.py`). Against the point-estimate tolerance of 2.16x all of
   them are below it, but at the 95 % bound rise/rise's tolerance of 1.30x is *below* its own
   proxy range (up to 1.52), so the proxy does not show the tolerance holds, and it is not a
   measurement of global-process sigma either (mismatch is area-scaled and uncorrelated, global
   process is a shared shift). Whether the tolerance covers the off-typical sigma is open, owned by #542; the
   gap stays declared.

3. **The T-15 gap stays, narrower.** `spec_rows."6.analog"` keeps the `Item 6 statistical
   coverage open` prefix that `sim/mc/gen_per_corner.py` reads (`check_skew_grade`), stops naming
   #535 as an open tracker, names #524 (resistor and diode mismatch), #541 (the extracted column-skew bench) and #542 (process sigma off typical mean) as the open work, and points
   here for both stated reasons. The row cites nothing under item 6 while any of that is open: a
   row cannot both cite evidence and declare a gap.

## Alternatives rejected

- **Inventing corner-specific sigma**: re-centring the PDK's `gauss` calls on the `mos_ss`
  parameters, or scaling the typical-mean sigma by a chosen factor. Nothing in the PDK supports
  either number; the result would be a simulation of a model the PDK does not ship, graded
  against a ratified limit.
- **A schematic shared-rail bench** (lanes behind a hand-chosen rail impedance). It would show
  rail drop, but with an impedance chosen by whoever ran it, which is the parasitic the campaign
  exists to extract.
- **Running the extracted leg under a dev build or an unpinned `klt` and recording it.** The
  record and the CI re-grade must come from one published pin; the pin is #525's decision.
  The distinction this rests on: the pin binds the **grader and the extraction deck** (`klt
  pex`, the `sg13g2` deck hash, the re-grade of a recorded report), which an extracted leg
  would depend on and which change between 0.9.0 and 0.10.0. It does not bind the ngspice
  runner. The two records decision 2's bounds rest on (`20261208T144647Z-t15-proc` and `-arr`)
  were simulated by the batch worker's pre-installed runner `klt 0.10.1.dev1261+g69c117e205e4`
  with its own ngspice-47, as each `record.json` states; they use no extraction and no deck
  hash, and the 0.9.0 grader re-derives their margins from the committed reports. They are
  schematic-level evidence, labelled with the runner they ran under, and are not offered as
  pin-conformant extracted evidence.
- **Closing the gap on the pair statistic's union bound.** The bound's assumptions (independent,
  identically distributed lanes on ideal rails) are exactly what the layout part questions.
- **A `.model dpantenna` shim or a rewritten extracted netlist** to run under the 0.9.0 pin:
  rejected in `layout/pex/README.md` ("What was considered and rejected") for the same reasons.

## What this record does not show

- Any post-layout T-15 value, or that the layout-dependent skew is inside ±60 ps.
- The process sigma at ss, ff, sf or fs in any form. The tolerance in decision 2 is how much of
  the margin that unknown sigma could consume, not what it is.
- Resistor and diode per-instance mismatch (#524), T-16 (#518) and the pad-netlist re-runs
  (#435), which are not touched.
