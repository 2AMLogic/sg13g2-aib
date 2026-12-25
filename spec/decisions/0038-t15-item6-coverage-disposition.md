# DR-0038: T-15 item 6 coverage — layout-dependent column skew and process sigma off typical mean are declared not covered, with their reasons

**Status**: proposed, for ratification by the merge of the pull request that carries it
(DR-0001, issue #535). The builder does not ratify it.
**Numbering**: DR-0038. Checked against `origin/main` @ `97c201e` (latest record `0037`; `0036`
and `0037` are merged) and the open pull requests: `0021` is held by #201 (`0019` is merged).
`0038` is free. Evidence written under this number keeps it if the record is renumbered
(DR-0031's rule).
**Rows**: T-15 (`SIM-MC`). **Amends**: nothing. No Target, Fallback or Stretch cell moves, no
limit is relaxed and no recorded result changes. **Relates to**: DR-0013 (the STAT rows),
DR-0010 (skew is verified on the extracted layout), DR-0035 (the per-corner 7σ gate),
DR-0037 (the one-sided 95 % upper bound on sigma).

## Context

Issue #520 recorded process Monte Carlo at typical mean over 9 PVT points
(`sim/mc/records/20261208T144647Z-t15-proc/`) and the four edge combinations on four independent
lanes over the 45-corner grid (`sim/mc/records/20261208T144647Z-t15-arr/`). The 20-lane array
probability is a conditional extrapolation from the four-lane pair statistics. It assumes
independent, identically distributed lane delays on ideal rails, a Gaussian tail out to 7σ
for each relevant edge-pair skew distribution, and each population μ ± 7σ window within
±60 ps. Under those assumptions, the probability of any of the 190 pairs exceeding the
limit in either direction is at most `190 * erfc(7 / sqrt(2)) ≈ 4.86e-10`. The 20 draws per
corner and edge pair leave the 7σ tail untested.

Issue #535 asks for a record covering layout-dependent column skew and off-typical process
sigma, or a stated reason for each gap. This record gives both reasons and names the issues
that track the remaining measurements.

## Decision

1. **Layout-dependent skew across the physical 20-lane column is not covered; the manifest keeps
   declaring it, behind #226; the extracted bench is tracked by #541.** The committed
   `layout/pex/records/20261113T130846Z/` reproduction under klt 0.9.0 stopped at netlist load:
   `klt pex` wrote the pad/ESD antenna diode as a `D` card that the SG13G2 PDK defines only as a
   `.subckt` (`layout/pex/README.md`, defect 2).
   - **The pin.** #525 moved `signoff/KLT_VERSION` to 0.10.0. This release contains the diode
     fix (klayout-tools PR 5506, `de3904cf`) and lifts the one-extracted-`--top` limit for a link
     bench (PR 5523, `05f70e2a`).
   - **The extracted leg.** #226 owns verifying the diode fix against the committed reproduction
     under 0.10.0, then submitting the 45-corner requests and recording `delta[]`. Its criterion 6
     keeps the two link families, `channel-eye` among them (which carries T-15), as declared gaps.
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
   impedance between a feed and lane *i* depends on where the feed enters. For a uniform rail fed
   from one end, let R_seg be the resistance per lane pitch and count lanes from 1 at the feed.
   The single-load drop at lane *i* is I_sw·R_seg·*i*. With simultaneous switching, each segment
   carries the sum of the currents drawn by its downstream lanes. For N equally spaced lanes
   drawing equal current I_sw at the same instant, the far-end drop on this one rail is
   R_seg·I_sw·N(N+1)/2. The local timing shift would depend on each lane's voltage drop and its
   delay sensitivity to that drop.

   The drawn rail width, 55 µm pitch and PDK sheet resistance can estimate R_seg. The committed
   layout and records leave three inputs unspecified. `layout/` defines no feed or power strap.
   `rx_up.ivdd_a` reports standing current, and the records provide no per-lane switching current.
   The 1.08/1.20/1.32 V runs vary the bench supply and leave the timing sensitivity to a local
   rail drop unmeasured. #541 can record a labelled estimate once it has those inputs. Neighbour
   coupling at the column edges and the route from the data path to each lane's `DIN` stub
   require the extracted bench. The T-15 manifest gap declares column skew uncovered and names
   #226 as the prerequisite for #541.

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
     `resistors_stat.lib` `a` is already relative, and for the sheet resistance the corner span
     agrees with it to within rounding, not exactly: (max−min)/6/nominal gives `rsh_rhigh`
     113.33/1360 = 0.0833 (`a` 0.0833), `rsh_rsil` 0.3267/7.0 = 0.0467 (`a` 0.0467) and
     `rsh_rppd` 8.667/260 = 0.0333 against `a` 0.033, so the rppd σ is 260 × 0.033 = 8.58 Ω/□
     where the span gives 8.67 Ω/□ (about 1 % apart). The comparison covers sheet resistance
     only: `res_area` (`a` 0.033) and `res_rpara` (`a` 0.067) also vary in the statistical
     model but stay at 1 in both fixed corners, so the corner span says nothing about them. `_norm` is the nominal
     sheet resistance itself, so the poly resistors sample at the PDK's stated 1σ and show no
     anomaly. The probe is committed as `sim/mc/probe_gauss_semantics.cir` (one `ngspice -b`,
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
     sensitivity) the sampled-to-stated ratio rounds to 1.56 for pmos and 0.96 for nmos. **The
     1.54 to 2.90 ps sample standard deviations, the +35.86 ps process-Monte-Carlo gate margin (the one-sided 95 % bound on sigma, DR-0037; the +38.57 ps point estimate is diagnostic),
     the +15.29 ps quadrature margin and the 2.16x / 1.30x ratios use MOS parameters sampled
     at |`_norm`|·`a`, with pmos `muew` frozen as described below.** Schottky scaling is a
     library observation (1.28 for `schottky_nbl1_is`). The T-15 lane contains no Schottky
     instance, even though the process request selects `dio_tt_stat`. Both pad clamps
     instantiate `diodevdd_2kv` with fixed PDK diode parameters. ESD-diode variation was
     unmeasured. #542 tracks the MOS sampling caveats and off-typical sigma.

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
   drawn parameter and takes its fixed corner value. A scan of all six pinned `*stat*.lib`
   files finds no other non-3-argument `gauss(`. For the unweighted parameter RSS ratio, the
   denominator is the RSS of all 17 stated sigmas `a` per device, including `muew`. Setting
   only the sampled pmos `muew` variance to zero changes the pmos ratio from 1.56209 to 1.56201.
   All nmos parameters retain their sampled variance and the nmos ratio is 0.95710.
   The probe measures two DC source values. A paired timing comparison would be needed to
   establish the sign or size of any change in lane skew or 7σ margin, which depends on both
   mean skew and its spread. The 5.81 ps and 3.78 ps break-even thresholds come from the
   `-arr` mean and mismatch sigma and the 7σ gate alone. The ratios divide those thresholds by
   the `-proc` sample standard deviation and inherit its sampling caveats.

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
   `cornerDIO.lib` itself labels its corners −3σ and +3σ. Typical-mean Gaussian draws can
   approach ss values for the parameters that vary. The PDK defines no process distribution
   centred at ss or at any other fixed corner away from tt. The four-lane mismatch runs
   pass at all 45 corners for all four pairs under both 7σ readings. The smallest diagnostic
   point-estimate margin is **+20.16 ps** for the second rise/fall pair (`rf2`) at
   `ss/1.080V/125C`. With the one-sided 95 % upper bound on sigma used by the DR-0037 gate,
   the smallest margin is **+6.35 ps** for rise/rise (`rr`) at `ss/1.080V/-40C`.
   The typical-mean process run gives nine sample standard deviations, from 1.54 to 2.90 ps
   at 100 draws per point.

   The #520 quadrature estimate adds the typical-mean process sigma at matching supply and
   temperature to the mismatch sigma at each fixed corner. The process bench measures
   fall-minus-rise skew. In that bench, identical same-edge lanes would cancel a shared process
   shift with per-instance mismatch off. For same-edge pairs the estimate uses the opposite-edge
   sigma as a proxy, so the smallest margin of **+15.29 ps** (rise/rise at `ss/1.080V/-40C`)
   depends on that substitution. **Break-even thresholds** (`sim/mc/summarize_t15_coverage.py`,
   `break_even_*`, recomputed from the committed reports): the process sigma at a fixed corner
   would have to reach **5.81 ps** (the smallest over the 180 pair × corner points; the second
   rise/fall pair at `ss/1.080V/125C`) or **2.16x** the typical-mean value at the same supply and
   temperature (the smallest ratio; rise/fall at `ss/1.080V/-40C`, 6.26 ps against 2.90 ps)
   before any pair's 7σ margin is consumed. With the mismatch sigma at the one-sided 95 % upper
   bound for 20 draws (the bound `margin_ub95` already applies to the gate) the tolerance is
   smaller: **3.78 ps** and **1.30x** (both rise/rise at `ss/1.080V/-40C`). The 1.30x ratio
   uses the opposite-edge estimate in its denominator. The 3.78 ps threshold uses the
   rise/rise mismatch statistics alone. The quadrature estimate assumes global process and
   per-instance mismatch are independent and applies the typical-mean spread as sampled by
   ngspice at every fixed corner. The tolerances leave off-typical process sigma unmeasured.
   **No bound on the ratio follows from the records.** The one same-model proxy they hold is
   the per-instance mismatch sigma, which the `-arr` report gives at matched supply and
   temperature for ss and tt: the ss/tt ratio is 0.67 to 1.59 (rise/fall), 0.73 to 1.47
   (second rise/fall), 0.92 to 1.52 (rise/rise) and 0.62 to 1.53 (fall/fall) over the nine
   matched points per pair (`ss_over_tt_mismatch_sigma_ratio` in
   `sim/mc/summarize_t15_coverage.py`). Against the point-estimate tolerance of 2.16x all of
   them are below it, but the 95 % bound's rise/rise tolerance of 1.30x lies *inside* its own
   proxy range of 0.92 to 1.52: some proxy values exceed 1.30x, so the proxy does not show the tolerance holds, and it is not a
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
  hash. The summary re-derives their margins from the committed reports. They are
  schematic-level evidence, labelled with the runner they ran under, and are not offered as
  pin-conformant extracted evidence.
- **Closing the gap on the pair statistic's union bound.** The extrapolation assumes
  independent, identically distributed lanes on ideal rails and Gaussian edge-pair tails out
  to 7σ with population windows within ±60 ps. The layout campaign must establish how the
  physical column departs from the ideal-rail model, and the observed draws leave the
  assumed tail untested.
- **A `.model dpantenna` shim or a rewritten extracted netlist** to work around klt 0.9.0:
  rejected in `layout/pex/README.md` ("What was considered and rejected") for the same reasons.

## What this record does not show

- Any post-layout T-15 value, or that the layout-dependent skew is inside ±60 ps.
- The process sigma at ss, ff, sf or fs in any form. The tolerance in decision 2 is how much of
  the margin that unknown sigma could consume, not what it is.
- Resistor and diode per-instance mismatch (#524), T-16 (#518) and the pad-netlist re-runs
  (#435), which are not touched.
