# clock-path TC L2 wire-bond loopback record 20261228T015247Z-l2 (T-17 / T-04 / T-02 SIM half): the DR-0042 re-run

**Simulated, pre-layout, PVT-FULL.** The L2 record re-run on the DR-0042 cell (#591, PR #646):
the bench's data lane carries `design/aib_rx_data.spice` at `b73d51e4…` (the #398
supply-referenced receiver with the balanced PMOS pair from VDDIO that DR-0042 adopted for
the extracted T-01 failure). The clock path itself (`aib_tx_clk`, `aib_rx_clk`, the DR-0034
pad `aib_pad_esd.spice` at `415582ef`) is unchanged from the superseded record.

- **Request**: `request_l2.json` (committed, copied verbatim), 45 corners = 5 MOS bundles x
  VDD 1.08/1.20/1.32 V x -40/27/125 C, 2 graded measurements (`t17_dcd_c`, `t17_dcd_cb`)
  and 13 report-only ones (`t17_hi_*`, `t17_per_*`, `t02_*`, `t04_*`).
- **Load model**: the declared L2 wire-bond loopback of `spec/test-configuration.md` (DR-0009):
  two 2 nH bond wires in series per loop (4 nH) and 0.5 pF per pin at both ends; placeholder
  package assumptions, `sg13g2_bondpad` carries no electrical content in PDK v0.3.0.
- **Fleet**: `sim/clock-path/run_clock_path.sh l2` (the shared harness, `--backend batch
  --wait-for-capacity 600 --max-units-per-job 15`, the request's `batch.max_concurrent_jobs:
  6`), the final pass as 3 jobs of 7 / 7 / 6 units on m6i.4xlarge (14-37 s), client and runner
  klt 0.10.0 (`runner_compatibility: match`), ngspice 47, PDK v0.3.0, `klt` exit 0. The
  report's `environment.remote.run` carries the whole campaign: `rounds: 3`,
  `observed_launched_jobs: 5`, `completed_units: 45 of 45`, `complete: true`, first launch
  01:31Z, last terminal 02:03Z.
  `batch_job_ids` in `record.json` names the final pass's three jobs; the shards of the two
  earlier passes were harvested by `--resume` from the checkpoint and are not listed.
- **Superseded**: `records/20261212T232407Z-l2/` (`aib_rx_data.spice` at `7863828c`), which
  stays committed as append-only evidence.
- **Reproduce**: `sim/clock-path/run_clock_path.sh l2`.

**Claim scope: TC (L2 wire-bond loopback, declared package assumptions). Nothing here is a
CH claim.** L1 is reported separately; the item 7 extracted link campaign is
`layout/pex/records/20261227T232055Z/`.

## T-17: PASS at 45/45 corners, 90/90 graded measurements

| Quantity | Value | Signed margin vs +-3 pp | Corner / leg |
|---|---|---|---|
| Worst `t17_dcd_c` | +2.157 % (`0.0215656`) | +0.843 pp | `mos_sf` / 1.20 V / 125 C |
| Worst `t17_dcd_cb` | +2.157 % (`0.0215653`) | +0.843 pp | `mos_sf` / 1.20 V / 125 C |
| Signed span, both legs | -0.2891 % (`mos_fs` / 1.20 V / 27 C) to +2.1566 % | | |

**Digit for digit the `20261212T232407Z-l2` reading on the receiver before the pair**: T-17
is the forwarded-clock duty cycle at the TX pad, measured on `txpc` / `txpcb`, and the data
receiver is not in that path. `t04_latency_s` (179.1-403.0 ps) is likewise unchanged.

## What did move: the report-only T-02 data-to-clock separations

The data lane's receiver output is what the pair changed, and the report-only `t02_*`
separations (RX data edge against the RX clock edges, DR-0026: no numeric bound) read it:

| Separation | `20261212T232407Z-l2` (before the pair) | this record (DR-0042) |
|---|---|---|
| `t02_cr_df` | 618.4 .. **1184.8** ps (max at ss/1.08 V) | 534.3 .. 643.0 ps |
| `t02_df_cf` | **-175.1** .. 369.7 ps (min at ss/1.08 V) | 344.6 .. 453.9 ps |
| `t02_cf_dr` | 469.7 .. 613.6 ps | 515.9 .. 616.6 ps |
| `t02_dr_cr` | 391.8 .. 520.7 ps | 388.9 .. 474.4 ps |

The old cell's slow data fall at the low-supply ss corner (the clock rise leading the data
fall by up to 1.18 ns, the data fall leading the clock fall by 175 ps) is what the balanced
PMOS pair removed: every separation now sits inside a 534-643 ps band around half a UI.
That is the T-19 mechanism (`sim/mc/README.md`), read here as report-only evidence; T-19's
own re-run on this cell is still open under #591.

## Fleet note

Submitted 01:25Z as 3 jobs of 15 units; two submits were refused for fleet capacity
(`batch_no_capacity`, each shard's 600 s wait expiring behind a queue of 20 to 37 waiting
launches against the 640 vCPU budget) and wrote no record. The harness printed its
`CLOCK_PATH_WORK=… CLOCK_PATH_RESUME=1` line each time and the resumed passes harvested
the completed units; the third pass (01:52Z) completed the grid and wrote this record.
Nothing ran locally.
