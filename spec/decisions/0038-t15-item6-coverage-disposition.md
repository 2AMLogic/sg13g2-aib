# DR-0038: T-15 item 6 coverage — layout-dependent column skew and process sigma off typical mean are declared not covered, with their reasons

**Status**: proposed, for ratification by the merge of the pull request that carries it
(DR-0001, issue #535). The builder does not ratify it.
**Numbering**: DR-0038. Checked at build time against `origin/main` @ `aca8e2a` (latest record
`0035`) and the open pull requests: `0036` is held by #533 and `0037` by #537, as `0019` is by
#168 and `0021` by #201. Evidence written under this number keeps it if the record is renumbered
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
   declaring it, behind #226.** No extracted netlist of this block has ever been simulated: under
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
   impedance between the feed and lane *i* grows with *i*. That shared-rail path, neighbour
   coupling at the column edges and the route from the data path to each lane's `DIN` stub are
   what the pair statistic does not model and only an extracted bench can. **Decision:** the T-15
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
     define every process parameter as `gauss(<p>_norm, a, n)` with an **absolute** deviation
     `a`, and each says: *values are one-sigma deviations (1/3 of min-max)*.

   The PDK's process model is therefore one distribution about the typical mean, and its fixed
   corners are min–max parameter sets inside that model's parameter space. "The process sigma at
   ss" is not a quantity the model has: a process point near ss is a draw from the distribution
   the typical-mean Monte Carlo already samples, and a sigma centred anywhere else would be a
   model this repo made up. **Decision:** none is made up. What bounds the row instead: the fixed
   corners bound the mean shift (mismatch Monte Carlo at 45 corners; smallest 7σ margin over the
   four pairs +20.16 ps) and the typical-mean record bounds the process spread (within-point
   sigma 1.54 to 2.90 ps at 100 draws per point). The quadrature estimate of the #520 record
   applies that typical-mean sigma at every fixed corner and leaves **+15.29 ps** (rise/rise at
   `ss/1.080V/-40C`). **What that estimate tolerates** (`sim/mc/summarize_t15_coverage.py`,
   `break_even_*`, recomputed from the committed reports): the process sigma at a fixed corner
   would have to reach **5.81 ps** (the smallest over the 180 pair × corner points; the second
   rise/fall pair at `ss/1.080V/125C`) or **2.16x** the typical-mean value at the same supply and
   temperature (the smallest ratio; rise/fall at `ss/1.080V/-40C`, 6.26 ps against 2.90 ps)
   before any pair's 7σ margin is consumed. That is a tolerance, not a measurement of the
   off-typical sigma, and it inherits the estimate's assumptions: global process independent of
   per-instance mismatch, and 20 draws per mismatch point.

3. **The T-15 gap stays, narrower.** `spec_rows."6.analog"` keeps the `Item 6 statistical
   coverage open` prefix that `sim/mc/gen_per_corner.py` reads (`check_skew_grade`), stops naming
   #535 as an open tracker, names #524 (resistor and diode mismatch) as the open work, and points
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
