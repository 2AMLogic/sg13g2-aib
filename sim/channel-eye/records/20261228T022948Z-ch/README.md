# channel-eye CH record 20261228T022948Z-ch (T-01 / T-09 / T-15 / T-16 / T-18 / T-26): the DR-0042 re-run

**Simulated, pre-layout, PVT-FULL.** The nominal-channel eye record re-run on the DR-0042
cell (#591, PR #646): `design/aib_rx_data.spice` is `b73d51e4…`, the #398 supply-referenced
stage with the balanced PMOS pair from VDDIO (`XMpp`, `XMpn`) that DR-0042 adopted for the
extracted T-01 failure at `mos_ss/1.080V/-40C`. The pad is the DR-0034 cell
(`design/aib_pad_esd.spice` at `415582ef`); the channel is CH-3MM-RC at nominal `kr = kc = 1`
with the declared 100 fF far-end load (`ch_device_load=0`). Every other netlist in
`environment.netlist_closure` is unchanged from the superseded records.

- **Request**: `request_ch_1g.json` (committed, copied verbatim), 45 corners = 5 MOS bundles
  x six supplies at 1.08/1.20/1.32 V x -40/27/125 C, 33 graded measurements over 98 declared,
  the T-01 sampled-bit grade (#499) and its 20 per-phase counters included.
- **Fleet**: `sim/channel-eye/run_channel_eye.sh ch` (the shared harness, `--backend batch
  --wait-for-capacity 600 --max-units-per-job 8`, the request's `batch.max_concurrent_jobs:
  6`), the final pass as 3 jobs of 8 / 8 / 6 units on m6i.4xlarge (48-85 s, 37 s per unit
  with the job's units concurrent), client and runner klt 0.10.0 (`runner_compatibility:
  match`), ngspice 47, PDK v0.3.0, `klt` exit 0. The report's `environment.remote.run`
  carries the whole campaign: `rounds: 4`, `observed_launched_jobs: 6`, `completed_units: 45
  of 45`, `complete: true`, first launch 02:07Z, last terminal 02:40Z. `batch_job_ids` in
  `record.json` names the final pass's three jobs; the shards of the three earlier passes
  were harvested by `--resume` from the checkpoint and are not listed.
- **Superseded**: `records/20261205T112338Z-ch/` and `records/20261212T210051Z-ch/`
  (`aib_rx_data.spice` at `7863828c`), which stay committed as append-only evidence.
- **Reproduce**: `sim/channel-eye/run_channel_eye.sh ch`.

**Claim scope: CH (modeled channel). Nothing here is a TC claim.** The extracted leg on the
shipped stream `f9d84ab6…` is `layout/pex/records/20261227T232055Z/`.

## Result: all six rows pass at 45/45 corners

| Row | Checks | Worst reading (binding corner) | Against | Before the pair |
|---|---|---|---|---|
| T-01 | 1125/1125 | `t01_bit_errors` 0 at every corner, 2540 samples compared (127 UIs x 20 phases, both lanes) | 0 | 0, as `20261212T210051Z-ch` |
| T-09 | 720/720 | peak overshoot 0.0154 x VOS (`mos_sf`/1.08 V/-40 C), longest single excursion 0 s on every pin and polarity | 0.25 x VOS, 400 ps | unchanged |
| T-15 | 180/180 | `t15_af_br_long` -9.70 ps (`mos_ss`/1.32 V/125 C) | +-60 ps | -9.70 ps |
| T-16 | 360/360 | `t16_df_cf_long` 494.6 ps (`mos_ss`/1.32 V/125 C) | 470-530 ps | 494.6 ps |
| T-18 | 1845/1845 | `t18_eye_height_ok_v` 0.539 V (`mos_ss`/1.08 V/125 C), 11-12 candidate 0.40 UI windows open | >= 0.09 V | 0.539 V |
| T-26 | 180/180 | **0.699 pJ/bit** simulated (`mos_ff`/1.32 V/125 C); 0.523 pJ/bit at `mos_tt`/1.20 V/27 C | <= 1 pJ/bit | 0.707 / 0.525 pJ/bit |

`t01_open_phases` spans 5 (`mos_ff`/1.32 V/-40 C) to 11 (`mos_ss`/1.08 V/125 C), the
pre-pair record's range; the diagnostic DOUT edge count is 57.0 on both lanes everywhere.

**What the re-run says.** At the nominal channel the receiver before the pair already read
0 bit errors at all 45 corners, so T-01 does not move here: the failure DR-0042 diagnosed
was the *extracted* wire capacitance on `d1` / `d2` at `mos_ss/1.080V/-40C`, and that is the
item 7 record above, which passes on this cell. What the pair changes at the pins is the
supply energy (T-26: 0.707 -> 0.699 pJ/bit at the binding corner, 0.525 -> 0.523 at the
headline corner, the mirror's restore current no longer charging `d1` through the slow
path); T-09, T-15, T-16 and T-18 are read at the pins and are bit-identical. T-26 is
**simulated**, labelled so in `record.json` (`energy_label`).

## Still open under #591

The +-20 % R/C spread re-run (`run_channel_eye.sh ch-spread`, 180 units in 23 jobs) was
submitted at 01:49Z and stopped with 1 of 23 shards launched to give the smaller campaigns
the fleet's launches; its two allowlist entries stand until it lands. The T-19 Monte Carlo
was submitted at 01:33Z and stopped the same way (0 of 16 launched).

## Packing and fleet note

This is the first nominal-channel record on `CH_TIMEOUT_S`: the request now carries the
spread request's `timeout_s` 400 and `CH_UNITS_PER_JOB` 8, so the 45-corner grid is 6 jobs
and not 45 one-unit jobs (`gen_channel_eye.py`; the former 2400 s predates the Mn1 cell
change, a corner is 24-38 s). A first submit at 01:25Z on the old shape (45 jobs) launched
7 in 20 minutes and was stopped. The 6-job form was submitted at 01:49Z against a queue of
20 to 37 waiting launches; three passes lost shards to `batch_no_capacity` (with 6 shards
and a cap of 6 the capacity wait is one run-wide 600 s deadline, not per shard) and wrote
no record; the harness printed its `CHANNEL_EYE_WORK=… CHANNEL_EYE_RESUME=1` line each
time and each resumed pass harvested the completed units. The fourth pass (02:29Z)
completed the grid and wrote this record. Nothing ran locally.
