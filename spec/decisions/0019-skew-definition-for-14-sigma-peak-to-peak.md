# DR-0019: signed skew for the 14-sigma timing rows

**Status**: effective upon merge under DR-0001 and issue #136.
**Rows**: T-13 through T-16. Clarifies DR-0013 for these four rows.

## Decision

Record a signed timing error for each lane and edge combination in each mismatch
draw, at the near-side output for TX and the far-side input for RX.

- For T-13 and T-15, subtract the mid-rail crossing time on lane A from the
  mid-rail crossing time on lane B for transitions launched together. Each lane's
  crossing threshold is half its own supply.
- For T-14 and T-16, subtract the data mid-rail crossing time from the associated
  differential clock zero crossing (`V(clk) - V(clkb) = 0`), then subtract the nominal
  clock offset for that edge. The center-aligned benches place the sampling edge
  half a UI after the data edge (500 ps at 1 Gb/s).

For a channel maximum in one draw, take the largest absolute timing error over
all applicable lane pairs and rising/falling data transitions for the same
launch, or over all lanes and data polarities for both DDR sampling edges.
Keep the signed observations so a systematic offset is visible. The recorded
data-to-data MC benches exercise A rising with B falling. The data-to-clock MC
benches exercise rising data with a rising differential clock. Unequal pull-up
and pull-down delays can make a different combination bind.

### Request limits and timing budget

AIB 1.2 §2.1.3.3 Table 7 specifies maximum tDS and tDCS at the two observation
points. Figure 19 identifies the edge relationships and §4.1 references skew
to the eye center. The simulations interpret each row value B as a **per-side
magnitude**: a measured pair satisfies the magnitude limit when its signed error
lies in [−B, +B]. At 1 Gb/s, B is 40, 20, 60 and 30 ps for T-13 through T-16
respectively. The project requests seven standard deviations to *each* limit.
For mean μ and standard deviation σ, this requires |μ| + 7σ ≤ B. At zero mean,
the resulting 14σ span can be 2B. DR-0013 identifies the tail convention. For
T-21 the specified jitter quantity is itself a full peak-to-peak width, so
0.03 UI at 1 Gb/s gives 30 ps / 14 ≈ 2.1 ps rms. T-19 separately measures the
one-sided setup-plus-hold aperture. [AIB 1.2 specification](https://github.com/chipsalliance/AIB-specification/blob/096a97006a1e46dbab51b4e16ca99e6193dd16cb/AIB_Specification%201_2.pdf)

Use ±B to reproduce the historical requests. Its use for **T-20 closure is
provisional**. For example, translate an eye of width W by each signed relative
edge offset e. The common window has width W − (max e − min e). A common
offset translates both edges together, while opposite offsets at +B and −B
can cost 2B in common width. DR-0006 charges 0.03 UI for T-16. Charging the
full 0.06 UI instead gives 0.40 − 0.15 − 0.06 − 0.0625 − 0.05 = 0.0775 UI,
below the 0.10 UI target. Closing T-20 requires both DDR boundaries at the
same corner and a common sampling phase across the lanes, with skew already
included in the measured eye accounted for once. These pair simulations supply
neither that demonstration nor a part-specific performance comparison.

### Population and confidence

The pooled `klt yield` score includes deterministic shifts of the mean over
45 PVT corners. The pooled samples reject normality. Their sigma distances are
descriptive scores. [Per-corner results](../../sim/mc/per_corner.md) report
(B − |mean|) / s and its pointwise normal-model lower bound from the mismatch
draws at each fixed corner. The generator checks the last column below against
the archived draws.

| Row | Pooled score | Pooled 95% lower bound | Draws per corner | Lowest corner score | Normal-model 95% lower bound at that corner |
|---|---:|---:|---:|---:|---:|
| T-13 | 6.08 | 5.79 | 20 | 12.02 | 8.75 |
| T-14 | 5.75 | 5.48 | 20 | 5.03 | 3.62 |
| T-15 | 10.91 | 10.4 | 20 | 13.69 | 9.97 |
| T-16 | 8.67 | 8.4 | 40 | 6.18 | 4.98 |

The last column assumes independent normal draws *within* a corner. For each
limit, let d be the sample mean's inward distance to that limit divided by the
sample standard deviation. Solve `CDF_nct(sqrt(n) * d; df=n−1, nc=sqrt(n) * L) = 0.95`
for the one-sided lower bound L. Use the smaller L across the two limits.
These are pointwise bounds. At n=20 the relative standard error of s alone is
about 16% (1/√(2(n−1))). The TX records' `required_n=183` addresses the
Clopper–Pearson interval half-width for empirical yield over the pooled draws.
It gives no precision guarantee for either corner's distance to a limit.

All four row dispositions remain provisional. A separate population decision
must choose the population and confidence gate before a new campaign. For a
per-corner gate, size the draws **per corner** from that gate, using a stated
design margin above 7, desired power, and the required confidence coverage
across corners and edges. For scale, testing one limiting side at one corner
at one-sided 95% confidence with 80% power at a true distance of 8σ takes
187 draws under the normal model (noncentral t test of a 7σ null). A full
campaign needs its own design assumptions and coverage calculation.

The gf180 PLL assigns a separate
`target_sigma` and signed limits to each corner measurement. The sg13g2 DLL
reserves its spacing limit for a locked, post-layout array. Here the historical
pooled verdicts remain visible in item 8 while the applicable population and
physical coverage remain open. [PLL per-corner limits](https://github.com/2AMLogic/gf180-pll/blob/6c7d885a96c2e4d18cf3fda6ccf5456d6163315a/signoff/yield/limits/term1.json) · [DLL DR-0017](https://github.com/2AMLogic/sg13g2-dll/blob/99b2d0da639e17108cd60eaae1c5878fdd1fdc9a/spec/decisions/0017-row-4-monte-carlo-limit-commit-later.md)

## Evidence and open gaps

- The November 12 TX records retain their pooled FAILs. They used one unloaded
  pair on the old `aib_pad_esd` cell (netlist `78e22362`: `dpantenna` primary diode, `XResd` length 2 µm, TX driving `PADI`;
  now `diodevdd_2kv`, 1 µm and TX driving `PAD`, DR-0031, with a conducting `diodevdd_2kv` secondary clamp on `PADI`, DR-0034). The channel
  input loads the near-side pad: the nominal ladder alone presents 0.03 pF
  directly at its input and 0.6 pF of distributed line capacitance in total.
  Both archived nominal and control requests use `dio_tt` at ss and ff (18 of
  45 corners). The current top-level `sim/mc/request_t13{,_ctl}.json` and
  `request_t14{,_ctl}.json` use `dio_ss` and `dio_ff` there. The archived
  requests identify the bundle behind the scores. These unloaded-pair runs
  swept the lane supplies together and varied MOS mismatch.
  The archived decks wire TX to `PADI`; the current top-level benches drive `PAD`.
  Independent lane supply offsets, passive mismatch, channel-loaded current-pad
  skew and the TC 20-wire array remain open. [Current-pad reruns (#447)](https://github.com/2AMLogic/sg13g2-aib/issues/447)
- The November 23 RX simulations use the split cells and the modeled channel. They ran on the
  superseded `dpantenna` pad (netlist `4de31ffa`; DR-0031 and DR-0034 changed the cell since), are historical (#435) and are graded
  `not-yet-measured` in `measurements/characterization-report.md`.
  T-15 clears seven on both readings. T-16 clears the pooled gate and falls
  below seven at `sf/1.080V/27C`, even on the corner point estimate. These are
  simulated results for the exercised pair. The characterization report keeps
  their recorded verdicts visible alongside the provisional dispositions.
