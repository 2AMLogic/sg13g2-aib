# sim/esd-transient

The T-25 `SIM` leg (issue #196; operator rulings q210 and q314, DR-0031 and DR-0034): one 0.5 A
CDM-class triangular current pulse forced into `PAD` of the committed `aib_pad_esd` netlist
(`XDp1` and `XDp2` = `diodevdd_2kv`), both polarities, VDDIO powered (1.20 V) and unpowered
(0 V, the discharge case), at the single nominal corner (`mos_tt`, 1.20 V, 27 °C; T-25's grid
column is `n/a`). **Simulated**; `MEAS` is not planned and no CDM level is claimed from a
transient.

**With the conducting secondary clamp the implemented data RX pad passes the 3.5 V isolation
screen.** In `records/20261205T073253Z/` the positive pulse takes PADI to **2.338 V powered
and 1.138 V unpowered**; `XDp2` carries 23.40 mA at each crest. The same bench on the antenna
diode measured 6.346 V and 5.146 V (`records/20261203T175539Z/`, the DR-0031 failure that
produced ruling q314). The DUT matches the `aib_io_rx` assembly in
`layout/pex/benches/aib_io_rx.dut.spice`. The pad-side bounds check model behavior. Device
survival and the 70 V CDM rating remain unverified, and passing the screen shows the
secondary stage absorbs the isolation, not that the receiver gate is safe.

## Run and record history

`run_esd_transient.sh` runs `request.json` locally at TT, 27 °C. Each supply state
has a 55 ns transient, with the positive pulse at 1 ns and the negative pulse at 51 ns.
Each pulse rises for 200 ps, holds for 1 ps and falls for 400 ps. Its full width at
half maximum is 301 ps (100 + 1 + 200 ps). This also corrects the approximately
400 ps description in the two historical records. The waveform and DR-0031 §5 bounds
are the same across all five records; DR-0034 §3 restates them unchanged.

| Record | Simulated pad | Secondary clamp `XDp2` | Positive peak PADI, powered / unpowered | T-25 |
|---|---|---|---|---|
| `20261119T085126Z` | ESD subcircuit alone | 2 µm `dpantenna` | 6.359 / 5.161 V | fail |
| `20261123T211728Z` | Composite ESD + tristated TX + RX | 2 µm `dpantenna` | 5.131 / 3.910 V | fail |
| `20261203T172624Z` | Data RX pad, original absolute-voltage screen | 2 µm `dpantenna` | 6.346 / 5.146 V | fail |
| `20261203T175539Z` | Same RX pad, signed pulse extrema and recovery samples | 2 µm `dpantenna` | 6.346 / 5.146 V | fail |
| `20261205T073253Z` | Same RX pad, DR-0034 cell | `diodevdd_2kv` | **2.338 / 1.138 V** | **pass** |
| `20261224T114521Z` | Same RX pad, DR-0034 cell with the DR-0042 receiver pair (#591) | `diodevdd_2kv` | **2.338 / 1.138 V** | **pass** |

**DR-0042 re-run (`records/20261224T114521Z/`, issue #591).** The same bench on the cell with
the balanced PMOS pair in `aib_rx_data` (`XMpp`, `XMpn`; `design/aib_rx_data.spice` at
`b73d51e4…` in the report's netlist closure), run locally, klt 0.10.0, klt exit 0: 16 / 16 graded
measurements pass and every reading is within 0.5 % of `20261205T073253Z`. Peak PADI is 2.338 V
powered and 1.138 V unpowered on the positive pulse, as before; the negative pulse takes PAD and
PADI to 1.769 V powered (1.769 V before) and the recovery ratios read 0.1785 / 0.3060 / 0.1820 /
0.1390 against 0.40. The pair adds a gate to PADI and changes no clamp path. The manifest cites
this record.

The RX gate loads PADI on the stressed copy. A separate copy holds PADI at 0 V
to measure the protected-branch current for the original conservative screen.
Three independent DC sweeps reproduce the 0.5 A model crossings at PAD voltages
of 6.39 V and 5.19 V for the powered and unpowered diode, and −1.73 V for the
grounded-gate NMOS drain-body junction. Since DR-0034 both pad diodes are that one
card at that one size, so the two diode sweeps cover `XDp2` as well.

## Data RX results at the nominal corner (DR-0034 cell, `records/20261205T073253Z/`)

| Measurement | Powered | Unpowered | Bound | Verdict |
|---|---:|---:|---:|---|
| PAD maximum, positive pulse | +6.191 V | +4.992 V | magnitude ≤ 7.0 V | pass |
| PAD minimum, negative pulse | −1.721 V | −1.722 V | magnitude ≤ 3.0 V | pass |
| PADI maximum, positive pulse | **+2.338 V** | **+1.138 V** | magnitude ≤ 3.5 V | **pass** |
| PADI minimum, negative pulse | −1.009 V | −1.009 V | magnitude ≤ 3.5 V | pass |
| Peak current in 0 V PADI meter, positive | 36.885 mA | 29.978 mA | ≤ 50 mA | pass |
| Peak current in 0 V PADI meter, negative | 10.417 mA | 10.414 mA | ≤ 50 mA | pass |
| PAD recovery ratio, positive | 0.3059 | 0.1390 | ≤ 0.40 | pass |
| PAD recovery ratio, negative | 0.1776 | 0.1814 | ≤ 0.40 | pass |

The voltage rows show signed extrema during the applied current pulses
(1–1.601 ns and 51–51.601 ns). The absolute-voltage screen also includes the
starting voltage: on the powered pad, PAD and PADI still sit at +1.769 V at 51 ns
(1.769 V is the graded `t25_vpad_neg_pk_v` and `t25_vadi_neg_pk_v` there). Recovery
divides the PAD magnitude 1 ns after the source crest by the magnitude of the signed
PAD extremum for that pulse. The powered positive case gives 1.8939 V / 6.1909 V = 0.3059.
The run completed all four cases with zero simulator diagnostics (klt exit 0; 16 graded
measurements pass, none fails). The binding measurement is the unchanged protected-branch
current, 36.885 mA against 50 mA.

### Current at the pulse crest

All four currents are sampled on the stressed RX pad at 1.200 ns (+0.5 A) or
51.200 ns (−0.5 A). Positive current flows from PAD into each pad-connected
device, from VDDIO into the rail clamp, and from PADI into `XDp2`.
`gen_esd_transient.py` inserts a zero-volt source in series with each monitored
terminal in `pad_sensed.inc`.

| Supply | Pulse | XDp1 (mA) | XMn1 (mA) | XResd (mA) | XDp2 (mA) | XMn2 bulk (mA) | XMclamp (nA) |
|---|---|---:|---:|---:|---:|---:|---:|
| 1.20 V | + | 476.427 | 0.160 | 23.413 | 23.401 | 0.005 | 8.983 |
| 1.20 V | − | −0.084 | −495.562 | −4.355 | −0.011 | 3.940 | 8.983 |
| 0 V | + | 476.435 | 0.151 | 23.414 | 23.403 | 0.000 | 0 |
| 0 V | − | −0.273 | −495.386 | −4.341 | −0.011 | 3.954 | 0 |

The three PAD-terminal currents sum to the applied ±500 mA within rounding (476.43 +
0.16 + 23.41 mA on the positive pulse). XMclamp is downstream on an ideal voltage rail
and is accounted for separately. `XDp2` takes 23.4 mA of the 500 mA: that current no
longer flows in `XDp1`, whose crest current falls from 499.5 mA to 476.4 mA, and the
positive PAD peak falls with it, from 6.384 to 6.191 V powered and from 5.185 to
4.992 V unpowered. The current through `XResd` equals the `XDp2` current to within
12 µA, which is what a conducting secondary clamp looks like.

On the stressed RX copy, the signed current through XResd spans the following
ranges during the same pulses. Positive current flows from PAD into XResd.

| Applied pulse | Powered XResd min to max (mA) | Unpowered XResd min to max (mA) |
|---|---:|---:|
| +0.5 A | −0.000 to +23.413 | −0.000 to +23.415 |
| −0.5 A | −8.662 to +0.450 | −5.595 to +0.464 |

The positive-pulse range is the clamp current. The negative-pulse range is wider than
the antenna diode's (−4.335 to +0.092 mA): `XDp2` is reverse-biased there and does not
conduct (−0.011 mA at the crest), so the extra current is the displacement current of
its larger junction capacitance while PADI swings. At the negative crest, the ideal
ammeter from VSS into the XMn2 bulk reads +3.940 mA powered and +3.954 mA unpowered,
and PSP103 reports junction current `ijs` of +3.954 / +3.954 mA with `ijd` of zero:
the model shows junction conduction, as before.

## Why the positive `V(PADI)` passed nothing before, and passes now

**DR-0031 cell (`records/20261203T175539Z/`).** PADI saw almost the full pad excursion
because nothing held it down: `XResd` (≈ 165 Ω at `w=2u l=1u`) only isolates *current*,
and the load it fed was nearly open. `XDp2` was the 2 µm × 2 µm `dpantenna` antenna diode
(≈ 27 kΩ series resistance from the `diodes.lib` card, DR-0031 review round 1), sized in
DR-0017 for capacitance, and `XMn2`'s drain-body junction is reverse-biased on a positive
pulse. So PADI charged through the resistor to the pad value within the 601 ps pulse:
6.346 V powered and 5.146 V unpowered against 3.5 V. On the negative pulse PADI reached
−1.009 V powered and −1.010 V unpowered.

| Measurement (DR-0031 cell) | Powered | Unpowered | Bound | Verdict |
|---|---:|---:|---:|---|
| PAD maximum, positive pulse | +6.384 V | +5.185 V | magnitude ≤ 7.0 V | pass |
| PAD minimum, negative pulse | −1.722 V | −1.722 V | magnitude ≤ 3.0 V | pass |
| PADI maximum, positive pulse | **+6.346 V** | **+5.146 V** | magnitude ≤ 3.5 V | **fail** |
| PADI minimum, negative pulse | −1.009 V | −1.010 V | magnitude ≤ 3.5 V | pass |
| Peak current in 0 V PADI meter, positive | 36.885 mA | 29.978 mA | ≤ 50 mA | pass |
| Peak current in 0 V PADI meter, negative | 10.414 mA | 10.414 mA | ≤ 50 mA | pass |
| PAD recovery ratio, positive | 0.2975 | 0.1357 | ≤ 0.40 | pass |
| PAD recovery ratio, negative | 0.1722 | 0.1758 | ≤ 0.40 | pass |

| Supply | Pulse | XDp1 (mA) | XMn1 (mA) | XResd (mA) | XMclamp (nA) |
|---|---|---:|---:|---:|---:|
| 1.20 V | + | 499.533 | 0.141 | 0.326 | 8.983 |
| 1.20 V | − | −0.159 | −495.516 | −4.325 | 8.983 |
| 0 V | + | 499.522 | 0.161 | 0.317 | 0 |
| 0 V | − | −0.291 | −495.372 | −4.337 | 0 |

**DR-0034 cell (`records/20261205T073253Z/`).** `XDp2` is now `diodevdd_2kv` at the
shipped `DEV_A=35` (8.27 Ω of series resistance on its card), the same cell and size as
`XDp1`. On the positive pulse it forward-biases and holds PADI at VDDIO plus a diode drop
while about 23 mA of the 500 mA diverts through `XResd` into it. DR-0034 §2 fixed the
expectation before the run: with the junction knee taken once as the diffusion term
alone and once as the recombination term alone, `V(PADI)` was bracketed at 2.34-2.70 V
powered and 1.14-1.50 V unpowered, carrying 22-25 mA. The run measured 2.338 V and
1.138 V at 23.40 mA: at the diffusion edge of the bracket. The cost is capacitance at
the receiver pin (T-24, `sim/dc-static/`) and the channel timing it can move (T-16,
`sim/channel-eye/`); both are re-checked in DR-0034.

## What is not shown

No `MEAS`; no CDM level claimed (a 0.5 A transient is not a CDM classification, and the
"2kv" library naming is not equated with CDM, DR-0008). No `LAYOUT` current-path check.
No ESD rules in the DRC deck (`2AMLogic/klayout-tools#3854`). The gate-grounded snapback
path is neither credited nor verified (PSP103 represents the forward drain-body junction;
whether this build represents avalanche sustain is not traced). Device survival is not
judged: the pad-side peaks are consistency checks against the conduction models, not a
result against SG13G2 absolute-maximum limits, which the PDK documents in `v0.3.0` do not
state. Ideal stiff rails — no bond-wire or package inductance, no floating-rail charge
sharing (no PDK bond-pad model exists, DR-0008). Single nominal corner (T-25's grid column
is `n/a`). The floating-PADI voltage measurement assumes the receiver input is
high-impedance (the `aib_rx_data` gate); a real gate leak or a receiver ESD path of its
own would change it. Passing the 3.5 V screen is not a receiver-safety result: the gate
oxide limit is far tighter (DR-0031, review round 2), and the real sub-nanosecond tester
waveform is not modelled.
