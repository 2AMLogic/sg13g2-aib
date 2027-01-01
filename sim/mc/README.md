# sim/mc

Monte Carlo campaigns for the **STAT** rows of `spec/target-spec.md` (T1 item 6, analog;
DR-0013). Simulated, pre-layout; post-layout re-runs follow #37.

| Row | Status | Where |
|---|---|---|
| T-10 receiver threshold | **recorded, passes** | `records/20261228T002336Z-t10/` (the DR-0042 cell with the balanced PMOS pair, #591; supersedes `20261123T092848Z-t10/`, the #398 adoption on the cell before the pair, which stays as append-only evidence as does the failing `20261108T035315Z-t10/`) |
| T-13 data-to-data skew (TX output) | **recorded, pooled 7σ gate fails; per-corner window holds at 45 of 45** (#447) | `records/20261210T000625Z-t13/` (current pad, TX on PAD; the superseded-pad `records/20261112T080126Z-t13/` stays as append-only evidence) |
| T-14 data-to-clock skew (TX output) | **recorded, pooled 7σ gate fails; per-corner window misses at 3 of 45** (#447) | `records/20261210T000625Z-t14/` (current pad, TX on PAD; the superseded-pad `records/20261112T080126Z-t14/` stays as append-only evidence) |
| T-15 RX data-to-data skew (CH) | **pair gate passes: MOS mismatch, MOS + poly-resistor mismatch, process MC, four edge combinations** (diode mismatch has no model, #524; DR-0038) | `records/20261208T151641Z-t15/` (200 draws per corner with the per-corner window declared), `records/20261224T014451Z-t15-rmm/` (the same campaign with poly-resistor mismatch beside the MOS), `records/20261208T144647Z-t15-proc/`, `records/20261208T144647Z-t15-arr/` (the DR-0035 control on the DR-0034 pad, TX on PAD; supersede `records/20261123T093311Z-t15/` and `records/20261205T103200Z-t15/`, which stay as append-only evidence) |
| T-16 RX data-to-clock skew (CH) | **recorded, 7σ gate unmet at 2 of 45 corners, with MOS mismatch and with MOS + poly-resistor mismatch** | `records/20261208T151641Z-t16/` (1000 draws per corner with the per-corner window declared, the DR-0035 control on the DR-0034 pad, TX on PAD; supersedes `records/20261205T103200Z-t16/`, which stays as append-only evidence), `records/20261224T060329Z-t16-rmm/` (the same campaign with poly-resistor mismatch beside the MOS) |
| T-19 capture window | **not-yet-measured at the RX pins** | D-pin simulations at ideal 100 ps edges: #398 archived fail with clipped hold offsets in `records/20261123T094302Z-t19/`, earlier inverter pass in `records/20261112T082047Z-t19/`, DR-0042 D-pin re-run pass in `records/20261228T041846Z-t19/`. |

The 2026-11-12 TX records for T-13 and T-14 are unloaded pre-layout pairs that fail the pooled 7-sigma gate
on the pad cell that predates the XResd change in `e47bb80` and DR-0031 (`dpantenna` primary diode, 2 µm `XResd`, TX driving `PADI`). The 2026-12-10 records ([#447](https://github.com/2AMLogic/sg13g2-aib/issues/447), below) re-measure both rows on the current cell (DR-0034, `diodevdd_2kv`, TX on `PAD`). DR-0019 leaves the pooled-vs-per-corner
closure rule provisional.

Item `6.analog` cites the 2026-12-10 T-13 and T-14 records (both unmet on the pooled gate), declares gaps for T-15 (statistical coverage open) and for T-16
(the per-corner mismatch gate is unmet at 2 of 45 corners, on the point estimates and at a one-sided 95 % bound on sigma; #518, DR-0037). T-10 passes. The recorded T-15 and T-16 fixed-corner pair campaigns of 2026-12-08 enable MOS mismatch only; the #524 records repeat them with poly-resistor mismatch beside the MOS ("T-15 and T-16 resistor mismatch" below). T-15 passes its pair gate for one falling lane against one rising lane at five fixed process corners, under process Monte Carlo and for all four edge combinations ("T-15 process Monte Carlo and edge coverage" below). Diode mismatch has no per-instance model in PDK v0.3.0 and stays unquantified. Layout-dependent 20-lane column skew and process sigma off typical mean are declared not covered, with their reasons, in [DR-0038](../../spec/decisions/0038-t15-item6-coverage-disposition.md) (#541 tracks the column bench; the second is a declared signoff gap by the DR-0039 addendum; "What #535 left declared" below). The pre-DR-0042 D-pin record reports fail.
Its above-limit values all have an unbracketed hold boundary. Item 6 declares
a gap for the current RX-pin aperture (#670).

## T-15 and T-16 resistor mismatch (#524)

`request_t15_rmm.json` and `request_t16_rmm.json` select MOS and poly-resistor
mismatch on the modeled CH-3MM-RC channel. Each request keeps its MOS-only
bench, seed and per-corner 7σ window. The grid covers tt, ss, ff, sf and fs
at 1.08, 1.20 and 1.32 V and −40, 27 and 125 °C. T-15 requests 200 draws per
corner against ±60 ps. T-16 requests 1,000 against ±30 ps. The wire-bond test
configuration is outside their scope.

In IHP-Open-PDK v0.3.0, `res_typ_mismatch`, `res_wcs_mismatch` and
`res_bcs_mismatch` load `resistors_mod_mismatch.lib`. Its `rppd` subcircuit
varies sheet resistance, width and length per instance, including the TX
series resistors `XRsp`/`XRsn` and the pad resistor `XResd`. The pad clamp
`diodevdd_2kv` uses fixed diode models in `sg13g2_esd.lib`. The sections in
`cornerDIO.lib` apply to the Schottky device. The PDK provides no per-instance
pad-diode mismatch model. [Filed upstream as a model and reporting gap](https://github.com/2AMLogic/klayout-tools/issues/9479)
(closed; the PDK limitation stays).

**Records (2026-12-24).** `records/20261224T014451Z-t15-rmm/` (T-15) and
`records/20261224T060329Z-t16-rmm/` (T-16): simulated, pre-layout, **modeled
channel only** (CH-3MM-RC on the DR-0034 pad, the implemented TX on PAD and the
physical receiver load); the wire-bond loopback does not observe RX-input skew
and no TC value is recorded. Each is the MOS-only record of 2026-12-08 for its
row re-run at the same bench, seed, draw count and window with the
`res_<x>_mismatch` sections selected; each netlist closure is byte-identical.
Both ran on the batch fleet (`--backend batch --wait-for-capacity 600`) with
klt 0.10.0 as client and runner; the job ids are in each `record.json`. The
T-16 launches were refused for fleet capacity several times on 2026-12-24
(2AMLogic/2am#10101); its report was collected with `klt sim --attach` once
the three shards had run.

The graded margin is
`limit − |mean| − 7 × upper_sigma` with the one-sided 95 % upper bound on each
corner's sample sigma (DR-0037). `gen_per_corner.py` tables the record beside the
MOS-only campaign it repeats, with that campaign's sigma and bounded margin as two
further columns, and checks each `record.json` grade block and `klt sim`'s own
per-corner windows against the draws ([per_corner.md](per_corner.md), the #524
sections).

| Row | Draws (none errored) | Corners missing the 7σ window, point / 95 % bound | Smallest margin, point / 95 % bound | MOS-only record, point / 95 % bound | Per-corner sigma ratio, this / MOS only | Excluded added quadrature sigma | Pooled mean / sigma |
|---|---|---|---|---|---|---|---|
| T-15 (±60 ps) | 45 x 200 = 9,000 | 0 of 45 / 0 of 45 | +23.88 ps / +21.35 ps at `ss/1.080V/125C` | +22.98 ps / +20.38 ps at the same corner | 0.90 to 1.07 | 0.54 ps | +2.19 ps / 5.59 ps |
| T-16 (±30 ps) | 45 x 1,000 = 45,000 | 2 of 45 / 2 of 45 | −1.55 ps / −2.61 ps at `ss/1.080V/125C` | −1.18 ps / −2.22 ps at the same corner | 0.96 to 1.05 | 0.33 ps | +1.08 ps / 3.63 ps |

**T-15 passes at every corner under both readings**, and the poly-resistor term is
below the resolution of 200 draws per corner: against the MOS-only record the
corner means move by −0.42 to +0.20 ps and the bounded margin by −1.64 to +2.71 ps,
and the averaged difference of sample variances (−0.018 ps², standard error
0.187 ps²) excludes at one-sided 95 % a mean poly-resistor term above 0.54 ps in
quadrature, against corner sigmas of 1.97 to 3.99 ps. Zero of 9,000 draws lie
outside ±60 ps (worst +24.3 ps and −16.3 ps); the pooled sigma-to-spec is 10.34
(lower bound 10.19), a diagnostic summary.

**T-16 fails the gate at the same two corners with the resistor sections on**, so
the resistor mismatch neither opens nor closes the row. On the point estimates
`ss/1.080V/125C` misses by 1.55 ps and `ss/1.080V/27C` by 0.55 ps (MOS only:
1.18 ps and 0.68 ps). At the 95 % bound, the reading DR-0037 binds, they miss by
2.61 ps and 1.54 ps (MOS only: 2.22 ps and 1.67 ps), and `ss/1.080V/-40C` sits
1.46 ps above the gate. Against the MOS-only record the corner means move by
−0.15 to +0.15 ps, the bounded margin by −1.14 to +1.01 ps, and the per-corner
sigma ratio spans 0.96 to 1.05; the averaged difference of sample variances
(−0.030 ps², standard error 0.082 ps²) excludes at one-sided 95 % a mean
poly-resistor term above 0.33 ps in quadrature, against corner sigmas of 1.75
to 3.95 ps. Every draw carries the MOS-only record's seed for its corner and
index, and none of the 45,000 reproduces the MOS-only value, so the resistor
sections did act. Zero of 45,000 draws lie outside ±30 ps (worst +16.4 ps and
−13.6 ps); the pooled sigma-to-spec is 7.96 (lower bound 7.91), a diagnostic
summary.

`klt sim` 0.10.0 reports `environment.monte_carlo.family_mismatch.active: null`
for every family on these requests, so the resistor activity is shown by
measurement. `probe_rppd_mismatch.cir` (one local `ngspice -b`, seeded) biases 100
identical `rppd` instances at each lane geometry on their own 1.2 V sources: at the
`XResd` geometry (w=2u l=1u) the sample sigma is 1.73 Ω on 165.85 Ω (1.04 %, range
5.28 %) and at the `XRsp`/`XRsn` geometry (w=10u l=0.5u) 0.127 Ω on 20.15 Ω (0.63 %,
range 3.06 %); with the mismatch term off (`mm_ok=0`) all 100 read the same
resistance.

Neither record ran a negative control with the resistor sections. The bench's
control is the one the MOS-only records ran (an extra 1.5 pF at the degraded lane's
receiver pad node, 900 of 900 draws outside the limit, DR-0035), and `klt yield`
warns that each `yield.json` carries none. **Still open:** diode mismatch (no
per-instance model in PDK v0.3.0, so the pad clamps vary at the corner only), and
the resistor term on the T-13 / T-14 TX benches and the four-lane bench is not
measured.

## T-16 diagnosis (#609)

[t16-diag/](t16-diag/README.md) is the diagnosis of the two T-16 misses, and changes
nothing under `design/`, this bench or the spec. The graded delay runs from the data lane's
**rising** RX-pad crossing to the clock pair's differential crossing, which is the midpoint
of a rising and a **falling** pad, so the skew is half the driver's fall-minus-rise
difference at the RX pad: 7.5 to 9.4 ps at `ss/1.08V`, where the falling edge is late on
every corner because `aib_tx_data` turns its output NMOS on 39 to 54 ps before it turns
the output PMOS off (GP rises through one 4 um PMOS into the 54-finger `XMp` gate). The
nominal skew equals the records' MC mean to 0.25 ps, so the mean is a circuit property;
the receiver-loading difference between the two lane types is 0.1 to 0.2 ps. With the
recorded sigmas the 7σ bound leaves |mean| <= 0.7 ps at `ss/1.080V/125C` and 3.6 ps at
`ff/1.080V/125C`, and the mean's corner spread (+4.8 to -3.1 ps) is wider than the two
windows allow together, so no re-centring closes both sides: the single-lever resizes
screened there (NAND pull-up 1.5x to 3x, output NMOS 16u and 30u) bring SS inside, or to
within 0.9 ps of it, and push FF/SF out by 0.3 to 6 ps, and widening the whole predriver
exposes the output pair's own mismatch (+13 to +37 ps). The sigma's device-group attribution and the candidates'
Monte Carlo readings are three fleet requests in that directory, refused for fleet
capacity on 2026-12-24 (`batch_no_capacity`, 2am#9936); the local probes there are
single-corner nominal readings, not records. The row's status is unchanged.

## T-14 predriver resize candidate (#708)

[t14-resize/](t14-resize/README.md) grades a predriver resize on the T-13 / T-14 benches:
pooled 95 % lower bounds of 8.48σ and 7.96σ against 7, both controls detected, and T-14
still missing the per-corner window at 2 of 45 corners. Its records
(`records/20261231T160019Z-t13-resize/`, `...-t14-resize/`) are **candidate geometry, not
the shipped design**. The T-13 / T-14 rows above are unchanged: both still fail.

## Method

`gen_mc.py` writes one nominal and one negative-control `klt sim` request per row, the
T-10 control bench `tb_t10_ctl.cir`, the T-13 / T-14 control benches `tb_t1{3,4}_ctl.cir`,
the T-15 / T-16 control benches `tb_t1{5,6}_ctl.cir` and the
T-15 / T-16 control sizing sweep (`--check` for staleness; CI runs it). Each request is the
45-corner PVT-FULL grid of `sim/pvt_full.py` with `mos_<corner>_mismatch` process sections (the
PDK's per-instance mismatch sections), `monte_carlo.vary: mismatch`, a recorded seed, and goes to
the batch fleet; the negative control is a bench copy of the cell with a seeded degradation. The
two reports are joined by `klt yield-samples` and graded by `klt yield`:

```bash
python3 -I sim/mc/gen_mc.py --check
cd sim/mc && uvx --from "klayout-tools[yield]==$(cat ../../signoff/KLT_VERSION)" klt sim request_t10.json \
  --backend batch --max-units-per-job 348 -o <work> --report-out report.json.gz
# same for request_t10_ctl.json; then strip host home paths from the two reports (#437) BEFORE
# joining them, so the hashes `klt yield-samples` records are of the bytes that get committed
# (the scrub rewrites a $HOME-rooted client ngspice path, which changes the stream):
python3 -I sim/harness/write_record.py sim/mc/records/<stamp>-<row> --scrub-only
# gunzip both, then, from the directory holding them:
klt yield-samples report.json --negative-control report_ctl.json --description "<defect>" --measurement t10_offset_mv --format json > samples.json
klt yield samples.json --format json > yield.json
# before the record directory is committed: scrub again to cover samples.json and yield.json
python3 -I sim/harness/write_record.py sim/mc/records/<stamp>-<row> --scrub-only
```

T-19 is the one row with this procedure as a script: `capture_window/run_t19.sh` runs both
legs, the two scrubs, the join and the grade, and writes the record (its `record.json` carries
the measured fields; the row's prose is added by hand, as for every mc record). A leg with a
lost shard is refused with no record and the work tree kept for the `T19_RESUME=1` retry it
prints; `capture_window/test_run_t19.sh` pins that contract against a stubbed `uvx`.

No `--wait-for-capacity` on that command line: the request's own `batch.capacity_wait_s` (1800 s
for every request here) governs, which is the form the host rules name beside the flag. The T-10
requests also state `batch.max_concurrent_jobs: 6` (`gen_mc.py`): under a cap below the shard
count each shard's capacity wait starts with its own launch, where every shard at once draws on one
run-wide deadline, and a campaign holds at most six launch reservations at a time.

`klt yield` needs the `yield` extra (`klayout-tools[yield]`), which resolves for 0.9.0 in a
throwaway `uvx` environment.

The T-15 / T-16 requests carry their own shard plan in the `batch` block (`job_timeout_s`,
`max_units_per_job`, `max_concurrent_jobs`; `gen_mc.py`), so those two rows run without
`--max-units-per-job`: a stated whole-job bound replaces the serial one, which at `timeout_s` 10
caps a job near 348 units and would split the 2026-12-08 campaigns into 156 fleet launches. The
2026-12-08 records were run with klt 0.10.0 as the client, the version the fleet's sim image pins;
a 0.9.0 client is refused before any simulation (`batch_runner_version_mismatch`, #525), so the
`signoff/KLT_VERSION` pin could not run them.

Each committed `report.json.gz` holds one entry per corner and draw. `gen_per_corner.py` reads
the T-10 adoption record, the T-13/T-14 TX records and the current T-15 / T-16 records and regenerates [`per_corner.md`](per_corner.md) -- per corner, the
draw count, mean, sample sigma (n-1, as `klt`), margin-ranked worst draw, draws outside the
row's limits, and nominal sigma-window margin. CI cross-checks the reported statistics, the
T-15/T-16 item 6 grades and, where the request declared it, `klt sim`'s own per-corner sigma
window against the per-corner draws.

## T-10

Bench `tb_t10.cir` sweeps the RX input as a fraction of VDDIO and measures the crossing
of the receiver output at VDDIO/2; `t10_offset_mv` is that crossing minus VDDIO/2. Limits
are the row's +-60 mV with `target_sigma` 3 (the row says 3 sigma mismatch). 45 corners x
120 draws = 5400 samples; seed 4410. Negative control: the input-pair NMOS 4x narrower
(`tb_t10_ctl.cir`), 900 draws, seed 4411, detected. Since the #398 adoption the design cell
is the supply-referenced stage; the nominal request also carries `rx_up.ivdd_a` (|i(VDDIO)|
at the crossing, i.e. input at VDDIO/2) so the same committed record measures the standing
divider + tail current (the design note in `design/README.md` quotes it).

`tb_t10_ctl.cir` is generated, not hand-copied (#202): `gen_mc.py` takes `tb_t10.cir`, inlines
`design/aib_rx_data.spice` in place of its `.include`, and narrows the input-pair NMOS
(`XMnp` `w=1u ng=2` -> `w=0.25u ng=1`) as the one seeded degradation — the same defect the
#386 study's control seeded on the same cell. The control's other devices are copied from the
design cell, so a change to them is carried into the control and `gen_mc.py --check` fails
until it is regenerated. A resize of `XMnp` itself moves the substitution's anchor and stops
the generator with a message naming it: what "4x narrower" means has to be restated on the
new device, not guessed. One stated deviation, carried by the study and by `gen_mc.py`: the
control's DC sweep widens to `Vfr 0.15 0.95`, because the degraded cell crosses at
fr 0.66-0.75 over the grid, outside the committed 0.3-0.7 window; the nominal bench keeps
the committed window.

**Result (2026-12-28, `records/20261228T002336Z-t10/`, the DR-0042 cell): T-10 PASSES.** The re-run
DR-0042 Decision 4 made an acceptance condition (#591): the balanced PMOS pair adds its own
threshold-offset term, so the cell the pair changed is re-measured here. `design/aib_rx_data.spice`
is `b73d51e4…` (PR #646), the #398 supply-referenced stage with the pair. Pooled over the grid the
offset has mean +3.9 mV and sigma 7.5 mV (sigma-to-spec 7.46, lower confidence bound 7.32 against
3; sample-size verdict sufficient, required 183); **0 of 5400 draws and 0 of 45 corners outside
+-60 mV**, worst draw +32.4 mV, and the distribution reads consistent with normal
(Anderson-Darling). Per-corner means -1.6..+11.5 mV, per-corner sigma 5.9-8.2 mV; worst
mean+3sigma corner `ff/1.200V/125C` at +31.3 mV, 28.7 mV of headroom. Negative control detected
(0 of 900 degraded draws in limit). Against the 2026-11-23 record on the cell before the pair,
below, every margin is larger (sigma-to-spec 5.96, worst mean+3sigma +41.3 mV then) and the pooled
mean moved +1.2 mV toward the upper limit. The same record's `rx_up.ivdd_a` gives the standing
supply current: at tt / 1.2 V / 27 C the 120 draws span 64.1-94.3 uA (mean 80.4 uA, midpoint
power 96.5 uW per receiver); across the 45-corner grid the 5400 draws span 34.0-179.1 uA
(grand mean 82.9 uA). Mismatch coverage: MOS
only, as before -- the divider's `rppd` pair carries no independent resistor-pair mismatch in this
model set. Run on the batch fleet at 00:23Z (16 + 3 jobs, every shard launched, none lost; the
nominal took 18 min wall clock, 10 of them the 0.10.0 client rewriting its `--resume` checkpoint
per unit, 2AMLogic/klayout-tools#9507). The per-corner table is in [per_corner.md](per_corner.md).

**The 2026-11-23 result on the cell before the pair (`records/20261123T092848Z-t10/`, the #398
adoption)** is superseded for the current cell and stays committed as append-only evidence.
On the adopted supply-referenced cell, pooled over the grid the offset has mean +2.7 mV and
sigma 9.6 mV (sigma-to-spec 5.96, lower confidence bound 5.85 against 3; sample-size verdict
sufficient, required 183); **0 of 5400 draws and 0 of 45 corners outside +-60 mV**, worst
draw +42.3 mV, and the distribution reads consistent with normal (Anderson-Darling) where
the inverter cell's was not. Per-corner means -2.4..+10.8 mV, per-corner sigma 7.5-10.8 mV
(about twice the inverter cell's: the mirror's mismatch adds); worst mean+3sigma corner
`ff/1.200V/125C` at +41.3 mV, 18.7 mV of headroom — the per-corner table is in
[per_corner.md](per_corner.md). Negative control detected (0 of 900 degraded draws in
limit). The same record's `rx_up.ivdd_a` gives the standing supply current: at
tt / 1.2 V / 27 C the 120 draws span 64.0-94.2 uA (mean 81.3 uA, midpoint power 97.6 uW per
receiver; 2.15 mW across the 20+2 data and spare lanes); across the 45-corner grid the 5400
draws span 34.6-185.4 uA (per-corner means 36.6-152.5 uA, grand mean 84.7 uA). Mismatch coverage: MOS only — the divider's
`rppd` pair carries no independent resistor-pair mismatch in this model set (documented in
the record and the design note).

**The T-10 re-run on the DR-0042 cell landed on 2026-12-28** (Decision 4 of
[DR-0042](../../spec/decisions/0042-t01-receiver-change.md): the balanced PMOS pair adds its own
threshold-offset term, so the 2026-11-23 record predates the pair; #591): `records/20261228T002336Z-t10/`
above, cited for T-10 under item 6. Before it, on 2026-12-27 `request_t10.json` was submitted twice
against the batch fleet and no record was written: with `--wait-for-capacity 600` 10 of the 16 shards
launched and 6 were lost to `batch_no_capacity` at the deadline; on the request's own 1800 s wait 7
of the first 9 resolved shards launched and 2 were lost. Both ran with the fleet's 640 vCPU budget
oversubscribed (up to 50 waiting launches). Both runs were stopped, nothing ran locally, and the
request now states `batch.max_concurrent_jobs: 6` ("Method"); the 00:23Z run went through on that.
The two `netlist_closure_allowlist.json` entries that named the 2026-11-23 record are dropped.

The superseded 2026-11-08 record (the #35 inverter cell) read mean +34.9 mV, sigma 22.6 mV,
13 of 45 corners with out-of-limit draws, binding `sf/1.320V/125C` — a systematic N/P
strength-ratio corner shift no re-centring of that topology closed (the #386 study's
finding). It stays committed as append-only evidence; the spec row and its limits are
untouched.

## T-15, T-16 (RX-input skew, CH)

Single-edge benches over `spec/channel/channel_rc.cir` (CH-3MM-RC, nominal channel), the
`sim/channel-eye` lane (`edge_lane.inc`: TX, pad ESD, channel, pad ESD, RX, 5 fF on DOUT) as
subject. `tb_t15.cir`: lane A rises and complement lane B falls together; skew is B's falling
minus A's rising mid-rail crossing of the RX pad node. `tb_t16.cir`: lane A rises, the
center-aligned clock pair (`rxc - rxcb`) crosses zero 500 ps later; the graded quantity is
the delay from A's mid-rail crossing to `rxc - rxcb = 0`, minus the nominal 0.5 UI. Measured cost is about 0.5 s (T-15) and 0.7 s (T-16) of ngspice
per unit, against about 22 s per corner for the PRBS bench. Limits +-60 ps / +-30 ps, `target_sigma` 7
(signed difference; see below). 45 corners, seeds 4415 / 4420, negative-control seeds 4416 / 4421;
200 / 1000 draws per corner since the 2026-12-08 re-run (20 / 40 before it), with the window declared
to `klt sim` as `monte_carlo.window_scope: "per_corner"` with `k_sigma: 7`.
Both supplies of every block move together on the grid (`vdd_*` in lockstep, as the channel-eye grid).

`tb_t15_ctl.cir` and `tb_t16_ctl.cir` are generated from their nominal benches, not kept as
hand-edited copies (#506): `gen_mc.py` includes `edge_lane_deg.inc` in place of `edge_lane.inc`,
switches the degraded lane instance to `lane_deg` (`Xb` in T-15, `Xa` in T-16) and renames the
header's first line; everything else is copied verbatim. A stimulus edit therefore reaches the
control on regeneration, and one that is not regenerated fails `gen_mc.py --check` on the control
instead of moving the yield comparison by something other than the seeded defect.

N: the `klt yield` sample-size verdict of a 20-draw pilot (confidence 0.95, CI half-width 0.01)
asked for 170 draws on T-15 and 1318 on T-16 (`required_n` in `record.json` and `yield.json`),
which 20 and 40 draws per corner met (verdict sufficient, observed half-width 0.0088); that count
sizes the pooled diagnostic. The per-corner 7-sigma window is graded on each corner's own sigma,
whose standard error is about 1/sqrt(2n) (11 % at n = 40), so since the 2026-12-08 re-run (#518,
DR-0037) the count is chosen for the window: 200 draws per corner on T-15 and 1000 on T-16, the
sibling precedent's count (gf180-gate-driver DR-0025), at which the one-sided 95 % upper bound on
sigma moves the 7-sigma edge by 2.6 ps and 1.0 ps at the binding corners, against margins of
+22.98 ps and -1.18 ps. Negative control: an extra 500 fF
at the degraded lane's receiver input (`edge_lane_deg.inc`, not design evidence; the 2026-11
defect, replaced below), 900 samples each, detected for both rows on the benches of the time.
Both rows ran on the batch fleet (`--backend batch --wait-for-capacity 600`).
The 2026-11-20 re-run (#385) kept these counts and seeds; its zero-failure verdict
(`clopper-pearson-zero-failures`) asks 183 on both rows, far below what is recorded, and both
controls are detected again. One of the T-16 nominal shards was lost to an S3 upload failure on
first submit (300 units, `lost_shard`) and was recovered with `klt sim --resume`; the collected
report carries all 1800 draws.

**Results (2026-11-20 re-run, #385): both pass the 7-sigma gate** on the earlier antenna-diode cells (`main`
at `7a7c5b9`, after the TX predriver NOR widening of `89d803b` / #164 and the `aib_pad_esd`
`XResd` `l=1u` shortening of `e47bb80` / #332, the two resizes aimed at this quantity). Pooled over the grid, T-15 has mean -1.8 ps and sigma 5.4 ps (sigma-to-spec 10.8,
lower confidence bound 10.3 against 7; no draw outside +-60 ps, worst -20.7 ps); T-16 has mean
-0.7 ps and sigma 3.4 ps (sigma-to-spec 8.6, lower bound 8.3 against 7; no draw outside +-30 ps,
worst -15.1 ps). The 2026-11-10 means (+31.9 / +16.6 ps) moved to the means above, but the two runs
also differ in other inputs: the SS and FF diode sections changed from `dio_tt` to `dio_ss` and
`dio_ff` in all four requests, and the ngspice engine moved from 46 to 47. The comparison shows
the earlier antenna-diode cells passed in that setup; it does not isolate how much of the improvement
came from the resizes. The distributions are still skewed and the normality test
still rejects, so the empirical tail is the quantity to read: it is empty. `klt yield` pools
the 45 corners as for T-10; the per-corner reading is in [per_corner.md](per_corner.md): T-15's
margin-ranked worst draw sits at `sf/1.080V/-40C`, T-16's at `ss/1.080V/27C` -- the low-supply
corners bind on both rows, and no corner holds an out-of-limit draw. The 2026-11-10 records
stay untouched (append-only); the re-run supersedes them. The limits are not relaxed. These
are CH results only; the L2 loopback does not observe RX-input skew, so no TC value is recorded
here. PR #374's pad-diode change was open at run time and is not covered; if it merges, one
more re-run is a follow-up, not a reason to hold this one.

**2026-11-23 re-run (#398, `records/20261123T093311Z-t15/`, `...-t16/`): both records pass
the pooled 7-sigma gate on the split cells** — the data lanes on the adopted supply-referenced
receiver, the clock pair through `lane_clk` on the committed inverter. At the recorded counts
and seeds, T-15 reads mean -1.3 ps / sigma 5.4 ps (sigma-to-spec 10.9, lower bound 10.4;
worst draw -18.6 ps; control yield drops 1.0 -> 0.263, detected) and T-16 mean -0.3 ps /
sigma 3.4 ps (sigma-to-spec 8.7, lower bound 8.4; worst draw -15.1 ps; control 0 of 900,
detected) — within a fraction of a sigma of the #385 records, exactly what the #386 study's
t16-mixed leg predicted for the split. The RX-pin T-16 value is not the receiver-output
margin; the two-edge DDR disposition at the receiver outputs is recorded in
`design/README.md` from the clock-path record.

## T-13, T-14 (unloaded TX pads)

Single-edge benches at the TX pad node (near-side output: `aib_tx_data` / `aib_tx_clk` plus `aib_pad_esd`;
no channel, no receiver). `tb_t13.cir`: lane A rises and complement lane B falls together; skew is B's
falling minus A's rising mid-rail crossing. `tb_t14.cir`: lane A rises, the center-aligned `aib_tx_clk` pair
(`padc - padcb`) crosses zero 500 ps later; the graded quantity is the delay from A's mid-rail
crossing to `padc - padcb = 0`, minus the nominal 0.5 UI.
Limits +-40 ps / +-20 ps (0.04 / 0.02 UI at 1 Gb/s), `target_sigma` 7 per side as defined in DR-0019.
The archived nominal and control requests used `dio_tt` at ss and ff (18 of 45 corners).
The current top-level `request_t13{,_ctl}.json` and `request_t14{,_ctl}.json` use the
PVT-FULL `dio_ss` and `dio_ff` sections there. Use the requests in each record for the
historical bundle. The block supplies moved in lockstep, with nominal seeds 4413 / 4418
and control seeds 4414 / 4419.
The archived decks also wire the TX outputs to `aib_pad_esd`'s `PADI` (behind `XResd`) on pad netlist `78e22362`; the current top-level
`tb_t13*.cir` / `tb_t14*.cir` drive `PAD` directly on the DR-0031 pad, as the other TX benches do.
The 20 draws at each corner give 900 samples per row. The zero-failure Clopper–Pearson
yield half-width requires 183 pooled samples. DR-0019 gives the separate uncertainty
on per-corner sigma distance and the basis for sizing a future per-corner campaign. Negative control: an extra 2 pF on one pad (`tb_t13_ctl.cir`,
`tb_t14_ctl.cir`, not design evidence), 0 of 900 pass, detected. Both ran on the batch fleet
(`--wait-for-capacity 600`); job ids are in each `record.json`.

`tb_t13_ctl.cir` and `tb_t14_ctl.cir` are generated from their nominal benches, not kept as
hand-edited copies (#586): `gen_mc.py` replaces the header's first line and appends the 2 pF
pad load (`Cdeg padb 0 2p` in T-13, `Cdeg pada 0 2p` in T-14); the rest is copied verbatim.
A stimulus edit therefore reaches the control on regeneration, and one that is not regenerated
fails `gen_mc.py --check` on the control instead of moving the yield comparison by something
other than the seeded defect.

**Results: both fail the 7-sigma gate** (no draw is outside the limit; the row fails on the tail). T-13: mean +2.5 ps,
sigma 6.2 ps, sigma-to-spec 6.08 (lower bound 5.79) against 7, worst draw 18.3 ps. T-14: mean +1.0 ps, sigma 3.3 ps,
sigma-to-spec 5.75 (lower bound 5.48) against 7, worst 14.4 ps. Distributions are not normal; pooled grid as for T-10.
The November 12 records cover one unloaded TX-pad pair. The nominal channel ladder would
place 0.03 pF directly at the near-side pin, with 0.6 pF distributed across the line.
Channel-loaded CH coverage is separate. CH closure needs the declared load and DDR edge and lane coverage.
TC on-die array skew requires the separate array shmoo.

### T-13, T-14 on the current pad (#447, `records/20261210T000625Z-t13/`, `-t14/`)

Simulated, pre-layout, unloaded single TX pad pair; these hold for neither the modeled die-to-die channel (no near-side load) nor the wire-bond loopback. Netlists: `design/aib_pad_esd.spice` sha256 `415582ef2e1b9cf6f4da3729d0004eaf03c20520641f4f0759de5cbb61fdb59f` (DR-0034), TX on `PAD` (DR-0031). The four requests are the committed top-level ones (20 draws x 45 PVT-FULL corners, seeds 4413 / 4414 and 4418 / 4419, `dio_ss` / `dio_ff` at ss / ff), run on the batch fleet with `klt sim --batch-set ... --wait-for-capacity 600 --max-units-per-job 348` (klt 0.10.0 as client and runner, as for the 2026-12-08 records); job ids are in each `record.json`. All 3600 draws measured, none errored. The control shards report batch state `failed` because every degraded draw misses its limit (klt exit 3), not because a unit was lost.

| Row | Pooled mean / sigma | Worst draw | sigma-to-spec (95 % lower bound) vs 7 | Per-corner 7σ window (point / 95 % bound) | Control (2 pF), mean draw | Verdict |
|---|---|---|---|---|---|---|
| T-13 (±40 ps) | +1.15 / 6.20 ps | -19.0 ps | 6.27 (**5.97**) | 0 of 45 miss, min margin +8.71 ps / 0 of 45 miss, +2.98 ps | +170.5 ps, 0 of 900 in limit, detected | pooled gate **fails** |
| T-14 (±20 ps) | +0.45 / 3.51 ps | -15.8 ps | 5.57 (**5.30**) | **3 of 45 miss**, -6.50 ps at `sf/1.080V/-40C` / 11 of 45 miss, -12.91 ps | -150.1 ps, 0 of 900 in limit, detected | pooled gate **fails** |

No draw is outside its limit on either row; each row's required N (183) is met by 900 samples. Both reports are recorded as measured: limits, seeds, definitions and the 2 pF control are unchanged, and nothing was tuned. The pooled gate is DR-0019's provisional rule, the per-corner window the DR-0035 / DR-0037 reading ([per_corner.md](per_corner.md)); the two disagree on T-13, which clears 45 of 45 corners at 20 draws per corner (a 20-draw sigma carries about 16 % standard error) and fails pooled because the grid's corner means spread (-15.8 to +11.6 ps). The manifest cites the pooled `klt yield` verdict, so both rows read `unmet`. The 2 pF control's shift (+169 ps, -151 ps against nominal) matches the unrecorded 2026-12-05 single-corner expectation (+159 / -146.5 ps, #493) within the grid's corner spread. Not covered: channel loading at the near-side pin, DDR edge and lane coverage, the on-die array, resistor and diode mismatch (#524 measured the T-15 / T-16 pair benches only), and process sigma off typical mean. The November 12 records (superseded pad, TX on `PADI`) are unchanged.

**T-14 miss traced (#706, [t14-diag/](t14-diag/README.md)).** T-14 measures the differential clock zero crossing minus the data pad’s rising half-rail crossing minus 500 ps. Half the separation between the clock legs’ half-rail crossings explains the nominal corner trend. Individual draws also include independent data-lane mismatch. The spread of corner means contributes most of the pooled variance. A predriver resize that passes a 45-corner mismatch screen (not a signoff result) is filed as #708. The row stays failing until that change lands and the recorded campaign is re-run.

### T-15 process Monte Carlo and edge coverage (#520)

Two records extend the 2026-12-05 item 6 evidence to process Monte Carlo and edge combinations. Both are simulated, pre-layout, on the nominal channel (CH-3MM-RC) and the DR-0034 pad: they hold for the **modeled channel**, not for the wire-bond loopback (which does not observe RX-input skew). Every figure below is recomputed from the committed `report.json.gz` by `python3 -I sim/mc/summarize_t15_coverage.py`. The 7σ margin is `60 - |mean| - 7 sigma` ps per PVT point. Both ran on the batch fleet (`klt sim --wait-for-capacity 600`); `gen_mc.py` writes `request_t15_proc.json`, `request_t15_arr.json` and `tb_t15_arr.cir`.

**Process Monte Carlo** (`records/20261208T144647Z-t15-proc/`, `monte_carlo.vary: "process"`, seed 4430). The PDK's statistical sections for the typical mean (`mos_tt_stat`, `res_typ_stat`, `dio_tt_stat`; the PDK says to use only that file for process Monte Carlo) draw global parameters once per sample, so both lanes see the same process point. Varied: the MOS and poly-resistor parameters. The request also draws the Schottky parameters in `dio_tt_stat`. The lane instantiates `diodevdd_2kv` clamps with fixed diode parameters, so ESD-diode variation was unmeasured. Fixed: per-instance mismatch (off in these sections; the #495 record has it), the channel model and the supply and temperature of each point. 100 draws at each of the 9 supply x temperature points of PVT-FULL (900, none errored). Pooled mean +2.18 ps, sigma 2.34 ps (within-point 1.54 to 2.90 ps), no draw outside -10.2 to +8.1 ps. Smallest 7σ gate margin **+35.86 ps** at 1.080 V / -40 C (each sigma at its one-sided 95 % bound, DR-0037); the +38.57 ps point estimate at the same point is diagnostic; this reflects the MOS parameters as ngspice sampled them, with spread |`_norm`|·`a` and pmos `muew` frozen at nominal. The direction and size of any timing effect from these model details remain unmeasured (DR-0038 decision 2). The skew is nearly common-mode in global process, against 5.6 ps from mismatch. This record does not repeat the ss, ff, sf and fs corners: the PDK has no statistical sections for them, and the five fixed corners of the #495 record carry the mean shift.

**Edge combinations and array** (`records/20261208T144647Z-t15-arr/`, `tb_t15_arr.cir`, seed 4431). One bench with four independent lanes (two rising, two falling, each with its own MOS mismatch draw) on the 45-corner grid, 20 draws per point (900), yields rise/fall (`rf`, `rf2`), rise/rise (`rr`) and fall/fall (`ff`) pair skews in every draw; fall/rise is the negative of rise/fall and the limit is symmetric.
The diagnostic 7σ point-estimate margins reach minima of +22.56 ps for `rf`, **+20.16 ps**
for `rf2` (`ss/1.080V/125C`), +20.38 ps for `rr` and +38.37 ps for `ff`. Using the
one-sided 95 % upper bound on sigma as in the DR-0037 gate, the minimum is **+6.35 ps**
for `rr` at `ss/1.080V/-40C`. All 180 pair/corner points pass under both readings.
The rise/fall within-point sigma (2.90 ps rms) matches the 2.86 ps predicted from the same-edge pairs, as independent lanes give. The quadrature estimate assumes global process and mismatch are independent. It adds the process sample standard deviation at matching supply and temperature to each mismatch point. The process bench measures fall-minus-rise, and in that bench identical same-edge lanes would cancel a shared process shift. The **+15.29 ps** rise/rise minimum depends on using the opposite-edge sigma as a proxy.

*Array.* The four-lane pair statistics give a conditional extrapolation to 20 lanes with
independent, identically distributed lane delays on ideal rails and no supply, ground or
substrate coupling. A spread above 60 ps requires at least one of the 190 pairs to exceed
±60 ps. If each relevant edge-pair skew distribution has Gaussian tails out to 7σ and its
population μ ± 7σ window fits within ±60 ps, the union bound is
`190 * erfc(7 / sqrt(2)) ≈ 4.86e-10`. The runs have 20 draws per corner and edge pair.
All observed skews are within ±60 ps (`rr` ranges from -12.6 to +12.9 ps), and the assumed
7σ tails remain untested. **Not covered**: a systematic gradient along the physical column and coupling through the extracted layout, and process sigma off typical mean; both are declared not covered, with their reasons, in [DR-0038](../../spec/decisions/0038-t15-item6-coverage-disposition.md) (next section). Resistor and diode mismatch stays with #524. The `klt sim` reports read `pass_partial` only because this klt does not recognise the `target_sigma` limit key; the runner was klt 0.10.1.dev1261 (the worker's tool), not the 0.9.0 pin, for these two runs. One `--batch-set` submission of the array request was reclaimed by Spot and produced no report; the request was resubmitted alone (`klt-sim-7fb6e02b615b`).

### What #535 left declared: layout-dependent column skew and process sigma off typical mean (DR-0038)

Issue #535 asked for a record covering the two parts the array bound assumes away, or a stated reason why neither can be covered. Neither has a record; [DR-0038](../../spec/decisions/0038-t15-item6-coverage-disposition.md) is the stated reason for both, and the T-15 gap in `signoff/block-manifest.json` keeps declaring them: #541 (the extracted column-skew bench) tracks the first, and the second, process sigma off typical mean, is a declared signoff gap by the operator ruling of 2026-12-10 (the [DR-0039 addendum](../../spec/decisions/0039-t15-item6-statistical-questions-routed-to-operator.md), which ended #542).

**Layout-dependent skew across the physical column: measured on the composed rails at 45 corners; the feed and lateral coupling stay unmodelled.** The klt 0.9.0 reproduction stopped at netlist load (`layout/pex/README.md`, defect 2). #525 moved the pin to 0.10.0, which contains the diode fix (klayout-tools PR 5506) and lifts the one-top limit (PR 5523). #226 tracks verifying the fix and replaying the extracted legs. #541 tracks the T-15 link bench with both ends extracted, lanes on the shared extracted rail and pad nets declared `--critical-net`. The committed layout is mirror-symmetric about the column centre and every non-clock slot holds the same cell (`layout/README.md`), so no drawn gradient runs along the on-cell data path. The composed column bench (`layout/pex/README.md`, "The T-15 column-skew bench") ran at PVT-FULL on the shipped stream on 2026-12-28 (`layout/pex/records/20261228T134223Z/`, #591): every column spread inside ±60 ps at every corner, 45.84 ps at the worst (`end_alternate`, `mos_ss/1.080V/-40C`), with the feed at one end, the centre or both ends as the bench's input. The rail impedance from the feed to lane *i* (which depends on a feed topology `layout/` does not yet define), neighbour coupling at the column edges and the route from the data path to each `DIN` stub are what that record cannot show.

**Process sigma off typical mean: the PDK does not define it.** In PDK v0.3.0 the process-statistical sections (`mos_tt_stat`, `res_typ_stat`, `dio_tt_stat`) are centred at typical mean. For MOS parameters with well-formed `gauss` calls, ngspice samples at |`_norm`|·`a`. The poly resistors sample at their stated spread. Schottky scaling is a library observation because the lane contains no Schottky instance. The malformed pmos `muew` call freezes that parameter in the `-proc` draws. The two probes reproduce the sampling behaviour. The direction and size of any timing bias remain unmeasured (DR-0038 decision 2, #542). [DR-0039](../../spec/decisions/0039-t15-item6-statistical-questions-routed-to-operator.md) states the three questions #542 owns, off-typical sigma, the |`_norm`|·`a` sampling scale and the frozen `muew`, and routes them to the operator. The operator ruled on 2026-12-10 to accept the three as declared signoff gaps under PDK v0.3.0 (option `a`; the [DR-0039 addendum](../../spec/decisions/0039-t15-item6-statistical-questions-routed-to-operator.md)), so the off-typical sigma stays unmeasured and the gap stays declared.

The fixed-corner mismatch runs pass the 7σ gate with a **+6.35 ps** minimum for rise/rise
at `ss/1.080V/-40C` using the one-sided 95 % upper bound on sigma. The diagnostic
point-estimate minimum is **+20.16 ps** for the second rise/fall pair at `ss/1.080V/125C`.
The typical-mean process run gives nine sample standard deviations from 1.54 to 2.90 ps. Using the opposite-edge process sigma as a same-edge proxy gives the estimated +15.29 ps rise/rise minimum. The smallest absolute break-even threshold is **5.81 ps** across all pairs and corners, and the smallest ratio to the process estimate at matching supply and temperature is **2.16x**. With the mismatch sigma at its one-sided 95 % bound for 20 draws, both minima occur for rise/rise at `ss/1.080V/-40C`. The **3.78 ps** threshold uses only mismatch statistics and the gate. The **1.30x** ratio divides it by the opposite-edge proxy. The rise/rise ss/tt mismatch-sigma ratio reaches 1.52, and the off-typical process sigma remains unmeasured.

### The negative controls on the promoted pad

**2026-12-05 re-run (#493, DR-0035, `records/20261205T103200Z-t15/`, `...-t16/`): T-15
meets the per-corner 7σ gate, T-16 misses it on the point estimates (19 of 45 corners at a
one-sided 95 % bound on sigma; #518), and both controls detect.** On the DR-0034 pad with the implemented TX on PAD, all four reports have zero
errored draws. T-15's smallest 7σ margin is +19.83 ps at `ss/1.080V/125C`.
T-16's point-estimate upper window edge reaches +33.37 ps at its binding corner
`ss/1.080V/-40C`, outside ±30 ps by less than the ±3.4 ps uncertainty of a 40-draw sigma. See [the per-corner tables](per_corner.md).
All 900 T-15 and 1800 T-16 nominal draws are within their limits. The worst
observed draws are +17.0 ps and +13.3 ps. The pooled sigma-to-spec estimates
are 10.37 (lower bound 9.88) and 7.69 (lower bound 7.43). T-16's pooled lower
bound was 8.38 on 2026-11-23. The pad diode, `XResd`, TX connection and `XDp2`
all changed between the two campaigns.

**2026-12-08 re-run (#518, DR-0037, `records/20261208T151641Z-t15/`, `...-t16/`): T-16 misses
the per-corner 7σ gate at 2 of 45 corners on the point estimates and at the same 2 corners
under a one-sided 95 % bound on sigma; T-15 passes at every corner under both readings.** Same
benches, cells and seeds as 2026-12-05, at 200 (T-15) and 1000 (T-16) draws per corner with
`window_scope: "per_corner"` / `k_sigma: 7` declared, so `klt sim` grades every corner's window
itself (`by_corner[].sigma_window`, `failing_corners`) and `gen_per_corner.py` checks its windows
against its own. Every corner's first 20 (T-15) or 40 (T-16) draws and all 900 control draws on
each row reproduce the 2026-12-05 record bit for bit. T-16's two missing corners are
`ss/1.080V/125C` (margin -1.18 ps) and `ss/1.080V/27C` (-0.68 ps); at the bound (sigma x 1.0383
at n = 1000) they miss by 2.22 ps and 1.67 ps, and `ss/1.080V/-40C` sits +0.44 ps above the
gate. They are not the corners the 40-draw record named: `ss/1.080V/-40C` (-3.37 ps) and
`sf/1.080V/27C` (-1.82 ps) read +1.40 ps and +5.05 ps at 1000 draws, their 40-draw sigmas having
been 19 % and 27 % high, while the two corners that now bind sat +0.17 ps and +1.83 ps inside the
gate at 40 draws. The 2026-12-05 verdict (unmet) stands; its corner count (2, then 19 under the
bound) did not survive it, and the count is now 2 under either reading, outside the uncertainty
of a 40-draw sigma. T-15's smallest margin is +22.98 ps at `ss/1.080V/125C` (+20.38 ps under the
bound). Pooled diagnostics: T-15 mean +2.2 ps, sigma 5.6 ps, sigma-to-spec 10.32 (lower bound
10.17); T-16 mean +1.1 ps, sigma 3.6 ps, 7.94 (7.88). No draw is outside its limit (worst +21.9 ps
and +20.3 ps) and both controls detect exactly as before. Both rows ran on the batch fleet with
klt 0.10.0 as client and runner, in one (T-15) and six (T-16) shard jobs. See
[the per-corner tables](per_corner.md).

**The control's seeded defect is now an extra 1.5 pF at the degraded lane's receiver pad
node** (`rxp`; `Cdeg` in `edge_lane_deg.inc`), 2.5x the channel's 0.6 pF of distributed capacitance and 15x the 0.1 pF far-end load
declared at the receiver pin (T-24). Through 2026-12-05 the `edge_lane_deg.inc` header said
"2.5x the channel's own 0.6 pF" and "no size of it detects"; both were superseded by this paragraph
and DR-0035 (the second holds only at the sizing corner up to 8 pF), and the 2026-12-08 re-run
corrected the header (#518). The header is inside the hash `check_netlist_closure` pins into both
control reports, so the 2026-12-05 record copies keep the old one, as they were run. Through
2026-11-23 it was 500 fF at `rxi`, the receiver input behind `XResd`. PR #374 (DR-0031) gave
the bench the implemented `aib_tx_data`, which drives PAD directly instead of through a
second `XResd`, and on that bench the old control no longer detects: the #435 re-run read
`not_detected` on both rows (T-15 0 of 900 and T-16 4 of 900 degraded draws outside the limit;
issue #493). Both benches time the mid-rail crossing of the RX pad node, and a capacitor behind
`XResd` (about 165 ohm) loads that node only through the resistor. The single-corner sizing
sweep `records/20261205T103000Z-ctl-sizing/` shows the consequence (mos_tt, 1.20 V, 27 C, no
Monte Carlo; `gen_mc.py` derives its decks from the two control benches, so it stays a sweep
of the bench the controls run):

| seeded node | extra capacitance | T-15 shift | T-16 shift |
|---|---:|---:|---:|
| `rxi` (2026-11 defect) | 0.5 pF | +18.8 ps | -16.2 ps |
| `rxi` | 8 pF | +31.7 ps | -26.5 ps |
| `rxp` (adopted) | 0.5 pF | +43.2 ps (0.72x) | -36.4 ps (1.21x) |
| `rxp` | 1 pF | +85.9 ps (1.43x) | -73.3 ps (2.44x) |
| `rxp` | **1.5 pF** | **+124.2 ps (2.07x)** | **-108.4 ps (3.61x)** |
| `rxp` | 2 pF | +162.5 ps (2.71x) | -142.3 ps (4.74x) |

Shift is against the healthy lane at the same corner; the ratio is to the row's limit (+-60 ps
/ +-30 ps). At `rxi` the shift converges instead of growing: 16x the 2026-11 size is still
inside both limits at the sizing corner, so no size up to 8 pF detects there (no other corner was swept at `rxi`). At `rxp` it grows with
the capacitance. **1.5 pF is the smallest sweep point at which both rows clear their limit by
at least 2x at the sizing corner**, and the margin holds over the grid: every control draw at
every corner is outside its limit (T-15 control mean +134.1 ps, range +81.8 to +212.4 ps;
T-16 -109.0 ps, range -164.8 to -72.9 ps), and the corner with the smallest absolute control mean, `ff/1.320V/-40C`,
still clears it by 1.42x (T-15, mean +85.3 ps) and 2.62x (T-16, mean -78.6 ps). `klt yield`
reports `detected` for both (control yield 0 of 900 against nominal 1.0). Not established: the
smallest defect either bench detects.

**The T-13 / T-14 TX-skew controls (#136) do not share the exposure.** They seed 2 pF on the
measured TX pad node itself, with no resistor between the seeded node and the timed one. A
single-corner probe of their direct-drive decks (PR #168 head `ed250dc`, mos_tt, 1.20 V, 27 C,
local, unrecorded) reads +159.0 ps on T-13 (3.97x the +-40 ps limit) and -146.5 ps on T-14
(7.33x the +-20 ps limit), so no change is carried into #136 or #447 beyond this reading.

## T-19 (receiver capture window, BOTH)

Bench `capture_window/tb_t19.cir` (generated by `capture_window/gen_t19.py`; `gen_t19.py --check` and
`test_t19.py` keep it fresh, and CI runs `test_t19.py` -- `gen_mc.py --check` covers the two T-19
requests, not the netlists): `design/aib_rx_data.spice` as drawn driving D of the PDK
`sg13g2_dfrbpq_1` (the flop `design/synth/` maps the RX capture register to, vendored verbatim as
`capture_window/sg13g2_dfrbpq_1.inc`). One transient sweeps the data edge across the clock edge in
10 ps steps, first rising data (setup), then falling data (hold); the flop output flips at the first
failing / first capturing cycle and a staircase source reads the offset back. A klt netlist body cannot
carry a `.control` loop, so this is a swept-offset transient, not a bisection. Aperture = setup + hold at the
D-pin 50 % crossing, per draw, on one posedge flop instance. A boundary
requires adjacent capturing and failing offsets within the −400 to +100 ps
sweep. Measured cost is about 12 s of ngspice per unit. Limit: one-sided 150 ps with
`target_sigma` 7. 45 corners x 20 draws = 900 samples (the 20-draw pilot verdict asked for 183), seed 4430;
negative control: the flop clock edge ramps over 1500 ps instead of 100 ps, 900 samples, seed 4431.
The November 12 and December 28 records report detection. The November 23 record reports the
degradation as undetected (see below).
Both ran on the batch fleet (`--backend batch --wait-for-capacity 600 --max-units-per-job 58`).

**November 12 inverter, pre-layout D-pin test: pass.** Pooled over the grid the aperture has mean 27.6 ps and
sigma 12.5 ps (sigma-to-spec 9.8 against 7); worst draw 68.6 ps (sf, 1.08 V, -40 C); 900 of 900 draws under
150 ps. The control alone fails the historical gate (sigma-to-spec 2.6; 12 draws over 150 ps,
72 outside the sweep window recorded as errored). Its `yield.json` empirical estimate uses
816 of the 828 evaluable draws. The distribution is not normal, so the empirical yield and the worst draw are the
tail diagnostics. `klt yield` pools the 45 corners as for T-10. Its negative control
verdict is `detected`. The recorded 9.8 describes this D-pin test.

The ideal 100 ps edges drive the receiver cell directly and the flop clock.
The node named `pad` is downstream of the omitted pad protection. The
historical matched-cell estimate in DR-0021 therefore starts at the
receiver-cell inputs. A pure delay change shifts setup and hold in opposite
directions, so the control degrades the clock edge instead.

**November 23 split receiver (#398, `records/20261123T094302Z-t19/`), archived
pre-layout D-pin verdict: fail.** At the first hold offset
(`cw.ys = −0.400 V` on the staircase, encoding −400 ps), the bench has no preceding failing cycle. This clips 405 of 900 draws
across 24 corners, including all 151 reported values over 150 ps, the maximum
of 541.2365 ps and every draw in the eight above-limit corner means. The
remaining 495 draws have a maximum of 32.8338 ps. Neither the archived
pooled score nor the unclipped subset establishes the physical aperture over
PVT. The November 23 `yield.json` gives 83.22 % nominal empirical yield and
92.33 % for the deliberately degraded clock; the negative control verdict is
`not_detected`. For the pin re-run, verify both setup and hold brackets on each draw and
extend the sweep wherever either bracket is missing. DR-0042 has since
changed the receiver.
The D-pin records remain available. #591 completed the changed-cell re-run,
#190 the sizing study and #670 the full RX-pin result under [DR-0021](../../spec/decisions/0021-t19-reference-node.md).
For #670, retain the signed setup and hold brackets for all four pairings
on each draw. Apply the capture deadline and stable voltage criterion of
decision 5 at both ends of every bracket and require a detected negative
control, including late Q at each edge and data polarity. Decisions 3 and 5
bound the effect of sweep resolution and require finer sweeps when the verdict
is uncertain. Grade fixed-corner local mismatch and the shared-process
population at each of the nine supply/temperature points separately with
the same one-sided 7σ margin rule. Decision 6 uses the signed upper
requirements translated into the common phase coordinate for T-20 analysis.

**2026-12-28 re-run on the DR-0042 cell (#591, `records/20261228T041846Z-t19/`): recorded D-pin pass.** Same bench,
counts and seeds (`capture_window/run_t19.sh`, both legs on the batch fleet in one pass each, 16 + 16 jobs).
`klt yield` pass at the one-sided 150 ps limit / 7 sigma: sigma-to-spec 10.63 (lower bound 10.14),
0 of 900 draws over 150 ps, no corner mean over it (widest 51.0 ps at `sf/1.080V/-40C`), worst draw 66.1 ps,
sample size sufficient (required 183), negative control detected (the 1500 ps clock edge: 26 of 900 control
draws over 150 ps, control mean 97.2 ps). Pooled mean 24.4 ps, sigma 11.8 ps; every capture boundary lies
inside the sweep window (11 draws at `fs` corners read -0.2 to -2.1 ps, the 10 ps step's quantisation, as
the pre-adoption record's 4 negative draws did). Against the 2026-11-23 record every figure is inside the
budget, and the aperture is as tight as the inverter cell's (20261112T082047Z-t19: mean 27.6 ps, sigma 12.5
ps). The distribution is again not normal (Anderson-Darling rejected), so the empirical yield and the worst
draw are tail diagnostics, and `klt yield`'s caveats stand: the yield is bounded from below (at least 99.59 % at
95 % confidence), not stated as 100 %, and the pooled estimate is a worst-case envelope over 45 populations.
DR-0042's balanced PMOS pair, adopted for the
*extracted* T-01 failure, removes the slow `d1` fall through the half-width restore inverter (clock-path
`t02_cr_df` max 1200.6 -> 621.3 ps, `sim/clock-path/records/20261228T023238Z/`) and the D-pin
re-run has resolved the old sweep saturation. The failing record stays committed as append-only
evidence; the D-pin bench, limit, seeds and counts are unchanged. The new record contributes
supporting evidence on the changed cell. The RX-pin aperture (#670) and slew sensitivity (#198)
remain unmeasured.

## Statistical conventions and open assumptions

- T-13 through T-16 use signed crossing-time differences (mid-rail `0.5 * VDD` on both data
  lanes for T-13/T-15; data mid-rail to differential clock zero crossing `V(clk) - V(clkb) = 0`
  minus 0.5 UI for T-14/T-16) with request limits `+-bound` and `target_sigma` 7 on each side
  (DR-0019). The choice of population for closure and the common-window skew charge for T-20
  remain open. For RX skew, the per-corner rule is in [DR-0035](../../spec/decisions/0035-t15-t16-negative-control-seeds-the-receiver-pad-node.md).
- The historical T-19 D-pin runs (#138) used a one-sided 150 ps limit at
  `target_sigma` 7. They sampled only the posedge flop. The 10 ps sweep
  step gives up to ±5 ps per bracketed boundary and ±10 ps on their sum.
  The pin campaign needs both edges and the per-corner gate in DR-0021.
