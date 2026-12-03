# sim/esd-transient

The T-25 `SIM` leg (issue #196, operator ruling q210, DR-0031): one 0.5 A CDM-class
triangular current pulse forced into `PAD` of the committed `aib_pad_esd` netlist
(`XDp1 = diodevdd_2kv`), both polarities, VDDIO powered (1.20 V) and unpowered (0 V, the
discharge case), at the single nominal corner (`mos_tt`, 1.20 V, 27 °C; T-25's grid column
is `n/a`). **Simulated**; `MEAS` is not planned and no CDM level is claimed from a
transient.

**The implemented data RX pad fails the 3.5 V isolation screen.** The positive pulse
takes PADI to 6.346 V powered and 5.146 V unpowered in `records/20261203T172624Z/`.
The DUT matches the `aib_io_rx` assembly in `layout/pex/benches/aib_io_rx.dut.spice`.
The pad-side bounds check model behavior. Device survival and the 70 V CDM rating
remain unverified.

## Run and record history

`run_esd_transient.sh` runs `request.json` locally at TT, 27 °C. Each supply state
has a 55 ns transient, with the positive pulse at 1 ns and the negative pulse at 51 ns.
Each pulse rises for 200 ps, holds for 1 ps and falls for 400 ps. Its full width at
half maximum is 301 ps (100 + 1 + 200 ps). This also corrects the approximately
400 ps description in the two historical records. The waveform and DR-0031 §5 bounds
are the same for all three runs.

| Record | Simulated pad | Positive peak PADI, powered / unpowered |
|---|---|---|
| `20261119T085126Z` | ESD subcircuit alone | 6.359 / 5.161 V |
| `20261123T211728Z` | Composite ESD + tristated TX + RX | 5.131 / 3.910 V |
| `20261203T172624Z` | Data RX pad, ESD + RX | 6.346 / 5.146 V |

The RX gate loads PADI on the stressed copy. A separate copy holds PADI at 0 V
to measure the protected-branch current for the original conservative screen.
Three independent DC sweeps reproduce the 0.5 A model crossings at PAD voltages
of 6.39 V and 5.19 V for the powered and unpowered diode, and −1.73 V for the
grounded-gate NMOS drain-body junction.

## Data RX results at the nominal corner

| Measurement | Powered | Unpowered | Bound | Verdict |
|---|---:|---:|---:|---|
| Peak PAD magnitude, positive | 6.384 V | 5.185 V | ≤ 7.0 V | pass |
| Peak PAD magnitude, negative | 1.774 V | 1.722 V | ≤ 3.0 V | pass |
| Peak PADI magnitude, positive | **6.346 V** | **5.146 V** | ≤ 3.5 V | **fail** |
| Peak PADI magnitude, negative | 1.774 V | 1.010 V | ≤ 3.5 V | pass |
| Protected-branch peak, positive | 36.88 mA | 29.98 mA | ≤ 50 mA | pass |
| Protected-branch peak, negative | 10.41 mA | 10.41 mA | ≤ 50 mA | pass |
| Recovery ratio, positive | 0.297 | 0.136 | ≤ 0.40 | pass |
| Recovery ratio, negative | 0.167 | 0.176 | ≤ 0.40 | pass |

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
value within the 601 ps pulse. The asymmetry confirms it: on the negative pulse `XMn2`'s junction
(a real, low-resistance path) clamps PADI to 1.0-1.8 V and the bound passes.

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
