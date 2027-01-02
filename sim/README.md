# sim

Simulation toolchain pin and the PDK/OSDI smoke. No design value lives here.

## PDK pin

`sim/pdk.json` names the IHP-Open-PDK release (`v0.3.0`) and its tarball
SHA-256; the OSDI toolchain pins live only in
`sim/harness/common/build-osdi.sh` (read them with `--print-pins`). Every
record under `sim/` traces to those pins. Records are append-only: a new run
is a new directory, and an earlier record is never edited.

## PVT-FULL corner bundle

`sim/pvt_full.py` is the repo's one encoding of the PVT-FULL grid that
`spec/target-spec.md` defines: the MOS corner -> (poly-resistor section, diode
section) table, the VDDIO and temperature lists, the four OSDI models, and the
`corners` object every request generator builds from them. The resistor and
diode sections follow the MOS corner (tt/sf/fs: `res_typ`/`dio_tt`, ss:
`res_wcs`/`dio_ss`, ff: `res_bcs`/`dio_ff`); `mos_sf` and `mos_fs` are mixed MOS
corners with no matching resistor or diode section, so they take the typical
ones. Stdlib only; no PDK is needed to import it.

`gen_channel_eye.py`, `gen_clock_path.py`, `gen_mc.py` and `gen_dc_static.py`
all import it rather than restating the table, and
`scripts/ci/check_corner_bundles.py` (CI) checks every committed request under
`sim/` and `layout/` against it, so the copies cannot drift apart again (the
item 7 pex benches under `layout/pex/benches/` re-run the item 5 corner grid, so
they carry the same corner object). The four families
write two request shapes -- a bare MOS section name for the transient benches,
an explicit `{lib, section}` pair (plus `_mismatch` for Monte Carlo, plain
`mos_<corner>` for dc-static) -- and both come out of the one table.

Records under `*/records/` (in either tree) are **not** checked and are never
rewritten to match: they are append-only evidence and keep the request they were
run with.

## OSDI device models

The PDK ships the PSP103 and `r3_cmc` Verilog-A sources, not `.osdi` binaries.
`sim/harness/common/build-osdi.sh` is vendored byte-for-byte from
`2AMLogic/sg13g2-bandgap` at `3d33554f84721ffd7cb1d7aafbc41f51e5aaee5e`
(`sim/tools/build-osdi.sh`; pinned in `reuse.lock.json`). It sources
`sim/harness/env.sh`. No `.osdi` is committed; `sim/build/` is gitignored.

## Reproduce

From a clean checkout:

```bash
sim/harness/common/fetch-pdk.sh                  # checksum-verified fetch into sim/build/pdk
source sim/harness/env.sh                        # exports PDK_ROOT, PDK
SG13G2_TOOLS_CACHE=$PWD/sim/build/cache sim/harness/common/build-osdi.sh
sim/pdk-smoke/run_smoke.sh                       # writes sim/pdk-smoke/records/<UTC>/
```

A tarball checksum mismatch aborts `fetch-pdk.sh` (exit 4) and leaves no
install behind. `build-osdi.sh` likewise refuses an unverified compiler.

## Record harness

`sim/channel-eye/run_channel_eye.sh`, `sim/clock-path/run_clock_path.sh`,
`sim/dc-static/run_dc_static.sh` and `sim/redundancy-mux/run_redundancy_mux.sh` are thin
entry points over one shared procedure, `sim/harness/batch_record.sh`: resolve the PDK, check the
generated files are fresh, refuse an existing record directory, submit **one** `klt sim
--backend batch` request with `--wait-for-capacity 600`, scrub the fleet bucket name out of
the captured stderr, classify the exit code, copy the request and bench into the record,
post-process the report and write `record.json` (`sim/harness/write_record.py`). The entry
points pass only what differs between the families: the request, the record suffix,
`--max-units-per-job`, the bench files to copy, the generator to `--check`, the row grouping,
and the family's
own `record.json` fields. None submits anything itself, so a fleet-handling fix lands once
(#189; the two original copies had drifted apart on four fleet behaviours).

**All three item 5 (analog) batch families are on it.** dc-static was the last one recorded by
hand, from a README recipe, and its four records have four different shapes — none holding
the request or the bench, none recording `klt_exit_code`, and the one the manifest cites
holding no `record.json` at all (#228). Those four are append-only evidence and are
unchanged; `run_dc_static.sh nominal|esd-diode` is the procedure for the next run.

A tool or fleet error writes **no** record (exit 6) and prints the
`CHANNEL_EYE_WORK=<dir> CHANNEL_EYE_RESUME=1` line that retries the same batch jobs
(`CLOCK_PATH_*`, `DC_STATIC_*` and `REDUNDANCY_MUX_*` for the other three runners); there is
no local fallback. Two reports are that error rather than a result: klt's summary sentence
`were submitted but never launched`, and a report with a `batch_job_failed` or `lost_shard`
diagnostic on any corner (#526, #570: a batch job failed before any simulation ran or a shard
was lost, which klt also reports as exit 4 — the same exit code as a genuine unmeasurable
result, which ran an engine and is still recorded). A successful `--resume` prints the same
`never launched` words per shard it recovers, and that record is kept. The redundancy-mux
record of 2026-11-13 is exactly that case: the first submit left one of 15 shards unlaunched
and wrote nothing, and the retry launched it and kept the record.

**Pacing.** Every family request here states `batch.max_concurrent_jobs: 6`
(`gen_common.FLEET_MAX_CONCURRENT_JOBS`, #591): the channel-eye, clock-path and T-19 requests
join the T-10, T-16 and item 7 link requests that already carried it. Unpaced, every shard of
a split holds a launch reservation against the fleet's shared vCPU budget from the start and
all of them draw on the one `--wait-for-capacity 600` deadline, so on a contended fleet the
later shards are `lost_shard` before any launch is admitted; under the cap each shard's wait
starts with its own launch and a campaign holds six reservations at a time. The 2026-12-28
re-runs (#591) were submitted that way against a queue of 20 to 37 waiting launches: the
dc-static job, the three clock-path legs and the channel-eye nominal request landed through
the `*_RESUME=1` retry the harness prints (two to six passes each, every completed unit
kept in the checkpoint), and the channel-eye nominal request was re-packed to the spread
request's shape (`CH_TIMEOUT_S`, 45 corners in 6 jobs of 8, from 45 one-unit jobs) because
one-unit jobs launch at a crawl on such a queue. The spread campaign (23 jobs) landed the
same way on 2026-12-28 (`records/20261228T043326Z-ch-spread`: a first pass that lost its
23rd shard to `batch_no_capacity`, then the resumed pass that harvested the other 172
units), and so did the T-19 Monte Carlo (`sim/mc/records/20261228T041846Z-t19/`, one pass
per leg). No sim re-run of #591 is open; of its pex legs the pin campaign has run
(`layout/pex/records/20261228T045443Z`) and the column campaign is the one still open.

**Job count (#713).** Pacing bounds how many reservations a campaign holds; it does not
reduce how many admissions it needs, and on 2027-01-01 and 01-02 admissions were the scarce
thing: the 15-job clock-path CH request collected 2 shards in 42 minutes on the first day and
had none of 12 launches admitted in 22 minutes on the second (six refused after the full
600 s wait, six stopped while still waiting), the 23-job spread launched nothing in 9
minutes, and the 3-job L2 request landed in 11. Each request's `timeout_s` is therefore chosen against its measured
per-corner cost so the grid packs into as few jobs as the fleet's rule allows:

| Request | Measured per corner | `timeout_s` | Corners per job | Jobs (was) |
|---|---|---:|---:|---:|
| clock-path CH | 4.8-5.6 s | 220 | 15 | 3 (15) |
| clock-path L1 | 3.5-5.6 s | 77 | 45 | 5 (15) |
| clock-path L2 | 3.7-5.4 s | 220 | 15 | 3 |
| channel-eye CH | 26.9-38.4 s | 232 | 15 | 3 (6) |
| channel-eye CH spread | 35.4-39.1 s | 232 | 15 | 12 (23) |
| channel-eye L1 | 26.0-31.5 s | 232 | 15 | 9 (20) |
| channel-eye TC | 22.3-37.3 s | 232 | 15 | 3 (45) |

The re-packed clock-path CH request landed on its first pass in 11 minutes
(`clock-path/records/20270102T001738Z`), and the re-packed L1 request in 15
(`clock-path/records/20270102T035442Z-l1`: all five jobs admitted together, 14 minutes after
the harness started). channel-eye TC takes the CH pair's timeout and packing since 2027-01-02 and
landed with it the same day (below). channel-eye L1 takes the same pair, 9 jobs instead of 20. The item 7 pin legs take their cap the same way
(`layout/pex/run_pex.sh`: one job per side) and landed that way in 24 minutes
(`layout/pex/records/20270102T041115Z`, six jobs one after another, each admitted in 2 to 4
minutes). The link legs are packed per leg (`gen_pex_benches.py`, `units_per_job`): no
three-corner extracted channel-eye job has run longer than 344 s and no clock-path one longer than
96 s, so they take 6 and 15 per job. The column leg keeps 3: its three-corner jobs run up to 941 s.

Packing did not decide the rest of that day. Everything submitted before 04:36Z was admitted
(L1 and the pin legs above). After it: the 30-job column leg had no launch admitted in 16
minutes, with three launches refused once and waiting to retry, and was stopped before any
shard launched; the 12-job channel-eye spread ran one job in 38 minutes, lost three to the
600 s capacity wait and left eight mid-launch when the client gave up. Neither wrote a
record. The three-job channel-eye TC request had all three launches refused once, then two admitted 16 minutes after the start and the third refused after its 600 s wait; the harness's resume line ran the last 15 units in one more job and the record landed 28 minutes after the first start (`channel-eye/records/20270102T055608Z-tc`). The sample does not separate how full the fleet was
from how many launches a campaign had waiting: the admission preview counts a waiting launch
against the shared vCPU budget (2AMLogic/2am#10327), and the only preview that answered in
that session (03:54Z) already showed the budget exceeded.

**Launchers share the submitting session's CPU (#713, 2027-01-02).** A dispatched session on a worker
runs in a cgroup capped at one CPU (`cpu.max`). One admission decision made 53 AWS CLI calls in
sequence at 12:06Z, about 0.6 s of CPU each, because every stranded fleet hold is looked up
(2AMLogic/2am#10366), and a launch decides twice. With 12 launchers waiting, the calls ran at about
4 s each and no launch of a 12-job spread and a 15-shard column side was admitted in 30 minutes,
although the preview showed 320 of 1,024 vCPU free. Started again with `CHANNEL_EYE_MAX_JOBS=3`, the
same spread had its first three jobs launched in 12 minutes, with cancellations still running beside
it. So on such a host keep two to four launchers waiting in total, and run nothing heavy beside them:
`CHANNEL_EYE_MAX_JOBS` / `CLOCK_PATH_MAX_JOBS` (and the other families' `<PREFIX>_MAX_JOBS`) and, for
the link and column legs, `PEX_MAX_JOBS` pace one run without touching its committed request.

A pass in which **no** shard launched cannot be resumed on the pinned klt 0.10.0: `--resume`
finds each shard in state `launching`, waits for a `status.json` that never comes and launches
nothing (fixed upstream after the pin: klayout-tools#11574, #12370, #12400). Start that leg
over from an empty work directory; resume only a pass whose shard map shows a launched or
collected shard.

A resume also passes `--hosts 1`: klt 0.10.0 splits the remaining units over the request's
`remote.hosts` again, which turned channel-eye L1's last 15 units into 9 jobs (klayout-tools#12666).

`rows` is grouped by spec row. channel-eye and clock-path declare `spec_row` on each
measurement in the request, so the post-processor reads the grouping straight off it.
dc-static declares none and all its graded measurements are step-level, so the report names
them `<step>.tNN_*` where a request would say `tNN_*`; its entry point hands the harness a
`--row-map` of name prefixes instead (one prefix may name two rows — `t07_t28_ipin_a` grades
T-07 and T-28). That resolves the rows without editing the committed request bytes the cited
record was run from; adding `spec_row` tags there would change them and is a separate,
deliberate re-run.

An archived deck's `.include` strings are relative to the bench staging directory
(`sim/<family>/`), not to the record directory it is archived in — the deck is copied
verbatim from the staged bench, so a re-run from a record may need one include repointed at
the record-local copy beside it (`scripts/ci/check_record_includes.py` fails CI when an
include resolves from neither place, so a cleanup cannot delete a staging-dir sibling
silently).

```bash
sim/harness/test_batch_record.sh            # the procedure, against a stubbed klt sim
                                            # (+ the dc-static entry point and its row map)
python3 -I sim/harness/test_write_record.py  # replays every committed harness record (no dc-static one exists yet)
sim/channel-eye/run_channel_eye.sh ch --dry-run   # what an entry point passes; submits nothing
```

Both self-tests are PDK-free, fleet-free and offline, and neither writes under `records/`.
`write_record.py` collects job ids from `environment.remote.job_id` **and**
`environment.remote.fleet[]`, so a sharded run (what `--max-units-per-job 1` always produces)
records them. Records written from 2026-11-13 carry a `batch_job_ids` list and a
`runner_klt_version` list; the five channel-eye records committed before that keep
`"batch_job_id": null` and `"runner_klt_version": null`, because the runner that wrote them
read only `environment.remote.job_id`, which a sharded run never sets. Those records are
append-only evidence and were not edited: their job ids are in each record's `klt.stderr`
and in the 45 `fleet` entries of its `report.json.gz`.

`sim/harness/row_summary.py` labels each row's binding corner as `<process>/<supply>/<temp>` (plus
`/<params>` when a `corners.params` axis is present), collapsing equal named rails to
`<voltage>V` and keeping a bare supply segment (`1.080V`, `novdd`) verbatim. Records written
before #185 label the binding corner `<process>/mixed/<temp>` across channel-eye, clock-path
and the other families sharing this post-processor because of a post-processor labelling bug
(`short_corner()` did not strip `klt`'s trailing `V` on the final named rail before comparing
values and treated bare supply segments as an empty rail set). Those records are append-only
evidence and were not edited: the rails in those runs were equal at every corner, the supply is
recoverable from `corner_id` in each record's own `report.json.gz`, and the benches did not
change.

**A record's `README.md` is narrative, not a measured datum.** Every data file in a record
directory is frozen once committed, but a record README's *prose* may be corrected against
the record's own data — and has been: `3cceaea` corrected the T-17 graded count in
`clock-path/records/20261113T095936Z/README.md` after PR #178's review, and the
20261113T174852Z README was corrected the same way in PR #249. `check_sim_append_only.py`
permits this against a pull request's base, where a record added by that pull request reads
as an addition. On a `push` event CI compares against the **previous push on the branch**
instead, so correcting a newly-added record's README inside its own pull request makes that
one push's `evidence` job fail even though the pull-request job passes; the next push that
leaves record files alone clears it. The checker's docstring already says READMEs "may
change", which its `is_record()` does not implement for a README nested in a record
directory. Correct the prose, never a datum, and only before the record merges.

## T-01 receiver margin probe (issue #591)

`sim/channel-eye/t01_rx_margin_probe.py` is the pre-layout diagnostic DR-0041's closure step
needs: the committed CH-3MM-RC bench, request and T-01 sampling grid, unchanged, with a candidate
`aib_rx_data` in place of the committed cell and the diagnosed wire capacitance added to ground
inside it. It is a diagnostic, not a record: one corner on the local ngspice, two or more on the
batch fleet. The grade of record is the batch family above.

```bash
source sim/harness/env.sh
python3 -I sim/channel-eye/t01_rx_margin_probe.py --caps d2=2.35f,d1=2.74f            # committed receiver, binding corner
python3 -I sim/channel-eye/t01_rx_margin_probe.py --rx cand.spice --caps d2=2.35f,d1=2.74f \
    --corner ss:1.08:-40 --corner sf:1.08:-40 --corner fs:1.08:-40 --corner ss:1.08:27 \
    --corner sf:1.08:27 --corner fs:1.08:27 --backend batch                           # a candidate, six corners
python3 -I sim/channel-eye/t01_rx_margin_probe.py --rx cand.spice --caps d2=2.35f,d1=2.76f \
    --corner <15 corners: one per process for each of 3 supply, temperature pairs> \
    --backend batch --json probe.json --report report.json --keep                   # all 45, kept
python3 -I sim/channel-eye/t01_rx_margin_probe.py --selftest                          # no klt, PDK or ngspice
```

It stages a copy of the bench under `sim/build/` with the candidate receiver, narrows the committed
request to the corners named (their process, supply and temperature values, crossed), and adds one
sample counter per phase beside the committed `t01_bit_err_ph*`, so a phase that selected fewer
than 127 samples is refused rather than read as open. `--diagnose` adds report-only operating-point
rows of lane A's receiver, `--report` keeps klt's own report of every measurement and `--keep`
leaves the staged bench and request in place. The committed measurements are compared against the
generator first, so `t01_bit_errors` is the item 5 measurement.

**What it showed (2026-12-24, klt 0.10.0, the committed cell at `9d1537a`; local single-corner
runs, simulated, not records).** With 2.35 fF at `d2` and 2.74 fF at `d1`, the committed receiver
leaves one open phase at `ss/1.08V/-40C`, as DR-0041's schematic control does. A crossing trace of
that run puts the RX pin at 248–252 ps after the TX-input edge for both polarities, the DOUT rise
at 360–459 ps and the DOUT fall at 1312–1322 ps. At this corner `vrn` is 0.540 V and the tail node
11.7 mV: the pair conducts about 10 µA at `vrn`, and the mirror's copy of it charges `d1` at about
0.8 V/ns, while the input device at full overdrive discharges `d1` several times faster. The eye
is the interval between those two lags, so the fall alone sets its width. Skewing the restore
inverter cannot redress it, because its trip point cannot fall below the NMOS threshold, which is
what is high at this corner. A second PMOS pair from VDDIO, gates on `PAD` and `vrn` and drains on
`d1` and `d2` (`XMpp`, `XMpn`, 0.75 um / 0.25 um each), carries no net current into `d1` at the
trip point and adds a full-overdrive pull-up when the pad is low. With the same fixture it leaves
10 open phases at `ss/1.08V/-40C` and 9 at `fs/1.08V/-40C`, both at 0 errors.

**The candidate at all 45 corners (2026-12-24, klt 0.10.0, batch fleet, simulated;
[`records/20261224T054744Z-t01-rx-candidate/`](channel-eye/records/20261224T054744Z-t01-rx-candidate/README.md),
decided in [DR-0042](../spec/decisions/0042-t01-receiver-change.md)).** With 2.35 fF at `d2` and
2.76 fF at `d1`, at least the issue's acceptance values on each node, the candidate passes
`t01_bit_errors` = 0 at 45 of 45 corners with 6 to 12 open phases: the committed cell's count
without any fixture at 21 corners and more at 24, fewer at none. Without the fixture it passes at
45 of 45 as well, with the committed count at 43 corners and more at 2. Every other CH row is
inside its limit at every corner; T-09, T-15, T-16 and T-18 are read at the pins and are identical
to the committed record, and T-26 moves from 0.707 to 0.700 pJ/bit at its binding corner. Since
2026-12-24 the cell is in `design/` (`design/aib_rx_data.spice`, `sha256 b73d51e4…`, byte-identical
to the staged candidate) and drawn on stream `f9d84ab6…` (DR-0042, "Adoption"); the netlist, the
LVS references, the stream and the records that cite them landed as one closure.

## pdk-smoke

`sim/pdk-smoke/` runs one corner (`mos_tt`, 27 C) with a single local
`ngspice -b`: DC operating point and an Id-Vgs sweep for `sg13_lv_nmos`,
`sg13_lv_pmos`, `sg13_hv_nmos` and `sg13_hv_pmos`. **Smoke only**: W/L,
supplies and sweep ranges are arbitrary and set no spec value. Each record
holds `netlist.cir` (deck snapshot), `ngspice.log`, and `record.json` (PDK
tag, ngspice and OpenVAF-R versions, per-device convergence).

Tool note: the worker's `ngspice` is `ngspice-46`; it loads the PSP103 OSDI
models built by the pinned OpenVAF-R. The PDK's `versions.txt` documents 43.

## rtl-synth

`sim/rtl-synth/records/20261023T171257Z/` is a dated Yosys synthesis smoke of
`rtl/aib_datapath.v` (N = 20 and N = 8, typ 1.20 V 25 C). It is kept as recorded history,
append-only. For N = 20 it is superseded by `klt synthesize` (`design/synth/`), which is
guarded by the hash chain checked in CI. Its generator, `run_synth.sh`, was removed; it is
in git history at `4bfc8fc`. The N = 8 and typical-corner mappings exist only in that
record; N = 8 function is covered by `verification/klt/datapath_n8.json`.

## Item 5 / analog: the declared row set

The item 5 grader counts twelve of the 18 declared analog SIM rows as covered from ten
cited records. Item 5 reads `unmet` / `partial_coverage` with six declared gaps. Each record
gives its backend and corner grid.

| family | record | rows covered |
|---|---|---|
| dc-static | `dc-static/records/20261231T193431Z/report.json.gz` | T-06, T-07, T-08, T-11, T-28 (the adopted TX predriver sizing, #713) |
| channel-model (CH) | `channel-model/records/20261121T000100Z/report.json` | T-12 |
| esd-transient (data RX) | `esd-transient/records/20261224T114521Z/report.json` | T-25 |
| channel-eye (CH, nominal) | `channel-eye/records/20270101T193746Z-ch/report.json.gz` | T-15, T-18, T-26 (the adopted TX predriver sizing, #713; `20261228T022948Z-ch` is the previous sizing) |
| channel-eye (CH, spread, declared 100 fF load) | `channel-eye/records/20270102T125505Z-ch-spread/report.json.gz` | T-16 on the adopted predriver sizing (#713: 23.08 ps worst margin; 23.00 ps on the previous sizing, `20261228T043326Z-ch-spread`) |
| clock-path (CH) | `clock-path/records/20270102T001738Z/report.json.gz` | T-17 CH passes on the adopted TX predriver sizing (#713: -0.622 % worst, 2.378 pp margin; -0.414 % on the previous sizing, `20261228T023238Z`). The manifest retains its TC gap. |
| clock-path (TC) | `clock-path/records/20270102T035442Z-l1/report.json.gz`, `clock-path/records/20270101T195523Z-l2/report.json.gz` | T-17 passes the modeled L1 and L2 sweeps, both on the adopted TX predriver sizing (#713). L1: -0.671 % worst, 2.329 pp margin (-0.526 % on the previous sizing, `20261228T031448Z-l1`). L2: +1.978 % worst, 1.022 pp margin (+2.157 % on the previous sizing, `20261228T015247Z-l2`). |
| channel-eye (CH, sampled bits) | `channel-eye/records/20270101T193746Z-ch/report.json.gz`, `channel-eye/records/20270102T125505Z-ch-spread/report.json.gz` | T-01 sampled-bit comparison on the adopted predriver sizing (#713): 0 bit errors at 45/45 nominal corners and at 180/180 across the R/C spread |

The channel-eye, clock-path and channel-model records' measurements carry `spec_row` tags, so the grader
derives their coverage from the envelope and catches a wrong `rows` entry. **The dc-static
report has no `spec_row` tags**, so its five cited rows are `asserted` in `detail.row_sources` —
taken on this manifest's word, with nothing in the grader checking them. They were checked by
hand against the report; see `signoff/README.md` ("The declared row set is load-bearing, not
decorative") for the per-row measurements and bounds, and re-check them there whenever a
dc-static `rows` entry changes. Tool gap: `2AMLogic/klayout-tools#5462`.

The grader still takes the manifest's word, but the grouping itself is no longer unchecked:
`sim/harness/test_batch_record.sh` case 8 runs the record harness over a historical dc-static
`report.json` and checks that `run_dc_static.sh`'s prefix map reproduces the six bench rows,
their 45-corner pass counts and T-24's binding corner (#228). The data RX schematic
contributes a T-24 reading. Signoff also requires clock-pin and extracted-load evidence.

The **TC** channel-eye record (`channel-eye/records/20261110T083756Z-tc/`) is deliberately
**not** cited: it carries the same row ids from the test configuration, and item 5 would then
mix a modeled-channel claim with a test-configuration one. `spec/test-configuration.md` keeps
those apart.

**Declared gaps.** A gap keeps item 5 / analog `unmet`; it is not a deferral of the row.
T-09 and T-17 pass on CH and retain TC gaps. The table also lists the T-24
pin-capacitance gap and three rows awaiting their original measurements. **T-12 is not a gap** (DR-0029, proposed): the channel-model conformance family
`sim/channel-model/` (below) covers it. T-02, T-04 and T-05 are no longer declared: DR-0026 removes the T-02/T-04 `SIM`
legs and DR-0028 removes T-05's (no bound exists in the specification for any of the three),
so the "plain `SIM` leg" rule yields this 18-row set mechanically. T-05's measured load and
delay stay reported evidence (DR-0023, DR-0028): DR-0024 read them and placed the remap ahead of the TX input
register (#232), so they are the evidence for a *rejected* in-lane placement and report into no row — the
register re-times the remap, so T-05's common term in T-20 and select-dependent term in T-13 are both zero by construction.

| row | why no envelope covers it | issue |
|---|---|---|
| T-09 | CH passes. L1 needs a current-cell rerun and extracted routing. L2 exceeds the peak excursion limit at four pins. | #446, #182 |
| T-17 | Duty-cycle distortion passes at all [45 CH](clock-path/records/20270102T001738Z/rows.json), [225 modeled L1](clock-path/records/20270102T035442Z-l1/rows.json) and [45 modeled L2](clock-path/records/20270101T195523Z-l2/rows.json) corners, all three on the adopted TX predriver sizing (#713). L1 still needs route extraction and indirect observation in silicon. L2 uses assumed package parasitics. | #182 (L1 routing) |
| T-20 | no end-to-end `SIM` confirmation and no `ANALYSIS` roll-up; fed by T-21, which is open (T-19 passes on the DR-0042 cell) | #194 |
| T-21 | `SIM` half of the dll-interface contract; this repo does not design a DLL (DR-0020) | #195 |
| T-24 | data RX passes schematic (86.57 fF worst case with the DR-0034 secondary clamp) and fails extracted, 127.3-129.5 fF over three biases x 45 corners on the resized stream as on the pre-resize one ([pin campaign](../layout/pex/records/20270102T041115Z/record.json), uncited in the row map); total load with the ESD diodes the curated deck omits is open | #196, #551 |
| T-24 (clock pin) | capacitance unmeasured: the `aib_io_tx_clk` leg carries no `t24_cpin_ff` rows | #196 |
| T-29 | TC records leave per-group enable and received-bit checks open on the current cells | #446 |

`SIM-MC` rows (T-10, T-13, T-14, T-19) belong to item 6, not here.

### T-12: the conformance family and the ±20 % sensitivity run

`spec/channel/channel_rc.cir` opens "A declared model, not a measured one." The CH-3MM-RC
parameter set is the **input** to T-01/T-09/T-15/T-16/T-18/T-26, so citing it as a covered row
would be circular, so the model is not cited as evidence of itself. What *is* measurable is that
the committed netlist implements the declared table, which nothing checked until
`sim/channel-model/` (#384, below). T-12 is cited from that record under DR-0029 (proposed).

What its grid column also asked for — "PVT-FULL, plus channel R/C ±20 % (DR-0005)" — **has
now been run** (#193): `channel-eye/records/20261113T223804Z-ch-spread/` is PVT-FULL at each
of the four (kr, kc) pairs in {0.8, 1.2}, 180/180 corners with a status, and **all six
dependent rows pass at all four spread corners**. See that record's `README.md` for the
per-row, per-spread-corner table; the headline is that the spread is a shunt-**C** effect
(`kr` moves T-18 by at most 2.8 mV, `kc` by 83.6 mV), that T-15, T-18 and T-26 each bind at
an **off-diagonal** corner (`kr` 0.8 / `kc` 1.2), and that **T-16's margin narrows to 1.3 ps**
against its 470 ps edge, from 10.9 ps at the nominal channel. T-16 still passes; no bound was
relaxed. That 1.3 ps is the historical passing margin: its acceptability was ruled on
2026-11-18 ([the closed
#251](https://github.com/2AMLogic/sg13g2-aib/issues/251#issuecomment-6991500973)) — recover the
margin in the design, with the 470-530 ps window and the declared +20 % channel-C corner
(DR-0005) unchanged. The sizing study the ruling asked for found it: finalist `S07` leaves a
**19.92 ps** worst-case T-16 margin across the four spread pairs
([`channel-eye/records/20261118T220000Z-t16-sizing/README.md`](channel-eye/records/20261118T220000Z-t16-sizing/README.md)).

The spread record documents the earlier pad. The [DR-0031 evidence review](../spec/decisions/0031-adopt-diodevdd-2kv-and-t25-transient.md#evidence-review-2026-12-12--promoted-pad-channel-clock-and-skew)
lists the subsequent nominal and spread runs on both promoted pads.
In a scratch manifest with klt 0.9.0, citing the earlier run
with `rows: ["T-12"]` grades item 5 `unmet` / `invalid_evidence` ("a member names a row
that is undeclared or a declared gap") while T-12 is a declared gap, and `unmet` /
`partial_coverage` with `uncovered_rows: ["T-12"]` once it is not — because coverage is
derived from the `spec_row` tags the report carries, and no measurement carries T-12. The earlier
nominal channel run (`20261123T001529Z-ch`) is also historical.

### The decompressed `report.json` copies

The channel-eye and clock-path records were written with only `report.json.gz`, and the pinned
grader (0.9.0) grades a `.json.gz` citation `unmet` / `unreadable_evidence`
(`2AMLogic/klayout-tools#5452`). Each of those two record directories therefore gained a plain
`report.json`, produced by `gzip -dc` from the committed `.gz` — **no re-run, no new
simulation**, byte-identical content. The `.gz` is untouched, so the `sim/` append-only check
sees only an added file. Verify either copy with:

```bash
gzip -dc sim/clock-path/records/20261123T001348Z/report.json.gz \
  | cmp - sim/clock-path/records/20261123T001348Z/report.json   # silent
```

## channel-eye

`sim/channel-eye/` is the PVT-FULL channel-transient family of the T1 item 5 (analog)
campaign (#42, #53): PRBS-7 at 1 Gb/s through four lanes (data A, its complement B, and the
clk/clkb forwarded-clock pair), each `aib_tx_data` -> `aib_pad_esd` -> link ->
`aib_pad_esd` -> `aib_rx_data` (`.include`d from `design/`, never copied). Rows:
T-01 (bit transfer: each lane's sampled DOUT against its own launched stream over one PRBS
period at a searched sampling phase, #499; the DOUT edge count of #494 is a diagnostic),
T-18 (best 0.40 UI window of the RX-pin eye, height >= 90 mV), T-09 (overshoot/undershoot
peak, and the longest single excursion beyond 0.25 x VOS per pin, both polarities; four RX pins; #501),
T-26 (supply energy per bit of TX, RX and the clock lane shared over N = 20
wires; **simulated**, the record says so), and the single-instance halves of T-15
(opposite-polarity edges on A/B) and T-16 (data edge to center-aligned clock edge, nominal
0.5 UI). The array and Monte Carlo halves of T-14/T-15/T-16 are #44's.

Three separate requests keep the claims apart: `request_ch_1g.json` is **CH-3MM-RC**
(`spec/channel/channel_rc.cir`, nominal kr = kc = 1); `request_tc_1g.json` is the **L2
wire-bond loopback** of `spec/test-configuration.md` (2 nH per wire, 0.5 pF per pin,
declared); `request_l1_1g.json` is the **L1 on-die loopback** (DR-0033), an RC route
emulating the model's R and C with its inductance removed per DR-0009 "Limits"
(`tb_l1.cir`: `chan_rlc` at `l_mm = 0`). L2 grades only T-09 (expected to fail there;
recorded, not relaxed); its T-01 and T-26 are report-only. L1 reports the T-09 peak excursions on A, B, C and CB
and the longest single excursion each polarity makes beyond its threshold within the 127 ns window
(`t09_longest_*`, #501; eight readings, one per pin and polarity).
The RC model omits route inductance.
These observations carry no physical-route T-09 grade. L1 also reports T-26 energy and
T-01 edge counts. Its received-bit comparison is open in #446. T-15/T-16/T-18 are not
observable in either loopback and are not requested. L1 adds a third corner axis
(`corners.params`): the route's −20 %, nominal and +20 % R and C points, zipped so R and C
move together, so its grid is 135 corners against the other two requests' 45. The request declares `remote.hosts = 20`, so `klt sim --dry-run` plans 20 jobs of at most 7
units (3480 s of the 3600 s fleet ceiling), the shape `run_channel_eye.sh l1` submits. Its one
remaining dry-run warning, that the client cannot verify `corners.params` support before launch,
is a tool-side limit of an unpublished runner image identity, not a request defect. Both
loopbacks are **TC** and neither is ever cited for a CH row.
`gen_channel_eye.py` writes `prbs7_stim.inc` and the requests (`--check` for staleness);
the 98 CH measurements are generated, not hand-written.

A fourth request, `request_ch_spread_1g.json`, is the **same CH claim at the declared
+-20 % channel R/C spread** that T-12's grid column asks for (#193): PVT-FULL once at each
of the four (kr, kc) pairs in {0.8, 1.2}, so 45 x 4 = 180 units. It comes out of the same
`request("ch")` builder with only the netlist and an added `corners.params` axis changed,
so its measurements and limits cannot drift from the nominal request. The nominal and spread decks share the
same line and termination. The spread request varies the top-level `ch_kr` and
`ch_kc` parameters. With `ch_device_load=0`, the total at each far pin is
100 fF and the receiver senses that voltage through a unity-gain source. With
`ch_device_load=1`, the attached RX and ESD present their own nonlinear load.
The T-15/T-16 mismatch benches use the device load. The spread axis is zipped
by index, so the four pairs are spelled out as
`ch_kr: [0.8, 0.8, 1.2, 1.2]`, `ch_kc: [0.8, 1.2, 0.8, 1.2]`. All four are run because R
and C spread independently and which combination binds differs by row -- the two diagonal
corners alone cannot bound a row whose worst case is off-diagonal. The corner ids gain a
trailing `params:` segment, which `sim/harness/row_summary.py` splits off to group one row
summary per spread corner into the record's `param_groups` (and so that the segment is not
mistaken for the temperature).

```bash
python3 -I sim/channel-eye/test_channel_eye.py        # generator and bench self-tests
python3 -I sim/harness/test_row_summary.py            # shared row-summariser self-tests
cd sim/channel-eye && klt sim request_ch_1g.json --dry-run   # 45 corners
sim/channel-eye/run_channel_eye.sh ch                 # batch fleet; writes records/<UTC>-ch/
sim/channel-eye/run_channel_eye.sh ch-spread          # the +-20 % R/C spread, 180 units (T-12)
sim/channel-eye/run_channel_eye.sh tc                 # procedure: "Record harness" above
sim/channel-eye/run_channel_eye.sh l1                 # 135 corners (PVT-FULL x 3 R/C points)
```

Corners: the 45-unit PVT-FULL grid of `sim/pvt_full.py` (`mos_{tt,ss,ff,sf,fs}` x VDDIO
1.08/1.20/1.32 V x -40/27/125 C, resistor and diode sections following the MOS corner), built
from that one table rather than restated here. Six supply sources (A/B/clock, TX/RX) sweep
together so the energy of each block is separable.

**Status: no 45-corner record exists yet, and no row is claimed.** Findings from bringing
the bench up on the batch fleet (2026-10-27, `mos_tt`, 1.20 V, 27 C):

1. *`design/aib_tx_data.spice` output PMOS does not conduct.* `XMp ... w=1u ng=28` sources
   no current with the PDK v0.3.0 PSP103 model: with a 10 kohm load, `sg13_lv_pmos
   w=1u` conducts for ng <= 10, is weak at ng = 12 and dead for ng >= 16, while `w=2u ng=14`
   works. With DIN high the pad stays at ~0 V. Every row therefore fails at every corner
   until the cell is fixed (#35's files; not edited here). `control/aib_tx_data_ctl.spice`
   is a diagnostic copy with that one device changed to `w=2u ng=14` (same 28 um total) and
   `tb_ctl_ch.cir` / `request_ctl_ch_tt.json` use it. It is **not design evidence**. (The control copy, its bench and its request were
   later removed; recoverable from commit `103f15e`.)
2. *Even with that copy the four-lane transient does not complete.* At the first clock
   edge the solve aborts (`Timestep too small ... trouble with node "vdd_crx#branch"`,
   ~0.83 ns). Single-lane isolation runs of 3 ns: TX -> channel -> RX without the pad ESD
   cell completes; the pad ESD cell with the RX completes; TX + ESD + channel + ESD + RX did
   not finish in 11 min. The pad ESD path is the suspect; the cause is not isolated.
   **Bisect (issue #60, one corner `mos_tt` 1.20 V 27 C, local, an unrecorded debug probe;
   the netlists came from a probe script, `bisect_esd.py`, at commit `a540af4`, no longer in the tree).** Driver check on `main` @ `85832ba`: with
   DIN = OE = VDDIO the pad is 1.1999 V into 1 Mohm and 1.1918 V into 10 kohm, so finding 1
   is fixed by `5584f0b`. One lane, 3 ns, `tran 2p 3n 0 5p`: no ESD cell completes in 1 s;
   ESD on the TX side only aborts at 2.30 ns, on the RX side only at 0.82 ns, on both at
   1.03 ns (`Timestep too small ... "vrx#branch"`, which names the supply branch, not the
   culprit). Removing one `aib_pad_esd` element from the TX-side-only case: `XMclamp`,
   `XResd`, `XDp1`, `XDn1`, `XDp2` still abort; removing `XDn2` (the 2u x 2u `dantenna`
   on the inner node) completes, as does replacing it with 1 Tohm or 1 fF. With `XDn2` kept
   as a plain diode on the `darea` card, dropping any one of `tt`, `bv`/`ibv`, `rs` also
   completes, while dropping `cj0` makes it abort earlier (0.61 ns). The abort time does not
   move with `gmin`, `abstol`, `vntol`, `reltol` 1e-2, `method=gear`, `klu` or `pivtol`,
   and `reltol` 1e-4 or `tmax` 1-2 ps do not abort but crawl past 100 s. The diode alone,
   driven by a similar RC edge, converges. Reading: the abort coincides with the PDK
   `dantenna` model (long `tt`, large `rs`, breakdown card) on the inner pad node, and is
   marginal rather than tied to one parameter; a bench option does not clear it and a cell
   change in `design/` (#35's lineage) is not made here. Not established: whether the
   PSP/OSDI side or the diode card is at fault, and any other corner.
   **Candidate `XDn2` variants (issue #60, same corner, local, serial, 150 s cap per run,
   ngspice-47 with OSDI; the `v_*`/`vb_*` netlists came from `bisect_esd.py` at commit `a540af4`, no longer in the tree).** Baseline `b10` aborts at
   2.298 ns in <1 s. `dantenna` 1u x 1u, 0.78u x 0.78u (minimum), and 2u x 2u behind a 100 ohm
   or 1 kohm `rppd`: no abort but no completion in 150 s (crawl), so not usable. A
   grounded-gate `sg13_lv_nmos w=1u l=0.13u` with its drain on `PADI` (`XMn2`, the drain
   junction as the diode) completes in <1 s with the ESD cell on the TX side only
   (`vmax` RX pin 1.147 V) and on both pads (1.108 V). Chosen; `design/aib_pad_esd.*` carries it.
   *Design-risk note (reduced ESD is a named risk).* DC at `mos_tt` 27 C, model only: the old
   `dantenna` forward branch is series-resistance limited (5.6 uA at -1 V, 0.19 uA at -0.7 V);
   `XMn2` carries 3.7 mA at -1 V and 0.10 mA at -0.7 V, and leaks 24 pA vs 86 pA at +1.1 V.
   So the model-level clamp to VSS at `PADI` is stronger, not weaker; no ESD level (T-25) or
   capacitance (T-24) is claimed, and an NMOS drain junction is not a characterised ESD
   structure in the PDK. The four-lane transient and other corners are not re-run here (fleet,
   #53). These results are the test configuration (pad ESD in the loop), not the modeled
   channel. Local host note: `/usr/bin/ngspice` 42 cannot load the OSDI v0.4 models; the
   variant runs used an ngspice-47 build.
   **Four-lane abort bisect (issue #94, fleet, `klt` 0.8.0, `--backend batch`, one corner
   `mos_tt` / all supplies 1.20 V / 27 C, `main` @ `3c031e9`; unrecorded debug probes, no
   PVT record).** The four-lane CH (`klt-sim-e77210c8bec8`) and TC (`klt-sim-1a7716fd7b44`)
   requests abort with `timestep_too_small` (CH at 22.4664 ns, TC at 5.69152 ns). The probes
   are `tb_ch.cir` / `tb_tc.cir` with lanes deleted from a copy of `tb_body.inc` (same 141 ns
   `tran 2p 141n 0 5p`, one scratch measurement; the 45-corner requests are unchanged).
   | Probe | Job | Result |
   |---|---|---|
   | CH, lane A only | `klt-sim-881a4cb2c152` | abort at 22.4664 ns, `vdd_arx#branch` |
   | CH, lanes A+B | `klt-sim-0d4b3f644ae7` | abort at 22.4664 ns, `vdd_brx#branch` |
   | CH, lanes C+CB only (the shared `vdd_crx` pair) | `klt-sim-6e3aaf599c15` | completes, 141 ns |
   | CH, lane A, TX-side `aib_pad_esd` replaced by 1 mohm | `klt-sim-d5dc022168c7` | completes |
   | CH, lane A, RX-side `aib_pad_esd` replaced by 1 mohm | `klt-sim-a88d7f1f4a40` | completes |
   | TC, lane A only | `klt-sim-9a51a802416f` | abort at 22.7029 ns, `vdd_arx#branch` |
   | TC, lanes C+CB only | `klt-sim-87b22d364017` | completes |
   Measured: (1) the shared `vdd_crx` supply is not the cause in CH: the C+CB pair alone
   completes, and a single data lane aborts with no shared supply at all, so splitting
   `vdd_crx`/`vdd_cbrx` in `tb_body.inc` would not clear it. (2) The abort sits in the data
   lane, at the same instant with one lane or two (22.4664 ns), 1.4 ns after the first fall
   that ends the 7-UI run of ones (UI 14-20, fall at 21 ns); the alternating clock lanes
   never see such a run. (3) With either pad-ESD cell removed from the lane the transient
   completes, so the abort needs the ESD cell on both pads in the loop, as the #60 bisect
   found for the earlier `XDn2`. The `XMn2` replacement is therefore not shown to be clean
   in a long-run PRBS bench; the earlier 3 ns one-lane check never reached such a run.
   Not established: which `aib_pad_esd` element is marginal now (`XMn2` vs the
   `dpantenna` / `dantenna` / `rppd` / clamp devices), why the four-lane TC aborts at 5.69 ns
   while lane A alone aborts at 22.7 ns (the lane subsets A and C+CB do not reproduce the
   early abort, so it depends on the full lane set), any other corner, and whether the
   marginality is the PSP/OSDI model or the cell. Conclusion for #53: its Revision step 1
   is **not** satisfied; a bench partition does not fix it, and the next step is a cell-level
   bisect of `aib_pad_esd` on lane A (this stimulus) through the `design/` path. No bound
   changed, nothing under `design/` or `spec/` edited, no grid submitted.
   **Cell-level `aib_pad_esd` bisect (issue #94, fleet, `klt` 0.8.0, `--backend batch`, one
   corner `mos_tt` / 1.20 V / 27 C, `main` @ `c3f3f65`; unrecorded debug probes, no PVT record).**
   Lane A only, CH stimulus and channel, both lane-A `aib_pad_esd` instances replaced by a
   scratch copy with one element changed (scratch copies only; `design/` untouched);
   `tran 2p 24n 0 5p`, one scratch measurement (`vecmax(v(douta))`). "Completes" means it passed
   22.4664 ns and reached 24 ns, not that it would survive 141 ns.
   | Probe (both pad-ESD cells) | Job | Result |
   |---|---|---|
   | unchanged cell (control) | `klt-sim-ead411c70b7c` | abort 22.4664 ns, node `xesdr.xdn1.d1#internal` |
   | `XDn1` removed | `klt-sim-992cdbae733c` | completes to 24 ns |
   | `XResd` replaced by 1 mohm | `klt-sim-494cd46dbadd` | completes to 24 ns |
   | `XMclamp` removed | `klt-sim-82799cc6d272` | abort 22.4664 ns, same node (clamp not involved) |
   | `XDp1` / `XDp2` / `XMn2` removed | `klt-sim-1fe34ddf7807` / `-d47a63aeadbc` / `-d2ca69614614` | abort earlier (3.32 / 3.46 / 7.46 ns, `vdd_arx#branch`): these clamp the overshoot, so removal is a different failure and says nothing about the 22.47 ns one |
   | `XDn1` `l=5u w=20u` (same 100 um2) | `klt-sim-0203bb24dda9` | completes to 24 ns |
   | `XDn1` `l=5u w=5u m=4` / `l=3.16u w=3.16u m=10` | `klt-sim-add17770a9e4` / `-4254fe4da764` | abort 3.46 / 3.46 ns (`vdd_arx#branch` / TX `xdn1.d1#internal`) |
   | four-lane CH, `XDn1` `l=5u w=20u`, full 141 ns bench | `klt-sim-6a9f70cebf67` | abort 29.4206 ns, node `pa_09` |
   | four-lane TC, same cell | `klt-sim-039e35b4f3f7` | abort 22.7033 ns, node `pa_09` |
   Measured: (1) the 22.4664 ns abort is localised to the `dantenna` `XDn1` (PAD to VSS, 10u x 10u)
   in series with the `rppd` `XResd`: the trouble node is the RX-side `XDn1` internal diode node,
   and removing `XDn1` or collapsing `XResd` clears it, while removing the clamp does not move it.
   (2) The `dantenna` model is geometry-sensitive: the same 100 um2 as 5u x 20u moves the lane-A
   abort past 24 ns, and the same area as m=4 or m=10 aborts at 3.5 ns. (3) That geometry change
   is **not a fix**: on the full four-lane bench CH only moves from 22.4664 to 29.4206 ns and TC
   stays at 22.70 ns, and both now report the stimulus node `pa_09` (a PWL source node, not a cell
   node), so the lane-A 24 ns "completes" rows are not evidence of convergence over 141 ns.
   Not established: why the abort moves to `pa_09`; whether it is the PSP/OSDI `dantenna` model
   with the PWL stimulus breakpoints, or a real overshoot the ESD diode is clamping; any other
   corner. No `design/` or `spec/` change was made: a `dantenna` geometry change would also alter
   the drawn diode and the `layout/lvs/*.ref.spice` references (`A=100P P=40U`) and was not a
   fix. Conclusion for #53: Revision step 1 is still **not** satisfied. The next step is a
   stimulus-side bisect (PWL edge / source node `pa_09` behaviour past 22 ns) before touching the
   cell again. No bound changed, no grid submitted.
   **Stimulus-side bisect (issue #94, fleet, `klt` 0.8.0, `--backend batch`, one corner
   `mos_tt` / 1.20 V / 27 C, `main` @ `1078396`; unrecorded debug probes, no PVT record).**
   Lane A only, CH channel, `tran 2p 45n 0 5p`, scratch copies of `prbs7_stim.inc` and (for
   the `5u x 20u` rows) `aib_pad_esd.spice`; `design/`, `spec/`, the committed bench and
   requests are untouched. The stimulus changes are diagnostics, not channel-model inputs: the
   declared 100 ps ramp and PRBS-7 stream stay what the committed requests use.
   | Probe (lane A, CH) | `XDn1` 10u x 10u (as drawn) | `XDn1` 5u x 20u |
   |---|---|---|
   | committed PRBS-7, 100 ps ramp | abort 22.4664 ns, `xa.xesdr.xdn1.d1#internal` (`klt-sim-7059dbe2a56b`) | abort 29.4206 ns, `vdd_arx#branch` (`klt-sim-63b1f487e6df`) |
   | same bits, 50 ps ramp | abort 29.386 ns (`klt-sim-32667c6f4ab7`) | not run |
   | same bits, 200 ps ramp | abort 3.5358 ns (`klt-sim-fee49e070122`) | not run |
   | same bits, 400 ps ramp | abort 7.661 ns, `vdd_arx#branch` (`klt-sim-7dea7e9df817`) | abort 7.661 ns (`klt-sim-51d455a6aa44`) |
   | `1010...` (every UI toggles), 100 ps ramp | completes 45 ns (`klt-sim-9c95ac34c065`) | completes 45 ns (`klt-sim-c2238d878e4e`) |
   | `110110...` (one-UI lows), 100 ps ramp | completes 45 ns (`klt-sim-7ddb11ffa08b`) | not run |
   | `100100...` (two-UI lows), 100 ps ramp | abort 5.4208 ns, `vdd_arx#branch` (`klt-sim-3e0648a837f3`) | not run |
   Pad envelope just before the unchanged-cell abort (`klt-sim-b791d878d2b1`, 20-22.4 ns):
   `rxa` 0.042 to 1.208 V, TX pad 0.041 to 1.205 V, RX `rxi` 0.043 to 1.207 V, TX `txi`
   0.006 to 1.236 V. The 200 ps case (`klt-sim-3b4ad6427781`, 2.5-3.5 ns) has the same low
   level, 0.042 V.
   Measured: (1) Lane A alone reproduces the abort time of the four-lane benches exactly
   (29.4206 ns for the `5u x 20u` cell, 22.4664 ns unchanged), so the abort is intrinsic to
   one lane; the node `pa_09` named in the four-lane reports did not appear in any lane-A run
   (which names `xa.xesdr.xdn1.d1#internal` or `vdd_arx#branch`) and is **not** shown to be a
   stimulus-source node. (2) The pad never goes below ~0.04 V or above ~1.24 V before the abort,
   so the `dantenna` is never forward biased and no overshoot is being clamped: this is not a
   physical clamp event. (3) The abort time is not monotonic in the edge rate (50 / 100 / 200 /
   400 ps ramps abort at 29.4 / 22.5 / 3.5 / 7.7 ns) and the unchanged geometry and the
   `5u x 20u` geometry abort at the same 7.661 ns with a 400 ps ramp: a numerical marginality
   in the time step on the `dantenna`/`rppd` node, not a stimulus threshold. (4) It needs a
   pad that stays low for two or more UI after a fall (`100100...` aborts, `110110...` and
   `1010...` complete); in these probes the abort comes 1.2-1.4 ns after the end of such a
   fall. It is history dependent: the committed stream has two-UI lows at 2.1-4.0 ns that
   pass.
   Not established: whether it is the PSP/OSDI `dantenna` model near zero bias in series with
   `rppd` or the ngspice-46 step control on that node; any other corner; whether a different
   diode type clears it (the #60 variants crawled). A bench edit cannot fix it and none was
   made; a fix is a `design/` change (diode type or geometry, with `layout/lvs/*.ref.spice`
   updated together) and is not made here. Conclusion for #53: Revision step 1 is still
   **not** satisfied. No bound changed, no grid submitted.
   **Grounded-gate NMOS in place of `XDn1` (issue #94 increment 1, fleet, `klt` 0.8.1,
   `--backend batch`, `main` @ `3f99254`; unrecorded scratch probes, not a PVT record).**
   Scratch cell copies (`design/` untouched) replace `XDn1`
   (PAD to VSS `dantenna` 10u x 10u) with an `sg13_lv_nmos` whose drain is `PAD` and whose
   gate, source and bulk are `VSS` (the #60 `XMn2` pattern): variant a `w=20u l=0.13u ng=10`,
   variant b `w=4u l=0.13u ng=2` (variant b is the lane A probe row only). The copies were kept
   under `channel-eye/scratch94/`, since removed: variant b's were dropped per the #111 operator
   ruling, which kept variant a's because variant a was the committed cell, and variant a's were
   dropped as well once `9e2577b` resized `design/aib_pad_esd.spice`, so the scratch copy no
   longer matched the committed cell. All rows `mos_tt` / 1.20 V / 27 C unless stated.
   | Probe | Job | Result |
   |---|---|---|
   | lane A, CH, variant a, `tran 2p 45n` | `klt-sim-0157da63ede9` | completes, 1.9 s (committed cell aborts at 22.4664 ns) |
   | lane A, CH, variant b, `tran 2p 45n` | `klt-sim-b740292bc20f` | completes, 2.1 s |
   | four-lane CH, variant a, full 141 ns | `klt-sim-1cb0be38d989` | status `fail`, **no abort**; 75/75 measurements returned |
   | four-lane TC, variant a, full 141 ns | `klt-sim-62bafaaa6a88` | status `pass`; 22/22 measurements returned |
   | four-lane CH, variant a, `mos_ss` 1.08 V -40 C | `klt-sim-d297e7a8bc69` | status `fail`, no abort; 75/75 returned |
   | four-lane TC, variant a, `mos_ss` 1.08 V -40 C | `klt-sim-208ed55fedb5` | status `pass`; 22/22 returned |
   Measured: (1) the candidate clears the abort on every bench that aborted: lane A, and the
   full four-lane CH and TC runs complete all 141 ns (about 22 s of ngspice, against the ~1100 s
   estimate in item 3 above, which was measured before this change) at both corners. This is
   an NMOS drain junction used as the diode at model level, the same substitution #60 made for
   `XDn2`; it is not a characterised ESD structure and no T-24/T-25 claim is made. (2) T-01 edge
   counts are 64 on both lanes in all four full runs (limits 63.5-64.5), and the `.meas INTEG`
   rows (T-09 dwell, T-26) and T-15/T-16 return values. (3) The CH status `fail` is a measurement
   limit, not a solver failure: `t16_df_cr_long` and `t16_df_cf_long` miss their limit by 1.8 and
   2.0 ps at `mos_tt` (margins -1.787 ps / -1.960 ps) and also fail at `mos_ss` 1.08 V -40 C;
   every other CH row, including T-18 eye height (0.411 V), T-26 (0.425 pJ/bit simulated) and
   T-15, passes at both corners. The `df_*_long` rows are a property of the cell and channel,
   not of this probe, and are for #53 to judge; nothing was loosened. TC rows are the
   test-configuration (L2 wire-bond loopback) rows, CH rows the modeled die-to-die channel.
   Not established: that variant a or b is the right ESD structure (the choice is a T-25
   question for the operator); the full `mos_*`/supply/temperature grid; Monte Carlo. This
   is increment 1 only: no `design/`, `layout/` or `spec/` change was made, so LVS/DRC are
   unchanged and **AC 1 is met only for the scratch cell, not for the committed design**.
   #53 Revision step 1 is therefore still not satisfied on `main`; increment 2 (the `design/`
   change with `gen_io_column.py`, GDS, `layout/lvs` references, LVS and DRC) is next. No bound
   changed, no 45-corner grid submitted.
   **Committed cell (issue #94 increment 2, fleet, `klt` 0.8.0, `--backend batch`, single unit
   each; unrecorded probes, not a PVT record).** `design/aib_pad_esd.spice` now carries the
   increment 1 variant a as `XMn1` (`sg13_lv_nmos w=20u l=0.13u ng=10`, drain `PAD`, gate, source
   and bulk `VSS`) in place of the `dantenna` `XDn1`; layout, references and LVS/DRC changed
   with it (`layout/lvs/README.md`). The unmodified `tb_ch.cir` / `tb_tc.cir` were probed
   (four single-corner request copies, since removed in #117: each is the committed
   `request_{ch,tc}_1g.json` with only `corners` narrowed to one corner, `mos_tt` 1.20 V 27 C
   or `mos_ss` 1.08 V -40 C; regenerated byte for byte before removal by loading the request,
   keeping that one `process` entry, setting every `supply_v` rail list and `temperature_c` to
   the single value, and writing `json.dumps(r, indent=2)` plus a newline), full 141 ns bench:
   | Probe | Job | Result |
   |---|---|---|
   | CH, `mos_tt` 1.20 V 27 C | `klt-sim-949909e6cbbf` | no abort, 25.7 s; status `fail`; 75/75 returned |
   | TC, `mos_tt` 1.20 V 27 C | `klt-sim-5c43c36cb843` | status `pass`; 22/22 returned, 27.9 s |
   | CH, `mos_ss` 1.08 V -40 C | `klt-sim-a5239641b9b8` | no abort, 25.4 s; status `fail`; 75/75 returned |
   | TC, `mos_ss` 1.08 V -40 C | `klt-sim-ea93d09c0e0a` | status `pass`; 22/22 returned, 28.4 s |
   Measured: the abort is gone on the committed cell at both corners for both benches; T-01 edge
   counts are 64 on both lanes in all four runs (limits 63.5-64.5); the `.meas INTEG` rows
   (T-09 dwell, T-26: 0.425 pJ/bit CH and 0.518 pJ/bit TC at `mos_tt`, simulated) and T-15/T-16
   return values; T-18 eye height 0.411 V (`mos_tt`) / 0.322 V (`mos_ss`) on CH. The CH `fail` is
   the same measurement limit as in increment 1, not a solver failure: `t16_df_cr_long` and
   `t16_df_cf_long` miss by 1.8 / 2.0 ps at `mos_tt` and by 26.5 / 26.7 ps at `mos_ss`; nothing
   was loosened and the rows are for #53 to judge. CH rows hold for the modeled channel; TC rows
   are the test configuration. The fix is a cell change, not a bench change, and no limit moved.
   Not established: the full 45-corner grid (not submitted, #53); Monte Carlo; that the NMOS
   drain junction is the right ESD structure (a T-25 question, no T-24/T-25 claim is made).
   #53 Revision step 1 (a single-corner probe that completes) is satisfied on the committed
   design at these two corners.
   **45-corner submit attempt (issue #53, 2026-11-02, `main` @ `918ece4`, fleet only; no
   record written, no row claimed).** `run_channel_eye.sh ch` and `tc` were rejected at first
   submit (`batch_max_units_per_job_invalid`: with `timeout_s` 2400 the fleet allows 1 unit per
   job, not 3); the script now uses 1. Re-run as 45 one-unit jobs each, the fleet launched only
   part of them (`... submitted but never launched`): first attempt CH 15/45 and TC 18/45
   corners ran, second attempt 5 and 7. `--resume` raised TC to 38/45 corners done, then the
   remaining 7 jobs stayed `no status.json yet` for over 20 min; CH `--resume` failed with
   `resume_fingerprint_mismatch`. Partial results are not a PVT record and were not committed.
   Of the CH corners that did run in the first attempt, 9 returned status `fail`
   (the `t16_df_*_long` limits seen above) and 6 `pass`; TC 18 of 18 `pass`. Same fleet
   capacity symptom as reported on #54. The script now keeps its resume directory when jobs
   are left unlaunched.
3. *Cost.* About 8 s of ngspice per ns of stimulus (`mos_tt`): ~1100 s for one 141 ns corner,
   so 45 corners are ~14 serial hours; `run_channel_eye.sh` splits them into jobs of at
   most 3 units (fleet job ceiling 3600 s).
   *Correction (PR #113):* the script now uses 1 unit per job, because with `timeout_s` 2400
   the fleet rejects more (`batch_max_units_per_job_invalid`); the "at most 3 units" above
   is the superseded behaviour, kept as history. The ~1100 s corner cost is also superseded
   (about 22 s per full run, see Measured above).
4. *Tooling.* The fleet runner is klt 0.7.0 and refuses the pinned 0.8.0 client, so the
   requests set `batch.runner_version_check: "warn"`; a 0.7.0 client lacks `--dry-run`,
   `--report-out` and rejects `osdi_preload` on the batch backend. Fleet launches were
   refused at times by the instance cap (`batch_concurrency_cap`).
   *Superseded (#241, 2026-11-18):* the fleet runner has matched the pinned klt 0.9.0 since
   2026-11-08, so the generators no longer set `runner_version_check` and klt's default
   (`enforce`) applies; the sentence above is kept as history.

T-15 note: lanes A and B carry complementary data, so the measured skew is the
rise/fall (opposite-polarity) arrival difference of one instance, not a layout skew.
T-16 note: the clock is launched center aligned, so the graded quantity is the deviation
of the data-to-clock arrival delay from the nominal 0.5 UI.

**Status update (2026-11-08): both 45-corner records exist.** The earlier "no record exists
yet" paragraph and findings above are kept unchanged as evidence. On 2026-11-08, with
`--wait-for-capacity 600` added to `run_channel_eye.sh` (the earlier unlaunched-job runs
did not use it), each request ran as one multi-corner batch `klt sim` (45 jobs of 1 unit,
about 23 s per corner, 45/45 corners with a status; job ids are in each record's
`klt.stderr`, e.g. `klt-sim-ba2c0cbe6bc1`). No local grid was run and `design/` and `spec/`
are untouched.

- CH record `channel-eye/records/20261108T220323Z-ch/` (claims about the modeled channel
  CH-3MM-RC): T-01, T-09, T-15, T-18 and T-26 pass at 45/45 corners. **T-16 fails** at 29 of
  45 corners (`t16_df_cr_long` and `t16_df_cf_long`, 58 failing measurements; the window is
  470-530 ps, 0.5 UI +/- 0.03 UI). Worst case `mos_ss`, 1.08 V, 125 C, where
  `t16_df_cf_long` is 435 ps (65 ps from nominal against the 30 ps bound). The bound is not
  relaxed. T-26 is **simulated** energy per bit (smallest margin `mos_ff`, 125 C, 0.555 pJ
  against the 1 pJ bound); no measurement exists.
- TC record `channel-eye/records/20261108T221445Z-tc/` (L2 wire-bond loopback, declared
  values; a test-configuration result, never cited for a channel row): T-09 passes at 45/45
  corners; T-01 and T-26 are report-only. The README's earlier expectation that T-09 would
  fail in L2 did not occur in this run.

**T-16 attribution (#161, parent #142):** record `channel-eye/records/20261111T231422Z-t16attr/`
(simulated; eight local single-corner runs, no batch job). The
65 ps binding miss above is the pre-#132 driver; on current `main` (record `20261110T082948Z-ch`)
it is 41.5 ps. At the binding corner the miss is a sum of named terms with zero residual: the TX
cell's rise/fall delay asymmetry (about -22.5 ps, unchanged by #132), channel/pad loading of the TX
(-21.5 ps current, -40.6 ps pre-#132) and under 3 ps of channel line and crossing definition.
The bench measures offset from an unaligned 0.5 UI, which is not the same thing as the spec
row's skew; neither is changed. See the record's `README.md` for the numbers and the recommendation.
That record's `Reproduce:` line names `run_t16attr.sh`, which was removed from the working tree
after the study closed (#418); the script and its generator are in git history at the pre-removal
commit `1125fe2`, e.g. `git show 1125fe2:sim/channel-eye/run_t16attr.sh`.

**T-16 design fix (#142):** record `channel-eye/records/20261111T235838Z-ch/` (simulated, CH-3MM-RC,
45 corners, batch backend). The rise/fall asymmetry (term A in the t16attr record) sat in the
predriver NOR's series PMOS pull-up (`XMnr1p`/`XMnr2p`, 4u/ng=2 -> 8u/ng=4 in `aib_tx_data`): it
charges the `XMn` gate through two series PMOS, and it was the slow edge. Ideal-connection probe at
mos_ss/1.08 V/125 C (local requests): data delay rise/fall 144/185 ps -> 145/147
ps, `t16_df_cf_long` 477.5 -> 499.0 ps; under the channel 458.5 -> 486.0 ps. T-16 passes 360/360
measurements at 45/45 corners; the binding point is now `mos_ss/mixed/-40C` `t16_dr_cf_long` =
480.9 ps (10.9 ps inside the 470 ps edge). T-01, T-09, T-15, T-18, T-26 still pass 45/45. The bound,
the bench and the spec are unchanged. DIN input capacitance of the cell rises (NOR PMOS gate area
doubled); the upstream driver of DIN is not modelled in this bench.

**Historical re-run on the #408 pad cell:** record `channel-eye/records/20261123T001529Z-ch/`
(simulated, CH-3MM-RC, 45 corners, batch backend, 45 jobs of 1 unit, `klt` exit 0; job ids in the
record's `batch_job_ids`). `20261111T235838Z-ch` predates `e47bb80` (`XResd` l 0.5u -> 1u), so its
`environment.netlist_closure` names `design/aib_pad_esd.spice` at `78e22362...` while the tree holds
`4de31ffa...`; this record closes against the tree. **All six rows pass at 45/45 corners with the
same per-row measurement counts — no verdict moved.** What moved is the T-16 margin `e47bb80`
bought: the binding point moves off `t16_dr_cf_long` (now 490.4 ps, 20.4 ps inside the 470 ps
floor) to `mos_sf/mixed/-40C` `t16_df_cr_short` = 509.8 ps, 20.2 ps inside the 530 ps ceiling —
the nominal-record margin is 10.9 -> 20.2 ps, matching the 19.92 ps the S07 sizing study measured
across the spread pairs. T-15's binding point eases -19.5 -> -18.5 ps (limit +/-60 ps), T-18's
binding eye height 0.379 -> 0.480 V (floor 90 mV), T-26's binding energy 0.637 -> 0.634 pJ/bit
(1 pJ ceiling, simulated); T-01 and T-09 are unchanged (64.0 edges; no dwell). The bound, the
bench and the spec are unchanged.

**±20 % channel R/C spread (#193):** record `channel-eye/records/20261113T223804Z-ch-spread/`
(simulated, CH-3MM-RC at `kr`/`kc` in {0.8, 1.2}, 180 corners = PVT-FULL × 4 spread corners,
batch backend, 23 jobs, `klt` exit 0). This is T-12's missing sensitivity run, not a new
measurement: same measurements, limits and stimulus as `request_ch_1g.json`, from the same
generator builder. **All six rows pass at all four spread corners** (per-row counts per
corner in `record.json` → `param_groups`). The spread is a shunt-capacitance effect: T-18 eye
height 426.8 mV at `kc` 0.8 → 343.2 mV at `kc` 1.2 (against a 90 mV floor), while `kr` moves
it by at most 2.8 mV; T-26 0.578 → 0.692 pJ simulated (1 pJ ceiling). T-15, T-18 and T-26
each bind **off-diagonal**, at `kr` 0.8 / `kc` 1.2, so the two diagonal corners alone would
have mis-stated their worst case — which is why all four were run. **T-16 is the one tight
row**: `t16_dr_cf_long` is 471.3 ps against the 470 ps lower edge, a 1.3 ps margin where the
nominal channel leaves 10.9 ps, so the +20 % C corner consumes 9.5 ps of it. It passes; no
bound, spec row or model value was changed. That 1.3 ps is the historical passing margin: its
acceptability was ruled on 2026-11-18 ([the closed
#251](https://github.com/2AMLogic/sg13g2-aib/issues/251#issuecomment-6991500973)) — recover the
margin in the design, with the 470-530 ps window and the declared +20 % channel-C corner
(DR-0005) unchanged. The sizing study the ruling asked for found it: finalist `S07` leaves a
**19.92 ps** worst-case T-16 margin across the four spread pairs
([`channel-eye/records/20261118T220000Z-t16-sizing/README.md`](channel-eye/records/20261118T220000Z-t16-sizing/README.md)).
The nominal record is untouched.

Two mechanics of this run are worth carrying forward. The request lowers `options.timeout_s`
to 400 s (the nominal request keeps 2400 s, which its records were run with) **so the fleet
will pack a job**: the fleet's per-job rule, quoted from its own refusal, is
`max_units_per_job = floor((max_job_seconds - 120) / options.timeout_s)`, so 2400 s forces one
unit per job — 180 separate capacity grants, which on a busy fleet launched 4 of 180 in 17
minutes (ETA 9 h). At 400 s a job carries 8 units, the same 180 units become 23 jobs, and the
launch rate measured 3.1/min instead of 0.3/min. Neither constant is queryable from the
client, so both are pinned in `gen_channel_eye.py` (ceiling undocumented:
`2AMLogic/klayout-tools#4675`; the ceiling treats a job's units as serial although the runner
runs them concurrently: `#5544`).

**T-16 re-check with the conducting secondary clamp (DR-0034, issue #196, ruling q314):** the
#251 sizing study named `XResd` the T-25-relevant element, so replacing the secondary diode
`XDp2` with `diodevdd_2kv` re-opens this row. Three records, all on the committed bench
(`tb_ch_spread.cir`: the implemented TX, `aib_rx_data` data lanes, `aib_rx_inv` clock lanes)
and the #251 corner conventions, through three `run_channel_eye.sh` kinds and two requests out
of the one `request("ch")` builder (both since removed from the tree, #652; the note after the
landing record names the commit that carries them):

- `channel-eye/records/20261205T072713Z-t16-xdp2-base-screen/` — the **baseline**: the #251
  screen corners (`mos_ss`, `mos_fs`; 1.08 V; −40/125 °C; `kr = kc = 1.2`) in both receiver
  deck modes, on the cell as it was before `XDp2` changed (`design/aib_pad_esd.spice` at
  `06541ba`, pinned in its closure). 8 units, all six rows pass. T-16's worst margin is
  25.14 ps with the declared load (`ch_device_load=0`) and 25.41 ps with the physical one.
- `channel-eye/records/20261205T075310Z-t16-xdp2-screen/` — the same screen on the DR-0034
  cell: 24.57 / 24.27 ps. **The change costs 0.57 ps and 1.14 ps of margin**: every
  falling-data edge arrives earlier and every rising-data edge later, by at most 0.58 ps and
  1.14 ps per edge.
- `channel-eye/records/20261205T075053Z-t16-xdp2-grid/` — the #251 finalist grid (PVT-FULL × the four
  `(kr, kc)` pairs, 180 units) in the physical receiver connection (`ch_device_load=1`, the T-15/T-16 mismatch benches' mode). klt exit 0,
  180/180, all 1440 T-16 measurements inside 470-530 ps. The eight edges span 493.42-505.87 ps
  and the **worst margin is 23.42 ps** against the 30 ps (0.03 UI) target — binding
  `mos_ss`/1.32 V/27 °C, `kr` 0.8 / `kc` 1.2, `t16_df_cf_long` — and 53.42 ps from the 60 ps
  fallback edge. Per pair: 24.13 / 23.42 / 24.32 / 23.74 ps (`record.json` →
  `param_groups`). For T-16 the manifest cites the
  [declared 100 fF spread](channel-eye/records/20261205T111232Z-ch-spread/rows.json)
  (`ch_device_load=0`), which passes with `t16_df_cf_long` at 493.000 ps, a
  23.000 ps margin. The item 6 mismatch records and
  their negative controls are listed in DR-0031's evidence review.

The grid was run on the new cell only, so its 23.42 ps is its own margin and the screen pair is
what measures the change. Both fleet submits were refused capacity for their last shards
(`batch_no_capacity`; the harness writes no record for a partial grid);
`CHANNEL_EYE_WORK=... CHANNEL_EYE_RESUME=1` relaunched the same batch jobs and both records
were written whole. See
[`spec/decisions/0034-secondary-diode-xdp2.md`](../spec/decisions/0034-secondary-diode-xdp2.md).

**The far-end load against the estimated pin load (issue #522):** T-12 declares a 0.1 pF
far-end load and DR-0031's first-order sum estimates the receiver pin at about 108.9 fF
once the pad landing is counted, and neither T-16 fixture above carries that load (the
declared one is a linear 100 fF, the grid the cells alone at `cfar=0`). Another request out
of the same `request("ch")` builder, `request_t16_landing.json` (`gen_channel_eye.py`,
`landing_request()`), ran the grid's binding unit -- `mos_ss` / 1.32 V / 27 °C, `kr` 0.8,
`kc` 1.2 -- on `tb_ch_landing.cir` (request, deck and builder since removed from the tree,
#652; see the note below): `channel_link.inc`'s physical branch card for card plus one
linear capacitor at each far pin, the landing as its own top-level parameter `ch_landing_c`,
at 0, 22.3 fF (the landing's bottom plate by area) and 29.946 fF (the T-24 total at 108.9 fF
on this corner). `channel_link.inc` itself is untouched: it is in the cited grids' closures.

- `channel-eye/records/20261208T052926Z-t16-landing/` — 3 units, 3/3 pass, `klt` exit 0,
  **run on the local backend with the pinned client**: the fleet submit
  (`run_channel_eye.sh t16-landing`, job `klt-sim-bfebb74dec16`) was refused before running
  on the runner-client version pair (#525), and the record was assembled by hand as the
  L1 nominal one was. **T-16's binding edge `t16_df_cf_long` reads 493.422 / 493.076 /
  492.978 ps: 23.42 / 23.08 / 22.98 ps against the 30 ps target.** The landing costs
  0.35-0.44 ps of the grid's margin; against the declared-load fixture's 493.000 ps the
  22.3 fF landing sits inside the bracket and the 108.9 fF total reads 0.022 ps beyond it.
  T-16 passes at the estimated load and no number moves; the statement is in
  `spec/channel-model.md`. Supporting evidence, cited as no row. Two local probes
  (unrecorded) tie it to the committed records: the grid's own deck run on the same host is
  bit-identical to the landing-0 unit on all 67 shared measurements, and the declared-load
  deck reproduces the spread record's 493.000 ps to the digit.

The inputs of the three studies above were removed from the working tree after the studies
closed (#652): the requests `request_t16_xdp2_screen.json`, `request_t16_xdp2_grid.json` and
`request_t16_landing.json`, the deck `tb_ch_landing.cir`, the `t16_requests` and
`landing_request` builders in `gen_channel_eye.py`, and the `t16-xdp2-base-screen`,
`t16-xdp2-screen`, `t16-xdp2-grid` and `t16-landing` kinds of `run_channel_eye.sh`. Each
record directory keeps its own `request.json` and deck, and `tb_ch_spread.cir` is unchanged.
They are in git history at `4a5a3bf`, the commit the removal was made against, e.g.
`git show 4a5a3bf:sim/channel-eye/gen_channel_eye.py`. The generator command is
`python3 -I sim/channel-eye/gen_channel_eye.py`, and its `--check` compares byte for byte: at
`4a5a3bf` it passes, and `request_t16_landing.json` and `tb_ch_landing.cir` there are
byte-identical to the landing record's own `request.json` and deck. The three XDp2 records'
`request.json` are what the generator produced before the #494, #499 and #501 changes to
`request("ch")` moved the live copies away from them: byte for byte its output at `f24e551`,
which recorded the screen and the grid, and at `67012fa`, which recorded the baseline.

**T-01 count window (#494):** T-01 counted the DOUT mid-rail crossings inside one PRBS period
aligned to the launched edges, [14, 141) ns, and the receiver output lags a launched edge by
0.26-1.17 ns depending on corner and polarity. Where that lag is one UI — `mos_ss`/1.08 V/27 °C,
`kr` 0.8 — a fall crosses on both boundaries at once and the #435 spread run of the DR-0034 cell
read 65 on lane A; a start-only guard, [15, 141), reads 63 on lane A and 64 on lane B at that
corner and 62 on lane A at −40 °C. `edge_lag_window()` in `gen_channel_eye.py` now places both
boundaries on bit edges no crossing can reach for any lag up to 1.5 ns (invariant to any lag
under 2 UI) and reads the expected count off the pattern: window [16, 135) ns, **57 edges of
the pattern's 64**, limit 56.5-57.5. No limit was widened and no `spec/` row changed. Three
records on the committed cell (`design/aib_pad_esd.spice` at `415582ef`), through
`run_channel_eye.sh`:

- `channel-eye/records/20261205T111232Z-ch-spread/` — the ±20 % spread, 180 units in 23 jobs,
  `klt` exit 0. **All six rows pass at all four spread corners, and T-01 reads 57.0 on both
  lanes at all 180 units**, including the two that read 65 (`mos_ss`/1.08 V/27 °C at `kr` 0.8
  with `kc` 0.8 and 1.2). The probes that sized the window (two single units and a 24-unit
  fleet probe, all unrecorded) are in that record's `README.md`.
- `channel-eye/records/20261205T112338Z-ch/` — the nominal channel, 45 corners in 45 jobs of
  1 unit, `klt` exit 0: all six rows pass 45/45, T-01 at 57.0 on both lanes. It carries a
  decompressed `report.json` beside the `.gz`, for whoever cites it.
- `channel-eye/records/20261205T113137Z-tc/` — the L2 wire-bond loopback, 45 corners, `klt`
  exit 3. T-01 is report-only there and reads 57.0 on both lanes at 45/45. **T-09 fails at
  `mos_ff`/−40 °C**: 8 measurements, overshoot 26.8-26.9 % against 25 % and cumulative
  dwell (`t09_dwell_*`, the integral of every excursion, retired by #501) 0.96 ns
  against 0.4 ns on all four pins. That is what `spec/test-configuration.md` states for L2
  ("expected to fail; reported"); the earlier TC record `20261110T083756Z-tc` passed it on the pre-#398
  bench. Recorded as-is; the T-01 change does not touch T-09, and the result is not #494's.

**T-09 duration grade (#501):** T-09 bounds each excursion (AIB 1.2 §4.2 Table 18: at most
0.4 ns above 0.25 × VOS), but the bench summed them: `.meas ... INTEG` of the threshold
indicator over the window, so two 0.25 ns excursions read 0.5 ns. `measurements(kind)` now
emits `t09_longest_{over,under}_{lane}` in place of `t09_dwell_*`: `analysis.linearize`
resamples the plot at the 2 ps tran step and an `expr` counts the longest run of gated
samples (the largest index gap between consecutive zero samples, less one), in seconds,
against the same 0.4 ns limit. ngspice vectors have no gather and no running extremum, so
no closed form exists on the solver's own points, and one `.meas TRIG/TARG` per excursion
needs a fixed card count; the tool gap is `2AMLogic/klayout-tools#9115`. Every other
expression keeps the solver's own points by reading the original plot (`tran1.`), because
the resampled copy lowers an RX peak by about 1 % and moves the T-18 windows.

- `channel-eye/records/20261206T084233Z-ch/` — the nominal channel, 45 corners, `klt` exit 0:
  all six rows pass 45/45 and `t09_longest_*` reads 0 on all four pins and both polarities
  at every corner, as the retired cumulative integral did. **Every other measurement is
  bit-identical to `20261205T112338Z-ch`**: 2295 expression values and 720 `.meas` values,
  across two runs that mixed c7i, m7i and m6i fleet instances, so reading the original
  plot did keep them on the solver's own points. Peak memory per corner is about 601 MB
  against 196 MB (the resampled copy of `save all`); the runtime is unchanged (median 25.0 s
  against 26.5 s). It ran before #499 merged, so it grades T-01 on the edge counts
  (`t01_dout_edges_a` / `_b`), not the bit comparison: it is not the record the
  full sampled-bit campaign below requires.
- `channel-eye/records/20270102T055608Z-tc/` — the L2 wire-bond loopback on the adopted TX
  predriver sizing (#713), 45 corners, `klt` exit 3: T-09's peak limit is exceeded at the same
  four pins at `mos_ff`/1.32 V/−40 °C, 0.266-0.268 × VOS against 0.25 (0.269 at the worst on
  the record below), and the longest single excursion is 30 ps against 400 ps.
- `channel-eye/records/20261206T080342Z-tc/` — the L2 wire-bond loopback, 45 corners, `klt`
  exit 3. **The longest excursion is 28 ps on rxa and rxb and 30 ps on rxc and rxcb**, at
  `mos_ff`/1.32 V/−40 °C, where the cumulative integral read 0.96-1.92 ns: the duration
  limit passes at 45/45 corners and no undershoot excursion exists at any corner. **T-09
  still fails there, on the four overshoot peaks alone** (26.75-26.92 % against 25 %), as
  `spec/test-configuration.md` expects for L2. Of the other measurements, 448 expression
  values and the 180 `.meas` values match `20261205T113137Z-tc` bit for bit; `t09_under_a`
  and `t09_under_cb` at `mos_ss`/1.20 V/−40 °C differ in the last one or two digits
  (relative 3e-7 and 7e-7), a difference the CH run above does not show. Peak memory per
  corner is about 498 MB against 165 MB.
- A local single-corner probe (unrecorded, klt 0.9.0 `--backend local`): at `mos_tt`/1.20 V/
  27 °C on CH all 67 pre-existing expression and `.meas` values are bit-identical with and
  without the change and `t09_longest_*` reads 0 on all four pins; the `mos_ff`/1.32 V/−40 °C
  TC corner reads 28/28/30/30 ps.
- `test_channel_eye.py`: two 0.25 ns excursions pass at 0.25 ns where their sum (0.5 ns)
  fails, one 0.50 ns excursion fails, and an excursion open at either window edge counts its
  overlap; the count is checked against its definition on random patterns, and through
  ngspice on a synthetic deck where one is installed.

The crossing lag at the
`mos_tt`, `mos_sf` and `mos_fs` corners remains unmeasured (all count 57).

**T-01 grade: sampled bits (#499, DR-0033):** the edge count cannot show error-free
reception -- lane B launches the complement of lane A and the same 57 edges -- so no request
grades on it any more: `t01_dout_edges_{a,b}` are report-only in all six requests, and the
two records above are T-01 **supporting evidence only** (their `pass` rests on the counts).
The CH requests grade T-01 on the bits instead (`gen_channel_eye.py`, `t01_bit_compare()`):
each lane's DOUT is read once per UI of [14, 141) ns, at the first solver sample at or after
i UI + 1 ns + S for a sampling phase S, and compared with the bit that lane launched for
that UI. The expected bit is read off `expa`/`expb`, the lane's launched stream delayed by
1 ns, which the CH requests carry as a `stimulus` block (klt appends each signal to every
corner deck as a PWL source): it comes from the pattern and the sampling clock alone, never
from DOUT, and no netlist of a committed record's closure changes. The latency is one UI
because the DOUT crossing lags its launch by 0.26-1.17 ns, past the UI at the slow corners;
S is searched over one UI at the eye's 50 ps step, the sampling-alignment search a
forwarded-clock receiver does. The grade passes when one phase reads all 127 period bits of
both lanes correctly. Because [14, 141) ns is the simulated time, the bits read are 13-139:
one period, rotated by one bit (bit 13 is the period's last bit, carried by the cyclic
prefix). Measurements: `t01_bit_err_ph00..19` (bits misread per phase, both lanes),
`t01_bit_errors` (the smallest of them, limit <= 0), `t01_open_phases` (report-only, the DOUT
sampling eye's width in phases) and `t01_samples_compared` (limit 2540 +/- 0.5: one sample per
UI and phase, so a phase that selected nothing cannot read zero errors vacuously). A phase is
open once every crossing into a bit has landed and none leaving it has, so the grade holds for
any lag under 2 UI whose rise-to-fall difference leaves an eye at least one step wide; at the
narrowest probed corner (rise 0.44, fall 1.15 ns) that eye is 0.29 ns.

Checked without a record: `test_channel_eye.py` models the expressions on ideal DOUTs over
the #494 lag table and seven solver grids (correct reception passes; either lane inverted
fails with all 127 bits misread while the count still reads 57; a shut eye or a lane 2 UI
behind fails), and the generated expressions were evaluated by ngspice 47.1 on a synthetic
deck and then on this deck as single local units through `klt sim --backend local` (one
corner per request, about 32 s each):

| unit | `t01_bit_errors` | open phases | edges A / B | `klt` exit |
|---|---|---|---|---|
| `mos_ss` / 1.08 V / 27 °C | 0 | 10 | 57 / 57 | 0 |
| the same, lane A's reference inverted | **127** | 0 | 57 / 57 | 3 |
| `mos_ss` / 1.08 V / −40 °C | 0 | 6 | 57 / 57 | 0 |
| the same, lane A's reference inverted | **127** | 0 | 57 / 57 | 3 |

The [landing screen](channel-eye/records/20261208T052926Z-t16-landing/rows.json) exercises
the sampled-bit grade at one PVT and R/C corner with three landing loads.
The December 12 runs found a sampling phase with zero bit errors on both lanes at 1 Gb/s
per wire at all 45 [nominal corners](channel-eye/records/20261212T210051Z-ch/rows.json) and
180 [spread corners](channel-eye/records/20261212T211433Z-ch-spread/rows.json). The item 5
grader counts T-01 as covered from these sampled-bit results. Both runs also pass the T-18
far-end RX eye check. At every corner, at least 11 candidate 0.40 UI windows met the ±90 mV
threshold around midrail. The smallest best-window clearance from midrail was 0.5390 V
nominal and 0.5384 V across the spread.

The [ratified T-01 SIM criterion](../spec/target-spec.md#table-1-rate-channel-signalling)
references T-14 for the far-end RX eye. T-14 defines TX data-to-clock skew and fails its
pooled SIM-MC gate. The cross-reference remains open pending a spec decision on whether
T-01 should cite T-18.

`test_channel_eye.py` requires `t01_bit_errors` for a current T-01 citation. Not probed: the DOUT lag at the
`mos_tt`, `mos_sf` and `mos_fs` corners and in the physical receiver connection
(`ch_device_load` 1, the T-16 grid's deck). The L2 loopback keeps the report-only count: it
declares no latency.

**L1 record (#176, DR-0033): `channel-eye/records/20261130T195241Z-l1/`** — the record of the **L1 on-die loopback**, run on the
`tb_l1.cir` it archives, with the 4.5 µm `dpantenna` `aib_pad_esd.spice` (`4de31ffa`) and a
`tb_body.inc` with `Xtx` on `txi` behind `XResd` (`def72463`). It is **historical,
supporting evidence only**: `DR-0031` (`2be70f1`, `diodevdd_2kv`), `DR-0034` (`69334dd`, conducting `XDp2`) and `2707563` (`Xtx` on `txp`) came after it, and
the current-cell PVT-FULL rerun is open in #446. It supersedes
`20261113T105218Z-l1`, which was run before the bench gained its `aib_rx_inv` include and
before `e47bb80` / `4b73f7c` (kept, append-only, not cited). The
[December 6 nominal L1 run](channel-eye/records/20261206T110413Z-l1-nominal/README.md)
is supporting evidence from a locally run, manually assembled one-corner record on the
current cells. T-29 also cites the December 6 current-cell L2 record
(`20261206T080342Z-tc`, above) as supporting evidence. The cited fixtures held TX enabled.
T-29's per-group and received-sequence checks are open (#446).
Scope is TC. The 135 simulated corners cover PVT-FULL x the route's −20 %, nominal and +20 % R and C points (`corners.params`
zips `kr_l1`/`kc_l1`, so R and C move together), 20 batch jobs of 7 units, `klt sim` exit 0,
135/135 corners `pass`. T-01 is not graded in L1 (the November 30 record's `rows.json` still carries the
`pass` it was given under the earlier request, kept append-only and not cited as a T-01 pass):
`dout` edge count 64.0 on both data lanes at every corner is supporting only, because an edge
count does not detect wrong bits. The archived request passed 2160/2160 T-09 checks on its
RC model. Its worst pin excursion was 0.0074 × VOS and its maximum cumulative time above
threshold was zero. The live L1 request reports peak excursions and longest individual excursions without limits. T-26 is **report-only** in L1 per `spec/test-configuration.md` and is
**simulated**: 0.346 pJ/bit (`mos_ss`/−40 C/0.8) to 0.800 pJ/bit (`mos_ff`/125 C/1.2),
rising monotonically with the route's C, which cross-checks that the R/C axis took effect.
T-15/T-16/T-18 are not observable in L1 and are not requested. No bound was changed and
nothing under `design/` or `spec/` was edited to produce it.

*Declared gaps* (also in the record's `README.md`): the TopMetal2 route is **not in
`layout/`**, so the ±20 % band is the declared emulation tolerance of
`test-configuration.md`, not an extracted R/C — the `klt extract` / `klt pex` check is owed
and filed as #182; the route's inductance is not reproduced (`l_mm = 0`, DR-0009 "Limits");
and the archived run's `tb_l1.cir` kept the model's default `cfar = 0.1 pF` on top of the
real cells' pin capacitance. The live `tb_l1.cir` now sets `cfar=0` (as `sim/harness/channel_link.inc`
does for `tb_ch.cir` with the real cells), so that run's pin load is not the one a rerun gets. The RTL input named `l1` is the digital
select, not this configuration (#181).

## clock-path

The DR-0031 and DR-0034 nominal-channel simulations used the declared 100 fF
load. T-17 passed all 45 corners on each pad. The binding `t17_dcd_c` was
−0.457% on [DR-0031](clock-path/records/20261205T092241Z/rows.json) and
−0.414% on [DR-0034](clock-path/records/20261205T101615Z/rows.json) against
the ±3% bound. The [item 5 gap table](#item-5--analog-the-declared-row-set)
records the subsequent L1 and L2 results and the remaining physical coverage gaps.

`sim/clock-path/` is the PVT-FULL clock-path family of the T1 item 5 (analog) campaign
(#42, #54): `aib_tx_clk` -> `aib_pad_esd` -> CH-3MM-RC -> `aib_pad_esd` -> `aib_rx_clk`, plus
one `aib_tx_data` lane for the data-to-clock timing. Rows: T-17 (forwarded-clock duty-cycle
distortion at the TX output, |DCD| <= 3 %, ideal 50 % input so only the TX clock path
contributes), T-04 (clk/clkb crossing at the RX pins and outputs; report-only, since
`spec/target-spec.md` gives no numeric crossing bound) and T-02 (SIM half: data edge versus
both clock edges at the RX; report-only, T-19/T-20 are not graded here). All rows are CH claims.
T-21 and T-29 are gaps in this clock-path bench, which exercises the modeled channel.

```bash
python3 -I sim/clock-path/gen_clock_path.py --check   # generated files fresh?
cd sim/clock-path && klt sim request.json --dry-run   # 45 corners
sim/clock-path/run_clock_path.sh                      # batch fleet; writes records/<UTC>/
                                                      # procedure: "Record harness" above
python3 -I sim/clock-path/check_clk_pair.py --record sim/clock-path/clk_pair_structure.json
                                                      # T-04 arrangement record: after any edit
                                                      # to design/*_clk.spice or the clock decks
python3 -I sim/clock-path/check_clk_pair.py --check-record sim/clock-path/clk_pair_structure.json
                                                      # what CI runs: fresh, verdict reproduces
```

**T-04's arrangement record (the item 8 citation, #660).** `clock-path/clk_pair_structure.json`
is what `measurements/row-evidence.json` cites for T-04, the `NETLIST` leg DR-0027 names.
`check_clk_pair.py` asserts, in `design/aib_tx_clk.spice`, `design/aib_rx_clk.spice` and the three
testbenches, that clk and clkb are each driven at the TX by their own driver, carried through the
modeled channel to their own RX pin, and converted to single-ended at the RX. The record shows
netlist connectivity on the modeled channel and measures nothing: no level, no bound and no
corner, and nothing about a real die-to-die channel. It is not a `klt sim` record: `--record`
rewrites it in place with the verdict and the sha256 of every input, and a failing arrangement
writes a failing record, which fails the row. `--check-record` (stdlib-only, CI) fails when an
input no longer hashes to its pin, when the input list is not what the checker reads, or when
the verdict does not reproduce from the tree.

**Status (2026-11-13): the 45-corner record exists.** Record `clock-path/records/20261113T095936Z/`
(simulated, CH-3MM-RC, 45 corners, batch backend, 15 jobs of 3 corners; job ids in the record's
`batch_job_ids`). `klt sim` exited 0 with 45/45 corners carrying a status. No local grid was run,
and `design/` and `spec/` are untouched.

- **T-17 passes at 45/45 corners** (90/90 graded measurements against the +/-3 % bound: `t17_dcd_c`
  and `t17_dcd_cb` at 45 corners each; the row's other 180 high-time/period measurements carry no
  limits and are reported, not graded). Worst case
  **-1.036 %** at `mos_sf`, 1.08 V, -40 C — one of the two corners the spec row calls out — so
  1.964 % of margin remains. `clk` and `clkb` distort identically. No duty-cycle corrector is
  needed at 1 Gb/s and none is designed here; dll-interface Gap G3 (D-9) is not triggered.
- **T-04 is reported, not graded**: `spec/target-spec.md` T-04 states no numeric crossing bound,
  so none was invented. The pair crosses within 20 mV of VDDIO/2 at the RX **pins** at every
  corner (-19.2 mV .. +9.1 mV); at the RX **outputs** the crossing is up to -646 mV off mid-rail,
  which is the `aib_rx_data` receiver's rise/fall asymmetry, not a channel effect. TX-to-RX
  latency 338.4-629.1 ps.
- **T-02 (SIM half) is reported**: same-direction data/clock edges track to under 0.01 ps, but the
  **alternate DDR half-period at the RX output is off-centre by up to 0.103 UI** (397.4 ps instead
  of 500 ps at `mos_sf`, 1.08 V, -40 C). Only -20.7 ps of that is at the TX pad (T-17); the rest is
  added after the pad, dominantly by the receiver. This does **not** contradict T-16, which
  channel-eye grades at the RX *pins* (before the receiver) and which passed 45/45 on the earlier
  antenna-diode pad — the two measure different nodes. Whether the T-20 margin still closes is a T-19/T-20
  budget question, filed as #177; this record relaxes no bound.
- **T-21 and T-29 are declared gaps**, not claimed: T-21 needs a DLL-side model this repo does not
  build (scope discipline). T-29 requires a TC loopback test with per-group enable and observation.
  Follow-ups: #175 (T-21), #446 (T-29).

See the record's `README.md` for the per-corner numbers and the decomposition.

**Historical re-run on the #408 pad cell:** record `clock-path/records/20261123T001348Z/`
(simulated, CH-3MM-RC, 45 corners, batch backend, 15 jobs of 3 corners, `klt` exit 0; job ids in
the record's `batch_job_ids`). `20261113T095936Z` predates `e47bb80` (`XResd` l 0.5u -> 1u), so its
`environment.netlist_closure` names `design/aib_pad_esd.spice` at `78e22362...` while the tree holds
`4de31ffa...`; this record closes against the tree. **T-17 still passes at 45/45 corners**
(90/90 duty-cycle distortion checks, plus 180 high-time and period readings)
but the worst case deepens **-1.036 % -> -1.140 %** at the same
`mos_sf`, 1.08 V, -40 C corner, leaving 1.86 % of the +/-3 % bound; D-9 / G3 stays untriggered.
T-04 and T-02 stay reported, not graded: the pair now crosses the RX **pins** -26.7 .. +11.5 mV
from VDDIO/2 (no longer within 20 mV; T-04 states no numeric bound either way), the RX **output**
crossing is up to -627.9 mV off mid-rail (receiver rise/fall asymmetry, as before), and TX-to-RX
latency is 269.4-523.5 ps. The alternate DDR half-period at the RX output is now off-centre by up
to **0.076 UI** (423.9 ps instead of 500 ps at `mos_sf`, 1.08 V, -40 C), of which 22.8 ps is at
the TX pad (twice T-17's 11.4 ps half-UI distortion); the rest is added after the pad, dominantly
by the receiver — the same decomposition as the 2026-11-13 record, smaller. No bound, spec row or
bench value changed; the new record carries no per-corner `README.md` of its own, so read the
numbers above against its `rows.json` / `record.json`.

The 2026-10-27 attempt of this same request produced no record: the submit succeeded (15 jobs of 3
units) but the fleet left every job `pending` and never launched it. That run did not pass
`--wait-for-capacity`; the fleet is vCPU-budgeted and refuses a burst with `batch_no_capacity`.
`run_clock_path.sh` now passes `--wait-for-capacity 600` (and `request.json` sets
`batch.capacity_wait_s`), which is what let this run through a busy fleet. **The record committed
here needed no `--resume`**: it is a single fresh run, `environment.resume.resumed_corners` = 0,
all 15 `environment.remote.fleet[]` shards `resumed: false`, and no resume line in its
`klt.stderr`. An earlier attempt on 2026-11-13 did need one `--resume` for shards refused past
that window, but the then-buggy unlaunched-jobs guard matched `--resume`'s own per-shard recovery
line and deleted that record; `run_clock_path.sh` now matches klt's summary sentence
(`were submitted but never launched`) only. No artefacts of that attempt survive, so nothing
here rests on it.

A record file — including the record's own `README.md` — is immutable once it is **on `main`**,
not from its first push. That is the rule DR-0020 ratifies: *"An unmerged result is a claim, not
evidence, and this repo's recorded results are append-only on `main`"*
(`spec/decisions/0020-dll-recomparison-t21.md`). `ci.yml` runs the append-only check on both the
`pull_request` and the `push` event and both now ask that one question: the `pull_request` run
compares against the PR base, and the `push` run against the merge-base with the default branch
(see `signoff/README.md` -> "What CI checks"). So review feedback on a not-yet-merged record's
prose **can** be applied in place: the whole record directory still reads as an addition relative
to `main`. Correcting a record whose directory is already on `main` still fails, as it must — a
correction found after merge belongs in this file, which is not under a `records/` directory and
may change.

Until #255 this was not so: the `push` run's base was `github.event.before`, the previously
pushed head, which froze a record directory from its own first push and made the two events
disagree about the same tree (PR #178, PR #233 and PR #249 each hit it). A push **to the default
branch** is the one case that still compares against the pre-push head: there the merge-base
would be the head itself, so the diff would go empty and a direct push rewriting landed evidence
would pass unchecked.

## redundancy-mux

`sim/redundancy-mux/` is the PVT-FULL redundancy-mux family of the T1 item 5 (analog)
campaign (#42, #192, #232): what the T-05 shift-redundancy remap adds to one TX lane in load and
delay. Measured row: none since DR-0028 — T-05's `SIM` leg is removed and the row left the
declared set. **Nothing here is graded** — T-05 states no bound for that leg and DR-0023
invents none, so no measurement carries `limits`. The measurements are reported evidence (DR-0023, DR-0028).

**These two records are now the evidence for a rejected placement, and that is their job.**
DR-0024 read them and put the remap **ahead of the TX input register** (#232), where the
input register re-times it: the in-lane added delay at the TX output is zero by construction,
so T-05 reports no common term into T-20 and no select-dependent term into T-13 any more.
Both records measure the remap *on the serialized wire* — DR-0023's declared placement, the
one DR-0024 rejects — because that is the arrangement whose cost had to be known before the
placement could be chosen. No further in-lane campaign is planned.

**There is no transistor-level remap in this repo** — `tx_remap` / `rx_remap` are RTL only
and the committed netlist predates them — so DR-0023 declares the arrangement that is
measured: the remap on the serialized wire between the serializer mux and `aib_tx_data`'s
`DIN`, with `sg13g2_mux2_1` (the cell synthesis already maps the serializer mux to; 22
instances in the committed netlist, vendored unmodified as `sg13g2_mux2_1.inc`) standing in
for both stages, on the same swept VDDIO as the TX cell. `tb_redundancy_mux.cir` carries six
lanes on one stimulus and one corner — baseline, a **control** that is the baseline built a
second time, two with-mux lanes selected to `A0` and to `A1`, and two **sized** remap stages
(`sg13g2_mux2_2`, and `sg13g2_mux2_1` followed by `sg13g2_buf_4`; vendored the same way) — so
every reported number is a difference measured inside one simulation, and the control
measures what is left of the bench's own noise. `design/` and `rtl/` are untouched; nothing
is instantiated or re-synthesized.

```bash
python3 -I sim/redundancy-mux/gen_redundancy_mux.py --check   # generated files fresh?
cd sim/redundancy-mux && klt sim request.json --dry-run       # 45 corners
sim/redundancy-mux/run_redundancy_mux.sh                      # batch fleet; writes records/<UTC>/
                                                              # procedure: "Record harness" above
```

Both records' `README.md` files name `request_tt.json`, a single-corner local probe that was
removed from the working tree after the study closed (#470). It was this `request.json` with
`corners` narrowed to one corner (`mos_tt` 1.20 V 27 C), `backend` `local`, no `batch` and
`timeout_s` 300 -- a probe, never design evidence; no record is written from it. It is in git
history at the pre-removal commit `ae717b8`, e.g.
`git show ae717b8:sim/redundancy-mux/request_tt.json`. A one-corner check of the bench today is
the same narrowing of `request.json`, run with `--backend local`.

### First record (2026-11-13): the drive-1 stand-in

Record `redundancy-mux/records/20261113T160050Z/` (simulated, 45 corners, batch backend, 15
jobs of 3 corners; job ids in the record's `batch_job_ids`). `klt sim` exited 0 with 45/45
corners carrying a status and all 2205 measurements reported. No local grid was run.

- **The negative control is clean.** Lane `c` is lane `b` built a second time — the remap
  stage shorted out — and reproduces it to 2.4e-10 ps at worst over the grid, about twelve
  orders of magnitude below the added delay. A non-zero baseline-to-with-mux delta is the
  remap and nothing else.
- **The select-dependent term (T-13) is negligible**: worst **0.289 ps = 0.00029 UI**
  (`mos_ss`, 1.08 V, −40 °C), which is 0.7 % of T-13's 0.04 UI bound. Whether a repaired
  wire takes the mux's `A0` or `A1` input is not a meaningful skew contributor.
- **The common term (T-20) does not fit.** One remap stage adds **53.8 .. 128.2 ps** to a
  rising edge and **71.1 .. 183.9 ps** to a falling one at the TX pad, worst case
  **0.184 UI** at `mos_ss`, 1.08 V, −40 °C. T-20 asks for ≥ 0.10 UI of margin remaining, and
  #177 allocates 0.1075 UI to static off-centring of which the clock path already consumes
  0.103 UI (#54). The remap as measured exceeds the whole 0.10 UI target on its own at
  **30 of the 45 corners** (both edges above 0.10 UI at 13 of them); the remaining 15 — the
  1.32 V corners of `mos_ff`, `mos_sf`, `mos_tt` and `mos_fs`, plus `mos_ff` at 1.20 V — read
  **0.071 .. 0.099 UI**. At every corner it is far larger than the ~0.0045 UI the allocation
  leaves after the clock path, so there is no corner at which it fits. It also adds up to
  56.8 ps of pulse-width distortion to the data lane, which the
  forwarded clock does not see. No bound was relaxed; the consequence was filed as #232 and
  decided by DR-0024 — not by shrinking this term but by moving the stage out of the lane.
- **The added load is negative**: the serializer drives two mux inputs (4.5–5.3 fF) instead
  of one `DIN` (29.6–33.6 fF), so it is **24.9–28.7 fF lighter** and 39–88 ps faster. The
  whole cost is the remap stage inheriting that ~30 fF load and driving it with the same
  minimum-strength cell (`sg13g2_mux2_2` and `sg13g2_buf_*` exist and are not measured in
  *this* record; the second record below measures two of them).

See the record's `README.md` for the per-corner decomposition and for what the record does
not settle.

**Correction (2026-11-13, PR #233) to `records/20261113T160050Z/README.md` lines 84-85.**
That record's README says the remap "exceeds the entire T-20 target on its own, at every
corner of the grid", and its own parenthesis contradicts it (0.054 UI is below 0.10 UI).
That record is on `main`, so under DR-0020 it is immutable and the correction lives here. Recomputed
from the record's committed `report.json.gz` — per corner, the worst of `t05_add_r_s`,
`t05_add_f_s`, `t05_add1_r_s`, `t05_add1_f_s`:

- above 0.10 UI (100 ps at 1 Gb/s) at **30 of 45** corners, both edges above at 13;
- the other 15 read **71.2 .. 99.4 ps** (0.071 .. 0.099 UI): the twelve 1.32 V corners of
  `mos_ff`, `mos_sf`, `mos_tt` and `mos_fs`, plus the three `mos_ff` corners at 1.20 V;
- worst case **0.184 UI** (`mos_ss`, 1.08 V, −40 °C) and best **0.071 UI** (`mos_ff`,
  1.32 V, −40 °C) — the 53.8 ps / 0.054 UI in the record's parenthesis is the best *rise*
  edge, not the per-corner worst.

The record's conclusion is unchanged: at every corner the added delay is far larger than
the ~0.0045 UI left of #177's 0.1075 UI allocation after the clock path's 0.103 UI (#54),
so it does not fit anywhere on the grid, and #232 stands as filed. Only the "exceeds the
whole target at every corner" phrasing is withdrawn. The record's other "every corner"
statements were re-checked against the same report and hold (fall is the slower edge at
all 45; `t05_load_*` negative at all 45; the control reproduces the baseline at all 45).

**Also not named in that record's prose**: the report carries one solver diagnostic,
`singular_matrix` at `mos_sf` / 1.32 V / 125 °C (node `n.xtx_c.xmnd1n.nsg13_lv_nmos#GP`,
the control lane). The corner is `pass`, its control delta is 2.8e-23 s and its added-delay
values are in family (69.6 ps rise, 89.5 ps fall), so it looks benign — but the record
calls the run "clean" without naming it, and this is the one warning in the grid. The
second record's grid carries **no** diagnostic on any corner.

### Second record (2026-11-13): the two sized stages

Record `redundancy-mux/records/20261113T174852Z/` (simulated, 45 corners, batch backend, 15
jobs of 3 corners). `klt sim` exited 0 with 45/45 corners carrying a status, 0 failed, 0
errored, all 3870 measurements reported and no corner carrying a diagnostic. Same bench, same
stimulus, same placement, two more lanes: `sg13g2_mux2_2` (drive 2) and `sg13g2_mux2_1`
followed by `sg13g2_buf_4`, both selected to `A0`. This is the re-measurement #232 asked for,
and the evidence DR-0024 rejects a sized in-lane stage on.

- **The six-lane deck reproduces the four-lane one.** The re-measured drive-1 lanes read
  `t05_add_r_s` **53.786 .. 128.150 ps** and `t05_add_f_s` **71.134 .. 183.889 ps** against
  the first record's identical ranges — six significant figures, and 0.2 fs at the nominal
  corner — and `t05_stage_r_s` matches to the same precision. So the sizing comparison is a
  difference inside one simulation, not between two records.
- **No in-lane stage fits, sized or not.** Per-corner worst common added delay, against the
  **7.5 ps** the timing-budget margin line has spare and T-20's whole 0.10 UI = 100 ps target:

  | remap stage | rise | fall | per-corner worst | over 100 ps | over 7.5 ps |
  |---|---|---|---|---|---|
  | `sg13g2_mux2_1`, drive 1 | 53.8 .. 128.2 ps | 71.1 .. 183.9 ps | 71.2 .. 184.2 ps | 30 / 45 | **45 / 45** |
  | `sg13g2_mux2_2`, drive 2 | 21.9 .. 56.0 ps | 52.9 .. 153.9 ps | 52.9 .. 153.9 ps | 14 / 45 | **45 / 45** |
  | `sg13g2_mux2_1` + `buf_4` | 46.1 .. 113.9 ps | 63.0 .. 181.2 ps | 63.0 .. 181.2 ps | 25 / 45 | **45 / 45** |

  The best corner of the better sized option is **52.9 ps, 7.1 times** the 7.5 ps spare.
  Sizing buys 26 % of that per-corner worst at the best corner and 16 % at the worst, and
  cuts the stage term itself 32 % at its rise minimum and 12 % at its fall maximum; the
  buffered stage buys 11 % and 1.6 % of the per-corner worst (8.2 % and 1.2 % of the stage
  term), and on the falling edge it is *worse* than the drive-1 cell at the five `mos_fs`
  corners below 1.32 V.
- **Sizing makes the pulse-width distortion worse**: `t05_pwd*_s` reads 15.2 .. 56.8 ps for
  drive 1, **24.8 .. 101.7 ps** for drive 2 and 0.5 .. 78.8 ps for the buffered stage.
  Doubling the output drive helps the rising edge about twice as much as the falling
  one (per-corner rise-gain / fall-gain ratio 1.18 .. 3.75, median 1.93), so the asymmetry
  the forwarded clock does not see nearly doubles.
- **The load term is unchanged by sizing**, as expected: `sg13g2_mux2_2`'s `A0`/`A1` devices
  are the same size as `sg13g2_mux2_1`'s, so all three lanes load the serializer identically
  (`t05_dcl*_f` −28.8 .. −24.9 fF) and sizing acts only on the stage term.

See the record's `README.md` for the per-corner tables, the buffer choice and what the
record does not settle. **Neither record measures the placement DR-0024 chose** — ahead of
the input register there is no in-lane term to measure, which is the point; the moved cost
is datapath setup time, graded by synthesis and P&R (item 7 / digital), and DR-0024's
follow-ups own it.

## dc-static

`sim/dc-static/` holds the T-06/T-07/T-08/T-11/T-24/T-28 testbenches and the one 45-corner
`klt sim` request (batch backend). Record `records/20261108T002904Z/` (batch job
`klt-sim-abe0ec2c5d05`, first-cut cells): T-06 (loaded), T-08 and T-24 fail. Record
`records/20261108T004350Z/` (batch job `klt-sim-805dd59f1580`, after the #130 sizing study):
all six rows pass at 45/45. T-24 is an extracted-capacitance estimate; T-25 is not
evaluated. See `sim/dc-static/README.md` and DR-0017.

Re-check after the #142 predriver change: `dc-static/records/20261112T001207Z/` (batch job
`klt-sim-f611a9ac49eb`, same `request.json`): 45/45 corners pass, 810/810 measurements pass,
so T-06/T-08/T-24 (and T-07, T-11, T-28) are unchanged in verdict. Report only, no
`record.json`.

Historical re-run on the #408 pad cell: `dc-static/records/20261123T001034Z/` (batch job
`klt-sim-ac6b06b68783`, same `request.json`, written by the entry point against the
post-`e47bb80` cells): 45/45 corners pass, 810/810 measurements pass — no verdict moved; only
T-24's extracted capacitance shifted (worst 84.2 / 96.4 / 90.3 -> 83.9 / 96.4 / 90.0 fF at
pad 0 / VDDIO/2 / VDDIO). Record `20261203T200536Z` measured
55.80 fF worst on the implemented data receiver with the DR-0031 primary diode.

**DR-0034 re-check (issue #196, ruling q314):** record
`dc-static/records/20261205T073331Z/` (batch job `klt-sim-c71b9f3e51e9`,
`run_dc_static.sh nominal`), the same request on the cell with the conducting secondary clamp
`XDp2 = diodevdd_2kv`: 45/45 corners, 810/810 measurements pass, no verdict moved. T-24's
data RX schematic capacitance is 62.23 / 69.95 / 86.57 fF at pad 0 / VDDIO/2 / VDDIO, an
increment of 20.3 / 23.5 / 30.8 fF over `20261203T200536Z` and 13.43 fF inside the 100 fF
target at the binding corner. The manifest cited it until the DR-0042 re-check below. It is the
schematic estimate, not the row's total: DR-0031's first-order sum with the pad landing is about
109 fF, and the extracted load is still open.

**DR-0042 re-check (#591):** record `dc-static/records/20261228T013832Z/` (batch job
`klt-sim-07f1727f0a9a`, `run_dc_static.sh nominal`), the same request on the cell with the
DR-0042 data receiver (`aib_rx_data.spice` at `b73d51e4`): 45/45 corners, 810/810
measurements pass, no verdict moved. T-06, T-07, T-08 and T-28 are bit-identical to
`20261205T073331Z`; T-24's data RX schematic capacitance is 64.57 / 72.60 / 87.54 fF at
pad 0 / VDDIO/2 / VDDIO (the pair adds 2.34 / 2.65 / 0.97 fF), 12.46 fF inside the target
at the binding corner, and `t11_hyst_mv` reads 0.0033 mV (0.0017 before). The current
manifest cites this record.

The four records above were built by hand. The next run goes through
`sim/dc-static/run_dc_static.sh nominal|esd-diode` on the shared procedure ("Record
harness" above, #228); nothing here is back-filled.

## io-cell-study

`sim/io-cell-study/` is the closed issue #196 study of the PDK's own `sg13g2_io` pad cells as the
AIB pin (operator ruling q107): pin capacitance (T-24), driver output resistance (T-08) and a
receiver level check, one 45-corner `klt sim` request on the batch fleet through the shared
procedure. Record `records/20261118T213945Z/` (first batch job `klt-sim-3b19c005842a`): 45/45
corners solved, nothing graded. Simulated. The cell that fits both T-24's and T-08's fallback
columns is `IOPadInOut16mA` (163-195 fF; 46-107 / 37-88 ohm), only at its own 3.0-3.6 V `iovdd`;
T-16 over the channel with this cell is **not measured** (the cell's transient does not converge
in ngspice 47). No switch was proposed (DR-0031 adopted `diodevdd_2kv`), and the study's generator,
runner, bench and request were removed (#647); the record and its README stay, with the commit to
recover them from. See `sim/io-cell-study/README.md`.

## esd-transient

`sim/esd-transient/` is the T-25 SIM leg (issue #196, operator ruling q210, DR-0031): one
0.5 A CDM-class triangular pulse into PAD -- both polarities, VDDIO powered and unpowered --
on the implemented `aib_io_rx` data pad (ESD plus RX), one nominal corner (`mos_tt`, 1.20 V, 27 C), local
backend, through `run_esd_transient.sh` (a thin entry point over `sim/harness/batch_record.sh`
with `--backend local` and `--plain-report`: a single-unit local run). T-25's grid column is n/a, so this is a
single-configuration bench; the bounds were fixed in DR-0031 before the run and are not
edited after it. Signed branch currents are sampled at 1.2 ns and 51.2 ns. Three DC model-check steps report the conduction models the transient
credits (the pad diode's forward I-V at the powered and unpowered rail, XMn1's drain-body
junction in the negative-pulse direction). Simulated; no MEAS exists and no CDM level is
claimed from a transient. See `sim/esd-transient/README.md` and DR-0031.

**DR-0034 re-run (issue #196, ruling q314):** the same bench on the cell with the conducting
secondary clamp `XDp2 = diodevdd_2kv`, record `esd-transient/records/20261205T073253Z/`
(klt exit 0, 16/16 graded measurements pass), re-run on the DR-0042 receiver pair as
`esd-transient/records/20261224T114521Z/` (16/16, within 0.5 % on every reading; #591). The receiver-isolation screen passes: peak PADI
is 2.338 V powered and 1.138 V unpowered against 3.5 V (6.346 V and 5.146 V in
`records/20261203T175539Z/` on the antenna diode), and `XDp2` carries 23.40 mA at each crest.
The current manifest cites this record. See `sim/esd-transient/README.md` and DR-0034.
