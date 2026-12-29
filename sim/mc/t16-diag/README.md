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

## Options this leaves for the ruling

The acceptance criterion is "T-16 met at all 45 corners, or the miss recorded with a
ruling", and the ruling is the operator's. The diagnosis narrows it to:

1. **Reduce sigma.** The predriver fight on the falling edge is the largest candidate for
   the sigma (its 40 to 54 ps overlap is set by small devices with 2 to 5 mV Vt mismatch
   driving large gates); the attribution request says how large. A predriver that shortens
   the fight *and* keeps the output pair balanced (`nand_p1.5x` is 0.9 ps inside at
   `ss/1.08V/27C` using the nominal skew and historical sigma) closes the row only if
   the FF/SF sigma falls with it. The screen measures that directly. This is a `design/`
   change and binds the layout,
   LVS, extraction and signoff records of the cell, so it is its own issue with its own
   45 x 1,000 record.
2. **Compress the mean's corner spread** in the output pair (`XMp`, `XMn`, `XRsp`, `XRsn`),
   the lever #130 used for T-08: the drain difference is 11 ps at FF and 25 ps at SS, and
   the series-resistor leg is what averages it. A study, not a sizing guess; T-08 and the
   edge-rate rows move with it.
3. **Record the miss** as it stands, with this diagnosis as its cause: two SS corners at
   1.08 V miss the DR-0037 bound by 2.2 and 1.7 ps (2.6 and 1.5 with resistor mismatch), no
   draw outside +-30 ps in 45,000, and the margins named above.

## Not shown

- Any sigma in this directory: every reading here is nominal, one corner per run. The
  attribution and the candidates' Monte Carlo readings are the fleet requests above.
- 37 of the 45 corners of the nominal stage table (the `stages` request carries the grid).
- Process Monte Carlo, array coverage, diode mismatch and the 7 sigma tail, as DR-0037 and
  DR-0038 list them; post-layout anythings: pre-layout, on the nominal channel, as the
  records the diagnosis reads.
- The L2 wire-bond loopback, which does not observe RX-input skew (no TC value).
