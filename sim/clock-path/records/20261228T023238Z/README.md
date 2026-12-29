# clock-path CH record 20261228T023238Z (T-17 / T-04 / T-02 SIM half): the DR-0042 re-run

**Simulated, pre-layout, PVT-FULL.** The nominal-channel clock-path record re-run on the
DR-0042 cell (#591, PR #646): the bench's data lane carries `design/aib_rx_data.spice` at
`b73d51e4…` (the #398 supply-referenced receiver with the balanced PMOS pair from VDDIO that
DR-0042 adopted for the extracted T-01 failure). The clock path itself (`aib_tx_clk`,
`aib_rx_clk`, the DR-0034 pad `aib_pad_esd.spice` at `415582ef`, `spec/channel/channel_rc.cir`
CH-3MM-RC at nominal `kr = kc = 1`) is unchanged from the superseded record.

- **Request**: `request.json` (committed, copied verbatim), 45 corners = 5 MOS bundles x
  VDD 1.08/1.20/1.32 V x -40/27/125 C, 2 graded measurements (`t17_dcd_c`, `t17_dcd_cb`)
  and 13 report-only ones.
- **Stimulus**: ideal complementary 50 % 500 MHz clock (`clock_stim.inc`), so the measured
  TX-pad duty-cycle distortion is what the TX clock path adds under the CH load.
- **Fleet**: `sim/clock-path/run_clock_path.sh ch` (the shared harness, `--backend batch
  --wait-for-capacity 600 --max-units-per-job 3`, the request's `batch.max_concurrent_jobs:
  6`), the final pass as 3 jobs of 3 units on m6i.4xlarge (16-35 s), client and runner klt
  0.10.0 (`runner_compatibility: match`), ngspice 47, PDK v0.3.0, `klt` exit 0. The report's
  `environment.remote.run` carries the whole campaign: `rounds: 4`,
  `observed_launched_jobs: 15`, `completed_units: 45 of 45`, `complete: true`, first launch
  01:31Z, last terminal 02:44Z. `batch_job_ids` in `record.json` names the final pass's
  three jobs; the shards of the three earlier passes were harvested by `--resume` from the
  checkpoint and are not listed.
- **Superseded**: `records/20261205T101615Z/` (`aib_rx_data.spice` at `7863828c`), which
  stays committed as append-only evidence.
- **Reproduce**: `sim/clock-path/run_clock_path.sh ch`.

**Claim scope: CH (modeled channel CH-3MM-RC, nominal).** The TC halves are the L1 and L2
records; the item 7 extracted link campaign is `layout/pex/records/20261227T232055Z/`.

## T-17: PASS at 45/45 corners, 90/90 graded measurements

| Quantity | Value | Signed margin vs +-3 pp | Corner / leg |
|---|---|---|---|
| Worst `t17_dcd_c` | -0.414 % (`-0.00414336`) | +2.586 pp | `mos_sf` / 1.08 V / -40 C |
| Worst `t17_dcd_cb` | -0.414 % (`-0.00414336`) | +2.586 pp | `mos_sf` / 1.08 V / -40 C |
| Signed span, both legs | -0.4143 % (`mos_sf` / 1.08 V / -40 C) to +0.3092 % (`mos_ss` / 1.32 V / 125 C) | | |

**Digit for digit the `20261205T101615Z` reading on the receiver before the pair**: T-17 is
the forwarded-clock duty cycle at the TX pad, measured on `txpc` / `txpcb`, and the data
receiver is not in that path. `t04_latency_s` (179.1-403.0 ps) is likewise unchanged.

## What did move: the report-only T-02 data-to-clock separations

| Separation | `20261205T101615Z` (before the pair) | this record (DR-0042) |
|---|---|---|
| `t02_cr_df` | 618.2 .. **1200.6** ps (max at ss/1.08 V) | 542.9 .. 621.3 ps |
| `t02_df_cf` | **-213.7** .. 370.0 ps (min at ss/1.08 V) | 367.1 .. 446.9 ps |
| `t02_cf_dr` | 510.4 .. 606.9 ps | 541.9 .. 609.6 ps |
| `t02_dr_cr` | 400.1 .. 502.7 ps | 397.3 .. 472.2 ps |

As in the L2 re-run (`records/20261228T015247Z-l2/`): the old cell's slow data fall at the
low-supply ss corner is what the balanced PMOS pair removed. These separations are
report-only (DR-0026: no numeric bound for T-02); T-19's own re-run on this cell is still
open under #591.

## Fleet note

Submitted 01:25Z as 15 jobs of 3 units against a queue of 20 to 37 waiting launches; three
passes lost shards to `batch_no_capacity` (each shard's 600 s wait expiring) and wrote no
record. The harness printed its `CLOCK_PATH_WORK=… CLOCK_PATH_RESUME=1` line each time and
each resumed pass harvested the completed units; the fourth pass (02:32Z) completed the grid
and wrote this record. Nothing ran locally.
