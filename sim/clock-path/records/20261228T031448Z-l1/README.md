# clock-path TC L1 on-die RC loopback record 20261228T031448Z-l1 (T-17 / T-04 / T-02 SIM half): the DR-0042 re-run

**Simulated, pre-layout.** The L1 record re-run on the DR-0042 cell (#591, PR #646): the
bench's data lane carries `design/aib_rx_data.spice` at `b73d51e4…` (the #398
supply-referenced receiver with the balanced PMOS pair from VDDIO that DR-0042 adopted for
the extracted T-01 failure). The clock path (`aib_tx_clk`, `aib_rx_clk`, the DR-0034 pad
`aib_pad_esd.spice` at `415582ef`) and the declared L1 load model are unchanged from the
superseded record.

- **Request**: `request_l1.json` (committed, copied verbatim), 225 corners = PVT-FULL (5 MOS
  bundles x VDD 1.08/1.20/1.32 V x -40/27/125 C) x 5 `(kr_l1, kc_l1)` points (nominal and the
  four independent +-20 % box corners), 2 graded measurements (`t17_dcd_c`, `t17_dcd_cb`)
  and 13 report-only ones.
- **Load model**: the declared L1 on-die RC loopback of `spec/test-configuration.md` (DR-0009):
  `chan_rlc` at `len_mm=3` with the inductance removed (`l_mm=0`) and `cfar=0`, so the real
  far-end `aib_pad_esd` + `aib_rx_clk` cells load each far end.
- **Fleet**: `sim/clock-path/run_clock_path.sh l1` (the shared harness, `--backend batch
  --wait-for-capacity 600 --max-units-per-job 15`, the request's `batch.max_concurrent_jobs:
  6`), the final pass as 2 jobs of 1 unit on m6i.4xlarge (15-33 s), client and runner klt
  0.10.0 (`runner_compatibility: match`), ngspice 47, PDK v0.3.0, `klt` exit 0. The report's
  `environment.remote.run` carries the whole campaign: `rounds: 6`, `observed_launched_jobs:
  38`, `completed_units: 225 of 225`, `complete: true`, first launch 01:37Z, last terminal
  03:18Z. `batch_job_ids` in `record.json` names the final pass's two jobs; the shards of the
  five earlier passes were harvested by `--resume` from the checkpoint and are not listed.
- **Superseded**: `records/20261212T232548Z-l1/` (`aib_rx_data.spice` at `7863828c`), which
  stays committed as append-only evidence.
- **Reproduce**: `sim/clock-path/run_clock_path.sh l1`.

**Claim scope: TC (L1 on-die RC loopback model). Nothing here is a CH claim.** L2 is
`records/20261228T015247Z-l2/`; the item 7 extracted link campaign is
`layout/pex/records/20261227T232055Z/`.

## T-17: PASS at 225/225 corners

| Quantity | Value | Signed margin vs +-3 pp | Corner / leg |
|---|---|---|---|
| Worst `t17_dcd_c` | -0.5255 % (`-0.00525505`) | +2.4745 pp | `mos_sf` / 1.08 V / -40 C, `kc_l1=0.8, kr_l1=1.2` |
| Worst `t17_dcd_cb` | -0.5255 % (`-0.00525503`) | +2.4745 pp | same corner |
| Signed span, both legs | -0.5255 % to +0.4350 % (`mos_ss` / 1.32 V / 125 C, `kc_l1=1.2, kr_l1=0.8`) | | |

Per `(kr_l1, kc_l1)` group (45 corners, 270 checks each): all five pass; the binding
signed DCD per group is -0.5205 % (0.8 / 0.8), -0.5255 % (0.8 / 1.2), -0.4155 % (1 / 1),
+0.4350 % (1.2 / 0.8) and +0.4331 % (1.2 / 1.2). **Digit for digit the
`20261212T232548Z-l1` reading on the receiver before the pair**: T-17 is the forwarded-clock
duty cycle at the TX pad, and the data receiver is not in that path. `t04_latency_s`
(171.0-423.2 ps) is likewise unchanged.

## What did move: the report-only T-02 data-to-clock separations

| Separation | `20261212T232548Z-l1` (before the pair) | this record (DR-0042) |
|---|---|---|
| `t02_cr_df` | 607.7 .. **1210.8** ps (max at ss/1.08 V/-40 C) | 539.4 .. 623.7 ps |
| `t02_df_cf` | **-227.9** .. 377.8 ps (min at ss/1.08 V/-40 C) | 364.3 .. 446.6 ps |
| `t02_cf_dr` | 506.8 .. 610.1 ps | 543.5 .. 612.9 ps |
| `t02_dr_cr` | 397.5 .. 507.1 ps | 394.7 .. 474.4 ps |

As in the CH and L2 re-runs: the old cell's slow data fall at the low-supply ss corner is
what the balanced PMOS pair removed. These separations are report-only (DR-0026); T-19's
own re-run on this cell is still open under #591.

## Remaining unverified coverage (unchanged)

1. The physical TopMetal2 route is not drawn or extracted (#182); real extracted R, C and
   inductance (`l_mm=0` here) are unverified.
2. The planned indirect silicon observation through DDR shmoo asymmetry is unverified
   (receiver and datapath asymmetry add to TX-pad DCD there).
3. Pre-layout schematic only; the item 7 extracted link campaign covers the modeled channel.

## Fleet note

Submitted 01:25Z as 15 jobs of 15 units against a queue of 20 to 37 waiting launches; five
passes lost shards to `batch_no_capacity` (each shard's 600 s wait expiring) and wrote no
record, and one resumed pass failed at once on a transient AWS credential error. The harness
printed its `CLOCK_PATH_WORK=… CLOCK_PATH_RESUME=1` line each time and each resumed pass
harvested the completed units; the sixth pass (03:14Z, the last two units) completed the grid
and wrote this record. Nothing ran locally.
