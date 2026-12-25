# DR-0042: A balanced PMOS pair in the data receiver for post-layout T-01 (issue #591)

**Status**: proposed; ratified by the merge of the pull request that carries it (DR-0001, issue
#591). That pull request adopts the netlist in `design/` and lands its redraw with every
structural record re-run on the redrawn stream ("Adoption" under *Caveats and effects on other
work*). The builder does not ratify it (DR-0001).
**Numbering**: DR-0042. `origin/main` @ `5b682fb` holds records to `0040`; #592 (open) holds `0041`.
**Rows**: T-01 (`SIM`, item 5; its post-layout leg under item 7). **Amends**: nothing. No Target,
Fallback or Stretch cell moves and no limit is relaxed. No recorded result changes: `7.analog`
stays `unmet` on the records it cites, and the 32 bit errors at `mos_ss/1.080V/-40C` stand until
a `delta links` record on the redrawn stream replaces them. **Relates to**: DR-0041 (#592, the
diagnosis), DR-0033 (T-01's grade), #398 (the supply-referenced receiver), #577, #591.

## Context

DR-0041 localizes the post-layout T-01 failure to two wire capacitors of the extracted data
receiver: `C_7`, 2.29 fF at `d2` (the PMOS mirror's diode-connected side), and `C_8`, 2.71 fF at
`d1` (the input pair's output). At `mos_ss/1.080V/-40C` the extracted receiver alone closes the
DOUT sampling eye: 32 bit errors at the best of 20 phases, where the schematic cell leaves 6 open.
Added to the schematic cell as lumped capacitors to ground, the same 5.1 fF leaves 1 open phase
(PR #629, reproduced from DR-0041's schematic control).

The mechanism is a current-limited pull-up at `d1`. At that corner the receiver is starved
(`vrn` 0.540 V, tail node `s1` 12 mV): the input pair carries about 10 µA, the mirror's copy of
it charges `d1` at about 0.8 V/ns, and the input device at full overdrive discharges `d1` several
times faster. The eye is the interval between the two lags, so the slow direction, the DOUT fall
(a rising `d1`), alone sets its width. The committed cell's pre-layout margin there is 6 of 20
phases; the two capacitors consume five of them.

Two repairs were measured and rejected before this one (DR-0041, PR #629). Widening the mirror
load 2x leaves 1 open phase without the capacitors and closes the eye with them (64 errors).
Skewing the restore inverter cannot help, because its trip point cannot fall below the NMOS
threshold, which is what is high at that corner.

## Decision

1. **Add a balanced PMOS pair from VDDIO to `aib_rx_data`**, in parallel with the NMOS input pair:
   `XMpp` (drain `d1`, gate `PAD`) and `XMpn` (drain `d2`, gate `vrn`), sources at VDDIO,
   `sg13_lv_pmos w=0.75u l=0.25u ng=1 m=1` each. Nothing else in the cell changes: the divider,
   tail, NMOS pair, mirror load and restore inverter keep the #398 sizes, and the ports are the
   same.
   - **At the trip point the pair is balanced.** With `PAD` at `vrn` both PMOS devices see the same
     gate voltage, each side of the pair carries `I_n + I_p`, and the mirror stays balanced: the
     **nominal** threshold stays at the divider's `VDDIO/2`. This says nothing about mismatch: the
     pair adds a threshold offset term of its own (*Caveats*, T-10).
   - **With the pad low it is a full-overdrive pull-up on `d1`.** `XMpp` turns on with VDDIO at its
     gate-to-source, so the DOUT fall no longer waits for the mirror's few microamperes.
   - **It adds no standing current path.** With the pad low `XMpp` charges `d1` to VDDIO and then
     carries nothing; with the pad high it is off. T-26 moves by under 1 % (below).
2. **Qualify it pre-layout with the diagnosed capacitance, at every PVT-FULL corner.** The
   fixture is **2.35 fF from `d2` to SPICE ground and 2.76 fF from `d1` to SPICE ground**: at least
   the acceptance values of #591 (2.35 and 2.74 fF) and at least DR-0041's proposed fixture
   (2.34 and 2.76 fF) on each node. The bench, the channel-eye request and T-01's sampling grid are
   the committed ones, through `sim/channel-eye/t01_rx_margin_probe.py`.
3. **Adopt it in `design/` only together with its redraw.** The netlist, the LVS references, the
   stream and the structural records that cite them are one closure and land together; a netlist
   that lands alone leaves the LVS references describing two devices the stream does not draw.
   **The simulated records may lag that landing**, on these conditions: each cited record left
   stale by the netlist change has a dated entry in `scripts/ci/netlist_closure_allowlist.json`
   naming #591 (the list is shrink-only, and an entry is dropped when its re-run lands), and no
   such record is evidence about the adopted receiver. A generated report or grade that still
   prints a verdict from one of them is reporting the superseded netlist.
4. **No bound is relaxed, and acceptance takes two records.** T-01's grade is unchanged and the
   fixture is not a substitute for the extracted result: acceptance is the `delta links` record on
   the redrawn stream **and** the T-10 Monte Carlo on the adopted netlist, inside T-10's ±60 mV at
   3σ (#591). Merging the pull request that carries this record adopts the change; it does not
   meet either acceptance condition.

## Measured results (pre-layout, simulated)

klt 0.10.0 (`9152898a`), ngspice 47, PDK v0.3.0, 2026-12-24, on the batch fleet. Evidence, with
the staged requests, receivers and klt reports:
[`sim/channel-eye/records/20261224T054744Z-t01-rx-candidate/`](../../sim/channel-eye/records/20261224T054744Z-t01-rx-candidate/README.md).

**With the fixture, T-01 passes at 45 of 45 corners**: `t01_bit_errors` = 0 and 57 DOUT edges on
each lane at every corner, and klt's report status is `pass`: every other CH row is inside its
limit at every corner too. Open phases of the 20-phase grid, committed cell (the record
`channel-eye/records/20261212T210051Z-ch`, no fixture) / candidate without fixture / candidate
with fixture:

| Supply, temperature | `ss` | `sf` | `fs` | `tt` | `ff` |
|---|---:|---:|---:|---:|---:|
| 1.08 V, -40 C | 6 / **10** / 10 | 8 / **8** / 9 | 8 / **8** / 9 | 8 / **8** / 9 | 7 / **7** / 7 |
| 1.08 V, 27 C | 10 / **10** / 11 | 8 / **9** / 9 | 9 / **9** / 9 | 9 / **9** / 9 | 7 / **7** / 8 |
| 1.08 V, 125 C | 11 / **11** / 12 | 9 / **9** / 10 | 9 / **9** / 10 | 9 / **9** / 10 | 8 / **8** / 8 |
| 1.20 V, -40 C | 8 / **8** / 8 | 7 / **7** / 7 | 7 / **7** / 7 | 7 / **7** / 7 | 6 / **6** / 6 |
| 1.20 V, 27 C | 8 / **8** / 9 | 7 / **7** / 8 | 7 / **7** / 8 | 7 / **7** / 8 | 6 / **6** / 7 |
| 1.20 V, 125 C | 9 / **9** / 10 | 8 / **8** / 8 | 8 / **8** / 8 | 8 / **8** / 8 | 7 / **7** / 7 |
| 1.32 V, -40 C | 7 / **7** / 7 | 6 / **6** / 6 | 6 / **6** / 6 | 6 / **6** / 6 | 5 / **5** / 6 |
| 1.32 V, 27 C | 7 / **7** / 8 | 6 / **6** / 7 | 7 / **7** / 7 | 6 / **6** / 7 | 6 / **6** / 6 |
| 1.32 V, 125 C | 8 / **8** / 9 | 7 / **7** / 7 | 7 / **7** / 7 | 7 / **7** / 8 | 6 / **6** / 7 |

**Without any fixture** the candidate passes `t01_bit_errors` = 0 at 45 of 45 corners as well,
with 5 to 11 open phases: the committed cell's count at 43 corners, more at
`ss/1.080V/-40C` (6 → 10) and `sf/1.080V/27C` (8 → 9), and fewer at none. It speeds the DOUT fall
only, so the fast corners, where the committed cell is narrowest, are where it could have lost
room; it lost none. `ff/1.320V/-40C`, read on the fleet and on the local ngspice, gives 5 phases
both times.

**With the fixture** the candidate has the committed cell's bare count at 21 corners and more at
24; fewer at none. At `mos_ss/1.080V/-40C` the committed cell keeps 1 phase under PR #629's
2.35 / 2.74 fF fixture; the candidate keeps 10 under this one. Its narrowest eye with the fixture
is 6 phases (0.30 ns), at five of the 1.32 V corners and at `ff/1.20V/-40C`.

**The rows beside T-01.** T-09, T-15, T-16 and T-18 are read at the pins, before the receiver, and
are identical to the committed record to the last digit (T-16 binding 494.6 ps at
`ss/1.320V/125C`, T-18 eye height 0.539 V at `ss/1.080V/125C`). T-26, supply energy per bit
(simulated), is 0.699 pJ/bit without the fixture and 0.700 with it at `ff/1.320V/125C`, against
0.707 committed; the bound is 1 pJ/bit.

All numbers are simulations of a lumped fixture on the schematic cell. No silicon measurement
exists, and the fixture says nothing about the redrawn cell's own extraction.

## Alternatives rejected

- **Widening the PMOS mirror load.** At 2x it leaves 1 open phase without the capacitors and
  closes the eye with them (DR-0041, PR #629). It makes the slow direction, the pull-up, weaker
  where the tail is already starved.
- **Skewing the restore inverter.** Its trip point cannot go below the NMOS threshold, which is
  high at the binding corner (PR #629).
- **Accepting the failing corner, or relaxing T-01.** The measured 32 errors exceed the bound of
  zero; no limit moves.
- **Adopting the netlist ahead of its redraw.** Rejected in this landing: see 3 under Decision.
- **A different size.** No sizing sweep was run. 0.75 µm / 0.25 µm is the size PR #629 identified
  and the only one read; it holds at 45 of 45 corners with the fixture. A smaller pair is the next
  thing to try if the re-read of T-24 or the T-10 re-run asks for less gate on the pad.

## Caveats and effects on other work

- **The fixture is not the extraction.** The redrawn cell adds the pair's own drain junctions to
  `d1` and `d2`, a gate to `PADI` and to `vrn`, and its wire capacitance. The acceptance result is
  the `delta links` record with both ends extracted on the redrawn stream; nothing here retires
  the 32 errors.
- **Adoption (2026-12-24).** `design/aib_rx_data.spice` carries the pair as decided
  (`sha256 b73d51e4…`, byte-identical to the cell the 45-corner study above staged) and
  `design/aib_rx_data.sch` draws it; `klt netlist --check` passes on every design netlist
  (`signoff/attest/item1-analog.json`). The pre-layout record with the fixture is the study's
  `fixture/` run (45 of 45, 6 to 12 open phases). Its receiver (`sha256 19165b1c…`) is not
  byte-identical to the adopted netlist: it is that netlist plus the two fixture capacitors,
  `Cfix_d2` 2.35 fF and `Cfix_d1` 2.76 fF (the study's `bare/` receiver is byte-identical).
  Of landing-order step 3,
  T-25 is re-run (`sim/esd-transient/records/20261224T114521Z/`, 16 / 16, within 0.5 % on every
  reading); the other records of steps 3 and 4 are pending on the batch fleet, which admitted
  none of them on 2026-12-24, and each is declared under a dated entry in
  `scripts/ci/netlist_closure_allowlist.json` naming #591 until its re-run lands. The 32 errors
  at `mos_ss/1.080V/-40C` stand until the `delta links` record on `f9d84ab6…` does. No limit
  moved.
- **Landing order.** Each step keeps the tree's evidence consistent, so no step lands alone:
  1. `design/aib_rx_data.sch` and `klt netlist` for `design/aib_rx_data.spice`; the derived
     `layout/lvs/*.ref.spice` with `neg/` (`gen_reference.py`) and `layout/pex/benches/*.dut.spice`
     (`gen_pex_benches.py`) regenerate from it.
  2. The GDS redraw in `layout/gen_io_column.py`: two rows in `RX_DATA_DEVICES`,
     `("Mpp", "pmos", 0.75, 0.25, 1, dict(D="d1", G="PADI", S="VDDIO"))` and
     `("Mpn", "pmos", 0.75, 0.25, 1, dict(D="d2", G="vrn", S="VDDIO"))`, and the pair appended to
     the mirror row's placement in `build_rx_data`
     (`for nm in ("Mlp", "Mln", "Mi2p", "Mpp", "Mpn")`), which puts them east of the restore PMOS,
     from about x = 27 µm, inside the cell's 55 × 100 µm.
     **The redraw as committed** (stream `f9d84ab6…`, the pair over the #182 L1 route with its
     24 compensation capacitors and the #609 straps; `layout/README.md`): the maze router left no
     terminal unrouted, `check_io_column.py` passed 107 / 107 and the stream is byte-reproducible,
     the curated `sg13g2` deck reported 0 violations on the whole stream
     (`layout/records/20261224T110207Z`, klt 0.10.0), the foundry maximum deck reported M1.c1,
     pSD.i, M2.d and LU.a at 0 (`check_max_drc.py`) and the pad stack its 336 `Pad.d1R`, and
     `klt lvs` matched `aib_io_rx` (17 devices, 9 nets, 4 pins; 15 before) and `aib_io_column`
     (899 devices, 431 nets, 77 pins; 855 before) against the references `gen_reference.py`
     builds from the adopted netlist (klt 0.10.9), with the clamp control and the three join and
     capacitor controls still `mismatch`. ERC is `clean` with its spec regenerated for the two
     new gates, `stats/`, the item 1 and item 2 envelopes are regenerated, and the four `klt pex
     --extract-only` reports read the data RX at 52 devices (50 before)
     (`layout/pex/records/20261224T110047Z/`). The L1 route and lane-coupling extractions read as
     they did before the pair: the route did not move.
  3. The records whose closure includes `design/aib_rx_data.spice`, which `scripts/ci/
     check_netlist_closure.py` names as of this tree: channel-eye `ch` and `ch-spread` (T-01,
     T-15, T-16, T-18, T-26), clock-path CH, L1 and L2, dc-static (T-06, T-07, T-08, T-11, T-24, T-28),
     esd-transient (T-25) and the item 6 T-10 and T-19 Monte Carlo; then
     `layout/pex/run_pex.sh delta pins` (the receiver's T-07, T-11 and T-24 legs), `delta links`
     and `delta column`.
  4. The manifest citations, the analog attestations that hash the schematic and netlist, and
     `signoff/block-manifest.signoff.json` regenerated with the pinned grader.
- **T-24.** The pair puts one more gate on `PADI`, about 0.19 µm² per device. The extracted pin
  capacitance is re-read by the pin campaign; T-24 already reads over its 100 fF bound on the
  extracted pin (#551).
- **T-10.** The pair's own mismatch is a new term in the threshold offset, and no Monte Carlo has
  been run on the adopted cell. Each PMOS is 0.1875 µm² of gate against 0.5 µm² for each NMOS
  input device, so at a comparable area coefficient its σ(ΔVth) is about 1.6x larger. In the DC
  probe of the EE ratification review on #646 (nominal devices; a review probe, not a recorded
  result), 20 mV on `XMpp`'s gate moved the trip point by 3.4, 4.8 and 7.0 mV at
  `ss/1.08V/-40C`, `tt/1.20V/27C` and `sf/1.32V/125C`, that is, the pair carries about 17 to 35 %
  of the input-referred weight. The committed T-10 record predates the pair and does not bound
  this term. The re-run is an acceptance condition (Decision 4), not carried over.
- **T-14.** Full T-01 closure also needs the revised design against T-14's data-to-clock skew
  under its `SIM-MC` and `PEX` criteria (DR-0041, item 3).
- **Simulated, not silicon.** Every number here is an ngspice result. The 500 Mb/s fallback was
  not simulated (DR-0002).
