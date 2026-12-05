# sim/esd-transient

The T-25 `SIM` leg (issue #196, operator ruling q210, DR-0031): one 0.5 A CDM-class
triangular current pulse forced into `PAD` of the committed `aib_pad_esd` netlist
(`XDp1 = diodevdd_2kv`), both polarities, VDDIO powered (1.20 V) and unpowered (0 V, the
discharge case), at the single nominal corner (`mos_tt`, 1.20 V, 27 °C; T-25's grid column
is `n/a`). **Simulated**; `MEAS` is not planned and no CDM level is claimed from a
transient.

**The implemented data RX pad fails the 3.5 V isolation screen.** The positive pulse
takes PADI to 6.346 V powered and 5.146 V unpowered in `records/20261203T175539Z/`.
The DUT matches the `aib_io_rx` assembly in `layout/pex/benches/aib_io_rx.dut.spice`.
The pad-side bounds check model behavior. Device survival and the 70 V CDM rating
remain unverified.

## Run and record history

`run_esd_transient.sh` runs `request.json` locally at TT, 27 °C. Each supply state
has a 55 ns transient, with the positive pulse at 1 ns and the negative pulse at 51 ns.
Each pulse rises for 200 ps, holds for 1 ps and falls for 400 ps. Its full width at
half maximum is 301 ps (100 + 1 + 200 ps). This also corrects the approximately
400 ps description in the two historical records. The waveform and DR-0031 §5 bounds
are the same across the four records.

| Record | Simulated pad | Positive peak PADI, powered / unpowered |
|---|---|---|
| `20261119T085126Z` | ESD subcircuit alone | 6.359 / 5.161 V |
| `20261123T211728Z` | Composite ESD + tristated TX + RX | 5.131 / 3.910 V |
| `20261203T172624Z` | Data RX pad, original absolute-voltage screen | 6.346 / 5.146 V |
| `20261203T175539Z` | Same RX pad, signed pulse extrema and recovery samples | 6.346 / 5.146 V |

The RX gate loads PADI on the stressed copy. A separate copy holds PADI at 0 V
to measure the protected-branch current for the original conservative screen.
Three independent DC sweeps reproduce the 0.5 A model crossings at PAD voltages
of 6.39 V and 5.19 V for the powered and unpowered diode, and −1.73 V for the
grounded-gate NMOS drain-body junction.

## Data RX results at the nominal corner

| Measurement | Powered | Unpowered | Bound | Verdict |
|---|---:|---:|---:|---|
| PAD maximum, positive pulse | +6.384 V | +5.185 V | magnitude ≤ 7.0 V | pass |
| PAD minimum, negative pulse | −1.722 V | −1.722 V | magnitude ≤ 3.0 V | pass |
| PADI maximum, positive pulse | **+6.346 V** | **+5.146 V** | magnitude ≤ 3.5 V | **fail** |
| PADI minimum, negative pulse | −1.009 V | −1.010 V | magnitude ≤ 3.5 V | pass |
| Peak current in 0 V PADI meter, positive | 36.885 mA | 29.978 mA | ≤ 50 mA | pass |
| Peak current in 0 V PADI meter, negative | 10.414 mA | 10.414 mA | ≤ 50 mA | pass |
| PAD recovery ratio, positive | 0.2975 | 0.1357 | ≤ 0.40 | pass |
| PAD recovery ratio, negative | 0.1722 | 0.1758 | ≤ 0.40 | pass |

The voltage rows show signed extrema during the applied current pulses
(1–1.601 ns and 51–51.601 ns). The absolute-voltage screen also includes the
starting voltage. On the powered pad, PAD and PADI still sit at +1.774 V at
51 ns. That residual voltage was the published negative peak in the first RX
record. Recovery divides the PAD magnitude 1 ns after the source crest by the
magnitude of the signed PAD extremum for that pulse. The powered negative
case gives 0.296462 V / 1.72160 V = 0.1722.

On the stressed RX copy, the signed current through XResd spans the following
ranges during the same pulses. Positive current flows from PAD into XResd.

| Applied pulse | Powered XResd min to max (mA) | Unpowered XResd min to max (mA) |
|---|---:|---:|
| +0.5 A | −0.158 to +1.978 | −0.155 to +1.000 |
| −0.5 A | −4.335 to +0.092 | −4.337 to +0.081 |

### Current at the pulse crest

All four currents are sampled on the stressed RX pad at 1.200 ns (+0.5 A) or
51.200 ns (−0.5 A). Positive current flows from PAD into each pad-connected
device, or from VDDIO into the rail clamp. `gen_esd_transient.py` inserts a
zero-volt source in series with each monitored terminal in `pad_sensed.inc`.

| Supply | Pulse | XDp1 (mA) | XMn1 (mA) | XResd (mA) | XMclamp (nA) |
|---|---|---:|---:|---:|---:|
| 1.20 V | + | 499.533 | 0.141 | 0.326 | 8.983 |
| 1.20 V | − | −0.159 | −495.516 | −4.325 | 8.983 |
| 0 V | + | 499.522 | 0.161 | 0.317 | 0 |
| 0 V | − | −0.291 | −495.372 | −4.337 | 0 |

The three PAD-terminal currents sum to the applied ±500 mA within rounding. XMclamp
is downstream on an ideal voltage rail and is accounted for separately.

## Why the positive `V(PADI)` fails

PADI sees almost the full pad excursion because nothing holds it down: `XResd`
(≈ 165 Ω at `w=2u l=1u`) only isolates *current*, and the load it feeds is nearly open — `XDp2`
is the 2 µm × 2 µm `dpantenna` antenna diode (≈ 27 kΩ series resistance from the
`diodes.lib` card, DR-0031 review round 1), sized in DR-0017 for capacitance, and `XMn2`'s drain-body junction is
reverse-biased on a positive pulse. So PADI charges through the resistor to the pad
value within the 601 ps pulse. On the negative pulse PADI reaches −1.009 V
powered and −1.010 V unpowered. At the negative crest, the ideal ammeter from VSS
into the XMn2 bulk reads +4.009 mA powered and +3.927 mA unpowered. PSP103
reports junction currents `ijs` of +3.842 / +4.027 mA and `ijd` of zero in both
cases. The model therefore shows junction conduction at the negative crest.

A passing T-25 SIM leg needs a secondary clamp that can conduct — which trades T-24
(PADI-side capacitance counts into the receiver pin) and T-16 again. Ruling q314 assigns that sizing and re-characterization to the next increment.

## What is not shown

No `MEAS`; no CDM level claimed (a 0.5 A transient is not a CDM classification, and the
"2kv" library naming is not equated with CDM, DR-0008). No `LAYOUT` current-path check.
No ESD rules in the DRC deck (`2AMLogic/klayout-tools#3854`). The gate-grounded snapback
path is neither credited nor verified (PSP103 represents the forward drain-body junction;
whether this build represents avalanche sustain is not traced). Ideal stiff rails — no
bond-wire or package inductance, no floating-rail charge sharing (no PDK bond-pad model
exists, DR-0008). Single nominal corner (T-25's grid column is `n/a`). The floating-PADI
voltage measurement assumes the receiver input is high-impedance (the `aib_rx_data`
gate); a real gate leak or a receiver ESD path of its own would change it.
