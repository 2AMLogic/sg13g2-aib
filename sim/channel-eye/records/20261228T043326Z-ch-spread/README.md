# channel-eye CH spread record 20261228T043326Z-ch-spread (T-01 / T-09 / T-15 / T-16 / T-18 / T-26): the DR-0042 re-run

**Simulated, pre-layout, PVT-FULL x four channel-spread pairs.** The +-20 % R/C spread
record re-run on the DR-0042 cell (#591, PR #646): `design/aib_rx_data.spice` is
`b73d51e4…`, the #398 supply-referenced stage with the balanced PMOS pair from VDDIO
(`XMpp`, `XMpn`) that DR-0042 adopted for the extracted T-01 failure at
`mos_ss/1.080V/-40C`. The pad is the DR-0034 cell (`design/aib_pad_esd.spice` at
`415582ef`); the channel is CH-3MM-RC at the declared `kr`, `kc` in {0.8, 1.2} (zipped to
the four pairs 0.8/0.8, 0.8/1.2, 1.2/0.8, 1.2/1.2) with the declared 100 fF far-end load,
the T-12 sensitivity grid. Every other netlist in `environment.netlist_closure` is
unchanged from the superseded records.

- **Request**: `request_ch_spread_1g.json` (committed, copied verbatim), 180 units = 45
  PVT-FULL corners (5 MOS bundles x six supplies at 1.08/1.20/1.32 V x -40/27/125 C) x
  four (kr, kc) pairs; the same 33 graded measurements over 98 declared as the nominal
  request, the T-01 sampled-bit grade (#499) and its 20 per-phase counters included.
- **Fleet**: `sim/channel-eye/run_channel_eye.sh ch-spread` (the shared harness,
  `--backend batch --wait-for-capacity 600 --max-units-per-job 8`, the request's
  `batch.max_concurrent_jobs: 6`), 23 jobs of 8 units (the last, 4) on m6i.4xlarge,
  46-69 s each, client and runner klt 0.10.0 (`runner_compatibility: match`), ngspice 47,
  PDK v0.3.0, `klt` exit 0. Two passes: the first submit (04:09:55Z) launched 22 of 23
  shards and lost the 23rd to `batch_no_capacity` when its 600 s wait ran out, so the
  harness wrote no record and printed its `CHANNEL_EYE_WORK=… CHANNEL_EYE_RESUME=1`
  line; the resumed pass (04:33:26Z) harvested the 172 completed units from the
  checkpoint and launched the one remaining shard. `environment.remote.run` carries the
  whole campaign: `rounds: 2`, `observed_launched_jobs: 23`, `completed_units: 180 of
  180`, `complete: true`, first launch 04:11Z, last terminal 04:38Z. `batch_job_ids` in
  `record.json` names the 23 jobs. Nothing ran locally.
- **Superseded**: `records/20261205T111232Z-ch-spread/` (T-09, T-15, T-16, T-18, T-26)
  and `records/20261212T211433Z-ch-spread/` (T-01), both on `aib_rx_data.spice` at
  `7863828c`; they stay committed as append-only evidence.
- **Reproduce**: `sim/channel-eye/run_channel_eye.sh ch-spread`.

**Claim scope: CH (modeled channel at the declared spread). Nothing here is a TC claim.**
The nominal-channel record on this cell is `records/20261228T022948Z-ch/`; the extracted
leg on the shipped stream `f9d84ab6…` is `layout/pex/records/20261227T232055Z/`.

## Result: all six rows pass at 180/180 units

| Row | Checks | Worst reading (binding unit) | Against | Before the pair |
|---|---|---|---|---|
| T-01 | 4500/4500 | `t01_bit_errors` 0 at every unit, 2540 samples compared (127 UIs x 20 phases, both lanes) | 0 | 0, as `20261212T211433Z-ch-spread` |
| T-09 | 2880/2880 | peak overshoot 0.0171 x VOS (`mos_sf`/1.08 V/-40 C, kr 0.8 / kc 0.8, pin CB), undershoot 0.0210 x VOS (`mos_fs`/1.08 V/-40 C); every `t09_longest_*` 0 s | 0.25 x VOS, 400 ps | unchanged |
| T-15 | 720/720 | `t15_af_br_long` -12.34 ps (`mos_ss`/1.32 V/27 C, kr 0.8 / kc 1.2) | +-60 ps | -12.34 ps |
| T-16 | 1440/1440 | `t16_df_cf_long` 493.000 ps, 23.00 ps of margin (`mos_ss`/1.32 V/27 C, kr 0.8 / kc 1.2); the eight edges span 493.000-506.110 ps | 470-530 ps | 23.00 ps |
| T-18 | 7380/7380 | `t18_eye_height_ok_v` 0.538 V (`mos_ss`/1.08 V/125 C, kr 1.2 / kc 1.2), 11-12 candidate 0.40 UI windows open | >= 0.09 V | 0.538 V |
| T-26 | 720/720 | **0.761 pJ/bit** simulated (`mos_ff`/1.32 V/125 C, kr 1.2 / kc 1.2); 0.575 pJ/bit at `mos_tt`/1.20 V/27 C, kr 1.2 / kc 1.2 and 0.471 at kr 0.8 / kc 0.8 | <= 1 pJ/bit | 0.769 pJ/bit |

`t01_open_phases` spans 5 (`mos_ff`/1.32 V/-40 C, kr 0.8 / kc 0.8) to 11 (`mos_ss`/1.08
V/27 C, kr 1.2 / kc 1.2), the pre-pair record's range; the diagnostic DOUT edge count is
57.0 on both lanes at every unit.

**What the re-run says.** At the declared spread, as at the nominal channel
(`20261228T022948Z-ch`), the receiver before the pair already read 0 bit errors at every
unit, so T-01 does not move: the failure DR-0042 diagnosed was the *extracted* wire
capacitance on `d1` / `d2` at `mos_ss/1.080V/-40C`, which is the item 7 record above.
T-09, T-15, T-16 and T-18 are read at the pins and are bit-identical to the pre-pair
record, apart from T-16's upper edge moving 1 fs (505.552 -> 505.553 ps). The pair's
effect is on the supply energy (T-26): the worst spread unit falls 0.769 -> 0.761
pJ/bit, the mirror's restore current no longer charging `d1` through the slow path.
Per spread pair the T-26 worst is 0.638 / 0.638 / 0.760 / 0.761 pJ/bit (kr/kc 0.8/0.8,
0.8/1.2, 1.2/0.8, 1.2/1.2), the T-16 worst margin 23.89 / 24.02 / 23.00 / 23.69 ps and
the T-18 eye 0.539 / 0.539 / 0.539 / 0.538 V. T-26 is **simulated**, labelled so in
`record.json` (`energy_label`).

## Still open under #591

The T-19 Monte Carlo on this cell (`sim/mc/`, one allowlist entry), then `run_pex.sh
delta pins` and `delta column`.
