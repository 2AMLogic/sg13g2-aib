# T-14 diagnosis: the two output edges of the TX cell do not track over corners (issue #706)

The archived screen used the pre-resize TX. Its graded T-14 baseline had a pooled 95 %
lower bound of 5.30σ against 7σ. The selected geometry (`c2` in this screen) is now
the production predriver. The live diagnostic decks take their baseline and width
scales from the resized design. Use revision `a9259c5d` to rerun the original screen.
[Adopted-geometry grades](../t14-resize/README.md)

## Attribution

1. **T-14 measures when the clock pads cross relative to the data pad.** For this edge,
   the signed skew is the time when `V(clk) − V(clkb)` crosses zero rising, minus the time
   when the data pad rises through half its supply, minus the 500 ps launch offset.
   [DR-0019](../../../spec/decisions/0019-skew-definition-for-14-sigma-peak-to-peak.md)
2. **The falling `clkb` and rising `clk` edges respond differently to process.** The falling pad waits
   for GP to rise, which releases the output PMOS `XMp` through the NAND PMOS `XMnd1p`. The output NMOS
   is already on by then (GN, through the NOR PMOS pair `XMnr1p` / `XMnr2p`), so the two fight.
   From `sf` to `fs` at 1.08 V, -40 C the falling pad moves by 12 ps while the rising pad moves
   by 11 ps the other way.
3. **The miss is mostly deterministic.** Of the pooled variance of `m0`, the corner means carry
   3.03^2 = 9.2 ps^2 and mismatch within a corner 1.61^2 = 2.6 ps^2.
4. **Mismatch splits between the predriver and the output pair.** Switching off either lowers
   the within-corner sigma from 1.61 to about 1.1 ps (`m1`, `m2`). The ESD cells carry none
   that 20 draws can see (`m3`). Removing all of it would still not pass the gate.

## Stage timings

Nominal devices (no Monte Carlo), from `tb_t14_knobs.cir`, variant `v0`.

half-rail crossing after the lane's stimulus midpoint, ps (base variant, nominal devices)

| corner | lane | GP | GN | output PMOS drain | output NMOS drain | pad |
|---|---|---:|---:|---:|---:|---:|
| `tt/1.08V/-40C` | data, rising pad | 80.83 | 90.13 | 130.77 | 132.79 | 132.45 |
| `tt/1.08V/-40C` | clk, rising pad | 80.83 | 90.13 | 130.77 | 132.79 | 132.45 |
| `tt/1.08V/-40C` | clkb, falling pad | 146.71 | 74.55 | 129.94 | 126.34 | 128.84 |
| `sf/1.08V/-40C` | data, rising pad | 88.82 | 98.56 | 136.23 | 138.29 | 137.94 |
| `sf/1.08V/-40C` | clk, rising pad | 88.82 | 98.56 | 136.23 | 138.29 | 137.94 |
| `sf/1.08V/-40C` | clkb, falling pad | 124.89 | 67.39 | 123.77 | 120.18 | 122.69 |
| `fs/1.08V/-40C` | data, rising pad | 73.55 | 82.61 | 125.42 | 127.41 | 127.09 |
| `fs/1.08V/-40C` | clk, rising pad | 73.55 | 82.61 | 125.42 | 127.41 | 127.09 |
| `fs/1.08V/-40C` | clkb, falling pad | 163.65 | 82.09 | 135.81 | 132.27 | 134.73 |
| `tt/1.20V/27C` | data, rising pad | 67.68 | 76.94 | 102.13 | 104.18 | 103.83 |
| `tt/1.20V/27C` | clk, rising pad | 67.68 | 76.94 | 102.13 | 104.18 | 103.83 |
| `tt/1.20V/27C` | clkb, falling pad | 127.36 | 61.64 | 109.03 | 103.99 | 107.24 |
| `sf/1.08V/27C` | data, rising pad | 88.02 | 97.41 | 131.73 | 133.81 | 133.46 |
| `sf/1.08V/27C` | clk, rising pad | 88.02 | 97.41 | 131.73 | 133.81 | 133.46 |
| `sf/1.08V/27C` | clkb, falling pad | 127.95 | 66.44 | 124.35 | 120.23 | 123.03 |
| `fs/1.08V/27C` | data, rising pad | 72.37 | 81.23 | 122.35 | 124.38 | 124.05 |
| `fs/1.08V/27C` | clk, rising pad | 72.37 | 81.23 | 122.35 | 124.38 | 124.05 |
| `fs/1.08V/27C` | clkb, falling pad | 167.22 | 82.35 | 136.72 | 132.63 | 135.38 |

Pad timing differences in ps

| corner | measured T-14 skew | (clkb fall − clk rise)/2 | clk rise − data rise − 500 ps |
|---|---:|---:|---:|
| `tt/1.08V/-40C` | -1.92 | -1.81 | +0.00 |
| `sf/1.08V/-40C` | -8.35 | -7.63 | +0.00 |
| `fs/1.08V/-40C` | +3.96 | +3.82 | +0.00 |
| `tt/1.20V/27C` | +1.68 | +1.70 | +0.00 |
| `sf/1.08V/27C` | -5.57 | -5.22 | +0.00 |
| `fs/1.08V/27C` | +5.75 | +5.66 | +0.00 |

With nominal devices, data and `clk` have the same rising delay after their respective
launches. Half the separation between the clock legs’ half-rail crossings tracks the
nominal corner trend. This approximation places the differential crossing halfway between
the two times. Its actual position depends on both edge shapes. At `sf/1.08V/-40C`, the
half-separation is −7.63 ps and the measured skew is −8.35 ps.

Under mismatch, the data lane’s devices vary independently of the two clock legs. A change
in data delay shifts T-14 even at fixed clock crossings. On draw `ss/1.08V/-40C/mc4`,
half the clock-leg separation (`edge.t13_m0 / 2`, converted to ps) is −3.24 ps while the
measured T-14 skew (`skew_m0`) is +3.82 ps.

## One-group resize responses

Each group's widths scaled by 0.67 (`..67`) or 1.5 (`..150`), nominal devices, 45 corners.
Groups: `nandp` `XMnd1p/2p`, `nandn` `XMnd1n/2n`, `norp` `XMnr1p/2p`, `norn` `XMnr1n/2n`,
`outp` `XMp`, `outn` `XMn`, `rsp` `XRsp`, `rsn` `XRsn`.

nominal, 45 corners. Response = skew(variant) - skew(v0), ps

| variant | mean skew | sd over corners | min | max | mean response | sd of response |
|---|---:|---:|---:|---:|---:|---:|
| `v0` | +0.53 | 2.99 | -8.35 | +5.75 | +0.00 | 0.00 |
| `nandp67` | +5.84 | 2.36 | -0.07 | +10.71 | +5.30 | 1.43 |
| `nandp150` | -4.67 | 3.41 | -13.37 | +1.07 | -5.20 | 0.96 |
| `nandn67` | -14.23 | 6.07 | -30.83 | -5.13 | -14.76 | 4.44 |
| `nandn150` | +8.80 | 3.26 | +4.29 | +15.69 | +8.27 | 2.80 |
| `norp67` | +7.16 | 3.51 | -0.09 | +14.45 | +6.63 | 1.74 |
| `norp150` | -4.18 | 2.83 | -13.02 | +0.10 | -4.71 | 0.99 |
| `norn67` | -2.15 | 2.99 | -9.78 | +3.79 | -2.68 | 0.80 |
| `norn150` | +1.94 | 3.04 | -6.97 | +7.16 | +1.41 | 0.32 |
| `outp67` | +2.01 | 3.55 | -3.25 | +9.41 | +1.48 | 2.68 |
| `outp150` | +0.77 | 4.04 | -12.11 | +6.46 | +0.24 | 2.59 |
| `outn67` | +1.31 | 2.84 | -7.78 | +5.69 | +0.78 | 1.34 |
| `outn150` | +0.86 | 3.84 | -6.22 | +9.12 | +0.33 | 2.25 |
| `rsp67` | +0.04 | 3.01 | -8.82 | +5.37 | -0.49 | 0.06 |
| `rsp150` | +0.86 | 2.98 | -8.03 | +6.01 | +0.33 | 0.04 |
| `rsn67` | +0.86 | 2.98 | -8.03 | +6.05 | +0.33 | 0.03 |
| `rsn150` | +0.30 | 2.99 | -8.58 | +5.54 | -0.23 | 0.02 |

The candidates below were picked from an additive model of these responses
(`summarize.py knobs` prints the search).

## Mismatch screen: attribution and candidates

`tb_t14_mc.cir`, 45 corners x 20 draws, seed 4491, MOS mismatch. `m0` design; mismatch off in
`m1` the predriver, `m2` the output pair, `m3` the ESD cells. Candidates:

| variant | `nandp` | `norp` | `norn` | `outn` | `outp` |
|---|---:|---:|---:|---:|---:|
| `c1` | 0.67 | 1.5 | | | |
| `c2` (proposed in #708) | 0.67 | 1.5 | 0.8 | | |
| `c3` | 0.67 | 1.5 | 0.67 | 0.67 | |
| `c4` | 0.67 | 1.5 | 0.8 | 0.67 | 0.8 |

pooled over the grid (normal model, screen only)

| variant | n | mean | sd of corner means | rms within-corner sigma | pooled sigma | sigma-to-spec | worst draw |
|---|---:|---:|---:|---:|---:|---:|---:|
| `m0` | 900 | +0.49 | 3.03 | 1.61 | 3.41 | 5.72 | -13.91 |
| `m1` | 900 | +0.49 | 3.01 | 1.10 | 3.20 | 6.10 | -11.47 |
| `m2` | 900 | +0.54 | 3.06 | 1.12 | 3.25 | 5.99 | -11.41 |
| `m3` | 900 | +0.58 | 2.97 | 1.61 | 3.36 | 5.77 | -12.43 |
| `c1` | 900 | +1.62 | 1.79 | 1.60 | 2.37 | 7.74 | +10.07 |
| `c2` | 900 | +0.01 | 1.55 | 1.67 | 2.25 | 8.88 | -9.57 |
| `c3` | 900 | +4.52 | 1.61 | 1.70 | 2.31 | 6.69 | +12.59 |
| `c4` | 900 | +2.58 | 1.52 | 1.43 | 2.06 | 8.46 | +8.59 |

| corner | `m0` mean / sigma | `m1` mean / sigma | `m2` mean / sigma | `m3` mean / sigma | `c1` mean / sigma | `c2` mean / sigma | `c3` mean / sigma | `c4` mean / sigma |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `tt/1.08V/-40C` | -2.51 / 1.80 | -2.00 / 1.40 | -1.87 / 1.41 | -1.66 / 2.37 | -0.10 / 1.80 | -0.85 / 1.89 | +2.08 / 2.11 | +0.84 / 1.96 |
| `sf/1.08V/-40C` | -7.69 / 2.64 | -8.18 / 1.63 | -8.98 / 1.34 | -8.53 / 2.23 | -3.98 / 2.22 | -4.91 / 2.29 | +0.38 / 1.89 | -1.89 / 1.69 |
| `fs/1.08V/-40C` | +4.30 / 1.43 | +3.62 / 1.47 | +3.45 / 1.11 | +4.02 / 1.90 | +3.12 / 1.75 | +2.23 / 1.90 | +4.15 / 1.99 | +3.05 / 1.48 |

`m0` reproduces the graded record (5.72 here, 5.57 there, a different seed). `klt yield`
(0.10.0) on this report against the T-14 limits gives these sigma-to-spec values with 95 %
intervals: `m0` 5.72 (5.44 to 5.99), `c1` 7.74 (7.38 to 8.11), **`c2` 8.88 (8.47 to 9.30)**,
`c4` 8.46 (8.07 to 8.86). This is a screen: no negative control, one seed, and candidates
picked on this same bench. The per-corner variant-to-variant sigmas differ by sampling noise
of about 16 % at 20 draws.

## Side effects on the rows that share the cell

**T-13** (`summarize.py t13` on the same report; `clk` rising against `clkb` falling, not
`tb_t13.cir`): sigma-to-spec `m0` 6.30, `c1` 7.32, `c2` 9.11, `c3` 4.49, `c4` 7.87.

**T-16** (`tb_t14_t16screen.cir`, the `tb_t16.cir` lanes, 15 corners at 1.08 V x 100 draws,
seed 4491, `summarize.py t16`): per-corner 7-sigma windows at the one-sided 95 % bound on
sigma miss at 4 corners for `m0`, 3 for `c1` and 3 for `c2`. The smallest margins are -1.80,
-3.35 and -2.48 ps. So `c2` neither closes T-16 (#609) nor clearly worsens it.

No other row was screened.

## Replay

Each summary checks the report against its screen’s request before computing statistics.
Every requested corner and draw must have one reading for each declared measurement.

```bash
python3 -I sim/mc/t14-diag/gen_t14_diag.py --check
cd sim/mc/t14-diag && source ../../harness/env.sh
uvx --from "klayout-tools==0.10.0" klt sim request_t14_knobs.json --backend batch --wait-for-capacity 600 -o <work>/knobs
uvx --from "klayout-tools==0.10.0" klt sim --batch-set request_t14_mc.json request_t14_t16screen.json --wait-for-capacity 600 -o <work>/set
python3 -I summarize.py knobs  results/20261231T1334Z/knobs.report.json.gz
python3 -I summarize.py stages results/20261231T1334Z/knobs.report.json.gz
python3 -I summarize.py mc     results/20261231T1334Z/mc.report.json.gz
python3 -I summarize.py t13    results/20261231T1334Z/mc.report.json.gz
python3 -I summarize.py t16   results/20261231T1334Z/t16screen.report.json.gz
gunzip -c results/20261231T1334Z/mc.report.json.gz > <work>/mc.json
uvx --from "klayout-tools[yield]==0.10.0" klt yield <work>/mc.json --limits yield_limits.json --measurement skew_c2 --format json
```

`klt-sim` jobs: knobs `klt-sim-adc3612e98d4`; mismatch `klt-sim-1e5b30ba5601`,
`klt-sim-9f9470738768`, `klt-sim-1b0dd4192323`; T-16 `klt-sim-93463499feb6`,
`klt-sim-fe8f4a127bb6`, `klt-sim-ed299d5aae24`. Each report records its netlist sha256
(`environment.netlist_sha256`), equal to the deck at `a9259c5d`. No unit errored.
