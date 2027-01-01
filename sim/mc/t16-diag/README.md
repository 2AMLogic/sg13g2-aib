# T-16 diagnosis: which edge and which stage set the two SS misses (issue #609)

**Status: a diagnosis, not a graded record.** Nothing under `design/`, `sim/mc/tb_t16.cir`,
`sim/mc/edge_lane.inc` or `spec/` is changed by this directory, so no layout, LVS, extraction
or signoff record bound to the cells needs re-running and none was re-run. The T-16 row
stays as `sim/mc/records/20261208T151641Z-t16/` (MOS mismatch) and
`records/20261224T060329Z-t16-rmm/` (MOS + poly-resistor mismatch) read it: **unmet at
`ss/1.080V/125C` and `ss/1.080V/27C`**, by -2.22 ps and -1.67 ps at the one-sided 95 % bound
on sigma (DR-0037), -2.61 ps and -1.54 ps with the resistor sections on. The limits and the
gate are not touched here.

The stage and candidate tables below were read at `fa9b566` with the bench, cells and
channel of those records. The two Monte Carlo records' means and those nominal probes
agree to about 0.25 ps at the reported corners.

## What T-16 compares

`tb_t16.cir` launches one rising edge on the data lane at 2 ns and the clock pair 500 ps
later: `dcp` rises, `dcn` falls. The graded delay runs from the data lane's RX pad crossing
half its rail (`dsa = rxa - VDD_arx/2`, single-ended, a **rising** edge) to
`rxc - rxcb` crossing zero. The clock crossing is the midpoint of a **rising** pad on the
PMOS pull-up leg and a **falling** pad on the NMOS pull-down leg, so

    skew  =  t_clock,rise - t_data,rise  +  (t_clock,fall - t_clock,rise) / 2

to within the curvature of the two edges. The first term is the receiver-loading difference
between the two lane types (`lane` on `aib_rx_data`, `lane_clk` on `aib_rx_inv`); the second
is the driver's own rise/fall mismatch at the RX pad, halved.

## Stage timings (nominal, one corner per run)

`stage_probe.py` reads the half-rail crossing of every stage from the TX input to the RX pad
at one operating point (local `ngspice -b`, the non-mismatch corner sections, no Monte
Carlo; [local-probes/20261224T0950Z/stage_probes.json](local-probes/20261224T0950Z/stage_probes.json),
8 of the 45 PVT-FULL corners read by hand while the batch fleet refused the 45-corner
request, see "Fleet" below). Times in ps after the stimulus midpoint; the MC mean is the
MOS-only record's at that corner.

| Corner | Nominal skew | MC mean | clock fall − rise, RX pad | TX pad | output drain | PMOS off − NMOS on (GP rise − GN rise) | NMOS off − PMOS on (GN fall − GP fall) | clock rise − data rise, RX pad |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `ss/1.08V/125C` | +4.12 | +3.89 | +8.27 | +7.96 | +25.45 | +54.2 | +12.6 | +0.21 |
| `ss/1.08V/27C` | +4.80 | +4.85 | +9.42 | +9.02 | +26.68 | +52.2 | +13.4 | +0.21 |
| `ss/1.08V/-40C` | +3.83 | +3.64 | +7.49 | +7.32 | +25.06 | +48.3 | +13.4 | +0.21 |
| `tt/1.2V/27C` | +1.19 | +1.13 | +2.36 | +2.40 | +19.06 | +43.2 | +8.3 | +0.11 |
| `ff/1.08V/125C` | -2.05 | -1.89 | -4.80 | -3.78 | +11.39 | +41.5 | +2.9 | +0.12 |
| `ff/1.08V/-40C` | -3.00 | -3.09 | -7.21 | -4.48 | +11.26 | +39.3 | +5.3 | +0.10 |
| `sf/1.08V/-40C` | -0.99 | -0.94 | -2.54 | -5.72 | +11.04 | +40.4 | +8.8 | +0.15 |
| `fs/1.08V/27C` | +2.72 | +2.80 | +5.14 | +5.20 | +21.26 | +50.6 | +8.5 | +0.16 |

## Which edge, which stage

1. **The edge is the clock pair's falling edge.** At `ss/1.08V` the falling clock pad crosses
   half-rail 7.5 to 9.4 ps after the rising one, so the differential clock crossing sits
   3.8 to 4.8 ps late against the rising data edge. The nominal skew is half the fall-minus-rise
   difference at the RX pad at every corner listed, to within 0.6 ps (8.27 / 2 = 4.14 against
   4.12; -7.21 / 2 = -3.6 against -3.0; the remainder is the two edges' different shapes and
   the clock pads' 0.1 to 0.2 ps loading difference). The sign follows the PMOS: positive
   where the PMOS is slow (ss, fs), negative where it is fast (ff, sf), because GP rises
   through a PMOS and a slow one holds the output PMOS on longer.
2. **The stage is the TX predriver's turn-off of the output PMOS.** In `aib_tx_data` the
   output PMOS `XMp` is switched off by GP rising, and GP is pulled up by one 4 um / 0.13 um
   PMOS (`XMnd1p`; the parallel `XMnd2p` is off at OE = 1) charging the 54-finger `XMp` gate,
   while the output NMOS `XMn` is switched on by GN rising, pulled up by the two series
   8 um / 0.13 um PMOS of #142 charging the 22-finger `XMn` gate. On every falling edge the
   NMOS is therefore on 39 to 54 ps before the PMOS releases, and the two fight: the output
   drain crosses half-rail 11 to 27 ps later on the falling edge than on the rising one, at
   every corner. The rising edge has the mirror-image overlap of only 3 to 13 ps. The series
   resistors `XRsp`/`XRsn` and the pad and channel capacitance average the drain difference
   to between -7.2 and +9.4 ps at the RX pad.
3. **What it is not.** The receiver-loading difference is 0.1 to 0.2 ps (last column), so the
   #398 receive split does not set the misses; doubling either receiver's input devices moves
   the nominal skew by under 0.5 ps (`rxinv_2x`, `rxdata_in2x` below). The channel is the same
   for both lanes.

## Why the window is missed, in numbers

At `ss/1.08V/125C` the record's sigma is 3.90 ps; seven sigma at the one-sided 95 % bound is
28.3 ps of the 30 ps limit, which leaves |mean| <= 0.7 ps for a +1 ps margin. At
`ff/1.08V/125C` (sigma 3.49 ps) it leaves 3.6 ps; at `sf/1.08V/-40C` 3.7 ps. The mean's
corner spread is +4.8 (`ss/1.08V/27C`) to -3.1 ps (`ff/1.08V/-40C`). A change that
re-centres the mean acts on the SS and FF families alike (next section), and the SS-to-FF/125
spread of 6.2 ps is wider than the 4.3 ps the two windows allow together with no margin at
all. **Re-centring alone cannot close both sides at the recorded sigmas; a smaller sigma is
what widens the windows.** At sigma 3.0 ps (ss) and 2.7 ps (ff) the present means would pass
with 2.5 ps or more to spare.

## Candidate screen (nominal, local, not design changes)

The nominal skew of a bench copy of one cell with one resize, at the two missing corners and
the tightest on the negative side
([local-probes/20261224T0950Z/cand_screen.json](local-probes/20261224T0950Z/cand_screen.json)).
These readings are a **local sweep of 55 `ngspice -b` runs** (11 candidates x 5 corners, one
serial loop on the dispatch host, after the fleet refused). That deviates from the rule that two
or more corners go to the batch fleet. The fleet form of the screen is
`request_t16_nomscreen.json` (below); `cand_screen.py` now reads one candidate at one corner per
invocation.
`w`/`ng` are changed on the named instances only; nodes, model, `l` and `m` stay as `design/`
has them.

| Candidate (bench copy of `aib_tx_data` unless named) | ss/1.08 V/125 C | ss/1.08 V/27 C | ff/1.08 V/125 C | ff/1.08 V/-40 C | sf/1.08 V/-40 C |
|---|---:|---:|---:|---:|---:|
| `base` (as designed) | +4.12 | +4.80 | -2.05 | -3.00 | -0.99 |
| `nand_p1.5x`: `XMnd1p`/`XMnd2p` 4u/2 -> 6u/3 | -0.13 | +1.25 | -5.54 | -5.33 | -3.97 |
| `nand_p2x`: 4u/2 -> 8u/4 | -2.10 | -0.60 | -7.00 | -6.40 | -5.59 |
| `nand_p3x`: 4u/2 -> 12u/6 | -6.60 | -5.09 | -9.81 | -8.64 | -9.54 |
| `nand_2x`: all four NAND devices 2x | +28.24 | +29.37 | +13.28 | +14.68 | +22.29 |
| `predrv_2x`: NAND and NOR devices 2x | +19.62 | +20.89 | +6.48 | +7.15 | +16.19 |
| `predrv_4x`: NAND and NOR devices 4x | +33.39 | +37.25 | +14.36 | +18.41 | +32.96 |
| `xmn16`: output NMOS `XMn` 22u/22 -> 16u/16 | +12.93 | +11.70 | +5.25 | +3.64 | +5.75 |
| `xmn30`: `XMn` 22u/22 -> 30u/30 | +0.32 | +3.09 | -6.59 | -5.32 | -4.81 |
| `rxinv_2x`: `aib_rx_inv` input stage 2x | +4.62 | +5.26 | -1.66 | -2.64 | -0.60 |
| `rxdata_in2x`: `aib_rx_data` input pair 2x | +3.88 | +4.57 | -2.24 | -3.18 | -1.17 |

Reading it against the allowed |mean| (0.7 ps at `ss/1.08V/125C`, 2.2 at `ss/1.08V/27C`, 3.6
at `ff/1.08V/125C`, 5.9 at `ff/1.08V/-40C`, 3.7 at `sf/1.08V/-40C`, each for a +1 ps margin at
the recorded sigma):

- **Shortening the fight re-centres SS and pushes FF out.** `nand_p1.5x` brings both SS
  corners inside (+1.25 at 27 C is 0.9 ps inside) and moves `ff/1.08V/125C` to -5.54 and
  `sf/1.08V/-40C` to -3.97, 1.9 and 0.3 ps outside. `nand_p2x` and `nand_p3x` move every
  corner further the same way. The shift is 4 to 6 ps at every corner because the predriver's
  overlap is a design property, not a corner property.
- **A wider output NMOS does the same from the other side** (`xmn30`: `ss/1.08V/125C`
  inside, `ss/1.08V/27C` 0.9 ps outside, `ff/1.08V/125C` and `sf/1.08V/-40C` 3.0 and 1.1 ps
  outside): the falling edge is what both levers speed up.
- **Widening the whole predriver exposes the output pair's own mismatch.** With the NAND
  pull-down and the NOR pull-up also 2x (`nand_2x`, `predrv_2x`, `predrv_4x`) the fight
  drops to about 10 ps on both edges and the falling edge is left to the 22 um NMOS leg
  alone, which at SS and FS is slower than the 54 um PMOS leg: the skew goes 13 to 37 ps
  positive. The fight the design has today is also what holds the rising edge back.
- **Receiver sizing shifts nominal skew by under 0.5 ps** in these probes.

None of these is proposed as a design change. Each is one nominal reading per corner of a
bench copy; what decides whether any path closes the row is the sigma it leaves at
`ss/1.08V/125C` and at the FF/SF corners, which only Monte Carlo shows.

## What is still to be measured: the fleet requests

`gen_t16_diag.py` derives four decks from `tb_t16.cir`, `edge_lane.inc` and `design/` by
anchored substitution (`python3 -I sim/mc/t16-diag/gen_t16_diag.py --check`; CI's freshness
check), each with the bench's lane triple replicated side by side so one unit reads every
variant under the same corner and the same draws:

| Request | Grid | Variants | What it settles |
|---|---|---|---|
| `request_t16_stages.json` (`tb_t16_stages.cir`) | 45 PVT-FULL corners, no MC | v0 as designed; v1 clock pair on `aib_rx_data`; v2 data lane on `aib_rx_inv`; v3 no receiver; v4 no RX-side ESD; v5 no TX-side ESD; v6 no channel; plus v0's stage crossings | the nominal stage table on the whole grid, and the receiver, ESD and channel shares by removal |
| `request_t16_nomscreen.json` (`tb_t16_nomscreen.cir`) | ss, ff, sf at 1.08 V, -40, 27 and 125 C, no MC | r0..r10: the candidate table's rows, in order | the nominal candidate skews from the fleet (the table's five corners are among the nine; GP/GN timings are not measured) |
| `request_t16_mmattrib.json` (`tb_t16_mmattrib.cir`) | `ss/1.08V` at 27 and 125 C, 200 draws | m0 as designed; m1 TX predriver mismatch off; m2 output pair off; m3 receivers off; m4 ESD cells off; m5 all TX off (`mm_ok=0` on bench copies of the cells) | which device group carries the 3.9 ps sigma at the two missing corners |
| `request_t16_screen.json` (`tb_t16_screen.cir`) | ss, ff, sf at 1.08 V, 27 and 125 C, 200 draws | m0..m5 and c1 = `nand_p1.5x`, c2 = `nand_p2x` | the attribution on both sides of the window, and whether the shorter fight lowers the FF/SF sigma enough for those corners to survive the shift |

Run them on the batch fleet, never locally as a grid:

    source sim/harness/env.sh
    cd sim/mc/t16-diag && klt sim request_t16_screen.json --backend batch --wait-for-capacity 600 -o <work>

Seed 4490 (not one of the recorded campaign seeds, 4410..4431). None of the four is a
graded record and none carries a negative control; the control of the bench they reuse is
the DR-0035 one the MOS-only records ran.

**Fleet, 2026-12-24.** All three were refused for capacity on every launch attempt while
this diagnosis was written (`batch_no_capacity`: 320 to 800 vCPU "in flight" against
`BATCH_MAX_VCPU = 224`, 2am#9936; the refusal the #524 T-16 record also met,
2AMLogic/2am#10101). The 45-corner stage job `klt-sim-2c8f4ba18c95` and the screen's twelve
shards were submitted with `--wait-for-capacity` and had not launched at the time of
writing; their readings are not claimed here.
The nominal screen (`request_t16_nomscreen.json`, job `klt-sim-45426b738541`) was submitted
later the same day with `--wait-for-capacity 600` and was refused through the whole wait
(`batch_concurrency_cap`, then `batch_no_capacity`); it has not run, and the candidate table
above is still the local sweep's.

**Current netlist, 2026-12-26.** The earlier tables use the netlist of `86a7260`. Since then
one file of the T-16 closure changed. Commit `1d53038` (#591, DR-0042) added the PMOS input pair
`XMpp`/`XMpn` to `design/aib_rx_data.spice` (sha256 `7863828c` -> `b73d51e4`; `aib_tx_data`,
`aib_rx_inv`, the pad, `edge_lane.inc`, `tb_t16.cir` and the channel are byte-identical, and
`gen_t16_diag.py --check` passes at `44d86a3`). The two T-16 records therefore predate the
receiver the data lane now has. Two single-corner probes of candidate `base` on the current
tree used the non-mismatch device sections, with one `ngspice -b` invocation per corner
through `cand_screen.py`. [Probe data](local-probes/20261226T0151Z/)

All values are in ps. The zero-margin column gives the largest absolute skew allowed
by the historical MOS-only record's one-sided sigma bound. The conditional DR-0037 margin
subtracts the current absolute nominal skew from that headroom. Both calculations use the
record's full-precision sample sigma and bound factor.

| Corner | Nominal skew, `86a7260` (table above) | Nominal skew, `44d86a3` | Record's MC mean | RX pad fall − rise | Zero-margin absolute skew | Conditional margin (record margin) |
|---|---:|---:|---:|---:|---:|---:|
| `ss/1.08V/125C` | +4.12 | **+3.89** | +3.89 | +8.27 (unchanged) | 1.67 | −2.22 (record: −2.22) |
| `ss/1.08V/27C` | +4.80 | **+4.57** | +4.85 | +9.42 (unchanged) | 3.18 | −1.39 (record: −1.67) |

With the added pair, nominal skew shifts by −0.23 ps at both corners and the RX-pad
fall-minus-rise agrees with the earlier probes at the displayed precision. At 125 °C the
earlier +4.12 ps nominal skew already differed from the +3.8869 ps mismatch mean by about
0.23 ps. The conditional margins would fall short at both corners if the new mismatch
means equaled the new nominal skews and the historical sigma bounds still applied. Both
the mismatch means and sigmas for the current receiver are pending the screen's `m0`
Monte Carlo runs.

**Fleet, 2026-12-26, 00:59 to 01:51 UTC.** `request_t16_screen.json` (1200 units, 12 shards,
`--submit-only --wait-for-capacity 600`, `--check` and `--dry-run` clean first) was submitted
four times from `loom-crew-1` and launched nothing: every attempt exhausted its 600 s after
5 to 6 launch tries with `shared vCPU budget exceeded` against `BATCH_MAX_VCPU = 224`. Only
the first and the fourth attempt printed a job id, `klt-sim-43f9346639a9` and
`klt-sim-6c9cfc7727b4`; the second and third printed none. Nothing was simulated, no shard
ran and no grid ran locally.

The refusals reported 64 + 544, 16 + 224, 48 + 256 and 96 + 128 vCPU (running + "in flight"),
each with 64 vCPU of the in-flight figure "under 2 durable request(s) of finished job(s)"
(2am#10251). This left between −384 and 0 vCPU available against 32 needed per launch.
`--list-jobs` read 1 to 6 instances running and 6 to 14 launch reservations holding 192 to
448 vCPU throughout, the oldest 23 h. The instance count stayed below its cap of 50, and
other jobs were admitted in the same windows.

Undecided evaluation holds may have contributed to the exhausted budget. The combined
"in flight" figures leave their share unresolved, and the admission investigation remained
open at the end of the window. [2AMLogic/2am#10334](https://github.com/2AMLogic/2am/issues/10334)

The reporting issue closed at 01:37:36 UTC after the reporting fix merged. The fix reports
undecided holds separately and preserves the admission rules.
[2AMLogic/2am#10327](https://github.com/2AMLogic/2am/issues/10327)
[2AMLogic/2am#10342](https://github.com/2AMLogic/2am/pull/10342)

`request_t16_mmattrib.json`, `request_t16_stages.json` and `request_t16_nomscreen.json`
were not submitted.

**Fleet, 2026-12-29, 09:09 UTC, `loom-crew-11`.** The same screen (`--check` and
`--dry-run --hosts 12` clean at `c91845f`; request sha256 `175977c5`, deck `0705fe39`,
`design/aib_rx_data.spice` `b73d51e4`, the DR-0042 receiver) reached the fleet's admission
for the first time: on the `batch-runner-submit` profile all 12 shards uploaded. Under
`--wait-for-capacity 600` the first pass launched nothing; in the capacity-retry passes
**three shards of 12 were admitted and collected** by 11:00 UTC, each 100 of 100 draws
valid and 0 errored, runner klt 0.10.0 on the pinned PDK 0.3.0, Spot `c6i.4xlarge` /
`c7i.4xlarge`, 94 to 155 s:

| shard | job id | corner | draws |
|---|---|---|---|
| 3 | `klt-sim-8d80449e7b4d` | `ss/1.080V/125C` | 100 to 199 |
| 9 | `klt-sim-ca1b51096416` | `sf/1.080V/27C` | 100 to 199 |
| 11 | `klt-sim-9668a855bde1` | `sf/1.080V/125C` | 100 to 199 |

Every other launch attempt was refused, `batch_no_capacity` (`limit shared_vcpu_budget`) or
`batch_concurrency_cap` (`limit instance_cap`), and each refused shard exhausted its 600 s
budget and stayed `submitted` in the shard map. No grid ran locally.
[Fleet provenance, the 12 job ids and the collect command](fleet/20261229T090933Z/provenance.json);
each shard's report, status and summary under `fleet/20261229T090933Z/shard-*/`.

**What the three shards measure** (`screen_summary.py` on each shard's report; 100 draws
each, so the bound factor is 1.134 against 1.038 at 1,000 and every sigma below is a coarse
reading; full-precision figures are in each shard's `summary.json`):

| `ss/1.080V/125C` | n | mean | sigma | min | max | point margin | bound margin |
|---|---:|---:|---:|---:|---:|---:|---:|
| `m0` as designed | 100 | +3.08 | 3.80 | -8.69 | +13.32 | +0.30 | **-3.25** |
| `m1` TX predriver mismatch off | 100 | +3.59 | 3.63 | -5.69 | +13.43 | +0.99 | -2.40 |
| `m2` TX output pair mismatch off | 100 | +4.30 | 2.16 | -1.49 | +9.28 | +10.58 | +8.56 |
| `m3` receivers' mismatch off | 100 | +3.31 | 4.46 | -7.13 | +12.70 | -4.50 | -8.67 |
| `m4` ESD cells' mismatch off | 100 | +3.52 | 3.52 | -8.59 | +12.74 | +1.88 | -1.41 |
| `m5` all TX mismatch off | 100 | +3.89 | 0.00 | +3.88 | +3.90 | +26.08 | +26.07 |
| `c1` `nand_p1.5x` | 100 | +0.11 | 4.00 | -11.14 | +9.07 | +1.91 | -1.82 |
| `c2` `nand_p2x` | 100 | -2.48 | 4.29 | -10.70 | +10.54 | -2.52 | -6.53 |

| `sf/1.080V/27C` | n | mean | sigma | min | max | point margin | bound margin |
|---|---:|---:|---:|---:|---:|---:|---:|
| `m0` as designed | 100 | -0.04 | 2.82 | -5.63 | +7.80 | +10.22 | +7.58 |
| `m1` TX predriver mismatch off | 100 | +0.02 | 3.11 | -6.86 | +6.84 | +8.21 | +5.30 |
| `m2` TX output pair mismatch off | 100 | -0.37 | 1.85 | -4.16 | +7.40 | +16.67 | +14.94 |
| `m3` receivers' mismatch off | 100 | -0.15 | 3.47 | -6.80 | +9.72 | +5.56 | +2.31 |
| `m4` ESD cells' mismatch off | 100 | -0.32 | 3.67 | -7.41 | +8.69 | +3.96 | +0.53 |
| `m5` all TX mismatch off | 100 | -0.35 | 0.00 | -0.36 | -0.34 | +29.62 | +29.61 |
| `c1` `nand_p1.5x` | 100 | -3.10 | 3.86 | -12.31 | +8.34 | -0.11 | **-3.72** |
| `c2` `nand_p2x` | 100 | -5.48 | 3.83 | -15.58 | +3.55 | -2.31 | -5.89 |

| `sf/1.080V/125C` | n | mean | sigma | min | max | point margin | bound margin |
|---|---:|---:|---:|---:|---:|---:|---:|
| `m0` as designed | 100 | -0.47 | 3.74 | -12.02 | +9.40 | +3.32 | -0.18 |
| `m1` TX predriver mismatch off | 100 | -0.37 | 3.15 | -11.95 | +7.41 | +7.57 | +4.62 |
| `m2` TX output pair mismatch off | 100 | -0.21 | 1.85 | -7.32 | +3.72 | +16.87 | +15.15 |
| `m3` receivers' mismatch off | 100 | -0.90 | 3.59 | -10.15 | +6.70 | +3.97 | +0.61 |
| `m4` ESD cells' mismatch off | 100 | -0.02 | 3.70 | -10.69 | +7.98 | +4.08 | +0.62 |
| `m5` all TX mismatch off | 100 | -0.31 | 0.00 | -0.32 | -0.30 | +29.66 | +29.66 |
| `c1` `nand_p1.5x` | 100 | -4.48 | 3.33 | -13.04 | +3.62 | +2.18 | -0.94 |
| `c2` `nand_p2x` | 100 | -5.67 | 3.41 | -13.10 | +1.88 | +0.46 | -2.73 |

(`` `m0` `` at `sf/1.080V/125C` reads -0.18 ps at the 100-draw bound and +2.4 ps at the
1,000-draw one, so the point estimate passes and the record's verdict for this corner is
not in question here.)

1. **The TX carries the whole sigma, and the output pair most of it, on both sides of
   the window.** With every TX mismatch off (`m5`) the 100 draws span 0.02 ps at all three
   corners: receivers, ESD cells and pad contribute nothing measurable to the spread.
   Switching the output pair off (`m2`) removes 68 % of s²(m0) at `ss/125C` (sigma 3.80 to
   2.16), 57 % at `sf/27C` (2.82 to 1.85) and 76 % at `sf/125C` (3.74 to 1.85); switching
   the predriver off (`m1`) removes 9 %, -22 % (noise) and 29 %. The predriver fight sets
   the nominal skew (above) but not most of the mismatch: **the sigma is chiefly the output
   pair's** (`XMp`, `XMn`, `XRsp`, `XRsn`), which is option 2 below, not option 1. `m1` and
   `m2` do not add to 100 % because the two groups interact (the predriver drives the
   output pair's gates), and the `m3`/`m4` readings above `m0` are the noise of 100 paired
   draws.
2. **The predriver-resize candidates do not close a corner and break a passing one.** At
   `ss/125C` `c1` re-centres the mean by -3.0 ps with 5 % more sigma; its bound margin
   improves from -3.25 to -1.82 ps and still misses. At `sf/27C`, where `m0` passes by
   7.58 ps, `c1` reads sigma 3.86 (37 % higher), mean -3.10, and **misses the bound by
   -3.72 ps**; `c2` misses by -5.89. At `sf/125C` `c1` lowers the sigma by 11 % but shifts
   the mean -4.0 ps and reads -0.94 against `m0`'s -0.18; `c2` reads -2.73. The README's
   candidate table expected `c1` to push `sf/1.08V/-40C` 0.3 ps outside on nominal skew
   alone; the measurements say the mean shift is 3 to 4 ps at every corner and the sigma
   does not fall enough to pay for it. On this reading `nand_p1.5x` and `nand_p2x` are not
   viable candidates: none of the three measured bound margins improves past zero.
3. **`m0` still misses the bound at `ss/1.080V/125C`**, by -3.25 ps at 100 draws (point
   estimate +0.30 passes). At 1,000 draws the same mean and sigma would read about -0.7 ps,
   in line with the record's -2.22 at its +3.89 mean. Both `sf` corners pass as the record
   says. T-16 stays unmet; nothing in these shards changes the row.

The other nine shards (the other halves of these three corners, `ss/1.08V/27C` and both
`ff` corners) were not admitted by 11:00 UTC and are unread: the attribution at `ss/27C`
and on the FF corners, and the candidates' FF sigma, remain to be measured. The
detached client kept retrying its remaining capacity-retry passes after this was written;
the shard map keeps every unlaunched shard `submitted` for `--resume`.

`--list-jobs` read 21 to 31 instances running (cap 64) and 336 to 496 vCPU in use of
`BATCH_MAX_VCPU = 1024`, with 36 to 87 launch reservations holding 1152 to 2784 vCPU
between 09:05 and 09:30 UTC, the oldest 8 h; 23 to 74 of them were waiting launches.
Other `klt-sim` jobs were admitted in the same window (a report-only `reconcile
--current` at 09:38 UTC listed `sim`-profile instances 14 to 75 s old). That pass did not
reach its stranded-hold section within 300 s, so the share of holds that outlived their
job is not read here; the open work on them is
[2AMLogic/2am#10366](https://github.com/2AMLogic/2am/issues/10366).

The replay is the blocking form above, detached, not `--submit-only`: a submit-only client
is refused before any S3 write with `submit_only_concurrency_cap`, because the request
splits into 12 shards under `batch.max_concurrent_jobs = 6` and could never start the
queued six. `screen_summary.py` recomputes the screen's tables from a collected report
(per corner and variant: valid draws, mean, sigma, worst draw, both DR-0037 margins;
each m1 to m5 share of s²(m0); c1 and c2 mean shift and sigma ratio against m0), so a
collected shard or run is one command:

    python3 -I sim/mc/t16-diag/screen_summary.py <work>/report.json --json <work>/summary.json

**Fleet, 2026-12-29, 16:58 UTC, `loom-crew-11`: the screen is complete.** All 1,200 draws
ran in six one-corner jobs (`--max-units-per-job 200 --timeout-s 17`), 1,200 of 1,200 units
passed and 0 errored, runner klt 0.10.9, launched by 17:15 and collected by 17:18 UTC.
`design/aib_rx_data.spice` is `b73d51e4` (the DR-0042 receiver).
[Job ids, hashes and command](fleet/20261229T165839Z/provenance.json);
[report](fleet/20261229T165839Z/report.json.gz), [summary](fleet/20261229T165839Z/summary.json).
The 700 units already collected by the two earlier partial runs
([09:09](fleet/20261229T090933Z/provenance.json), runner klt 0.10.0;
[13:29](fleet/20261229T132900Z/provenance.json), 0.10.9) read identically in this one
(largest difference in any `skew_*` value: 0).

Margins in ps against +-30 ps at 7 sigma. "200" is at the sigma's 95 % upper bound for the
200 draws taken; "at 1,000" is the same mean and sigma with the 1,000-draw factor (1.038),
a projection and not a measurement. `c1` and `c2` are at the 200-draw bound. The shares are
of s²(m0) removed by switching that group's mismatch off.

| Corner | `m0` mean | `m0` sigma | `m0` margin, 200 | `m0` at 1,000 | `c1` margin | `c2` margin | predriver share | output pair share | `m2` margin |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `ss/1.080V/27C` | +4.35 | 3.89 | **-4.02** | **-2.59** | +0.50 | +0.35 | +44% | +64% | +7.54 |
| `ss/1.080V/125C` | +3.75 | 3.78 | **-2.61** | **-1.22** | **-1.52** | **-4.56** | +14% | +65% | +8.86 |
| `ff/1.080V/27C` | -2.70 | 3.15 | +3.22 | +4.38 | +0.14 | **-1.38** | +33% | +77% | +15.91 |
| `ff/1.080V/125C` | -2.35 | 3.08 | +4.15 | +5.28 | **-2.39** | **-2.36** | -7% | +77% | +16.61 |
| `sf/1.080V/27C` | -0.09 | 3.22 | +5.34 | +6.52 | **-2.35** | **-3.98** | +10% | +65% | +14.90 |
| `sf/1.080V/125C` | -0.12 | 3.64 | +2.09 | +3.43 | **-1.77** | **-1.57** | +22% | +76% | +16.30 |

- **`m0` misses at `ss/1.080V/27C` and `ss/1.080V/125C` and passes the other four.** The
  same two corners as the graded records, now read on the current netlist.
- **The output pair carries about two thirds to three quarters of the variance at all six
  corners.** With all TX mismatch off (`m5`) sigma is 0.01 ps or less.
- **Neither candidate is a fix.** At the 200-draw bound `c1` misses four corners and `c2`
  five. Projected to 1,000 draws `c1` still misses four (`ss/125C` by 0.03 ps, `ff/125C`
  by 1.11, `sf/27C` by 0.95, `sf/125C` by 0.44).
- **`m2` (output pair mismatch removed) passes all six.** It is a bound on what that lever
  could give, not a buildable circuit. At the measured means, the 1,000-draw gate would
  need `m0`'s sigma to fall from 3.89 to 3.53 ps at `ss/27C` and from 3.78 to 3.61 ps at
  `ss/125C` (9 % and 5 %). No resized output pair has been simulated, so its mean, its
  edge rates and its T-08 reading are unknown. A sample sigma from 200 draws is itself
  uncertain by about 5 %.

The sections above this one that call corners unread were written before this run.

## Options this leaves for the ruling

The acceptance criterion is "T-16 met at all 45 corners, or the miss recorded with a
ruling", and the ruling is the operator's. The diagnosis narrows it to:

1. **Shorten the predriver fight** (`nand_p1.5x`, `nand_p2x`). Measured on all six screen
   corners (table above): neither has a nonnegative margin at every corner. It re-centres
   the mean by about 3 to 6 ps, which helps SS and spends FF and SF margin.
2. **Study the output pair** (`XMp`, `XMn`, `XRsp`, `XRsn`), the lever #130 used for T-08:
   it holds most of the mismatch variance at all six corners. A study, not a sizing guess.
   It is a `design/` change that moves T-08 and the edge-rate rows and binds layout, LVS,
   extraction and signoff, so it is its own issue with its own 45 x 1,000 record.
3. **Record the miss** as it stands, with this diagnosis as its cause: two SS corners at
   1.08 V miss the DR-0037 bound by 2.2 and 1.7 ps (2.6 and 1.5 with resistor mismatch), no
   draw outside +-30 ps in 45,000, and the margins named above.

## Not shown

- Any sigma outside the six screen corners (ss, ff, sf at 1.08 V, 27 and 125 C) or beyond
  200 draws. The screen has no negative control and is not a graded record.
- 37 of the 45 corners of the nominal stage table (the `stages` request carries the grid).
- Process Monte Carlo, array coverage, diode mismatch and the 7 sigma tail, as DR-0037 and
  DR-0038 list them; post-layout anythings: pre-layout, on the nominal channel, as the
  records the diagnosis reads.
- The L2 wire-bond loopback, which does not observe RX-input skew (no TC value).
