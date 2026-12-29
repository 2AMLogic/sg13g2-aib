# Test configuration

What the shuttle part can actually exercise, and which rows of
[`target-spec.md`](target-spec.md) each setup covers. The modeled channel
([`channel-model.md`](channel-model.md)) does not exist in any test this repo can
run: a shuttle die is packaged by wire bond. Two loopbacks stand in for it, and
neither is the channel. Decision: [DR-0009](decisions/0009-test-configuration-and-loopbacks.md).

## Wire-group integration requirements

The delivered I/O column exposes a shared active-high `OE` for its strong TX
drivers. Power-up release depends on the chip integration. It must hold `OE`
low as VDDIO rises, even if the core is unpowered, and through reset until an
explicit group enable. For example, use an on-die pull-down from the column's
`OE` to VSS and isolate the core enable driver in high impedance until its
supply is valid and it can drive a known low. The pad pulls (`PUN`, `PD`) act
on a different net.

The same column exposes one `PUN` and one `PD` for the weak pulls of all its
TX units, clock pair included ([DR-0036](decisions/0036-weak-pull-selection.md)).
The integration supplies `pull_sel = 00` at power-up and throughout reset,
which the wrapper decodes to `(PUN, PD) = (1, 1)`, the weak pull-down, and
must hold those two levels at the column until a powered driver can, as it
must hold `OE` low.

`PUN` and `PD` are two nets, and `(0, 1)` ties VDDIO to VSS through both pull
resistors (DR-0032 point 6): their driver must not let `PD` change before
`PUN` at a mode change. The wrapper's model carries no delay between the two
and shows only the decoded states.

The chip integrator owns verification at the physical column input under T-28.
Run a transient simulation with the actual OE source, including VDDIO rising
before the core supply, and check that `OE` stays low and the strong data and
clock drivers stay off through reset. Exercise the first explicit enable after
reset in the integrated RTL control test. Both checks are open. The same
simulation should read `(PUN, PD) = (1, 1)` at the column's pull inputs through
power-up and reset, and a legal pair through the first mode change; that check
is open too. The existing DC runs measure leakage and pull strength with
imposed controls. The wire-group RTL bench supplies its own low `oe` and its
reset `pull_sel`, and reads the decoded pair back
([DR-0036](decisions/0036-weak-pull-selection.md)); the integrated OE and
pull-control source is not yet verified at the physical column input.

For either T-29 loopback on the drawn column, disabling a group releases all
20 data drivers, both spares and both forwarded-clock drivers together.
A released group therefore supplies no CLK/CLKB for sampling returned data.
The wire-group RTL bench supplies its own receive clock.
See [DR-0032](decisions/0032-per-group-output-enable.md).

## The two loopbacks

### L1: on-die loopback

A TX pin drives an RX pin of the *same die* through an on-die route. The route
is a TopMetal2 line sized to emulate `CH-3MM-RC`: R within ±20 % of the model
(the PDK anchor, RSTM2, is what the model's R is built on) and total C brought
within ±20 % of the model by extracted-capacitance check (`klt extract` or
`klt pex`) and, if the route alone is short of it, an added explicit
capacitor. The cells at both ends are the real I/O cells, with their real pad
(if any) and ESD structures, so the capacitance at the pin is the one T-24
specifies.

- Sweep the sampling phase with the on-die PRBS generator and error counter
  (RTL, #3). Record the error counts, bits tested, sweep step and phase
  reference at each supply and temperature. The shmoo observes end-to-end
  capture. The pin eye and the receiver's separate aperture are unobservable.
- Nothing on this path leaves the die, so L1 carries no package ESD exposure
  and no bond-wire inductance.
- **L1 is the better test of the I/O cell** (driver, receiver, ESD load, array
  skew), and is the setup the spec relies on for TC claims about the cell.

#### Sampling margin on L1

For each condition, retain the signed endpoints of the contiguous passing
interval common to all tested lanes and both DDR edges, in the same phase
coordinate as the selected sampling phase `p`. Record the reference tap,
its calibrated delay and the cycle used to unwrap phase. If endpoints are
relative to that tap's delay `p0`, compare them with `p − p0`, or translate
both endpoints by `p0` to the unshifted coordinate. Use the outermost passing
samples inside the interval, bracket each end with a failing sample and
record any sweep limit. Keep disjoint intervals separate. Use the interval
containing `p`, or report zero width if the selected phase fails. If the
sweep cannot resolve a required endpoint, report the coverage gap.

Apply [DR-0021, decision 6](decisions/0021-t19-reference-node.md#6-timing-allocations-and-verification).
Move the opening later and closing earlier by the respective clock jitter
excursions still to be covered. Record the adjusted endpoints `L′` and `R′`
and the selected phase including placement error. Report both signed
clearances `p − L′` and `R′ − p` and the full symmetric width
`2·max(0, min(p − L′, R′ − p))`. If only a placement bound is known,
take the minimum over its allowed shifts. Count each uncertainty once.

For example, at 1 Gb/s an adjusted interval of −70 to +70 ps spans 140 ps.
At either placement limit of ±62.5 ps about its midpoint, the nearer
clearance is 7.5 ps. The **15 ps** symmetric width misses the 100 ps target.

Report this TC result separately from the T-20 CH analysis and end-to-end
simulation. T-19 requires independent `SIM-MC` at the external RX pins,
through the data and both clock pad networks to the capture flops, with
both data polarities and both clock edges. Use waveforms representative of
the claimed setup and observe capture validity at the next rising output
register transfer deadline under DR-0021 decision 5. Retain the signed setup
and hold brackets and reference tap for each pairing, grade both local
mismatch and the shared-process leg under decision 3, and for T-20 analysis
use their upper requirements in the common phase coordinate as in decision 6.
The end-to-end shmoo already includes the receiver timing.

### L2: wire-bond loopback

A TX bond pad goes through a bond wire, package trace and a second bond wire
to an RX bond pad. This is what is available when the loopback must leave the die
(for example to be driven or probed from the board).

The PDK has no bond-pad model: `sg13g2_bondpad` is a placeholder subcircuit with
no electrical content in PDK `v0.3.0`, and no package data is in this repo. So the
L2 model is declared. These inputs are **assumptions, to be replaced by package
data when the packaging for the shuttle is known**:

| Quantity | Declared value | Note |
|---|---|---|
| Bond wire | 2 nH per wire (about 2 mm of wire) | two wires in the loop: 4 nH |
| Pad + package + board stub C per pin | 0.5 pF | five times the T-24 target |
| Resulting loop | series L 4 nH, C of 0.25 pF in series (two 0.5 pF ends) | resonates near 5 GHz: 1/(2π√(4 nH × 0.25 pF)) ≈ 5.0 GHz |
| Damping with a 40–80 Ω driver | Q of about 2 | a second-order estimate, `ANALYSIS`; `SIM` replaces it |

A second-order response with Q ≈ 2 overshoots by tens of percent, well above
the 0.25 × VOS limit of T-09. **L2 is expected to violate T-09 and to load the
driver and the receiver far more than the channel does.** That is a property of
the configuration, recorded here, and not a reason to relax T-09 or to change
the cell to pass L2.

## Which rows each setup covers

`yes` = the row is verified in that setup and holds for it; `report` = measured
and reported, but it is **not** a claim about the channel and is never quoted
as one; `no` = the setup cannot exercise it.

| Row | Parameter | CH (model) | L1 | L2 |
|---|---|---|---|---|
| T-01 | Rate per wire | yes (`SIM`) | yes (error-free at the rate) | report (loaded channel) |
| T-02 | DDR format | yes | yes | yes |
| T-03 | Wire count | yes | the subset the seat holds | the pads the package allows |
| T-04 | Quasi-differential clock | yes | yes | report |
| T-05 | Spare wires, redundancy | repair claim in simulation | **mux function only** (no real open or short exists) | mux function only; a deliberately opened or shorted wire is not part of this repo's test |
| T-06, T-07, T-08 | Levels, termination, driver impedance | yes | yes | report |
| T-09 | Overshoot | yes | yes | **expected to fail; reported** |
| T-10, T-11 | Receiver threshold, hysteresis | yes (`SIM-MC`) | yes (statistically, across the array) | yes |
| T-12 | Channel model | CH only | no: L1 emulates it, it is not it | no |
| T-13, T-14 | TX skew | yes | **yes: the on-die array skew, observed through the shmoo** | report |
| T-15, T-16 | RX-input skew | CH only (the channel adds it) | no direct observation | no |
| T-17 | Clock duty cycle | yes | indirect (shmoo asymmetry) | report |
| T-18 | Far-end eye | CH only | no (error count, not eye) | no |
| T-19 | RX-pin capture aperture | `SIM-MC` | `SIM-MC` with L1 pin waveforms | `SIM-MC` with L2 pin waveforms |
| T-20 | Symmetric sampling margin | analysis and end-to-end simulation | report at the selected phase | report at the selected phase |
| T-21 | Clock alignment | interface contract | whatever alignment hardware is on the seat; the DLL is a sibling | no |
| T-22, T-23 | Pitch, area | yes (layout) | yes | yes |
| T-24 | Pad + ESD capacitance | yes | yes | report (bond pad dominates) |
| T-25 | ESD protection level | n/a | none planned | none planned (no tester access in scope) |
| T-26 | Energy per bit | simulated | not measured by this repo's plan | not measured |
| T-27, T-28 | Latency, tristate/pulls | yes | yes | yes |
| T-29 | Test modes | n/a | defined here | defined here |

## What no test in this repo can show

- Behavior over a real interposer or bridge: its true R, C, L, crosstalk, and the
  skew of unequal route lengths.
- That the redundancy scheme repairs a real open or short.
- The ESD level (T-25): no measurement is planned.
- Any energy figure from silicon: T-26 is simulated only.

## Maturity

A row's maturity is the weakest evidence it has. A CH row has at most simulation
evidence on a declared model; a TC row can reach silicon, and then it is labeled
with the loopback that produced it (L1 or L2).
