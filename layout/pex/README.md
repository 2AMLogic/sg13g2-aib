# layout/pex: `klt pex` for T1 item 7 (post-layout verification, analog)

Item 7's analog leg asks for the spec suite re-run against the netlist **extracted from the
layout**, reported as a per-corner, per-spec-row schematic-vs-extracted delta. `klt signoff`
accepts only one evidence kind for it — a `klt pex` JSON report — and rejects a passing
citation of any other kind, because a clean DRC or a pre-layout schematic sim says nothing
about post-layout behaviour.

## Substrate reference of the T-24 benches

The data TX and data RX pin benches hold the extracted substrate at bench VSS with one card,
`Vvsubs vsubs 0 DC 0`. `gen_pex_benches.py` writes it into the sub-bench that reads the
capacitance and refuses a T-24 bench whose card is missing, doubled or biased;
`test_pex_benches.py` pins it (#551). The clock TX bench reads no capacitor and states none.
The column-skew bench has carried the same card since it was written.

**Why VSS is the physical return.** The deck charges every net's own area and perimeter to the
substrate and returns all of it through one synthesized, SPICE-global net, `vsubs`
(`.GLOBAL vsubs`), which it ties to ground through 1e12 Ω. In the die the substrate is tied
to VSS through its contacts, so that is where those capacitors return. The 1e12 Ω tie is not
that return: at the 500 MHz measurement point it is an open circuit beside the 3.2 kΩ of a
100 fF capacitor, and it is there so the DC solve has a reference (`klt pex --help`,
`--substrate-tie-ohms`: "substrate floating in transient; DC reference only"). Left at that,
`vsubs` moves with the stimulus and the pad's current returns through whatever else on
`vsubs` reaches AC ground. In a bench of two instances that is the other instance's pad
capacitor, in series with the measured pad's own: the reading follows the bench.

The probe says the reference, not the layout, moved the number. It was recorded before #609
strapped the rails, on the stream that was then current
(`t24_reference_probe.py`, stream `b5fe8a73…`, `tt / 1.200 V / 27 C`, RX pin in fF at pad =
0 / VDDIO / 2 / VDDIO):

| Bench | `vsubs` | Pin capacitance | Through the measured pad's `CPAD` |
|---|---|---|---|
| committed bench | 0 V AC | 124.72 / 125.73 / 126.53 | 77.80 / 77.80 / 77.80 |
| pin sub-bench alone | 0 V AC | 124.72 / 125.73 / 126.53 | 77.80 / 77.80 / 77.80 |
| committed bench, tie deleted | floating | 102.74 / 108.16 / 104.51 | 59.91 / 63.50 / 59.92 |
| pin sub-bench alone, tie deleted | floating | 80.77 / 90.47 / 82.48 | 42.02 / 49.09 / 42.03 |
| pin sub-bench alone, `CPAD` deleted | 0 V AC | 46.92 / 47.93 / 48.73 | — |

- Under the tie the committed bench and the single instance read the same value: the reading
  is the pin's and does not depend on the bench.
- With the tie deleted the two differ by 22 fF at pad = 0, and the pad's own `CPAD` counts
  for 59.91 of its 77.80 fF. That difference is the bench in the number.
- The reference was not chosen by the 100 fF bound. The tied reading is the larger one: it
  misses the bound by a quarter, where the floating committed bench missed it by a fiftieth
  (102.74 fF) and a floating single instance would have read 80.77 fF.

**On the strapped stream (`c98eb155…`, #609), diagnostic only.** `t24_reference_probe.py`
run after the straps reads 124.90 / 125.91 / 126.71 fF on the data RX pin with the tie, in the
committed bench and in the pin sub-bench alone, and 105.48 / 110.41 / 107.26 against
86.07 / 94.80 / 87.80 fF with it deleted (`tt / 1.200 V / 27 C`, extracted netlist
`52f382e3…`). The tied data TX reading is unchanged, 219.11 / 219.15 / 221.81 fF. The
conclusion holds, but the script writes no record, and no `klt pex` record of the tied pin
benches exists on this stream: two attempts at the one-corner `run_pex.sh probe` on
2026-12-24 did not produce a usable one on a loaded dispatch worker (the first had
`extracted:timeout` rows, the second outran the worker's time limit), and neither was kept.

What the tie does not touch. In the extracted netlists of stream `b5fe8a73…` `vsubs` is named by
capacitor cards alone (nine in the data RX, seventeen in the data TX) and by the tie; no
device terminal is on it, so a DC operating point is the same under the 1e12 Ω tie and under
`Vvsubs`, and the DC rows (T-06, T-07, T-08, T-11, T-28) do not move. The extraction is
unchanged: `--substrate-tie-ohms` is not used, the probe's extracted netlists are that stream's
extraction record's (`records/20261221T211917Z/`, `0beaf747…` and `720755ee…`), and the
reference is the bench's statement, as klt's own guidance has it ("Keep an explicit
`Vvsubs vsubs 0 DC 0` where the measurement needs the substrate held at a real 0 V AC
reference (any coupling-capacitance delta does)"). The TX bench gets the same card for the
same reason: its supplementary reading was as much the bench's (198.25 fF committed against
156.54 fF single-instance, both floating, at this corner; 219.11 / 219.15 / 221.81 fF tied).
The schematic side has no `vsubs`, so there the card is a source on an otherwise unused net:
all 36 schematic values of the one-corner check (`records/20261224T022845Z/`) are the
archived campaign's at `tt / 1.200 V / 27 C`, digit for digit.

**The number still carries two limits that are not the bench's.** The only recorded readings
with the tie are one corner's, on `b5fe8a73…`: 124.72 / 125.73 / 126.53 fF on the data RX pin
(`records/20261224T022845Z/`, the diagnostic table above), over the 100 fF bound at all three
biases. They are recorded as failures, and they are not a measurement of the complete pin
either:

- **No ESD diode is extracted.** The curated deck omits both three-terminal diodes of each
  unit ("Bond pads with perimeter TopVia2"), while T-24 is pad *plus ESD* capacitance and
  the schematic side instantiates them (`model_mismatch.kind: model_set`). The diodes'
  capacitance is absent from the reading, so an under-100 fF reading from this deck would not
  be a T-24 pass.
- **The pad stack is an unshielded per-layer sum.** The deck charges every layer's own area
  and perimeter to ground. On this stream the PAD net's stack is Metal3 and Metal4 plates of
  32.7 × 33.2 µm under Metal5, TopMetal1 and TopMetal2 plates of 35.2 × 35.2 µm
  (`layout/gen_io_column.py`, `PAD_PLATE` and `PAD_UPPER`; measured on the stream). By the
  deck's coefficients (`klayout_tools/decks/sg13g2.py`, `PARASITICS`) the five plates are
  17.15 + 13.55 + 12.72 + 12.26 + 8.40 = 64.08 fF of `CPAD`'s 77.80 fF, each upper plate
  counted as though the one beneath it were not there. DR-0031's first-order estimate for
  the same stack, the bottom plate's area plus the 153.4 µm² by which the upper plates
  overhang it, is 13.0 + 1.1 = 14.1 fF before fringe. The two models differ by 50 fF: with
  the first-order stack the tied reading would be about 75 to 77 fF. Which is right for a
  stacked electrode is open; a field-solver reference (`klt mom`) has not been run.

The limits pull in opposite directions and neither is quantified here, so T-24 stays open on
#551 in both directions.

## Bond pads with perimeter TopVia2

The four current extraction-only reports bind stream `f9d84ab6…`: the DR-0042 balanced PMOS
pair in the data receiver (#591) over the 24 L1 compensation capacitors (#182) on the route
over the #609 TopMetal1 power strap over each rail.
They contain 52 data RX (50 before the pair), 136 data TX, 80 clock RX and 272 clock TX devices.
The curated deck omits both three-terminal ESD diodes per unit. These
reports have zero delta rows and `7.analog` grades `unmet / nothing_checked`.
[Current extraction record](records/20261224T110047Z/record.json)

**No simulated link leg binds `f9d84ab6…` yet.** The 45-corner `delta links` campaign that is
T-01's acceptance result on the redrawn stream (#591) is pending: on 2026-12-24 the fleet refused
every one of its shards (`batch_no_capacity`, then `lost_shard` on the provisioning budget) and no
record was written. On 2026-12-25 at 20:58Z `run_pex.sh delta links` was submitted again
(`--wait-for-capacity 600`, `--max-units-per-job 3`) and the `channel_eye` leg failed the same
way: 27 of its 30 shards were submitted but never launched (13 of 15 on the schematic side, 14 of
15 on the extracted side), each after 6 launch attempts against a budget held by in-flight and
durable holds, and klt graded 4116 of 4410 delta rows `lost_shard`. That is a fleet failure, not
a reading of the design: the run was stopped before the `clock-path` leg, no record was
committed, and nothing ran locally. The refusals are tracked in 2AMLogic/2am#10327, #10309 and
#10251. Until a `delta links` record on this stream is cited here, the T-01 reading is
the older streams' 32 errors at `mos_ss/1.080V/-40C` (`records/20261213T064802Z`,
`records/20261213T161444Z`), which the pair has not yet retired with an extracted result. The
pre-layout qualification with the diagnosed fixture is
[`sim/channel-eye/records/20261224T054744Z-t01-rx-candidate/`](../../sim/channel-eye/records/20261224T054744Z-t01-rx-candidate/README.md)
(DR-0042): 0 bit errors at 45 of 45 corners with 2.35 fF on `d2` and 2.76 fF on `d1`. Its
receiver (`19165b1c…`) is the adopted `design/aib_rx_data.spice` (`b73d51e4…`) plus those two
fixture capacitors, `Cfix_d2` and `Cfix_d1`; the study's `bare/` receiver is the adopted netlist
byte for byte. The extraction deck omits the two ESD diodes per unit (above); any extracted
result carries that caveat.

On `c98eb155…`, before the L1 route (#182), the nine-case column probe at TT, 1.2 V and
27 °C keeps every column spread inside the 60 ps T-15 limit on the extracted side, 28.49 ps
at the worst of the nine (one end, alternate; "The T-15 column-skew bench" below), and on
the shipped stream `f9d84ab6…` the same nine read within 0.053 ps of those, 28.46 ps at the
worst ([records/20261224T160755Z](records/20261224T160755Z/record.json)). The 45-corner
campaign that would make this a PVT result is still refused by the batch fleet
("The 45-corner campaign" below; #541).
Before the straps, on `b5fe8a73…`, the
standalone `column_rail_probe.py --feeds end --patterns all_rise` replay matched all
four netlist hashes, all 20 lanes crossed and D0 led D19 by 852.38 ps. The initial
#614 stream (`9014c385…`, with a floating right-hand Mp tap) measured
852.86 ps. The preceding stream (`bcaa6882…`) measured 851.78 ps in the
same test, and the stack before it (`f7d8fda0…`) 847.84 ps.
[Earlier extraction record](records/20261221T155625Z/record.json)

**No simulated leg binds the shipped stream `b47a2b92…` (EE-key F2, 2026-12-21).** Every
record below with delta rows ran on `bb8237d6…`, the pad stack before the
TopMetal2 redraw, except two: the column probe on `c98eb155…`, the stream before the L1 route
(#182), which draws no rail and no strap, and the one-corner pin probe on `b5fe8a73…`, the stream
before the rail straps. The `bb8237d6…` records are superseded for the shipped geometry and are kept
as evidence of that stream only.

| Record | Leg | Stream | Standing |
|---|---|---|---|
| `records/20261221T034702Z` | extraction only | `bb8237d6…` | superseded |
| `records/20261221T034805Z` | channel eye, clock path | `bb8237d6…` | superseded |
| `records/20261221T034914Z` | data RX, data TX and clock TX pins | `bb8237d6…` | superseded |
| `records/20261221T035111Z` | column skew, fails T-15 | `bb8237d6…` | superseded, graded under T-15 |
| `records/20261221T152948Z` | extraction only | `f7d8fda0…` | superseded |
| `records/20261221T155625Z` | extraction only, zero delta rows | `bcaa6882…` | superseded |
| `records/20261221T204027Z` | extraction only, zero delta rows | `9014c385…` | superseded |
| `records/20261221T211917Z` | extraction only, zero delta rows | `b5fe8a73…` | superseded by `20261224T034051Z` |
| `records/20261224T022845Z` | pin probe, substrate tied, one corner | `b5fe8a73…` | superseded stream, not re-run on `c98eb155…` or `b47a2b92…` |
| `records/20261224T034051Z` | extraction only, zero delta rows | `c98eb155…` | superseded by `20261224T045053Z` |
| `records/20261224T045053Z` | extraction only, zero delta rows | `b47a2b92…` | superseded by `20261224T083828Z` |
| `records/20261224T083828Z` | extraction only, zero delta rows | `1695064d…` | superseded by `20261224T110047Z` |
| `records/20261224T110047Z` | extraction only, zero delta rows | `f9d84ab6…` | current (the DR-0042 receiver pair, #591, over the L1 route with its capacitors and the #609 straps; data RX 52 devices) |
| `records/20261224T034255Z` | column skew, one corner, T-15 within 60 ps in all nine cases | `c98eb155…` | superseded by `20261224T160755Z`; measured before the L1 route (#182), which draws no rail and no strap |
| `records/20261224T160755Z` | column skew, one corner, T-15 within 60 ps in all nine cases | `f9d84ab6…` | current, graded under T-15: the shipped stream, its four cells extracted as `20261224T110047Z` has them |

The column-skew records are cited in `measurements/row-evidence.json`: the
`bb8237d6…` one made the characterization report grade T-15 `fail`, and the
`c98eb155…` one grades it `pass` at that corner, as does the `f9d84ab6…` one. The rerun of the pin and link
legs on the shipped `b47a2b92…` is open, the pin legs' 45-corner campaign included. A
submission of that campaign on `b5fe8a73…` on 2026-12-24 with the substrate tied
(#551, `run_pex.sh delta`, `--wait-for-capacity 600`) was refused by the fleet:
88 of 90 shards were submitted but never launched with `batch_no_capacity` (480
to 288 vCPU in flight against the fleet's 224 vCPU budget while the three legs
waited; each shard's 600 s capacity wait ran out after 6 launch attempts), the
run graded nothing, its record was not committed, and no corner ran locally.
What the same benches read on that stream is the one-corner local probe,
[records/20261224T022845Z](records/20261224T022845Z/record.json).

The T-16 corner misses are tracked separately.
[Receive-skew follow-up](https://github.com/2AMLogic/sg13g2-aib/issues/609)

## Promoted pad before the TopMetal2 stack

The four extraction-only reports bind the promoted stream (`bb8237d6…`).
The curated deck extracts 50 devices from data RX, 136 from data TX, 80 from
clock RX and 272 from clock TX. It omits both three-terminal ESD diodes per
unit. The four reports have zero delta rows and `7.analog` grades
`unmet` / `nothing_checked`. A separate merged-runset probe with declared
pins stopped at `merged_pin_unresolved` for PAD on both data RX and the isolated
PDK control. With `--deck-var top_lvl_pins=true` and automatic ports, the
merged route emits all three control pins but lists PAD in
`unmatched_runset_nets` and omits its couplings to both rails. On the control
this reproduces in klt 0.10.0 and 0.10.9. A total T-24 reading requires the
diode and its parasitics. [Extraction record](records/20261221T034702Z/record.json)

At TT, 1.2 V and 27 °C the curated data RX probe measured 95.72, 100.74 and
97.50 fF at pad biases of zero, half supply and full supply. These values
exclude the ESD devices. Six extracted clock TX measurements timed out. The
one-corner channel-eye and clock-path probes completed 98 and 15 delta rows
respectively. The 45-corner fleet submission stopped at input upload because
the host lacked the `batch-runner-submit` profile. The PVT-FULL results below
belong to the preceding streams. [Pin probe](records/20261221T034914Z/record.json) ·
[Link probes](records/20261221T034805Z/record.json)

The TT column probe completed 207 delta rows. All nine column-spread
measurements exceeded 60 ps on both sides. The extracted spreads ranged from
206 to 929 ps across the three rail feeds and three switching patterns. The
two ngspice logs are stored losslessly as `.ngspice.log.gz`.
[Column probe](records/20261221T035111Z/record.json)

The standalone `column_rail_probe.py --feeds end --patterns all_rise` run on the
same stream at TT, 1.2 V and 27 °C crossed all 20 data lanes. D0 crossed first and
D19 last, 833.75 ps apart against the 60 ps T-15 budget. At D19 the TX VDDIO
minimum was 0.6512 V and the TX VSS maximum was 0.1644 V. This run used klt
0.10.0, KLayout 0.30.14 and ngspice-47. [Column campaign tracker](https://github.com/2AMLogic/sg13g2-aib/issues/541)

### Replay the current data-cell extractions

From the repo root with the pinned PDK installed, this Bash example reads the GDS,
label layers and pin lists from `benches/extraction.json`. The expected RX header
has four pins and the TX header has seven. Their current netlist hashes start
with `d289cd6d` and `b78eb816`, respectively (`52f382e3` for the RX before the DR-0042 pair).
[Extraction record](records/20261224T110047Z/record.json)

```bash
source sim/harness/env.sh
pex_work=$(mktemp -d)
stream=$(python3 -I layout/pex/extraction_args.py layout)
for top in aib_io_rx aib_io_tx; do
  mapfile -t options < <(python3 -I layout/pex/extraction_args.py options "$top")
  rc=0
  uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" --with klayout==0.30.14 \
    klt pex "$stream" "${options[@]}" --extract-only --outdir "$pex_work/$top" \
    -o "$pex_work/$top.spice" || rc=$?
  [[ $rc == 4 ]] || exit 1  # extraction-only reports grade zero rows
  grep -i "^\.subckt $top " "$pex_work/$top.spice"
  sha256sum "$pex_work/$top.spice"
done
```

## Archived DR-0040 delta campaigns

The pin-leg campaign in `records/20261213T160125Z/` used klt 0.10.0 after the DR-0040
output-path redraw: the committed TX, RX and clock-TX requests run as committed, 1620 `delta[]`
rows over 3 legs x 45 corners, 0 error rows, `body_bias: "biased"` on every report, and the input
hash `40c21f25…`. Its predecessor `records/20261210T210852Z/` (2 legs, 1080 rows)
is the same campaign on the pre-DR-0040 stream `d44ff0ab…` and stays committed as history. Issue #81
closed with `7.analog` `unmet` because no `delta[]` row could exist. The pin campaign now records
a miss on T-24. The link campaign (`records/20261213T161444Z/`, "The link legs") adds seven rows
with both ends of each link extracted in one run. T-01 misses its bound at one corner.
Its predecessor `records/20261213T064802Z/` is the same
campaign on the pre-DR-0040 stream and stays committed as history too.

| Row | Leg | Extracted value, PVT-FULL (bound) | Verdict |
|---|---|---|---|
| T-06 | `dc-static`, loaded data TX, CLK and CLKB | VOH droop 45.21–77.45 mV, VOL 47.43–75.81 mV at 1 mA (≤ 0.1 V) | pass, 270 / 270 |
| T-07 | `dc-static`, TX and RX | ≤ 0.842 µA (TX), ≤ 0.171 µA (RX), three pad biases each (≤ 1 µA) | pass, 270 / 270 |
| T-08 | `dc-static`, loaded data TX, CLK and CLKB | 45.21–77.45 Ω pull-up, 47.43–75.81 Ω pull-down (40–80 Ω) | **pass**, 270 / 270 (DR-0040). Data TX was 83.50 Ω / 83.41 Ω at `ss/1.080V/125C` on the pre-DR-0040 stream (`records/20261210T210852Z/`) |
| T-11 | `dc-static`, RX | ≤ 0.0032 mV (≤ 60 mV) | pass, 45 / 45 |
| T-24 | `dc-static`, data RX pin | 101.4–116.2 fF, pad at 0, VDDIO/2 and VDDIO (≤ 100 fF) | **fail as recorded**, 135 / 135 fail. See "What the campaign measured", point 2, for the substrate reference and supplementary TX readings. |
| T-28 | `dc-static`, TX | 11.69–15.31 kΩ pull-up, 11.59–14.95 kΩ pull-down (10–20 kΩ) | pass, 90 / 90 |
| T-01 | `channel-eye` link | 0 bit errors at 44 corners; **32** at `mos_ss/1.080V/-40C`, where no sampling phase is open (≤ 0) | **fail** at that one corner, 1124 / 1125 |
| T-09 | `channel-eye` link | peak ≤ 0.01965 × VOS at four pins, every single excursion 0 s (≤ 0.25 × VOS, ≤ 0.4 ns) | pass, 720 / 720 |
| T-15 | `channel-eye` link | −16.06 … +15.96 ps, four edge pairs (± 60 ps) | pass, 180 / 180 |
| T-16 | `channel-eye` link | 490.97–507.03 ps, eight edges (470–530 ps) | pass, 360 / 360 |
| T-18 | `channel-eye` link | 0.5371–0.6590 V (≥ 90 mV) | pass, 1845 / 1845 |
| T-26 | `channel-eye` link | 0.4484–0.7890 pJ per bit, simulated (≤ 1 pJ) | pass, 180 / 180 |
| T-17 | `clock-path` link | −0.234 % … +0.784 % DCD on clk and clkb (± 3 %) | pass, 270 / 270. The report's status is `error` on four report-only T-02 rows ("The link legs"). |

**Nothing in `spec/` is relaxed.** The T-08 change is a layout change (DR-0040: wide output-path
metal and multi-via resistor straps), not a sizing one; no cell's netlist moved. T-24 and T-01 are
recorded failing and tracked in #551 and #577. Every value here is a layout-extracted estimate, not
silicon, and it is taken on the layout as drawn, which is not the DR-0031 cell: read "What the
campaign measured" before quoting one.

Of item 7's 18 rows, thirteen carry a measured delta here (T-24 and T-01 failing extracted)
and five stay declared gaps. T-25 has no post-layout protection result. T-20 (#194), T-21 (#195) and T-29
(#176) keep their trackers. T-12 is not an item 5 gap (DR-0029): the channel-model conformance
record `sim/channel-model/` covers it pre-layout, and item 7 keeps its own T-12 declaration, since
no extracted T-12 measurement exists. `T-02`, `T-04` and `T-05` left the declared set: DR-0026
ruled the first two carry no `SIM` leg and DR-0028 removes T-05's. Nothing here measures those and
nothing here closes them.

## What the campaign measured

Four things sit between the tables below and "the DR-0031 I/O cell post-layout". The first is
stated by the record itself, the second and third by a local probe of the recorded netlists,
the fourth by the netlist's own cards. None is worked around here.

1. **The layout is not the DR-0031 cell.** The GDS still draws the 4.5 µm antenna diode
   ([`../lvs/README.md`](../lvs/README.md), "DR-0031 per-cell comparisons"); the schematic DUTs
   instantiate `diodevdd_2kv` twice. Both reports say so: `model_mismatch.kind` is `model_set`,
   `diodevdd_2kv` appears only on the reference side and `dpantenna` only in the extraction, and
   `4.analog` reads `mismatch` on the same stream. Every `delta[]` value therefore compares the
   DR-0031 schematic against the antenna-diode layout plus parasitics. It is not a pure parasitic
   delta, and the two legs have to be re-run on the redrawn GDS before any of them is read as the
   DR-0031 cell's post-layout behaviour.
2. **T-24's extracted value is not a property of the pin: it depends on the bench.** The deck's
   ground capacitors hang off a synthesized substrate net, `vsubs`, which the extraction ties to
   ground through 1e12 Ω, a DC reference and not an AC one. The committed T-24 benches state no
   tie either, and each holds more than one instance of the extracted cell: the RX bench's
   hysteresis sub-bench adds a second `aib_io_rx` whose pad sits at AC ground, and the TX bench's
   drive sub-bench two more `aib_io_tx`. All of them share the global `vsubs`, so part of the
   measured pad's capacitance returns to ground through the other instances' pads.
   `layout/pex/t24_reference_probe.py` runs the recorded netlists at `tt/1.200V/27C` in four
   benches. This table shows the local diagnostic on the pre-DR-0040 stream `d44ff0ab…`
   (pin record `records/20261210T210852Z/`). The first row for each leg reproduces the fleet
   reading at that corner.

   | Leg | Bench | `vsubs` | Pin capacitance at pad = 0 / VDDIO / 2 / VDDIO | Through the measured pad's `CPAD` |
   |---|---|---|---|---|
   | RX | committed, as recorded | floating | 102.17 / 110.68 / 107.67 fF | 63.43 / 69.19 / 63.45 fF |
   | RX | pin sub-bench alone | floating | 71.04 / 85.59 / 76.45 fF | 34.18 / 45.67 / 34.18 fF |
   | RX | pin sub-bench alone | 0 V AC | 133.30 / 135.73 / 138.85 fF | 92.68 fF |
   | RX | pin sub-bench alone, `CPAD` deleted | floating | 40.06 / 43.15 / 45.60 fF | — |
   | TX | committed, as recorded | floating | 190.29 / 191.72 / 196.74 fF | 79.53 / 79.52 / 79.53 fF |
   | TX | pin sub-bench alone | floating | 143.73 / 145.16 / 150.18 fF | 41.70 / 41.70 / 41.70 fF |
   | TX | pin sub-bench alone | 0 V AC | 213.58 / 215.01 / 220.03 fF | 98.44 / 98.44 / 98.44 fF |
   | TX | pin sub-bench alone, `CPAD` deleted | floating | 110.52 / 111.94 / 116.96 fF | — |

   On the DR-0040 stream the RX reading is unchanged. The supplementary TX bench
   reads 200.23 / 201.66 / 206.68 fF at that corner and 198.0–210.2 fF across the campaign.
   Those readings reflect the TX bench's shared floating substrate. The 100 fF T-24 limit
   applies to the RX pin.

   The same extracted RX netlist reads 71.04 fF, which passes, or 133.30 fF, which fails by a
   third, depending on what holds `vsubs`. The archived campaigns were recorded with the tie
   missing, so their T-24 legs are failures of the bench, not measurements of the pin. The
   committed benches state the tie since #551 ("Substrate reference of the T-24 benches");
   the pin-leg campaign re-run with it is open (#551). The DC rows
   (T-06, T-07, T-08, T-11, T-28) read no capacitor and are not affected.
3. **What a tied substrate counts, and what the pad is.** With `vsubs` at 0 V AC the pad's own
   capacitor counts in full. On the pre-DR-0040 stream, `CPAD` is 92.68 fF in the RX netlist
   and 98.44 fF in the TX one.
   `layout/gen_io_column.py` draws the PAD net as 43.0 × 43.2 µm plates on Metal3, Metal4 and
   Metal5 under a 44 × 44 µm TopMetal1 plate, and the deck's model charges every layer's own
   area and perimeter to ground. By the deck's coefficients (`klayout_tools/decks/sg13g2.py`,
   `PARASITICS`) the four plates alone are 27.7 + 21.6 + 18.0 + 17.5 = 84.8 fF; the rest of
   `CPAD` is the same net's via arrays and routing stubs. A stacked electrode does not behave
   like four independent plates, and DR-0031's first-order estimate for the landing alone was
   about 22.3 fF, close to the Metal3 plate's own 27.7 fF. Behind the pad, in the single-instance
   bench with `CPAD` deleted, the extracted RX devices and wiring are 40.06 fF at pad = 0 against
   the schematic's 59.64 fF (point 1), the TX ones 110.52 fF against 106.19 fF. None of that is
   resolved here: the record states what the pinned deck extracts, under the model quoted in
   "Extraction model".
4. **T-08's added resistance is named in the extracted netlist.** The driver reaches the pad
   through a series `rppd` leg in each rail (`XRsp`, `XRsn`, `l=0.5u w=10u`), and the star model
   puts a resistor on each of that leg's terminals. On the pre-DR-0040 stream (`d44ff0ab…`), that
   was pull-up `R_6_t0` 3.19 Ω plus `RPAD_t3` 5.17 Ω (8.37 Ω against +8.40 Ω measured at
   `ss/1.080V/125C`) and pull-down `R_9_t0` 4.61 Ω plus `RPAD_t4` 5.99 Ω (10.59 Ω against
   +10.66 Ω measured), exceeding the 4.9 Ω and 7.3 Ω pre-layout margins. On the DR-0040 stream
   (`40c21f25…`, wide M2/M3 output buses, widened M1 drain bars, and multi-via `Rsp`/`Rsn` head
   straps in `aib_io_tx`), those cards drop to pull-up `R_6_t0` 0.74 Ω plus `RPAD_t2` 1.59 Ω
   (2.33 Ω against +2.35 Ω measured) and pull-down `R_11_t0` 1.17 Ω plus `RPAD_t5` 1.84 Ω
   (3.01 Ω against +3.05 Ω measured). [DR-0040](../../spec/decisions/0040-t08-post-layout-output-path.md)
   is the disposition of this row.

One further disclosure rides on both reports and changes no verdict:
`instance_params_not_carried` names `m`, `ng` and `b`. The extraction writes one card per finger
(`XMclamp … ng=20` becomes twenty `W=2U` cards) and carries the resistor bulk as a third node, so
those are representation, not missing devices. The reports also carry
`provenance.klayout_version_mismatch: true`: `run_pex.sh` resolves the newest klayout wheel
(0.30.14) and klt 0.10.0 was tested against 0.30.13. Checked for this stream: under
`--with klayout==0.30.13` both extractions are byte-identical to the ones the fleet simulated and
the flag reads `false`, so the parasitic R/C do not depend on the drift here. A replay of the
records as committed adds `--with klayout==0.30.14`, as `layout/lvs/README.md` does.

The schematic side is the circuit item 5 measured, which is what makes the deltas readable. At all
45 corners it reproduces item 5's cited record `sim/dc-static/records/20261205T073331Z`: of the 945
values the two share (everything but the TX pin's T-24, which item 5 does not measure), 883 are
identical to the last digit and the other 62 differ only in the last digit of a threshold or by
at most 0.00043 mV of a hysteresis that stays below 0.004 mV everywhere.

## Results

The tables in this section are generated from the record by `layout/pex/delta_tables.py` and
checked in CI against it; the prose around them is hand-written.

### Archived pin-leg campaign (`records/20261213T160125Z/`, DR-0040 stream `40c21f25…`)

<!-- delta-tables:layout/pex/records/20261213T160125Z -->
Source: `layout/pex/records/20261213T160125Z/` (`aib_io_tx.pex.report.json`, `aib_io_rx.pex.report.json`, `aib_io_tx_clk.pex.report.json`), klt 0.10.0, input `40c21f25…`. Derived from the record's `delta[]` by `python3 -I layout/pex/delta_tables.py layout/pex/records/20261213T160125Z`; CI fails when this block differs from what that prints.

### TX leg (`aib_io_tx`) summary

630 delta rows over 45 corners: 495 pass, 135 fail, 0 error on the extracted side; `schematic_failed` is 135.

| Row | Measurement | Limit | Pass | Fail | Error | Schematic min … max | Extracted min … max | Δ min … max | Binding corner (extracted) |
|---|---|---|---:|---:|---:|---|---|---|---|
| T-06 | `drv_nl.t06_voh_droop_v` | ≤ 0.1 V | 45 | 0 | 0 | 2.9067e-9 … 1.5485e-5 | 3.0018e-9 … 1.6269e-5 | +3.224 … +5.063 | ff/1.320V/125C (1.6269e-5 V) |
| T-06 | `drv_nl.t06_vol_v` | ≤ 0.1 V | 45 | 0 | 0 | 1.6083e-9 … 4.4438e-5 | 1.8962e-9 … 4.6997e-5 | +0.155 … +17.896 | ff/1.320V/125C (4.6997e-5 V) |
| T-06 | `drv_ld.t06_voh_droop_v` | ≤ 0.1 V | 45 | 0 | 0 | 0.042863 … 0.075102 | 0.045209 … 0.077449 | +3.125 … +5.474 | ss/1.080V/125C (0.077449 V) |
| T-06 | `drv_ld.t06_vol_v` | ≤ 0.1 V | 45 | 0 | 0 | 0.044377 … 0.072746 | 0.047427 … 0.075798 | +4.195 … +6.872 | ss/1.080V/125C (0.075798 V) |
| T-07 | `lk_0.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 9.5437e-12 … 8.4197e-7 | 1.3921e-11 … 8.4187e-7 | -0.497 … +45.861 | ff/1.320V/125C (8.4187e-7 A) |
| T-07 | `lk_5.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 2.7503e-12 … 3.2076e-7 | 4.9666e-12 … 3.2065e-7 | -6.7 … +80.58 | ff/1.320V/125C (3.2065e-7 A) |
| T-07 | `lk_10.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 4.2809e-12 … 3.333e-7 | 4.3725e-12 … 3.3331e-7 | -0.73 … +2.141 | ff/1.320V/125C (3.3331e-7 A) |
| T-08 | `drv_ld.t08_rout_up_ohm` | 40 – 80 ohm | 45 | 0 | 0 | 42.863 … 75.102 | 45.209 … 77.449 | +3.125 … +5.474 | ss/1.080V/125C (77.449 ohm) |
| T-08 | `drv_ld.t08_rout_dn_ohm` | 40 – 80 ohm | 45 | 0 | 0 | 44.377 … 72.746 | 47.427 … 75.798 | +4.195 … +6.872 | ss/1.080V/125C (75.798 ohm) |
| T-24 | `cap_0.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 102.3 … 110.5 | 197.98 … 203.18 | +83.867 … +93.527 | ss/1.080V/125C (**203.18** fF) |
| T-24 | `cap_5.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 107.78 … 117.31 | 199.32 … 204.41 | +74.247 … +84.93 | ss/1.080V/125C (**204.41** fF) |
| T-24 | `cap_10.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 120.72 … 135.4 | 204.42 … 210.19 | +55.232 … +69.327 | ss/1.080V/125C (**210.19** fF) |
| T-28 | `pu_on.t28_rpu_ohm` | 10000 – 20000 ohm | 45 | 0 | 0 | 11681 … 15301 | 11692 … 15311 | +0.069 … +0.09 | ff/1.320V/-40C (11692 ohm) |
| T-28 | `pd_on.t28_rpd_ohm` | 10000 – 20000 ohm | 45 | 0 | 0 | 11573 … 14933 | 11588 … 14948 | +0.1 … +0.129 | ff/1.320V/-40C (11588 ohm) |

### RX leg (`aib_io_rx`) summary

450 delta rows over 45 corners: 315 pass, 135 fail, 0 error on the extracted side; `schematic_failed` is 0.

| Row | Measurement | Limit | Pass | Fail | Error | Schematic min … max | Extracted min … max | Δ min … max | Binding corner (extracted) |
|---|---|---|---:|---:|---:|---|---|---|---|
| T-07 | `lk_0.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 2.2521e-12 … 1.3038e-10 | 6.5717e-12 … 2.2147e-11 | -93.753 … +191.803 | ff/1.320V/125C (2.2147e-11 A) |
| T-07 | `lk_5.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 1.0109e-13 … 1.0626e-7 | 8.219e-13 … 1.0637e-7 | -55.464 … +2623.15 | ff/1.320V/125C (1.0637e-7 A) |
| T-07 | `lk_10.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 2.3441e-11 … 1.7141e-7 | 2.2988e-11 … 1.7137e-7 | -2.002 … -0.01 | ff/1.320V/125C (1.7137e-7 A) |
| T-11 | `t11_hyst_mv` | ≤ 60 mV | 45 | 0 | 0 | 0 … 0.001584 | 0 … 0.003168 | -100 … +100 | sf/1.320V/125C (0.003168 mV) |
| T-24 | `cap_0.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 57.035 … 62.233 | 101.38 … 103.17 | +65.78 … +77.803 | ss/1.080V/125C (**103.17** fF) |
| T-24 | `cap_5.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 63.402 … 69.953 | 102.85 … 116.23 | +50.427 … +81.131 | ss/1.200V/-40C (**116.23** fF) |
| T-24 | `cap_10.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 74.402 … 86.571 | 106.54 … 109.18 | +26.116 … +43.19 | ff/1.080V/125C (**109.18** fF) |
| — | `rx_up.vth_up` | — | 45 | 0 | 0 | 0.49817 … 0.50813 | 0.49815 … 0.50811 | -0.006 … -0.003 | — |
| — | `rx_up.vddio_v` | — | 45 | 0 | 0 | 1.08 … 1.32 | 1.08 … 1.32 | +0 … +0 | — |
| — | `rx_dn.vth_dn` | — | 45 | 0 | 0 | 0.49817 … 0.50813 | 0.49815 … 0.50811 | -0.006 … -0.003 | — |

### Clock TX leg (`aib_io_tx_clk`) summary

540 delta rows over 45 corners: 540 pass, 0 fail, 0 error on the extracted side; `schematic_failed` is 0.

| Row | Measurement | Limit | Pass | Fail | Error | Schematic min … max | Extracted min … max | Δ min … max | Binding corner (extracted) |
|---|---|---|---:|---:|---:|---|---|---|---|
| T-06 | `drv_nl.t06_voh_droop_v` | ≤ 0.1 V | 45 | 0 | 0 | 2.9067e-9 … 1.5485e-5 | 3.0137e-9 … 1.627e-5 | +3.231 … +5.069 | ff/1.320V/125C (1.627e-5 V) |
| T-06 | `drv_nl.t06_vol_v` | ≤ 0.1 V | 45 | 0 | 0 | 1.6083e-9 … 4.4438e-5 | 1.8969e-9 … 4.7007e-5 | +0.241 … +17.944 | ff/1.320V/125C (4.7007e-5 V) |
| T-06 | `drv_ld.t06_voh_droop_v` | ≤ 0.1 V | 45 | 0 | 0 | 0.042863 … 0.075102 | 0.045211 … 0.077451 | +3.129 … +5.479 | ss/1.080V/125C (0.077451 V) |
| T-06 | `drv_ld.t06_vol_v` | ≤ 0.1 V | 45 | 0 | 0 | 0.044377 … 0.072746 | 0.047439 … 0.075811 | +4.213 … +6.899 | ss/1.080V/125C (0.075811 V) |
| T-06 | `drv_nl_b.t06_voh_droop_v` | ≤ 0.1 V | 45 | 0 | 0 | 2.9067e-9 … 1.5485e-5 | 3.0036e-9 … 1.627e-5 | +3.075 … +5.069 | ff/1.320V/125C (1.627e-5 V) |
| T-06 | `drv_nl_b.t06_vol_v` | ≤ 0.1 V | 45 | 0 | 0 | 1.6083e-9 … 4.4438e-5 | 1.8969e-9 … 4.7007e-5 | +0.241 … +17.944 | ff/1.320V/125C (4.7007e-5 V) |
| T-06 | `drv_ld_b.t06_voh_droop_v` | ≤ 0.1 V | 45 | 0 | 0 | 0.042863 … 0.075102 | 0.045211 … 0.077451 | +3.129 … +5.479 | ss/1.080V/125C (0.077451 V) |
| T-06 | `drv_ld_b.t06_vol_v` | ≤ 0.1 V | 45 | 0 | 0 | 0.044377 … 0.072746 | 0.047439 … 0.075811 | +4.213 … +6.899 | ss/1.080V/125C (0.075811 V) |
| T-08 | `drv_ld.t08_rout_up_ohm` | 40 – 80 ohm | 45 | 0 | 0 | 42.863 … 75.102 | 45.211 … 77.451 | +3.129 … +5.479 | ss/1.080V/125C (77.451 ohm) |
| T-08 | `drv_ld.t08_rout_dn_ohm` | 40 – 80 ohm | 45 | 0 | 0 | 44.377 … 72.746 | 47.439 … 75.811 | +4.213 … +6.899 | ss/1.080V/125C (75.811 ohm) |
| T-08 | `drv_ld_b.t08_rout_up_ohm` | 40 – 80 ohm | 45 | 0 | 0 | 42.863 … 75.102 | 45.211 … 77.451 | +3.129 … +5.479 | ss/1.080V/125C (77.451 ohm) |
| T-08 | `drv_ld_b.t08_rout_dn_ohm` | 40 – 80 ohm | 45 | 0 | 0 | 44.377 … 72.746 | 47.439 … 75.811 | +4.213 … +6.899 | ss/1.080V/125C (75.811 ohm) |

### Drive levels and output resistance (T-06, T-08; TX leg)

| Corner | VOH droop, unloaded (V) | VOL, unloaded (V) | VOH droop at 1 mA (V) | VOL at 1 mA (V) | Output resistance, pull-up (ohm) | Output resistance, pull-down (ohm) |
|---|---|---|---|---|---|---|
| `tt/1.080V/-40C` | 9.1208e-9 → 9.4303e-9 (+3.393) | 7.7845e-9 → 8.1892e-9 (+5.198) | 0.05934 → 0.061687 (+3.955) | 0.057568 → 0.060619 (+5.3) | 59.34 → 61.687 (+3.955) | 57.568 → 60.619 (+5.3) |
| `tt/1.080V/27C` | 8.243e-8 → 8.5525e-8 (+3.755) | 1.3947e-7 → 1.4663e-7 (+5.135) | 0.062023 → 0.064369 (+3.784) | 0.059586 → 0.062637 (+5.121) | 62.023 → 64.37 (+3.784) | 59.586 → 62.637 (+5.121) |
| `tt/1.080V/125C` | 4.4705e-6 → 4.6368e-6 (+3.72) | 8.6316e-6 → 9.032e-6 (+4.639) | 0.064512 → 0.066859 (+3.638) | 0.066633 → 0.069684 (+4.58) | 64.512 → 66.859 (+3.638) | 66.633 → 69.684 (+4.58) |
| `tt/1.200V/-40C` | 1.1243e-8 → 1.1642e-8 (+3.545) | 1.0378e-8 → 1.0782e-8 (+3.898) | 0.05363 → 0.055976 (+4.375) | 0.050266 → 0.053317 (+6.068) | 53.63 → 55.976 (+4.375) | 50.266 → 53.317 (+6.068) |
| `tt/1.200V/27C` | 8.5592e-8 → 8.9057e-8 (+4.048) | 1.4445e-7 → 1.524e-7 (+5.502) | 0.056262 → 0.058609 (+4.17) | 0.052699 → 0.055749 (+5.788) | 56.262 → 58.608 (+4.17) | 52.699 → 55.749 (+5.788) |
| `tt/1.200V/125C` | 4.4412e-6 → 4.6202e-6 (+4.029) | 8.5099e-6 → 8.9482e-6 (+5.151) | 0.059048 → 0.061394 (+3.974) | 0.059344 → 0.062395 (+5.141) | 59.048 → 61.394 (+3.974) | 59.344 → 62.395 (+5.141) |
| `tt/1.320V/-40C` | 1.4028e-8 → 1.4546e-8 (+3.697) | 1.4839e-8 → 1.5249e-8 (+2.759) | 0.049909 → 0.052256 (+4.701) | 0.045903 → 0.048953 (+6.644) | 49.909 → 52.256 (+4.701) | 45.903 → 48.953 (+6.644) |
| `tt/1.320V/27C` | 9.0933e-8 → 9.4802e-8 (+4.255) | 1.5751e-7 → 1.6637e-7 (+5.623) | 0.052419 → 0.054766 (+4.476) | 0.048438 → 0.051488 (+6.296) | 52.419 → 54.766 (+4.476) | 48.438 → 51.488 (+6.296) |
| `tt/1.320V/125C` | 4.4681e-6 → 4.6595e-6 (+4.283) | 8.6243e-6 → 9.1038e-6 (+5.56) | 0.055255 → 0.057601 (+4.247) | 0.054604 → 0.057655 (+5.586) | 55.255 → 57.601 (+4.247) | 54.604 → 57.655 (+5.586) |
| `ss/1.080V/-40C` | 2.9067e-9 → 3.0018e-9 (+3.269) | 1.6083e-9 → 1.8962e-9 (+17.896) | 0.068397 → 0.070744 (+3.431) | 0.062908 → 0.06596 (+4.852) | 68.397 → 70.744 (+3.431) | 62.908 → 65.96 (+4.852) |
| `ss/1.080V/27C` | 8.7093e-9 → 9.0253e-9 (+3.629) | 1.0905e-8 → 1.1594e-8 (+6.319) | 0.071997 → 0.074344 (+3.26) | 0.065072 → 0.068124 (+4.69) | 71.997 → 74.344 (+3.26) | 65.072 → 68.124 (+4.69) |
| `ss/1.080V/125C` | 6.3844e-7 → 6.5908e-7 (+3.233) | 1.5286e-6 → 1.5875e-6 (+3.858) | 0.075102 → 0.077449 (+3.125) | 0.072746 → 0.075798 (+4.195) | 75.102 → 77.449 (+3.125) | 72.746 → 75.798 (+4.195) |
| `ss/1.200V/-40C` | 3.6276e-9 → 3.7544e-9 (+3.497) | 2.3055e-9 → 2.584e-9 (+12.078) | 0.060469 → 0.062815 (+3.881) | 0.053508 → 0.056558 (+5.701) | 60.469 → 62.815 (+3.881) | 53.508 → 56.558 (+5.701) |
| `ss/1.200V/27C` | 9.9168e-9 → 1.0267e-8 (+3.53) | 1.221e-8 → 1.2951e-8 (+6.069) | 0.063936 → 0.066282 (+3.67) | 0.056138 → 0.059189 (+5.434) | 63.936 → 66.282 (+3.67) | 56.138 → 59.189 (+5.434) |
| `ss/1.200V/125C` | 6.2747e-7 → 6.4973e-7 (+3.547) | 1.4936e-6 → 1.5601e-6 (+4.45) | 0.067492 → 0.069838 (+3.477) | 0.063337 → 0.066388 (+4.817) | 67.492 → 69.838 (+3.477) | 63.337 → 66.388 (+4.817) |
| `ss/1.320V/-40C` | 4.603e-9 → 4.7788e-9 (+3.821) | 3.5968e-9 → 3.8803e-9 (+7.881) | 0.055575 → 0.057921 (+4.222) | 0.048158 → 0.051208 (+6.333) | 55.575 → 57.921 (+4.222) | 48.158 → 51.208 (+6.333) |
| `ss/1.320V/27C` | 1.1627e-8 → 1.2051e-8 (+3.647) | 1.5301e-8 → 1.614e-8 (+5.484) | 0.058826 → 0.061173 (+3.989) | 0.05087 → 0.05392 (+5.996) | 58.826 → 61.173 (+3.989) | 50.87 → 53.92 (+5.996) |
| `ss/1.320V/125C` | 6.2773e-7 → 6.516e-7 (+3.802) | 1.5105e-6 → 1.5849e-6 (+4.927) | 0.062437 → 0.064783 (+3.758) | 0.057487 → 0.060537 (+5.306) | 62.437 → 64.783 (+3.758) | 57.487 → 60.537 (+5.306) |
| `ff/1.080V/-40C` | 3.1218e-8 → 3.2394e-8 (+3.767) | 6.4081e-8 → 6.6996e-8 (+4.549) | 0.049829 → 0.052176 (+4.709) | 0.053185 → 0.056236 (+5.736) | 49.829 → 52.176 (+4.709) | 53.185 → 56.236 (+5.736) |
| `ff/1.080V/27C` | 4.1309e-7 → 4.3163e-7 (+4.487) | 1.2499e-6 → 1.3184e-6 (+5.479) | 0.051647 → 0.053994 (+4.543) | 0.055673 → 0.058723 (+5.48) | 51.647 → 53.994 (+4.543) | 55.673 → 58.723 (+5.48) |
| `ff/1.080V/125C` | 1.5304e-5 → 1.5986e-5 (+4.463) | 4.3596e-5 → 4.5761e-5 (+4.967) | 0.053395 → 0.055742 (+4.396) | 0.062721 → 0.065774 (+4.867) | 53.395 → 55.742 (+4.396) | 62.721 → 65.774 (+4.867) |
| `ff/1.200V/-40C` | 3.6825e-8 → 3.8275e-8 (+3.938) | 7.5173e-8 → 7.8361e-8 (+4.241) | 0.045665 → 0.048011 (+5.138) | 0.047762 → 0.050812 (+6.386) | 45.665 → 48.011 (+5.138) | 47.762 → 50.812 (+6.386) |
| `ff/1.200V/27C` | 4.2298e-7 → 4.4331e-7 (+4.807) | 1.2875e-6 → 1.3634e-6 (+5.894) | 0.047472 → 0.049818 (+4.942) | 0.050467 → 0.053517 (+6.044) | 47.472 → 49.818 (+4.942) | 50.467 → 53.517 (+6.044) |
| `ff/1.200V/125C` | 1.5316e-5 → 1.605e-5 (+4.793) | 4.3538e-5 → 4.5892e-5 (+5.407) | 0.04943 → 0.051777 (+4.748) | 0.057062 → 0.060114 (+5.349) | 49.43 → 51.776 (+4.748) | 57.062 → 60.114 (+5.349) |
| `ff/1.320V/-40C` | 4.4123e-8 → 4.5902e-8 (+4.032) | 9.3814e-8 → 9.7268e-8 (+3.682) | 0.042863 → 0.045209 (+5.474) | 0.044377 → 0.047427 (+6.872) | 42.863 → 45.209 (+5.474) | 44.377 → 47.427 (+6.872) |
| `ff/1.320V/27C` | 4.4035e-7 → 4.6258e-7 (+5.048) | 1.3696e-6 → 1.4537e-6 (+6.136) | 0.044603 → 0.046949 (+5.26) | 0.047112 → 0.050162 (+6.474) | 44.603 → 46.949 (+5.26) | 47.112 → 50.162 (+6.474) |
| `ff/1.320V/125C` | 1.5485e-5 → 1.6269e-5 (+5.063) | 4.4438e-5 → 4.6997e-5 (+5.758) | 0.046608 → 0.048955 (+5.035) | 0.053245 → 0.056297 (+5.732) | 46.608 → 48.955 (+5.035) | 53.245 → 56.297 (+5.732) |
| `sf/1.080V/-40C` | 1.191e-8 → 1.2293e-8 (+3.224) | 1.6578e-8 → 1.7582e-8 (+6.06) | 0.055067 → 0.057413 (+4.261) | 0.05947 → 0.062522 (+5.131) | 55.067 → 57.413 (+4.261) | 59.47 → 62.522 (+5.131) |
| `sf/1.080V/27C` | 3.4742e-8 → 3.5954e-8 (+3.491) | 4.4176e-7 → 4.6448e-7 (+5.144) | 0.057312 → 0.059659 (+4.094) | 0.06153 → 0.064582 (+4.959) | 57.312 → 59.659 (+4.094) | 61.53 → 64.582 (+4.959) |
| `sf/1.080V/125C` | 1.5262e-6 → 1.5872e-6 (+3.998) | 2.0628e-5 → 2.157e-5 (+4.568) | 0.059438 → 0.061785 (+3.948) | 0.068866 → 0.071918 (+4.432) | 59.438 → 61.785 (+3.948) | 68.866 → 71.918 (+4.432) |
| `sf/1.200V/-40C` | 1.4932e-8 → 1.5415e-8 (+3.239) | 1.8082e-8 → 1.9188e-8 (+6.12) | 0.050194 → 0.05254 (+4.675) | 0.051198 → 0.054249 (+5.958) | 50.194 → 52.54 (+4.675) | 51.198 → 54.249 (+5.958) |
| `sf/1.200V/27C` | 4.0024e-8 → 4.147e-8 (+3.613) | 4.3944e-7 → 4.6474e-7 (+5.759) | 0.05241 → 0.054757 (+4.477) | 0.053706 → 0.056756 (+5.68) | 52.41 → 54.757 (+4.477) | 53.706 → 56.756 (+5.68) |
| `sf/1.200V/125C` | 1.532e-6 → 1.5979e-6 (+4.297) | 2.0089e-5 → 2.1117e-5 (+5.116) | 0.054783 → 0.057129 (+4.283) | 0.060608 → 0.06366 (+5.035) | 54.783 → 57.129 (+4.283) | 60.608 → 63.66 (+5.035) |
| `sf/1.320V/-40C` | 1.8762e-8 → 1.9402e-8 (+3.411) | 2.1277e-8 → 2.2519e-8 (+5.84) | 0.046961 → 0.049307 (+4.996) | 0.046369 → 0.049419 (+6.578) | 46.961 → 49.307 (+4.996) | 46.369 → 49.419 (+6.578) |
| `sf/1.320V/27C` | 4.6905e-8 → 4.8643e-8 (+3.704) | 4.553e-7 → 4.8355e-7 (+6.203) | 0.049086 → 0.051432 (+4.78) | 0.048973 → 0.052023 (+6.228) | 49.086 → 51.432 (+4.78) | 48.973 → 52.023 (+6.228) |
| `sf/1.320V/125C` | 1.5566e-6 → 1.6272e-6 (+4.538) | 2.0156e-5 → 2.1276e-5 (+5.559) | 0.051507 → 0.053853 (+4.555) | 0.055351 → 0.058402 (+5.512) | 51.507 → 53.853 (+4.555) | 55.351 → 58.402 (+5.512) |
| `fs/1.080V/-40C` | 1.0184e-8 → 1.0548e-8 (+3.573) | 8.5936e-9 → 8.7795e-9 (+2.164) | 0.062991 → 0.065338 (+3.726) | 0.055846 → 0.058897 (+5.463) | 62.991 → 65.338 (+3.726) | 55.846 → 58.897 (+5.463) |
| `fs/1.080V/27C` | 1.9977e-7 → 2.0703e-7 (+3.634) | 4.6204e-8 → 4.8051e-8 (+3.996) | 0.066104 → 0.068451 (+3.55) | 0.058121 → 0.061172 (+5.249) | 66.104 → 68.451 (+3.55) | 58.121 → 61.172 (+5.249) |
| `fs/1.080V/125C` | 9.6659e-6 → 1.0005e-5 (+3.504) | 3.3507e-6 → 3.5033e-6 (+4.554) | 0.0689 → 0.071247 (+3.407) | 0.065166 → 0.068217 (+4.682) | 68.9 → 71.247 (+3.407) | 65.166 → 68.217 (+4.682) |
| `fs/1.200V/-40C` | 1.1852e-8 → 1.2307e-8 (+3.846) | 1.3398e-8 → 1.3521e-8 (+0.92) | 0.056283 → 0.058629 (+4.169) | 0.04957 → 0.052621 (+6.153) | 56.283 → 58.629 (+4.169) | 49.57 → 52.621 (+6.153) |
| `fs/1.200V/27C` | 1.9952e-7 → 2.0747e-7 (+3.986) | 5.5676e-8 → 5.7624e-8 (+3.499) | 0.059311 → 0.061657 (+3.956) | 0.05215 → 0.0552 (+5.849) | 59.311 → 61.657 (+3.956) | 52.15 → 55.2 (+5.849) |
| `fs/1.200V/125C` | 9.5187e-6 → 9.8827e-6 (+3.824) | 3.3621e-6 → 3.5302e-6 (+5.002) | 0.062468 → 0.064815 (+3.757) | 0.05876 → 0.06181 (+5.191) | 62.468 → 64.815 (+3.757) | 58.76 → 61.81 (+5.191) |
| `fs/1.320V/-40C` | 1.4215e-8 → 1.4784e-8 (+4.005) | 2.1308e-8 → 2.1341e-8 (+0.155) | 0.05202 → 0.054366 (+4.51) | 0.045734 → 0.048784 (+6.669) | 52.02 → 54.366 (+4.51) | 45.734 → 48.784 (+6.669) |
| `fs/1.320V/27C` | 2.0381e-7 → 2.1249e-7 (+4.261) | 7.2395e-8 → 7.4437e-8 (+2.82) | 0.054884 → 0.057231 (+4.275) | 0.048376 → 0.051426 (+6.304) | 54.884 → 57.231 (+4.275) | 48.376 → 51.426 (+6.304) |
| `fs/1.320V/125C` | 9.5124e-6 → 9.9013e-6 (+4.088) | 3.4667e-6 → 3.6517e-6 (+5.335) | 0.058094 → 0.06044 (+4.039) | 0.054514 → 0.057564 (+5.595) | 58.094 → 60.44 (+4.039) | 54.514 → 57.564 (+5.595) |

### Pin leakage, both legs (T-07), and the weak pulls (T-28; TX leg)

| Corner | TX pad at 0 (A) | TX pad at VDDIO/2 (A) | TX pad at VDDIO (A) | RX pad at 0 (A) | RX pad at VDDIO/2 (A) | RX pad at VDDIO (A) | Weak pull-up (ohm) | Weak pull-down (ohm) |
|---|---|---|---|---|---|---|---|---|
| `tt/1.080V/-40C` | 7.0658e-11 → 7.5035e-11 (+6.194) | 1.9447e-11 → 2.1636e-11 (+11.255) | 3.4829e-11 → 3.5117e-11 (+0.826) | 2.5152e-12 → 6.8348e-12 (+171.742) | 7.0326e-12 → 4.8479e-12 (-31.066) | 9.6989e-11 → 9.528e-11 (-1.762) | 13303 → 13314 (+0.079) | 13035 → 13050 (+0.115) |
| `tt/1.080V/27C` | 2.304e-9 → 2.3081e-9 (+0.176) | 6.8424e-10 → 6.8614e-10 (+0.277) | 1.1711e-9 → 1.1712e-9 (+0.012) | 3.2011e-12 → 7.2097e-12 (+125.224) | 3.6697e-10 → 3.6509e-10 (-0.513) | 7.4107e-10 → 7.3838e-10 (-0.363) | 13496 → 13506 (+0.078) | 13194 → 13209 (+0.113) |
| `tt/1.080V/125C` | 1.338e-7 → 1.3369e-7 (-0.082) | 4.4423e-8 → 4.4312e-8 (-0.251) | 7.0669e-8 → 7.067e-8 (+0.001) | 1.1767e-10 → 8.4793e-12 (-92.794) | 2.3085e-8 → 2.3197e-8 (+0.482) | 3.6889e-8 → 3.6884e-8 (-0.011) | 13798 → 13808 (+0.076) | 13607 → 13622 (+0.11) |
| `tt/1.200V/-40C` | 8.4781e-11 → 8.9644e-11 (+5.736) | 2.0994e-11 → 2.35e-11 (+11.934) | 4.4838e-11 → 4.5096e-11 (+0.576) | 2.9449e-12 → 7.7445e-12 (+162.98) | 8.3108e-12 → 5.8729e-12 (-29.335) | 1.5939e-10 → 1.5643e-10 (-1.86) | 13150 → 13160 (+0.08) | 12879 → 12894 (+0.116) |
| `tt/1.200V/27C` | 2.5854e-9 → 2.59e-9 (+0.176) | 7.1256e-10 → 7.1455e-10 (+0.279) | 1.2806e-9 → 1.2808e-9 (+0.011) | 3.8324e-12 → 8.3209e-12 (+117.122) | 3.9569e-10 → 3.9355e-10 (-0.541) | 8.901e-10 → 8.8542e-10 (-0.525) | 13341 → 13351 (+0.079) | 13048 → 13063 (+0.114) |
| `tt/1.200V/125C` | 1.4605e-7 → 1.4594e-7 (-0.074) | 4.5616e-8 → 4.5505e-8 (-0.244) | 7.5981e-8 → 7.5981e-8 (+0) | 1.1879e-10 → 1.0071e-11 (-91.522) | 2.4674e-8 → 2.4785e-8 (+0.45) | 3.9827e-8 → 3.9819e-8 (-0.019) | 13652 → 13663 (+0.077) | 13452 → 13467 (+0.111) |
| `tt/1.320V/-40C` | 1.0656e-10 → 1.1191e-10 (+5.02) | 2.2662e-11 → 2.5298e-11 (+11.629) | 5.9247e-11 → 5.9579e-11 (+0.559) | 3.4515e-12 → 8.7311e-12 (+152.967) | 9.8551e-12 → 7.1584e-12 (-27.363) | 2.5562e-10 → 2.507e-10 (-1.924) | 13048 → 13059 (+0.08) | 12784 → 12799 (+0.117) |
| `tt/1.320V/27C` | 2.9209e-9 → 2.926e-9 (+0.173) | 7.4572e-10 → 7.4808e-10 (+0.316) | 1.3963e-9 → 1.3964e-9 (+0.007) | 4.6233e-12 → 9.5918e-12 (+107.469) | 4.2455e-10 → 4.2215e-10 (-0.567) | 1.0934e-9 → 1.0856e-9 (-0.713) | 13236 → 13246 (+0.079) | 12955 → 12970 (+0.115) |
| `tt/1.320V/125C` | 1.5948e-7 → 1.5937e-7 (-0.068) | 4.7008e-8 → 4.6897e-8 (-0.236) | 8.1182e-8 → 8.1182e-8 (+0) | 1.2026e-10 → 1.2021e-11 (-90.004) | 2.624e-8 → 2.6351e-8 (+0.422) | 4.2796e-8 → 4.2783e-8 (-0.03) | 13550 → 13561 (+0.077) | 13349 → 13364 (+0.112) |
| `ss/1.080V/-40C` | 9.5437e-12 → 1.3921e-11 (+45.861) | 2.7503e-12 → 4.9666e-12 (+80.58) | 4.2809e-12 → 4.3725e-12 (+2.141) | 2.2521e-12 → 6.5717e-12 (+191.803) | 4.55e-13 → 2.6197e-12 (+475.758) | 2.3441e-11 → 2.2988e-11 (-1.933) | 14718 → 14728 (+0.072) | 14323 → 14338 (+0.104) |
| `ss/1.080V/27C` | 1.4821e-10 → 1.5228e-10 (+2.743) | 4.7441e-11 → 4.9164e-11 (+3.633) | 6.4955e-11 → 6.4773e-11 (-0.281) | 2.6599e-12 → 6.6685e-12 (+150.701) | 1.8287e-11 → 1.6432e-11 (-10.141) | 6.8827e-11 → 6.8103e-11 (-1.052) | 14946 → 14957 (+0.071) | 14496 → 14511 (+0.103) |
| `ss/1.080V/125C` | 2.1951e-8 → 2.1842e-8 (-0.497) | 8.2163e-9 → 8.1049e-9 (-1.357) | 8.6992e-9 → 8.6996e-9 (+0.004) | 1.1647e-10 → 7.2756e-12 (-93.753) | 2.8147e-9 → 2.9262e-9 (+3.958) | 4.6982e-9 → 4.6971e-9 (-0.023) | 15301 → 15311 (+0.069) | 14933 → 14948 (+0.1) |
| `ss/1.200V/-40C` | 1.2545e-11 → 1.7408e-11 (+38.767) | 3.0746e-12 → 5.4872e-12 (+78.47) | 6.6341e-12 → 6.6522e-12 (+0.274) | 2.5443e-12 → 7.3439e-12 (+188.639) | 3.1484e-13 → 2.7207e-12 (+764.162) | 4.1191e-11 → 4.0378e-11 (-1.973) | 14508 → 14518 (+0.073) | 14127 → 14142 (+0.106) |
| `ss/1.200V/27C` | 1.7233e-10 → 1.7688e-10 (+2.642) | 5.0123e-11 → 5.222e-11 (+4.185) | 7.4291e-11 → 7.4133e-11 (-0.213) | 3.0075e-12 → 7.496e-12 (+149.247) | 1.9963e-11 → 1.7863e-11 (-10.516) | 9.9999e-11 → 9.8704e-11 (-1.295) | 14733 → 14744 (+0.071) | 14310 → 14325 (+0.104) |
| `ss/1.200V/125C` | 2.4135e-8 → 2.4026e-8 (-0.45) | 8.6571e-9 → 8.5459e-9 (-1.284) | 9.3621e-9 → 9.3624e-9 (+0.003) | 1.1695e-10 → 8.2346e-12 (-92.959) | 3.0158e-9 → 3.127e-9 (+3.686) | 5.0989e-9 → 5.0969e-9 (-0.04) | 15100 → 15111 (+0.07) | 14740 → 14754 (+0.101) |
| `ss/1.320V/-40C` | 1.9549e-11 → 2.4899e-11 (+27.365) | 3.4055e-12 → 6.1441e-12 (+80.418) | 1.056e-11 → 1.069e-11 (+1.228) | 2.8593e-12 → 8.1389e-12 (+184.647) | 1.0109e-13 → 2.7529e-12 (+2623.15) | 6.9645e-11 → 6.825e-11 (-2.002) | 14375 → 14386 (+0.073) | 14012 → 14027 (+0.107) |
| `ss/1.320V/27C` | 2.1348e-10 → 2.1852e-10 (+2.36) | 5.311e-11 → 5.5421e-11 (+4.351) | 8.6086e-11 → 8.585e-11 (-0.274) | 3.4021e-12 → 8.3707e-12 (+146.043) | 2.1747e-11 → 1.94e-11 (-10.79) | 1.4828e-10 → 1.4607e-10 (-1.492) | 14595 → 14605 (+0.072) | 14198 → 14213 (+0.105) |
| `ss/1.320V/125C` | 2.6569e-8 → 2.6461e-8 (-0.407) | 9.1244e-9 → 9.0134e-9 (-1.217) | 1.0015e-8 → 1.0015e-8 (+0.003) | 1.1753e-10 → 9.2992e-12 (-92.088) | 3.2143e-9 → 3.3252e-9 (+3.451) | 5.521e-9 → 5.5174e-9 (-0.064) | 14964 → 14975 (+0.07) | 14615 → 14630 (+0.102) |
| `ff/1.080V/-40C` | 9.5936e-10 → 9.6374e-10 (+0.456) | 3.8778e-10 → 3.8995e-10 (+0.559) | 2.7128e-10 → 2.7126e-10 (-0.007) | 3.5327e-12 → 7.8523e-12 (+122.274) | 7.0876e-11 → 6.863e-11 (-3.169) | 4.0953e-10 → 4.0364e-10 (-1.438) | 11872 → 11883 (+0.089) | 11764 → 11779 (+0.127) |
| `ff/1.080V/27C` | 2.2523e-8 → 2.2527e-8 (+0.018) | 9.3871e-9 → 9.3889e-9 (+0.019) | 7.5492e-9 → 7.5494e-9 (+0.003) | 5.2976e-12 → 9.3061e-12 (+75.668) | 2.3383e-9 → 2.3363e-9 (-0.084) | 4.2994e-9 → 4.2901e-9 (-0.215) | 12027 → 12038 (+0.087) | 11925 → 11940 (+0.125) |
| `ff/1.080V/125C` | 7.1271e-7 → 7.126e-7 (-0.015) | 3.0172e-7 → 3.0161e-7 (-0.037) | 2.906e-7 → 2.906e-7 (+0) | 1.2235e-10 → 1.3156e-11 (-89.247) | 9.3676e-8 → 9.3788e-8 (+0.119) | 1.4822e-7 → 1.482e-7 (-0.01) | 12221 → 12232 (+0.085) | 12382 → 12397 (+0.122) |
| `ff/1.200V/-40C` | 1.0999e-9 → 1.1048e-9 (+0.442) | 4.1251e-10 → 4.1498e-10 (+0.6) | 3.1933e-10 → 3.1914e-10 (-0.061) | 4.4602e-12 → 9.2598e-12 (+107.609) | 7.8959e-11 → 7.643e-11 (-3.203) | 6.194e-10 → 6.0944e-10 (-1.609) | 11758 → 11769 (+0.089) | 11647 → 11662 (+0.128) |
| `ff/1.200V/27C` | 2.5043e-8 → 2.5047e-8 (+0.018) | 9.816e-9 → 9.8181e-9 (+0.022) | 8.208e-9 → 8.2083e-9 (+0.004) | 6.9577e-12 → 1.1446e-11 (+64.512) | 2.516e-9 → 2.5137e-9 (-0.09) | 4.938e-9 → 4.9222e-9 (-0.32) | 11913 → 11924 (+0.088) | 11812 → 11827 (+0.126) |
| `ff/1.200V/125C` | 7.7464e-7 → 7.7453e-7 (-0.014) | 3.1076e-7 → 3.1064e-7 (-0.036) | 3.1219e-7 → 3.1219e-7 (+0) | 1.2576e-10 → 1.7046e-11 (-86.446) | 1.0001e-7 → 1.0013e-7 (+0.111) | 1.5979e-7 → 1.5977e-7 (-0.016) | 12120 → 12131 (+0.086) | 12253 → 12268 (+0.123) |
| `ff/1.320V/-40C` | 1.2683e-9 → 1.2736e-9 (+0.422) | 4.3931e-10 → 4.4201e-10 (+0.615) | 3.803e-10 → 3.803e-10 (+0) | 5.6457e-12 → 1.0925e-11 (+93.515) | 8.7905e-11 → 8.5076e-11 (-3.218) | 9.3065e-10 → 9.145e-10 (-1.735) | 11681 → 11692 (+0.09) | 11573 → 11588 (+0.129) |
| `ff/1.320V/27C` | 2.7872e-8 → 2.7877e-8 (+0.018) | 1.0287e-8 → 1.029e-8 (+0.023) | 8.8802e-9 → 8.8805e-9 (+0.004) | 9.1549e-12 → 1.4123e-11 (+54.272) | 2.6932e-9 → 2.6906e-9 (-0.096) | 5.7402e-9 → 5.7145e-9 (-0.449) | 11834 → 11844 (+0.089) | 11739 → 11754 (+0.127) |
| `ff/1.320V/125C` | 8.4197e-7 → 8.4187e-7 (-0.013) | 3.2076e-7 → 3.2065e-7 (-0.035) | 3.333e-7 → 3.3331e-7 (+0) | 1.3038e-10 → 2.2147e-11 (-83.014) | 1.0626e-7 → 1.0637e-7 (+0.104) | 1.7141e-7 → 1.7137e-7 (-0.025) | 12048 → 12058 (+0.086) | 12165 → 12180 (+0.124) |
| `sf/1.080V/-40C` | 2.545e-10 → 2.5888e-10 (+1.72) | 1.2749e-10 → 1.2958e-10 (+1.641) | 1.0582e-11 → 1.0504e-11 (-0.73) | 2.3408e-12 → 6.6604e-12 (+184.537) | 8.3842e-13 → 1.3336e-12 (+59.062) | 4.6658e-11 → 4.5769e-11 (-1.905) | 13186 → 13196 (+0.08) | 13076 → 13091 (+0.114) |
| `sf/1.080V/27C` | 7.3887e-9 → 7.3928e-9 (+0.055) | 4.3468e-9 → 4.3486e-9 (+0.042) | 2.8672e-10 → 2.8679e-10 (+0.023) | 2.8423e-12 → 6.8508e-12 (+141.033) | 8.8476e-11 → 8.6611e-11 (-2.107) | 2.1825e-10 → 2.1685e-10 (-0.642) | 13365 → 13375 (+0.079) | 13237 → 13252 (+0.113) |
| `sf/1.080V/125C` | 3.1158e-7 → 3.1147e-7 (-0.035) | 1.9463e-7 → 1.9452e-7 (-0.057) | 2.5647e-8 → 2.5647e-8 (+0.001) | 1.1688e-10 → 7.6808e-12 (-93.428) | 8.4093e-9 → 8.5207e-9 (+1.325) | 1.3599e-8 → 1.3597e-8 (-0.016) | 13608 → 13618 (+0.077) | 13706 → 13721 (+0.11) |
| `sf/1.200V/-40C` | 2.9652e-10 → 3.0138e-10 (+1.64) | 1.3723e-10 → 1.3959e-10 (+1.717) | 1.5219e-11 → 1.5246e-11 (+0.175) | 2.6804e-12 → 7.48e-12 (+179.066) | 1.2711e-12 → 1.1466e-12 (-9.791) | 7.9928e-11 → 7.8364e-11 (-1.957) | 13054 → 13064 (+0.08) | 12900 → 12915 (+0.116) |
| `sf/1.200V/27C` | 8.2471e-9 → 8.2516e-9 (+0.055) | 4.5896e-9 → 4.5917e-9 (+0.044) | 3.1771e-10 → 3.1771e-10 (+0.003) | 3.2874e-12 → 7.776e-12 (+136.536) | 9.5713e-11 → 9.3599e-11 (-2.208) | 2.837e-10 → 2.8123e-10 (-0.87) | 13232 → 13243 (+0.079) | 13071 → 13086 (+0.114) |
| `sf/1.200V/125C` | 3.3934e-7 → 3.3923e-7 (-0.032) | 2.0308e-7 → 2.0297e-7 (-0.055) | 2.7585e-8 → 2.7585e-8 (+0.001) | 1.1757e-10 → 8.8573e-12 (-92.466) | 8.9937e-9 → 9.1049e-9 (+1.236) | 1.471e-8 → 1.4706e-8 (-0.027) | 13487 → 13498 (+0.077) | 13527 → 13542 (+0.111) |
| `sf/1.320V/-40C` | 3.5147e-10 → 3.5682e-10 (+1.522) | 1.4769e-10 → 1.5034e-10 (+1.794) | 2.247e-11 → 2.2452e-11 (-0.077) | 3.0618e-12 → 8.3414e-12 (+172.437) | 1.8455e-12 → 8.219e-13 (-55.464) | 1.3225e-10 → 1.2962e-10 (-1.989) | 12966 → 12976 (+0.081) | 12795 → 12810 (+0.117) |
| `sf/1.320V/27C` | 9.2287e-9 → 9.2337e-9 (+0.055) | 4.8462e-9 → 4.8486e-9 (+0.049) | 3.5273e-10 → 3.5265e-10 (-0.023) | 3.8194e-12 → 8.788e-12 (+130.086) | 1.0311e-10 → 1.0075e-10 (-2.296) | 3.7971e-10 → 3.7554e-10 (-1.097) | 13141 → 13152 (+0.08) | 12968 → 12983 (+0.115) |
| `sf/1.320V/125C` | 3.6962e-7 → 3.6951e-7 (-0.029) | 2.119e-7 → 2.1179e-7 (-0.052) | 2.9488e-8 → 2.9488e-8 (+0.001) | 1.1846e-10 → 1.0229e-11 (-91.366) | 9.5701e-9 → 9.681e-9 (+1.159) | 1.5851e-8 → 1.5845e-8 (-0.042) | 13402 → 13412 (+0.078) | 13410 → 13425 (+0.112) |
| `fs/1.080V/-40C` | 2.1615e-11 → 2.5992e-11 (+20.249) | 3.3549e-11 → 3.1301e-11 (-6.7) | 9.5574e-11 → 9.5572e-11 (-0.003) | 2.8582e-12 → 7.1778e-12 (+151.133) | 2.2999e-11 → 2.0792e-11 (-9.599) | 1.9788e-10 → 1.9465e-10 (-1.63) | 13404 → 13414 (+0.079) | 12998 → 13013 (+0.115) |
| `fs/1.080V/27C` | 5.9698e-10 → 6.0105e-10 (+0.681) | 1.4589e-9 → 1.4571e-9 (-0.123) | 3.0034e-9 → 3.0034e-9 (+0) | 3.9074e-12 → 7.9159e-12 (+102.589) | 9.3691e-10 → 9.35e-10 (-0.204) | 1.7951e-9 → 1.7901e-9 (-0.282) | 13609 → 13619 (+0.078) | 13162 → 13177 (+0.113) |
| `fs/1.080V/125C` | 5.2549e-8 → 5.2439e-8 (-0.208) | 5.7653e-8 → 5.7764e-8 (+0.193) | 1.4421e-7 → 1.4421e-7 (+0) | 1.1925e-10 → 1.0053e-11 (-91.57) | 4.6834e-8 → 4.6945e-8 (+0.238) | 7.4425e-8 → 7.4417e-8 (-0.011) | 13954 → 13965 (+0.076) | 13542 → 13557 (+0.11) |
| `fs/1.200V/-40C` | 2.727e-11 → 3.2133e-11 (+17.833) | 3.667e-11 → 3.4421e-11 (-6.131) | 1.1697e-10 → 1.1699e-10 (+0.013) | 3.4594e-12 → 8.2591e-12 (+138.739) | 2.6182e-11 → 2.3711e-11 (-9.439) | 3.1341e-10 → 3.079e-10 (-1.761) | 13224 → 13234 (+0.08) | 12864 → 12879 (+0.116) |
| `fs/1.200V/27C` | 6.7724e-10 → 6.8179e-10 (+0.672) | 1.5724e-9 → 1.5703e-9 (-0.135) | 3.2736e-9 → 3.2735e-9 (-0.002) | 4.893e-12 → 9.3816e-12 (+91.734) | 1.0091e-9 → 1.0069e-9 (-0.217) | 2.1036e-9 → 2.0948e-9 (-0.415) | 13426 → 13437 (+0.078) | 13035 → 13050 (+0.115) |
| `fs/1.200V/125C` | 5.7546e-8 → 5.7438e-8 (-0.189) | 6.2062e-8 → 6.2173e-8 (+0.179) | 1.5499e-7 → 1.5499e-7 (+0) | 1.2115e-10 → 1.2436e-11 (-89.735) | 5.0028e-8 → 5.0139e-8 (+0.222) | 8.0296e-8 → 8.0282e-8 (-0.018) | 13781 → 13791 (+0.077) | 13407 → 13422 (+0.111) |
| `fs/1.320V/-40C` | 3.823e-11 → 4.358e-11 (+13.993) | 3.996e-11 → 3.7476e-11 (-6.216) | 1.4589e-10 → 1.4599e-10 (+0.071) | 4.2016e-12 → 9.4813e-12 (+125.656) | 2.9854e-11 → 2.7108e-11 (-9.197) | 4.8823e-10 → 4.7918e-10 (-1.853) | 13107 → 13118 (+0.08) | 12780 → 12795 (+0.117) |
| `fs/1.320V/27C` | 7.8449e-10 → 7.8953e-10 (+0.642) | 1.6838e-9 → 1.6814e-9 (-0.14) | 3.5531e-9 → 3.5529e-9 (-0.005) | 6.1717e-12 → 1.114e-11 (+80.505) | 1.0813e-9 → 1.0788e-9 (-0.229) | 2.5076e-9 → 2.4932e-9 (-0.574) | 13305 → 13316 (+0.079) | 12953 → 12968 (+0.115) |
| `fs/1.320V/125C` | 6.3067e-8 → 6.2959e-8 (-0.171) | 6.6318e-8 → 6.6429e-8 (+0.167) | 1.6554e-7 → 1.6554e-7 (+0) | 1.2371e-10 → 1.5478e-11 (-87.489) | 5.3175e-8 → 5.3286e-8 (+0.208) | 8.6208e-8 → 8.6184e-8 (-0.027) | 13661 → 13671 (+0.077) | 13317 → 13332 (+0.112) |

### Pad plus ESD capacitance, both legs (T-24)

| Corner | TX pad at 0 (fF) | TX pad at VDDIO/2 (fF) | TX pad at VDDIO (fF) | RX pad at 0 (fF) | RX pad at VDDIO/2 (fF) | RX pad at VDDIO (fF) |
|---|---|---|---|---|---|---|
| `tt/1.080V/-40C` | **105.72** → **200.34** (+89.497) | **111.13** → **201.84** (+81.63) | **122.08** → **205.95** (+68.702) | 58.734 → **101.88** (+73.462) | 65.007 → **115.08** (+77.022) | 74.866 → **107.01** (+42.93) |
| `tt/1.080V/27C` | **107.8** → **201.12** (+86.567) | **113.82** → **202.62** (+78.015) | **126.9** → **207.16** (+63.251) | 60.61 → **102.41** (+68.966) | 67.33 → **113.78** (+68.99) | 79.402 → **107.85** (+35.828) |
| `tt/1.080V/125C` | **109.83** → **202.34** (+84.241) | **116.73** → **203.69** (+74.491) | **134.77** → **209.38** (+55.368) | 62.13 → **103.02** (+65.82) | 69.711 → **106.13** (+52.248) | 86.422 → **109.05** (+26.185) |
| `tt/1.200V/-40C` | **104.21** → **199.46** (+91.402) | **109.67** → **200.89** (+83.171) | **121.6** → **205.46** (+68.968) | 57.866 → **101.66** (+75.683) | 64.193 → **113.63** (+77.016) | 74.69 → **106.81** (+43.009) |
| `tt/1.200V/27C` | **106.19** → **200.23** (+88.554) | **112.26** → **201.66** (+79.626) | **126.42** → **206.68** (+63.482) | 59.64 → **102.17** (+71.313) | 66.434 → **110.68** (+66.598) | 79.235 → **107.67** (+35.884) |
| `tt/1.200V/125C` | **108.05** → **201.41** (+86.393) | **114.96** → **202.67** (+76.298) | **134.29** → **208.89** (+55.556) | 61.006 → **102.75** (+68.43) | 68.789 → **104.88** (+52.47) | 86.263 → **108.88** (+26.218) |
| `tt/1.320V/-40C` | **102.81** → **198.64** (+93.208) | **108.28** → **199.96** (+84.676) | **121.14** → **204.99** (+69.219) | 57.064 → **101.45** (+77.788) | 63.461 → **109.5** (+72.545) | 74.512 → **106.62** (+43.091) |
| `tt/1.320V/27C` | **104.7** → **199.39** (+90.436) | **110.78** → **200.72** (+81.193) | **125.97** → **206.21** (+63.702) | 58.749 → **101.95** (+73.529) | 65.9 → **104.19** (+58.104) | 79.065 → **107.48** (+35.943) |
| `tt/1.320V/125C` | **106.43** → **200.53** (+88.418) | **113.28** → **201.68** (+78.04) | **133.83** → **208.43** (+55.734) | 59.984 → **102.5** (+70.877) | 67.947 → **104.47** (+53.755) | 86.099 → **108.7** (+26.252) |
| `ss/1.080V/-40C` | **106.26** → **201.02** (+89.183) | **111.61** → **202.46** (+81.403) | **122.53** → **206.55** (+68.573) | 58.78 → **101.96** (+73.466) | 65.056 → **113.75** (+74.85) | 74.732 → **106.9** (+43.048) |
| `ss/1.080V/27C` | **108.39** → **201.86** (+86.236) | **114.34** → **203.28** (+77.787) | **127.42** → **207.84** (+63.115) | 60.678 → **102.52** (+68.952) | 67.311 → **114.33** (+69.853) | 79.268 → **107.74** (+35.924) |
| `ss/1.080V/125C` | **110.5** → **203.18** (+83.867) | **117.31** → **204.41** (+74.247) | **135.4** → **210.19** (+55.232) | 62.233 → **103.17** (+65.78) | 69.592 → **108.34** (+55.671) | 86.291 → **108.94** (+26.253) |
| `ss/1.200V/-40C` | **104.76** → **200.16** (+91.063) | **110.18** → **201.54** (+82.917) | **122.06** → **206.08** (+68.832) | 57.912 → **101.75** (+75.691) | 64.169 → **116.23** (+81.131) | 74.569 → **106.72** (+43.117) |
| `ss/1.200V/27C` | **106.79** → **200.98** (+88.199) | **112.8** → **202.34** (+79.375) | **126.95** → **207.36** (+63.342) | 59.709 → **102.28** (+71.3) | 66.393 → **113.61** (+71.124) | 79.114 → **107.57** (+35.972) |
| `ss/1.200V/125C` | **108.74** → **202.26** (+85.992) | **115.55** → **203.41** (+76.035) | **134.94** → **209.71** (+55.417) | 61.111 → **102.9** (+68.386) | 68.608 → **105.21** (+53.353) | 86.143 → **108.78** (+26.28) |
| `ss/1.320V/-40C` | **103.37** → **199.35** (+92.846) | **108.81** → **200.63** (+84.395) | **121.61** → **205.62** (+69.076) | 57.111 → **101.54** (+77.794) | 63.402 → **112.96** (+78.167) | 74.402 → **106.54** (+43.19) |
| `ss/1.320V/27C` | **105.31** → **200.15** (+90.056) | **111.33** → **201.42** (+80.918) | **126.51** → **206.91** (+63.555) | 58.819 → **102.06** (+73.513) | 65.633 → **106.1** (+61.66) | 78.954 → **107.4** (+36.023) |
| `ss/1.320V/125C` | **107.13** → **201.39** (+87.991) | **113.88** → **202.43** (+77.756) | **134.49** → **209.25** (+55.59) | 60.091 → **102.65** (+70.828) | 67.74 → **104.54** (+54.33) | 85.99 → **108.61** (+26.31) |
| `ff/1.080V/-40C` | **105.23** → **199.7** (+89.767) | **110.68** → **201.25** (+81.824) | **121.69** → **205.41** (+68.794) | 58.707 → **101.81** (+73.428) | 65.054 → **113.25** (+74.084) | 75.019 → **107.13** (+42.806) |
| `ff/1.080V/27C` | **107.26** → **200.43** (+86.856) | **113.35** → **201.99** (+78.21) | **126.44** → **206.54** (+63.352) | 60.56 → **102.32** (+68.953) | 67.389 → **111.37** (+65.257) | 79.554 → **107.98** (+35.728) |
| `ff/1.080V/125C` | **109.22** → **201.59** (+84.563) | **116.22** → **203.03** (+74.694) | **134.22** → **208.66** (+55.46) | 62.059 → **102.91** (+65.824) | 69.953 → **105.23** (+50.427) | 86.571 → **109.18** (+26.116) |
| `ff/1.200V/-40C` | **103.71** → **198.81** (+91.696) | **109.2** → **200.27** (+83.394) | **121.19** → **204.9** (+69.068) | 57.837 → **101.59** (+75.649) | 64.258 → **110.09** (+71.318) | 74.829 → **106.93** (+42.895) |
| `ff/1.200V/27C` | **105.64** → **199.52** (+88.869) | **111.77** → **201.01** (+79.846) | **125.95** → **206.04** (+63.591) | 59.589 → **102.08** (+71.301) | 66.726 → **104.84** (+57.122) | 79.373 → **107.78** (+35.792) |
| `ff/1.200V/125C` | **107.44** → **200.63** (+86.743) | **114.43** → **201.99** (+76.524) | **133.73** → **208.15** (+55.653) | 60.93 → **102.63** (+68.439) | 69.054 → **104.76** (+51.703) | 86.399 → **109** (+26.153) |
| `ff/1.320V/-40C` | **102.3** → **197.98** (+93.527) | **107.78** → **199.32** (+84.93) | **120.72** → **204.42** (+69.327) | 57.035 → **101.38** (+77.756) | 63.831 → **102.85** (+61.121) | 74.639 → **106.72** (+42.986) |
| `ff/1.320V/27C` | **104.14** → **198.67** (+90.775) | **110.26** → **200.05** (+81.441) | **125.48** → **205.56** (+63.817) | 58.697 → **101.85** (+73.52) | 66.406 → **103.36** (+55.646) | 79.192 → **107.59** (+35.858) |
| `ff/1.320V/125C` | **105.8** → **199.74** (+88.795) | **112.73** → **200.99** (+78.29) | **133.26** → **207.67** (+55.836) | 59.905 → **102.37** (+70.893) | 68.226 → **104.51** (+53.179) | 86.225 → **108.81** (+26.192) |
| `sf/1.080V/-40C` | **105.62** → **200.24** (+89.595) | **111.1** → **201.8** (+81.649) | **122.15** → **206** (+68.649) | 58.755 → **101.93** (+73.477) | 64.861 → **114.72** (+76.867) | 74.8 → **106.96** (+42.999) |
| `sf/1.080V/27C` | **107.72** → **201.05** (+86.646) | **113.79** → **202.58** (+78.034) | **126.94** → **207.18** (+63.217) | 60.642 → **102.47** (+68.972) | 67.22 → **112.71** (+67.667) | 79.336 → **107.81** (+35.886) |
| `sf/1.080V/125C` | **109.79** → **202.33** (+84.289) | **116.7** → **203.66** (+74.508) | **134.76** → **209.34** (+55.351) | 62.179 → **103.1** (+65.814) | 69.651 → **105.51** (+51.485) | 86.359 → **109.01** (+26.229) |
| `sf/1.200V/-40C` | **104.1** → **199.36** (+91.509) | **109.64** → **200.85** (+83.192) | **121.67** → **205.51** (+68.911) | 57.887 → **101.71** (+75.699) | 64.086 → **112.66** (+75.798) | 74.631 → **106.78** (+43.073) |
| `sf/1.200V/27C` | **106.1** → **200.15** (+88.642) | **112.23** → **201.62** (+79.647) | **126.46** → **206.7** (+63.445) | 59.672 → **102.23** (+71.318) | 66.389 → **106.92** (+61.05) | 79.176 → **107.63** (+35.938) |
| `sf/1.200V/125C` | **108.01** → **201.38** (+86.448) | **114.92** → **202.63** (+76.318) | **134.28** → **208.86** (+55.536) | 61.055 → **102.83** (+68.421) | 68.705 → **104.8** (+52.54) | 86.206 → **108.84** (+26.26) |
| `sf/1.320V/-40C` | **102.7** → **198.54** (+93.325) | **108.24** → **199.92** (+84.701) | **121.22** → **205.05** (+69.158) | 57.085 → **101.5** (+77.803) | 63.486 → **105.65** (+66.416) | 74.458 → **106.59** (+43.152) |
| `sf/1.320V/27C` | **104.6** → **199.3** (+90.531) | **110.74** → **200.68** (+81.217) | **126.01** → **206.23** (+63.661) | 58.781 → **102** (+73.533) | 65.885 → **104.02** (+57.879) | 79.01 → **107.45** (+35.995) |
| `sf/1.320V/125C` | **106.38** → **200.5** (+88.48) | **113.24** → **201.65** (+78.062) | **133.83** → **208.39** (+55.712) | 60.034 → **102.58** (+70.865) | 67.841 → **104.46** (+53.979) | 86.047 → **108.67** (+26.292) |
| `fs/1.080V/-40C` | **105.84** → **200.45** (+89.389) | **111.17** → **201.88** (+81.604) | **122.03** → **205.92** (+68.746) | 58.717 → **101.84** (+73.441) | 65.149 → **111.22** (+70.719) | 74.937 → **107.05** (+42.858) |
| `fs/1.080V/27C` | **107.9** → **201.21** (+86.478) | **113.86** → **202.66** (+77.988) | **126.88** → **207.16** (+63.276) | 60.582 → **102.36** (+68.955) | 67.449 → **114.61** (+69.918) | 79.471 → **107.9** (+35.767) |
| `fs/1.080V/125C` | **109.88** → **202.38** (+84.181) | **116.78** → **203.74** (+74.464) | **134.8** → **209.44** (+55.376) | 62.089 → **102.95** (+65.819) | 69.785 → **106.98** (+53.3) | 86.488 → **109.1** (+26.139) |
| `fs/1.200V/-40C` | **104.34** → **199.58** (+91.283) | **109.72** → **200.94** (+83.141) | **121.54** → **205.42** (+69.017) | 57.848 → **101.62** (+75.662) | 64.312 → **114.09** (+77.402) | 74.754 → **106.85** (+42.941) |
| `fs/1.200V/27C` | **106.3** → **200.32** (+88.456) | **112.31** → **201.71** (+79.597) | **126.39** → **206.67** (+63.512) | 59.611 → **102.11** (+71.302) | 66.522 → **111.9** (+68.208) | 79.298 → **107.71** (+35.827) |
| `fs/1.200V/125C` | **108.12** → **201.45** (+86.325) | **115** → **202.72** (+76.269) | **134.32** → **208.95** (+55.567) | 60.963 → **102.68** (+68.431) | 68.894 → **104.96** (+52.348) | 86.323 → **108.92** (+26.174) |
| `fs/1.320V/-40C` | **102.94** → **198.76** (+93.081) | **108.32** → **200.01** (+84.645) | **121.08** → **204.95** (+69.272) | 57.046 → **101.41** (+77.767) | 63.543 → **110.14** (+73.33) | 74.571 → **106.66** (+43.027) |
| `fs/1.320V/27C` | **104.81** → **199.48** (+90.33) | **110.82** → **200.77** (+81.162) | **125.94** → **206.2** (+63.735) | 58.72 → **101.89** (+73.519) | 65.917 → **104.69** (+58.815) | 79.122 → **107.52** (+35.888) |
| `fs/1.320V/125C` | **106.49** → **200.58** (+88.344) | **113.33** → **201.74** (+78.01) | **133.86** → **208.48** (+55.747) | 59.94 → **102.43** (+70.881) | 68.08 → **104.49** (+53.483) | 86.155 → **108.74** (+26.21) |

### Receiver input thresholds (T-11; RX leg)

| Corner | Threshold, rising (frac) | Threshold, falling (frac) | VDDIO at the crossing (V) | Hysteresis (mV) |
|---|---|---|---|---|
| `tt/1.080V/-40C` | 0.49878 → 0.49877 (-0.004) | 0.49878 → 0.49877 (-0.004) | 1.08 → 1.08 (+0) | 0.000648 → 0.000648 (+0) |
| `tt/1.080V/27C` | 0.49994 → 0.49992 (-0.004) | 0.49994 → 0.49992 (-0.004) | 1.08 → 1.08 (+0) | 0.000108 → 0.000108 (+0) |
| `tt/1.080V/125C` | 0.50339 → 0.50338 (-0.004) | 0.50339 → 0.50337 (-0.004) | 1.08 → 1.08 (+0) | 0.000756 → 0.000864 (+14.286) |
| `tt/1.200V/-40C` | 0.49991 → 0.49988 (-0.004) | 0.49991 → 0.49988 (-0.004) | 1.2 → 1.2 (+0) | 0.00024 → 0.00024 (+0) |
| `tt/1.200V/27C` | 0.50131 → 0.50129 (-0.004) | 0.50131 → 0.50129 (-0.004) | 1.2 → 1.2 (+0) | 0.00084 → 0.00072 (-14.286) |
| `tt/1.200V/125C` | 0.5049 → 0.50488 (-0.004) | 0.5049 → 0.50488 (-0.004) | 1.2 → 1.2 (+0) | 0 → 0 (+0) |
| `tt/1.320V/-40C` | 0.50102 → 0.50099 (-0.005) | 0.50102 → 0.50099 (-0.005) | 1.32 → 1.32 (+0) | 0 → 0 (+0) |
| `tt/1.320V/27C` | 0.50258 → 0.50256 (-0.005) | 0.50258 → 0.50256 (-0.005) | 1.32 → 1.32 (+0) | 0 → 0 (+0) |
| `tt/1.320V/125C` | 0.50625 → 0.50623 (-0.004) | 0.50625 → 0.50623 (-0.004) | 1.32 → 1.32 (+0) | 0.000264 → 0.000396 (+50) |
| `ss/1.080V/-40C` | 0.49903 → 0.49901 (-0.003) | 0.49903 → 0.49901 (-0.003) | 1.08 → 1.08 (+0) | 0.000108 → 0.000108 (+0) |
| `ss/1.080V/27C` | 0.49971 → 0.49969 (-0.003) | 0.49971 → 0.49969 (-0.003) | 1.08 → 1.08 (+0) | 0.000972 → 0.00108 (+11.111) |
| `ss/1.080V/125C` | 0.5024 → 0.50238 (-0.003) | 0.5024 → 0.50238 (-0.003) | 1.08 → 1.08 (+0) | 0.000756 → 0.000756 (+0) |
| `ss/1.200V/-40C` | 0.49994 → 0.49992 (-0.003) | 0.49994 → 0.49992 (-0.003) | 1.2 → 1.2 (+0) | 0.00084 → 0.00096 (+14.286) |
| `ss/1.200V/27C` | 0.50088 → 0.50087 (-0.003) | 0.50088 → 0.50087 (-0.003) | 1.2 → 1.2 (+0) | 0.00036 → 0.00036 (+0) |
| `ss/1.200V/125C` | 0.50378 → 0.50376 (-0.003) | 0.50378 → 0.50376 (-0.003) | 1.2 → 1.2 (+0) | 0 → 0 (+0) |
| `ss/1.320V/-40C` | 0.50087 → 0.50085 (-0.004) | 0.50087 → 0.50085 (-0.004) | 1.32 → 1.32 (+0) | 0.00066 → 0.00066 (+0) |
| `ss/1.320V/27C` | 0.50202 → 0.502 (-0.004) | 0.50202 → 0.502 (-0.004) | 1.32 → 1.32 (+0) | 0.000132 → 0.000132 (+0) |
| `ss/1.320V/125C` | 0.50504 → 0.50502 (-0.004) | 0.50504 → 0.50502 (-0.004) | 1.32 → 1.32 (+0) | 0 → 0 (+0) |
| `ff/1.080V/-40C` | 0.49922 → 0.4992 (-0.005) | 0.49922 → 0.4992 (-0.005) | 1.08 → 1.08 (+0) | 0.000432 → 0.000324 (-25) |
| `ff/1.080V/27C` | 0.50088 → 0.50086 (-0.005) | 0.50088 → 0.50086 (-0.005) | 1.08 → 1.08 (+0) | 0.000108 → 0 (-100) |
| `ff/1.080V/125C` | 0.50518 → 0.50516 (-0.004) | 0.50518 → 0.50516 (-0.004) | 1.08 → 1.08 (+0) | 0.000648 → 0.00054 (-16.667) |
| `ff/1.200V/-40C` | 0.50056 → 0.50053 (-0.005) | 0.50056 → 0.50053 (-0.005) | 1.2 → 1.2 (+0) | 0 → 0.00012 (+0) |
| `ff/1.200V/27C` | 0.50242 → 0.50239 (-0.005) | 0.50242 → 0.50239 (-0.005) | 1.2 → 1.2 (+0) | 0.00108 → 0.00096 (-11.111) |
| `ff/1.200V/125C` | 0.50675 → 0.50673 (-0.005) | 0.50675 → 0.50672 (-0.005) | 1.2 → 1.2 (+0) | 0.00084 → 0.00084 (+0) |
| `ff/1.320V/-40C` | 0.50181 → 0.50178 (-0.006) | 0.50181 → 0.50178 (-0.006) | 1.32 → 1.32 (+0) | 0.00066 → 0.000924 (+40) |
| `ff/1.320V/27C` | 0.50381 → 0.50378 (-0.006) | 0.50381 → 0.50378 (-0.006) | 1.32 → 1.32 (+0) | 0.000528 → 0.000528 (+0) |
| `ff/1.320V/125C` | 0.50813 → 0.50811 (-0.005) | 0.50813 → 0.50811 (-0.005) | 1.32 → 1.32 (+0) | 0.000792 → 0.00066 (-16.667) |
| `sf/1.080V/-40C` | 0.4996 → 0.49959 (-0.003) | 0.4996 → 0.49959 (-0.003) | 1.08 → 1.08 (+0) | 0.000432 → 0.000108 (-75) |
| `sf/1.080V/27C` | 0.50069 → 0.50067 (-0.003) | 0.50069 → 0.50067 (-0.003) | 1.08 → 1.08 (+0) | 0.000108 → 0 (-100) |
| `sf/1.080V/125C` | 0.50396 → 0.50394 (-0.003) | 0.50396 → 0.50394 (-0.003) | 1.08 → 1.08 (+0) | 0 → 0 (+0) |
| `sf/1.200V/-40C` | 0.50063 → 0.50061 (-0.004) | 0.50063 → 0.50061 (-0.004) | 1.2 → 1.2 (+0) | 0.00144 → 0 (-100) |
| `sf/1.200V/27C` | 0.50194 → 0.50192 (-0.004) | 0.50194 → 0.50192 (-0.004) | 1.2 → 1.2 (+0) | 0.00012 → 0.00012 (+0) |
| `sf/1.200V/125C` | 0.50532 → 0.5053 (-0.004) | 0.50532 → 0.5053 (-0.004) | 1.2 → 1.2 (+0) | 0.0006 → 0.0006 (+0) |
| `sf/1.320V/-40C` | 0.50165 → 0.50162 (-0.004) | 0.50165 → 0.50162 (-0.004) | 1.32 → 1.32 (+0) | 0 → 0 (+0) |
| `sf/1.320V/27C` | 0.50311 → 0.50308 (-0.004) | 0.50311 → 0.50308 (-0.004) | 1.32 → 1.32 (+0) | 0.000396 → 0.000396 (+0) |
| `sf/1.320V/125C` | 0.50652 → 0.5065 (-0.004) | 0.50652 → 0.5065 (-0.004) | 1.32 → 1.32 (+0) | 0.001584 → 0.003168 (+100) |
| `fs/1.080V/-40C` | 0.49817 → 0.49815 (-0.004) | 0.49817 → 0.49815 (-0.004) | 1.08 → 1.08 (+0) | 0.000216 → 0.000216 (+0) |
| `fs/1.080V/27C` | 0.49938 → 0.49936 (-0.004) | 0.49938 → 0.49936 (-0.004) | 1.08 → 1.08 (+0) | 0.000972 → 0.00108 (+11.111) |
| `fs/1.080V/125C` | 0.50306 → 0.50304 (-0.004) | 0.50306 → 0.50304 (-0.004) | 1.08 → 1.08 (+0) | 0.000216 → 0.000216 (+0) |
| `fs/1.200V/-40C` | 0.4994 → 0.49938 (-0.005) | 0.4994 → 0.49938 (-0.005) | 1.2 → 1.2 (+0) | 0 → 0.00012 (+0) |
| `fs/1.200V/27C` | 0.50087 → 0.50085 (-0.005) | 0.50087 → 0.50085 (-0.005) | 1.2 → 1.2 (+0) | 0.00012 → 0.00012 (+0) |
| `fs/1.200V/125C` | 0.50472 → 0.5047 (-0.004) | 0.50472 → 0.5047 (-0.004) | 1.2 → 1.2 (+0) | 0.0006 → 0.0006 (+0) |
| `fs/1.320V/-40C` | 0.5006 → 0.50058 (-0.005) | 0.5006 → 0.50058 (-0.005) | 1.32 → 1.32 (+0) | 0.000132 → 0 (-100) |
| `fs/1.320V/27C` | 0.50228 → 0.50225 (-0.005) | 0.50228 → 0.50225 (-0.005) | 1.32 → 1.32 (+0) | 0.000792 → 0.000528 (-33.333) |
| `fs/1.320V/125C` | 0.50622 → 0.5062 (-0.005) | 0.50622 → 0.5062 (-0.005) | 1.32 → 1.32 (+0) | 0.001188 → 0.001056 (-11.111) |

### Drive levels and output resistance, clock TX pair (T-06, T-08; clock TX leg)

| Corner | CLK VOH droop at 1 mA (V) | CLKB VOL at 1 mA (V) | CLK pull-up resistance (ohm) | CLKB pull-down resistance (ohm) | CLKB VOH droop at 1 mA (V) | CLK VOL at 1 mA (V) | CLKB pull-up resistance (ohm) | CLK pull-down resistance (ohm) |
|---|---|---|---|---|---|---|---|---|
| `tt/1.080V/-40C` | 0.05934 → 0.061689 (+3.959) | 0.057568 → 0.060632 (+5.323) | 59.34 → 61.689 (+3.959) | 57.568 → 60.632 (+5.323) | 0.05934 → 0.061689 (+3.959) | 0.057568 → 0.060632 (+5.323) | 59.34 → 61.689 (+3.959) | 57.568 → 60.632 (+5.323) |
| `tt/1.080V/27C` | 0.062023 → 0.064372 (+3.788) | 0.059586 → 0.06265 (+5.142) | 62.023 → 64.372 (+3.788) | 59.586 → 62.65 (+5.142) | 0.062023 → 0.064372 (+3.788) | 0.059586 → 0.06265 (+5.142) | 62.023 → 64.372 (+3.788) | 59.586 → 62.65 (+5.142) |
| `tt/1.080V/125C` | 0.064512 → 0.066861 (+3.642) | 0.066633 → 0.069697 (+4.599) | 64.512 → 66.861 (+3.642) | 66.633 → 69.697 (+4.599) | 0.064512 → 0.066861 (+3.642) | 0.066633 → 0.069697 (+4.599) | 64.512 → 66.861 (+3.642) | 66.633 → 69.697 (+4.599) |
| `tt/1.200V/-40C` | 0.05363 → 0.055979 (+4.38) | 0.050266 → 0.053329 (+6.093) | 53.63 → 55.979 (+4.38) | 50.266 → 53.329 (+6.093) | 0.05363 → 0.055979 (+4.38) | 0.050266 → 0.053329 (+6.093) | 53.63 → 55.979 (+4.38) | 50.266 → 53.329 (+6.093) |
| `tt/1.200V/27C` | 0.056262 → 0.058611 (+4.175) | 0.052699 → 0.055761 (+5.811) | 56.262 → 58.611 (+4.175) | 52.699 → 55.761 (+5.811) | 0.056262 → 0.058611 (+4.175) | 0.052699 → 0.055761 (+5.811) | 56.262 → 58.611 (+4.175) | 52.699 → 55.761 (+5.811) |
| `tt/1.200V/125C` | 0.059048 → 0.061397 (+3.978) | 0.059344 → 0.062407 (+5.162) | 59.048 → 61.397 (+3.978) | 59.344 → 62.407 (+5.162) | 0.059048 → 0.061397 (+3.978) | 0.059344 → 0.062407 (+5.162) | 59.048 → 61.397 (+3.978) | 59.344 → 62.407 (+5.162) |
| `tt/1.320V/-40C` | 0.049909 → 0.052258 (+4.706) | 0.045903 → 0.048965 (+6.67) | 49.909 → 52.258 (+4.706) | 45.903 → 48.965 (+6.67) | 0.049909 → 0.052258 (+4.706) | 0.045903 → 0.048965 (+6.67) | 49.909 → 52.258 (+4.706) | 45.903 → 48.965 (+6.67) |
| `tt/1.320V/27C` | 0.052419 → 0.054768 (+4.481) | 0.048438 → 0.0515 (+6.321) | 52.419 → 54.768 (+4.481) | 48.438 → 51.5 (+6.321) | 0.052419 → 0.054768 (+4.481) | 0.048438 → 0.0515 (+6.321) | 52.419 → 54.768 (+4.481) | 48.438 → 51.5 (+6.321) |
| `tt/1.320V/125C` | 0.055255 → 0.057604 (+4.251) | 0.054604 → 0.057667 (+5.608) | 55.255 → 57.604 (+4.251) | 54.604 → 57.667 (+5.608) | 0.055255 → 0.057604 (+4.251) | 0.054604 → 0.057667 (+5.608) | 55.255 → 57.604 (+4.251) | 54.604 → 57.667 (+5.608) |
| `ss/1.080V/-40C` | 0.068397 → 0.070747 (+3.435) | 0.062908 → 0.065973 (+4.872) | 68.397 → 70.747 (+3.435) | 62.908 → 65.973 (+4.872) | 0.068397 → 0.070747 (+3.435) | 0.062908 → 0.065973 (+4.872) | 68.397 → 70.747 (+3.435) | 62.908 → 65.973 (+4.872) |
| `ss/1.080V/27C` | 0.071997 → 0.074347 (+3.264) | 0.065072 → 0.068137 (+4.71) | 71.997 → 74.347 (+3.264) | 65.072 → 68.137 (+4.71) | 0.071997 → 0.074347 (+3.264) | 0.065072 → 0.068137 (+4.71) | 71.997 → 74.347 (+3.264) | 65.072 → 68.137 (+4.71) |
| `ss/1.080V/125C` | 0.075102 → 0.077451 (+3.129) | 0.072746 → 0.075811 (+4.213) | 75.102 → 77.451 (+3.129) | 72.746 → 75.811 (+4.213) | 0.075102 → 0.077451 (+3.129) | 0.072746 → 0.075811 (+4.213) | 75.102 → 77.451 (+3.129) | 72.746 → 75.811 (+4.213) |
| `ss/1.200V/-40C` | 0.060469 → 0.062818 (+3.885) | 0.053508 → 0.056571 (+5.725) | 60.469 → 62.818 (+3.885) | 53.508 → 56.571 (+5.725) | 0.060469 → 0.062818 (+3.885) | 0.053508 → 0.056571 (+5.725) | 60.469 → 62.818 (+3.885) | 53.508 → 56.571 (+5.725) |
| `ss/1.200V/27C` | 0.063936 → 0.066285 (+3.674) | 0.056138 → 0.059201 (+5.456) | 63.936 → 66.285 (+3.674) | 56.138 → 59.201 (+5.456) | 0.063936 → 0.066285 (+3.674) | 0.056138 → 0.059201 (+5.456) | 63.936 → 66.285 (+3.674) | 56.138 → 59.201 (+5.456) |
| `ss/1.200V/125C` | 0.067492 → 0.069841 (+3.481) | 0.063337 → 0.0664 (+4.836) | 67.492 → 69.841 (+3.481) | 63.337 → 66.4 (+4.836) | 0.067492 → 0.069841 (+3.481) | 0.063337 → 0.0664 (+4.836) | 67.492 → 69.841 (+3.481) | 63.337 → 66.4 (+4.836) |
| `ss/1.320V/-40C` | 0.055575 → 0.057923 (+4.226) | 0.048158 → 0.05122 (+6.359) | 55.575 → 57.923 (+4.226) | 48.158 → 51.22 (+6.359) | 0.055575 → 0.057923 (+4.226) | 0.048158 → 0.05122 (+6.359) | 55.575 → 57.923 (+4.226) | 48.158 → 51.22 (+6.359) |
| `ss/1.320V/27C` | 0.058826 → 0.061175 (+3.993) | 0.05087 → 0.053932 (+6.02) | 58.826 → 61.175 (+3.993) | 50.87 → 53.932 (+6.02) | 0.058826 → 0.061175 (+3.993) | 0.05087 → 0.053932 (+6.02) | 58.826 → 61.175 (+3.993) | 50.87 → 53.932 (+6.02) |
| `ss/1.320V/125C` | 0.062437 → 0.064786 (+3.762) | 0.057487 → 0.060549 (+5.327) | 62.437 → 64.786 (+3.762) | 57.487 → 60.549 (+5.327) | 0.062437 → 0.064786 (+3.762) | 0.057487 → 0.060549 (+5.327) | 62.437 → 64.786 (+3.762) | 57.487 → 60.549 (+5.327) |
| `ff/1.080V/-40C` | 0.049829 → 0.052178 (+4.714) | 0.053185 → 0.056248 (+5.759) | 49.829 → 52.178 (+4.714) | 53.185 → 56.248 (+5.759) | 0.049829 → 0.052178 (+4.714) | 0.053185 → 0.056248 (+5.759) | 49.829 → 52.178 (+4.714) | 53.185 → 56.248 (+5.759) |
| `ff/1.080V/27C` | 0.051647 → 0.053996 (+4.548) | 0.055673 → 0.058736 (+5.502) | 51.647 → 53.996 (+4.548) | 55.673 → 58.736 (+5.502) | 0.051647 → 0.053996 (+4.548) | 0.055673 → 0.058736 (+5.502) | 51.647 → 53.996 (+4.548) | 55.673 → 58.736 (+5.502) |
| `ff/1.080V/125C` | 0.053395 → 0.055745 (+4.4) | 0.062721 → 0.065786 (+4.887) | 53.395 → 55.745 (+4.4) | 62.721 → 65.786 (+4.887) | 0.053395 → 0.055745 (+4.4) | 0.062721 → 0.065786 (+4.887) | 53.395 → 55.745 (+4.4) | 62.721 → 65.786 (+4.887) |
| `ff/1.200V/-40C` | 0.045665 → 0.048014 (+5.144) | 0.047762 → 0.050824 (+6.411) | 45.665 → 48.014 (+5.144) | 47.762 → 50.824 (+6.411) | 0.045665 → 0.048014 (+5.144) | 0.047762 → 0.050824 (+6.411) | 45.665 → 48.014 (+5.144) | 47.762 → 50.824 (+6.411) |
| `ff/1.200V/27C` | 0.047472 → 0.049821 (+4.948) | 0.050467 → 0.053529 (+6.068) | 47.472 → 49.821 (+4.948) | 50.467 → 53.529 (+6.068) | 0.047472 → 0.049821 (+4.948) | 0.050467 → 0.053529 (+6.068) | 47.472 → 49.821 (+4.948) | 50.467 → 53.529 (+6.068) |
| `ff/1.200V/125C` | 0.04943 → 0.051779 (+4.753) | 0.057062 → 0.060126 (+5.37) | 49.43 → 51.779 (+4.753) | 57.062 → 60.126 (+5.37) | 0.04943 → 0.051779 (+4.753) | 0.057062 → 0.060126 (+5.37) | 49.43 → 51.779 (+4.753) | 57.062 → 60.126 (+5.37) |
| `ff/1.320V/-40C` | 0.042863 → 0.045211 (+5.479) | 0.044377 → 0.047439 (+6.899) | 42.863 → 45.211 (+5.479) | 44.377 → 47.439 (+6.899) | 0.042863 → 0.045211 (+5.479) | 0.044377 → 0.047439 (+6.899) | 42.863 → 45.211 (+5.479) | 44.377 → 47.439 (+6.899) |
| `ff/1.320V/27C` | 0.044603 → 0.046952 (+5.266) | 0.047112 → 0.050174 (+6.499) | 44.603 → 46.952 (+5.266) | 47.112 → 50.174 (+6.499) | 0.044603 → 0.046952 (+5.266) | 0.047112 → 0.050174 (+6.499) | 44.603 → 46.952 (+5.266) | 47.112 → 50.174 (+6.499) |
| `ff/1.320V/125C` | 0.046608 → 0.048958 (+5.041) | 0.053245 → 0.056309 (+5.755) | 46.608 → 48.958 (+5.041) | 53.245 → 56.309 (+5.755) | 0.046608 → 0.048958 (+5.041) | 0.053245 → 0.056309 (+5.755) | 46.608 → 48.958 (+5.041) | 53.245 → 56.309 (+5.755) |
| `sf/1.080V/-40C` | 0.055067 → 0.057416 (+4.266) | 0.05947 → 0.062535 (+5.153) | 55.067 → 57.416 (+4.266) | 59.47 → 62.535 (+5.153) | 0.055067 → 0.057416 (+4.266) | 0.05947 → 0.062535 (+5.153) | 55.067 → 57.416 (+4.266) | 59.47 → 62.535 (+5.153) |
| `sf/1.080V/27C` | 0.057312 → 0.059661 (+4.099) | 0.06153 → 0.064595 (+4.98) | 57.312 → 59.661 (+4.099) | 61.53 → 64.595 (+4.98) | 0.057312 → 0.059661 (+4.099) | 0.06153 → 0.064595 (+4.98) | 57.312 → 59.661 (+4.099) | 61.53 → 64.595 (+4.98) |
| `sf/1.080V/125C` | 0.059438 → 0.061787 (+3.952) | 0.068866 → 0.071931 (+4.451) | 59.438 → 61.787 (+3.952) | 68.866 → 71.931 (+4.451) | 0.059438 → 0.061787 (+3.952) | 0.068866 → 0.071931 (+4.451) | 59.438 → 61.787 (+3.952) | 68.866 → 71.931 (+4.451) |
| `sf/1.200V/-40C` | 0.050194 → 0.052542 (+4.68) | 0.051198 → 0.054261 (+5.982) | 50.194 → 52.542 (+4.68) | 51.198 → 54.261 (+5.982) | 0.050194 → 0.052542 (+4.68) | 0.051198 → 0.054261 (+5.982) | 50.194 → 52.542 (+4.68) | 51.198 → 54.261 (+5.982) |
| `sf/1.200V/27C` | 0.05241 → 0.054759 (+4.482) | 0.053706 → 0.056769 (+5.703) | 52.41 → 54.759 (+4.482) | 53.706 → 56.769 (+5.703) | 0.05241 → 0.054759 (+4.482) | 0.053706 → 0.056769 (+5.703) | 52.41 → 54.759 (+4.482) | 53.706 → 56.769 (+5.703) |
| `sf/1.200V/125C` | 0.054783 → 0.057132 (+4.288) | 0.060608 → 0.063672 (+5.055) | 54.783 → 57.132 (+4.288) | 60.608 → 63.672 (+5.055) | 0.054783 → 0.057132 (+4.288) | 0.060608 → 0.063672 (+5.055) | 54.783 → 57.132 (+4.288) | 60.608 → 63.672 (+5.055) |
| `sf/1.320V/-40C` | 0.046961 → 0.04931 (+5.001) | 0.046369 → 0.049431 (+6.604) | 46.961 → 49.31 (+5.001) | 46.369 → 49.431 (+6.604) | 0.046961 → 0.04931 (+5.001) | 0.046369 → 0.049431 (+6.604) | 46.961 → 49.31 (+5.001) | 46.369 → 49.431 (+6.604) |
| `sf/1.320V/27C` | 0.049086 → 0.051435 (+4.785) | 0.048973 → 0.052035 (+6.253) | 49.086 → 51.435 (+4.785) | 48.973 → 52.035 (+6.253) | 0.049086 → 0.051435 (+4.785) | 0.048973 → 0.052035 (+6.253) | 49.086 → 51.435 (+4.785) | 48.973 → 52.035 (+6.253) |
| `sf/1.320V/125C` | 0.051507 → 0.053856 (+4.56) | 0.055351 → 0.058415 (+5.534) | 51.507 → 53.856 (+4.56) | 55.351 → 58.415 (+5.534) | 0.051507 → 0.053856 (+4.56) | 0.055351 → 0.058415 (+5.534) | 51.507 → 53.856 (+4.56) | 55.351 → 58.415 (+5.534) |
| `fs/1.080V/-40C` | 0.062991 → 0.06534 (+3.73) | 0.055846 → 0.058909 (+5.486) | 62.991 → 65.34 (+3.73) | 55.846 → 58.909 (+5.486) | 0.062991 → 0.06534 (+3.73) | 0.055846 → 0.058909 (+5.486) | 62.991 → 65.34 (+3.73) | 55.846 → 58.909 (+5.486) |
| `fs/1.080V/27C` | 0.066104 → 0.068454 (+3.554) | 0.058121 → 0.061185 (+5.271) | 66.104 → 68.454 (+3.554) | 58.121 → 61.185 (+5.271) | 0.066104 → 0.068454 (+3.554) | 0.058121 → 0.061185 (+5.271) | 66.104 → 68.454 (+3.554) | 58.121 → 61.185 (+5.271) |
| `fs/1.080V/125C` | 0.0689 → 0.07125 (+3.41) | 0.065166 → 0.068229 (+4.701) | 68.9 → 71.25 (+3.41) | 65.166 → 68.229 (+4.701) | 0.0689 → 0.07125 (+3.41) | 0.065166 → 0.068229 (+4.701) | 68.9 → 71.25 (+3.41) | 65.166 → 68.229 (+4.701) |
| `fs/1.200V/-40C` | 0.056283 → 0.058632 (+4.174) | 0.04957 → 0.052633 (+6.178) | 56.283 → 58.632 (+4.174) | 49.57 → 52.633 (+6.178) | 0.056283 → 0.058632 (+4.174) | 0.04957 → 0.052633 (+6.178) | 56.283 → 58.632 (+4.174) | 49.57 → 52.633 (+6.178) |
| `fs/1.200V/27C` | 0.059311 → 0.06166 (+3.961) | 0.05215 → 0.055213 (+5.872) | 59.311 → 61.66 (+3.961) | 52.15 → 55.213 (+5.872) | 0.059311 → 0.06166 (+3.961) | 0.05215 → 0.055213 (+5.872) | 59.311 → 61.66 (+3.961) | 52.15 → 55.213 (+5.872) |
| `fs/1.200V/125C` | 0.062468 → 0.064818 (+3.761) | 0.05876 → 0.061823 (+5.212) | 62.468 → 64.818 (+3.761) | 58.76 → 61.823 (+5.212) | 0.062468 → 0.064818 (+3.761) | 0.05876 → 0.061823 (+5.212) | 62.468 → 64.818 (+3.761) | 58.76 → 61.823 (+5.212) |
| `fs/1.320V/-40C` | 0.05202 → 0.054369 (+4.515) | 0.045734 → 0.048796 (+6.695) | 52.02 → 54.369 (+4.515) | 45.734 → 48.796 (+6.695) | 0.05202 → 0.054369 (+4.515) | 0.045734 → 0.048796 (+6.695) | 52.02 → 54.369 (+4.515) | 45.734 → 48.796 (+6.695) |
| `fs/1.320V/27C` | 0.054884 → 0.057233 (+4.28) | 0.048376 → 0.051438 (+6.329) | 54.884 → 57.233 (+4.28) | 48.376 → 51.438 (+6.329) | 0.054884 → 0.057233 (+4.28) | 0.048376 → 0.051438 (+6.329) | 54.884 → 57.233 (+4.28) | 48.376 → 51.438 (+6.329) |
| `fs/1.320V/125C` | 0.058094 → 0.060443 (+4.044) | 0.054514 → 0.057576 (+5.617) | 58.094 → 60.443 (+4.044) | 54.514 → 57.576 (+5.617) | 0.058094 → 0.060443 (+4.044) | 0.054514 → 0.057576 (+5.617) | 58.094 → 60.443 (+4.044) | 54.514 → 57.576 (+5.617) |

Each cell is `schematic → extracted (delta %)` and **bold** marks a side that misses its own limit. `delta %` is `klt pex`'s `100 (extracted − schematic) / |schematic|`, so it is noise where the schematic value is near zero (leakage at pA levels, the µV hysteresis). The complete rows, limits and per-side statuses are in the reports' `delta[]`; the TX pin's T-24 is supplementary to the receiver pin's.
<!-- /delta-tables -->

### Superseded pin-leg baseline (`records/20261210T210852Z/`, pre-DR-0040 stream `d44ff0ab…`; history)

<!-- delta-tables:layout/pex/records/20261210T210852Z -->
Source: `layout/pex/records/20261210T210852Z/` (`aib_io_tx.pex.report.json`, `aib_io_rx.pex.report.json`), klt 0.10.0, input `d44ff0ab…`. Derived from the record's `delta[]` by `python3 -I layout/pex/delta_tables.py layout/pex/records/20261210T210852Z`; CI fails when this block differs from what that prints.

### TX leg (`aib_io_tx`) summary

630 delta rows over 45 corners: 492 pass, 138 fail, 0 error on the extracted side; `schematic_failed` is 135.

| Row | Measurement | Limit | Pass | Fail | Error | Schematic min … max | Extracted min … max | Δ min … max | Binding corner (extracted) |
|---|---|---|---:|---:|---:|---|---|---|---|
| T-06 | `drv_nl.t06_voh_droop_v` | ≤ 0.1 V | 45 | 0 | 0 | 2.9067e-9 … 1.5485e-5 | 3.0416e-9 … 1.8286e-5 | +3.774 … +18.083 | ff/1.320V/125C (1.8286e-5 V) |
| T-06 | `drv_nl.t06_vol_v` | ≤ 0.1 V | 45 | 0 | 0 | 1.6083e-9 … 4.4438e-5 | 2.0021e-9 … 5.3401e-5 | +1.711 … +24.481 | ff/1.320V/125C (5.3401e-5 V) |
| T-06 | `drv_ld.t06_voh_droop_v` | ≤ 0.1 V | 45 | 0 | 0 | 0.042863 … 0.075102 | 0.051258 … 0.083498 | +11.18 … +19.587 | ss/1.080V/125C (0.083498 V) |
| T-06 | `drv_ld.t06_vol_v` | ≤ 0.1 V | 45 | 0 | 0 | 0.044377 … 0.072746 | 0.055034 … 0.083405 | +14.653 … +24.015 | ss/1.080V/125C (0.083405 V) |
| T-07 | `lk_0.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 9.5437e-12 … 8.4197e-7 | 1.3921e-11 … 8.4186e-7 | -0.497 … +45.861 | ff/1.320V/125C (8.4186e-7 A) |
| T-07 | `lk_5.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 2.7503e-12 … 3.2076e-7 | 4.9254e-12 … 3.2065e-7 | -6.548 … +79.083 | ff/1.320V/125C (3.2065e-7 A) |
| T-07 | `lk_10.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 4.2809e-12 … 3.333e-7 | 4.3217e-12 … 3.3331e-7 | +0 … +1.017 | ff/1.320V/125C (3.3331e-7 A) |
| T-08 | `drv_ld.t08_rout_up_ohm` | 40 – 80 ohm | 43 | 2 | 0 | 42.863 … 75.102 | 51.258 … 83.498 | +11.18 … +19.587 | ss/1.080V/125C (**83.498** ohm) |
| T-08 | `drv_ld.t08_rout_dn_ohm` | 40 – 80 ohm | 44 | 1 | 0 | 44.377 … 72.746 | 55.034 … 83.406 | +14.653 … +24.015 | ss/1.080V/125C (**83.406** ohm) |
| T-24 | `cap_0.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 102.3 … 110.5 | 188.04 … 193.24 | +74.874 … +83.813 | ss/1.080V/125C (**193.24** fF) |
| T-24 | `cap_5.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 107.78 … 117.31 | 189.38 … 194.48 | +65.777 … +75.71 | ss/1.080V/125C (**194.48** fF) |
| T-24 | `cap_10.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 120.72 … 135.4 | 194.48 … 200.25 | +47.892 … +61.095 | ss/1.080V/125C (**200.25** fF) |
| T-28 | `pu_on.t28_rpu_ohm` | 10000 – 20000 ohm | 45 | 0 | 0 | 11681 … 15301 | 11696 … 15315 | +0.095 … +0.124 | ff/1.320V/-40C (11696 ohm) |
| T-28 | `pd_on.t28_rpd_ohm` | 10000 – 20000 ohm | 45 | 0 | 0 | 11573 … 14933 | 11592 … 14952 | +0.128 … +0.165 | ff/1.320V/-40C (11592 ohm) |

### RX leg (`aib_io_rx`) summary

450 delta rows over 45 corners: 315 pass, 135 fail, 0 error on the extracted side; `schematic_failed` is 0.

| Row | Measurement | Limit | Pass | Fail | Error | Schematic min … max | Extracted min … max | Δ min … max | Binding corner (extracted) |
|---|---|---|---:|---:|---:|---|---|---|---|
| T-07 | `lk_0.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 2.2521e-12 … 1.3038e-10 | 6.5717e-12 … 2.2147e-11 | -93.753 … +191.803 | ff/1.320V/125C (2.2147e-11 A) |
| T-07 | `lk_5.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 1.0109e-13 … 1.0626e-7 | 8.219e-13 … 1.0637e-7 | -55.464 … +2623.15 | ff/1.320V/125C (1.0637e-7 A) |
| T-07 | `lk_10.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 2.3441e-11 … 1.7141e-7 | 2.2988e-11 … 1.7137e-7 | -2.002 … -0.01 | ff/1.320V/125C (1.7137e-7 A) |
| T-11 | `t11_hyst_mv` | ≤ 60 mV | 45 | 0 | 0 | 0 … 0.001584 | 0 … 0.003168 | -100 … +100 | sf/1.320V/125C (0.003168 mV) |
| T-24 | `cap_0.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 57.035 … 62.233 | 101.38 … 103.17 | +65.78 … +77.803 | ss/1.080V/125C (**103.17** fF) |
| T-24 | `cap_5.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 63.402 … 69.953 | 102.85 … 116.23 | +50.427 … +81.131 | ss/1.200V/-40C (**116.23** fF) |
| T-24 | `cap_10.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 74.402 … 86.571 | 106.54 … 109.18 | +26.116 … +43.19 | ff/1.080V/125C (**109.18** fF) |
| — | `rx_up.vth_up` | — | 45 | 0 | 0 | 0.49817 … 0.50813 | 0.49815 … 0.50811 | -0.006 … -0.003 | — |
| — | `rx_up.vddio_v` | — | 45 | 0 | 0 | 1.08 … 1.32 | 1.08 … 1.32 | +0 … +0 | — |
| — | `rx_dn.vth_dn` | — | 45 | 0 | 0 | 0.49817 … 0.50813 | 0.49815 … 0.50811 | -0.006 … -0.003 | — |

### Drive levels and output resistance (T-06, T-08; TX leg)

| Corner | VOH droop, unloaded (V) | VOL, unloaded (V) | VOH droop at 1 mA (V) | VOL at 1 mA (V) | Output resistance, pull-up (ohm) | Output resistance, pull-down (ohm) |
|---|---|---|---|---|---|---|
| `tt/1.080V/-40C` | 9.1208e-9 → 9.6474e-9 (+5.774) | 7.7845e-9 → 8.76e-9 (+12.531) | 0.05934 → 0.067736 (+14.149) | 0.057568 → 0.068227 (+18.515) | 59.34 → 67.736 (+14.149) | 57.568 → 68.227 (+18.515) |
| `tt/1.080V/27C` | 8.243e-8 → 9.2609e-8 (+12.349) | 1.3947e-7 → 1.6419e-7 (+17.725) | 0.062023 → 0.070419 (+13.537) | 0.059586 → 0.070244 (+17.887) | 62.023 → 70.419 (+13.537) | 59.586 → 70.244 (+17.887) |
| `tt/1.080V/125C` | 4.4705e-6 → 5.0643e-6 (+13.283) | 8.6316e-6 → 1.0049e-5 (+16.421) | 0.064512 → 0.072909 (+13.016) | 0.066633 → 0.077292 (+15.997) | 64.512 → 72.909 (+13.016) | 66.633 → 77.292 (+15.997) |
| `tt/1.200V/-40C` | 1.1243e-8 → 1.1921e-8 (+6.029) | 1.0378e-8 → 1.1464e-8 (+10.469) | 0.05363 → 0.062026 (+15.655) | 0.050266 → 0.060924 (+21.202) | 53.63 → 62.026 (+15.655) | 50.266 → 60.924 (+21.202) |
| `tt/1.200V/27C` | 8.5592e-8 → 9.6797e-8 (+13.091) | 1.4445e-7 → 1.721e-7 (+19.142) | 0.056262 → 0.064658 (+14.923) | 0.052699 → 0.063356 (+20.224) | 56.262 → 64.658 (+14.923) | 52.699 → 63.356 (+20.224) |
| `tt/1.200V/125C` | 4.4412e-6 → 5.0798e-6 (+14.379) | 8.5099e-6 → 1.0058e-5 (+18.197) | 0.059048 → 0.067444 (+14.22) | 0.059344 → 0.070003 (+17.961) | 59.048 → 67.444 (+14.22) | 59.344 → 70.003 (+17.961) |
| `tt/1.320V/-40C` | 1.4028e-8 → 1.4908e-8 (+6.272) | 1.4839e-8 → 1.61e-8 (+8.495) | 0.049909 → 0.058305 (+16.822) | 0.045903 → 0.05656 (+23.216) | 49.909 → 58.305 (+16.822) | 45.903 → 56.56 (+23.216) |
| `tt/1.320V/27C` | 9.0933e-8 → 1.0324e-7 (+13.536) | 1.5751e-7 → 1.8863e-7 (+19.754) | 0.052419 → 0.060815 (+16.016) | 0.048438 → 0.059096 (+22.001) | 52.419 → 60.815 (+16.016) | 48.438 → 59.096 (+22.001) |
| `tt/1.320V/125C` | 4.4681e-6 → 5.1506e-6 (+15.274) | 8.6243e-6 → 1.0316e-5 (+19.618) | 0.055255 → 0.063651 (+15.196) | 0.054604 → 0.065263 (+19.52) | 55.255 → 63.651 (+15.196) | 54.604 → 65.263 (+19.52) |
| `ss/1.080V/-40C` | 2.9067e-9 → 3.0416e-9 (+4.638) | 1.6083e-9 → 2.0021e-9 (+24.481) | 0.068397 → 0.076794 (+12.276) | 0.062908 → 0.073567 (+16.944) | 68.397 → 76.794 (+12.276) | 62.908 → 73.567 (+16.944) |
| `ss/1.080V/27C` | 8.7093e-9 → 9.391e-9 (+7.828) | 1.0905e-8 → 1.2752e-8 (+16.942) | 0.071997 → 0.080394 (+11.662) | 0.065072 → 0.075731 (+16.38) | 71.997 → **80.394** (+11.662) | 65.072 → 75.731 (+16.38) |
| `ss/1.080V/125C` | 6.3844e-7 → 7.1169e-7 (+11.474) | 1.5286e-6 → 1.7537e-6 (+14.728) | 0.075102 → 0.083498 (+11.18) | 0.072746 → 0.083405 (+14.653) | 75.102 → **83.498** (+11.18) | 72.746 → **83.406** (+14.653) |
| `ss/1.200V/-40C` | 3.6276e-9 → 3.8019e-9 (+4.807) | 2.3055e-9 → 2.7164e-9 (+17.822) | 0.060469 → 0.068865 (+13.885) | 0.053508 → 0.064166 (+19.918) | 60.469 → 68.865 (+13.885) | 53.508 → 64.166 (+19.918) |
| `ss/1.200V/27C` | 9.9168e-9 → 1.0716e-8 (+8.056) | 1.221e-8 → 1.4297e-8 (+17.089) | 0.063936 → 0.072332 (+13.132) | 0.056138 → 0.066796 (+18.985) | 63.936 → 72.332 (+13.132) | 56.138 → 66.796 (+18.985) |
| `ss/1.200V/125C` | 6.2747e-7 → 7.0636e-7 (+12.572) | 1.4936e-6 → 1.7428e-6 (+16.687) | 0.067492 → 0.075888 (+12.44) | 0.063337 → 0.073995 (+16.828) | 67.492 → 75.888 (+12.44) | 63.337 → 73.995 (+16.828) |
| `ss/1.320V/-40C` | 4.603e-9 → 4.8406e-9 (+5.162) | 3.5968e-9 → 4.0697e-9 (+13.147) | 0.055575 → 0.06397 (+15.107) | 0.048158 → 0.058815 (+22.13) | 55.575 → 63.97 (+15.107) | 48.158 → 58.815 (+22.13) |
| `ss/1.320V/27C` | 1.1627e-8 → 1.2573e-8 (+8.132) | 1.5301e-8 → 1.7802e-8 (+16.348) | 0.058826 → 0.067222 (+14.272) | 0.05087 → 0.061527 (+20.95) | 58.826 → 67.222 (+14.272) | 50.87 → 61.527 (+20.95) |
| `ss/1.320V/125C` | 6.2773e-7 → 7.1218e-7 (+13.453) | 1.5105e-6 → 1.7862e-6 (+18.253) | 0.062437 → 0.070833 (+13.447) | 0.057487 → 0.068145 (+18.539) | 62.437 → 70.833 (+13.447) | 57.487 → 68.145 (+18.539) |
| `ff/1.080V/-40C` | 3.1218e-8 → 3.4037e-8 (+9.031) | 6.4081e-8 → 7.4327e-8 (+15.99) | 0.049829 → 0.058225 (+16.849) | 0.053185 → 0.063843 (+20.039) | 49.829 → 58.225 (+16.849) | 53.185 → 63.843 (+20.039) |
| `ff/1.080V/27C` | 4.1309e-7 → 4.773e-7 (+15.543) | 1.2499e-6 → 1.4898e-6 (+19.19) | 0.051647 → 0.060043 (+16.256) | 0.055673 → 0.066331 (+19.144) | 51.647 → 60.043 (+16.256) | 55.673 → 66.331 (+19.144) |
| `ff/1.080V/125C` | 1.5304e-5 → 1.7744e-5 (+15.949) | 4.3596e-5 → 5.1182e-5 (+17.401) | 0.053395 → 0.061793 (+15.728) | 0.062721 → 0.073386 (+17.002) | 53.395 → 61.793 (+15.728) | 62.721 → 73.386 (+17.002) |
| `ff/1.200V/-40C` | 3.6825e-8 → 4.0206e-8 (+9.181) | 7.5173e-8 → 8.6765e-8 (+15.42) | 0.045665 → 0.054061 (+18.385) | 0.047762 → 0.058419 (+22.313) | 45.665 → 54.061 (+18.385) | 47.762 → 58.419 (+22.313) |
| `ff/1.200V/27C` | 4.2298e-7 → 4.9297e-7 (+16.547) | 1.2875e-6 → 1.5539e-6 (+20.693) | 0.047472 → 0.055868 (+17.686) | 0.050467 → 0.061124 (+21.118) | 47.472 → 55.868 (+17.686) | 50.467 → 61.124 (+21.118) |
| `ff/1.200V/125C` | 1.5316e-5 → 1.7938e-5 (+17.122) | 4.3538e-5 → 5.1783e-5 (+18.94) | 0.04943 → 0.057828 (+16.99) | 0.057062 → 0.067726 (+18.689) | 49.43 → 57.828 (+16.99) | 57.062 → 67.726 (+18.689) |
| `ff/1.320V/-40C` | 4.4123e-8 → 4.8208e-8 (+9.258) | 9.3814e-8 → 1.0696e-7 (+14.009) | 0.042863 → 0.051258 (+19.587) | 0.044377 → 0.055034 (+24.015) | 42.863 → 51.258 (+19.587) | 44.377 → 55.034 (+24.015) |
| `ff/1.320V/27C` | 4.4035e-7 → 5.163e-7 (+17.247) | 1.3696e-6 → 1.6658e-6 (+21.619) | 0.044603 → 0.052999 (+18.823) | 0.047112 → 0.057769 (+22.621) | 44.603 → 52.999 (+18.823) | 47.112 → 57.769 (+22.621) |
| `ff/1.320V/125C` | 1.5485e-5 → 1.8286e-5 (+18.083) | 4.4438e-5 → 5.3401e-5 (+20.169) | 0.046608 → 0.055007 (+18.018) | 0.053245 → 0.063909 (+20.03) | 46.608 → 55.007 (+18.018) | 53.245 → 63.909 (+20.03) |
| `sf/1.080V/-40C` | 1.191e-8 → 1.2359e-8 (+3.774) | 1.6578e-8 → 1.9552e-8 (+17.94) | 0.055067 → 0.063463 (+15.247) | 0.05947 → 0.070129 (+17.923) | 55.067 → 63.463 (+15.247) | 59.47 → 70.129 (+17.923) |
| `sf/1.080V/27C` | 3.4742e-8 → 3.7691e-8 (+8.489) | 4.4176e-7 → 5.2072e-7 (+17.875) | 0.057312 → 0.065708 (+14.65) | 0.06153 → 0.072189 (+17.323) | 57.312 → 65.708 (+14.65) | 61.53 → 72.189 (+17.323) |
| `sf/1.080V/125C` | 1.5262e-6 → 1.7423e-6 (+14.163) | 2.0628e-5 → 2.3939e-5 (+16.055) | 0.059438 → 0.067834 (+14.126) | 0.068866 → 0.079527 (+15.482) | 59.438 → 67.834 (+14.126) | 68.866 → 79.527 (+15.482) |
| `sf/1.200V/-40C` | 1.4932e-8 → 1.5522e-8 (+3.955) | 1.8082e-8 → 2.1481e-8 (+18.799) | 0.050194 → 0.058589 (+16.727) | 0.051198 → 0.061856 (+20.817) | 50.194 → 58.589 (+16.727) | 51.198 → 61.856 (+20.817) |
| `sf/1.200V/27C` | 4.0024e-8 → 4.34e-8 (+8.436) | 4.3944e-7 → 5.2751e-7 (+20.043) | 0.05241 → 0.060806 (+16.019) | 0.053706 → 0.064364 (+19.845) | 52.41 → 60.806 (+16.019) | 53.706 → 64.364 (+19.845) |
| `sf/1.200V/125C` | 1.532e-6 → 1.7647e-6 (+15.188) | 2.0089e-5 → 2.3698e-5 (+17.96) | 0.054783 → 0.063179 (+15.326) | 0.060608 → 0.071269 (+17.59) | 54.783 → 63.179 (+15.326) | 60.608 → 71.269 (+17.59) |
| `sf/1.320V/-40C` | 1.8762e-8 → 1.9538e-8 (+4.137) | 2.1277e-8 → 2.5234e-8 (+18.597) | 0.046961 → 0.055357 (+17.878) | 0.046369 → 0.057026 (+22.984) | 46.961 → 55.357 (+17.878) | 46.369 → 57.026 (+22.984) |
| `sf/1.320V/27C` | 4.6905e-8 → 5.0779e-8 (+8.259) | 4.553e-7 → 5.5379e-7 (+21.63) | 0.049086 → 0.057482 (+17.104) | 0.048973 → 0.059631 (+21.761) | 49.086 → 57.482 (+17.104) | 48.973 → 59.631 (+21.761) |
| `sf/1.320V/125C` | 1.5566e-6 → 1.8056e-6 (+15.997) | 2.0156e-5 → 2.4087e-5 (+19.504) | 0.051507 → 0.059903 (+16.3) | 0.055351 → 0.066012 (+19.26) | 51.507 → 59.903 (+16.3) | 55.351 → 66.012 (+19.26) |
| `fs/1.080V/-40C` | 1.0184e-8 → 1.1136e-8 (+9.348) | 8.5936e-9 → 8.9773e-9 (+4.465) | 0.062991 → 0.071387 (+13.329) | 0.055846 → 0.066504 (+19.085) | 62.991 → 71.387 (+13.329) | 55.846 → 66.504 (+19.085) |
| `fs/1.080V/27C` | 1.9977e-7 → 2.2521e-7 (+12.733) | 4.6204e-8 → 5.2623e-8 (+13.892) | 0.066104 → 0.0745 (+12.702) | 0.058121 → 0.068779 (+18.338) | 66.104 → 74.5 (+12.702) | 58.121 → 68.779 (+18.338) |
| `fs/1.080V/125C` | 9.6659e-6 → 1.0877e-5 (+12.529) | 3.3507e-6 → 3.9022e-6 (+16.46) | 0.0689 → 0.077297 (+12.188) | 0.065166 → 0.075824 (+16.356) | 68.9 → 77.297 (+12.188) | 65.166 → 75.824 (+16.356) |
| `fs/1.200V/-40C` | 1.1852e-8 → 1.3021e-8 (+9.866) | 1.3398e-8 → 1.3765e-8 (+2.744) | 0.056283 → 0.064679 (+14.917) | 0.04957 → 0.060228 (+21.5) | 56.283 → 64.679 (+14.917) | 49.57 → 60.228 (+21.5) |
| `fs/1.200V/27C` | 1.9952e-7 → 2.2729e-7 (+13.917) | 5.5676e-8 → 6.2811e-8 (+12.814) | 0.059311 → 0.067706 (+14.156) | 0.05215 → 0.062808 (+20.436) | 59.311 → 67.706 (+14.156) | 52.15 → 62.808 (+20.436) |
| `fs/1.200V/125C` | 9.5187e-6 → 1.082e-5 (+13.674) | 3.3621e-6 → 3.9672e-6 (+17.999) | 0.062468 → 0.070865 (+13.442) | 0.05876 → 0.069418 (+18.138) | 62.468 → 70.865 (+13.442) | 58.76 → 69.418 (+18.138) |
| `fs/1.320V/-40C` | 1.4215e-8 → 1.5678e-8 (+10.298) | 2.1308e-8 → 2.1673e-8 (+1.711) | 0.05202 → 0.060416 (+16.139) | 0.045734 → 0.056391 (+23.302) | 52.02 → 60.416 (+16.139) | 45.734 → 56.391 (+23.302) |
| `fs/1.320V/27C` | 2.0381e-7 → 2.34e-7 (+14.813) | 7.2395e-8 → 8.0443e-8 (+11.117) | 0.054884 → 0.06328 (+15.297) | 0.048376 → 0.059033 (+22.03) | 54.884 → 63.28 (+15.297) | 48.376 → 59.033 (+22.03) |
| `fs/1.320V/125C` | 9.5124e-6 → 1.0903e-5 (+14.616) | 3.4667e-6 → 4.1306e-6 (+19.151) | 0.058094 → 0.066491 (+14.454) | 0.054514 → 0.065171 (+19.55) | 58.094 → 66.491 (+14.454) | 54.514 → 65.171 (+19.55) |

### Pin leakage, both legs (T-07), and the weak pulls (T-28; TX leg)

| Corner | TX pad at 0 (A) | TX pad at VDDIO/2 (A) | TX pad at VDDIO (A) | RX pad at 0 (A) | RX pad at VDDIO/2 (A) | RX pad at VDDIO (A) | Weak pull-up (ohm) | Weak pull-down (ohm) |
|---|---|---|---|---|---|---|---|---|
| `tt/1.080V/-40C` | 7.0658e-11 → 7.5035e-11 (+6.194) | 1.9447e-11 → 2.16e-11 (+11.07) | 3.4829e-11 → 3.4924e-11 (+0.272) | 2.5152e-12 → 6.8348e-12 (+171.742) | 7.0326e-12 → 4.8479e-12 (-31.066) | 9.6989e-11 → 9.528e-11 (-1.762) | 13303 → 13318 (+0.109) | 13035 → 13054 (+0.147) |
| `tt/1.080V/27C` | 2.304e-9 → 2.3081e-9 (+0.176) | 6.8424e-10 → 6.8611e-10 (+0.274) | 1.1711e-9 → 1.1711e-9 (+0.007) | 3.2011e-12 → 7.2097e-12 (+125.224) | 3.6697e-10 → 3.6509e-10 (-0.513) | 7.4107e-10 → 7.3838e-10 (-0.363) | 13496 → 13510 (+0.108) | 13194 → 13213 (+0.145) |
| `tt/1.080V/125C` | 1.338e-7 → 1.3369e-7 (-0.082) | 4.4423e-8 → 4.4312e-8 (-0.251) | 7.0669e-8 → 7.067e-8 (+0.001) | 1.1767e-10 → 8.4793e-12 (-92.794) | 2.3085e-8 → 2.3197e-8 (+0.482) | 3.6889e-8 → 3.6884e-8 (-0.011) | 13798 → 13812 (+0.105) | 13607 → 13626 (+0.14) |
| `tt/1.200V/-40C` | 8.4781e-11 → 8.9644e-11 (+5.736) | 2.0994e-11 → 2.3425e-11 (+11.58) | 4.4838e-11 → 4.4981e-11 (+0.319) | 2.9449e-12 → 7.7445e-12 (+162.98) | 8.3108e-12 → 5.8729e-12 (-29.335) | 1.5939e-10 → 1.5643e-10 (-1.86) | 13150 → 13164 (+0.11) | 12879 → 12898 (+0.148) |
| `tt/1.200V/27C` | 2.5854e-9 → 2.59e-9 (+0.176) | 7.1256e-10 → 7.1461e-10 (+0.287) | 1.2806e-9 → 1.2807e-9 (+0.004) | 3.8324e-12 → 8.3209e-12 (+117.122) | 3.9569e-10 → 3.9355e-10 (-0.541) | 8.901e-10 → 8.8542e-10 (-0.525) | 13341 → 13355 (+0.109) | 13048 → 13067 (+0.146) |
| `tt/1.200V/125C` | 1.4605e-7 → 1.4594e-7 (-0.074) | 4.5616e-8 → 4.5505e-8 (-0.244) | 7.5981e-8 → 7.5981e-8 (+0) | 1.1879e-10 → 1.0071e-11 (-91.522) | 2.4674e-8 → 2.4785e-8 (+0.45) | 3.9827e-8 → 3.9819e-8 (-0.019) | 13652 → 13667 (+0.106) | 13452 → 13471 (+0.142) |
| `tt/1.320V/-40C` | 1.0656e-10 → 1.1191e-10 (+5.02) | 2.2662e-11 → 2.5309e-11 (+11.679) | 5.9247e-11 → 5.9397e-11 (+0.253) | 3.4515e-12 → 8.7311e-12 (+152.967) | 9.8551e-12 → 7.1584e-12 (-27.363) | 2.5562e-10 → 2.507e-10 (-1.924) | 13048 → 13063 (+0.111) | 12784 → 12803 (+0.149) |
| `tt/1.320V/27C` | 2.9209e-9 → 2.926e-9 (+0.173) | 7.4572e-10 → 7.4806e-10 (+0.314) | 1.3963e-9 → 1.3964e-9 (+0.008) | 4.6233e-12 → 9.5918e-12 (+107.469) | 4.2455e-10 → 4.2215e-10 (-0.567) | 1.0934e-9 → 1.0856e-9 (-0.713) | 13236 → 13250 (+0.11) | 12955 → 12974 (+0.147) |
| `tt/1.320V/125C` | 1.5948e-7 → 1.5937e-7 (-0.068) | 4.7008e-8 → 4.6897e-8 (-0.236) | 8.1182e-8 → 8.1183e-8 (+0.001) | 1.2026e-10 → 1.2021e-11 (-90.004) | 2.624e-8 → 2.6351e-8 (+0.422) | 4.2796e-8 → 4.2783e-8 (-0.03) | 13550 → 13565 (+0.107) | 13349 → 13368 (+0.143) |
| `ss/1.080V/-40C` | 9.5437e-12 → 1.3921e-11 (+45.861) | 2.7503e-12 → 4.9254e-12 (+79.083) | 4.2809e-12 → 4.3217e-12 (+0.954) | 2.2521e-12 → 6.5717e-12 (+191.803) | 4.55e-13 → 2.6197e-12 (+475.758) | 2.3441e-11 → 2.2988e-11 (-1.933) | 14718 → 14732 (+0.099) | 14323 → 14342 (+0.133) |
| `ss/1.080V/27C` | 1.4821e-10 → 1.5228e-10 (+2.743) | 4.7441e-11 → 4.927e-11 (+3.855) | 6.4955e-11 → 6.4962e-11 (+0.011) | 2.6599e-12 → 6.6685e-12 (+150.701) | 1.8287e-11 → 1.6432e-11 (-10.141) | 6.8827e-11 → 6.8103e-11 (-1.052) | 14946 → 14961 (+0.097) | 14496 → 14516 (+0.132) |
| `ss/1.080V/125C` | 2.1951e-8 → 2.1842e-8 (-0.497) | 8.2163e-9 → 8.1048e-9 (-1.357) | 8.6992e-9 → 8.6996e-9 (+0.004) | 1.1647e-10 → 7.2756e-12 (-93.753) | 2.8147e-9 → 2.9262e-9 (+3.958) | 4.6982e-9 → 4.6971e-9 (-0.023) | 15301 → 15315 (+0.095) | 14933 → 14952 (+0.128) |
| `ss/1.200V/-40C` | 1.2545e-11 → 1.7408e-11 (+38.767) | 3.0746e-12 → 5.4542e-12 (+77.399) | 6.6341e-12 → 6.7015e-12 (+1.017) | 2.5443e-12 → 7.3439e-12 (+188.639) | 3.1484e-13 → 2.7207e-12 (+764.162) | 4.1191e-11 → 4.0378e-11 (-1.973) | 14508 → 14522 (+0.1) | 14127 → 14146 (+0.135) |
| `ss/1.200V/27C` | 1.7233e-10 → 1.7688e-10 (+2.642) | 5.0123e-11 → 5.2244e-11 (+4.231) | 7.4291e-11 → 7.4333e-11 (+0.056) | 3.0075e-12 → 7.496e-12 (+149.247) | 1.9963e-11 → 1.7863e-11 (-10.516) | 9.9999e-11 → 9.8704e-11 (-1.295) | 14733 → 14748 (+0.099) | 14310 → 14330 (+0.134) |
| `ss/1.200V/125C` | 2.4135e-8 → 2.4026e-8 (-0.45) | 8.6571e-9 → 8.5458e-9 (-1.285) | 9.3621e-9 → 9.3625e-9 (+0.004) | 1.1695e-10 → 8.2346e-12 (-92.959) | 3.0158e-9 → 3.127e-9 (+3.686) | 5.0989e-9 → 5.0969e-9 (-0.04) | 15100 → 15115 (+0.096) | 14740 → 14759 (+0.129) |
| `ss/1.320V/-40C` | 1.9549e-11 → 2.4899e-11 (+27.365) | 3.4055e-12 → 6.0515e-12 (+77.701) | 1.056e-11 → 1.0644e-11 (+0.795) | 2.8593e-12 → 8.1389e-12 (+184.647) | 1.0109e-13 → 2.7529e-12 (+2623.15) | 6.9645e-11 → 6.825e-11 (-2.002) | 14375 → 14390 (+0.101) | 14012 → 14031 (+0.136) |
| `ss/1.320V/27C` | 2.1348e-10 → 2.1852e-10 (+2.36) | 5.311e-11 → 5.5444e-11 (+4.395) | 8.6086e-11 → 8.6128e-11 (+0.049) | 3.4021e-12 → 8.3707e-12 (+146.043) | 2.1747e-11 → 1.94e-11 (-10.79) | 1.4828e-10 → 1.4607e-10 (-1.492) | 14595 → 14609 (+0.099) | 14198 → 14217 (+0.135) |
| `ss/1.320V/125C` | 2.6569e-8 → 2.6461e-8 (-0.407) | 9.1244e-9 → 9.0134e-9 (-1.217) | 1.0015e-8 → 1.0016e-8 (+0.004) | 1.1753e-10 → 9.2992e-12 (-92.088) | 3.2143e-9 → 3.3252e-9 (+3.451) | 5.521e-9 → 5.5174e-9 (-0.064) | 14964 → 14979 (+0.097) | 14615 → 14634 (+0.13) |
| `ff/1.080V/-40C` | 9.5936e-10 → 9.6374e-10 (+0.456) | 3.8778e-10 → 3.8995e-10 (+0.559) | 2.7128e-10 → 2.713e-10 (+0.007) | 3.5327e-12 → 7.8523e-12 (+122.274) | 7.0876e-11 → 6.863e-11 (-3.169) | 4.0953e-10 → 4.0364e-10 (-1.438) | 11872 → 11887 (+0.122) | 11764 → 11784 (+0.162) |
| `ff/1.080V/27C` | 2.2523e-8 → 2.2527e-8 (+0.018) | 9.3871e-9 → 9.3889e-9 (+0.02) | 7.5492e-9 → 7.5493e-9 (+0.001) | 5.2976e-12 → 9.3061e-12 (+75.668) | 2.3383e-9 → 2.3363e-9 (-0.084) | 4.2994e-9 → 4.2901e-9 (-0.215) | 12027 → 12042 (+0.121) | 11925 → 11944 (+0.16) |
| `ff/1.080V/125C` | 7.1271e-7 → 7.1259e-7 (-0.016) | 3.0172e-7 → 3.0161e-7 (-0.037) | 2.906e-7 → 2.906e-7 (+0) | 1.2235e-10 → 1.3156e-11 (-89.247) | 9.3676e-8 → 9.3788e-8 (+0.119) | 1.4822e-7 → 1.482e-7 (-0.01) | 12221 → 12236 (+0.118) | 12382 → 12402 (+0.156) |
| `ff/1.200V/-40C` | 1.0999e-9 → 1.1048e-9 (+0.442) | 4.1251e-10 → 4.1492e-10 (+0.585) | 3.1933e-10 → 3.1934e-10 (+0.004) | 4.4602e-12 → 9.2598e-12 (+107.609) | 7.8959e-11 → 7.643e-11 (-3.203) | 6.194e-10 → 6.0944e-10 (-1.609) | 11758 → 11773 (+0.123) | 11647 → 11666 (+0.164) |
| `ff/1.200V/27C` | 2.5043e-8 → 2.5047e-8 (+0.018) | 9.816e-9 → 9.8181e-9 (+0.021) | 8.208e-9 → 8.2081e-9 (+0.001) | 6.9577e-12 → 1.1446e-11 (+64.512) | 2.516e-9 → 2.5137e-9 (-0.09) | 4.938e-9 → 4.9222e-9 (-0.32) | 11913 → 11928 (+0.122) | 11812 → 11831 (+0.162) |
| `ff/1.200V/125C` | 7.7464e-7 → 7.7453e-7 (-0.014) | 3.1076e-7 → 3.1064e-7 (-0.036) | 3.1219e-7 → 3.1219e-7 (+0) | 1.2576e-10 → 1.7046e-11 (-86.446) | 1.0001e-7 → 1.0013e-7 (+0.111) | 1.5979e-7 → 1.5977e-7 (-0.016) | 12120 → 12135 (+0.119) | 12253 → 12273 (+0.158) |
| `ff/1.320V/-40C` | 1.2683e-9 → 1.2736e-9 (+0.422) | 4.3931e-10 → 4.4197e-10 (+0.607) | 3.803e-10 → 3.8032e-10 (+0.003) | 5.6457e-12 → 1.0925e-11 (+93.515) | 8.7905e-11 → 8.5076e-11 (-3.218) | 9.3065e-10 → 9.145e-10 (-1.735) | 11681 → 11696 (+0.124) | 11573 → 11592 (+0.165) |
| `ff/1.320V/27C` | 2.7872e-8 → 2.7877e-8 (+0.018) | 1.0287e-8 → 1.029e-8 (+0.022) | 8.8802e-9 → 8.8803e-9 (+0.002) | 9.1549e-12 → 1.4123e-11 (+54.272) | 2.6932e-9 → 2.6906e-9 (-0.096) | 5.7402e-9 → 5.7145e-9 (-0.449) | 11834 → 11848 (+0.123) | 11739 → 11758 (+0.163) |
| `ff/1.320V/125C` | 8.4197e-7 → 8.4186e-7 (-0.013) | 3.2076e-7 → 3.2065e-7 (-0.035) | 3.333e-7 → 3.3331e-7 (+0) | 1.3038e-10 → 2.2147e-11 (-83.014) | 1.0626e-7 → 1.0637e-7 (+0.104) | 1.7141e-7 → 1.7137e-7 (-0.025) | 12048 → 12062 (+0.119) | 12165 → 12184 (+0.159) |
| `sf/1.080V/-40C` | 2.545e-10 → 2.5888e-10 (+1.72) | 1.2749e-10 → 1.2964e-10 (+1.689) | 1.0582e-11 → 1.0633e-11 (+0.486) | 2.3408e-12 → 6.6604e-12 (+184.537) | 8.3842e-13 → 1.3336e-12 (+59.062) | 4.6658e-11 → 4.5769e-11 (-1.905) | 13186 → 13200 (+0.11) | 13076 → 13095 (+0.146) |
| `sf/1.080V/27C` | 7.3887e-9 → 7.3928e-9 (+0.055) | 4.3468e-9 → 4.3487e-9 (+0.043) | 2.8672e-10 → 2.8684e-10 (+0.04) | 2.8423e-12 → 6.8508e-12 (+141.033) | 8.8476e-11 → 8.6611e-11 (-2.107) | 2.1825e-10 → 2.1685e-10 (-0.642) | 13365 → 13379 (+0.109) | 13237 → 13256 (+0.144) |
| `sf/1.080V/125C` | 3.1158e-7 → 3.1147e-7 (-0.035) | 1.9463e-7 → 1.9452e-7 (-0.057) | 2.5647e-8 → 2.5647e-8 (+0.001) | 1.1688e-10 → 7.6808e-12 (-93.428) | 8.4093e-9 → 8.5207e-9 (+1.325) | 1.3599e-8 → 1.3597e-8 (-0.016) | 13608 → 13622 (+0.106) | 13706 → 13725 (+0.14) |
| `sf/1.200V/-40C` | 2.9652e-10 → 3.0138e-10 (+1.64) | 1.3723e-10 → 1.3966e-10 (+1.771) | 1.5219e-11 → 1.5279e-11 (+0.39) | 2.6804e-12 → 7.48e-12 (+179.066) | 1.2711e-12 → 1.1466e-12 (-9.791) | 7.9928e-11 → 7.8364e-11 (-1.957) | 13054 → 13069 (+0.111) | 12900 → 12919 (+0.148) |
| `sf/1.200V/27C` | 8.2471e-9 → 8.2516e-9 (+0.055) | 4.5896e-9 → 4.5917e-9 (+0.045) | 3.1771e-10 → 3.1779e-10 (+0.026) | 3.2874e-12 → 7.776e-12 (+136.536) | 9.5713e-11 → 9.3599e-11 (-2.208) | 2.837e-10 → 2.8123e-10 (-0.87) | 13232 → 13247 (+0.11) | 13071 → 13090 (+0.146) |
| `sf/1.200V/125C` | 3.3934e-7 → 3.3923e-7 (-0.032) | 2.0308e-7 → 2.0297e-7 (-0.055) | 2.7585e-8 → 2.7585e-8 (+0.001) | 1.1757e-10 → 8.8573e-12 (-92.466) | 8.9937e-9 → 9.1049e-9 (+1.236) | 1.471e-8 → 1.4706e-8 (-0.027) | 13487 → 13502 (+0.107) | 13527 → 13546 (+0.142) |
| `sf/1.320V/-40C` | 3.5147e-10 → 3.5682e-10 (+1.522) | 1.4769e-10 → 1.5032e-10 (+1.781) | 2.247e-11 → 2.2505e-11 (+0.158) | 3.0618e-12 → 8.3414e-12 (+172.437) | 1.8455e-12 → 8.219e-13 (-55.464) | 1.3225e-10 → 1.2962e-10 (-1.989) | 12966 → 12980 (+0.112) | 12795 → 12814 (+0.149) |
| `sf/1.320V/27C` | 9.2287e-9 → 9.2337e-9 (+0.055) | 4.8462e-9 → 4.8486e-9 (+0.048) | 3.5273e-10 → 3.5286e-10 (+0.036) | 3.8194e-12 → 8.788e-12 (+130.086) | 1.0311e-10 → 1.0075e-10 (-2.296) | 3.7971e-10 → 3.7554e-10 (-1.097) | 13141 → 13156 (+0.11) | 12968 → 12988 (+0.147) |
| `sf/1.320V/125C` | 3.6962e-7 → 3.6951e-7 (-0.029) | 2.119e-7 → 2.1179e-7 (-0.053) | 2.9488e-8 → 2.9488e-8 (+0.001) | 1.1846e-10 → 1.0229e-11 (-91.366) | 9.5701e-9 → 9.681e-9 (+1.159) | 1.5851e-8 → 1.5845e-8 (-0.042) | 13402 → 13416 (+0.108) | 13410 → 13429 (+0.143) |
| `fs/1.080V/-40C` | 2.1615e-11 → 2.5992e-11 (+20.249) | 3.3549e-11 → 3.1398e-11 (-6.41) | 9.5574e-11 → 9.5634e-11 (+0.063) | 2.8582e-12 → 7.1778e-12 (+151.133) | 2.2999e-11 → 2.0792e-11 (-9.599) | 1.9788e-10 → 1.9465e-10 (-1.63) | 13404 → 13418 (+0.109) | 12998 → 13017 (+0.147) |
| `fs/1.080V/27C` | 5.9698e-10 → 6.0105e-10 (+0.681) | 1.4589e-9 → 1.4571e-9 (-0.126) | 3.0034e-9 → 3.0035e-9 (+0.002) | 3.9074e-12 → 7.9159e-12 (+102.589) | 9.3691e-10 → 9.35e-10 (-0.204) | 1.7951e-9 → 1.7901e-9 (-0.282) | 13609 → 13623 (+0.107) | 13162 → 13181 (+0.145) |
| `fs/1.080V/125C` | 5.2549e-8 → 5.2439e-8 (-0.208) | 5.7653e-8 → 5.7764e-8 (+0.193) | 1.4421e-7 → 1.4421e-7 (+0) | 1.1925e-10 → 1.0053e-11 (-91.57) | 4.6834e-8 → 4.6945e-8 (+0.238) | 7.4425e-8 → 7.4417e-8 (-0.011) | 13954 → 13969 (+0.105) | 13542 → 13561 (+0.14) |
| `fs/1.200V/-40C` | 2.727e-11 → 3.2133e-11 (+17.833) | 3.667e-11 → 3.4278e-11 (-6.522) | 1.1697e-10 → 1.1705e-10 (+0.067) | 3.4594e-12 → 8.2591e-12 (+138.739) | 2.6182e-11 → 2.3711e-11 (-9.439) | 3.1341e-10 → 3.079e-10 (-1.761) | 13224 → 13238 (+0.11) | 12864 → 12883 (+0.149) |
| `fs/1.200V/27C` | 6.7724e-10 → 6.8179e-10 (+0.672) | 1.5724e-9 → 1.5704e-9 (-0.133) | 3.2736e-9 → 3.2736e-9 (+0.002) | 4.893e-12 → 9.3816e-12 (+91.734) | 1.0091e-9 → 1.0069e-9 (-0.217) | 2.1036e-9 → 2.0948e-9 (-0.415) | 13426 → 13441 (+0.108) | 13035 → 13054 (+0.147) |
| `fs/1.200V/125C` | 5.7546e-8 → 5.7438e-8 (-0.189) | 6.2062e-8 → 6.2173e-8 (+0.179) | 1.5499e-7 → 1.5499e-7 (+0) | 1.2115e-10 → 1.2436e-11 (-89.735) | 5.0028e-8 → 5.0139e-8 (+0.222) | 8.0296e-8 → 8.0282e-8 (-0.018) | 13781 → 13795 (+0.106) | 13407 → 13426 (+0.142) |
| `fs/1.320V/-40C` | 3.823e-11 → 4.358e-11 (+13.993) | 3.996e-11 → 3.7344e-11 (-6.548) | 1.4589e-10 → 1.4594e-10 (+0.04) | 4.2016e-12 → 9.4813e-12 (+125.656) | 2.9854e-11 → 2.7108e-11 (-9.197) | 4.8823e-10 → 4.7918e-10 (-1.853) | 13107 → 13122 (+0.111) | 12780 → 12799 (+0.149) |
| `fs/1.320V/27C` | 7.8449e-10 → 7.8953e-10 (+0.642) | 1.6838e-9 → 1.6815e-9 (-0.137) | 3.5531e-9 → 3.5532e-9 (+0.003) | 6.1717e-12 → 1.114e-11 (+80.505) | 1.0813e-9 → 1.0788e-9 (-0.229) | 2.5076e-9 → 2.4932e-9 (-0.574) | 13305 → 13320 (+0.109) | 12953 → 12972 (+0.147) |
| `fs/1.320V/125C` | 6.3067e-8 → 6.2959e-8 (-0.171) | 6.6318e-8 → 6.6429e-8 (+0.167) | 1.6554e-7 → 1.6554e-7 (+0) | 1.2371e-10 → 1.5478e-11 (-87.489) | 5.3175e-8 → 5.3286e-8 (+0.208) | 8.6208e-8 → 8.6184e-8 (-0.027) | 13661 → 13675 (+0.107) | 13317 → 13336 (+0.143) |

### Pad plus ESD capacitance, both legs (T-24)

| Corner | TX pad at 0 (fF) | TX pad at VDDIO/2 (fF) | TX pad at VDDIO (fF) | RX pad at 0 (fF) | RX pad at VDDIO/2 (fF) | RX pad at VDDIO (fF) |
|---|---|---|---|---|---|---|
| `tt/1.080V/-40C` | **105.72** → **190.4** (+80.098) | **111.13** → **191.9** (+72.687) | **122.08** → **196.01** (+60.561) | 58.734 → **101.88** (+73.462) | 65.007 → **115.08** (+77.022) | 74.866 → **107.01** (+42.93) |
| `tt/1.080V/27C` | **107.8** → **191.19** (+77.349) | **113.82** → **192.68** (+69.284) | **126.9** → **197.23** (+55.419) | 60.61 → **102.41** (+68.966) | 67.33 → **113.78** (+68.99) | 79.402 → **107.85** (+35.828) |
| `tt/1.080V/125C` | **109.83** → **192.41** (+75.193) | **116.73** → **193.75** (+65.978) | **134.77** → **199.45** (+47.993) | 62.13 → **103.02** (+65.82) | 69.711 → **106.13** (+52.248) | 86.422 → **109.05** (+26.185) |
| `tt/1.200V/-40C` | **104.21** → **189.53** (+81.865) | **109.67** → **190.95** (+74.109) | **121.6** → **195.52** (+60.795) | 57.866 → **101.66** (+75.683) | 64.193 → **113.63** (+77.016) | 74.69 → **106.81** (+43.009) |
| `tt/1.200V/27C` | **106.19** → **190.29** (+79.196) | **112.26** → **191.72** (+70.773) | **126.42** → **196.74** (+55.621) | 59.64 → **102.17** (+71.313) | 66.434 → **110.68** (+66.598) | 79.235 → **107.67** (+35.884) |
| `tt/1.200V/125C` | **108.05** → **191.47** (+77.196) | **114.96** → **192.73** (+67.653) | **134.29** → **198.95** (+48.155) | 61.006 → **102.75** (+68.43) | 68.789 → **104.88** (+52.47) | 86.263 → **108.88** (+26.218) |
| `tt/1.320V/-40C` | **102.81** → **188.71** (+83.542) | **108.28** → **190.02** (+75.498) | **121.14** → **195.05** (+61.015) | 57.064 → **101.45** (+77.788) | 63.461 → **109.5** (+72.545) | 74.512 → **106.62** (+43.091) |
| `tt/1.320V/27C` | **104.7** → **189.45** (+80.944) | **110.78** → **190.78** (+72.222) | **125.97** → **196.27** (+55.811) | 58.749 → **101.95** (+73.529) | 65.9 → **104.19** (+58.104) | 79.065 → **107.48** (+35.943) |
| `tt/1.320V/125C` | **106.43** → **190.59** (+79.08) | **113.28** → **191.74** (+69.267) | **133.83** → **198.49** (+48.307) | 59.984 → **102.5** (+70.877) | 67.947 → **104.47** (+53.755) | 86.099 → **108.7** (+26.252) |
| `ss/1.080V/-40C` | **106.26** → **191.09** (+79.831) | **111.61** → **192.52** (+72.499) | **122.53** → **196.62** (+60.462) | 58.78 → **101.96** (+73.466) | 65.056 → **113.75** (+74.85) | 74.732 → **106.9** (+43.048) |
| `ss/1.080V/27C` | **108.39** → **191.93** (+77.068) | **114.34** → **193.34** (+69.095) | **127.42** → **197.9** (+55.316) | 60.678 → **102.52** (+68.952) | 67.311 → **114.33** (+69.853) | 79.268 → **107.74** (+35.924) |
| `ss/1.080V/125C` | **110.5** → **193.24** (+74.874) | **117.31** → **194.48** (+65.777) | **135.4** → **200.25** (+47.892) | 62.233 → **103.17** (+65.78) | 69.592 → **108.34** (+55.671) | 86.291 → **108.94** (+26.253) |
| `ss/1.200V/-40C` | **104.76** → **190.23** (+81.577) | **110.18** → **191.6** (+73.897) | **122.06** → **196.14** (+60.689) | 57.912 → **101.75** (+75.691) | 64.169 → **116.23** (+81.131) | 74.569 → **106.72** (+43.117) |
| `ss/1.200V/27C` | **106.79** → **191.04** (+78.893) | **112.8** → **192.4** (+70.565) | **126.95** → **197.43** (+55.513) | 59.709 → **102.28** (+71.3) | 66.393 → **113.61** (+71.124) | 79.114 → **107.57** (+35.972) |
| `ss/1.200V/125C` | **108.74** → **192.32** (+76.854) | **115.55** → **193.47** (+67.435) | **134.94** → **199.77** (+48.051) | 61.111 → **102.9** (+68.386) | 68.608 → **105.21** (+53.353) | 86.143 → **108.78** (+26.28) |
| `ss/1.320V/-40C` | **103.37** → **189.42** (+83.232) | **108.81** → **190.7** (+75.261) | **121.61** → **195.68** (+60.903) | 57.111 → **101.54** (+77.794) | 63.402 → **112.96** (+78.167) | 74.402 → **106.54** (+43.19) |
| `ss/1.320V/27C` | **105.31** → **190.21** (+80.619) | **111.33** → **191.48** (+71.991) | **126.51** → **196.97** (+55.698) | 58.819 → **102.06** (+73.513) | 65.633 → **106.1** (+61.66) | 78.954 → **107.4** (+36.023) |
| `ss/1.320V/125C` | **107.13** → **191.45** (+78.715) | **113.88** → **192.5** (+69.029) | **134.49** → **199.32** (+48.2) | 60.091 → **102.65** (+70.828) | 67.74 → **104.54** (+54.33) | 85.99 → **108.61** (+26.31) |
| `ff/1.080V/-40C` | **105.23** → **189.76** (+80.324) | **110.68** → **191.31** (+72.845) | **121.69** → **195.47** (+60.627) | 58.707 → **101.81** (+73.428) | 65.054 → **113.25** (+74.084) | 75.019 → **107.13** (+42.806) |
| `ff/1.080V/27C` | **107.26** → **190.49** (+77.591) | **113.35** → **192.06** (+69.442) | **126.44** → **196.61** (+55.492) | 60.56 → **102.32** (+68.953) | 67.389 → **111.37** (+65.257) | 79.554 → **107.98** (+35.728) |
| `ff/1.080V/125C` | **109.22** → **191.65** (+75.464) | **116.22** → **193.09** (+66.144) | **134.22** → **198.72** (+48.053) | 62.059 → **102.91** (+65.824) | 69.953 → **105.23** (+50.427) | 86.571 → **109.18** (+26.116) |
| `ff/1.200V/-40C` | **103.71** → **188.87** (+82.114) | **109.2** → **190.33** (+74.293) | **121.19** → **194.96** (+60.868) | 57.837 → **101.59** (+75.649) | 64.258 → **110.09** (+71.318) | 74.829 → **106.93** (+42.895) |
| `ff/1.200V/27C` | **105.64** → **189.58** (+79.461) | **111.77** → **191.07** (+70.955) | **125.95** → **196.1** (+55.7) | 59.589 → **102.08** (+71.301) | 66.726 → **104.84** (+57.122) | 79.373 → **107.78** (+35.792) |
| `ff/1.200V/125C` | **107.44** → **190.69** (+77.493) | **114.43** → **192.06** (+67.839) | **133.73** → **198.21** (+48.219) | 60.93 → **102.63** (+68.439) | 69.054 → **104.76** (+51.703) | 86.399 → **109** (+26.153) |
| `ff/1.320V/-40C` | **102.3** → **188.04** (+83.813) | **107.78** → **189.38** (+75.71) | **120.72** → **194.48** (+61.095) | 57.035 → **101.38** (+77.756) | 63.831 → **102.85** (+61.121) | 74.639 → **106.72** (+42.986) |
| `ff/1.320V/27C` | **104.14** → **188.73** (+81.231) | **110.26** → **190.11** (+72.427) | **125.48** → **195.62** (+55.896) | 58.697 → **101.85** (+73.52) | 66.406 → **103.36** (+55.646) | 79.192 → **107.59** (+35.858) |
| `ff/1.320V/125C` | **105.8** → **189.81** (+79.401) | **112.73** → **191.06** (+69.474) | **133.26** → **197.73** (+48.376) | 59.905 → **102.37** (+70.893) | 68.226 → **104.51** (+53.179) | 86.225 → **108.81** (+26.192) |
| `sf/1.080V/-40C` | **105.62** → **190.31** (+80.186) | **111.1** → **191.87** (+72.704) | **122.15** → **196.06** (+60.513) | 58.755 → **101.93** (+73.477) | 64.861 → **114.72** (+76.867) | 74.8 → **106.96** (+42.999) |
| `sf/1.080V/27C` | **107.72** → **191.11** (+77.42) | **113.79** → **192.64** (+69.3) | **126.94** → **197.24** (+55.387) | 60.642 → **102.47** (+68.972) | 67.22 → **112.71** (+67.667) | 79.336 → **107.81** (+35.886) |
| `sf/1.080V/125C` | **109.79** → **192.39** (+75.237) | **116.7** → **193.72** (+65.993) | **134.76** → **199.41** (+47.975) | 62.179 → **103.1** (+65.814) | 69.651 → **105.51** (+51.485) | 86.359 → **109.01** (+26.229) |
| `sf/1.200V/-40C` | **104.1** → **189.42** (+81.963) | **109.64** → **190.91** (+74.128) | **121.67** → **195.58** (+60.742) | 57.887 → **101.71** (+75.699) | 64.086 → **112.66** (+75.798) | 74.631 → **106.78** (+43.073) |
| `sf/1.200V/27C` | **106.1** → **190.21** (+79.275) | **112.23** → **191.68** (+70.792) | **126.46** → **196.76** (+55.586) | 59.672 → **102.23** (+71.318) | 66.389 → **106.92** (+61.05) | 79.176 → **107.63** (+35.938) |
| `sf/1.200V/125C` | **108.01** → **191.44** (+77.247) | **114.92** → **192.69** (+67.67) | **134.28** → **198.92** (+48.134) | 61.055 → **102.83** (+68.421) | 68.705 → **104.8** (+52.54) | 86.206 → **108.84** (+26.26) |
| `sf/1.320V/-40C` | **102.7** → **188.6** (+83.648) | **108.24** → **189.98** (+75.519) | **121.22** → **195.11** (+60.959) | 57.085 → **101.5** (+77.803) | 63.486 → **105.65** (+66.416) | 74.458 → **106.59** (+43.152) |
| `sf/1.320V/27C` | **104.6** → **189.37** (+81.031) | **110.74** → **190.74** (+72.243) | **126.01** → **196.29** (+55.773) | 58.781 → **102** (+73.533) | 65.885 → **104.02** (+57.879) | 79.01 → **107.45** (+35.995) |
| `sf/1.320V/125C` | **106.38** → **190.56** (+79.138) | **113.24** → **191.71** (+69.286) | **133.83** → **198.45** (+48.284) | 60.034 → **102.58** (+70.865) | 67.841 → **104.46** (+53.979) | 86.047 → **108.67** (+26.292) |
| `fs/1.080V/-40C` | **105.84** → **190.51** (+80) | **111.17** → **191.95** (+72.664) | **122.03** → **195.98** (+60.602) | 58.717 → **101.84** (+73.441) | 65.149 → **111.22** (+70.719) | 74.937 → **107.05** (+42.858) |
| `fs/1.080V/27C` | **107.9** → **191.27** (+77.268) | **113.86** → **192.73** (+69.261) | **126.88** → **197.22** (+55.444) | 60.582 → **102.36** (+68.955) | 67.449 → **114.61** (+69.918) | 79.471 → **107.9** (+35.767) |
| `fs/1.080V/125C` | **109.88** → **192.45** (+75.137) | **116.78** → **193.8** (+65.955) | **134.8** → **199.5** (+48.003) | 62.089 → **102.95** (+65.819) | 69.785 → **106.98** (+53.3) | 86.488 → **109.1** (+26.139) |
| `fs/1.200V/-40C` | **104.34** → **189.64** (+81.758) | **109.72** → **191** (+74.083) | **121.54** → **195.48** (+60.84) | 57.848 → **101.62** (+75.662) | 64.312 → **114.09** (+77.402) | 74.754 → **106.85** (+42.941) |
| `fs/1.200V/27C` | **106.3** → **190.38** (+79.107) | **112.31** → **191.77** (+70.748) | **126.39** → **196.73** (+55.649) | 59.611 → **102.11** (+71.302) | 66.522 → **111.9** (+68.208) | 79.298 → **107.71** (+35.827) |
| `fs/1.200V/125C` | **108.12** → **191.51** (+77.134) | **115** → **192.78** (+67.628) | **134.32** → **199.01** (+48.167) | 60.963 → **102.68** (+68.431) | 68.894 → **104.96** (+52.348) | 86.323 → **108.92** (+26.174) |
| `fs/1.320V/-40C` | **102.94** → **188.83** (+83.427) | **108.32** → **190.08** (+75.47) | **121.08** → **195.01** (+61.064) | 57.046 → **101.41** (+77.767) | 63.543 → **110.14** (+73.33) | 74.571 → **106.66** (+43.027) |
| `fs/1.320V/27C` | **104.81** → **189.55** (+80.848) | **110.82** → **190.83** (+72.195) | **125.94** → **196.26** (+55.843) | 58.72 → **101.89** (+73.519) | 65.917 → **104.69** (+58.815) | 79.122 → **107.52** (+35.888) |
| `fs/1.320V/125C` | **106.49** → **190.64** (+79.012) | **113.33** → **191.8** (+69.24) | **133.86** → **198.54** (+48.322) | 59.94 → **102.43** (+70.881) | 68.08 → **104.49** (+53.483) | 86.155 → **108.74** (+26.21) |

### Receiver input thresholds (T-11; RX leg)

| Corner | Threshold, rising (frac) | Threshold, falling (frac) | VDDIO at the crossing (V) | Hysteresis (mV) |
|---|---|---|---|---|
| `tt/1.080V/-40C` | 0.49878 → 0.49877 (-0.004) | 0.49878 → 0.49877 (-0.004) | 1.08 → 1.08 (+0) | 0.000648 → 0.000648 (+0) |
| `tt/1.080V/27C` | 0.49994 → 0.49992 (-0.004) | 0.49994 → 0.49992 (-0.004) | 1.08 → 1.08 (+0) | 0.000108 → 0.000108 (+0) |
| `tt/1.080V/125C` | 0.50339 → 0.50338 (-0.004) | 0.50339 → 0.50337 (-0.004) | 1.08 → 1.08 (+0) | 0.000756 → 0.000864 (+14.286) |
| `tt/1.200V/-40C` | 0.49991 → 0.49988 (-0.004) | 0.49991 → 0.49988 (-0.004) | 1.2 → 1.2 (+0) | 0.00024 → 0.00024 (+0) |
| `tt/1.200V/27C` | 0.50131 → 0.50129 (-0.004) | 0.50131 → 0.50129 (-0.004) | 1.2 → 1.2 (+0) | 0.00084 → 0.00072 (-14.286) |
| `tt/1.200V/125C` | 0.5049 → 0.50488 (-0.004) | 0.5049 → 0.50488 (-0.004) | 1.2 → 1.2 (+0) | 0 → 0 (+0) |
| `tt/1.320V/-40C` | 0.50102 → 0.50099 (-0.005) | 0.50102 → 0.50099 (-0.005) | 1.32 → 1.32 (+0) | 0 → 0 (+0) |
| `tt/1.320V/27C` | 0.50258 → 0.50256 (-0.005) | 0.50258 → 0.50256 (-0.005) | 1.32 → 1.32 (+0) | 0 → 0 (+0) |
| `tt/1.320V/125C` | 0.50625 → 0.50623 (-0.004) | 0.50625 → 0.50623 (-0.004) | 1.32 → 1.32 (+0) | 0.000264 → 0.000396 (+50) |
| `ss/1.080V/-40C` | 0.49903 → 0.49901 (-0.003) | 0.49903 → 0.49901 (-0.003) | 1.08 → 1.08 (+0) | 0.000108 → 0.000108 (+0) |
| `ss/1.080V/27C` | 0.49971 → 0.49969 (-0.003) | 0.49971 → 0.49969 (-0.003) | 1.08 → 1.08 (+0) | 0.000972 → 0.00108 (+11.111) |
| `ss/1.080V/125C` | 0.5024 → 0.50238 (-0.003) | 0.5024 → 0.50238 (-0.003) | 1.08 → 1.08 (+0) | 0.000756 → 0.000756 (+0) |
| `ss/1.200V/-40C` | 0.49994 → 0.49992 (-0.003) | 0.49994 → 0.49992 (-0.003) | 1.2 → 1.2 (+0) | 0.00084 → 0.00096 (+14.286) |
| `ss/1.200V/27C` | 0.50088 → 0.50087 (-0.003) | 0.50088 → 0.50087 (-0.003) | 1.2 → 1.2 (+0) | 0.00036 → 0.00036 (+0) |
| `ss/1.200V/125C` | 0.50378 → 0.50376 (-0.003) | 0.50378 → 0.50376 (-0.003) | 1.2 → 1.2 (+0) | 0 → 0 (+0) |
| `ss/1.320V/-40C` | 0.50087 → 0.50085 (-0.004) | 0.50087 → 0.50085 (-0.004) | 1.32 → 1.32 (+0) | 0.00066 → 0.00066 (+0) |
| `ss/1.320V/27C` | 0.50202 → 0.502 (-0.004) | 0.50202 → 0.502 (-0.004) | 1.32 → 1.32 (+0) | 0.000132 → 0.000132 (+0) |
| `ss/1.320V/125C` | 0.50504 → 0.50502 (-0.004) | 0.50504 → 0.50502 (-0.004) | 1.32 → 1.32 (+0) | 0 → 0 (+0) |
| `ff/1.080V/-40C` | 0.49922 → 0.4992 (-0.005) | 0.49922 → 0.4992 (-0.005) | 1.08 → 1.08 (+0) | 0.000432 → 0.000324 (-25) |
| `ff/1.080V/27C` | 0.50088 → 0.50086 (-0.005) | 0.50088 → 0.50086 (-0.005) | 1.08 → 1.08 (+0) | 0.000108 → 0 (-100) |
| `ff/1.080V/125C` | 0.50518 → 0.50516 (-0.004) | 0.50518 → 0.50516 (-0.004) | 1.08 → 1.08 (+0) | 0.000648 → 0.00054 (-16.667) |
| `ff/1.200V/-40C` | 0.50056 → 0.50053 (-0.005) | 0.50056 → 0.50053 (-0.005) | 1.2 → 1.2 (+0) | 0 → 0.00012 (+0) |
| `ff/1.200V/27C` | 0.50242 → 0.50239 (-0.005) | 0.50242 → 0.50239 (-0.005) | 1.2 → 1.2 (+0) | 0.00108 → 0.00096 (-11.111) |
| `ff/1.200V/125C` | 0.50675 → 0.50673 (-0.005) | 0.50675 → 0.50672 (-0.005) | 1.2 → 1.2 (+0) | 0.00084 → 0.00084 (+0) |
| `ff/1.320V/-40C` | 0.50181 → 0.50178 (-0.006) | 0.50181 → 0.50178 (-0.006) | 1.32 → 1.32 (+0) | 0.00066 → 0.000924 (+40) |
| `ff/1.320V/27C` | 0.50381 → 0.50378 (-0.006) | 0.50381 → 0.50378 (-0.006) | 1.32 → 1.32 (+0) | 0.000528 → 0.000528 (+0) |
| `ff/1.320V/125C` | 0.50813 → 0.50811 (-0.005) | 0.50813 → 0.50811 (-0.005) | 1.32 → 1.32 (+0) | 0.000792 → 0.00066 (-16.667) |
| `sf/1.080V/-40C` | 0.4996 → 0.49959 (-0.003) | 0.4996 → 0.49959 (-0.003) | 1.08 → 1.08 (+0) | 0.000432 → 0.000108 (-75) |
| `sf/1.080V/27C` | 0.50069 → 0.50067 (-0.003) | 0.50069 → 0.50067 (-0.003) | 1.08 → 1.08 (+0) | 0.000108 → 0 (-100) |
| `sf/1.080V/125C` | 0.50396 → 0.50394 (-0.003) | 0.50396 → 0.50394 (-0.003) | 1.08 → 1.08 (+0) | 0 → 0 (+0) |
| `sf/1.200V/-40C` | 0.50063 → 0.50061 (-0.004) | 0.50063 → 0.50061 (-0.004) | 1.2 → 1.2 (+0) | 0.00144 → 0 (-100) |
| `sf/1.200V/27C` | 0.50194 → 0.50192 (-0.004) | 0.50194 → 0.50192 (-0.004) | 1.2 → 1.2 (+0) | 0.00012 → 0.00012 (+0) |
| `sf/1.200V/125C` | 0.50532 → 0.5053 (-0.004) | 0.50532 → 0.5053 (-0.004) | 1.2 → 1.2 (+0) | 0.0006 → 0.0006 (+0) |
| `sf/1.320V/-40C` | 0.50165 → 0.50162 (-0.004) | 0.50165 → 0.50162 (-0.004) | 1.32 → 1.32 (+0) | 0 → 0 (+0) |
| `sf/1.320V/27C` | 0.50311 → 0.50308 (-0.004) | 0.50311 → 0.50308 (-0.004) | 1.32 → 1.32 (+0) | 0.000396 → 0.000396 (+0) |
| `sf/1.320V/125C` | 0.50652 → 0.5065 (-0.004) | 0.50652 → 0.5065 (-0.004) | 1.32 → 1.32 (+0) | 0.001584 → 0.003168 (+100) |
| `fs/1.080V/-40C` | 0.49817 → 0.49815 (-0.004) | 0.49817 → 0.49815 (-0.004) | 1.08 → 1.08 (+0) | 0.000216 → 0.000216 (+0) |
| `fs/1.080V/27C` | 0.49938 → 0.49936 (-0.004) | 0.49938 → 0.49936 (-0.004) | 1.08 → 1.08 (+0) | 0.000972 → 0.00108 (+11.111) |
| `fs/1.080V/125C` | 0.50306 → 0.50304 (-0.004) | 0.50306 → 0.50304 (-0.004) | 1.08 → 1.08 (+0) | 0.000216 → 0.000216 (+0) |
| `fs/1.200V/-40C` | 0.4994 → 0.49938 (-0.005) | 0.4994 → 0.49938 (-0.005) | 1.2 → 1.2 (+0) | 0 → 0.00012 (+0) |
| `fs/1.200V/27C` | 0.50087 → 0.50085 (-0.005) | 0.50087 → 0.50085 (-0.005) | 1.2 → 1.2 (+0) | 0.00012 → 0.00012 (+0) |
| `fs/1.200V/125C` | 0.50472 → 0.5047 (-0.004) | 0.50472 → 0.5047 (-0.004) | 1.2 → 1.2 (+0) | 0.0006 → 0.0006 (+0) |
| `fs/1.320V/-40C` | 0.5006 → 0.50058 (-0.005) | 0.5006 → 0.50058 (-0.005) | 1.32 → 1.32 (+0) | 0.000132 → 0 (-100) |
| `fs/1.320V/27C` | 0.50228 → 0.50225 (-0.005) | 0.50228 → 0.50225 (-0.005) | 1.32 → 1.32 (+0) | 0.000792 → 0.000528 (-33.333) |
| `fs/1.320V/125C` | 0.50622 → 0.5062 (-0.005) | 0.50622 → 0.5062 (-0.005) | 1.32 → 1.32 (+0) | 0.001188 → 0.001056 (-11.111) |

Each cell is `schematic → extracted (delta %)` and **bold** marks a side that misses its own limit. `delta %` is `klt pex`'s `100 (extracted − schematic) / |schematic|`, so it is noise where the schematic value is near zero (leakage at pA levels, the µV hysteresis). The complete rows, limits and per-side statuses are in the reports' `delta[]`; the TX pin's T-24 is supplementary to the receiver pin's.
<!-- /delta-tables -->

**T-24, the `PEX` leg.** `spec/target-spec.md` binds T-24 at the receiver pin, ≤ 100 fF, with
"`PEX` after layout" as its evidence. As recorded, the receiver pin reads 101.4–116.2 fF: over
the bound at all 45 corners and all three biases, by 1.4 fF at the least (`ff/1.320V/-40C`, pad
at 0) and 16.2 fF at the most (`ss/1.200V/-40C`, pad at VDDIO/2), while the schematic leg passes
every one of those 135 rows (57.0–86.6 fF). The row is therefore graded failing. It is not yet
the pin's post-layout capacitance: the same netlist reads 71.04 fF or 133.30 fF at
`tt/1.200V/27C` in a bench that does not, or does, hold the substrate at AC ground (point 2).
The clock RX pins have no leg here.

**T-08.** 40–80 Ω, all PVT-FULL. On the DR-0040 stream (`40c21f25…`, `records/20261213T160125Z/`),
T-08 passes extracted at all 45 corners on both the data TX cell (`aib_io_tx`: 45.21–77.45 Ω
pull-up, 47.43–75.80 Ω pull-down; 90/90 pass) and the forwarded-clock TX pair cell (`aib_io_tx_clk`:
45.21–77.45 Ω pull-up, 47.44–75.81 Ω pull-down on both CLK and CLKB across both complementary drive
polarities; 180/180 pass). Worst-case margin at `ss/1.080V/125C` is 2.55 Ω pull-up and 4.19 Ω
pull-down below 80 Ω, and at `ff/1.320V/-40C` is 5.21 Ω pull-up and 7.43 Ω pull-down above 40 Ω.
On the superseded pre-DR-0040 stream (`records/20261210T210852Z/`), the driver missed 80 Ω at
`ss/1.080V/125C` (83.50 Ω pull-up, 83.41 Ω pull-down) and `ss/1.080V/27C` (80.39 Ω pull-up);
[DR-0040](../../spec/decisions/0040-t08-post-layout-output-path.md) records the layout disposition.

**T-06, T-07, T-11 and T-28** pass extracted at every corner on the legs that carry them. T-28
moves by 0.1–0.2 %, the receiver threshold by −0.006 %, and T-07's largest extracted value is
0.842 µA on the TX pin and 0.171 µA on the RX pin against the 1 µA screen.

### The link legs: both ends extracted in one run

Record `records/20261213T161444Z/` is the link campaign on the DR-0040 stream (`40c21f25…`),
and `records/20261213T064802Z/` is its superseded pre-DR-0040 predecessor on `d44ff0ab…` (kept below
as history). Both ran on the batch fleet under the pinned klt 0.10.0 (`--wait-for-capacity 600`).
`--top` is repeatable since 0.10.0, so each family's bench ran once with every drawn cell extracted:
`aib_io_tx`, `aib_io_rx` and the two clock pair cells, each on its own, concatenated into the one
netlist the bench's DUT `.include` was re-pointed at. In that netlist the three pin-leg cells are
the pin legs' extractions byte for byte (`tops[].extraction.netlist_sha256` is `322a8bd2…`,
`0637114f…`, and `b13a338f…`, which `test_pex_benches.py` checks against the DR-0040 pin-leg record
above), so the link legs extract the cells the pin legs measured. Each cell is extracted
independently of the others: no parasitic is modelled between cells, so the inter-cell routing and
the shared rails of the column are in neither campaign. The link request was handed to `klt pex` in
place, so its report names `benches/request_link_<family>.json` as a repo-scoped input.

What each bench is: the family's schematic link bench with every cell swapped for the drawn cell
that holds it. Lanes A and B of `tb_body.inc` are the drawn `aib_io_tx` and `aib_io_rx`; its two
`lane_clk` instances are the drawn clock pair cells, two units sharing OE, PUN, PD and the rails as
those instances tied them, with the committed inverter receiver (#398). `tb_clock_path.cir` is the
same clock pair plus its one T-02 data lane on the drawn unit cells. The declared channel is the
schematic benches' own, `spec/channel/channel_rc.cir` and `sim/harness/channel_link.inc` inlined
verbatim at nominal `kr = kc = 1` with `ch_device_load = 0`; no second channel is defined. The
requests are the family builders' own (`gen_channel_eye.py`, `gen_clock_path.py`): corner grid,
analysis, measurement names, limits and T-01's reference stimulus, unchanged. Two things differ
from the schematic benches and are stated rather than hidden: the CH request's `timeout_s` is 1160 s
instead of 2400 s, the largest timeout under which the fleet still packs three corners per job
(`run_pex.sh delta` submits `--max-units-per-job 3`); and in the clock-path bench `rxc`/`rxcb` are
the RX pad pins, where the schematic bench had the receivers' PADI nodes behind the ESD resistor, so
its two report-only T-04 `pin` levels read the pad.

#### Archived link campaign (`records/20261213T161444Z/`, DR-0040 stream `40c21f25…`)

<!-- delta-tables:layout/pex/records/20261213T161444Z -->
Source: `layout/pex/records/20261213T161444Z/` (`channel_eye.pex.report.json`, `clock_path.pex.report.json`), klt 0.10.0, input `40c21f25…`. Derived from the record's `delta[]` by `python3 -I layout/pex/delta_tables.py layout/pex/records/20261213T161444Z`; CI fails when this block differs from what that prints.

### channel-eye link leg (`channel_eye`) summary

4410 delta rows over 45 corners: 4409 pass, 1 fail, 0 error on the extracted side; `schematic_failed` is 0.

| Row | Measurement | Limit | Pass | Fail | Error | Schematic min … max | Extracted min … max | Δ min … max | Binding corner (extracted) |
|---|---|---|---:|---:|---:|---|---|---|---|
| T-01 | `t01_dout_edges_a` | — | 45 | 0 | 0 | 57 … 57 | 31 … 57 | -45.614 … +0 | — |
| T-01 | `t01_dout_edges_b` | — | 45 | 0 | 0 | 57 … 57 | 31 … 57 | -45.614 … +0 | — |
| T-01 | `t01_bit_err_ph00` | — | 45 | 0 | 0 | 0 … 64 | 0 … 64 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph01` | — | 45 | 0 | 0 | 0 … 64 | 0 … 64 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph02` | — | 45 | 0 | 0 | 0 … 64 | 0 … 64 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph03` | — | 45 | 0 | 0 | 0 … 0 | 0 … 64 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph04` | — | 45 | 0 | 0 | 0 … 0 | 0 … 64 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph05` | — | 45 | 0 | 0 | 0 … 64 | 0 … 64 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph06` | — | 45 | 0 | 0 | 0 … 64 | 0 … 64 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph07` | — | 45 | 0 | 0 | 0 … 128 | 0 … 64 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph08` | — | 45 | 0 | 0 | 0 … 128 | 0 … 64 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph09` | — | 45 | 0 | 0 | 0 … 128 | 0 … 128 | -100 … +100 | — |
| T-01 | `t01_bit_err_ph10` | — | 45 | 0 | 0 | 0 … 128 | 0 … 128 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph11` | — | 45 | 0 | 0 | 64 … 128 | 0 … 128 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph12` | — | 45 | 0 | 0 | 64 … 128 | 32 … 128 | -50 … +0 | — |
| T-01 | `t01_bit_err_ph13` | — | 45 | 0 | 0 | 64 … 128 | 64 … 128 | -50 … +0 | — |
| T-01 | `t01_bit_err_ph14` | — | 45 | 0 | 0 | 64 … 128 | 64 … 128 | -50 … +0 | — |
| T-01 | `t01_bit_err_ph15` | — | 45 | 0 | 0 | 64 … 128 | 64 … 128 | -50 … +0 | — |
| T-01 | `t01_bit_err_ph16` | — | 45 | 0 | 0 | 64 … 128 | 64 … 128 | -50 … +0 | — |
| T-01 | `t01_bit_err_ph17` | — | 45 | 0 | 0 | 64 … 128 | 64 … 128 | -50 … +0 | — |
| T-01 | `t01_bit_err_ph18` | — | 45 | 0 | 0 | 64 … 128 | 64 … 128 | -50 … +0 | — |
| T-01 | `t01_bit_err_ph19` | — | 45 | 0 | 0 | 64 … 128 | 64 … 128 | -50 … +0 | — |
| T-01 | `t01_bit_errors` | ≤ 0 count | 44 | 1 | 0 | 0 … 0 | 0 … 32 | +0 … +0 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (**32** count) |
| T-01 | `t01_open_phases` | — | 45 | 0 | 0 | 5 … 11 | 0 … 11 | -100 … +33.333 | — |
| T-01 | `t01_samples_compared` | 2539.5 – 2540.5 count | 45 | 0 | 0 | 2540 … 2540 | 2540 … 2540 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (2540 count) |
| T-09 | `t09_over_a` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0070447 … 0.015445 | 0.010437 … 0.017339 | +5.549 … +48.159 | mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.017339 ratio) |
| T-09 | `t09_under_a` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0082724 … 0.018963 | 0.010396 … 0.019628 | +2.082 … +25.665 | mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.019628 ratio) |
| T-09 | `t09_longest_over_a` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_longest_under_a` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_over_b` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.007031 … 0.014985 | 0.0104 … 0.017097 | +5.021 … +47.919 | mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.017097 ratio) |
| T-09 | `t09_under_b` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0082727 … 0.018963 | 0.010396 … 0.019633 | +2.082 … +25.66 | mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.019633 ratio) |
| T-09 | `t09_longest_over_b` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_longest_under_b` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_over_c` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0069293 … 0.014851 | 0.010218 … 0.017043 | +5.639 … +47.463 | mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.017043 ratio) |
| T-09 | `t09_under_c` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0082727 … 0.018956 | 0.010407 … 0.019641 | +0.944 … +25.804 | mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.019641 ratio) |
| T-09 | `t09_longest_over_c` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_longest_under_c` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_over_cb` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0070447 … 0.015445 | 0.010448 … 0.017409 | +7.063 … +48.307 | mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.017409 ratio) |
| T-09 | `t09_under_cb` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0082685 … 0.018956 | 0.010418 … 0.019624 | +0.722 … +25.991 | mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.019624 ratio) |
| T-09 | `t09_longest_over_cb` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_longest_under_cb` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-15 | `t15_ar_bf_long` | -6e-11 – 6e-11 s | 45 | 0 | 0 | -8.7069e-12 … 9.6483e-12 | -4.9306e-12 … 1.596e-11 | +19.128 … +1911.29 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (1.596e-11 s) |
| T-15 | `t15_ar_bf_short` | -6e-11 – 6e-11 s | 45 | 0 | 0 | -9.2063e-12 … 9.0288e-12 | -5.4581e-12 … 1.4662e-11 | +15.704 … +61713.6 | mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C (1.4662e-11 s) |
| T-15 | `t15_af_br_long` | -6e-11 – 6e-11 s | 45 | 0 | 0 | -9.6957e-12 … 8.6678e-12 | -1.6061e-11 … 4.8891e-12 | -1640.28 … -19.407 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (-1.6061e-11 s) |
| T-15 | `t15_af_br_short` | -6e-11 – 6e-11 s | 45 | 0 | 0 | -9.0289e-12 … 9.2063e-12 | -1.4662e-11 … 5.458e-12 | -61787.1 … -15.705 | mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C (-1.4662e-11 s) |
| T-16 | `t16_dr_cr_long` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.961e-10 … 5.0433e-10 | 4.9758e-10 … 5.0698e-10 | +0.089 … +0.881 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (5.0698e-10 s) |
| T-16 | `t16_dr_cr_short` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.961e-10 … 5.0433e-10 | 4.9758e-10 … 5.0698e-10 | +0.088 … +0.876 | mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C (5.0698e-10 s) |
| T-16 | `t16_dr_cf_long` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.961e-10 … 5.0433e-10 | 4.976e-10 … 5.0703e-10 | +0.092 … +0.889 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (5.0703e-10 s) |
| T-16 | `t16_dr_cf_short` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.961e-10 … 5.0433e-10 | 4.976e-10 … 5.0701e-10 | +0.091 … +0.883 | mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C (5.0701e-10 s) |
| T-16 | `t16_df_cr_long` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.9481e-10 … 5.0491e-10 | 4.913e-10 … 5.0262e-10 | -1.062 … -0.099 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (4.913e-10 s) |
| T-16 | `t16_df_cr_short` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.953e-10 … 5.0531e-10 | 4.9232e-10 … 5.0304e-10 | -0.983 … -0.077 | mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C (4.9232e-10 s) |
| T-16 | `t16_df_cf_long` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.9463e-10 … 5.0477e-10 | 4.9096e-10 … 5.0249e-10 | -1.077 … -0.104 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (4.9096e-10 s) |
| T-16 | `t16_df_cf_short` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.953e-10 … 5.0531e-10 | 4.9234e-10 … 5.0306e-10 | -0.975 … -0.074 | mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C (4.9234e-10 s) |
| T-18 | `eye_win_00` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 0.0001006 … 0.025706 | -95.06 … +12174.4 | — |
| T-18 | `eye_win_01` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 0.0001006 … 0.025706 | -95.06 … +12174.4 | — |
| T-18 | `eye_win_02` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 0.0001006 … 0.025706 | -95.06 … +12174.4 | — |
| T-18 | `eye_win_03` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 0.0001006 … 0.025706 | -95.06 … +12174.4 | — |
| T-18 | `eye_win_04` | — | 45 | 0 | 0 | 3.4112e-5 … 0.35362 | 0.0001006 … 0.10497 | -99.654 … +12174.4 | — |
| T-18 | `eye_win_05` | — | 45 | 0 | 0 | 3.4112e-5 … 0.60013 | 0.0001006 … 0.46251 | -99.887 … +12174.4 | — |
| T-18 | `eye_win_06` | — | 45 | 0 | 0 | 0.00067415 … 0.64939 | 0.0001006 … 0.60855 | -99.154 … -6.289 | — |
| T-18 | `eye_win_07` | — | 45 | 0 | 0 | 0.19629 … 0.65819 | 0.0001006 … 0.63992 | -99.955 … -2.775 | — |
| T-18 | `eye_win_08` | — | 45 | 0 | 0 | 0.36346 … 0.65966 | 0.15279 … 0.65341 | -57.961 … -0.947 | — |
| T-18 | `eye_win_09` | — | 45 | 0 | 0 | 0.46075 … 0.65987 | 0.30894 … 0.65727 | -32.949 … -0.394 | — |
| T-18 | `eye_win_10` | — | 45 | 0 | 0 | 0.50546 … 0.65996 | 0.41226 … 0.65849 | -18.44 … -0.222 | — |
| T-18 | `eye_win_11` | — | 45 | 0 | 0 | 0.52644 … 0.65997 | 0.47705 … 0.6588 | -9.382 … -0.178 | — |
| T-18 | `eye_win_12` | — | 45 | 0 | 0 | 0.53391 … 0.65999 | 0.50712 … 0.65896 | -5.019 … -0.154 | — |
| T-18 | `eye_win_13` | — | 45 | 0 | 0 | 0.53745 … 0.65921 | 0.52391 … 0.65896 | -2.521 … -0.031 | — |
| T-18 | `eye_win_14` | — | 45 | 0 | 0 | 0.53889 … 0.65921 | 0.53153 … 0.65899 | -1.365 … -0.021 | — |
| T-18 | `eye_win_15` | — | 45 | 0 | 0 | 0.41277 … 0.65114 | 0.53545 … 0.65902 | -0.65 … +43.379 | — |
| T-18 | `eye_win_16` | — | 45 | 0 | 0 | 0.0002838 … 0.49725 | 0.0027114 … 0.53833 | -19.732 … +73811 | — |
| T-18 | `eye_win_17` | — | 45 | 0 | 0 | 0.00026164 … 0.25677 | 0.00030988 … 0.43526 | -95.06 … +19884.8 | — |
| T-18 | `eye_win_18` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 0.00022028 … 0.22193 | -95.06 … +31347.1 | — |
| T-18 | `eye_win_19` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 0.00022028 … 0.025706 | -95.06 … +12174.4 | — |
| T-18 | `eye_mx_01` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 0.0001006 … 0.025706 | -95.06 … +12174.4 | — |
| T-18 | `eye_mx_02` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 0.0001006 … 0.025706 | -95.06 … +12174.4 | — |
| T-18 | `eye_mx_03` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 0.0001006 … 0.025706 | -95.06 … +12174.4 | — |
| T-18 | `eye_mx_04` | — | 45 | 0 | 0 | 3.4112e-5 … 0.35362 | 0.0001006 … 0.10497 | -99.654 … +12174.4 | — |
| T-18 | `eye_mx_05` | — | 45 | 0 | 0 | 3.4112e-5 … 0.60013 | 0.0001006 … 0.46251 | -99.887 … +12174.4 | — |
| T-18 | `eye_mx_06` | — | 45 | 0 | 0 | 0.00067415 … 0.64939 | 0.0001006 … 0.60855 | -99.154 … -6.289 | — |
| T-18 | `eye_mx_07` | — | 45 | 0 | 0 | 0.19629 … 0.65819 | 0.0001006 … 0.63992 | -99.955 … -2.775 | — |
| T-18 | `eye_mx_08` | — | 45 | 0 | 0 | 0.36346 … 0.65966 | 0.15279 … 0.65341 | -57.961 … -0.947 | — |
| T-18 | `eye_mx_09` | — | 45 | 0 | 0 | 0.46075 … 0.65987 | 0.30894 … 0.65727 | -32.949 … -0.394 | — |
| T-18 | `eye_mx_10` | — | 45 | 0 | 0 | 0.50546 … 0.65996 | 0.41226 … 0.65849 | -18.44 … -0.222 | — |
| T-18 | `eye_mx_11` | — | 45 | 0 | 0 | 0.52644 … 0.65997 | 0.47705 … 0.6588 | -9.382 … -0.178 | — |
| T-18 | `eye_mx_12` | — | 45 | 0 | 0 | 0.53391 … 0.65999 | 0.50712 … 0.65896 | -5.019 … -0.154 | — |
| T-18 | `eye_mx_13` | — | 45 | 0 | 0 | 0.53745 … 0.65999 | 0.52391 … 0.65896 | -2.521 … -0.154 | — |
| T-18 | `eye_mx_14` | — | 45 | 0 | 0 | 0.53889 … 0.65999 | 0.53153 … 0.65899 | -1.365 … -0.129 | — |
| T-18 | `eye_mx_15` | — | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53545 … 0.65902 | -0.65 … -0.059 | — |
| T-18 | `eye_mx_16` | — | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53713 … 0.65902 | -0.339 … -0.059 | — |
| T-18 | `eye_mx_17` | — | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53713 … 0.65902 | -0.339 … -0.059 | — |
| T-18 | `eye_mx_18` | — | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53713 … 0.65902 | -0.339 … -0.059 | — |
| T-18 | `eye_h_best_v` | — | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53713 … 0.65902 | -0.339 … -0.059 | — |
| T-18 | `t18_eye_windows_open` | ≥ 1 count | 45 | 0 | 0 | 11 … 12 | 11 … 12 | -8.333 … +9.091 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (11 count) |
| T-18 | `t18_eye_height_ok_v` | ≥ 0.09 V | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53713 … 0.65902 | -0.339 … -0.059 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C (0.53713 V) |
| T-26 | `t26_energy_per_bit_simulated_j` | ≤ 1e-12 J | 45 | 0 | 0 | 3.8964e-13 … 7.0709e-13 | 4.4838e-13 … 7.8904e-13 | +11.562 … +15.076 | mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C (7.8904e-13 J) |
| T-26 | `e_lane_a_tx_j` | — | 45 | 0 | 0 | 3.6866e-11 … 6.1445e-11 | 4.2977e-11 … 6.9678e-11 | +13.399 … +16.576 | — |
| T-26 | `e_lane_a_rx_j` | — | 45 | 0 | 0 | 5.1307e-12 … 1.8405e-11 | 5.1976e-12 … 1.8809e-11 | +1.305 … +4.438 | — |
| T-26 | `e_clock_lane_j` | — | 45 | 0 | 0 | 1.4974e-10 … 2.4974e-10 | 1.7539e-10 … 2.8451e-10 | +13.923 … +17.13 | — |

### clock-path link leg (`clock_path`) summary

675 delta rows over 45 corners: 671 pass, 0 fail, 4 error on the extracted side; `schematic_failed` is 0.

| Row | Measurement | Limit | Pass | Fail | Error | Schematic min … max | Extracted min … max | Δ min … max | Binding corner (extracted) |
|---|---|---|---:|---:|---:|---|---|---|---|
| T-02 | `t02_dr_cr` | — | 44 | 0 | 1 | 4.0008e-10 … 5.0272e-10 | 3.6231e-10 … 5.7288e-10 | -9.44 … +23.768 | — |
| T-02 | `t02_df_cf` | — | 44 | 0 | 1 | -2.1368e-10 … 3.7002e-10 | -3.9721e-10 … 2.874e-10 | -1469.8 … +0 | — |
| T-02 | `t02_cr_df` | — | 44 | 0 | 1 | 6.1819e-10 … 1.2006e-9 | 7.0166e-10 … 1.3934e-9 | +0 … +32.291 | — |
| T-02 | `t02_cf_dr` | — | 44 | 0 | 1 | 5.1038e-10 … 6.0686e-10 | 4.3088e-10 … 6.3913e-10 | -21.407 … +5.411 | — |
| T-04 | `t04_xlevel_pin_r_v` | — | 45 | 0 | 0 | -0.045709 … 0.034627 | -0.031088 … 0.052015 | +31.986 … +46624.3 | — |
| T-04 | `t04_xlevel_pin_f_v` | — | 45 | 0 | 0 | -0.045709 … 0.034627 | -0.029455 … 0.053504 | +35.56 … +49947.4 | — |
| T-04 | `t04_xlevel_out_r_v` | — | 45 | 0 | 0 | -0.34773 … -0.065428 | -0.26235 … 0.021641 | +20.159 … +133.076 | — |
| T-04 | `t04_xlevel_out_f_v` | — | 45 | 0 | 0 | -0.34773 … -0.065428 | -0.25288 … 0.036498 | +23.773 … +155.783 | — |
| T-04 | `t04_latency_s` | — | 45 | 0 | 0 | 1.7915e-10 … 4.0299e-10 | 2.1346e-10 … 4.9019e-10 | +18.855 … +21.636 | — |
| T-17 | `t17_hi_c` | — | 45 | 0 | 0 | 9.9171e-10 … 1.0062e-9 | 9.9608e-10 … 1.0157e-9 | +0.186 … +1.094 | — |
| T-17 | `t17_per_c` | — | 45 | 0 | 0 | 2e-9 … 2e-9 | 2e-9 … 2e-9 | +0 … +0 | — |
| T-17 | `t17_dcd_c` | -0.03 – 0.03 ratio | 45 | 0 | 0 | -0.0041434 … 0.0030919 | -0.0019609 … 0.0078443 | +38.173 … +15344.1 | mos_ss/vdd_rx=1.080_vdd_tx=1.080V/27C (0.0078443 ratio) |
| T-17 | `t17_hi_cb` | — | 45 | 0 | 0 | 9.9171e-10 … 1.0062e-9 | 9.9532e-10 … 1.0144e-9 | +0.136 … +0.968 | — |
| T-17 | `t17_per_cb` | — | 45 | 0 | 0 | 2e-9 … 2e-9 | 2e-9 … 2e-9 | +0 … +0 | — |
| T-17 | `t17_dcd_cb` | -0.03 – 0.03 ratio | 45 | 0 | 0 | -0.0041434 … 0.0030919 | -0.0023399 … 0.0072144 | +26.222 … +13642.8 | mos_ss/vdd_rx=1.080_vdd_tx=1.080V/27C (0.0072144 ratio) |

### channel-eye link leg: T-01, columns 1–12 of 25

| Corner | `t01_dout_edges_a` (count) | `t01_dout_edges_b` (count) | `t01_bit_err_ph00` (count) | `t01_bit_err_ph01` (count) | `t01_bit_err_ph02` (count) | `t01_bit_err_ph03` (count) | `t01_bit_err_ph04` (count) | `t01_bit_err_ph05` (count) | `t01_bit_err_ph06` (count) | `t01_bit_err_ph07` (count) | `t01_bit_err_ph08` (count) | `t01_bit_err_ph09` (count) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) | 128 → 64 (+-64) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 57 → 31 (+-26) | 57 → 31 (+-26) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 32 → 64 (+32) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 32 (+32) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) | 128 → 64 (+-64) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 32 (+-32) | 128 → 64 (+-64) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 32 (+-32) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 64 (+64) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 32 → 0 (+-32) | 64 → 0 (+-64) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 32 (+-32) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 128 → 64 (+-64) |

### channel-eye link leg: T-01, columns 13–24 of 25

| Corner | `t01_bit_err_ph10` (count) | `t01_bit_err_ph11` (count) | `t01_bit_err_ph12` (count) | `t01_bit_err_ph13` (count) | `t01_bit_err_ph14` (count) | `t01_bit_err_ph15` (count) | `t01_bit_err_ph16` (count) | `t01_bit_err_ph17` (count) | `t01_bit_err_ph18` (count) | `t01_bit_err_ph19` (count) | `t01_bit_errors` (count) | `t01_open_phases` (count) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 10 (+1) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 11 (+2) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 7 (+1) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 8 (+2) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 64 → 64 (+0) | 64 → 32 (+-32) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 0 → **32** (+32) | 6 → 0 (+-6) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 64 → 0 (+-64) | 64 → 32 (+-32) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 0 → 0 (+0) | 10 → 4 (+-6) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 32 (+-32) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 0 → 0 (+0) | 11 → 9 (+-2) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 0 → 0 (+0) | 8 → 9 (+1) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 112 → 64 (+-48) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 11 (+2) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 7 (+1) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 8 (+2) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 5 → 6 (+1) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 7 (+1) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 8 (+2) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 0 → 0 (+0) | 8 → 6 (+-2) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 0 → 0 (+0) | 8 → 9 (+1) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 11 (+2) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 9 (+1) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 7 (+1) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 8 (+2) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 10 (+1) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 64 → 0 (+-64) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 11 (+2) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 7 (+1) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |

### channel-eye link leg: T-01, columns 25–25 of 25

| Corner | `t01_samples_compared` (count) |
|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 2540 → 2540 (+0) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 2540 → 2540 (+0) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 2540 → 2540 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 2540 → 2540 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 2540 → 2540 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 2540 → 2540 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 2540 → 2540 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 2540 → 2540 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 2540 → 2540 (+0) |

### channel-eye link leg: T-09, columns 1–12 of 16

| Corner | `t09_over_a` (ratio) | `t09_under_a` (ratio) | `t09_longest_over_a` (s) | `t09_longest_under_a` (s) | `t09_over_b` (ratio) | `t09_under_b` (ratio) | `t09_longest_over_b` (s) | `t09_longest_under_b` (s) | `t09_over_c` (ratio) | `t09_under_c` (ratio) | `t09_longest_over_c` (s) | `t09_longest_under_c` (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.015081 → 0.016369 (+0.0012884) | 0.017332 → 0.017699 (+0.00036673) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014685 → 0.015947 (+0.001262) | 0.017332 → 0.017699 (+0.00036666) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014536 → 0.015867 (+0.0013308) | 0.017333 → 0.017636 (+0.00030336) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.014088 → 0.015432 (+0.0013435) | 0.016009 → 0.01652 (+0.00051049) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013626 → 0.015291 (+0.0016647) | 0.016009 → 0.01652 (+0.00051049) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013508 → 0.015228 (+0.0017204) | 0.016001 → 0.01648 (+0.00047837) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.012087 → 0.014478 (+0.0023916) | 0.013048 → 0.014312 (+0.0012634) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011955 → 0.014319 (+0.0023645) | 0.013048 → 0.014312 (+0.0012634) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011724 → 0.014149 (+0.0024251) | 0.013041 → 0.014223 (+0.0011821) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013552 → 0.016773 (+0.0032204) | 0.01573 → 0.017826 (+0.002096) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012908 → 0.016256 (+0.0033486) | 0.01573 → 0.017826 (+0.002096) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012775 → 0.016068 (+0.0032924) | 0.01573 → 0.017849 (+0.002119) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012523 → 0.015787 (+0.0032641) | 0.014017 → 0.016069 (+0.0020521) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01208 → 0.01517 (+0.0030902) | 0.014017 → 0.016069 (+0.0020521) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011837 → 0.014924 (+0.0030876) | 0.014017 → 0.016101 (+0.0020831) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010622 → 0.013786 (+0.0031644) | 0.011422 → 0.013315 (+0.0018932) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010459 → 0.013499 (+0.0030406) | 0.011422 → 0.013315 (+0.0018932) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010171 → 0.013166 (+0.0029955) | 0.011419 → 0.013301 (+0.0018823) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011501 → 0.015417 (+0.0039162) | 0.012937 → 0.015834 (+0.0028971) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010991 → 0.014511 (+0.0035199) | 0.01296 → 0.015834 (+0.0028732) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010905 → 0.014274 (+0.0033696) | 0.01296 → 0.01596 (+0.0029994) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010712 → 0.014356 (+0.0036447) | 0.011969 → 0.014197 (+0.0022281) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010447 → 0.013702 (+0.0032545) | 0.011983 → 0.014197 (+0.0022146) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010255 → 0.013552 (+0.0032968) | 0.011983 → 0.014335 (+0.0023525) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0091259 → 0.012517 (+0.0033915) | 0.010072 → 0.01206 (+0.0019883) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0090663 → 0.01224 (+0.0031734) | 0.010072 → 0.01206 (+0.0019882) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0089341 → 0.011924 (+0.0029895) | 0.010073 → 0.012173 (+0.0021002) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.01446 → 0.016101 (+0.0016413) | 0.017033 → 0.01786 (+0.00082656) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013909 → 0.015259 (+0.00135) | 0.017033 → 0.01786 (+0.00082631) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013818 → 0.0152 (+0.0013816) | 0.017033 → 0.017832 (+0.00079886) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.013433 → 0.014773 (+0.00134) | 0.015244 → 0.015936 (+0.00069193) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01319 → 0.014239 (+0.0010487) | 0.015244 → 0.015936 (+0.00069193) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01314 → 0.01424 (+0.0011001) | 0.015237 → 0.015804 (+0.000567) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.01272 → 0.013426 (+0.0007059) | 0.013423 → 0.013702 (+0.0002794) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012601 → 0.013233 (+0.00063269) | 0.013423 → 0.013702 (+0.0002794) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012456 → 0.013158 (+0.00070233) | 0.013423 → 0.013549 (+0.00012665) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.014885 → 0.016365 (+0.0014797) | 0.016614 → 0.017237 (+0.00062268) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014176 → 0.016011 (+0.0018354) | 0.016614 → 0.017237 (+0.00062268) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014102 → 0.015991 (+0.0018886) | 0.016607 → 0.01719 (+0.00058238) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.013937 → 0.015439 (+0.0015018) | 0.015002 → 0.016011 (+0.0010086) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013436 → 0.015207 (+0.001771) | 0.015002 → 0.016016 (+0.0010136) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013321 → 0.01516 (+0.0018395) | 0.014996 → 0.015999 (+0.0010031) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.012329 → 0.014302 (+0.0019725) | 0.012952 → 0.014145 (+0.0011935) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011935 → 0.01422 (+0.0022853) | 0.012952 → 0.014145 (+0.0011935) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011734 → 0.014195 (+0.0024608) | 0.012945 → 0.014059 (+0.0011142) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.013123 → 0.016676 (+0.0035527) | 0.014334 → 0.016583 (+0.0022494) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012655 → 0.016027 (+0.0033712) | 0.014334 → 0.016583 (+0.0022494) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012516 → 0.015833 (+0.0033173) | 0.01434 → 0.016577 (+0.0022364) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.012429 → 0.01578 (+0.0033513) | 0.013025 → 0.015256 (+0.002231) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01199 → 0.015204 (+0.0032141) | 0.013025 → 0.015256 (+0.002231) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011807 → 0.014961 (+0.0031539) | 0.013023 → 0.015263 (+0.0022401) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.010887 → 0.013957 (+0.0030698) | 0.011426 → 0.013345 (+0.0019192) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010514 → 0.013756 (+0.0032411) | 0.011426 → 0.013345 (+0.0019192) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01039 → 0.013552 (+0.003162) | 0.011422 → 0.013313 (+0.0018916) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.013689 → 0.016874 (+0.0031849) | 0.016726 → 0.018139 (+0.0014136) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013011 → 0.016399 (+0.0033882) | 0.016726 → 0.018139 (+0.0014136) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012869 → 0.016184 (+0.0033154) | 0.016719 → 0.018198 (+0.0014797) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.012362 → 0.015505 (+0.0031428) | 0.01463 → 0.016423 (+0.0017933) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011944 → 0.015168 (+0.0032233) | 0.01463 → 0.016423 (+0.0017933) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0116 → 0.014984 (+0.003384) | 0.01463 → 0.016474 (+0.0018434) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.009858 → 0.013179 (+0.0033208) | 0.010889 → 0.012869 (+0.0019797) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0098323 → 0.01309 (+0.0032578) | 0.010889 → 0.012869 (+0.0019797) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0096743 → 0.012755 (+0.0030812) | 0.010884 → 0.012888 (+0.0020041) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.011138 → 0.015123 (+0.0039845) | 0.013817 → 0.016526 (+0.0027089) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010938 → 0.014423 (+0.0034853) | 0.013859 → 0.016526 (+0.002667) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010796 → 0.014279 (+0.0034828) | 0.013859 → 0.016561 (+0.0027021) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.010406 → 0.013915 (+0.003509) | 0.012349 → 0.014587 (+0.0022374) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0099857 → 0.013535 (+0.0035489) | 0.01236 → 0.014587 (+0.0022265) | 0 → 0 (+0) | 0 → 0 (+0) | 0.009628 → 0.013237 (+0.0036093) | 0.01236 → 0.014655 (+0.0022952) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.0083841 → 0.011763 (+0.0033789) | 0.0096071 → 0.011432 (+0.0018252) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0083315 → 0.01168 (+0.0033489) | 0.0096071 → 0.011432 (+0.0018252) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0080318 → 0.011339 (+0.0033067) | 0.0096076 → 0.01158 (+0.0019723) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.0095285 → 0.01319 (+0.0036618) | 0.011737 → 0.014179 (+0.0024423) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0088238 → 0.012651 (+0.0038271) | 0.011737 → 0.014183 (+0.0024455) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0087985 → 0.012503 (+0.0037048) | 0.011738 → 0.014166 (+0.0024281) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.0085801 → 0.012265 (+0.0036849) | 0.010609 → 0.013008 (+0.0023992) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0084606 → 0.012009 (+0.0035482) | 0.010609 → 0.013008 (+0.0023992) | 0 → 0 (+0) | 0 → 0 (+0) | 0.00832 → 0.011797 (+0.0034775) | 0.01061 → 0.013002 (+0.002392) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0070447 → 0.010437 (+0.0033926) | 0.0082724 → 0.010396 (+0.0021231) | 0 → 0 (+0) | 0 → 0 (+0) | 0.007031 → 0.0104 (+0.0033692) | 0.0082727 → 0.010396 (+0.0021228) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0069293 → 0.010218 (+0.0032888) | 0.0082727 → 0.010407 (+0.0021347) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.015445 → 0.017339 (+0.0018938) | 0.015617 → 0.016045 (+0.0004282) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014985 → 0.017097 (+0.0021128) | 0.015617 → 0.016045 (+0.0004282) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014851 → 0.017043 (+0.0021917) | 0.015617 → 0.015928 (+0.00031057) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.014407 → 0.016535 (+0.0021273) | 0.014475 → 0.014888 (+0.00041266) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013941 → 0.016356 (+0.0024154) | 0.014475 → 0.014888 (+0.00041266) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01363 → 0.016322 (+0.0026918) | 0.014467 → 0.014734 (+0.00026706) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.012081 → 0.015216 (+0.0031343) | 0.01173 → 0.012781 (+0.0010504) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012 → 0.015123 (+0.0031231) | 0.01173 → 0.012781 (+0.0010504) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011825 → 0.014986 (+0.0031606) | 0.011723 → 0.0126 (+0.00087693) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013483 → 0.017087 (+0.003604) | 0.01441 → 0.016257 (+0.0018463) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012657 → 0.01658 (+0.0039233) | 0.01441 → 0.016257 (+0.0018463) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012446 → 0.01644 (+0.0039938) | 0.014404 → 0.016246 (+0.0018423) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012236 → 0.016076 (+0.0038394) | 0.012982 → 0.014737 (+0.0017548) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011986 → 0.015642 (+0.0036555) | 0.012982 → 0.014737 (+0.0017548) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011807 → 0.015374 (+0.0035673) | 0.012982 → 0.014715 (+0.0017325) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010565 → 0.014099 (+0.0035339) | 0.010318 → 0.012006 (+0.0016884) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010488 → 0.01395 (+0.0034617) | 0.010318 → 0.012006 (+0.0016884) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010302 → 0.013627 (+0.003325) | 0.010314 → 0.011972 (+0.0016579) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011478 → 0.015377 (+0.003899) | 0.011926 → 0.01462 (+0.0026945) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010736 → 0.014775 (+0.004039) | 0.012015 → 0.01462 (+0.0026053) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010501 → 0.014562 (+0.0040607) | 0.012015 → 0.014742 (+0.0027268) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010387 → 0.01448 (+0.0040936) | 0.01103 → 0.013185 (+0.0021553) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010183 → 0.013936 (+0.0037529) | 0.01103 → 0.013185 (+0.0021553) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010082 → 0.013608 (+0.0035262) | 0.011021 → 0.013284 (+0.0022631) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0091568 → 0.012776 (+0.0036196) | 0.0089846 → 0.010832 (+0.0018473) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0090312 → 0.012647 (+0.0036163) | 0.0089846 → 0.010832 (+0.0018473) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0087549 → 0.012348 (+0.0035927) | 0.0089858 → 0.010891 (+0.0019051) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.014404 → 0.015584 (+0.0011797) | 0.018963 → 0.019628 (+0.00066458) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013969 → 0.014985 (+0.0010162) | 0.018963 → 0.019633 (+0.00067004) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013922 → 0.014906 (+0.00098432) | 0.018956 → 0.019641 (+0.00068509) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.013544 → 0.014538 (+0.00099381) | 0.017453 → 0.01828 (+0.00082714) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01328 → 0.014188 (+0.00090804) | 0.017453 → 0.018284 (+0.00083042) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013143 → 0.014118 (+0.00097445) | 0.017446 → 0.018293 (+0.00084714) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.011956 → 0.013475 (+0.001519) | 0.014359 → 0.015886 (+0.0015269) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011724 → 0.013363 (+0.0016391) | 0.014359 → 0.015886 (+0.0015269) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011445 → 0.01337 (+0.0019252) | 0.014352 → 0.01586 (+0.0015072) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013601 → 0.016307 (+0.0027057) | 0.016973 → 0.019355 (+0.0023815) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01299 → 0.015588 (+0.0025981) | 0.016973 → 0.019355 (+0.0023815) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012805 → 0.015506 (+0.0027004) | 0.016974 → 0.019458 (+0.0024846) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012632 → 0.015264 (+0.0026317) | 0.015109 → 0.017627 (+0.0025172) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01192 → 0.014787 (+0.0028675) | 0.015109 → 0.017627 (+0.0025172) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011609 → 0.014623 (+0.0030135) | 0.015106 → 0.017726 (+0.0026206) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010586 → 0.013362 (+0.0027761) | 0.012548 → 0.014747 (+0.0021992) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010266 → 0.013077 (+0.0028116) | 0.012548 → 0.014747 (+0.0021992) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0098863 → 0.012842 (+0.0029561) | 0.012544 → 0.014789 (+0.0022446) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011743 → 0.015254 (+0.0035115) | 0.014021 → 0.016971 (+0.0029501) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011059 → 0.014452 (+0.0033932) | 0.014021 → 0.016971 (+0.0029501) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010853 → 0.014317 (+0.0034639) | 0.01401 → 0.016962 (+0.0029517) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010922 → 0.014109 (+0.0031875) | 0.0128 → 0.015523 (+0.0027224) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010194 → 0.013625 (+0.0034309) | 0.0128 → 0.015523 (+0.0027224) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0099598 → 0.0134 (+0.0034397) | 0.012786 → 0.015551 (+0.002766) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0092319 → 0.01218 (+0.0029484) | 0.011182 → 0.013344 (+0.0021627) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0090522 → 0.011913 (+0.0028605) | 0.011182 → 0.013344 (+0.0021627) | 0 → 0 (+0) | 0 → 0 (+0) | 0.008812 → 0.011692 (+0.0028799) | 0.011182 → 0.013477 (+0.0022948) | 0 → 0 (+0) | 0 → 0 (+0) |

### channel-eye link leg: T-09, columns 13–16 of 16

| Corner | `t09_over_cb` (ratio) | `t09_under_cb` (ratio) | `t09_longest_over_cb` (s) | `t09_longest_under_cb` (s) |
|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.015081 → 0.016399 (+0.0013181) | 0.017333 → 0.017647 (+0.00031438) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.014088 → 0.015465 (+0.0013763) | 0.016001 → 0.01647 (+0.00046874) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.012087 → 0.014549 (+0.0024618) | 0.013041 → 0.014197 (+0.0011558) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013552 → 0.016776 (+0.0032237) | 0.01573 → 0.017851 (+0.0021209) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012523 → 0.015796 (+0.003273) | 0.014017 → 0.016095 (+0.0020778) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010622 → 0.013816 (+0.0031944) | 0.011419 → 0.013315 (+0.0018966) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011501 → 0.015417 (+0.0039161) | 0.01293 → 0.015959 (+0.0030296) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010712 → 0.01436 (+0.0036483) | 0.011954 → 0.014352 (+0.0023983) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0091259 → 0.012534 (+0.0034083) | 0.010073 → 0.012183 (+0.0021103) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.01446 → 0.016207 (+0.0017475) | 0.017033 → 0.017833 (+0.00079949) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.013433 → 0.014892 (+0.0014596) | 0.015237 → 0.015804 (+0.00056702) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.01272 → 0.013619 (+0.00089845) | 0.013423 → 0.01352 (+9.685e-5) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.014885 → 0.016382 (+0.0014963) | 0.016607 → 0.017179 (+0.00057189) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.013937 → 0.015467 (+0.0015294) | 0.014996 → 0.015975 (+0.00097905) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.012329 → 0.014372 (+0.0020434) | 0.012945 → 0.014049 (+0.0011034) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.013123 → 0.016675 (+0.0035525) | 0.01434 → 0.016588 (+0.0022481) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.012429 → 0.015785 (+0.0033555) | 0.013023 → 0.015257 (+0.0022344) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.010887 → 0.013983 (+0.0030959) | 0.011422 → 0.013317 (+0.0018952) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.013689 → 0.016889 (+0.0032007) | 0.016719 → 0.018217 (+0.0014986) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.012362 → 0.015528 (+0.0031655) | 0.01463 → 0.016489 (+0.0018591) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.009858 → 0.013221 (+0.0033629) | 0.010884 → 0.01289 (+0.0020065) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.011138 → 0.015131 (+0.0039924) | 0.013801 → 0.01656 (+0.0027587) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.010406 → 0.013922 (+0.0035166) | 0.012339 → 0.014674 (+0.0023348) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.0083841 → 0.011784 (+0.0034004) | 0.0096076 → 0.011583 (+0.0019758) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.0095285 → 0.013196 (+0.0036675) | 0.011738 → 0.014131 (+0.0023929) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.0085801 → 0.012269 (+0.0036886) | 0.01061 → 0.013016 (+0.002406) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0070447 → 0.010448 (+0.0034031) | 0.0082685 → 0.010418 (+0.0021491) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.015445 → 0.017409 (+0.0019637) | 0.015617 → 0.015937 (+0.0003198) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.014407 → 0.016611 (+0.0022034) | 0.014467 → 0.014734 (+0.00026743) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.012081 → 0.015338 (+0.0032572) | 0.011723 → 0.012598 (+0.00087509) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013483 → 0.017104 (+0.0036213) | 0.014404 → 0.016248 (+0.0018448) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012236 → 0.016099 (+0.0038628) | 0.012982 → 0.014731 (+0.0017485) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010565 → 0.014145 (+0.0035798) | 0.010314 → 0.011988 (+0.0016738) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011478 → 0.015382 (+0.0039036) | 0.011929 → 0.014749 (+0.0028206) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010387 → 0.014491 (+0.0041045) | 0.011021 → 0.013303 (+0.0022826) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0091568 → 0.012799 (+0.0036425) | 0.0089858 → 0.010903 (+0.0019177) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.014404 → 0.015583 (+0.001179) | 0.018956 → 0.019624 (+0.00066846) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.013544 → 0.014534 (+0.00098986) | 0.017446 → 0.018277 (+0.00083161) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.011956 → 0.013498 (+0.0015425) | 0.014352 → 0.015832 (+0.0014801) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013601 → 0.01631 (+0.0027087) | 0.016974 → 0.019464 (+0.0024903) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012632 → 0.015268 (+0.0026359) | 0.015106 → 0.017722 (+0.0026166) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010586 → 0.013374 (+0.0027881) | 0.012544 → 0.014783 (+0.0022385) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011743 → 0.015264 (+0.0035209) | 0.01401 → 0.016971 (+0.0029602) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010922 → 0.014118 (+0.0031964) | 0.012786 → 0.015541 (+0.0027554) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0092319 → 0.012191 (+0.0029587) | 0.011182 → 0.013484 (+0.0023019) | 0 → 0 (+0) | 0 → 0 (+0) |

### channel-eye link leg: T-15

| Corner | `t15_ar_bf_long` (s) | `t15_ar_bf_short` (s) | `t15_af_br_long` (s) | `t15_af_br_short` (s) |
|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | -5.8764e-13 → 5.2825e-12 (+5.8701e-12) | -1.2245e-12 → 4.3646e-12 (+5.5891e-12) | 5.3756e-13 → -5.3537e-12 (+-5.8913e-12) | 1.2245e-12 → -4.3657e-12 (+-5.5902e-12) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 7.9178e-13 → 7.1645e-12 (+6.3727e-12) | 9.7611e-15 → 6.0337e-12 (+6.0239e-12) | -8.5262e-13 → -7.2509e-12 (+-6.3983e-12) | -9.7515e-15 → -6.0349e-12 (+-6.0251e-12) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 8.7553e-13 → 6.2162e-12 (+5.3407e-12) | -4.631e-14 → 4.851e-12 (+4.8973e-12) | -9.4078e-13 → -6.3131e-12 (+-5.3723e-12) | 4.6318e-14 → -4.8526e-12 (+-4.8989e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | -9.0498e-13 → 5.8286e-12 (+6.7336e-12) | -1.3353e-12 → 5.1626e-12 (+6.4979e-12) | 8.711e-13 → -5.8806e-12 (+-6.7517e-12) | 1.3353e-12 → -5.163e-12 (+-6.4983e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 1.2319e-12 → 7.273e-12 (+6.0411e-12) | 7.0973e-13 → 6.4442e-12 (+5.7345e-12) | -1.2729e-12 → -7.3371e-12 (+-6.0642e-12) | -7.0973e-13 → -6.4447e-12 (+-5.735e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 2.5655e-12 → 6.9202e-12 (+4.3547e-12) | 1.9375e-12 → 5.9169e-12 (+3.9794e-12) | -2.6095e-12 → -6.9919e-12 (+-4.3823e-12) | -1.9375e-12 → -5.9175e-12 (+-3.98e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | -9.6514e-13 → 3.8717e-12 (+4.8369e-12) | -1.2271e-12 → 3.4346e-12 (+4.6617e-12) | 9.4424e-13 → -3.9059e-12 (+-4.8501e-12) | 1.2271e-12 → -3.4348e-12 (+-4.6619e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 1.4721e-12 → 6.5887e-12 (+5.1166e-12) | 1.1562e-12 → 6.019e-12 (+4.8629e-12) | -1.4969e-12 → -6.6328e-12 (+-5.1359e-12) | -1.1562e-12 → -6.0192e-12 (+-4.863e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 3.6444e-12 → 7.8692e-12 (+4.2249e-12) | 3.2466e-12 → 7.1578e-12 (+3.9112e-12) | -3.6725e-12 → -7.9201e-12 (+-4.2477e-12) | -3.2465e-12 → -7.1581e-12 (+-3.9116e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.0998e-12 → 1.3514e-11 (+9.4144e-12) | 3.3667e-12 → 1.2438e-11 (+9.0715e-12) | -4.1572e-12 → -1.3595e-11 (+-9.4381e-12) | -3.3666e-12 → -1.2436e-11 (+-9.0692e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 6.1796e-12 → 1.596e-11 (+9.7802e-12) | 5.2652e-12 → 1.4552e-11 (+9.2872e-12) | -6.2506e-12 → -1.6061e-11 (+-9.8101e-12) | -5.2652e-12 → -1.4552e-11 (+-9.2872e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 6.4665e-12 → 1.475e-11 (+8.2837e-12) | 5.3185e-12 → 1.2989e-11 (+7.6709e-12) | -6.5532e-12 → -1.4874e-11 (+-8.3203e-12) | -5.3185e-12 → -1.2993e-11 (+-7.675e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 7.1716e-12 → 1.3944e-11 (+6.7723e-12) | 6.6624e-12 → 1.321e-11 (+6.548e-12) | -7.2118e-12 → -1.4001e-11 (+-6.7893e-12) | -6.6624e-12 → -1.3211e-11 (+-6.5488e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 8.1907e-12 → 1.5494e-11 (+7.3033e-12) | 7.5297e-12 → 1.4558e-11 (+7.0279e-12) | -8.2424e-12 → -1.5566e-11 (+-7.3237e-12) | -7.5297e-12 → -1.4559e-11 (+-7.0289e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 7.9796e-12 → 1.4719e-11 (+6.7392e-12) | 7.1305e-12 → 1.3484e-11 (+6.3532e-12) | -8.044e-12 → -1.4811e-11 (+-6.767e-12) | -7.1304e-12 → -1.3485e-11 (+-6.3547e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 6.0129e-12 → 1.3954e-11 (+7.9407e-12) | 5.6468e-12 → 1.3403e-11 (+7.7565e-12) | -6.0419e-12 → -1.3997e-11 (+-7.9548e-12) | -5.6472e-12 → -1.3404e-11 (+-7.7564e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 8.8907e-12 → 1.5385e-11 (+6.4942e-12) | 8.4244e-12 → 1.4662e-11 (+6.2375e-12) | -8.9287e-12 → -1.5441e-11 (+-6.5124e-12) | -8.4245e-12 → -1.4662e-11 (+-6.2378e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 9.6483e-12 → 1.4689e-11 (+5.0408e-12) | 9.0288e-12 → 1.3734e-11 (+4.7055e-12) | -9.6957e-12 → -1.4761e-11 (+-5.0652e-12) | -9.0289e-12 → -1.3735e-11 (+-4.7061e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | -8.7069e-12 → -3.688e-12 (+5.019e-12) | -9.2063e-12 → -4.476e-12 (+4.7304e-12) | 8.6678e-12 → 3.6271e-12 (+-5.0407e-12) | 9.2063e-12 → 4.4755e-12 (+-4.7308e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | -6.8423e-12 → -2.3223e-12 (+4.52e-12) | -7.43e-12 → -3.2545e-12 (+4.1754e-12) | 6.7963e-12 → 2.2511e-12 (+-4.5451e-12) | 7.4299e-12 → 3.2538e-12 (+-4.1761e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | -4.9325e-12 → -2.1912e-12 (+2.7413e-12) | -5.474e-12 → -3.1284e-12 (+2.3456e-12) | 4.9073e-12 → 2.1403e-12 (+-2.7669e-12) | 5.4739e-12 → 3.1277e-12 (+-2.3461e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | -7.5869e-12 → -4.9306e-12 (+2.6563e-12) | -7.8574e-12 → -5.4581e-12 (+2.3993e-12) | 7.5656e-12 → 4.8891e-12 (+-2.6765e-12) | 7.8573e-12 → 5.458e-12 (+-2.3993e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | -5.6367e-12 → -2.99e-12 (+2.6467e-12) | -5.9789e-12 → -3.5684e-12 (+2.4104e-12) | 5.6103e-12 → 2.9456e-12 (+-2.6646e-12) | 5.9788e-12 → 3.5683e-12 (+-2.4105e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | -4.0063e-12 → -1.3908e-12 (+2.6156e-12) | -4.3031e-12 → -2.0096e-12 (+2.2935e-12) | 3.9931e-12 → 1.3582e-12 (+-2.635e-12) | 4.3031e-12 → 2.0094e-12 (+-2.2937e-12) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | -5.0544e-12 → -4.0876e-12 (+9.668e-13) | -5.2438e-12 → -4.4204e-12 (+8.2347e-13) | 5.0393e-12 → 4.0613e-12 (+-9.78e-13) | 5.2438e-12 → 4.4203e-12 (+-8.2356e-13) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | -3.5215e-12 → -2.3229e-12 (+1.1987e-12) | -3.7523e-12 → -2.7138e-12 (+1.0385e-12) | 3.5035e-12 → 2.2928e-12 (+-1.2108e-12) | 3.7522e-12 → 2.7136e-12 (+-1.0385e-12) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | -2.4524e-12 → -9.2075e-13 (+1.5316e-12) | -2.6482e-12 → -1.322e-12 (+1.3262e-12) | 2.4443e-12 → 9.0025e-13 (+-1.5441e-12) | 2.6483e-12 → 1.322e-12 (+-1.3263e-12) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | -3.6534e-12 → -6.4119e-13 (+3.0122e-12) | -4.2693e-12 → -1.6042e-12 (+2.665e-12) | 3.605e-12 → 5.7229e-13 (+-3.0327e-12) | 4.2693e-12 → 1.6034e-12 (+-2.6659e-12) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | -1.4795e-12 → 2.2257e-12 (+3.7052e-12) | -2.2296e-12 → 1.1231e-12 (+3.3527e-12) | 1.4215e-12 → -2.3082e-12 (+-3.7297e-12) | 2.2296e-12 → -1.1243e-12 (+-3.3539e-12) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | -7.2568e-13 → 2.5205e-12 (+3.2462e-12) | -1.5471e-12 → 1.2768e-12 (+2.8239e-12) | 6.7426e-13 → -2.6016e-12 (+-3.2759e-12) | 1.5471e-12 → -1.2782e-12 (+-2.8253e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | -2.7164e-12 → 2.7524e-12 (+5.4688e-12) | -3.1299e-12 → 2.1117e-12 (+5.2416e-12) | 2.6837e-12 → -2.8024e-12 (+-5.4862e-12) | 3.1299e-12 → -2.1121e-12 (+-5.242e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 2.337e-13 → 4.7004e-12 (+4.4667e-12) | -2.7728e-13 → 3.911e-12 (+4.1883e-12) | -2.736e-13 → -4.7613e-12 (+-4.4877e-12) | 2.7727e-13 → -3.9114e-12 (+-4.1887e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 1.9624e-12 → 4.7785e-12 (+2.8161e-12) | 1.3956e-12 → 3.8634e-12 (+2.4677e-12) | -1.9978e-12 → -4.8382e-12 (+-2.8404e-12) | -1.3957e-12 → -3.8639e-12 (+-2.4682e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | -4.493e-12 → 1.5077e-13 (+4.6438e-12) | -4.7115e-12 → -2.8424e-13 (+4.4273e-12) | 4.4764e-12 → -1.847e-13 (+-4.6611e-12) | 4.7115e-12 → 2.8412e-13 (+-4.4274e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | -1.1302e-12 → 3.941e-12 (+5.0712e-12) | -1.4255e-12 → 3.3928e-12 (+4.8183e-12) | 1.1075e-12 → -3.9833e-12 (+-5.0908e-12) | 1.4255e-12 → -3.393e-12 (+-4.8185e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 2.64e-12 → 6.228e-12 (+3.588e-12) | 2.2836e-12 → 5.5724e-12 (+3.2888e-12) | -2.6615e-12 → -6.2704e-12 (+-3.6089e-12) | -2.2837e-12 → -5.5727e-12 (+-3.289e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 1.5407e-12 → 1.0074e-11 (+8.5329e-12) | 8.8275e-13 → 9.1378e-12 (+8.255e-12) | -1.5925e-12 → -1.0146e-11 (+-8.5536e-12) | -8.8276e-13 → -9.1379e-12 (+-8.2552e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 2.1779e-12 → 1.0906e-11 (+8.7282e-12) | 1.3616e-12 → 9.7326e-12 (+8.3711e-12) | -2.2416e-12 → -1.0996e-11 (+-8.7543e-12) | -1.3616e-12 → -9.734e-12 (+-8.3724e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 1.8147e-12 → 8.8606e-12 (+7.0459e-12) | 8.2378e-13 → 7.3979e-12 (+6.5741e-12) | -1.8888e-12 → -8.9685e-12 (+-7.0797e-12) | -8.2378e-13 → -7.3996e-12 (+-6.5758e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 9.9129e-13 → 7.9908e-12 (+6.9995e-12) | 5.5718e-13 → 7.3099e-12 (+6.7527e-12) | -1.0256e-12 → -8.0441e-12 (+-7.0185e-12) | -5.5719e-13 → -7.3104e-12 (+-6.7532e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 2.0131e-12 → 8.7202e-12 (+6.7071e-12) | 1.4769e-12 → 7.8638e-12 (+6.3869e-12) | -2.0551e-12 → -8.7867e-12 (+-6.7316e-12) | -1.4769e-12 → -7.8643e-12 (+-6.3874e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 2.5673e-12 → 8.0036e-12 (+5.4363e-12) | 1.8943e-12 → 6.933e-12 (+5.0386e-12) | -2.618e-12 → -8.0832e-12 (+-5.4652e-12) | -1.8943e-12 → -6.9337e-12 (+-5.0394e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 1.916e-12 → 6.7615e-12 (+4.8455e-12) | 1.641e-12 → 6.2779e-12 (+4.6369e-12) | -1.9377e-12 → -6.7995e-12 (+-4.8618e-12) | -1.641e-12 → -6.278e-12 (+-4.637e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 3.4493e-12 → 8.3172e-12 (+4.8679e-12) | 3.0864e-12 → 7.7339e-12 (+4.6475e-12) | -3.4773e-12 → -8.3625e-12 (+-4.8852e-12) | -3.0865e-12 → -7.7341e-12 (+-4.6476e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 4.2305e-12 → 8.4519e-12 (+4.2214e-12) | 3.7948e-12 → 7.6897e-12 (+3.8949e-12) | -4.2634e-12 → -8.5091e-12 (+-4.2457e-12) | -3.7947e-12 → -7.6902e-12 (+-3.8954e-12) |

### channel-eye link leg: T-16

| Corner | `t16_dr_cr_long` (s) | `t16_dr_cr_short` (s) | `t16_dr_cf_long` (s) | `t16_dr_cf_short` (s) | `t16_df_cr_long` (s) | `t16_df_cr_short` (s) | `t16_df_cf_long` (s) | `t16_df_cf_short` (s) |
|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.9942e-10 → 5.0209e-10 (+2.663e-12) | 4.9942e-10 → 5.0209e-10 (+2.664e-12) | 4.9942e-10 → 5.0212e-10 (+2.693e-12) | 4.9942e-10 → 5.0211e-10 (+2.69e-12) | 5.0015e-10 → 4.9699e-10 (+-3.15e-12) | 5.0065e-10 → 4.9772e-10 (+-2.927e-12) | 4.9996e-10 → 4.9676e-10 (+-3.198e-12) | 5.0065e-10 → 4.9775e-10 (+-2.899e-12) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 5e-10 → 5.0289e-10 (+2.882e-12) | 5e-10 → 5.0288e-10 (+2.88e-12) | 5e-10 → 5.0292e-10 (+2.914e-12) | 5e-10 → 5.0291e-10 (+2.908e-12) | 4.9938e-10 → 4.9595e-10 (+-3.421e-12) | 4.9999e-10 → 4.9685e-10 (+-3.145e-12) | 4.9915e-10 → 4.9567e-10 (+-3.484e-12) | 4.9999e-10 → 4.9688e-10 (+-3.116e-12) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.9998e-10 → 5.0228e-10 (+2.303e-12) | 4.9998e-10 → 5.0228e-10 (+2.304e-12) | 4.9998e-10 → 5.0231e-10 (+2.336e-12) | 4.9998e-10 → 5.0231e-10 (+2.332e-12) | 4.9928e-10 → 4.9633e-10 (+-2.95e-12) | 5.0003e-10 → 4.9743e-10 (+-2.596e-12) | 4.9904e-10 → 4.96e-10 (+-3.036e-12) | 5.0003e-10 → 4.9746e-10 (+-2.566e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 4.9942e-10 → 5.0235e-10 (+2.924e-12) | 4.9942e-10 → 5.0234e-10 (+2.922e-12) | 4.9942e-10 → 5.0237e-10 (+2.95e-12) | 4.9942e-10 → 5.0237e-10 (+2.946e-12) | 5.0042e-10 → 4.9666e-10 (+-3.76e-12) | 5.0076e-10 → 4.9718e-10 (+-3.577e-12) | 5.0029e-10 → 4.9649e-10 (+-3.801e-12) | 5.0076e-10 → 4.9721e-10 (+-3.553e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.0032e-10 → 5.0304e-10 (+2.719e-12) | 5.0033e-10 → 5.0304e-10 (+2.715e-12) | 5.0032e-10 → 5.0307e-10 (+2.745e-12) | 5.0033e-10 → 5.0306e-10 (+2.737e-12) | 4.992e-10 → 4.9594e-10 (+-3.258e-12) | 4.9962e-10 → 4.966e-10 (+-3.02e-12) | 4.9905e-10 → 4.9573e-10 (+-3.319e-12) | 4.9962e-10 → 4.9662e-10 (+-2.997e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.0091e-10 → 5.0283e-10 (+1.919e-12) | 5.0091e-10 → 5.0283e-10 (+1.917e-12) | 5.0091e-10 → 5.0285e-10 (+1.943e-12) | 5.0091e-10 → 5.0285e-10 (+1.938e-12) | 4.9847e-10 → 4.9611e-10 (+-2.36e-12) | 4.9897e-10 → 4.9691e-10 (+-2.064e-12) | 4.983e-10 → 4.9586e-10 (+-2.438e-12) | 4.9897e-10 → 4.9693e-10 (+-2.042e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 4.9943e-10 → 5.0156e-10 (+2.135e-12) | 4.9943e-10 → 5.0156e-10 (+2.134e-12) | 4.9943e-10 → 5.0158e-10 (+2.153e-12) | 4.9943e-10 → 5.0158e-10 (+2.152e-12) | 5.0045e-10 → 4.9778e-10 (+-2.666e-12) | 5.0065e-10 → 4.9813e-10 (+-2.529e-12) | 5.0037e-10 → 4.9768e-10 (+-2.697e-12) | 5.0065e-10 → 4.9814e-10 (+-2.511e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 5.0055e-10 → 5.0281e-10 (+2.261e-12) | 5.0055e-10 → 5.0281e-10 (+2.258e-12) | 5.0055e-10 → 5.0283e-10 (+2.279e-12) | 5.0055e-10 → 5.0282e-10 (+2.274e-12) | 4.9914e-10 → 4.9634e-10 (+-2.803e-12) | 4.9939e-10 → 4.9679e-10 (+-2.606e-12) | 4.9905e-10 → 4.9619e-10 (+-2.856e-12) | 4.9939e-10 → 4.968e-10 (+-2.589e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 5.015e-10 → 5.0341e-10 (+1.911e-12) | 5.015e-10 → 5.0341e-10 (+1.906e-12) | 5.015e-10 → 5.0343e-10 (+1.93e-12) | 5.015e-10 → 5.0342e-10 (+1.922e-12) | 4.9793e-10 → 4.9568e-10 (+-2.25e-12) | 4.9825e-10 → 4.9625e-10 (+-2.006e-12) | 4.9782e-10 → 4.9551e-10 (+-2.317e-12) | 4.9825e-10 → 4.9627e-10 (+-1.989e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 5.0163e-10 → 5.0585e-10 (+4.217e-12) | 5.0163e-10 → 5.0585e-10 (+4.211e-12) | 5.0163e-10 → 5.0589e-10 (+4.257e-12) | 5.0163e-10 → 5.0588e-10 (+4.248e-12) | 4.9769e-10 → 4.9255e-10 (+-5.137e-12) | 4.9827e-10 → 4.9341e-10 (+-4.859e-12) | 4.9747e-10 → 4.9229e-10 (+-5.181e-12) | 4.9827e-10 → 4.9344e-10 (+-4.824e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 5.0256e-10 → 5.0698e-10 (+4.426e-12) | 5.0256e-10 → 5.0696e-10 (+4.402e-12) | 5.0256e-10 → 5.0703e-10 (+4.466e-12) | 5.0256e-10 → 5.07e-10 (+4.437e-12) | 4.9657e-10 → 4.913e-10 (+-5.273e-12) | 4.973e-10 → 4.9241e-10 (+-4.886e-12) | 4.9631e-10 → 4.9096e-10 (+-5.343e-12) | 4.973e-10 → 4.9245e-10 (+-4.85e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 5.0249e-10 → 5.0613e-10 (+3.633e-12) | 5.025e-10 → 5.0612e-10 (+3.622e-12) | 5.0249e-10 → 5.0617e-10 (+3.674e-12) | 5.025e-10 → 5.0615e-10 (+3.657e-12) | 4.9626e-10 → 4.9171e-10 (+-4.552e-12) | 4.9718e-10 → 4.9312e-10 (+-4.052e-12) | 4.9594e-10 → 4.9129e-10 (+-4.646e-12) | 4.9718e-10 → 4.9316e-10 (+-4.014e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.0315e-10 → 5.0633e-10 (+3.183e-12) | 5.0315e-10 → 5.0633e-10 (+3.184e-12) | 5.0315e-10 → 5.0636e-10 (+3.214e-12) | 5.0315e-10 → 5.0636e-10 (+3.212e-12) | 4.9608e-10 → 4.9254e-10 (+-3.542e-12) | 4.9649e-10 → 4.9312e-10 (+-3.366e-12) | 4.9594e-10 → 4.9236e-10 (+-3.574e-12) | 4.9649e-10 → 4.9315e-10 (+-3.336e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.0362e-10 → 5.0698e-10 (+3.356e-12) | 5.0362e-10 → 5.0698e-10 (+3.358e-12) | 5.0362e-10 → 5.0701e-10 (+3.389e-12) | 5.0362e-10 → 5.0701e-10 (+3.388e-12) | 4.9557e-10 → 4.9168e-10 (+-3.891e-12) | 4.9609e-10 → 4.9242e-10 (+-3.671e-12) | 4.9538e-10 → 4.9145e-10 (+-3.934e-12) | 4.9609e-10 → 4.9245e-10 (+-3.64e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.0338e-10 → 5.063e-10 (+2.916e-12) | 5.0338e-10 → 5.063e-10 (+2.916e-12) | 5.0338e-10 → 5.0633e-10 (+2.95e-12) | 5.0338e-10 → 5.0633e-10 (+2.946e-12) | 4.9558e-10 → 4.9183e-10 (+-3.747e-12) | 4.9625e-10 → 4.9281e-10 (+-3.438e-12) | 4.9534e-10 → 4.9152e-10 (+-3.816e-12) | 4.9625e-10 → 4.9285e-10 (+-3.406e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 5.0242e-10 → 5.0605e-10 (+3.629e-12) | 5.0242e-10 → 5.0605e-10 (+3.627e-12) | 5.0242e-10 → 5.0608e-10 (+3.655e-12) | 5.0242e-10 → 5.0607e-10 (+3.652e-12) | 4.9649e-10 → 4.9221e-10 (+-4.272e-12) | 4.9677e-10 → 4.9265e-10 (+-4.129e-12) | 4.9638e-10 → 4.9208e-10 (+-4.299e-12) | 4.9677e-10 → 4.9267e-10 (+-4.105e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 5.0376e-10 → 5.0698e-10 (+3.225e-12) | 5.0376e-10 → 5.0698e-10 (+3.222e-12) | 5.0376e-10 → 5.0701e-10 (+3.252e-12) | 5.0376e-10 → 5.07e-10 (+3.246e-12) | 4.9496e-10 → 4.9175e-10 (+-3.216e-12) | 4.9533e-10 → 4.9232e-10 (+-3.015e-12) | 4.9483e-10 → 4.9157e-10 (+-3.259e-12) | 4.9533e-10 → 4.9234e-10 (+-2.991e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 5.0433e-10 → 5.0659e-10 (+2.262e-12) | 5.0433e-10 → 5.0658e-10 (+2.258e-12) | 5.0433e-10 → 5.0661e-10 (+2.288e-12) | 5.0433e-10 → 5.0661e-10 (+2.282e-12) | 4.9481e-10 → 4.9209e-10 (+-2.712e-12) | 4.953e-10 → 4.9285e-10 (+-2.448e-12) | 4.9463e-10 → 4.9185e-10 (+-2.777e-12) | 4.953e-10 → 4.9287e-10 (+-2.424e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.961e-10 → 4.9801e-10 (+1.915e-12) | 4.961e-10 → 4.9801e-10 (+1.913e-12) | 4.961e-10 → 4.9804e-10 (+1.939e-12) | 4.961e-10 → 4.9804e-10 (+1.935e-12) | 5.0491e-10 → 5.0187e-10 (+-3.044e-12) | 5.0531e-10 → 5.0249e-10 (+-2.819e-12) | 5.0477e-10 → 5.0167e-10 (+-3.101e-12) | 5.0531e-10 → 5.0251e-10 (+-2.796e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.9674e-10 → 4.9852e-10 (+1.789e-12) | 4.9674e-10 → 4.9852e-10 (+1.786e-12) | 4.9674e-10 → 4.9855e-10 (+1.813e-12) | 4.9674e-10 → 4.9854e-10 (+1.807e-12) | 5.037e-10 → 5.0104e-10 (+-2.662e-12) | 5.0417e-10 → 5.0178e-10 (+-2.39e-12) | 5.0353e-10 → 5.008e-10 (+-2.731e-12) | 5.0417e-10 → 5.018e-10 (+-2.368e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.9755e-10 → 4.9857e-10 (+1.025e-12) | 4.9755e-10 → 4.9857e-10 (+1.025e-12) | 4.9755e-10 → 4.9859e-10 (+1.046e-12) | 4.9755e-10 → 4.9859e-10 (+1.044e-12) | 5.0257e-10 → 5.0092e-10 (+-1.642e-12) | 5.0302e-10 → 5.017e-10 (+-1.321e-12) | 5.0246e-10 → 5.0074e-10 (+-1.721e-12) | 5.0302e-10 → 5.0172e-10 (+-1.301e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 4.9632e-10 → 4.9758e-10 (+1.258e-12) | 4.9632e-10 → 4.9758e-10 (+1.257e-12) | 4.9632e-10 → 4.976e-10 (+1.278e-12) | 4.9632e-10 → 4.976e-10 (+1.275e-12) | 5.0397e-10 → 5.0262e-10 (+-1.343e-12) | 5.0418e-10 → 5.0304e-10 (+-1.142e-12) | 5.0389e-10 → 5.0249e-10 (+-1.399e-12) | 5.0418e-10 → 5.0306e-10 (+-1.123e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 4.9715e-10 → 4.9836e-10 (+1.215e-12) | 4.9715e-10 → 4.9836e-10 (+1.217e-12) | 4.9715e-10 → 4.9838e-10 (+1.234e-12) | 4.9715e-10 → 4.9838e-10 (+1.234e-12) | 5.0286e-10 → 5.0147e-10 (+-1.382e-12) | 5.0312e-10 → 5.0193e-10 (+-1.193e-12) | 5.0276e-10 → 5.0133e-10 (+-1.431e-12) | 5.0312e-10 → 5.0195e-10 (+-1.176e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 4.9809e-10 → 4.991e-10 (+1.015e-12) | 4.9809e-10 → 4.991e-10 (+1.012e-12) | 4.9809e-10 → 4.9912e-10 (+1.032e-12) | 4.9809e-10 → 4.9911e-10 (+1.028e-12) | 5.0214e-10 → 5.0059e-10 (+-1.542e-12) | 5.0239e-10 → 5.0111e-10 (+-1.281e-12) | 5.0208e-10 → 5.0048e-10 (+-1.603e-12) | 5.0239e-10 → 5.0112e-10 (+-1.265e-12) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 4.9737e-10 → 4.9781e-10 (+4.42e-13) | 4.9737e-10 → 4.9781e-10 (+4.38e-13) | 4.9737e-10 → 4.9783e-10 (+4.57e-13) | 4.9737e-10 → 4.9783e-10 (+4.52e-13) | 5.0247e-10 → 5.0197e-10 (+-4.95e-13) | 5.0262e-10 → 5.0223e-10 (+-3.85e-13) | 5.0241e-10 → 5.0189e-10 (+-5.21e-13) | 5.0262e-10 → 5.0225e-10 (+-3.72e-13) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 4.9818e-10 → 4.987e-10 (+5.17e-13) | 4.9818e-10 → 4.987e-10 (+5.16e-13) | 4.9818e-10 → 4.9871e-10 (+5.31e-13) | 4.9818e-10 → 4.9871e-10 (+5.29e-13) | 5.0175e-10 → 5.011e-10 (+-6.49e-13) | 5.0193e-10 → 5.0141e-10 (+-5.24e-13) | 5.0168e-10 → 5.01e-10 (+-6.81e-13) | 5.0193e-10 → 5.0142e-10 (+-5.1e-13) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 4.9873e-10 → 4.994e-10 (+6.68e-13) | 4.9873e-10 → 4.994e-10 (+6.71e-13) | 4.9873e-10 → 4.9942e-10 (+6.83e-13) | 4.9873e-10 → 4.9942e-10 (+6.85e-13) | 5.0122e-10 → 5.0039e-10 (+-8.26e-13) | 5.0138e-10 → 5.0073e-10 (+-6.56e-13) | 5.0118e-10 → 5.0032e-10 (+-8.62e-13) | 5.0138e-10 → 5.0074e-10 (+-6.42e-13) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.9808e-10 → 4.9932e-10 (+1.238e-12) | 4.9808e-10 → 4.993e-10 (+1.217e-12) | 4.9808e-10 → 4.9934e-10 (+1.264e-12) | 4.9808e-10 → 4.9932e-10 (+1.24e-12) | 5.0186e-10 → 5.0014e-10 (+-1.718e-12) | 5.0235e-10 → 5.009e-10 (+-1.448e-12) | 5.0168e-10 → 4.9992e-10 (+-1.769e-12) | 5.0235e-10 → 5.0093e-10 (+-1.424e-12) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.99e-10 → 5.0052e-10 (+1.528e-12) | 4.99e-10 → 5.0052e-10 (+1.525e-12) | 4.99e-10 → 5.0055e-10 (+1.555e-12) | 4.99e-10 → 5.0055e-10 (+1.55e-12) | 5.0063e-10 → 4.9852e-10 (+-2.11e-12) | 5.0123e-10 → 4.994e-10 (+-1.829e-12) | 5.0042e-10 → 4.9824e-10 (+-2.174e-12) | 5.0123e-10 → 4.9942e-10 (+-1.803e-12) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.9932e-10 → 5.0057e-10 (+1.256e-12) | 4.9932e-10 → 5.0058e-10 (+1.259e-12) | 4.9932e-10 → 5.006e-10 (+1.286e-12) | 4.9932e-10 → 5.0061e-10 (+1.286e-12) | 5.002e-10 → 4.9829e-10 (+-1.909e-12) | 5.0087e-10 → 4.993e-10 (+-1.566e-12) | 4.9999e-10 → 4.98e-10 (+-1.99e-12) | 5.0087e-10 → 4.9933e-10 (+-1.538e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 4.9885e-10 → 5.0088e-10 (+2.036e-12) | 4.9885e-10 → 5.0088e-10 (+2.035e-12) | 4.9885e-10 → 5.0091e-10 (+2.059e-12) | 4.9885e-10 → 5.0091e-10 (+2.057e-12) | 5.0165e-10 → 4.9827e-10 (+-3.385e-12) | 5.0198e-10 → 4.9877e-10 (+-3.207e-12) | 5.0153e-10 → 4.981e-10 (+-3.426e-12) | 5.0198e-10 → 4.9879e-10 (+-3.185e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 4.9989e-10 → 5.017e-10 (+1.809e-12) | 4.9989e-10 → 5.017e-10 (+1.808e-12) | 4.9989e-10 → 5.0172e-10 (+1.832e-12) | 4.9989e-10 → 5.0172e-10 (+1.829e-12) | 4.9976e-10 → 4.9716e-10 (+-2.6e-12) | 5.0017e-10 → 4.9779e-10 (+-2.381e-12) | 4.9962e-10 → 4.9696e-10 (+-2.655e-12) | 5.0017e-10 → 4.9781e-10 (+-2.359e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.006e-10 → 5.0172e-10 (+1.117e-12) | 5.006e-10 → 5.0172e-10 (+1.118e-12) | 5.006e-10 → 5.0174e-10 (+1.14e-12) | 5.006e-10 → 5.0174e-10 (+1.139e-12) | 4.9874e-10 → 4.9711e-10 (+-1.631e-12) | 4.9921e-10 → 4.9786e-10 (+-1.35e-12) | 4.986e-10 → 4.969e-10 (+-1.701e-12) | 4.9921e-10 → 4.9788e-10 (+-1.329e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 4.9811e-10 → 4.9987e-10 (+1.763e-12) | 4.9811e-10 → 4.9987e-10 (+1.761e-12) | 4.9811e-10 → 4.9989e-10 (+1.784e-12) | 4.9811e-10 → 4.9989e-10 (+1.784e-12) | 5.0265e-10 → 4.9981e-10 (+-2.834e-12) | 5.0282e-10 → 5.0016e-10 (+-2.665e-12) | 5.0259e-10 → 4.9971e-10 (+-2.876e-12) | 5.0282e-10 → 5.0018e-10 (+-2.643e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 4.9943e-10 → 5.0134e-10 (+1.912e-12) | 4.9943e-10 → 5.0134e-10 (+1.912e-12) | 4.9943e-10 → 5.0136e-10 (+1.934e-12) | 4.9943e-10 → 5.0136e-10 (+1.932e-12) | 5.0062e-10 → 4.9751e-10 (+-3.106e-12) | 5.0085e-10 → 4.9795e-10 (+-2.907e-12) | 5.0053e-10 → 4.9738e-10 (+-3.157e-12) | 5.0085e-10 → 4.9797e-10 (+-2.887e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 5.0094e-10 → 5.0241e-10 (+1.473e-12) | 5.0094e-10 → 5.0241e-10 (+1.471e-12) | 5.0094e-10 → 5.0243e-10 (+1.493e-12) | 5.0094e-10 → 5.0243e-10 (+1.487e-12) | 4.9836e-10 → 4.9631e-10 (+-2.056e-12) | 4.9866e-10 → 4.9684e-10 (+-1.819e-12) | 4.9828e-10 → 4.9616e-10 (+-2.115e-12) | 4.9866e-10 → 4.9686e-10 (+-1.802e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 5.0043e-10 → 5.0457e-10 (+4.138e-12) | 5.0043e-10 → 5.0457e-10 (+4.134e-12) | 5.0043e-10 → 5.0461e-10 (+4.173e-12) | 5.0043e-10 → 5.046e-10 (+4.165e-12) | 4.9903e-10 → 4.9469e-10 (+-4.338e-12) | 4.9955e-10 → 4.9543e-10 (+-4.121e-12) | 4.9884e-10 → 4.9446e-10 (+-4.38e-12) | 4.9955e-10 → 4.9546e-10 (+-4.09e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 5.0068e-10 → 5.049e-10 (+4.226e-12) | 5.0068e-10 → 5.049e-10 (+4.223e-12) | 5.0068e-10 → 5.0494e-10 (+4.262e-12) | 5.0068e-10 → 5.0493e-10 (+4.253e-12) | 4.9867e-10 → 4.9424e-10 (+-4.431e-12) | 4.9932e-10 → 4.9517e-10 (+-4.15e-12) | 4.9843e-10 → 4.9394e-10 (+-4.491e-12) | 4.9932e-10 → 4.952e-10 (+-4.118e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 5.0041e-10 → 5.0368e-10 (+3.273e-12) | 5.0041e-10 → 5.0368e-10 (+3.272e-12) | 5.0041e-10 → 5.0372e-10 (+3.308e-12) | 5.0041e-10 → 5.0371e-10 (+3.3e-12) | 4.988e-10 → 4.9512e-10 (+-3.679e-12) | 4.9958e-10 → 4.9628e-10 (+-3.303e-12) | 4.9852e-10 → 4.9475e-10 (+-3.77e-12) | 4.9958e-10 → 4.9631e-10 (+-3.273e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.0028e-10 → 5.0368e-10 (+3.395e-12) | 5.0028e-10 → 5.0368e-10 (+3.391e-12) | 5.0028e-10 → 5.037e-10 (+3.422e-12) | 5.0028e-10 → 5.037e-10 (+3.415e-12) | 4.9938e-10 → 4.9583e-10 (+-3.553e-12) | 4.9973e-10 → 4.9636e-10 (+-3.362e-12) | 4.9926e-10 → 4.9566e-10 (+-3.596e-12) | 4.9973e-10 → 4.9639e-10 (+-3.337e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.0077e-10 → 5.0401e-10 (+3.241e-12) | 5.0077e-10 → 5.0401e-10 (+3.235e-12) | 5.0077e-10 → 5.0404e-10 (+3.269e-12) | 5.0077e-10 → 5.0403e-10 (+3.259e-12) | 4.9887e-10 → 4.9547e-10 (+-3.398e-12) | 4.9929e-10 → 4.9614e-10 (+-3.152e-12) | 4.9871e-10 → 4.9525e-10 (+-3.461e-12) | 4.9929e-10 → 4.9617e-10 (+-3.128e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.0096e-10 → 5.0351e-10 (+2.55e-12) | 5.0096e-10 → 5.0351e-10 (+2.545e-12) | 5.0096e-10 → 5.0354e-10 (+2.577e-12) | 5.0096e-10 → 5.0353e-10 (+2.567e-12) | 4.9853e-10 → 4.9572e-10 (+-2.805e-12) | 4.9907e-10 → 4.9657e-10 (+-2.495e-12) | 4.9834e-10 → 4.9546e-10 (+-2.887e-12) | 4.9907e-10 → 4.9659e-10 (+-2.472e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 5.0087e-10 → 5.0325e-10 (+2.378e-12) | 5.0087e-10 → 5.0324e-10 (+2.377e-12) | 5.0087e-10 → 5.0326e-10 (+2.394e-12) | 5.0087e-10 → 5.0326e-10 (+2.391e-12) | 4.9901e-10 → 4.9659e-10 (+-2.423e-12) | 4.9923e-10 → 4.9697e-10 (+-2.26e-12) | 4.9893e-10 → 4.9646e-10 (+-2.467e-12) | 4.9923e-10 → 4.9698e-10 (+-2.246e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 5.0167e-10 → 5.0405e-10 (+2.375e-12) | 5.0166e-10 → 5.0405e-10 (+2.382e-12) | 5.0168e-10 → 5.0406e-10 (+2.385e-12) | 5.0166e-10 → 5.0406e-10 (+2.395e-12) | 4.983e-10 → 4.9585e-10 (+-2.45e-12) | 4.9858e-10 → 4.9631e-10 (+-2.265e-12) | 4.982e-10 → 4.957e-10 (+-2.5e-12) | 4.9858e-10 → 4.9633e-10 (+-2.252e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 5.0198e-10 → 5.0396e-10 (+1.985e-12) | 5.0198e-10 → 5.0396e-10 (+1.977e-12) | 5.0198e-10 → 5.0398e-10 (+2.004e-12) | 5.0198e-10 → 5.0398e-10 (+1.993e-12) | 4.9784e-10 → 4.9567e-10 (+-2.169e-12) | 4.9819e-10 → 4.9627e-10 (+-1.918e-12) | 4.9772e-10 → 4.9547e-10 (+-2.241e-12) | 4.9819e-10 → 4.9629e-10 (+-1.902e-12) |

### channel-eye link leg: T-18, columns 1–12 of 41

| Corner | `eye_win_00` (V) | `eye_win_01` (V) | `eye_win_02` (V) | `eye_win_03` (V) | `eye_win_04` (V) | `eye_win_05` (V) | `eye_win_06` (V) | `eye_win_07` (V) | `eye_win_08` (V) | `eye_win_09` (V) | `eye_win_10` (V) | `eye_win_11` (V) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0045569 → 0.0025115 (+-0.0020454) | 0.0045569 → 0.0025115 (+-0.0020454) | 0.0045569 → 0.0025115 (+-0.0020454) | 0.0045569 → 0.0025115 (+-0.0020454) | 0.0045569 → 0.0025115 (+-0.0020454) | 0.0045569 → 0.0025115 (+-0.0020454) | 0.25082 → 0.0025115 (+-0.24831) | 0.42643 → 0.23884 (+-0.1876) | 0.50305 → 0.39943 (+-0.10363) | 0.52769 → 0.48088 (+-0.046814) | 0.53572 → 0.51422 (+-0.021498) | 0.53866 → 0.52915 (+-0.0095172) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 6.4943e-5 → 0.005972 (+0.005907) | 6.4943e-5 → 0.005972 (+0.005907) | 6.4943e-5 → 0.005972 (+0.005907) | 6.4943e-5 → 0.005972 (+0.005907) | 6.4943e-5 → 0.005972 (+0.005907) | 6.4943e-5 → 0.005972 (+0.005907) | 0.24772 → 0.005972 (+-0.24175) | 0.42211 → 0.23822 (+-0.1839) | 0.49829 → 0.39606 (+-0.10223) | 0.52511 → 0.47732 (+-0.047788) | 0.53446 → 0.5118 (+-0.022658) | 0.53814 → 0.52773 (+-0.010414) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.006696 → 0.0018647 (+-0.0048313) | 0.006696 → 0.0018647 (+-0.0048313) | 0.006696 → 0.0018647 (+-0.0048313) | 0.006696 → 0.0018647 (+-0.0048313) | 0.006696 → 0.0018647 (+-0.0048313) | 0.006696 → 0.0018647 (+-0.0048313) | 0.22045 → 0.0018647 (+-0.21859) | 0.39529 → 0.21708 (+-0.17822) | 0.48275 → 0.37194 (+-0.11082) | 0.51841 → 0.45885 (+-0.059561) | 0.53156 → 0.50028 (+-0.031277) | 0.53703 → 0.5215 (+-0.015525) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.012571 → 0.0044893 (+-0.0080814) | 0.012571 → 0.0044893 (+-0.0080814) | 0.012571 → 0.0044893 (+-0.0080814) | 0.012571 → 0.0044893 (+-0.0080814) | 0.012571 → 0.0044893 (+-0.0080814) | 0.2567 → 0.0044893 (+-0.25221) | 0.50282 → 0.3235 (+-0.17933) | 0.57106 → 0.49394 (+-0.077122) | 0.59191 → 0.56272 (+-0.029195) | 0.59769 → 0.58505 (+-0.012639) | 0.59932 → 0.59377 (+-0.0055485) | 0.59981 → 0.59707 (+-0.0027471) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.0080481 → 0.008471 (+0.00042287) | 0.0080481 → 0.008471 (+0.00042287) | 0.0080481 → 0.008471 (+0.00042287) | 0.0080481 → 0.008471 (+0.00042287) | 0.0080481 → 0.008471 (+0.00042287) | 0.22647 → 0.0089061 (+-0.21757) | 0.48254 → 0.29 (+-0.19254) | 0.56187 → 0.47411 (+-0.087765) | 0.58818 → 0.55273 (+-0.035458) | 0.59635 → 0.58071 (+-0.015636) | 0.59882 → 0.59155 (+-0.007268) | 0.59965 → 0.59609 (+-0.0035572) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.00029414 → 0.00023864 (+-5.5507e-5) | 0.00029414 → 0.00023864 (+-5.5507e-5) | 0.00029414 → 0.00023864 (+-5.5507e-5) | 0.00029414 → 0.00023864 (+-5.5507e-5) | 0.00029414 → 0.00023864 (+-5.5507e-5) | 0.16988 → 0.00023864 (+-0.16964) | 0.42797 → 0.22855 (+-0.19943) | 0.54056 → 0.42598 (+-0.11458) | 0.58054 → 0.52503 (+-0.055511) | 0.59379 → 0.56722 (+-0.026578) | 0.59777 → 0.58468 (+-0.013089) | 0.59928 → 0.59296 (+-0.006319) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.017877 → 0.0045234 (+-0.013353) | 0.017877 → 0.0045234 (+-0.013353) | 0.017877 → 0.0045234 (+-0.013353) | 0.017877 → 0.0045234 (+-0.013353) | 0.1342 → 0.0045234 (+-0.12968) | 0.49966 → 0.26127 (+-0.23839) | 0.62126 → 0.54227 (+-0.078988) | 0.65027 → 0.61665 (+-0.03362) | 0.65751 → 0.64572 (+-0.011794) | 0.65942 → 0.65373 (+-0.0056958) | 0.65983 → 0.65697 (+-0.0028595) | 0.65994 → 0.65828 (+-0.0016611) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.011667 → 0.003151 (+-0.0085156) | 0.011667 → 0.003151 (+-0.0085156) | 0.011667 → 0.003151 (+-0.0085156) | 0.011667 → 0.003151 (+-0.0085156) | 0.072229 → 0.003151 (+-0.069078) | 0.45333 → 0.20644 (+-0.24689) | 0.60513 → 0.50378 (+-0.10136) | 0.64481 → 0.60168 (+-0.043124) | 0.65572 → 0.63995 (+-0.015764) | 0.65886 → 0.65136 (+-0.0074999) | 0.65964 → 0.6558 (+-0.0038429) | 0.65991 → 0.65775 (+-0.0021585) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0075714 → 0.0057194 (+-0.001852) | 0.0075714 → 0.0057194 (+-0.001852) | 0.0075714 → 0.0057194 (+-0.001852) | 0.0075714 → 0.0057194 (+-0.001852) | 0.0075714 → 0.0057194 (+-0.001852) | 0.36375 → 0.12101 (+-0.24273) | 0.56785 → 0.42333 (+-0.14452) | 0.63342 → 0.56311 (+-0.070304) | 0.6519 → 0.62188 (+-0.030023) | 0.65751 → 0.64355 (+-0.013962) | 0.6592 → 0.65233 (+-0.0068699) | 0.65976 → 0.65659 (+-0.0031736) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0015198 → 0.0001006 (+-0.0014192) | 0.0015198 → 0.0001006 (+-0.0014192) | 0.0015198 → 0.0001006 (+-0.0014192) | 0.0015198 → 0.0001006 (+-0.0014192) | 0.0015198 → 0.0001006 (+-0.0014192) | 0.0015198 → 0.0001006 (+-0.0014192) | 0.0015198 → 0.0001006 (+-0.0014192) | 0.22366 → 0.0001006 (+-0.22356) | 0.39886 → 0.17049 (+-0.22837) | 0.48636 → 0.33773 (+-0.14863) | 0.51879 → 0.43927 (+-0.079516) | 0.53208 → 0.49654 (+-0.035546) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00067102 → 0.00021977 (+-0.00045125) | 0.00067102 → 0.00021977 (+-0.00045125) | 0.00067102 → 0.00021977 (+-0.00045125) | 0.00067102 → 0.00021977 (+-0.00045125) | 0.00067102 → 0.00021977 (+-0.00045125) | 0.00067102 → 0.00021977 (+-0.00045125) | 0.00067415 → 0.00021977 (+-0.00045438) | 0.21569 → 0.00021977 (+-0.21547) | 0.38971 → 0.16387 (+-0.22585) | 0.4803 → 0.32949 (+-0.15081) | 0.51412 → 0.43235 (+-0.081769) | 0.5297 → 0.49186 (+-0.037839) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.0075806 → 0.0032558 (+-0.0043248) | 0.0075806 → 0.0032558 (+-0.0043248) | 0.0075806 → 0.0032558 (+-0.0043248) | 0.0075806 → 0.0032558 (+-0.0043248) | 0.0075806 → 0.0032558 (+-0.0043248) | 0.0075806 → 0.0032558 (+-0.0043248) | 0.0080911 → 0.0032558 (+-0.0048353) | 0.19629 → 0.0032558 (+-0.19304) | 0.36346 → 0.15279 (+-0.21066) | 0.46075 → 0.30894 (+-0.15181) | 0.50546 → 0.41226 (+-0.093207) | 0.52644 → 0.47705 (+-0.049393) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.0015616 → 0.0011436 (+-0.00041791) | 0.0015616 → 0.0011436 (+-0.00041791) | 0.0015616 → 0.0011436 (+-0.00041791) | 0.0015616 → 0.0011436 (+-0.00041791) | 0.0015616 → 0.0011436 (+-0.00041791) | 0.016563 → 0.0011436 (+-0.015419) | 0.34514 → 0.066236 (+-0.27891) | 0.51645 → 0.32912 (+-0.18733) | 0.57217 → 0.49 (+-0.082174) | 0.59054 → 0.5568 (+-0.033739) | 0.59665 → 0.58213 (+-0.01452) | 0.59894 → 0.59209 (+-0.0068443) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.0013921 → 0.001008 (+-0.00038403) | 0.0013921 → 0.001008 (+-0.00038403) | 0.0013921 → 0.001008 (+-0.00038403) | 0.0013921 → 0.001008 (+-0.00038403) | 0.0013921 → 0.001008 (+-0.00038403) | 0.012707 → 0.001008 (+-0.011699) | 0.29967 → 0.024427 (+-0.27524) | 0.49003 → 0.28586 (+-0.20417) | 0.56118 → 0.46122 (+-0.099961) | 0.58571 → 0.54293 (+-0.042783) | 0.5945 → 0.57553 (+-0.018976) | 0.59809 → 0.58902 (+-0.0090781) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 3.4112e-5 → 0.0041871 (+0.004153) | 3.4112e-5 → 0.0041871 (+0.004153) | 3.4112e-5 → 0.0041871 (+0.004153) | 3.4112e-5 → 0.0041871 (+0.004153) | 3.4112e-5 → 0.0041871 (+0.004153) | 3.4112e-5 → 0.0041871 (+0.004153) | 0.22953 → 0.0046376 (+-0.22489) | 0.43625 → 0.22231 (+-0.21395) | 0.53871 → 0.40695 (+-0.13176) | 0.57788 → 0.5103 (+-0.067586) | 0.59082 → 0.55774 (+-0.03308) | 0.59653 → 0.58094 (+-0.015585) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.0021839 → 0.011861 (+0.009677) | 0.0021839 → 0.011861 (+0.009677) | 0.0021839 → 0.011861 (+0.009677) | 0.0021839 → 0.011861 (+0.009677) | 0.0021839 → 0.011861 (+0.009677) | 0.3037 → 0.01623 (+-0.28747) | 0.56939 → 0.37851 (+-0.19087) | 0.63186 → 0.55865 (+-0.073217) | 0.65163 → 0.62563 (+-0.026005) | 0.65752 → 0.64546 (+-0.012062) | 0.65922 → 0.65335 (+-0.0058624) | 0.65978 → 0.6568 (+-0.0029767) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.00041197 → 0.0093456 (+0.0089336) | 0.00041197 → 0.0093456 (+0.0089336) | 0.00041197 → 0.0093456 (+0.0089336) | 0.00041197 → 0.0093456 (+0.0089336) | 0.00041197 → 0.0093456 (+0.0089336) | 0.22983 → 0.0093456 (+-0.22049) | 0.52955 → 0.30173 (+-0.22782) | 0.61751 → 0.51916 (+-0.098356) | 0.64595 → 0.60945 (+-0.036497) | 0.65541 → 0.6386 (+-0.016812) | 0.65842 → 0.65028 (+-0.0081469) | 0.6595 → 0.65528 (+-0.0042271) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.010921 → 0.0056969 (+-0.0052243) | 0.010921 → 0.0056969 (+-0.0052243) | 0.010921 → 0.0056969 (+-0.0052243) | 0.010921 → 0.0056969 (+-0.0052243) | 0.010921 → 0.0056969 (+-0.0052243) | 0.13508 → 0.0056969 (+-0.12938) | 0.44251 → 0.19795 (+-0.24457) | 0.58743 → 0.4407 (+-0.14673) | 0.63564 → 0.56805 (+-0.067591) | 0.65124 → 0.62106 (+-0.030175) | 0.65664 → 0.64229 (+-0.014348) | 0.65884 → 0.65204 (+-0.0068068) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0025037 → 0.00022028 (+-0.0022834) | 0.0025037 → 0.00022028 (+-0.0022834) | 0.0025037 → 0.00022028 (+-0.0022834) | 0.0025037 → 0.00022028 (+-0.0022834) | 0.0025037 → 0.00022028 (+-0.0022834) | 0.19532 → 0.00022028 (+-0.1951) | 0.43885 → 0.27492 (+-0.16393) | 0.51079 → 0.43049 (+-0.080298) | 0.53233 → 0.4991 (+-0.033227) | 0.53802 → 0.5231 (+-0.014921) | 0.53943 → 0.53287 (+-0.006562) | 0.53986 → 0.5369 (+-0.0029635) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00059676 → 0.00054399 (+-5.2766e-5) | 0.00059676 → 0.00054399 (+-5.2766e-5) | 0.00059676 → 0.00054399 (+-5.2766e-5) | 0.00059676 → 0.00054399 (+-5.2766e-5) | 0.00059676 → 0.00054399 (+-5.2766e-5) | 0.19675 → 0.00054399 (+-0.19621) | 0.42859 → 0.26758 (+-0.16101) | 0.50525 → 0.42266 (+-0.082593) | 0.52992 → 0.49364 (+-0.036276) | 0.53715 → 0.52026 (+-0.016893) | 0.53912 → 0.53118 (+-0.0079378) | 0.53976 → 0.53611 (+-0.0036536) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.00026164 → 0.0038331 (+0.0035715) | 0.00026164 → 0.0038331 (+0.0035715) | 0.00026164 → 0.0038331 (+0.0035715) | 0.00026164 → 0.0038331 (+0.0035715) | 0.00026164 → 0.0038331 (+0.0035715) | 0.17586 → 0.0038331 (+-0.17202) | 0.39199 → 0.23451 (+-0.15747) | 0.4856 → 0.39244 (+-0.093154) | 0.52083 → 0.47389 (+-0.046942) | 0.53345 → 0.50973 (+-0.02372) | 0.53759 → 0.52542 (+-0.01217) | 0.53919 → 0.5331 (+-0.0060881) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.0050675 → 0.00030988 (+-0.0047576) | 0.0050675 → 0.00030988 (+-0.0047576) | 0.0050675 → 0.00030988 (+-0.0047576) | 0.0050675 → 0.00030988 (+-0.0047576) | 0.089461 → 0.00030988 (+-0.089151) | 0.4552 → 0.25608 (+-0.19912) | 0.56972 → 0.49258 (+-0.077147) | 0.59341 → 0.55871 (+-0.034699) | 0.59852 → 0.58645 (+-0.012073) | 0.59972 → 0.59418 (+-0.0055423) | 0.59993 → 0.59752 (+-0.002405) | 0.59997 → 0.59868 (+-0.0012866) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.018281 → 0.00090304 (+-0.017378) | 0.018281 → 0.00090304 (+-0.017378) | 0.018281 → 0.00090304 (+-0.017378) | 0.018281 → 0.00090304 (+-0.017378) | 0.069804 → 0.00090304 (+-0.068901) | 0.42845 → 0.22768 (+-0.20078) | 0.55742 → 0.4691 (+-0.088316) | 0.58963 → 0.54834 (+-0.041296) | 0.59739 → 0.58164 (+-0.015748) | 0.59942 → 0.59194 (+-0.0074715) | 0.59986 → 0.59652 (+-0.0033415) | 0.59996 → 0.5984 (+-0.0015688) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.0002838 → 0.00055689 (+0.00027309) | 0.0002838 → 0.00055689 (+0.00027309) | 0.0002838 → 0.00055689 (+0.00027309) | 0.0002838 → 0.00055689 (+0.00027309) | 0.0099036 → 0.00055689 (+-0.0093468) | 0.36564 → 0.16928 (+-0.19636) | 0.52333 → 0.41369 (+-0.10963) | 0.57668 → 0.51992 (+-0.056757) | 0.59277 → 0.56734 (+-0.025436) | 0.59786 → 0.58538 (+-0.012471) | 0.59929 → 0.59305 (+-0.0062347) | 0.59977 → 0.59688 (+-0.0028874) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.032026 → 0.025706 (+-0.0063194) | 0.032026 → 0.025706 (+-0.0063194) | 0.032026 → 0.025706 (+-0.0063194) | 0.032026 → 0.025706 (+-0.0063194) | 0.35362 → 0.10497 (+-0.24865) | 0.60013 → 0.46251 (+-0.13762) | 0.64939 → 0.60855 (+-0.040843) | 0.65819 → 0.63992 (+-0.018267) | 0.65966 → 0.65341 (+-0.0062487) | 0.65987 → 0.65727 (+-0.0025987) | 0.65996 → 0.65849 (+-0.0014666) | 0.65997 → 0.6588 (+-0.0011766) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.0025294 → 0.0027114 (+0.00018194) | 0.0025294 → 0.0027114 (+0.00018194) | 0.0025294 → 0.0027114 (+0.00018194) | 0.0025294 → 0.0027114 (+0.00018194) | 0.30232 → 0.057374 (+-0.24495) | 0.57325 → 0.41992 (+-0.15333) | 0.64148 → 0.58822 (+-0.053265) | 0.65639 → 0.63236 (+-0.024036) | 0.65922 → 0.65007 (+-0.0091444) | 0.65982 → 0.65592 (+-0.0038992) | 0.65994 → 0.6581 (+-0.0018395) | 0.65997 → 0.65879 (+-0.0011776) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.01512 → 0.01618 (+0.0010605) | 0.01512 → 0.01618 (+0.0010605) | 0.01512 → 0.01618 (+0.0010605) | 0.01512 → 0.01618 (+0.0010605) | 0.20053 → 0.01618 (+-0.18435) | 0.51096 → 0.34022 (+-0.17074) | 0.61797 → 0.5398 (+-0.078173) | 0.64902 → 0.61169 (+-0.037332) | 0.65692 → 0.64076 (+-0.016155) | 0.65917 → 0.65159 (+-0.007586) | 0.65973 → 0.65615 (+-0.0035807) | 0.65989 → 0.65829 (+-0.0016035) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0019122 → 0.0044162 (+0.002504) | 0.0019122 → 0.0044162 (+0.002504) | 0.0019122 → 0.0044162 (+0.002504) | 0.0019122 → 0.0044162 (+0.002504) | 0.0019122 → 0.0044162 (+0.002504) | 0.0019122 → 0.0044162 (+0.002504) | 0.23838 → 0.015399 (+-0.22298) | 0.41372 → 0.23131 (+-0.18241) | 0.49757 → 0.39148 (+-0.10609) | 0.52664 → 0.47486 (+-0.051771) | 0.53552 → 0.51148 (+-0.02404) | 0.53871 → 0.52777 (+-0.010931) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00087156 → 0.0015735 (+0.00070197) | 0.00087156 → 0.0015735 (+0.00070197) | 0.00087156 → 0.0015735 (+0.00070197) | 0.00087156 → 0.0015735 (+0.00070197) | 0.00087156 → 0.0015735 (+0.00070197) | 0.00087156 → 0.0015735 (+0.00070197) | 0.23463 → 0.016969 (+-0.21766) | 0.40891 → 0.23023 (+-0.17867) | 0.49347 → 0.38769 (+-0.10577) | 0.52446 → 0.47121 (+-0.053247) | 0.53452 → 0.50889 (+-0.025626) | 0.53831 → 0.52625 (+-0.012063) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.007268 → 0.0021291 (+-0.0051389) | 0.007268 → 0.0021291 (+-0.0051389) | 0.007268 → 0.0021291 (+-0.0051389) | 0.007268 → 0.0021291 (+-0.0051389) | 0.007268 → 0.0021291 (+-0.0051389) | 0.007268 → 0.0021291 (+-0.0051389) | 0.20632 → 0.0089792 (+-0.19734) | 0.38078 → 0.20867 (+-0.17211) | 0.47396 → 0.3619 (+-0.11207) | 0.51439 → 0.45145 (+-0.062935) | 0.52966 → 0.49608 (+-0.033577) | 0.53624 → 0.51927 (+-0.016972) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.0052222 → 0.0014255 (+-0.0037967) | 0.0052222 → 0.0014255 (+-0.0037967) | 0.0052222 → 0.0014255 (+-0.0037967) | 0.0052222 → 0.0014255 (+-0.0037967) | 0.0052222 → 0.0014255 (+-0.0037967) | 0.25167 → 0.011617 (+-0.24005) | 0.49622 → 0.32399 (+-0.17223) | 0.57337 → 0.48875 (+-0.084616) | 0.59331 → 0.56106 (+-0.03225) | 0.59847 → 0.58411 (+-0.014355) | 0.59958 → 0.59355 (+-0.0060292) | 0.5999 → 0.59718 (+-0.0027291) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012961 → 0.008697 (+-0.0042644) | 0.012961 → 0.008697 (+-0.0042644) | 0.012961 → 0.008697 (+-0.0042644) | 0.012961 → 0.008697 (+-0.0042644) | 0.012961 → 0.008697 (+-0.0042644) | 0.21936 → 0.008697 (+-0.21066) | 0.47148 → 0.28939 (+-0.18209) | 0.56322 → 0.46778 (+-0.095437) | 0.58982 → 0.55038 (+-0.039443) | 0.59736 → 0.57943 (+-0.017927) | 0.59922 → 0.59106 (+-0.0081649) | 0.5998 → 0.59614 (+-0.0036636) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.0014684 → 0.0037797 (+0.0023114) | 0.0014684 → 0.0037797 (+0.0023114) | 0.0014684 → 0.0037797 (+0.0023114) | 0.0014684 → 0.0037797 (+0.0023114) | 0.0014684 → 0.0037797 (+0.0023114) | 0.16112 → 0.0037797 (+-0.15734) | 0.41326 → 0.22559 (+-0.18767) | 0.53405 → 0.41786 (+-0.11619) | 0.57771 → 0.52063 (+-0.057082) | 0.59277 → 0.56489 (+-0.027871) | 0.59748 → 0.58352 (+-0.013966) | 0.5992 → 0.59246 (+-0.0067415) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.0028106 → 0.013909 (+0.011099) | 0.0028106 → 0.013909 (+0.011099) | 0.0028106 → 0.013909 (+0.011099) | 0.0028106 → 0.013909 (+0.011099) | 0.12894 → 0.013909 (+-0.11503) | 0.49657 → 0.25942 (+-0.23715) | 0.62735 → 0.54033 (+-0.087018) | 0.65349 → 0.61527 (+-0.038225) | 0.65856 → 0.64591 (+-0.01265) | 0.6597 → 0.65409 (+-0.0056161) | 0.6599 → 0.65736 (+-0.0025392) | 0.65997 → 0.65834 (+-0.001627) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.013263 → 0.0011257 (+-0.012137) | 0.013263 → 0.0011257 (+-0.012137) | 0.013263 → 0.0011257 (+-0.012137) | 0.013263 → 0.0011257 (+-0.012137) | 0.067465 → 0.0011257 (+-0.06634) | 0.44285 → 0.20449 (+-0.23835) | 0.60817 → 0.50027 (+-0.1079) | 0.64851 → 0.59944 (+-0.049066) | 0.65729 → 0.63927 (+-0.018022) | 0.65935 → 0.65123 (+-0.0081179) | 0.65983 → 0.65619 (+-0.0036346) | 0.65996 → 0.65825 (+-0.0017042) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.00051046 → 0.01302 (+0.01251) | 0.00051046 → 0.01302 (+0.01251) | 0.00051046 → 0.01302 (+0.01251) | 0.00051046 → 0.01302 (+0.01251) | 0.00051046 → 0.01302 (+0.01251) | 0.35219 → 0.12202 (+-0.23017) | 0.56004 → 0.41705 (+-0.14299) | 0.63106 → 0.55907 (+-0.07199) | 0.65155 → 0.61996 (+-0.031588) | 0.6576 → 0.64282 (+-0.014781) | 0.65926 → 0.65202 (+-0.0072338) | 0.65979 → 0.65645 (+-0.0033412) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0028581 → 0.0061923 (+0.0033343) | 0.0028581 → 0.0061923 (+0.0033343) | 0.0028581 → 0.0061923 (+0.0033343) | 0.0028581 → 0.0061923 (+0.0033343) | 0.0028581 → 0.0061923 (+0.0033343) | 0.0028581 → 0.0061923 (+0.0033343) | 0.25232 → 0.0061923 (+-0.24613) | 0.41968 → 0.24255 (+-0.17712) | 0.49556 → 0.4059 (+-0.089658) | 0.52405 → 0.48221 (+-0.041847) | 0.53406 → 0.51337 (+-0.020688) | 0.53801 → 0.52838 (+-0.0096296) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00027371 → 0.005597 (+0.0053233) | 0.00027371 → 0.005597 (+0.0053233) | 0.00027371 → 0.005597 (+0.0053233) | 0.00027371 → 0.005597 (+0.0053233) | 0.00027371 → 0.005597 (+0.0053233) | 0.00027371 → 0.005597 (+0.0053233) | 0.24472 → 0.005597 (+-0.23913) | 0.40935 → 0.23632 (+-0.17303) | 0.48818 → 0.3986 (+-0.089578) | 0.52012 → 0.4752 (+-0.044922) | 0.53208 → 0.50883 (+-0.023244) | 0.53716 → 0.52583 (+-0.011328) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.0055488 → 0.004073 (+-0.0014758) | 0.0055488 → 0.004073 (+-0.0014758) | 0.0055488 → 0.004073 (+-0.0014758) | 0.0055488 → 0.004073 (+-0.0014758) | 0.0055488 → 0.004073 (+-0.0014758) | 0.0055488 → 0.004073 (+-0.0014758) | 0.22154 → 0.0078122 (+-0.21373) | 0.39421 → 0.21353 (+-0.18068) | 0.47829 → 0.37324 (+-0.10505) | 0.51479 → 0.46081 (+-0.053983) | 0.5293 → 0.50147 (+-0.027831) | 0.53589 → 0.52216 (+-0.013728) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.012585 → 0.00073222 (+-0.011853) | 0.012585 → 0.00073222 (+-0.011853) | 0.012585 → 0.00073222 (+-0.011853) | 0.012585 → 0.00073222 (+-0.011853) | 0.012585 → 0.00073222 (+-0.011853) | 0.26194 → 0.00073222 (+-0.2612) | 0.4904 → 0.32233 (+-0.16807) | 0.56493 → 0.49456 (+-0.070367) | 0.58931 → 0.55939 (+-0.029923) | 0.5968 → 0.58302 (+-0.013779) | 0.59895 → 0.59245 (+-0.0065045) | 0.59971 → 0.59642 (+-0.0032897) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.0092861 → 0.00087863 (+-0.0084075) | 0.0092861 → 0.00087863 (+-0.0084075) | 0.0092861 → 0.00087863 (+-0.0084075) | 0.0092861 → 0.00087863 (+-0.0084075) | 0.0092861 → 0.00087863 (+-0.0084075) | 0.22652 → 0.00087863 (+-0.22564) | 0.4653 → 0.28402 (+-0.18128) | 0.55307 → 0.47333 (+-0.079734) | 0.58419 → 0.54788 (+-0.036313) | 0.59483 → 0.57728 (+-0.017548) | 0.59817 → 0.58972 (+-0.0084575) | 0.59943 → 0.5951 (+-0.0043328) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.0050881 → 0.00055855 (+-0.0045296) | 0.0050881 → 0.00055855 (+-0.0045296) | 0.0050881 → 0.00055855 (+-0.0045296) | 0.0050881 → 0.00055855 (+-0.0045296) | 0.0050881 → 0.00055855 (+-0.0045296) | 0.16618 → 0.00055855 (+-0.16562) | 0.42841 → 0.22119 (+-0.20722) | 0.53466 → 0.42599 (+-0.10867) | 0.57587 → 0.52495 (+-0.050921) | 0.59131 → 0.56738 (+-0.023938) | 0.59668 → 0.58475 (+-0.01193) | 0.59885 → 0.59292 (+-0.0059265) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.0072746 → 0.0056888 (+-0.0015858) | 0.0072746 → 0.0056888 (+-0.0015858) | 0.0072746 → 0.0056888 (+-0.0015858) | 0.0072746 → 0.0056888 (+-0.0015858) | 0.14336 → 0.0056888 (+-0.13767) | 0.48957 → 0.26401 (+-0.22556) | 0.61397 → 0.53744 (+-0.076536) | 0.64777 → 0.6116 (+-0.036174) | 0.65654 → 0.64304 (+-0.013501) | 0.65911 → 0.65248 (+-0.0066227) | 0.65973 → 0.65637 (+-0.0033618) | 0.65991 → 0.65795 (+-0.0019607) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.0016012 → 0.0042781 (+0.0026769) | 0.0016012 → 0.0042781 (+0.0026769) | 0.0016012 → 0.0042781 (+0.0026769) | 0.0016012 → 0.0042781 (+0.0026769) | 0.069822 → 0.0042781 (+-0.065544) | 0.44472 → 0.20274 (+-0.24198) | 0.59374 → 0.50123 (+-0.092504) | 0.64052 → 0.59518 (+-0.045343) | 0.65397 → 0.63561 (+-0.018362) | 0.65828 → 0.64951 (+-0.0087706) | 0.65943 → 0.65485 (+-0.0045724) | 0.65984 → 0.65725 (+-0.0025951) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.00054882 → 0.00067312 (+0.0001243) | 0.00054882 → 0.00067312 (+0.0001243) | 0.00054882 → 0.00067312 (+0.0001243) | 0.00054882 → 0.00067312 (+0.0001243) | 0.00054882 → 0.00067312 (+0.0001243) | 0.36369 → 0.11051 (+-0.25318) | 0.5612 → 0.41993 (+-0.14128) | 0.62729 → 0.56206 (+-0.065234) | 0.64892 → 0.6213 (+-0.027621) | 0.65641 → 0.64325 (+-0.013161) | 0.65874 → 0.65217 (+-0.0065677) | 0.65961 → 0.65598 (+-0.0036271) |

### channel-eye link leg: T-18, columns 13–24 of 41

| Corner | `eye_win_12` (V) | `eye_win_13` (V) | `eye_win_14` (V) | `eye_win_15` (V) | `eye_win_16` (V) | `eye_win_17` (V) | `eye_win_18` (V) | `eye_win_19` (V) | `eye_mx_01` (V) | `eye_mx_02` (V) | `eye_mx_03` (V) | `eye_mx_04` (V) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53953 → 0.53489 (+-0.0046338) | 0.53911 → 0.53764 (+-0.00147) | 0.5391 → 0.53854 (+-0.0005539) | 0.5391 → 0.53874 (+-0.0003613) | 0.3585 → 0.50735 (+0.14885) | 0.059127 → 0.25646 (+0.19733) | 0.0045569 → 0.0047855 (+0.00022857) | 0.0045569 → 0.0025115 (+-0.0020454) | 0.0045569 → 0.0025115 (+-0.0020454) | 0.0045569 → 0.0025115 (+-0.0020454) | 0.0045569 → 0.0025115 (+-0.0020454) | 0.0045569 → 0.0025115 (+-0.0020454) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.5393 → 0.53395 (+-0.0053509) | 0.53909 → 0.53712 (+-0.0019641) | 0.53907 → 0.53841 (+-0.0006566) | 0.53907 → 0.53872 (+-0.0003507) | 0.35334 → 0.49762 (+0.14428) | 0.05542 → 0.25464 (+0.19922) | 6.4943e-5 → 0.0087431 (+0.0086782) | 6.4943e-5 → 0.005972 (+0.005907) | 6.4943e-5 → 0.005972 (+0.005907) | 6.4943e-5 → 0.005972 (+0.005907) | 6.4943e-5 → 0.005972 (+0.005907) | 6.4943e-5 → 0.005972 (+0.005907) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53883 → 0.53033 (+-0.0085008) | 0.53903 → 0.53531 (+-0.003719) | 0.53902 → 0.53768 (+-0.0013339) | 0.53902 → 0.53859 (+-0.0004236) | 0.34011 → 0.47434 (+0.13422) | 0.061713 → 0.25157 (+0.18985) | 0.006696 → 0.0092156 (+0.0025196) | 0.006696 → 0.0018647 (+-0.0048313) | 0.006696 → 0.0018647 (+-0.0048313) | 0.006696 → 0.0018647 (+-0.0048313) | 0.006696 → 0.0018647 (+-0.0048313) | 0.006696 → 0.0018647 (+-0.0048313) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59993 → 0.59853 (+-0.0014095) | 0.59914 → 0.59892 (+-0.0002258) | 0.59914 → 0.59899 (+-0.000148) | 0.59658 → 0.59899 (+0.0024191) | 0.13714 → 0.393 (+0.25586) | 0.012571 → 0.011844 (+-0.00072661) | 0.012571 → 0.0044893 (+-0.0080814) | 0.012571 → 0.0044893 (+-0.0080814) | 0.012571 → 0.0044893 (+-0.0080814) | 0.012571 → 0.0044893 (+-0.0080814) | 0.012571 → 0.0044893 (+-0.0080814) | 0.012571 → 0.0044893 (+-0.0080814) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59988 → 0.59801 (+-0.0018608) | 0.5991 → 0.59866 (+-0.0004392) | 0.5991 → 0.59891 (+-0.000194) | 0.5911 → 0.59891 (+0.0078067) | 0.1698 → 0.39955 (+0.22975) | 0.0080481 → 0.008471 (+0.00042287) | 0.0080481 → 0.008471 (+0.00042287) | 0.0080481 → 0.008471 (+0.00042287) | 0.0080481 → 0.008471 (+0.00042287) | 0.0080481 → 0.008471 (+0.00042287) | 0.0080481 → 0.008471 (+0.00042287) | 0.0080481 → 0.008471 (+0.00042287) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59973 → 0.59629 (+-0.0034464) | 0.59903 → 0.59814 (+-0.0008879) | 0.59903 → 0.59874 (+-0.0002903) | 0.57504 → 0.59874 (+0.023702) | 0.21089 → 0.40738 (+0.19649) | 0.00029414 → 0.058784 (+0.05849) | 0.00029414 → 0.00023864 (+-5.5507e-5) | 0.00029414 → 0.00023864 (+-5.5507e-5) | 0.00029414 → 0.00023864 (+-5.5507e-5) | 0.00029414 → 0.00023864 (+-5.5507e-5) | 0.00029414 → 0.00023864 (+-5.5507e-5) | 0.00029414 → 0.00023864 (+-5.5507e-5) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65998 → 0.65896 (+-0.0010189) | 0.65917 → 0.65896 (+-0.0002049) | 0.65917 → 0.65896 (+-0.0002049) | 0.57435 → 0.65902 (+0.084672) | 0.017877 → 0.18206 (+0.16418) | 0.017877 → 0.0045234 (+-0.013353) | 0.017877 → 0.0045234 (+-0.013353) | 0.017877 → 0.0045234 (+-0.013353) | 0.017877 → 0.0045234 (+-0.013353) | 0.017877 → 0.0045234 (+-0.013353) | 0.017877 → 0.0045234 (+-0.013353) | 0.1342 → 0.0045234 (+-0.12968) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65997 → 0.65878 (+-0.0011908) | 0.65912 → 0.65883 (+-0.0002902) | 0.65912 → 0.65883 (+-0.0002902) | 0.57244 → 0.65896 (+0.086521) | 0.011667 → 0.21488 (+0.20322) | 0.011667 → 0.003151 (+-0.0085156) | 0.011667 → 0.003151 (+-0.0085156) | 0.011667 → 0.003151 (+-0.0085156) | 0.011667 → 0.003151 (+-0.0085156) | 0.011667 → 0.003151 (+-0.0085156) | 0.011667 → 0.003151 (+-0.0085156) | 0.072229 → 0.003151 (+-0.069078) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.6599 → 0.6581 (+-0.0018092) | 0.65903 → 0.65842 (+-0.0006088) | 0.65903 → 0.65871 (+-0.000322) | 0.56374 → 0.65248 (+0.088733) | 0.043222 → 0.28552 (+0.2423) | 0.0075714 → 0.0057194 (+-0.001852) | 0.0075714 → 0.0057194 (+-0.001852) | 0.0075714 → 0.0057194 (+-0.001852) | 0.0075714 → 0.0057194 (+-0.001852) | 0.0075714 → 0.0057194 (+-0.001852) | 0.0075714 → 0.0057194 (+-0.001852) | 0.0075714 → 0.0057194 (+-0.001852) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53678 → 0.51938 (+-0.017403) | 0.53881 → 0.53087 (+-0.0079416) | 0.53903 → 0.5355 (+-0.0035285) | 0.53903 → 0.53759 (+-0.0014378) | 0.49725 → 0.53833 (+0.041072) | 0.25333 → 0.43526 (+0.18193) | 0.0029821 → 0.22193 (+0.21895) | 0.0015198 → 0.0064893 (+0.0049694) | 0.0015198 → 0.0001006 (+-0.0014192) | 0.0015198 → 0.0001006 (+-0.0014192) | 0.0015198 → 0.0001006 (+-0.0014192) | 0.0015198 → 0.0001006 (+-0.0014192) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53556 → 0.51657 (+-0.018991) | 0.53825 → 0.5293 (+-0.0089471) | 0.53901 → 0.53446 (+-0.0045472) | 0.53901 → 0.53708 (+-0.0019255) | 0.49102 → 0.53802 (+0.047002) | 0.25677 → 0.42572 (+0.16895) | 0.00067102 → 0.21101 (+0.21034) | 0.00067102 → 0.0021732 (+0.0015022) | 0.00067102 → 0.00021977 (+-0.00045125) | 0.00067102 → 0.00021977 (+-0.00045125) | 0.00067102 → 0.00021977 (+-0.00045125) | 0.00067102 → 0.00021977 (+-0.00045125) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53391 → 0.50712 (+-0.026797) | 0.53745 → 0.52391 (+-0.013549) | 0.53889 → 0.53153 (+-0.0073576) | 0.53896 → 0.53545 (+-0.0035037) | 0.47025 → 0.53713 (+0.066873) | 0.25618 → 0.41639 (+0.16022) | 0.0075806 → 0.21536 (+0.20778) | 0.0075806 → 0.0093104 (+0.0017298) | 0.0075806 → 0.0032558 (+-0.0043248) | 0.0075806 → 0.0032558 (+-0.0043248) | 0.0075806 → 0.0032558 (+-0.0043248) | 0.0075806 → 0.0032558 (+-0.0043248) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59962 → 0.59609 (+-0.0035261) | 0.59911 → 0.59784 (+-0.001273) | 0.5991 → 0.59869 (+-0.0004087) | 0.5991 → 0.59869 (+-0.0004087) | 0.34411 → 0.53759 (+0.19348) | 0.0015616 → 0.19726 (+0.1957) | 0.0015616 → 0.0011436 (+-0.00041791) | 0.0015616 → 0.0011436 (+-0.00041791) | 0.0015616 → 0.0011436 (+-0.00041791) | 0.0015616 → 0.0011436 (+-0.00041791) | 0.0015616 → 0.0011436 (+-0.00041791) | 0.0015616 → 0.0011436 (+-0.00041791) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59927 → 0.59444 (+-0.0048221) | 0.59907 → 0.59698 (+-0.0020891) | 0.59906 → 0.59849 (+-0.0005633) | 0.59906 → 0.59857 (+-0.0004874) | 0.37225 → 0.53353 (+0.16129) | 0.0013921 → 0.22056 (+0.21916) | 0.0013921 → 0.001008 (+-0.00038403) | 0.0013921 → 0.001008 (+-0.00038403) | 0.0013921 → 0.001008 (+-0.00038403) | 0.0013921 → 0.001008 (+-0.00038403) | 0.0013921 → 0.001008 (+-0.00038403) | 0.0013921 → 0.001008 (+-0.00038403) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59856 → 0.59029 (+-0.0082683) | 0.599 → 0.59537 (+-0.0036277) | 0.59898 → 0.59749 (+-0.0014931) | 0.59898 → 0.59815 (+-0.0008385) | 0.38872 → 0.53542 (+0.1467) | 0.049723 → 0.26541 (+0.21569) | 3.4112e-5 → 0.0041871 (+0.004153) | 3.4112e-5 → 0.0041871 (+0.004153) | 3.4112e-5 → 0.0041871 (+0.004153) | 3.4112e-5 → 0.0041871 (+0.004153) | 3.4112e-5 → 0.0041871 (+0.004153) | 3.4112e-5 → 0.0041871 (+0.004153) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65991 → 0.65837 (+-0.0015396) | 0.65914 → 0.6587 (+-0.0004395) | 0.65914 → 0.6587 (+-0.0004395) | 0.65019 → 0.6588 (+0.0086108) | 0.10986 → 0.38171 (+0.27185) | 0.0021839 → 0.011861 (+0.009677) | 0.0021839 → 0.011861 (+0.009677) | 0.0021839 → 0.011861 (+0.009677) | 0.0021839 → 0.011861 (+0.009677) | 0.0021839 → 0.011861 (+0.009677) | 0.0021839 → 0.011861 (+0.009677) | 0.0021839 → 0.011861 (+0.009677) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65982 → 0.65757 (+-0.0022448) | 0.65909 → 0.6585 (+-0.0005891) | 0.65909 → 0.65854 (+-0.0005449) | 0.65114 → 0.65873 (+0.007593) | 0.16391 → 0.41329 (+0.24937) | 0.00041197 → 0.012685 (+0.012273) | 0.00041197 → 0.0093456 (+0.0089336) | 0.00041197 → 0.0093456 (+0.0089336) | 0.00041197 → 0.0093456 (+0.0089336) | 0.00041197 → 0.0093456 (+0.0089336) | 0.00041197 → 0.0093456 (+0.0089336) | 0.00041197 → 0.0093456 (+0.0089336) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65955 → 0.65588 (+-0.0036757) | 0.659 → 0.65769 (+-0.0013062) | 0.659 → 0.65834 (+-0.0006604) | 0.64287 → 0.65849 (+0.015622) | 0.24356 → 0.46528 (+0.22172) | 0.010921 → 0.067464 (+0.056543) | 0.010921 → 0.0056969 (+-0.0052243) | 0.010921 → 0.0056969 (+-0.0052243) | 0.010921 → 0.0056969 (+-0.0052243) | 0.010921 → 0.0056969 (+-0.0052243) | 0.010921 → 0.0056969 (+-0.0052243) | 0.010921 → 0.0056969 (+-0.0052243) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53996 → 0.53836 (+-0.0015936) | 0.53916 → 0.53868 (+-0.0004844) | 0.53916 → 0.53868 (+-0.0004844) | 0.5389 → 0.53905 (+0.0001433) | 0.13499 → 0.35838 (+0.22339) | 0.0025037 → 0.024022 (+0.021518) | 0.0025037 → 0.00022028 (+-0.0022834) | 0.0025037 → 0.00022028 (+-0.0022834) | 0.0025037 → 0.00022028 (+-0.0022834) | 0.0025037 → 0.00022028 (+-0.0022834) | 0.0025037 → 0.00022028 (+-0.0022834) | 0.0025037 → 0.00022028 (+-0.0022834) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53992 → 0.53792 (+-0.0019988) | 0.53913 → 0.53876 (+-0.0003729) | 0.53913 → 0.53876 (+-0.0003729) | 0.52922 → 0.53898 (+0.0097592) | 0.1399 → 0.35017 (+0.21026) | 0.00059676 → 0.024551 (+0.023954) | 0.00059676 → 0.00054399 (+-5.2766e-5) | 0.00059676 → 0.00054399 (+-5.2766e-5) | 0.00059676 → 0.00054399 (+-5.2766e-5) | 0.00059676 → 0.00054399 (+-5.2766e-5) | 0.00059676 → 0.00054399 (+-5.2766e-5) | 0.00059676 → 0.00054399 (+-5.2766e-5) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53967 → 0.53628 (+-0.003392) | 0.53904 → 0.53841 (+-0.0006335) | 0.53904 → 0.53853 (+-0.0005107) | 0.50592 → 0.53884 (+0.032918) | 0.15577 → 0.33465 (+0.17888) | 0.00026164 → 0.040641 (+0.040379) | 0.00026164 → 0.0038331 (+0.0035715) | 0.00026164 → 0.0038331 (+0.0035715) | 0.00026164 → 0.0038331 (+0.0035715) | 0.00026164 → 0.0038331 (+0.0035715) | 0.00026164 → 0.0038331 (+0.0035715) | 0.00026164 → 0.0038331 (+0.0035715) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59999 → 0.5989 (+-0.0010864) | 0.59919 → 0.5989 (+-0.0002864) | 0.59919 → 0.59901 (+-0.0001771) | 0.51524 → 0.59901 (+0.083768) | 0.0050675 → 0.14404 (+0.13897) | 0.0050675 → 0.00030988 (+-0.0047576) | 0.0050675 → 0.00030988 (+-0.0047576) | 0.0050675 → 0.00030988 (+-0.0047576) | 0.0050675 → 0.00030988 (+-0.0047576) | 0.0050675 → 0.00030988 (+-0.0047576) | 0.0050675 → 0.00030988 (+-0.0047576) | 0.089461 → 0.00030988 (+-0.089151) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59998 → 0.59893 (+-0.0010526) | 0.59914 → 0.59893 (+-0.0002136) | 0.59914 → 0.59902 (+-0.0001248) | 0.50087 → 0.59441 (+0.09354) | 0.018281 → 0.17236 (+0.15408) | 0.018281 → 0.00090304 (+-0.017378) | 0.018281 → 0.00090304 (+-0.017378) | 0.018281 → 0.00090304 (+-0.017378) | 0.018281 → 0.00090304 (+-0.017378) | 0.018281 → 0.00090304 (+-0.017378) | 0.018281 → 0.00090304 (+-0.017378) | 0.069804 → 0.00090304 (+-0.068901) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59989 → 0.5982 (+-0.0016906) | 0.59904 → 0.5985 (+-0.0005491) | 0.59904 → 0.59868 (+-0.0003674) | 0.48162 → 0.57774 (+0.096114) | 0.0002838 → 0.20976 (+0.20948) | 0.0002838 → 0.00055689 (+0.00027309) | 0.0002838 → 0.00055689 (+0.00027309) | 0.0002838 → 0.00055689 (+0.00027309) | 0.0002838 → 0.00055689 (+0.00027309) | 0.0002838 → 0.00055689 (+0.00027309) | 0.0002838 → 0.00055689 (+0.00027309) | 0.0099036 → 0.00055689 (+-0.0093468) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65999 → 0.6588 (+-0.0011879) | 0.65921 → 0.6588 (+-0.0004085) | 0.65921 → 0.6588 (+-0.0004085) | 0.41277 → 0.59183 (+0.17906) | 0.032026 → 0.025706 (+-0.0063194) | 0.032026 → 0.025706 (+-0.0063194) | 0.032026 → 0.025706 (+-0.0063194) | 0.032026 → 0.025706 (+-0.0063194) | 0.032026 → 0.025706 (+-0.0063194) | 0.032026 → 0.025706 (+-0.0063194) | 0.032026 → 0.025706 (+-0.0063194) | 0.35362 → 0.10497 (+-0.24865) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65999 → 0.65879 (+-0.0011913) | 0.65915 → 0.65881 (+-0.0003444) | 0.65915 → 0.65885 (+-0.0003014) | 0.41661 → 0.58599 (+0.16938) | 0.0025294 → 0.0027114 (+0.00018194) | 0.0025294 → 0.0027114 (+0.00018194) | 0.0025294 → 0.0027114 (+0.00018194) | 0.0025294 → 0.0027114 (+0.00018194) | 0.0025294 → 0.0027114 (+0.00018194) | 0.0025294 → 0.0027114 (+0.00018194) | 0.0025294 → 0.0027114 (+0.00018194) | 0.30232 → 0.057374 (+-0.24495) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65994 → 0.65852 (+-0.0014179) | 0.65905 → 0.65852 (+-0.000531) | 0.65905 → 0.65852 (+-0.000531) | 0.4218 → 0.5713 (+0.1495) | 0.01512 → 0.06349 (+0.04837) | 0.01512 → 0.01618 (+0.0010605) | 0.01512 → 0.01618 (+0.0010605) | 0.01512 → 0.01618 (+0.0010605) | 0.01512 → 0.01618 (+0.0010605) | 0.01512 → 0.01618 (+0.0010605) | 0.01512 → 0.01618 (+0.0010605) | 0.20053 → 0.01618 (+-0.18435) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53956 → 0.53423 (+-0.0053303) | 0.53911 → 0.53739 (+-0.0017283) | 0.53911 → 0.53801 (+-0.0011074) | 0.53911 → 0.53846 (+-0.0006547) | 0.3185 → 0.47866 (+0.16015) | 0.057279 → 0.22764 (+0.17036) | 0.0019122 → 0.0044162 (+0.002504) | 0.0019122 → 0.0044162 (+0.002504) | 0.0019122 → 0.0044162 (+0.002504) | 0.0019122 → 0.0044162 (+0.002504) | 0.0019122 → 0.0044162 (+0.002504) | 0.0019122 → 0.0044162 (+0.002504) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.5394 → 0.53321 (+-0.0061916) | 0.53909 → 0.5369 (+-0.0021924) | 0.53909 → 0.53808 (+-0.0010095) | 0.53909 → 0.53849 (+-0.0005945) | 0.31754 → 0.46899 (+0.15145) | 0.053729 → 0.22678 (+0.17305) | 0.00087156 → 0.0015735 (+0.00070197) | 0.00087156 → 0.0015735 (+0.00070197) | 0.00087156 → 0.0015735 (+0.00070197) | 0.00087156 → 0.0015735 (+0.00070197) | 0.00087156 → 0.0015735 (+0.00070197) | 0.00087156 → 0.0015735 (+0.00070197) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53848 → 0.52905 (+-0.0094255) | 0.53902 → 0.53469 (+-0.0043342) | 0.53902 → 0.53769 (+-0.001329) | 0.53902 → 0.53819 (+-0.0008279) | 0.31369 → 0.4475 (+0.13381) | 0.059728 → 0.22862 (+0.16889) | 0.007268 → 0.0021291 (+-0.0051389) | 0.007268 → 0.0021291 (+-0.0051389) | 0.007268 → 0.0021291 (+-0.0051389) | 0.007268 → 0.0021291 (+-0.0051389) | 0.007268 → 0.0021291 (+-0.0051389) | 0.007268 → 0.0021291 (+-0.0051389) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59997 → 0.59838 (+-0.0015862) | 0.59916 → 0.59849 (+-0.0006691) | 0.59916 → 0.59849 (+-0.0006691) | 0.57924 → 0.59849 (+0.019252) | 0.11272 → 0.34314 (+0.23042) | 0.0052222 → 0.0014255 (+-0.0037967) | 0.0052222 → 0.0014255 (+-0.0037967) | 0.0052222 → 0.0014255 (+-0.0037967) | 0.0052222 → 0.0014255 (+-0.0037967) | 0.0052222 → 0.0014255 (+-0.0037967) | 0.0052222 → 0.0014255 (+-0.0037967) | 0.0052222 → 0.0014255 (+-0.0037967) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59994 → 0.59784 (+-0.0020979) | 0.59912 → 0.5985 (+-0.0006208) | 0.59912 → 0.5985 (+-0.0006149) | 0.57251 → 0.5985 (+0.025994) | 0.14522 → 0.36052 (+0.2153) | 0.012961 → 0.019727 (+0.0067651) | 0.012961 → 0.008697 (+-0.0042644) | 0.012961 → 0.008697 (+-0.0042644) | 0.012961 → 0.008697 (+-0.0042644) | 0.012961 → 0.008697 (+-0.0042644) | 0.012961 → 0.008697 (+-0.0042644) | 0.012961 → 0.008697 (+-0.0042644) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.5997 → 0.59595 (+-0.0037513) | 0.59903 → 0.59816 (+-0.0008737) | 0.59903 → 0.59832 (+-0.0007133) | 0.55581 → 0.59832 (+0.042512) | 0.19381 → 0.37262 (+0.17881) | 0.0014684 → 0.070559 (+0.069091) | 0.0014684 → 0.0037797 (+0.0023114) | 0.0014684 → 0.0037797 (+0.0023114) | 0.0014684 → 0.0037797 (+0.0023114) | 0.0014684 → 0.0037797 (+0.0023114) | 0.0014684 → 0.0037797 (+0.0023114) | 0.0014684 → 0.0037797 (+0.0023114) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65998 → 0.65834 (+-0.0016397) | 0.65919 → 0.65834 (+-0.0008468) | 0.65919 → 0.65834 (+-0.0008468) | 0.53003 → 0.65034 (+0.12031) | 0.0028106 → 0.14825 (+0.14544) | 0.0028106 → 0.013909 (+0.011099) | 0.0028106 → 0.013909 (+0.011099) | 0.0028106 → 0.013909 (+0.011099) | 0.0028106 → 0.013909 (+0.011099) | 0.0028106 → 0.013909 (+0.011099) | 0.0028106 → 0.013909 (+0.011099) | 0.12894 → 0.013909 (+-0.11503) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65997 → 0.65835 (+-0.001619) | 0.65913 → 0.65835 (+-0.0007832) | 0.65913 → 0.65835 (+-0.0007832) | 0.53804 → 0.64806 (+0.11002) | 0.013263 → 0.20471 (+0.19144) | 0.013263 → 0.0011257 (+-0.012137) | 0.013263 → 0.0011257 (+-0.012137) | 0.013263 → 0.0011257 (+-0.012137) | 0.013263 → 0.0011257 (+-0.012137) | 0.013263 → 0.0011257 (+-0.012137) | 0.013263 → 0.0011257 (+-0.012137) | 0.067465 → 0.0011257 (+-0.06634) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65991 → 0.65788 (+-0.0020328) | 0.65903 → 0.6582 (+-0.0008369) | 0.65903 → 0.65823 (+-0.0008029) | 0.5292 → 0.63652 (+0.10732) | 0.056957 → 0.26862 (+0.21166) | 0.00051046 → 0.01302 (+0.01251) | 0.00051046 → 0.01302 (+0.01251) | 0.00051046 → 0.01302 (+0.01251) | 0.00051046 → 0.01302 (+0.01251) | 0.00051046 → 0.01302 (+0.01251) | 0.00051046 → 0.01302 (+0.01251) | 0.00051046 → 0.01302 (+0.01251) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53926 → 0.5343 (+-0.0049588) | 0.5391 → 0.53697 (+-0.0021259) | 0.53908 → 0.53847 (+-0.0006111) | 0.53908 → 0.53889 (+-0.0001919) | 0.3803 → 0.50628 (+0.12597) | 0.062314 → 0.24633 (+0.18402) | 0.0028581 → 0.010834 (+0.0079757) | 0.0028581 → 0.0061923 (+0.0033343) | 0.0028581 → 0.0061923 (+0.0033343) | 0.0028581 → 0.0061923 (+0.0033343) | 0.0028581 → 0.0061923 (+0.0033343) | 0.0028581 → 0.0061923 (+0.0033343) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53887 → 0.53294 (+-0.005931) | 0.53906 → 0.5362 (+-0.0028579) | 0.53906 → 0.53805 (+-0.0010097) | 0.53906 → 0.53874 (+-0.0003151) | 0.36155 → 0.48835 (+0.1268) | 0.059009 → 0.23687 (+0.17786) | 0.00027371 → 0.006943 (+0.0066693) | 0.00027371 → 0.005597 (+0.0053233) | 0.00027371 → 0.005597 (+0.0053233) | 0.00027371 → 0.005597 (+0.0053233) | 0.00027371 → 0.005597 (+0.0053233) | 0.00027371 → 0.005597 (+0.0053233) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53825 → 0.53079 (+-0.007465) | 0.53901 → 0.53522 (+-0.0037891) | 0.539 → 0.53724 (+-0.0017601) | 0.539 → 0.53837 (+-0.0006266) | 0.36022 → 0.47792 (+0.1177) | 0.070684 → 0.24743 (+0.17675) | 0.0055488 → 0.004073 (+-0.0014758) | 0.0055488 → 0.004073 (+-0.0014758) | 0.0055488 → 0.004073 (+-0.0014758) | 0.0055488 → 0.004073 (+-0.0014758) | 0.0055488 → 0.004073 (+-0.0014758) | 0.0055488 → 0.004073 (+-0.0014758) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59989 → 0.5981 (+-0.0017903) | 0.59913 → 0.59873 (+-0.0004059) | 0.59913 → 0.59897 (+-0.0001597) | 0.59913 → 0.59897 (+-0.0001597) | 0.15083 → 0.37304 (+0.22221) | 0.012585 → 0.015717 (+0.0031318) | 0.012585 → 0.00073222 (+-0.011853) | 0.012585 → 0.00073222 (+-0.011853) | 0.012585 → 0.00073222 (+-0.011853) | 0.012585 → 0.00073222 (+-0.011853) | 0.012585 → 0.00073222 (+-0.011853) | 0.012585 → 0.00073222 (+-0.011853) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59978 → 0.5974 (+-0.0023862) | 0.59908 → 0.59841 (+-0.0006639) | 0.59908 → 0.59869 (+-0.0003864) | 0.59908 → 0.59891 (+-0.0001707) | 0.16868 → 0.3753 (+0.20662) | 0.0092861 → 0.012106 (+0.0028203) | 0.0092861 → 0.00087863 (+-0.0084075) | 0.0092861 → 0.00087863 (+-0.0084075) | 0.0092861 → 0.00087863 (+-0.0084075) | 0.0092861 → 0.00087863 (+-0.0084075) | 0.0092861 → 0.00087863 (+-0.0084075) | 0.0092861 → 0.00087863 (+-0.0084075) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59955 → 0.59624 (+-0.0033027) | 0.599 → 0.59778 (+-0.0012181) | 0.599 → 0.5985 (+-0.0004955) | 0.59021 → 0.59872 (+0.0085144) | 0.21387 → 0.40232 (+0.18845) | 0.0050881 → 0.063754 (+0.058666) | 0.0050881 → 0.00055855 (+-0.0045296) | 0.0050881 → 0.00055855 (+-0.0045296) | 0.0050881 → 0.00055855 (+-0.0045296) | 0.0050881 → 0.00055855 (+-0.0045296) | 0.0050881 → 0.00055855 (+-0.0045296) | 0.0050881 → 0.00055855 (+-0.0045296) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65997 → 0.65882 (+-0.0011488) | 0.65915 → 0.65882 (+-0.0003305) | 0.65915 → 0.65899 (+-0.0001599) | 0.59886 → 0.65899 (+0.060136) | 0.0072746 → 0.15546 (+0.14818) | 0.0072746 → 0.0056888 (+-0.0015858) | 0.0072746 → 0.0056888 (+-0.0015858) | 0.0072746 → 0.0056888 (+-0.0015858) | 0.0072746 → 0.0056888 (+-0.0015858) | 0.0072746 → 0.0056888 (+-0.0015858) | 0.0072746 → 0.0056888 (+-0.0015858) | 0.14336 → 0.0056888 (+-0.13767) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65995 → 0.65845 (+-0.0014948) | 0.65909 → 0.65851 (+-0.0005755) | 0.65909 → 0.65886 (+-0.0002278) | 0.59664 → 0.65891 (+0.062272) | 0.0016012 → 0.19691 (+0.1953) | 0.0016012 → 0.0042781 (+0.0026769) | 0.0016012 → 0.0042781 (+0.0026769) | 0.0016012 → 0.0042781 (+0.0026769) | 0.0016012 → 0.0042781 (+0.0026769) | 0.0016012 → 0.0042781 (+0.0026769) | 0.0016012 → 0.0042781 (+0.0026769) | 0.069822 → 0.0042781 (+-0.065544) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65984 → 0.65773 (+-0.0021113) | 0.65899 → 0.6585 (+-0.0004911) | 0.65899 → 0.65872 (+-0.0002658) | 0.59355 → 0.65874 (+0.065191) | 0.045232 → 0.27274 (+0.22751) | 0.00054882 → 0.00067312 (+0.0001243) | 0.00054882 → 0.00067312 (+0.0001243) | 0.00054882 → 0.00067312 (+0.0001243) | 0.00054882 → 0.00067312 (+0.0001243) | 0.00054882 → 0.00067312 (+0.0001243) | 0.00054882 → 0.00067312 (+0.0001243) | 0.00054882 → 0.00067312 (+0.0001243) |

### channel-eye link leg: T-18, columns 25–36 of 41

| Corner | `eye_mx_05` (V) | `eye_mx_06` (V) | `eye_mx_07` (V) | `eye_mx_08` (V) | `eye_mx_09` (V) | `eye_mx_10` (V) | `eye_mx_11` (V) | `eye_mx_12` (V) | `eye_mx_13` (V) | `eye_mx_14` (V) | `eye_mx_15` (V) | `eye_mx_16` (V) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0045569 → 0.0025115 (+-0.0020454) | 0.25082 → 0.0025115 (+-0.24831) | 0.42643 → 0.23884 (+-0.1876) | 0.50305 → 0.39943 (+-0.10363) | 0.52769 → 0.48088 (+-0.046814) | 0.53572 → 0.51422 (+-0.021498) | 0.53866 → 0.52915 (+-0.0095172) | 0.53953 → 0.53489 (+-0.0046338) | 0.53953 → 0.53764 (+-0.0018889) | 0.53953 → 0.53854 (+-0.0009833) | 0.53953 → 0.53874 (+-0.0007907) | 0.53953 → 0.53874 (+-0.0007907) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 6.4943e-5 → 0.005972 (+0.005907) | 0.24772 → 0.005972 (+-0.24175) | 0.42211 → 0.23822 (+-0.1839) | 0.49829 → 0.39606 (+-0.10223) | 0.52511 → 0.47732 (+-0.047788) | 0.53446 → 0.5118 (+-0.022658) | 0.53814 → 0.52773 (+-0.010414) | 0.5393 → 0.53395 (+-0.0053509) | 0.5393 → 0.53712 (+-0.0021836) | 0.5393 → 0.53841 (+-0.0008904) | 0.5393 → 0.53872 (+-0.0005845) | 0.5393 → 0.53872 (+-0.0005845) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.006696 → 0.0018647 (+-0.0048313) | 0.22045 → 0.0018647 (+-0.21859) | 0.39529 → 0.21708 (+-0.17822) | 0.48275 → 0.37194 (+-0.11082) | 0.51841 → 0.45885 (+-0.059561) | 0.53156 → 0.50028 (+-0.031277) | 0.53703 → 0.5215 (+-0.015525) | 0.53883 → 0.53033 (+-0.0085008) | 0.53903 → 0.53531 (+-0.003719) | 0.53903 → 0.53768 (+-0.0013488) | 0.53903 → 0.53859 (+-0.0004385) | 0.53903 → 0.53859 (+-0.0004385) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.2567 → 0.0044893 (+-0.25221) | 0.50282 → 0.3235 (+-0.17933) | 0.57106 → 0.49394 (+-0.077122) | 0.59191 → 0.56272 (+-0.029195) | 0.59769 → 0.58505 (+-0.012639) | 0.59932 → 0.59377 (+-0.0055485) | 0.59981 → 0.59707 (+-0.0027471) | 0.59993 → 0.59853 (+-0.0014095) | 0.59993 → 0.59892 (+-0.001018) | 0.59993 → 0.59899 (+-0.0009402) | 0.59993 → 0.59899 (+-0.0009402) | 0.59993 → 0.59899 (+-0.0009402) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.22647 → 0.0089061 (+-0.21757) | 0.48254 → 0.29 (+-0.19254) | 0.56187 → 0.47411 (+-0.087765) | 0.58818 → 0.55273 (+-0.035458) | 0.59635 → 0.58071 (+-0.015636) | 0.59882 → 0.59155 (+-0.007268) | 0.59965 → 0.59609 (+-0.0035572) | 0.59988 → 0.59801 (+-0.0018608) | 0.59988 → 0.59866 (+-0.0012113) | 0.59988 → 0.59891 (+-0.0009661) | 0.59988 → 0.59891 (+-0.0009661) | 0.59988 → 0.59891 (+-0.0009661) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.16988 → 0.00023864 (+-0.16964) | 0.42797 → 0.22855 (+-0.19943) | 0.54056 → 0.42598 (+-0.11458) | 0.58054 → 0.52503 (+-0.055511) | 0.59379 → 0.56722 (+-0.026578) | 0.59777 → 0.58468 (+-0.013089) | 0.59928 → 0.59296 (+-0.006319) | 0.59973 → 0.59629 (+-0.0034464) | 0.59973 → 0.59814 (+-0.0015893) | 0.59973 → 0.59874 (+-0.0009917) | 0.59973 → 0.59874 (+-0.0009917) | 0.59973 → 0.59874 (+-0.0009917) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.49966 → 0.26127 (+-0.23839) | 0.62126 → 0.54227 (+-0.078988) | 0.65027 → 0.61665 (+-0.03362) | 0.65751 → 0.64572 (+-0.011794) | 0.65942 → 0.65373 (+-0.0056958) | 0.65983 → 0.65697 (+-0.0028595) | 0.65994 → 0.65828 (+-0.0016611) | 0.65998 → 0.65896 (+-0.0010189) | 0.65998 → 0.65896 (+-0.0010189) | 0.65998 → 0.65896 (+-0.0010189) | 0.65998 → 0.65902 (+-0.0009569) | 0.65998 → 0.65902 (+-0.0009569) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.45333 → 0.20644 (+-0.24689) | 0.60513 → 0.50378 (+-0.10136) | 0.64481 → 0.60168 (+-0.043124) | 0.65572 → 0.63995 (+-0.015764) | 0.65886 → 0.65136 (+-0.0074999) | 0.65964 → 0.6558 (+-0.0038429) | 0.65991 → 0.65775 (+-0.0021585) | 0.65997 → 0.65878 (+-0.0011908) | 0.65997 → 0.65883 (+-0.0011404) | 0.65997 → 0.65883 (+-0.0011404) | 0.65997 → 0.65896 (+-0.0010053) | 0.65997 → 0.65896 (+-0.0010053) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.36375 → 0.12101 (+-0.24273) | 0.56785 → 0.42333 (+-0.14452) | 0.63342 → 0.56311 (+-0.070304) | 0.6519 → 0.62188 (+-0.030023) | 0.65751 → 0.64355 (+-0.013962) | 0.6592 → 0.65233 (+-0.0068699) | 0.65976 → 0.65659 (+-0.0031736) | 0.6599 → 0.6581 (+-0.0018092) | 0.6599 → 0.65842 (+-0.0014821) | 0.6599 → 0.65871 (+-0.0011953) | 0.6599 → 0.65871 (+-0.0011953) | 0.6599 → 0.65871 (+-0.0011953) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0015198 → 0.0001006 (+-0.0014192) | 0.0015198 → 0.0001006 (+-0.0014192) | 0.22366 → 0.0001006 (+-0.22356) | 0.39886 → 0.17049 (+-0.22837) | 0.48636 → 0.33773 (+-0.14863) | 0.51879 → 0.43927 (+-0.079516) | 0.53208 → 0.49654 (+-0.035546) | 0.53678 → 0.51938 (+-0.017403) | 0.53881 → 0.53087 (+-0.0079416) | 0.53903 → 0.5355 (+-0.0035285) | 0.53903 → 0.53759 (+-0.0014378) | 0.53903 → 0.53833 (+-0.0007042) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00067102 → 0.00021977 (+-0.00045125) | 0.00067415 → 0.00021977 (+-0.00045438) | 0.21569 → 0.00021977 (+-0.21547) | 0.38971 → 0.16387 (+-0.22585) | 0.4803 → 0.32949 (+-0.15081) | 0.51412 → 0.43235 (+-0.081769) | 0.5297 → 0.49186 (+-0.037839) | 0.53556 → 0.51657 (+-0.018991) | 0.53825 → 0.5293 (+-0.0089471) | 0.53901 → 0.53446 (+-0.0045472) | 0.53901 → 0.53708 (+-0.0019255) | 0.53901 → 0.53802 (+-0.0009867) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.0075806 → 0.0032558 (+-0.0043248) | 0.0080911 → 0.0032558 (+-0.0048353) | 0.19629 → 0.0032558 (+-0.19304) | 0.36346 → 0.15279 (+-0.21066) | 0.46075 → 0.30894 (+-0.15181) | 0.50546 → 0.41226 (+-0.093207) | 0.52644 → 0.47705 (+-0.049393) | 0.53391 → 0.50712 (+-0.026797) | 0.53745 → 0.52391 (+-0.013549) | 0.53889 → 0.53153 (+-0.0073576) | 0.53896 → 0.53545 (+-0.0035037) | 0.53896 → 0.53713 (+-0.0018296) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.016563 → 0.0011436 (+-0.015419) | 0.34514 → 0.066236 (+-0.27891) | 0.51645 → 0.32912 (+-0.18733) | 0.57217 → 0.49 (+-0.082174) | 0.59054 → 0.5568 (+-0.033739) | 0.59665 → 0.58213 (+-0.01452) | 0.59894 → 0.59209 (+-0.0068443) | 0.59962 → 0.59609 (+-0.0035261) | 0.59962 → 0.59784 (+-0.0017824) | 0.59962 → 0.59869 (+-0.0009246) | 0.59962 → 0.59869 (+-0.0009246) | 0.59962 → 0.59869 (+-0.0009246) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012707 → 0.001008 (+-0.011699) | 0.29967 → 0.024427 (+-0.27524) | 0.49003 → 0.28586 (+-0.20417) | 0.56118 → 0.46122 (+-0.099961) | 0.58571 → 0.54293 (+-0.042783) | 0.5945 → 0.57553 (+-0.018976) | 0.59809 → 0.58902 (+-0.0090781) | 0.59927 → 0.59444 (+-0.0048221) | 0.59927 → 0.59698 (+-0.0022851) | 0.59927 → 0.59849 (+-0.0007715) | 0.59927 → 0.59857 (+-0.0006956) | 0.59927 → 0.59857 (+-0.0006956) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 3.4112e-5 → 0.0041871 (+0.004153) | 0.22953 → 0.0046376 (+-0.22489) | 0.43625 → 0.22231 (+-0.21395) | 0.53871 → 0.40695 (+-0.13176) | 0.57788 → 0.5103 (+-0.067586) | 0.59082 → 0.55774 (+-0.03308) | 0.59653 → 0.58094 (+-0.015585) | 0.59856 → 0.59029 (+-0.0082683) | 0.599 → 0.59537 (+-0.0036277) | 0.599 → 0.59749 (+-0.0015117) | 0.599 → 0.59815 (+-0.0008571) | 0.599 → 0.59815 (+-0.0008571) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.3037 → 0.01623 (+-0.28747) | 0.56939 → 0.37851 (+-0.19087) | 0.63186 → 0.55865 (+-0.073217) | 0.65163 → 0.62563 (+-0.026005) | 0.65752 → 0.64546 (+-0.012062) | 0.65922 → 0.65335 (+-0.0058624) | 0.65978 → 0.6568 (+-0.0029767) | 0.65991 → 0.65837 (+-0.0015396) | 0.65991 → 0.6587 (+-0.0012072) | 0.65991 → 0.6587 (+-0.0012072) | 0.65991 → 0.6588 (+-0.0011084) | 0.65991 → 0.6588 (+-0.0011084) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.22983 → 0.0093456 (+-0.22049) | 0.52955 → 0.30173 (+-0.22782) | 0.61751 → 0.51916 (+-0.098356) | 0.64595 → 0.60945 (+-0.036497) | 0.65541 → 0.6386 (+-0.016812) | 0.65842 → 0.65028 (+-0.0081469) | 0.6595 → 0.65528 (+-0.0042271) | 0.65982 → 0.65757 (+-0.0022448) | 0.65982 → 0.6585 (+-0.0013148) | 0.65982 → 0.65854 (+-0.0012706) | 0.65982 → 0.65873 (+-0.0010822) | 0.65982 → 0.65873 (+-0.0010822) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.13508 → 0.0056969 (+-0.12938) | 0.44251 → 0.19795 (+-0.24457) | 0.58743 → 0.4407 (+-0.14673) | 0.63564 → 0.56805 (+-0.067591) | 0.65124 → 0.62106 (+-0.030175) | 0.65664 → 0.64229 (+-0.014348) | 0.65884 → 0.65204 (+-0.0068068) | 0.65955 → 0.65588 (+-0.0036757) | 0.65955 → 0.65769 (+-0.0018592) | 0.65955 → 0.65834 (+-0.0012134) | 0.65955 → 0.65849 (+-0.001058) | 0.65955 → 0.65849 (+-0.001058) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.19532 → 0.00022028 (+-0.1951) | 0.43885 → 0.27492 (+-0.16393) | 0.51079 → 0.43049 (+-0.080298) | 0.53233 → 0.4991 (+-0.033227) | 0.53802 → 0.5231 (+-0.014921) | 0.53943 → 0.53287 (+-0.006562) | 0.53986 → 0.5369 (+-0.0029635) | 0.53996 → 0.53836 (+-0.0015936) | 0.53996 → 0.53868 (+-0.0012822) | 0.53996 → 0.53868 (+-0.0012822) | 0.53996 → 0.53905 (+-0.0009111) | 0.53996 → 0.53905 (+-0.0009111) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.19675 → 0.00054399 (+-0.19621) | 0.42859 → 0.26758 (+-0.16101) | 0.50525 → 0.42266 (+-0.082593) | 0.52992 → 0.49364 (+-0.036276) | 0.53715 → 0.52026 (+-0.016893) | 0.53912 → 0.53118 (+-0.0079378) | 0.53976 → 0.53611 (+-0.0036536) | 0.53992 → 0.53792 (+-0.0019988) | 0.53992 → 0.53876 (+-0.0011663) | 0.53992 → 0.53876 (+-0.0011663) | 0.53992 → 0.53898 (+-0.0009443) | 0.53992 → 0.53898 (+-0.0009443) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.17586 → 0.0038331 (+-0.17202) | 0.39199 → 0.23451 (+-0.15747) | 0.4856 → 0.39244 (+-0.093154) | 0.52083 → 0.47389 (+-0.046942) | 0.53345 → 0.50973 (+-0.02372) | 0.53759 → 0.52542 (+-0.01217) | 0.53919 → 0.5331 (+-0.0060881) | 0.53967 → 0.53628 (+-0.003392) | 0.53967 → 0.53841 (+-0.0012641) | 0.53967 → 0.53853 (+-0.0011413) | 0.53967 → 0.53884 (+-0.000834) | 0.53967 → 0.53884 (+-0.000834) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.4552 → 0.25608 (+-0.19912) | 0.56972 → 0.49258 (+-0.077147) | 0.59341 → 0.55871 (+-0.034699) | 0.59852 → 0.58645 (+-0.012073) | 0.59972 → 0.59418 (+-0.0055423) | 0.59993 → 0.59752 (+-0.002405) | 0.59997 → 0.59868 (+-0.0012866) | 0.59999 → 0.5989 (+-0.0010864) | 0.59999 → 0.5989 (+-0.0010864) | 0.59999 → 0.59901 (+-0.0009771) | 0.59999 → 0.59901 (+-0.0009771) | 0.59999 → 0.59901 (+-0.0009771) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.42845 → 0.22768 (+-0.20078) | 0.55742 → 0.4691 (+-0.088316) | 0.58963 → 0.54834 (+-0.041296) | 0.59739 → 0.58164 (+-0.015748) | 0.59942 → 0.59194 (+-0.0074715) | 0.59986 → 0.59652 (+-0.0033415) | 0.59996 → 0.5984 (+-0.0015688) | 0.59998 → 0.59893 (+-0.0010526) | 0.59998 → 0.59893 (+-0.0010526) | 0.59998 → 0.59902 (+-0.0009638) | 0.59998 → 0.59902 (+-0.0009638) | 0.59998 → 0.59902 (+-0.0009638) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.36564 → 0.16928 (+-0.19636) | 0.52333 → 0.41369 (+-0.10963) | 0.57668 → 0.51992 (+-0.056757) | 0.59277 → 0.56734 (+-0.025436) | 0.59786 → 0.58538 (+-0.012471) | 0.59929 → 0.59305 (+-0.0062347) | 0.59977 → 0.59688 (+-0.0028874) | 0.59989 → 0.5982 (+-0.0016906) | 0.59989 → 0.5985 (+-0.0013935) | 0.59989 → 0.59868 (+-0.0012118) | 0.59989 → 0.59868 (+-0.0012118) | 0.59989 → 0.59868 (+-0.0012118) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.60013 → 0.46251 (+-0.13762) | 0.64939 → 0.60855 (+-0.040843) | 0.65819 → 0.63992 (+-0.018267) | 0.65966 → 0.65341 (+-0.0062487) | 0.65987 → 0.65727 (+-0.0025987) | 0.65996 → 0.65849 (+-0.0014666) | 0.65997 → 0.6588 (+-0.0011766) | 0.65999 → 0.6588 (+-0.0011879) | 0.65999 → 0.6588 (+-0.0011879) | 0.65999 → 0.6588 (+-0.0011879) | 0.65999 → 0.6588 (+-0.0011879) | 0.65999 → 0.6588 (+-0.0011879) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.57325 → 0.41992 (+-0.15333) | 0.64148 → 0.58822 (+-0.053265) | 0.65639 → 0.63236 (+-0.024036) | 0.65922 → 0.65007 (+-0.0091444) | 0.65982 → 0.65592 (+-0.0038992) | 0.65994 → 0.6581 (+-0.0018395) | 0.65997 → 0.65879 (+-0.0011776) | 0.65999 → 0.65879 (+-0.0011913) | 0.65999 → 0.65881 (+-0.0011764) | 0.65999 → 0.65885 (+-0.0011334) | 0.65999 → 0.65885 (+-0.0011334) | 0.65999 → 0.65885 (+-0.0011334) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.51096 → 0.34022 (+-0.17074) | 0.61797 → 0.5398 (+-0.078173) | 0.64902 → 0.61169 (+-0.037332) | 0.65692 → 0.64076 (+-0.016155) | 0.65917 → 0.65159 (+-0.007586) | 0.65973 → 0.65615 (+-0.0035807) | 0.65989 → 0.65829 (+-0.0016035) | 0.65994 → 0.65852 (+-0.0014179) | 0.65994 → 0.65852 (+-0.0014179) | 0.65994 → 0.65852 (+-0.0014179) | 0.65994 → 0.65852 (+-0.0014179) | 0.65994 → 0.65852 (+-0.0014179) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0019122 → 0.0044162 (+0.002504) | 0.23838 → 0.015399 (+-0.22298) | 0.41372 → 0.23131 (+-0.18241) | 0.49757 → 0.39148 (+-0.10609) | 0.52664 → 0.47486 (+-0.051771) | 0.53552 → 0.51148 (+-0.02404) | 0.53871 → 0.52777 (+-0.010931) | 0.53956 → 0.53423 (+-0.0053303) | 0.53956 → 0.53739 (+-0.0021774) | 0.53956 → 0.53801 (+-0.0015565) | 0.53956 → 0.53846 (+-0.0011038) | 0.53956 → 0.53846 (+-0.0011038) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00087156 → 0.0015735 (+0.00070197) | 0.23463 → 0.016969 (+-0.21766) | 0.40891 → 0.23023 (+-0.17867) | 0.49347 → 0.38769 (+-0.10577) | 0.52446 → 0.47121 (+-0.053247) | 0.53452 → 0.50889 (+-0.025626) | 0.53831 → 0.52625 (+-0.012063) | 0.5394 → 0.53321 (+-0.0061916) | 0.5394 → 0.5369 (+-0.0025015) | 0.5394 → 0.53808 (+-0.0013212) | 0.5394 → 0.53849 (+-0.0009062) | 0.5394 → 0.53849 (+-0.0009062) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.007268 → 0.0021291 (+-0.0051389) | 0.20632 → 0.0089792 (+-0.19734) | 0.38078 → 0.20867 (+-0.17211) | 0.47396 → 0.3619 (+-0.11207) | 0.51439 → 0.45145 (+-0.062935) | 0.52966 → 0.49608 (+-0.033577) | 0.53624 → 0.51927 (+-0.016972) | 0.53848 → 0.52905 (+-0.0094255) | 0.53902 → 0.53469 (+-0.0043342) | 0.53902 → 0.53769 (+-0.0013346) | 0.53902 → 0.53819 (+-0.0008335) | 0.53902 → 0.53819 (+-0.0008335) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.25167 → 0.011617 (+-0.24005) | 0.49622 → 0.32399 (+-0.17223) | 0.57337 → 0.48875 (+-0.084616) | 0.59331 → 0.56106 (+-0.03225) | 0.59847 → 0.58411 (+-0.014355) | 0.59958 → 0.59355 (+-0.0060292) | 0.5999 → 0.59718 (+-0.0027291) | 0.59997 → 0.59838 (+-0.0015862) | 0.59997 → 0.59849 (+-0.0014797) | 0.59997 → 0.59849 (+-0.0014797) | 0.59997 → 0.59849 (+-0.0014794) | 0.59997 → 0.59849 (+-0.0014794) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.21936 → 0.008697 (+-0.21066) | 0.47148 → 0.28939 (+-0.18209) | 0.56322 → 0.46778 (+-0.095437) | 0.58982 → 0.55038 (+-0.039443) | 0.59736 → 0.57943 (+-0.017927) | 0.59922 → 0.59106 (+-0.0081649) | 0.5998 → 0.59614 (+-0.0036636) | 0.59994 → 0.59784 (+-0.0020979) | 0.59994 → 0.5985 (+-0.0014395) | 0.59994 → 0.5985 (+-0.0014336) | 0.59994 → 0.5985 (+-0.0014336) | 0.59994 → 0.5985 (+-0.0014336) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.16112 → 0.0037797 (+-0.15734) | 0.41326 → 0.22559 (+-0.18767) | 0.53405 → 0.41786 (+-0.11619) | 0.57771 → 0.52063 (+-0.057082) | 0.59277 → 0.56489 (+-0.027871) | 0.59748 → 0.58352 (+-0.013966) | 0.5992 → 0.59246 (+-0.0067415) | 0.5997 → 0.59595 (+-0.0037513) | 0.5997 → 0.59816 (+-0.0015466) | 0.5997 → 0.59832 (+-0.0013862) | 0.5997 → 0.59832 (+-0.0013862) | 0.5997 → 0.59832 (+-0.0013862) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.49657 → 0.25942 (+-0.23715) | 0.62735 → 0.54033 (+-0.087018) | 0.65349 → 0.61527 (+-0.038225) | 0.65856 → 0.64591 (+-0.01265) | 0.6597 → 0.65409 (+-0.0056161) | 0.6599 → 0.65736 (+-0.0025392) | 0.65997 → 0.65834 (+-0.001627) | 0.65998 → 0.65834 (+-0.0016397) | 0.65998 → 0.65834 (+-0.0016397) | 0.65998 → 0.65834 (+-0.0016397) | 0.65998 → 0.65834 (+-0.0016397) | 0.65998 → 0.65834 (+-0.0016397) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.44285 → 0.20449 (+-0.23835) | 0.60817 → 0.50027 (+-0.1079) | 0.64851 → 0.59944 (+-0.049066) | 0.65729 → 0.63927 (+-0.018022) | 0.65935 → 0.65123 (+-0.0081179) | 0.65983 → 0.65619 (+-0.0036346) | 0.65996 → 0.65825 (+-0.0017042) | 0.65997 → 0.65835 (+-0.001619) | 0.65997 → 0.65835 (+-0.001619) | 0.65997 → 0.65835 (+-0.001619) | 0.65997 → 0.65835 (+-0.001619) | 0.65997 → 0.65835 (+-0.001619) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.35219 → 0.12202 (+-0.23017) | 0.56004 → 0.41705 (+-0.14299) | 0.63106 → 0.55907 (+-0.07199) | 0.65155 → 0.61996 (+-0.031588) | 0.6576 → 0.64282 (+-0.014781) | 0.65926 → 0.65202 (+-0.0072338) | 0.65979 → 0.65645 (+-0.0033412) | 0.65991 → 0.65788 (+-0.0020328) | 0.65991 → 0.6582 (+-0.0017166) | 0.65991 → 0.65823 (+-0.0016826) | 0.65991 → 0.65823 (+-0.0016826) | 0.65991 → 0.65823 (+-0.0016826) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0028581 → 0.0061923 (+0.0033343) | 0.25232 → 0.0061923 (+-0.24613) | 0.41968 → 0.24255 (+-0.17712) | 0.49556 → 0.4059 (+-0.089658) | 0.52405 → 0.48221 (+-0.041847) | 0.53406 → 0.51337 (+-0.020688) | 0.53801 → 0.52838 (+-0.0096296) | 0.53926 → 0.5343 (+-0.0049588) | 0.53926 → 0.53697 (+-0.0022844) | 0.53926 → 0.53847 (+-0.0007832) | 0.53926 → 0.53889 (+-0.000364) | 0.53926 → 0.53889 (+-0.000364) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00027371 → 0.005597 (+0.0053233) | 0.24472 → 0.005597 (+-0.23913) | 0.40935 → 0.23632 (+-0.17303) | 0.48818 → 0.3986 (+-0.089578) | 0.52012 → 0.4752 (+-0.044922) | 0.53208 → 0.50883 (+-0.023244) | 0.53716 → 0.52583 (+-0.011328) | 0.53887 → 0.53294 (+-0.005931) | 0.53906 → 0.5362 (+-0.0028579) | 0.53906 → 0.53805 (+-0.0010145) | 0.53906 → 0.53874 (+-0.0003199) | 0.53906 → 0.53874 (+-0.0003199) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.0055488 → 0.004073 (+-0.0014758) | 0.22154 → 0.0078122 (+-0.21373) | 0.39421 → 0.21353 (+-0.18068) | 0.47829 → 0.37324 (+-0.10505) | 0.51479 → 0.46081 (+-0.053983) | 0.5293 → 0.50147 (+-0.027831) | 0.53589 → 0.52216 (+-0.013728) | 0.53825 → 0.53079 (+-0.007465) | 0.53901 → 0.53522 (+-0.0037891) | 0.53901 → 0.53724 (+-0.0017675) | 0.53901 → 0.53837 (+-0.000634) | 0.53901 → 0.53837 (+-0.000634) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.26194 → 0.00073222 (+-0.2612) | 0.4904 → 0.32233 (+-0.16807) | 0.56493 → 0.49456 (+-0.070367) | 0.58931 → 0.55939 (+-0.029923) | 0.5968 → 0.58302 (+-0.013779) | 0.59895 → 0.59245 (+-0.0065045) | 0.59971 → 0.59642 (+-0.0032897) | 0.59989 → 0.5981 (+-0.0017903) | 0.59989 → 0.59873 (+-0.00116) | 0.59989 → 0.59897 (+-0.0009138) | 0.59989 → 0.59897 (+-0.0009138) | 0.59989 → 0.59897 (+-0.0009138) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.22652 → 0.00087863 (+-0.22564) | 0.4653 → 0.28402 (+-0.18128) | 0.55307 → 0.47333 (+-0.079734) | 0.58419 → 0.54788 (+-0.036313) | 0.59483 → 0.57728 (+-0.017548) | 0.59817 → 0.58972 (+-0.0084575) | 0.59943 → 0.5951 (+-0.0043328) | 0.59978 → 0.5974 (+-0.0023862) | 0.59978 → 0.59841 (+-0.0013665) | 0.59978 → 0.59869 (+-0.001089) | 0.59978 → 0.59891 (+-0.0008733) | 0.59978 → 0.59891 (+-0.0008733) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.16618 → 0.00055855 (+-0.16562) | 0.42841 → 0.22119 (+-0.20722) | 0.53466 → 0.42599 (+-0.10867) | 0.57587 → 0.52495 (+-0.050921) | 0.59131 → 0.56738 (+-0.023938) | 0.59668 → 0.58475 (+-0.01193) | 0.59885 → 0.59292 (+-0.0059265) | 0.59955 → 0.59624 (+-0.0033027) | 0.59955 → 0.59778 (+-0.0017682) | 0.59955 → 0.5985 (+-0.0010456) | 0.59955 → 0.59872 (+-0.0008268) | 0.59955 → 0.59872 (+-0.0008268) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.48957 → 0.26401 (+-0.22556) | 0.61397 → 0.53744 (+-0.076536) | 0.64777 → 0.6116 (+-0.036174) | 0.65654 → 0.64304 (+-0.013501) | 0.65911 → 0.65248 (+-0.0066227) | 0.65973 → 0.65637 (+-0.0033618) | 0.65991 → 0.65795 (+-0.0019607) | 0.65997 → 0.65882 (+-0.0011488) | 0.65997 → 0.65882 (+-0.0011488) | 0.65997 → 0.65899 (+-0.0009782) | 0.65997 → 0.65899 (+-0.0009782) | 0.65997 → 0.65899 (+-0.0009782) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.44472 → 0.20274 (+-0.24198) | 0.59374 → 0.50123 (+-0.092504) | 0.64052 → 0.59518 (+-0.045343) | 0.65397 → 0.63561 (+-0.018362) | 0.65828 → 0.64951 (+-0.0087706) | 0.65943 → 0.65485 (+-0.0045724) | 0.65984 → 0.65725 (+-0.0025951) | 0.65995 → 0.65845 (+-0.0014948) | 0.65995 → 0.65851 (+-0.0014354) | 0.65995 → 0.65886 (+-0.0010877) | 0.65995 → 0.65891 (+-0.0010347) | 0.65995 → 0.65891 (+-0.0010347) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.36369 → 0.11051 (+-0.25318) | 0.5612 → 0.41993 (+-0.14128) | 0.62729 → 0.56206 (+-0.065234) | 0.64892 → 0.6213 (+-0.027621) | 0.65641 → 0.64325 (+-0.013161) | 0.65874 → 0.65217 (+-0.0065677) | 0.65961 → 0.65598 (+-0.0036271) | 0.65984 → 0.65773 (+-0.0021113) | 0.65984 → 0.6585 (+-0.0013399) | 0.65984 → 0.65872 (+-0.0011146) | 0.65984 → 0.65874 (+-0.0010998) | 0.65984 → 0.65874 (+-0.0010998) |

### channel-eye link leg: T-18, columns 37–41 of 41

| Corner | `eye_mx_17` (V) | `eye_mx_18` (V) | `eye_h_best_v` (V) | `t18_eye_windows_open` (count) | `t18_eye_height_ok_v` (V) |
|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53953 → 0.53874 (+-0.0007907) | 0.53953 → 0.53874 (+-0.0007907) | 0.53953 → 0.53874 (+-0.0007907) | 11 → 11 (+0) | 0.53953 → 0.53874 (+-0.0007907) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.5393 → 0.53872 (+-0.0005845) | 0.5393 → 0.53872 (+-0.0005845) | 0.5393 → 0.53872 (+-0.0005845) | 11 → 11 (+0) | 0.5393 → 0.53872 (+-0.0005845) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53903 → 0.53859 (+-0.0004385) | 0.53903 → 0.53859 (+-0.0004385) | 0.53903 → 0.53859 (+-0.0004385) | 11 → 11 (+0) | 0.53903 → 0.53859 (+-0.0004385) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59993 → 0.59899 (+-0.0009402) | 0.59993 → 0.59899 (+-0.0009402) | 0.59993 → 0.59899 (+-0.0009402) | 12 → 11 (+-1) | 0.59993 → 0.59899 (+-0.0009402) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59988 → 0.59891 (+-0.0009661) | 0.59988 → 0.59891 (+-0.0009661) | 0.59988 → 0.59891 (+-0.0009661) | 12 → 11 (+-1) | 0.59988 → 0.59891 (+-0.0009661) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59973 → 0.59874 (+-0.0009917) | 0.59973 → 0.59874 (+-0.0009917) | 0.59973 → 0.59874 (+-0.0009917) | 12 → 11 (+-1) | 0.59973 → 0.59874 (+-0.0009917) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65998 → 0.65902 (+-0.0009569) | 0.65998 → 0.65902 (+-0.0009569) | 0.65998 → 0.65902 (+-0.0009569) | 12 → 12 (+0) | 0.65998 → 0.65902 (+-0.0009569) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65997 → 0.65896 (+-0.0010053) | 0.65997 → 0.65896 (+-0.0010053) | 0.65997 → 0.65896 (+-0.0010053) | 11 → 12 (+1) | 0.65997 → 0.65896 (+-0.0010053) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.6599 → 0.65871 (+-0.0011953) | 0.6599 → 0.65871 (+-0.0011953) | 0.6599 → 0.65871 (+-0.0011953) | 11 → 12 (+1) | 0.6599 → 0.65871 (+-0.0011953) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53903 → 0.53833 (+-0.0007042) | 0.53903 → 0.53833 (+-0.0007042) | 0.53903 → 0.53833 (+-0.0007042) | 11 → 11 (+0) | 0.53903 → 0.53833 (+-0.0007042) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53901 → 0.53802 (+-0.0009867) | 0.53901 → 0.53802 (+-0.0009867) | 0.53901 → 0.53802 (+-0.0009867) | 11 → 11 (+0) | 0.53901 → 0.53802 (+-0.0009867) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53896 → 0.53713 (+-0.0018296) | 0.53896 → 0.53713 (+-0.0018296) | 0.53896 → 0.53713 (+-0.0018296) | 11 → 11 (+0) | 0.53896 → 0.53713 (+-0.0018296) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59962 → 0.59869 (+-0.0009246) | 0.59962 → 0.59869 (+-0.0009246) | 0.59962 → 0.59869 (+-0.0009246) | 11 → 11 (+0) | 0.59962 → 0.59869 (+-0.0009246) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59927 → 0.59857 (+-0.0006956) | 0.59927 → 0.59857 (+-0.0006956) | 0.59927 → 0.59857 (+-0.0006956) | 11 → 11 (+0) | 0.59927 → 0.59857 (+-0.0006956) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.599 → 0.59815 (+-0.0008571) | 0.599 → 0.59815 (+-0.0008571) | 0.599 → 0.59815 (+-0.0008571) | 11 → 11 (+0) | 0.599 → 0.59815 (+-0.0008571) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65991 → 0.6588 (+-0.0011084) | 0.65991 → 0.6588 (+-0.0011084) | 0.65991 → 0.6588 (+-0.0011084) | 12 → 11 (+-1) | 0.65991 → 0.6588 (+-0.0011084) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65982 → 0.65873 (+-0.0010822) | 0.65982 → 0.65873 (+-0.0010822) | 0.65982 → 0.65873 (+-0.0010822) | 12 → 11 (+-1) | 0.65982 → 0.65873 (+-0.0010822) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65955 → 0.65849 (+-0.001058) | 0.65955 → 0.65849 (+-0.001058) | 0.65955 → 0.65849 (+-0.001058) | 12 → 11 (+-1) | 0.65955 → 0.65849 (+-0.001058) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53996 → 0.53905 (+-0.0009111) | 0.53996 → 0.53905 (+-0.0009111) | 0.53996 → 0.53905 (+-0.0009111) | 12 → 11 (+-1) | 0.53996 → 0.53905 (+-0.0009111) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53992 → 0.53898 (+-0.0009443) | 0.53992 → 0.53898 (+-0.0009443) | 0.53992 → 0.53898 (+-0.0009443) | 12 → 11 (+-1) | 0.53992 → 0.53898 (+-0.0009443) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53967 → 0.53884 (+-0.000834) | 0.53967 → 0.53884 (+-0.000834) | 0.53967 → 0.53884 (+-0.000834) | 12 → 11 (+-1) | 0.53967 → 0.53884 (+-0.000834) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59999 → 0.59901 (+-0.0009771) | 0.59999 → 0.59901 (+-0.0009771) | 0.59999 → 0.59901 (+-0.0009771) | 11 → 12 (+1) | 0.59999 → 0.59901 (+-0.0009771) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59998 → 0.59902 (+-0.0009638) | 0.59998 → 0.59902 (+-0.0009638) | 0.59998 → 0.59902 (+-0.0009638) | 11 → 12 (+1) | 0.59998 → 0.59902 (+-0.0009638) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59989 → 0.59868 (+-0.0012118) | 0.59989 → 0.59868 (+-0.0012118) | 0.59989 → 0.59868 (+-0.0012118) | 11 → 12 (+1) | 0.59989 → 0.59868 (+-0.0012118) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65999 → 0.6588 (+-0.0011879) | 0.65999 → 0.6588 (+-0.0011879) | 0.65999 → 0.6588 (+-0.0011879) | 12 → 12 (+0) | 0.65999 → 0.6588 (+-0.0011879) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65999 → 0.65885 (+-0.0011334) | 0.65999 → 0.65885 (+-0.0011334) | 0.65999 → 0.65885 (+-0.0011334) | 12 → 11 (+-1) | 0.65999 → 0.65885 (+-0.0011334) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65994 → 0.65852 (+-0.0014179) | 0.65994 → 0.65852 (+-0.0014179) | 0.65994 → 0.65852 (+-0.0014179) | 12 → 11 (+-1) | 0.65994 → 0.65852 (+-0.0014179) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53956 → 0.53846 (+-0.0011038) | 0.53956 → 0.53846 (+-0.0011038) | 0.53956 → 0.53846 (+-0.0011038) | 11 → 11 (+0) | 0.53956 → 0.53846 (+-0.0011038) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.5394 → 0.53849 (+-0.0009062) | 0.5394 → 0.53849 (+-0.0009062) | 0.5394 → 0.53849 (+-0.0009062) | 11 → 11 (+0) | 0.5394 → 0.53849 (+-0.0009062) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53902 → 0.53819 (+-0.0008335) | 0.53902 → 0.53819 (+-0.0008335) | 0.53902 → 0.53819 (+-0.0008335) | 11 → 11 (+0) | 0.53902 → 0.53819 (+-0.0008335) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59997 → 0.59849 (+-0.0014794) | 0.59997 → 0.59849 (+-0.0014794) | 0.59997 → 0.59849 (+-0.0014794) | 12 → 11 (+-1) | 0.59997 → 0.59849 (+-0.0014794) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59994 → 0.5985 (+-0.0014336) | 0.59994 → 0.5985 (+-0.0014336) | 0.59994 → 0.5985 (+-0.0014336) | 12 → 11 (+-1) | 0.59994 → 0.5985 (+-0.0014336) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.5997 → 0.59832 (+-0.0013862) | 0.5997 → 0.59832 (+-0.0013862) | 0.5997 → 0.59832 (+-0.0013862) | 12 → 11 (+-1) | 0.5997 → 0.59832 (+-0.0013862) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65998 → 0.65834 (+-0.0016397) | 0.65998 → 0.65834 (+-0.0016397) | 0.65998 → 0.65834 (+-0.0016397) | 12 → 12 (+0) | 0.65998 → 0.65834 (+-0.0016397) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65997 → 0.65835 (+-0.001619) | 0.65997 → 0.65835 (+-0.001619) | 0.65997 → 0.65835 (+-0.001619) | 11 → 12 (+1) | 0.65997 → 0.65835 (+-0.001619) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65991 → 0.65823 (+-0.0016826) | 0.65991 → 0.65823 (+-0.0016826) | 0.65991 → 0.65823 (+-0.0016826) | 11 → 12 (+1) | 0.65991 → 0.65823 (+-0.0016826) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53926 → 0.53889 (+-0.000364) | 0.53926 → 0.53889 (+-0.000364) | 0.53926 → 0.53889 (+-0.000364) | 11 → 11 (+0) | 0.53926 → 0.53889 (+-0.000364) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53906 → 0.53874 (+-0.0003199) | 0.53906 → 0.53874 (+-0.0003199) | 0.53906 → 0.53874 (+-0.0003199) | 11 → 11 (+0) | 0.53906 → 0.53874 (+-0.0003199) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53901 → 0.53837 (+-0.000634) | 0.53901 → 0.53837 (+-0.000634) | 0.53901 → 0.53837 (+-0.000634) | 11 → 11 (+0) | 0.53901 → 0.53837 (+-0.000634) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59989 → 0.59897 (+-0.0009138) | 0.59989 → 0.59897 (+-0.0009138) | 0.59989 → 0.59897 (+-0.0009138) | 12 → 11 (+-1) | 0.59989 → 0.59897 (+-0.0009138) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59978 → 0.59891 (+-0.0008733) | 0.59978 → 0.59891 (+-0.0008733) | 0.59978 → 0.59891 (+-0.0008733) | 12 → 11 (+-1) | 0.59978 → 0.59891 (+-0.0008733) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59955 → 0.59872 (+-0.0008268) | 0.59955 → 0.59872 (+-0.0008268) | 0.59955 → 0.59872 (+-0.0008268) | 12 → 11 (+-1) | 0.59955 → 0.59872 (+-0.0008268) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65997 → 0.65899 (+-0.0009782) | 0.65997 → 0.65899 (+-0.0009782) | 0.65997 → 0.65899 (+-0.0009782) | 12 → 12 (+0) | 0.65997 → 0.65899 (+-0.0009782) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65995 → 0.65891 (+-0.0010347) | 0.65995 → 0.65891 (+-0.0010347) | 0.65995 → 0.65891 (+-0.0010347) | 11 → 12 (+1) | 0.65995 → 0.65891 (+-0.0010347) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65984 → 0.65874 (+-0.0010998) | 0.65984 → 0.65874 (+-0.0010998) | 0.65984 → 0.65874 (+-0.0010998) | 11 → 12 (+1) | 0.65984 → 0.65874 (+-0.0010998) |

### channel-eye link leg: T-26

| Corner | `t26_energy_per_bit_simulated_j` (J) | `e_lane_a_tx_j` (J) | `e_lane_a_rx_j` (J) | `e_clock_lane_j` (J) |
|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.0781e-13 → 4.672e-13 (+5.9391e-14) | 3.7362e-11 → 4.3364e-11 (+6.0015e-12) | 6.8411e-12 → 7.1217e-12 (+2.8063e-13) | 1.5177e-10 → 1.7698e-10 (+2.5207e-11) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.1217e-13 → 4.7041e-13 (+5.8246e-14) | 3.7711e-11 → 4.3591e-11 (+5.8799e-12) | 6.977e-12 → 7.2587e-12 (+2.8168e-13) | 1.5315e-10 → 1.7787e-10 (+2.4715e-11) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.2004e-13 → 4.7739e-13 (+5.735e-14) | 3.8447e-11 → 4.4232e-11 (+5.7851e-12) | 7.0912e-12 → 7.3731e-12 (+2.8188e-13) | 1.5614e-10 → 1.8047e-10 (+2.4331e-11) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.2168e-13 → 5.934e-13 (+7.1711e-14) | 4.663e-11 → 5.3864e-11 (+7.2336e-12) | 1.0153e-11 → 1.0507e-11 (+3.53e-13) | 1.8941e-10 → 2.1982e-10 (+3.0415e-11) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.2537e-13 → 5.9594e-13 (+7.0569e-14) | 4.7146e-11 → 5.4261e-11 (+7.1151e-12) | 1.0003e-11 → 1.0353e-11 (+3.501e-13) | 1.9147e-10 → 2.2142e-10 (+2.9941e-11) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.3283e-13 → 6.0285e-13 (+7.0029e-14) | 4.8136e-11 → 5.5192e-11 (+7.0557e-12) | 9.7555e-12 → 1.0108e-11 (+3.5262e-13) | 1.9554e-10 → 2.2525e-10 (+2.9708e-11) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 6.5685e-13 → 7.4138e-13 (+8.453e-14) | 5.7274e-11 → 6.5796e-11 (+8.5214e-12) | 1.4515e-11 → 1.4935e-11 (+4.201e-13) | 2.3261e-10 → 2.6849e-10 (+3.5878e-11) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 6.5824e-13 → 7.4192e-13 (+8.3682e-14) | 5.7956e-11 → 6.6388e-11 (+8.4319e-12) | 1.3871e-11 → 1.4291e-11 (+4.196e-13) | 2.3539e-10 → 2.7091e-10 (+3.5524e-11) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 6.6359e-13 → 7.4739e-13 (+8.3803e-14) | 5.9199e-11 → 6.7634e-11 (+8.4353e-12) | 1.3049e-11 → 1.3479e-11 (+4.304e-13) | 2.4056e-10 → 2.761e-10 (+3.5544e-11) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 3.8964e-13 → 4.4838e-13 (+5.8743e-14) | 3.6866e-11 → 4.2977e-11 (+6.1109e-12) | 5.1307e-12 → 5.1976e-12 (+6.693e-14) | 1.4974e-10 → 1.7539e-10 (+2.565e-11) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 3.9411e-13 → 4.5269e-13 (+5.8574e-14) | 3.7102e-11 → 4.3094e-11 (+5.9916e-12) | 5.4179e-12 → 5.6071e-12 (+1.8924e-13) | 1.5065e-10 → 1.7581e-10 (+2.5162e-11) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.0095e-13 → 4.589e-13 (+5.7948e-14) | 3.7595e-11 → 4.3468e-11 (+5.8733e-12) | 5.6946e-12 → 5.9473e-12 (+2.527e-13) | 1.5262e-10 → 1.7729e-10 (+2.4669e-11) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 4.9479e-13 → 5.6809e-13 (+7.3293e-14) | 4.5807e-11 → 5.3221e-11 (+7.4138e-12) | 7.7303e-12 → 8.0676e-12 (+3.3735e-13) | 1.8603e-10 → 2.1717e-10 (+3.1141e-11) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 4.9939e-13 → 5.7148e-13 (+7.2089e-14) | 4.6186e-11 → 5.3468e-11 (+7.2815e-12) | 7.8599e-12 → 8.2033e-12 (+3.4336e-13) | 1.8752e-10 → 2.1813e-10 (+3.0607e-11) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.0654e-13 → 5.7766e-13 (+7.1118e-14) | 4.69e-11 → 5.4078e-11 (+7.1784e-12) | 7.9101e-12 → 8.2543e-12 (+3.4426e-13) | 1.9041e-10 → 2.206e-10 (+3.0187e-11) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 6.1898e-13 → 7.0596e-13 (+8.698e-14) | 5.6013e-11 → 6.4784e-11 (+8.7706e-12) | 1.1225e-11 → 1.1657e-11 (+4.318e-13) | 2.2745e-10 → 2.6433e-10 (+3.6881e-11) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 6.2253e-13 → 7.0843e-13 (+8.5896e-14) | 5.6541e-11 → 6.5201e-11 (+8.6596e-12) | 1.1043e-11 → 1.147e-11 (+4.274e-13) | 2.2955e-10 → 2.6599e-10 (+3.6435e-11) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 6.287e-13 → 7.1408e-13 (+8.5379e-14) | 5.7484e-11 → 6.6089e-11 (+8.6058e-12) | 1.069e-11 → 1.1116e-11 (+4.264e-13) | 2.3342e-10 → 2.6964e-10 (+3.6219e-11) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.3146e-13 → 4.8947e-13 (+5.8009e-14) | 3.8052e-11 → 4.3907e-11 (+5.855e-12) | 9.0138e-12 → 9.295e-12 (+2.8119e-13) | 1.5461e-10 → 1.7923e-10 (+2.4618e-11) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.3498e-13 → 4.9195e-13 (+5.6965e-14) | 3.8526e-11 → 4.4272e-11 (+5.7458e-12) | 8.89e-12 → 9.1697e-12 (+2.7967e-13) | 1.5653e-10 → 1.8071e-10 (+2.4181e-11) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.4537e-13 → 5.0182e-13 (+5.6454e-14) | 3.9665e-11 → 4.5352e-11 (+5.6869e-12) | 8.8415e-12 → 9.1267e-12 (+2.8518e-13) | 1.611e-10 → 1.8505e-10 (+2.3951e-11) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.5556e-13 → 6.2511e-13 (+6.9549e-14) | 4.7724e-11 → 5.4739e-11 (+7.0147e-12) | 1.3138e-11 → 1.3479e-11 (+3.412e-13) | 1.939e-10 → 2.2344e-10 (+2.9537e-11) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.5717e-13 → 6.2584e-13 (+6.8667e-14) | 4.8377e-11 → 5.5298e-11 (+6.9207e-12) | 1.2555e-11 → 1.2897e-11 (+3.42e-13) | 1.9658e-10 → 2.2574e-10 (+2.9162e-11) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.6654e-13 → 6.3524e-13 (+6.87e-14) | 4.982e-11 → 5.6731e-11 (+6.9114e-12) | 1.201e-11 → 1.2366e-11 (+3.562e-13) | 2.0242e-10 → 2.3157e-10 (+2.9145e-11) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 7.0285e-13 → 7.844e-13 (+8.155e-14) | 5.8892e-11 → 6.7113e-11 (+8.2208e-12) | 1.8405e-11 → 1.8809e-11 (+4.041e-13) | 2.3929e-10 → 2.7393e-10 (+3.464e-11) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 7.0071e-13 → 7.8173e-13 (+8.1018e-14) | 5.9721e-11 → 6.7879e-11 (+8.158e-12) | 1.7135e-11 → 1.7545e-11 (+4.103e-13) | 2.4269e-10 → 2.7711e-10 (+3.4418e-11) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 7.0709e-13 → 7.8904e-13 (+8.1958e-14) | 6.1445e-11 → 6.9678e-11 (+8.2331e-12) | 1.5868e-11 → 1.6305e-11 (+4.37e-13) | 2.4974e-10 → 2.8451e-10 (+3.4771e-11) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.0304e-13 → 4.6209e-13 (+5.9046e-14) | 3.7447e-11 → 4.3437e-11 (+5.99e-12) | 6.1344e-12 → 6.3854e-12 (+2.5108e-13) | 1.5211e-10 → 1.7727e-10 (+2.5155e-11) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.0806e-13 → 4.6614e-13 (+5.8081e-14) | 3.7788e-11 → 4.3665e-11 (+5.8761e-12) | 6.362e-12 → 6.6275e-12 (+2.6548e-13) | 1.5347e-10 → 1.7816e-10 (+2.4694e-11) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.1641e-13 → 4.7377e-13 (+5.7358e-14) | 3.8488e-11 → 4.4277e-11 (+5.7891e-12) | 6.5818e-12 → 6.86e-12 (+2.7817e-13) | 1.5629e-10 → 1.8063e-10 (+2.4344e-11) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.1478e-13 → 5.8637e-13 (+7.1589e-14) | 4.6753e-11 → 5.3972e-11 (+7.2194e-12) | 9.1286e-12 → 9.4832e-12 (+3.5457e-13) | 1.899e-10 → 2.2026e-10 (+3.0356e-11) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.1963e-13 → 5.9019e-13 (+7.0566e-14) | 4.725e-11 → 5.4364e-11 (+7.1134e-12) | 9.1471e-12 → 9.4992e-12 (+3.5211e-13) | 1.919e-10 → 2.2183e-10 (+2.993e-11) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.2802e-13 → 5.9816e-13 (+7.0137e-14) | 4.8191e-11 → 5.5254e-11 (+7.0634e-12) | 9.0815e-12 → 9.4388e-12 (+3.5735e-13) | 1.9575e-10 → 2.2548e-10 (+2.9732e-11) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 6.4741e-13 → 7.3187e-13 (+8.4465e-14) | 5.7437e-11 → 6.5948e-11 (+8.5109e-12) | 1.312e-11 → 1.3544e-11 (+4.245e-13) | 2.3327e-10 → 2.6911e-10 (+3.5832e-11) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 6.5057e-13 → 7.3434e-13 (+8.3774e-14) | 5.8086e-11 → 6.6523e-11 (+8.4376e-12) | 1.274e-11 → 1.3165e-11 (+4.247e-13) | 2.3592e-10 → 2.7146e-10 (+3.5539e-11) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 6.5738e-13 → 7.414e-13 (+8.4016e-14) | 5.9261e-11 → 6.7712e-11 (+8.4513e-12) | 1.2187e-11 → 1.2626e-11 (+4.388e-13) | 2.4079e-10 → 2.7639e-10 (+3.56e-11) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.13e-13 → 4.7259e-13 (+5.9584e-14) | 3.7259e-11 → 4.3276e-11 (+6.017e-12) | 7.6253e-12 → 7.9119e-12 (+2.8659e-13) | 1.5135e-10 → 1.7662e-10 (+2.5274e-11) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.1637e-13 → 4.7474e-13 (+5.8368e-14) | 3.7603e-11 → 4.3494e-11 (+5.8912e-12) | 7.6409e-12 → 7.9243e-12 (+2.8343e-13) | 1.5271e-10 → 1.7747e-10 (+2.4763e-11) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.2385e-13 → 4.8123e-13 (+5.7381e-14) | 3.8389e-11 → 4.4178e-11 (+5.7893e-12) | 7.6452e-12 → 7.9258e-12 (+2.8059e-13) | 1.559e-10 → 1.8025e-10 (+2.4349e-11) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.2893e-13 → 6.0083e-13 (+7.1893e-14) | 4.6473e-11 → 5.3728e-11 (+7.2558e-12) | 1.1264e-11 → 1.1613e-11 (+3.491e-13) | 1.8877e-10 → 2.1928e-10 (+3.0508e-11) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.31e-13 → 6.0168e-13 (+7.0676e-14) | 4.6989e-11 → 5.4118e-11 (+7.129e-12) | 1.0907e-11 → 1.1253e-11 (+3.467e-13) | 1.9084e-10 → 2.2084e-10 (+3e-11) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.3763e-13 → 6.0767e-13 (+7.0036e-14) | 4.8045e-11 → 5.5106e-11 (+7.0606e-12) | 1.0476e-11 → 1.0823e-11 (+3.475e-13) | 1.9517e-10 → 2.249e-10 (+2.9728e-11) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 6.6639e-13 → 7.5109e-13 (+8.4702e-14) | 5.7057e-11 → 6.56e-11 (+8.5435e-12) | 1.5988e-11 → 1.6403e-11 (+4.153e-13) | 2.3174e-10 → 2.677e-10 (+3.5967e-11) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 6.6547e-13 → 7.4924e-13 (+8.3771e-14) | 5.7746e-11 → 6.6191e-11 (+8.4452e-12) | 1.5041e-11 → 1.5456e-11 (+4.149e-13) | 2.3454e-10 → 2.7011e-10 (+3.5574e-11) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 6.6953e-13 → 7.5331e-13 (+8.3777e-14) | 5.9073e-11 → 6.7512e-11 (+8.4392e-12) | 1.3956e-11 → 1.4378e-11 (+4.225e-13) | 2.4004e-10 → 2.756e-10 (+3.5561e-11) |

### clock-path link leg: T-02

| Corner | `t02_dr_cr` (s) | `t02_df_cf` (s) | `t02_cr_df` (s) | `t02_cf_dr` (s) |
|---|---|---|---|---|
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 4.7198e-10 → 4.6507e-10 (+-6.909e-12) | 1.2694e-10 → -1.1174e-10 (+-2.3868e-10) | 8.5696e-10 → 1.0999e-9 (+2.4292e-10) | 5.4413e-10 → 5.4679e-10 (+2.661e-12) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/27C` | 4.4808e-10 → 4.2936e-10 (+-1.8718e-11) | 1.6628e-10 → -3.5677e-11 (+-2.0196e-10) | 8.1956e-10 → 1.026e-9 (+2.0646e-10) | 5.6608e-10 → 5.803e-10 (+1.4223e-11) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/125C` | 4.1123e-10 → 3.7977e-10 (+-3.1456e-11) | 1.8902e-10 → 2.1834e-11 (+-1.6718e-10) | 7.9607e-10 → 9.6628e-10 (+1.7021e-10) | 6.0368e-10 → 6.3211e-10 (+2.8431e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 4.6777e-10 → 4.5066e-10 (+-1.7108e-11) | 2.5516e-10 → 8.5511e-11 (+-1.6965e-10) | 7.3384e-10 → 9.066e-10 (+1.7276e-10) | 5.4323e-10 → 5.5723e-10 (+1.3998e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/27C` | 4.4836e-10 → 4.2501e-10 (+-2.3355e-11) | 2.5998e-10 → 1.0801e-10 (+-1.5197e-10) | 7.3045e-10 → 8.8584e-10 (+1.5539e-10) | 5.6121e-10 → 5.8114e-10 (+1.9933e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/125C` | 4.1675e-10 → 3.8412e-10 (+-3.2625e-11) | 2.5187e-10 → 1.1603e-10 (+-1.3584e-10) | 7.3754e-10 → 8.7595e-10 (+1.3841e-10) | 5.9384e-10 → 6.239e-10 (+3.0056e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 4.6588e-10 → 4.4942e-10 (+-1.6461e-11) | 3.2261e-10 → 1.9763e-10 (+-1.2498e-10) | 6.6907e-10 → 7.9696e-10 (+1.2789e-10) | 5.4244e-10 → 5.5599e-10 (+1.3551e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/27C` | 4.495e-10 → 4.275e-10 (+-2.1995e-11) | 3.1544e-10 → 1.9755e-10 (+-1.1789e-10) | 6.7759e-10 → 7.984e-10 (+1.2081e-10) | 5.5747e-10 → 5.7655e-10 (+1.9078e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/125C` | 4.2176e-10 → 3.91e-10 (+-3.0763e-11) | 2.95e-10 → 1.8243e-10 (+-1.1257e-10) | 6.9711e-10 → 8.1187e-10 (+1.1476e-10) | 5.8613e-10 → 6.147e-10 (+2.8573e-11) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 5.0272e-10 → — (—) | -2.1368e-10 → — (—) | 1.2006e-9 → — (—) | 5.1038e-10 → — (—) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/27C` | 4.6287e-10 → 5.7288e-10 (+1.1001e-10) | -6.4431e-11 → -3.9721e-10 (+-3.3278e-10) | 1.0533e-9 → 1.3934e-9 (+3.4013e-10) | 5.4825e-10 → 4.3088e-10 (+-1.1736e-10) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/125C` | 4.1282e-10 → 4.2152e-10 (+8.707e-12) | 4.5857e-11 → -2.07e-10 (+-2.5286e-10) | 9.4251e-10 → 1.2008e-9 (+2.5825e-10) | 5.9882e-10 → 5.8471e-10 (+-1.4107e-11) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 4.6891e-10 → 4.7095e-10 (+2.04e-12) | 9.2076e-11 → -1.7972e-10 (+-2.718e-10) | 9.0003e-10 → 1.1775e-9 (+2.7744e-10) | 5.3898e-10 → 5.313e-10 (+-7.683e-12) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/27C` | 4.4791e-10 → 4.3738e-10 (+-1.0528e-11) | 1.3319e-10 → -9.999e-11 (+-2.3318e-10) | 8.6079e-10 → 1.0999e-9 (+2.3911e-10) | 5.5811e-10 → 5.6272e-10 (+4.605e-12) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/125C` | 4.1355e-10 → 3.887e-10 (+-2.4858e-11) | 1.5945e-10 → -3.5062e-11 (+-1.9452e-10) | 8.3404e-10 → 1.0332e-9 (+1.9912e-10) | 5.9295e-10 → 6.132e-10 (+2.0252e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 4.6567e-10 → 4.4808e-10 (+-1.7592e-11) | 2.3396e-10 → 3.969e-11 (+-1.9427e-10) | 7.6163e-10 → 9.5977e-10 (+1.9814e-10) | 5.3875e-10 → 5.5246e-10 (+1.3716e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/27C` | 4.4824e-10 → 4.25e-10 (+-2.3236e-11) | 2.3913e-10 → 6.3909e-11 (+-1.7522e-10) | 7.5795e-10 → 9.3752e-10 (+1.7957e-10) | 5.5468e-10 → 5.7356e-10 (+1.8886e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/125C` | 4.185e-10 → 3.8668e-10 (+-3.1813e-11) | 2.3153e-10 → 7.4684e-11 (+-1.5685e-10) | 7.6493e-10 → 9.256e-10 (+1.6066e-10) | 5.8504e-10 → 6.1304e-10 (+2.7994e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 4.6751e-10 → 4.5048e-10 (+-1.703e-11) | 2.7561e-10 → 1.2982e-10 (+-1.4579e-10) | 7.0686e-10 → 8.5399e-10 (+1.4713e-10) | 5.5002e-10 → 5.6573e-10 (+1.5701e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/27C` | 4.4703e-10 → 4.2347e-10 (+-2.3567e-11) | 2.7891e-10 → 1.4861e-10 (+-1.303e-10) | 7.0476e-10 → 8.3649e-10 (+1.3173e-10) | 5.693e-10 → 5.9143e-10 (+2.2131e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/125C` | 4.1453e-10 → 3.8145e-10 (+-3.3078e-11) | 2.6944e-10 → 1.5273e-10 (+-1.1671e-10) | 7.127e-10 → 8.2984e-10 (+1.1714e-10) | 6.0333e-10 → 6.3598e-10 (+3.2647e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 4.6587e-10 → 4.4973e-10 (+-1.6141e-11) | 3.3576e-10 → 2.2871e-10 (+-1.0705e-10) | 6.5013e-10 → 7.5887e-10 (+1.0873e-10) | 5.4823e-10 → 5.6269e-10 (+1.4457e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/27C` | 4.4867e-10 → 4.2693e-10 (+-2.1745e-11) | 3.278e-10 → 2.266e-10 (+-1.012e-10) | 6.5909e-10 → 7.6179e-10 (+1.027e-10) | 5.6444e-10 → 5.8469e-10 (+2.0248e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/125C` | 4.202e-10 → 3.8962e-10 (+-3.0578e-11) | 3.0727e-10 → 2.1003e-10 (+-9.7239e-11) | 6.7832e-10 → 7.7609e-10 (+9.7767e-11) | 5.942e-10 → 6.2425e-10 (+3.0049e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 4.6499e-10 → 4.4938e-10 (+-1.5607e-11) | 3.7002e-10 → 2.874e-10 (+-8.2628e-11) | 6.1819e-10 → 7.0166e-10 (+8.3468e-11) | 5.4679e-10 → 5.6156e-10 (+1.4769e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/27C` | 4.497e-10 → 4.2954e-10 (+-2.0153e-11) | 3.5868e-10 → 2.7716e-10 (+-8.1525e-11) | 6.3068e-10 → 7.1292e-10 (+8.2238e-11) | 5.6094e-10 → 5.8038e-10 (+1.944e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/125C` | 4.2423e-10 → 3.9622e-10 (+-2.801e-11) | 3.3441e-10 → 2.5148e-10 (+-8.2925e-11) | 6.5398e-10 → 7.3695e-10 (+8.2963e-11) | 5.8737e-10 → 6.1535e-10 (+2.7973e-11) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 4.7973e-10 → 5.0417e-10 (+2.4439e-11) | -2.0838e-11 → -3.2712e-10 (+-3.0628e-10) | 9.9712e-10 → 1.3043e-9 (+3.0719e-10) | 5.44e-10 → 5.1864e-10 (+-2.5353e-11) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/27C` | 4.5609e-10 → 4.5793e-10 (+1.837e-12) | 5.326e-11 → -2.0101e-10 (+-2.5427e-10) | 9.2495e-10 → 1.1805e-9 (+2.5556e-10) | 5.657e-10 → 5.6258e-10 (+-3.126e-12) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/125C` | 4.213e-10 → 4.0305e-10 (+-1.825e-11) | 1.0363e-10 → -1.0225e-10 (+-2.0587e-10) | 8.7332e-10 → 1.0793e-9 (+2.0595e-10) | 6.0176e-10 → 6.1993e-10 (+1.8173e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 4.7135e-10 → 4.5738e-10 (+-1.3972e-11) | 1.7591e-10 → -3.6327e-11 (+-2.1224e-10) | 8.0758e-10 → 1.0205e-9 (+2.1288e-10) | 5.4516e-10 → 5.5848e-10 (+1.3326e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/27C` | 4.5372e-10 → 4.335e-10 (+-2.0221e-11) | 1.9126e-10 → 3.871e-12 (+-1.8738e-10) | 7.9346e-10 → 9.8185e-10 (+1.8839e-10) | 5.6156e-10 → 5.8078e-10 (+1.9217e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/125C` | 4.2461e-10 → 3.9563e-10 (+-2.8977e-11) | 1.9225e-10 → 2.7916e-11 (+-1.6433e-10) | 7.908e-10 → 9.5551e-10 (+1.6471e-10) | 5.9235e-10 → 6.2095e-10 (+2.8602e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 4.6888e-10 → 4.5321e-10 (+-1.5672e-11) | 2.7409e-10 → 1.1917e-10 (+-1.5492e-10) | 7.1367e-10 → 8.6956e-10 (+1.5589e-10) | 5.4336e-10 → 5.5806e-10 (+1.4701e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/27C` | 4.5405e-10 → 4.3337e-10 (+-2.0684e-11) | 2.6959e-10 → 1.2514e-10 (+-1.4445e-10) | 7.1917e-10 → 8.646e-10 (+1.4543e-10) | 5.5719e-10 → 5.7689e-10 (+1.9701e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/125C` | 4.2859e-10 → 3.9985e-10 (+-2.8736e-11) | 2.5099e-10 → 1.1517e-10 (+-1.3582e-10) | 7.3611e-10 → 8.7225e-10 (+1.3613e-10) | 5.8431e-10 → 6.1273e-10 (+2.8416e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 4.6468e-10 → 4.4679e-10 (+-1.7894e-11) | 2.2975e-10 → 4.405e-11 (+-1.857e-10) | 7.6197e-10 → 9.5496e-10 (+1.9299e-10) | 5.436e-10 → 5.5421e-10 (+1.0609e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/27C` | 4.3927e-10 → 4.1309e-10 (+-2.6177e-11) | 2.4879e-10 → 8.8868e-11 (+-1.5993e-10) | 7.4471e-10 → 9.1197e-10 (+1.6726e-10) | 5.6723e-10 → 5.8607e-10 (+1.8845e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/125C` | 4.0008e-10 → 3.6231e-10 (+-3.7768e-11) | 2.5505e-10 → 1.1933e-10 (+-1.3571e-10) | 7.3801e-10 → 8.7923e-10 (+1.4121e-10) | 6.0686e-10 → 6.3913e-10 (+3.2269e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 4.625e-10 → 4.4347e-10 (+-1.9029e-11) | 3.1398e-10 → 1.7878e-10 (+-1.352e-10) | 6.8077e-10 → 8.2124e-10 (+1.4047e-10) | 5.4275e-10 → 5.5651e-10 (+1.3757e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/27C` | 4.4162e-10 → 4.1598e-10 (+-2.5639e-11) | 3.1252e-10 → 1.8978e-10 (+-1.2274e-10) | 6.837e-10 → 8.1187e-10 (+1.2818e-10) | 5.6216e-10 → 5.8236e-10 (+2.0202e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/125C` | 4.0777e-10 → 3.7221e-10 (+-3.5568e-11) | 2.9931e-10 → 1.876e-10 (+-1.1171e-10) | 6.9631e-10 → 8.124e-10 (+1.1609e-10) | 5.9661e-10 → 6.278e-10 (+3.119e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 4.6158e-10 → 4.4392e-10 (+-1.7652e-11) | 3.6031e-10 → 2.598e-10 (+-1.0051e-10) | 6.3561e-10 → 7.4055e-10 (+1.0494e-10) | 5.425e-10 → 5.5572e-10 (+1.3223e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/27C` | 4.4392e-10 → 4.2031e-10 (+-2.361e-11) | 3.5174e-10 → 2.556e-10 (+-9.6143e-11) | 6.457e-10 → 7.4623e-10 (+1.0053e-10) | 5.5864e-10 → 5.7786e-10 (+1.9222e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/125C` | 4.1406e-10 → 3.8114e-10 (+-3.2921e-11) | 3.307e-10 → 2.3708e-10 (+-9.3624e-11) | 6.6638e-10 → 7.636e-10 (+9.7216e-11) | 5.8886e-10 → 6.1819e-10 (+2.9329e-11) |

### clock-path link leg: T-04

| Corner | `t04_xlevel_pin_r_v` (V) | `t04_xlevel_pin_f_v` (V) | `t04_xlevel_out_r_v` (V) | `t04_xlevel_out_f_v` (V) | `t04_latency_s` (s) |
|---|---|---|---|---|---|
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/-40C` | -0.0037563 → 0.01191 (+0.015666) | -0.0037562 → 0.013126 (+0.016882) | -0.246 → -0.14781 (+0.098194) | -0.246 → -0.13752 (+0.10848) | 3.2627e-10 → 3.9432e-10 (+6.8052e-11) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/27C` | 3.4381e-5 → 0.016064 (+0.01603) | 3.4376e-5 → 0.017204 (+0.01717) | -0.21004 → -0.11887 (+0.091169) | -0.21004 → -0.10897 (+0.10107) | 3.2132e-10 → 3.88e-10 (+6.6687e-11) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/125C` | -0.00013578 → 0.012427 (+0.012563) | -0.0001358 → 0.013089 (+0.013225) | -0.20497 → -0.13226 (+0.072713) | -0.20497 → -0.12434 (+0.080635) | 3.1776e-10 → 3.8311e-10 (+6.5343e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/-40C` | -0.0050524 → 0.017028 (+0.02208) | -0.0050524 → 0.01843 (+0.023483) | -0.23616 → -0.13702 (+0.099142) | -0.23616 → -0.12515 (+0.11101) | 2.5726e-10 → 3.0891e-10 (+5.1651e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/27C` | 0.0025503 → 0.021053 (+0.018503) | 0.0025503 → 0.022372 (+0.019821) | -0.19232 → -0.10415 (+0.088173) | -0.19232 → -0.092878 (+0.099447) | 2.5945e-10 → 3.1141e-10 (+5.1959e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/125C` | 0.0069073 → 0.018938 (+0.012031) | 0.0069073 → 0.019959 (+0.013052) | -0.19176 → -0.12004 (+0.071712) | -0.19176 → -0.10973 (+0.082026) | 2.6461e-10 → 3.1748e-10 (+5.2865e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/-40C` | -0.007758 → 0.016325 (+0.024083) | -0.007758 → 0.017875 (+0.025633) | -0.2228 → -0.12409 (+0.098706) | -0.2228 → -0.11054 (+0.11226) | 2.1345e-10 → 2.5589e-10 (+4.2434e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/27C` | 0.0063569 → 0.025462 (+0.019105) | 0.0063569 → 0.026716 (+0.020359) | -0.17586 → -0.090915 (+0.084946) | -0.17586 → -0.077224 (+0.098638) | 2.1922e-10 → 2.6242e-10 (+4.3206e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/125C` | 0.014809 → 0.027913 (+0.013105) | 0.014809 → 0.028816 (+0.014007) | -0.17885 → -0.10896 (+0.069881) | -0.17885 → -0.097058 (+0.081787) | 2.2884e-10 → 2.7352e-10 (+4.4683e-11) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 0.0089263 → 0.02783 (+0.018903) | 0.0089264 → 0.028157 (+0.019231) | -0.17176 → -0.069038 (+0.10272) | -0.17176 → -0.061869 (+0.10989) | 4.0299e-10 → 4.9019e-10 (+8.7192e-11) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/27C` | 0.013456 → 0.031794 (+0.018338) | 0.013456 → 0.031904 (+0.018447) | -0.14045 → -0.044104 (+0.096348) | -0.14045 → -0.037526 (+0.10293) | 3.9984e-10 → 4.8603e-10 (+8.6193e-11) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/125C` | 0.012734 → 0.027472 (+0.014737) | 0.012734 → 0.026949 (+0.014215) | -0.1364 → -0.061616 (+0.074789) | -0.1364 → -0.057297 (+0.079108) | 3.9452e-10 → 4.7894e-10 (+8.442e-11) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 0.022232 → 0.041197 (+0.018965) | 0.022232 → 0.042664 (+0.020432) | -0.14755 → -0.043539 (+0.10402) | -0.14755 → -0.031144 (+0.11641) | 3.076e-10 → 3.7222e-10 (+6.4622e-11) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/27C` | 0.025064 → 0.043725 (+0.018661) | 0.025064 → 0.045068 (+0.020004) | -0.10525 → -0.013213 (+0.092037) | -0.10525 → -0.0016747 (+0.10358) | 3.1323e-10 → 3.7884e-10 (+6.5615e-11) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/125C` | 0.022916 → 0.037926 (+0.01501) | 0.022916 → 0.038765 (+0.015849) | -0.10208 → -0.032523 (+0.069553) | -0.10208 → -0.023185 (+0.078891) | 3.2005e-10 → 3.8682e-10 (+6.677e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 0.023683 → 0.048377 (+0.024694) | 0.023683 → 0.049929 (+0.026246) | -0.10863 → -0.022835 (+0.085797) | -0.10863 → -0.0092445 (+0.099388) | 2.5118e-10 → 3.0191e-10 (+5.0736e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/27C` | 0.032389 → 0.052015 (+0.019626) | 0.032389 → 0.053504 (+0.021115) | -0.066457 → 0.011314 (+0.07777) | -0.066457 → 0.024153 (+0.09061) | 2.6006e-10 → 3.1272e-10 (+5.2666e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/125C` | 0.034627 → 0.047282 (+0.012655) | 0.034627 → 0.048501 (+0.013874) | -0.070663 → -0.007456 (+0.063207) | -0.070663 → 0.0040754 (+0.074739) | 2.7186e-10 → 3.2713e-10 (+5.527e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/-40C` | -0.030243 → -0.013518 (+0.016725) | -0.030243 → -0.012295 (+0.017947) | -0.31389 → -0.23103 (+0.08286) | -0.31389 → -0.22161 (+0.092277) | 2.6337e-10 → 3.1542e-10 (+5.2048e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/27C` | -0.024316 → -0.0099293 (+0.014387) | -0.024316 → -0.0088264 (+0.01549) | -0.28163 → -0.20676 (+0.074873) | -0.28163 → -0.19769 (+0.083945) | 2.6028e-10 → 3.1146e-10 (+5.118e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/125C` | -0.017825 → -0.0093026 (+0.0085226) | -0.017825 → -0.008517 (+0.0093082) | -0.28021 → -0.21848 (+0.061734) | -0.28021 → -0.21071 (+0.069507) | 2.6001e-10 → 3.1071e-10 (+5.0703e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/-40C` | -0.045341 → -0.023802 (+0.021539) | -0.045341 → -0.022263 (+0.023078) | -0.33248 → -0.23925 (+0.093228) | -0.33248 → -0.22738 (+0.1051) | 2.1298e-10 → 2.5455e-10 (+4.1564e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/27C` | -0.031716 → -0.014408 (+0.017307) | -0.031716 → -0.013086 (+0.01863) | -0.29431 → -0.2146 (+0.079708) | -0.29431 → -0.20336 (+0.090954) | 2.1515e-10 → 2.5675e-10 (+4.1598e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/125C` | -0.018807 → -0.0073735 (+0.011433) | -0.018807 → -0.006461 (+0.012346) | -0.29436 → -0.22762 (+0.066738) | -0.29436 → -0.21719 (+0.077174) | 2.212e-10 → 2.6342e-10 (+4.2225e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/-40C` | -0.045709 → -0.031088 (+0.014621) | -0.045709 → -0.029455 (+0.016254) | -0.34773 → -0.26139 (+0.086342) | -0.34773 → -0.24917 (+0.098553) | 1.7915e-10 → 2.1346e-10 (+3.4313e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/27C` | -0.029143 → -0.016937 (+0.012206) | -0.029143 → -0.015573 (+0.013571) | -0.2977 → -0.22491 (+0.072789) | -0.2977 → -0.21261 (+0.085083) | 1.8415e-10 → 2.1926e-10 (+3.5104e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/125C` | -0.016407 → -0.0063792 (+0.010027) | -0.016407 → -0.0054635 (+0.010943) | -0.29231 → -0.23338 (+0.058927) | -0.29231 → -0.22263 (+0.069681) | 1.9369e-10 → 2.3021e-10 (+3.6521e-11) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/-40C` | -0.013595 → -0.0040625 (+0.0095327) | -0.013595 → -0.0029994 (+0.010596) | -0.34355 → -0.26235 (+0.081197) | -0.34355 → -0.25288 (+0.09067) | 3.2663e-10 → 3.9395e-10 (+6.7322e-11) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/27C` | -0.0068963 → 0.0032591 (+0.010155) | -0.0068963 → 0.0042416 (+0.011138) | -0.30842 → -0.23212 (+0.076298) | -0.30842 → -0.22299 (+0.085431) | 3.2133e-10 → 3.872e-10 (+6.5875e-11) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/125C` | -0.0045298 → 0.0035518 (+0.0080816) | -0.0045298 → 0.0041004 (+0.0086302) | -0.30282 → -0.23791 (+0.064909) | -0.30282 → -0.23083 (+0.071988) | 3.1749e-10 → 3.8201e-10 (+6.4525e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/-40C` | -0.011234 → 0.0072325 (+0.018467) | -0.011234 → 0.0086581 (+0.019893) | -0.33844 → -0.25777 (+0.080668) | -0.33844 → -0.24551 (+0.09293) | 2.566e-10 → 3.0752e-10 (+5.0922e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/27C` | -0.00098293 → 0.013234 (+0.014217) | -0.00098294 → 0.014627 (+0.01561) | -0.29771 → -0.22047 (+0.077235) | -0.29771 → -0.20955 (+0.088161) | 2.5879e-10 → 3.0999e-10 (+5.12e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/125C` | 0.0050888 → 0.01267 (+0.0075815) | 0.0050888 → 0.01373 (+0.0086417) | -0.29604 → -0.22959 (+0.06645) | -0.29604 → -0.22036 (+0.075683) | 2.639e-10 → 3.1597e-10 (+5.2074e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/-40C` | -0.02791 → -0.00096111 (+0.026948) | -0.02791 → 0.00020335 (+0.028113) | -0.32405 → -0.238 (+0.086056) | -0.32405 → -0.22668 (+0.097371) | 2.128e-10 → 2.5451e-10 (+4.1712e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/27C` | -0.007472 → 0.014174 (+0.021646) | -0.0074719 → 0.01516 (+0.022632) | -0.27888 → -0.20544 (+0.073436) | -0.27888 → -0.19436 (+0.08452) | 2.1859e-10 → 2.6107e-10 (+4.2482e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/125C` | 0.010094 → 0.022152 (+0.012059) | 0.010094 → 0.023037 (+0.012944) | -0.28829 → -0.22308 (+0.065208) | -0.28829 → -0.21325 (+0.075045) | 2.2811e-10 → 2.721e-10 (+4.3986e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 0.0026564 → 0.024447 (+0.021791) | 0.0026564 → 0.025754 (+0.023098) | -0.13038 → -0.022937 (+0.10744) | -0.13038 → -0.012665 (+0.11771) | 3.2619e-10 → 3.9502e-10 (+6.8831e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/27C` | 0.0040548 → 0.02543 (+0.021375) | 0.0040548 → 0.026559 (+0.022504) | -0.098262 → -0.0014276 (+0.096834) | -0.098262 → 0.0081082 (+0.10637) | 3.2313e-10 → 3.91e-10 (+6.7868e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/125C` | 0.0023876 → 0.018559 (+0.016171) | 0.0023876 → 0.019181 (+0.016793) | -0.0966 → -0.024321 (+0.072278) | -0.0966 → -0.016737 (+0.079863) | 3.206e-10 → 3.8732e-10 (+6.6723e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 0.0021599 → 0.023685 (+0.021525) | 0.0021599 → 0.025045 (+0.022885) | -0.11516 → -0.012181 (+0.10298) | -0.11516 → 0.00043837 (+0.11559) | 2.5767e-10 → 3.0993e-10 (+5.2262e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/27C` | 0.0053299 → 0.025207 (+0.019877) | 0.0053299 → 0.026483 (+0.021153) | -0.077158 → 0.012725 (+0.089883) | -0.077158 → 0.024935 (+0.10209) | 2.6099e-10 → 3.1391e-10 (+5.292e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/125C` | 0.0066575 → 0.021764 (+0.015107) | 0.0066575 → 0.022759 (+0.016102) | -0.080439 → -0.011142 (+0.069297) | -0.080439 → -0.00037612 (+0.080063) | 2.6698e-10 → 3.2095e-10 (+5.3966e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 0.010354 → 0.029962 (+0.019609) | 0.010354 → 0.031862 (+0.021508) | -0.11208 → -0.0069293 (+0.10515) | -0.11208 → 0.0085638 (+0.12065) | 2.1385e-10 → 2.5684e-10 (+4.2991e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/27C` | 0.016913 → 0.032059 (+0.015146) | 0.016913 → 0.033632 (+0.016719) | -0.065428 → 0.021641 (+0.08707) | -0.065428 → 0.036498 (+0.10193) | 2.2046e-10 → 2.644e-10 (+4.3942e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/125C` | 0.01694 → 0.029252 (+0.012312) | 0.016939 → 0.03049 (+0.013551) | -0.066424 → -0.0010026 (+0.065421) | -0.06643 → 0.012361 (+0.078791) | 2.3079e-10 → 2.7636e-10 (+4.5566e-11) |

### clock-path link leg: T-17

| Corner | `t17_hi_c` (s) | `t17_per_c` (s) | `t17_dcd_c` (ratio) | `t17_hi_cb` (s) | `t17_per_cb` (s) | `t17_dcd_cb` (ratio) |
|---|---|---|---|---|---|---|
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 9.9614e-10 → 1.0035e-9 (+7.315e-12) | 2e-9 → 2e-9 (+0) | -0.0019276 → 0.0017287 (+0.0036564) | 9.9614e-10 → 1.0024e-9 (+6.255e-12) | 2e-9 → 2e-9 (+0) | -0.0019277 → 0.0011983 (+0.003126) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/27C` | 9.9835e-10 → 1.0055e-9 (+7.125e-12) | 2e-9 → 2e-9 (+0) | -0.00082256 → 0.00274 (+0.0035626) | 9.9835e-10 → 1.0044e-9 (+6.085e-12) | 2e-9 → 2e-9 (+0) | -0.00082255 → 0.0022184 (+0.003041) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/125C` | 9.9943e-10 → 1.0054e-9 (+5.987e-12) | 2e-9 → 2e-9 (+0) | -0.00028343 → 0.00271 (+0.0029935) | 9.9943e-10 → 1.0044e-9 (+4.967e-12) | 2e-9 → 2e-9 (+0) | -0.00028343 → 0.0022008 (+0.0024843) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 9.9901e-10 → 1.0039e-9 (+4.902e-12) | 2e-9 → 2e-9 (+0) | -0.00049587 → 0.0019529 (+0.0024488) | 9.9901e-10 → 1.0032e-9 (+4.182e-12) | 2e-9 → 2e-9 (+0) | -0.00049587 → 0.0015931 (+0.002089) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/27C` | 1.0002e-9 → 1.0057e-9 (+5.44e-12) | 2e-9 → 2e-9 (+0) | 0.00011575 → 0.0028329 (+0.0027172) | 1.0002e-9 → 1.0049e-9 (+4.68e-12) | 2e-9 → 2e-9 (+0) | 0.00011575 → 0.0024574 (+0.0023416) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/125C` | 1.0008e-9 → 1.006e-9 (+5.19e-12) | 2e-9 → 2e-9 (+0) | 0.0003871 → 0.0029775 (+0.0025904) | 1.0008e-9 → 1.0052e-9 (+4.42e-12) | 2e-9 → 2e-9 (+0) | 0.00038711 → 0.0025928 (+0.0022057) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 9.9898e-10 → 1.0037e-9 (+4.697e-12) | 2e-9 → 2e-9 (+0) | -0.0005086 → 0.0018383 (+0.0023469) | 9.9898e-10 → 1.0031e-9 (+4.097e-12) | 2e-9 → 2e-9 (+0) | -0.00050861 → 0.0015414 (+0.00205) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/27C` | 9.997e-10 → 1.0049e-9 (+5.182e-12) | 2e-9 → 2e-9 (+0) | -0.00015083 → 0.0024399 (+0.0025907) | 9.997e-10 → 1.0043e-9 (+4.562e-12) | 2e-9 → 2e-9 (+0) | -0.00015083 → 0.002128 (+0.0022788) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/125C` | 1.0002e-9 → 1.0053e-9 (+5.09e-12) | 2e-9 → 2e-9 (+0) | 0.00011541 → 0.0026598 (+0.0025444) | 1.0002e-9 → 1.0047e-9 (+4.45e-12) | 2e-9 → 2e-9 (+0) | 0.00011541 → 0.002341 (+0.0022256) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 1.003e-9 → 1.0139e-9 (+1.085e-11) | 2e-9 → 2e-9 (+0) | 0.0015089 → 0.0069366 (+0.0054277) | 1.003e-9 → 1.0126e-9 (+9.6e-12) | 2e-9 → 2e-9 (+0) | 0.0015089 → 0.0063088 (+0.0047999) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/27C` | 1.0047e-9 → 1.0157e-9 (+1.099e-11) | 2e-9 → 2e-9 (+0) | 0.0023506 → 0.0078443 (+0.0054937) | 1.0047e-9 → 1.0144e-9 (+9.73e-12) | 2e-9 → 2e-9 (+0) | 0.0023506 → 0.0072144 (+0.0048638) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/125C` | 1.005e-9 → 1.0137e-9 (+8.73e-12) | 2e-9 → 2e-9 (+0) | 0.0024855 → 0.0068512 (+0.0043657) | 1.005e-9 → 1.0125e-9 (+7.49e-12) | 2e-9 → 2e-9 (+0) | 0.0024855 → 0.0062309 (+0.0037454) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 1.0026e-9 → 1.0111e-9 (+8.58e-12) | 2e-9 → 2e-9 (+0) | 0.0012746 → 0.0055642 (+0.0042895) | 1.0026e-9 → 1.0102e-9 (+7.64e-12) | 2e-9 → 2e-9 (+0) | 0.0012747 → 0.005095 (+0.0038204) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/27C` | 1.0047e-9 → 1.0135e-9 (+8.85e-12) | 2e-9 → 2e-9 (+0) | 0.0023338 → 0.0067611 (+0.0044273) | 1.0047e-9 → 1.0126e-9 (+7.9e-12) | 2e-9 → 2e-9 (+0) | 0.0023338 → 0.0062865 (+0.0039527) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/125C` | 1.0062e-9 → 1.0139e-9 (+7.72e-12) | 2e-9 → 2e-9 (+0) | 0.0030829 → 0.0069434 (+0.0038604) | 1.0062e-9 → 1.0129e-9 (+6.74e-12) | 2e-9 → 2e-9 (+0) | 0.0030829 → 0.0064562 (+0.0033732) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 1.0031e-9 → 1.0094e-9 (+6.24e-12) | 2e-9 → 2e-9 (+0) | 0.001555 → 0.0046752 (+0.0031201) | 1.0031e-9 → 1.0087e-9 (+5.56e-12) | 2e-9 → 2e-9 (+0) | 0.001555 → 0.0043341 (+0.0027791) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/27C` | 1.0048e-9 → 1.0116e-9 (+6.85e-12) | 2e-9 → 2e-9 (+0) | 0.0023743 → 0.0058011 (+0.0034268) | 1.0048e-9 → 1.0109e-9 (+6.14e-12) | 2e-9 → 2e-9 (+0) | 0.0023743 → 0.0054442 (+0.0030699) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/125C` | 1.0062e-9 → 1.013e-9 (+6.86e-12) | 2e-9 → 2e-9 (+0) | 0.0030919 → 0.0065187 (+0.0034269) | 1.0062e-9 → 1.0123e-9 (+6.1e-12) | 2e-9 → 2e-9 (+0) | 0.0030919 → 0.006142 (+0.0030502) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 9.9366e-10 → 9.9608e-10 (+2.421e-12) | 2e-9 → 2e-9 (+0) | -0.0031716 → -0.0019609 (+0.0012107) | 9.9366e-10 → 9.9532e-10 (+1.663e-12) | 2e-9 → 2e-9 (+0) | -0.0031716 → -0.0023399 (+0.00083166) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/27C` | 9.9481e-10 → 9.9766e-10 (+2.855e-12) | 2e-9 → 2e-9 (+0) | -0.002597 → -0.0011696 (+0.0014273) | 9.9481e-10 → 9.9689e-10 (+2.084e-12) | 2e-9 → 2e-9 (+0) | -0.002597 → -0.0015548 (+0.0010421) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/125C` | 9.9515e-10 → 9.9773e-10 (+2.59e-12) | 2e-9 → 2e-9 (+0) | -0.0024273 → -0.0011325 (+0.0012948) | 9.9515e-10 → 9.9697e-10 (+1.822e-12) | 2e-9 → 2e-9 (+0) | -0.0024273 → -0.0015166 (+0.00091065) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 9.9556e-10 → 9.9808e-10 (+2.523e-12) | 2e-9 → 2e-9 (+0) | -0.0022212 → -0.00095974 (+0.0012615) | 9.9556e-10 → 9.9749e-10 (+1.932e-12) | 2e-9 → 2e-9 (+0) | -0.0022212 → -0.001255 (+0.00096625) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/27C` | 9.9594e-10 → 9.9884e-10 (+2.892e-12) | 2e-9 → 2e-9 (+0) | -0.0020276 → -0.00058132 (+0.0014463) | 9.9594e-10 → 9.9822e-10 (+2.275e-12) | 2e-9 → 2e-9 (+0) | -0.0020276 → -0.0008902 (+0.0011374) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/125C` | 9.9599e-10 → 9.9864e-10 (+2.65e-12) | 2e-9 → 2e-9 (+0) | -0.0020066 → -0.00068173 (+0.0013249) | 9.9599e-10 → 9.9803e-10 (+2.04e-12) | 2e-9 → 2e-9 (+0) | -0.0020066 → -0.00098658 (+0.00102) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 9.9646e-10 → 9.9832e-10 (+1.858e-12) | 2e-9 → 2e-9 (+0) | -0.0017709 → -0.00084188 (+0.00092897) | 9.9646e-10 → 9.9782e-10 (+1.36e-12) | 2e-9 → 2e-9 (+0) | -0.0017708 → -0.0010912 (+0.00067957) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/27C` | 9.9641e-10 → 9.9874e-10 (+2.327e-12) | 2e-9 → 2e-9 (+0) | -0.0017952 → -0.00063145 (+0.0011637) | 9.9641e-10 → 9.9821e-10 (+1.803e-12) | 2e-9 → 2e-9 (+0) | -0.0017952 → -0.00089345 (+0.00090172) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/125C` | 9.9645e-10 → 9.9883e-10 (+2.377e-12) | 2e-9 → 2e-9 (+0) | -0.0017757 → -0.00058695 (+0.0011887) | 9.9645e-10 → 9.9831e-10 (+1.86e-12) | 2e-9 → 2e-9 (+0) | -0.0017757 → -0.00084572 (+0.00092995) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 9.9171e-10 → 9.977e-10 (+5.983e-12) | 2e-9 → 2e-9 (+0) | -0.0041434 → -0.0011522 (+0.0029911) | 9.9171e-10 → 9.9668e-10 (+4.968e-12) | 2e-9 → 2e-9 (+0) | -0.0041434 → -0.0016592 (+0.0024841) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/27C` | 9.9484e-10 → 1.0007e-9 (+5.821e-12) | 2e-9 → 2e-9 (+0) | -0.0025807 → 0.00032963 (+0.0029104) | 9.9484e-10 → 9.9967e-10 (+4.831e-12) | 2e-9 → 2e-9 (+0) | -0.0025808 → -0.00016556 (+0.0024152) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/125C` | 9.9764e-10 → 1.0022e-9 (+4.608e-12) | 2e-9 → 2e-9 (+0) | -0.0011792 → 0.0011241 (+0.0023033) | 9.9764e-10 → 1.0013e-9 (+3.628e-12) | 2e-9 → 2e-9 (+0) | -0.0011792 → 0.00063573 (+0.0018149) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 9.9636e-10 → 9.9948e-10 (+3.125e-12) | 2e-9 → 2e-9 (+0) | -0.0018209 → -0.00025832 (+0.0015626) | 9.9636e-10 → 9.9881e-10 (+2.452e-12) | 2e-9 → 2e-9 (+0) | -0.0018209 → -0.00059492 (+0.001226) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/27C` | 9.9798e-10 → 1.0017e-9 (+3.766e-12) | 2e-9 → 2e-9 (+0) | -0.001008 → 0.00087377 (+0.0018817) | 9.9798e-10 → 1.0011e-9 (+3.086e-12) | 2e-9 → 2e-9 (+0) | -0.001008 → 0.00053501 (+0.001543) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/125C` | 9.993e-10 → 1.0031e-9 (+3.847e-12) | 2e-9 → 2e-9 (+0) | -0.0003484 → 0.001576 (+0.0019244) | 9.993e-10 → 1.0024e-9 (+3.147e-12) | 2e-9 → 2e-9 (+0) | -0.00034839 → 0.0012258 (+0.0015742) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 9.9813e-10 → 1.0012e-9 (+3.044e-12) | 2e-9 → 2e-9 (+0) | -0.00093723 → 0.00058439 (+0.0015216) | 9.9813e-10 → 1.0006e-9 (+2.514e-12) | 2e-9 → 2e-9 (+0) | -0.00093723 → 0.00032196 (+0.0012592) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/27C` | 9.9884e-10 → 1.0025e-9 (+3.645e-12) | 2e-9 → 2e-9 (+0) | -0.00058273 → 0.0012413 (+0.001824) | 9.9884e-10 → 1.0019e-9 (+3.105e-12) | 2e-9 → 2e-9 (+0) | -0.00058273 → 0.00096773 (+0.0015505) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/125C` | 9.9962e-10 → 1.0033e-9 (+3.668e-12) | 2e-9 → 2e-9 (+0) | -0.00018899 → 0.0016449 (+0.0018339) | 9.9962e-10 → 1.0027e-9 (+3.108e-12) | 2e-9 → 2e-9 (+0) | -0.00018899 → 0.0013675 (+0.0015565) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 1.0005e-9 → 1.009e-9 (+8.44e-12) | 2e-9 → 2e-9 (+0) | 0.00026909 → 0.0044877 (+0.0042186) | 1.0005e-9 → 1.0079e-9 (+7.34e-12) | 2e-9 → 2e-9 (+0) | 0.00026909 → 0.0039412 (+0.0036721) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/27C` | 1.0016e-9 → 1.0098e-9 (+8.16e-12) | 2e-9 → 2e-9 (+0) | 0.00080519 → 0.0048848 (+0.0040796) | 1.0016e-9 → 1.0087e-9 (+7.07e-12) | 2e-9 → 2e-9 (+0) | 0.00080519 → 0.0043399 (+0.0035347) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/125C` | 1.0011e-9 → 1.008e-9 (+6.87e-12) | 2e-9 → 2e-9 (+0) | 0.00056539 → 0.0039999 (+0.0034345) | 1.0011e-9 → 1.0069e-9 (+5.77e-12) | 2e-9 → 2e-9 (+0) | 0.00056539 → 0.0034489 (+0.0028835) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 1.0016e-9 → 1.0077e-9 (+6.14e-12) | 2e-9 → 2e-9 (+0) | 0.00078055 → 0.0038485 (+0.0030679) | 1.0016e-9 → 1.0069e-9 (+5.35e-12) | 2e-9 → 2e-9 (+0) | 0.00078055 → 0.0034543 (+0.0026737) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/27C` | 1.0024e-9 → 1.0089e-9 (+6.45e-12) | 2e-9 → 2e-9 (+0) | 0.0011989 → 0.0044245 (+0.0032256) | 1.0024e-9 → 1.008e-9 (+5.62e-12) | 2e-9 → 2e-9 (+0) | 0.0011989 → 0.0040083 (+0.0028095) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/125C` | 1.0023e-9 → 1.0082e-9 (+5.88e-12) | 2e-9 → 2e-9 (+0) | 0.0011375 → 0.0040736 (+0.0029361) | 1.0023e-9 → 1.0073e-9 (+5.02e-12) | 2e-9 → 2e-9 (+0) | 0.0011375 → 0.0036427 (+0.0025052) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 1e-9 → 1.0058e-9 (+5.73e-12) | 2e-9 → 2e-9 (+0) | 1.8692e-5 → 0.0028867 (+0.0028681) | 1e-9 → 1.0051e-9 (+5.09e-12) | 2e-9 → 2e-9 (+0) | 1.8682e-5 → 0.0025675 (+0.0025488) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/27C` | 1.0008e-9 → 1.0069e-9 (+6.03e-12) | 2e-9 → 2e-9 (+0) | 0.00041291 → 0.0034294 (+0.0030165) | 1.0008e-9 → 1.0062e-9 (+5.34e-12) | 2e-9 → 2e-9 (+0) | 0.0004129 → 0.0030873 (+0.0026744) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/125C` | 1.0012e-9 → 1.007e-9 (+5.73e-12) | 2e-9 → 2e-9 (+0) | 0.00061807 → 0.0034828 (+0.0028647) | 1.0012e-9 → 1.0062e-9 (+5.01e-12) | 2e-9 → 2e-9 (+0) | 0.00061822 → 0.0031231 (+0.0025049) |

Each cell of a link leg's tables is `schematic → extracted (Δ)`, Δ the absolute difference in the column's unit, and **bold** marks a side that misses its own limit. A column with no limit (`—` in the summary) is a report-only measurement: both sides read `pass` whatever their value, so its number is an observation, never a verdict. The corner id names the family's supplies (`vdd_*`), which the grid sweeps together.
<!-- /delta-tables -->

#### Superseded link baseline (`records/20261213T064802Z/`, pre-DR-0040 stream `d44ff0ab…`; history)

<!-- delta-tables:layout/pex/records/20261213T064802Z -->
Source: `layout/pex/records/20261213T064802Z/` (`channel_eye.pex.report.json`, `clock_path.pex.report.json`), klt 0.10.0, input `d44ff0ab…`. Derived from the record's `delta[]` by `python3 -I layout/pex/delta_tables.py layout/pex/records/20261213T064802Z`; CI fails when this block differs from what that prints.

### channel-eye link leg (`channel_eye`) summary

4410 delta rows over 45 corners: 4409 pass, 1 fail, 0 error on the extracted side; `schematic_failed` is 0.

| Row | Measurement | Limit | Pass | Fail | Error | Schematic min … max | Extracted min … max | Δ min … max | Binding corner (extracted) |
|---|---|---|---:|---:|---:|---|---|---|---|
| T-01 | `t01_dout_edges_a` | — | 45 | 0 | 0 | 57 … 57 | 31 … 57 | -45.614 … +0 | — |
| T-01 | `t01_dout_edges_b` | — | 45 | 0 | 0 | 57 … 57 | 31 … 57 | -45.614 … +0 | — |
| T-01 | `t01_bit_err_ph00` | — | 45 | 0 | 0 | 0 … 64 | 0 … 64 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph01` | — | 45 | 0 | 0 | 0 … 64 | 0 … 64 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph02` | — | 45 | 0 | 0 | 0 … 64 | 0 … 64 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph03` | — | 45 | 0 | 0 | 0 … 0 | 0 … 64 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph04` | — | 45 | 0 | 0 | 0 … 0 | 0 … 64 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph05` | — | 45 | 0 | 0 | 0 … 64 | 0 … 64 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph06` | — | 45 | 0 | 0 | 0 … 64 | 0 … 64 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph07` | — | 45 | 0 | 0 | 0 … 128 | 0 … 64 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph08` | — | 45 | 0 | 0 | 0 … 128 | 0 … 64 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph09` | — | 45 | 0 | 0 | 0 … 128 | 0 … 128 | -100 … +100 | — |
| T-01 | `t01_bit_err_ph10` | — | 45 | 0 | 0 | 0 … 128 | 0 … 128 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph11` | — | 45 | 0 | 0 | 64 … 128 | 0 … 128 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph12` | — | 45 | 0 | 0 | 64 … 128 | 32 … 128 | -50 … +0 | — |
| T-01 | `t01_bit_err_ph13` | — | 45 | 0 | 0 | 64 … 128 | 64 … 128 | -50 … +0 | — |
| T-01 | `t01_bit_err_ph14` | — | 45 | 0 | 0 | 64 … 128 | 64 … 128 | -50 … +0 | — |
| T-01 | `t01_bit_err_ph15` | — | 45 | 0 | 0 | 64 … 128 | 64 … 128 | -50 … +0 | — |
| T-01 | `t01_bit_err_ph16` | — | 45 | 0 | 0 | 64 … 128 | 64 … 128 | -50 … +0 | — |
| T-01 | `t01_bit_err_ph17` | — | 45 | 0 | 0 | 64 … 128 | 64 … 128 | -50 … +0 | — |
| T-01 | `t01_bit_err_ph18` | — | 45 | 0 | 0 | 64 … 128 | 64 … 128 | -50 … +0 | — |
| T-01 | `t01_bit_err_ph19` | — | 45 | 0 | 0 | 64 … 128 | 64 … 128 | -50 … +0 | — |
| T-01 | `t01_bit_errors` | ≤ 0 count | 44 | 1 | 0 | 0 … 0 | 0 … 32 | +0 … +0 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (**32** count) |
| T-01 | `t01_open_phases` | — | 45 | 0 | 0 | 5 … 11 | 0 … 11 | -100 … +33.333 | — |
| T-01 | `t01_samples_compared` | 2539.5 – 2540.5 count | 45 | 0 | 0 | 2540 … 2540 | 2540 … 2540 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (2540 count) |
| T-09 | `t09_over_a` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0070447 … 0.015445 | 0.010381 … 0.01708 | +4.242 … +47.358 | mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.01708 ratio) |
| T-09 | `t09_under_a` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0082724 … 0.018963 | 0.010474 … 0.019648 | +1.871 … +26.616 | mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.019648 ratio) |
| T-09 | `t09_longest_over_a` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_longest_under_a` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_over_b` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.007031 … 0.014985 | 0.010342 … 0.016867 | +3.669 … +47.095 | mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.016867 ratio) |
| T-09 | `t09_under_b` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0082727 … 0.018963 | 0.010474 … 0.019656 | +1.907 … +26.611 | mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.019656 ratio) |
| T-09 | `t09_longest_over_b` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_longest_under_b` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_over_c` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0069293 … 0.014851 | 0.010152 … 0.016802 | +3.937 … +46.513 | mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.016802 ratio) |
| T-09 | `t09_under_c` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0082727 … 0.018956 | 0.0105 … 0.019655 | +0.729 … +26.918 | mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.019655 ratio) |
| T-09 | `t09_longest_over_c` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_longest_under_c` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_over_cb` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0070447 … 0.015445 | 0.01042 … 0.017174 | +5.702 … +47.92 | mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.017174 ratio) |
| T-09 | `t09_under_cb` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0082685 … 0.018956 | 0.010486 … 0.019614 | +0.501 … +26.814 | mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.019614 ratio) |
| T-09 | `t09_longest_over_cb` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_longest_under_cb` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-15 | `t15_ar_bf_long` | -6e-11 – 6e-11 s | 45 | 0 | 0 | -8.7069e-12 … 9.6483e-12 | -5.2479e-12 … 1.4808e-11 | +12.467 … +1338.04 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (1.4808e-11 s) |
| T-15 | `t15_ar_bf_short` | -6e-11 – 6e-11 s | 45 | 0 | 0 | -9.2063e-12 … 9.0288e-12 | -5.7693e-12 … 1.3408e-11 | +9.459 … +52227.4 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (1.3408e-11 s) |
| T-15 | `t15_af_br_long` | -6e-11 – 6e-11 s | 45 | 0 | 0 | -9.6957e-12 … 8.6678e-12 | -1.4908e-11 … 5.2073e-12 | -1150.59 … -12.717 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (-1.4908e-11 s) |
| T-15 | `t15_af_br_short` | -6e-11 – 6e-11 s | 45 | 0 | 0 | -9.0289e-12 … 9.2063e-12 | -1.3406e-11 … 5.7692e-12 | -52287.5 … -9.462 | mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C (-1.3406e-11 s) |
| T-16 | `t16_dr_cr_long` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.961e-10 … 5.0433e-10 | 4.9735e-10 … 5.0638e-10 | +0.059 … +0.794 | mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C (5.0638e-10 s) |
| T-16 | `t16_dr_cr_short` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.961e-10 … 5.0433e-10 | 4.9735e-10 … 5.0638e-10 | +0.058 … +0.793 | mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C (5.0638e-10 s) |
| T-16 | `t16_dr_cf_long` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.961e-10 … 5.0433e-10 | 4.9732e-10 … 5.0634e-10 | +0.056 … +0.786 | mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C (5.0634e-10 s) |
| T-16 | `t16_dr_cf_short` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.961e-10 … 5.0433e-10 | 4.9732e-10 … 5.0634e-10 | +0.055 … +0.785 | mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C (5.0634e-10 s) |
| T-16 | `t16_df_cr_long` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.9481e-10 … 5.0491e-10 | 4.9183e-10 … 5.027e-10 | -0.955 … -0.058 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (4.9183e-10 s) |
| T-16 | `t16_df_cr_short` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.953e-10 … 5.0531e-10 | 4.9294e-10 … 5.0311e-10 | -0.875 … -0.037 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (4.9294e-10 s) |
| T-16 | `t16_df_cf_long` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.9463e-10 … 5.0477e-10 | 4.914e-10 … 5.0253e-10 | -0.99 … -0.07 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (4.914e-10 s) |
| T-16 | `t16_df_cf_short` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.953e-10 … 5.0531e-10 | 4.9288e-10 … 5.0309e-10 | -0.888 … -0.041 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (4.9288e-10 s) |
| T-18 | `eye_win_00` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 4.7767e-5 … 0.015016 | -99.733 … +7026.7 | — |
| T-18 | `eye_win_01` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 4.7767e-5 … 0.015016 | -99.733 … +7026.7 | — |
| T-18 | `eye_win_02` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 4.7767e-5 … 0.015016 | -99.733 … +7026.7 | — |
| T-18 | `eye_win_03` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 4.7767e-5 … 0.015016 | -99.733 … +7026.7 | — |
| T-18 | `eye_win_04` | — | 45 | 0 | 0 | 3.4112e-5 … 0.35362 | 4.7767e-5 … 0.083831 | -99.964 … +7026.7 | — |
| T-18 | `eye_win_05` | — | 45 | 0 | 0 | 3.4112e-5 … 0.60013 | 6.074e-5 … 0.43073 | -99.97 … +7026.7 | — |
| T-18 | `eye_win_06` | — | 45 | 0 | 0 | 0.00067415 … 0.64939 | 6.074e-5 … 0.58468 | -99.62 … -9.965 | — |
| T-18 | `eye_win_07` | — | 45 | 0 | 0 | 0.19629 … 0.65819 | 6.074e-5 … 0.62895 | -99.972 … -4.443 | — |
| T-18 | `eye_win_08` | — | 45 | 0 | 0 | 0.36346 … 0.65966 | 0.15287 … 0.64825 | -58.021 … -1.73 | — |
| T-18 | `eye_win_09` | — | 45 | 0 | 0 | 0.46075 … 0.65987 | 0.30553 … 0.65519 | -33.688 … -0.709 | — |
| T-18 | `eye_win_10` | — | 45 | 0 | 0 | 0.50546 … 0.65996 | 0.40567 … 0.65779 | -19.743 … -0.329 | — |
| T-18 | `eye_win_11` | — | 45 | 0 | 0 | 0.52644 … 0.65997 | 0.4701 … 0.65874 | -10.701 … -0.188 | — |
| T-18 | `eye_win_12` | — | 45 | 0 | 0 | 0.53391 … 0.65999 | 0.5016 … 0.65874 | -6.053 … -0.189 | — |
| T-18 | `eye_win_13` | — | 45 | 0 | 0 | 0.53745 … 0.65921 | 0.52018 … 0.65891 | -3.215 … -0.039 | — |
| T-18 | `eye_win_14` | — | 45 | 0 | 0 | 0.53889 … 0.65921 | 0.52914 … 0.65899 | -1.808 … -0.025 | — |
| T-18 | `eye_win_15` | — | 45 | 0 | 0 | 0.41277 … 0.65114 | 0.534 … 0.65899 | -0.92 … +42.765 | — |
| T-18 | `eye_win_16` | — | 45 | 0 | 0 | 0.0002838 … 0.49725 | 0.011254 … 0.539 | -53.111 … +75134.7 | — |
| T-18 | `eye_win_17` | — | 45 | 0 | 0 | 0.00026164 … 0.25677 | 4.7767e-5 … 0.43517 | -99.733 … +22768.4 | — |
| T-18 | `eye_win_18` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 4.7767e-5 … 0.22734 | -99.733 … +32048.2 | — |
| T-18 | `eye_win_19` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 4.7767e-5 … 0.015016 | -99.733 … +7026.7 | — |
| T-18 | `eye_mx_01` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 4.7767e-5 … 0.015016 | -99.733 … +7026.7 | — |
| T-18 | `eye_mx_02` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 4.7767e-5 … 0.015016 | -99.733 … +7026.7 | — |
| T-18 | `eye_mx_03` | — | 45 | 0 | 0 | 3.4112e-5 … 0.032026 | 4.7767e-5 … 0.015016 | -99.733 … +7026.7 | — |
| T-18 | `eye_mx_04` | — | 45 | 0 | 0 | 3.4112e-5 … 0.35362 | 4.7767e-5 … 0.083831 | -99.964 … +7026.7 | — |
| T-18 | `eye_mx_05` | — | 45 | 0 | 0 | 3.4112e-5 … 0.60013 | 6.074e-5 … 0.43073 | -99.97 … +7026.7 | — |
| T-18 | `eye_mx_06` | — | 45 | 0 | 0 | 0.00067415 … 0.64939 | 6.074e-5 … 0.58468 | -99.62 … -9.965 | — |
| T-18 | `eye_mx_07` | — | 45 | 0 | 0 | 0.19629 … 0.65819 | 6.074e-5 … 0.62895 | -99.972 … -4.443 | — |
| T-18 | `eye_mx_08` | — | 45 | 0 | 0 | 0.36346 … 0.65966 | 0.15287 … 0.64825 | -58.021 … -1.73 | — |
| T-18 | `eye_mx_09` | — | 45 | 0 | 0 | 0.46075 … 0.65987 | 0.30553 … 0.65519 | -33.688 … -0.709 | — |
| T-18 | `eye_mx_10` | — | 45 | 0 | 0 | 0.50546 … 0.65996 | 0.40567 … 0.65779 | -19.743 … -0.329 | — |
| T-18 | `eye_mx_11` | — | 45 | 0 | 0 | 0.52644 … 0.65997 | 0.4701 … 0.65874 | -10.701 … -0.188 | — |
| T-18 | `eye_mx_12` | — | 45 | 0 | 0 | 0.53391 … 0.65999 | 0.5016 … 0.65874 | -6.053 … -0.189 | — |
| T-18 | `eye_mx_13` | — | 45 | 0 | 0 | 0.53745 … 0.65999 | 0.52018 … 0.65891 | -3.215 … -0.162 | — |
| T-18 | `eye_mx_14` | — | 45 | 0 | 0 | 0.53889 … 0.65999 | 0.52914 … 0.65899 | -1.808 … -0.149 | — |
| T-18 | `eye_mx_15` | — | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.534 … 0.65899 | -0.92 … -0.109 | — |
| T-18 | `eye_mx_16` | — | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53629 … 0.65899 | -0.494 … -0.109 | — |
| T-18 | `eye_mx_17` | — | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53629 … 0.65899 | -0.494 … -0.109 | — |
| T-18 | `eye_mx_18` | — | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53629 … 0.65899 | -0.494 … -0.109 | — |
| T-18 | `eye_h_best_v` | — | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53629 … 0.65899 | -0.494 … -0.109 | — |
| T-18 | `t18_eye_windows_open` | ≥ 1 count | 45 | 0 | 0 | 11 … 12 | 11 … 12 | -8.333 … +9.091 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (11 count) |
| T-18 | `t18_eye_height_ok_v` | ≥ 0.09 V | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53629 … 0.65899 | -0.494 … -0.109 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C (0.53629 V) |
| T-26 | `t26_energy_per_bit_simulated_j` | ≤ 1e-12 J | 45 | 0 | 0 | 3.8964e-13 … 7.0709e-13 | 4.4347e-13 … 7.8006e-13 | +10.32 … +13.817 | mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C (7.8006e-13 J) |
| T-26 | `e_lane_a_tx_j` | — | 45 | 0 | 0 | 3.6866e-11 … 6.1445e-11 | 4.2463e-11 … 6.8731e-11 | +11.857 … +15.182 | — |
| T-26 | `e_lane_a_rx_j` | — | 45 | 0 | 0 | 5.1307e-12 … 1.8405e-11 | 5.1976e-12 … 1.8808e-11 | +1.305 … +4.43 | — |
| T-26 | `e_clock_lane_j` | — | 45 | 0 | 0 | 1.4974e-10 … 2.4974e-10 | 1.7321e-10 … 2.8059e-10 | +12.353 … +15.67 | — |

### clock-path link leg (`clock_path`) summary

675 delta rows over 45 corners: 671 pass, 0 fail, 4 error on the extracted side; `schematic_failed` is 0.

| Row | Measurement | Limit | Pass | Fail | Error | Schematic min … max | Extracted min … max | Δ min … max | Binding corner (extracted) |
|---|---|---|---:|---:|---:|---|---|---|---|
| T-02 | `t02_dr_cr` | — | 44 | 0 | 1 | 4.0008e-10 … 5.0272e-10 | 3.6109e-10 … 5.6498e-10 | -9.744 … +22.062 | — |
| T-02 | `t02_df_cf` | — | 44 | 0 | 1 | -2.1368e-10 … 3.7002e-10 | -3.8695e-10 … 2.9039e-10 | -1456.88 … +0 | — |
| T-02 | `t02_cr_df` | — | 44 | 0 | 1 | 6.1819e-10 … 1.2006e-9 | 6.9782e-10 … 1.3813e-9 | +0 … +31.142 | — |
| T-02 | `t02_cf_dr` | — | 44 | 0 | 1 | 5.1038e-10 … 6.0686e-10 | 4.4062e-10 … 6.4056e-10 | -19.631 … +5.838 | — |
| T-04 | `t04_xlevel_pin_r_v` | — | 45 | 0 | 0 | -0.045709 … 0.034627 | -0.031613 … 0.047234 | +22.143 … +38535.2 | — |
| T-04 | `t04_xlevel_pin_f_v` | — | 45 | 0 | 0 | -0.045709 … 0.034627 | -0.029202 … 0.049361 | +27.601 … +43371.3 | — |
| T-04 | `t04_xlevel_out_r_v` | — | 45 | 0 | 0 | -0.34773 … -0.065428 | -0.29397 … 0.019325 | +10.17 … +129.536 | — |
| T-04 | `t04_xlevel_out_f_v` | — | 45 | 0 | 0 | -0.34773 … -0.065428 | -0.28292 … 0.037868 | +14.834 … +157.877 | — |
| T-04 | `t04_latency_s` | — | 45 | 0 | 0 | 1.7915e-10 … 4.0299e-10 | 2.1647e-10 … 4.9249e-10 | +20.038 … +22.207 | — |
| T-17 | `t17_hi_c` | — | 45 | 0 | 0 | 9.9171e-10 … 1.0062e-9 | 9.9535e-10 … 1.0143e-9 | +0.133 … +0.954 | — |
| T-17 | `t17_per_c` | — | 45 | 0 | 0 | 2e-9 … 2e-9 | 2e-9 … 2e-9 | +0 … +0 | — |
| T-17 | `t17_dcd_c` | -0.03 – 0.03 ratio | 45 | 0 | 0 | -0.0041434 … 0.0030919 | -0.0023232 … 0.0071405 | +26.751 … +14818.4 | mos_ss/vdd_rx=1.080_vdd_tx=1.080V/27C (0.0071405 ratio) |
| T-17 | `t17_hi_cb` | — | 45 | 0 | 0 | 9.9171e-10 … 1.0062e-9 | 9.9469e-10 … 1.0132e-9 | +0.09 … +0.851 | — |
| T-17 | `t17_per_cb` | — | 45 | 0 | 0 | 2e-9 … 2e-9 | 2e-9 … 2e-9 | +0 … +0 | — |
| T-17 | `t17_dcd_cb` | -0.03 – 0.03 ratio | 45 | 0 | 0 | -0.0041434 … 0.0030919 | -0.0026536 … 0.0066247 | +16.333 … +13342.5 | mos_ss/vdd_rx=1.080_vdd_tx=1.080V/27C (0.0066247 ratio) |

### channel-eye link leg: T-01, columns 1–12 of 25

| Corner | `t01_dout_edges_a` (count) | `t01_dout_edges_b` (count) | `t01_bit_err_ph00` (count) | `t01_bit_err_ph01` (count) | `t01_bit_err_ph02` (count) | `t01_bit_err_ph03` (count) | `t01_bit_err_ph04` (count) | `t01_bit_err_ph05` (count) | `t01_bit_err_ph06` (count) | `t01_bit_err_ph07` (count) | `t01_bit_err_ph08` (count) | `t01_bit_err_ph09` (count) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) | 128 → 64 (+-64) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 57 → 31 (+-26) | 57 → 31 (+-26) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 32 → 64 (+32) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 32 (+32) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) | 128 → 64 (+-64) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 128 → 64 (+-64) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 64 (+64) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 32 (+-32) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 64 (+64) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 32 → 0 (+-32) | 64 → 0 (+-64) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 64 → 64 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 0 (+-64) | 128 → 64 (+-64) |

### channel-eye link leg: T-01, columns 13–24 of 25

| Corner | `t01_bit_err_ph10` (count) | `t01_bit_err_ph11` (count) | `t01_bit_err_ph12` (count) | `t01_bit_err_ph13` (count) | `t01_bit_err_ph14` (count) | `t01_bit_err_ph15` (count) | `t01_bit_err_ph16` (count) | `t01_bit_err_ph17` (count) | `t01_bit_err_ph18` (count) | `t01_bit_err_ph19` (count) | `t01_bit_errors` (count) | `t01_open_phases` (count) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 10 (+1) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 11 (+2) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 7 (+1) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 8 (+2) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 64 → 64 (+0) | 64 → 32 (+-32) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 0 → **32** (+32) | 6 → 0 (+-6) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 64 → 0 (+-64) | 64 → 32 (+-32) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 0 → 0 (+0) | 10 → 4 (+-6) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0 → 0 (+0) | 64 → 0 (+-64) | 64 → 32 (+-32) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 0 → 0 (+0) | 11 → 9 (+-2) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 0 → 0 (+0) | 8 → 9 (+1) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 112 → 64 (+-48) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 11 (+2) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 7 (+1) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 8 (+2) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 5 → 6 (+1) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 7 (+1) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 8 (+2) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 0 → 0 (+0) | 8 → 6 (+-2) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 0 → 0 (+0) | 8 → 9 (+1) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 64 → 0 (+-64) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 11 (+2) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 7 (+1) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 8 (+2) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 64 → 64 (+0) | 64 → 64 (+0) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 112 (+-16) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 64 → 0 (+-64) | 64 → 64 (+0) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 11 (+2) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 64 → 0 (+-64) | 64 → 32 (+-32) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 124 (+-4) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 11 (+2) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 120 (+-8) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 7 (+1) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |

### channel-eye link leg: T-01, columns 25–25 of 25

| Corner | `t01_samples_compared` (count) |
|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 2540 → 2540 (+0) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 2540 → 2540 (+0) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 2540 → 2540 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 2540 → 2540 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 2540 → 2540 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 2540 → 2540 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 2540 → 2540 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 2540 → 2540 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 2540 → 2540 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 2540 → 2540 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 2540 → 2540 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 2540 → 2540 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 2540 → 2540 (+0) |

### channel-eye link leg: T-09, columns 1–12 of 16

| Corner | `t09_over_a` (ratio) | `t09_under_a` (ratio) | `t09_longest_over_a` (s) | `t09_longest_under_a` (s) | `t09_over_b` (ratio) | `t09_under_b` (ratio) | `t09_longest_over_b` (s) | `t09_longest_under_b` (s) | `t09_over_c` (ratio) | `t09_under_c` (ratio) | `t09_longest_over_c` (s) | `t09_longest_under_c` (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.015081 → 0.016122 (+0.0010413) | 0.017332 → 0.01771 (+0.00037752) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014685 → 0.015717 (+0.0010317) | 0.017332 → 0.01771 (+0.00037745) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014536 → 0.015648 (+0.0011114) | 0.017333 → 0.017644 (+0.00031085) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.014088 → 0.015192 (+0.0011033) | 0.016009 → 0.016555 (+0.00054601) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013626 → 0.015077 (+0.0014512) | 0.016009 → 0.016556 (+0.00054682) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013508 → 0.015003 (+0.0014952) | 0.016001 → 0.016513 (+0.0005121) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.012087 → 0.014255 (+0.0021683) | 0.013048 → 0.014351 (+0.0013032) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011955 → 0.014091 (+0.002136) | 0.013048 → 0.014351 (+0.0013032) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011724 → 0.013901 (+0.0021773) | 0.013041 → 0.014264 (+0.0012224) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013552 → 0.01658 (+0.0030282) | 0.01573 → 0.017981 (+0.0022517) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012908 → 0.016045 (+0.0031373) | 0.01573 → 0.017981 (+0.0022517) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012775 → 0.015847 (+0.0030715) | 0.01573 → 0.018008 (+0.0022782) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012523 → 0.015565 (+0.0030416) | 0.014017 → 0.016227 (+0.0022099) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01208 → 0.014925 (+0.0028447) | 0.014017 → 0.016227 (+0.0022099) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011837 → 0.014755 (+0.0029185) | 0.014017 → 0.016257 (+0.0022396) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010622 → 0.01355 (+0.002928) | 0.011422 → 0.013377 (+0.0019553) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010459 → 0.013252 (+0.002793) | 0.011422 → 0.013377 (+0.0019553) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010171 → 0.012991 (+0.0028203) | 0.011419 → 0.013366 (+0.0019472) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011501 → 0.01527 (+0.003769) | 0.012937 → 0.016091 (+0.0031543) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010991 → 0.014329 (+0.003338) | 0.01296 → 0.016091 (+0.0031305) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010905 → 0.014195 (+0.00329) | 0.01296 → 0.016232 (+0.0032716) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010712 → 0.014166 (+0.0034542) | 0.011969 → 0.014393 (+0.0024238) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010447 → 0.013595 (+0.0031482) | 0.011983 → 0.014393 (+0.0024103) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010255 → 0.013434 (+0.0031791) | 0.011983 → 0.014547 (+0.0025644) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0091259 → 0.012329 (+0.0032031) | 0.010072 → 0.012169 (+0.0020976) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0090663 → 0.012039 (+0.002973) | 0.010072 → 0.012169 (+0.0020975) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0089341 → 0.011808 (+0.0028744) | 0.010073 → 0.012286 (+0.0022134) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.01446 → 0.015912 (+0.0014521) | 0.017033 → 0.017979 (+0.00094551) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013909 → 0.015074 (+0.0011649) | 0.017033 → 0.017979 (+0.00094527) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013818 → 0.01501 (+0.0011915) | 0.017033 → 0.017959 (+0.00092599) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.013433 → 0.014589 (+0.0011566) | 0.015244 → 0.015969 (+0.00072496) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01319 → 0.014063 (+0.00087242) | 0.015244 → 0.015969 (+0.00072496) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01314 → 0.01404 (+0.00090006) | 0.015237 → 0.015832 (+0.00059459) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.01272 → 0.01326 (+0.00053956) | 0.013423 → 0.013674 (+0.00025109) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012601 → 0.013063 (+0.00046237) | 0.013423 → 0.013679 (+0.00025596) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012456 → 0.012946 (+0.00049044) | 0.013423 → 0.013521 (+9.788e-5) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.014885 → 0.016134 (+0.0012492) | 0.016614 → 0.017348 (+0.00073392) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014176 → 0.015808 (+0.0016321) | 0.016614 → 0.017348 (+0.00073392) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014102 → 0.015778 (+0.0016763) | 0.016607 → 0.017294 (+0.00068659) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.013937 → 0.015207 (+0.0012693) | 0.015002 → 0.016147 (+0.001145) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013436 → 0.015001 (+0.0015654) | 0.015002 → 0.016154 (+0.0011519) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013321 → 0.014943 (+0.0016223) | 0.014996 → 0.016125 (+0.0011284) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.012329 → 0.014113 (+0.0017836) | 0.012952 → 0.01423 (+0.0012786) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011935 → 0.014028 (+0.0020929) | 0.012952 → 0.01423 (+0.0012786) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011734 → 0.013988 (+0.0022539) | 0.012945 → 0.014143 (+0.0011975) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.013123 → 0.016487 (+0.0033642) | 0.014334 → 0.01683 (+0.0024961) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012655 → 0.015815 (+0.0031598) | 0.014334 → 0.01683 (+0.0024961) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012516 → 0.01561 (+0.0030946) | 0.01434 → 0.016833 (+0.0024926) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.012429 → 0.015587 (+0.003158) | 0.013025 → 0.015491 (+0.0024655) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01199 → 0.014988 (+0.0029987) | 0.013025 → 0.015491 (+0.0024655) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011807 → 0.014732 (+0.0029251) | 0.013023 → 0.015497 (+0.0024743) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.010887 → 0.013783 (+0.002896) | 0.011426 → 0.013492 (+0.0020654) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010514 → 0.013573 (+0.0030583) | 0.011426 → 0.013492 (+0.0020654) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01039 → 0.013359 (+0.0029681) | 0.011422 → 0.013459 (+0.0020374) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.013689 → 0.016669 (+0.0029802) | 0.016726 → 0.018187 (+0.001461) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013011 → 0.016177 (+0.0031661) | 0.016726 → 0.018187 (+0.001461) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012869 → 0.015952 (+0.0030831) | 0.016719 → 0.018247 (+0.0015288) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.012362 → 0.015239 (+0.0028766) | 0.01463 → 0.016468 (+0.0018386) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011944 → 0.01498 (+0.003036) | 0.01463 → 0.016468 (+0.0018386) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0116 → 0.014787 (+0.0031877) | 0.01463 → 0.016527 (+0.0018965) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.009858 → 0.012957 (+0.0030988) | 0.010889 → 0.012884 (+0.001995) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0098323 → 0.012865 (+0.0030325) | 0.010889 → 0.012884 (+0.001995) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0096743 → 0.012512 (+0.0028376) | 0.010884 → 0.012897 (+0.0020134) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.011138 → 0.014948 (+0.0038098) | 0.013817 → 0.016699 (+0.0028823) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010938 → 0.014345 (+0.0034074) | 0.013859 → 0.016699 (+0.0028404) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010796 → 0.014192 (+0.0033956) | 0.013859 → 0.01675 (+0.0028912) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.010406 → 0.013794 (+0.0033882) | 0.012349 → 0.014689 (+0.0023392) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0099857 → 0.013397 (+0.0034115) | 0.01236 → 0.014689 (+0.0023283) | 0 → 0 (+0) | 0 → 0 (+0) | 0.009628 → 0.013082 (+0.0034541) | 0.01236 → 0.014779 (+0.0024187) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.0083841 → 0.011603 (+0.0032185) | 0.0096071 → 0.011496 (+0.0018892) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0083315 → 0.011516 (+0.0031848) | 0.0096071 → 0.011496 (+0.0018892) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0080318 → 0.011156 (+0.0031241) | 0.0096076 → 0.011644 (+0.0020363) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.0095285 → 0.013114 (+0.0035859) | 0.011737 → 0.014406 (+0.0026693) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0088238 → 0.012651 (+0.0038268) | 0.011737 → 0.014421 (+0.0026836) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0087985 → 0.012526 (+0.003728) | 0.011738 → 0.014425 (+0.0026869) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.0085801 → 0.012215 (+0.0036352) | 0.010609 → 0.013176 (+0.0025665) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0084606 → 0.011979 (+0.003518) | 0.010609 → 0.013176 (+0.0025665) | 0 → 0 (+0) | 0 → 0 (+0) | 0.00832 → 0.011742 (+0.0034216) | 0.01061 → 0.013175 (+0.0025656) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0070447 → 0.010381 (+0.0033362) | 0.0082724 → 0.010474 (+0.0022017) | 0 → 0 (+0) | 0 → 0 (+0) | 0.007031 → 0.010342 (+0.0033113) | 0.0082727 → 0.010474 (+0.0022014) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0069293 → 0.010152 (+0.003223) | 0.0082727 → 0.0105 (+0.0022268) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.015445 → 0.01708 (+0.001635) | 0.015617 → 0.016032 (+0.00041512) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014985 → 0.016867 (+0.0018826) | 0.015617 → 0.016032 (+0.00041512) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014851 → 0.016802 (+0.0019502) | 0.015617 → 0.015915 (+0.00029808) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.014407 → 0.016295 (+0.001888) | 0.014475 → 0.014908 (+0.00043298) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013941 → 0.016152 (+0.0022115) | 0.014475 → 0.014908 (+0.00043298) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01363 → 0.016109 (+0.0024783) | 0.014467 → 0.014754 (+0.0002872) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.012081 → 0.015007 (+0.0029253) | 0.01173 → 0.012797 (+0.0010673) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012 → 0.014912 (+0.0029116) | 0.01173 → 0.012797 (+0.0010673) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011825 → 0.01476 (+0.0029346) | 0.011723 → 0.012622 (+0.00089922) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013483 → 0.016839 (+0.0033565) | 0.01441 → 0.016408 (+0.0019974) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012657 → 0.016408 (+0.003752) | 0.01441 → 0.016408 (+0.0019974) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012446 → 0.016262 (+0.0038157) | 0.014404 → 0.016394 (+0.0019903) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012236 → 0.015886 (+0.0036499) | 0.012982 → 0.014852 (+0.0018703) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011986 → 0.015436 (+0.0034498) | 0.012982 → 0.014852 (+0.0018703) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011807 → 0.015155 (+0.0033487) | 0.012982 → 0.014838 (+0.0018552) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010565 → 0.013898 (+0.0033324) | 0.010318 → 0.012057 (+0.0017392) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010488 → 0.013743 (+0.0032545) | 0.010318 → 0.012057 (+0.0017392) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010302 → 0.013402 (+0.0031005) | 0.010314 → 0.012022 (+0.0017079) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011478 → 0.015305 (+0.0038268) | 0.011926 → 0.014863 (+0.002937) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010736 → 0.014678 (+0.0039425) | 0.012015 → 0.014863 (+0.0028479) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010501 → 0.01445 (+0.003949) | 0.012015 → 0.014987 (+0.0029723) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010387 → 0.014359 (+0.0039725) | 0.01103 → 0.013369 (+0.0023384) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010183 → 0.013792 (+0.0036094) | 0.01103 → 0.013369 (+0.0023384) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010082 → 0.01351 (+0.0034284) | 0.011021 → 0.013474 (+0.0024535) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0091568 → 0.012649 (+0.0034919) | 0.0089846 → 0.010928 (+0.0019433) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0090312 → 0.012514 (+0.0034827) | 0.0089846 → 0.010928 (+0.0019433) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0087549 → 0.012198 (+0.0034429) | 0.0089858 → 0.010988 (+0.0020019) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.014404 → 0.015335 (+0.00093148) | 0.018963 → 0.019648 (+0.00068538) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013969 → 0.014753 (+0.0007844) | 0.018963 → 0.019656 (+0.00069314) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013922 → 0.014663 (+0.00074127) | 0.018956 → 0.019655 (+0.00069955) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.013544 → 0.014293 (+0.00074903) | 0.017453 → 0.018324 (+0.00087021) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01328 → 0.013964 (+0.00068423) | 0.017453 → 0.018329 (+0.0008758) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013143 → 0.013881 (+0.00073791) | 0.017446 → 0.01833 (+0.00088443) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.011956 → 0.013237 (+0.0012814) | 0.014359 → 0.015937 (+0.0015777) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011724 → 0.013165 (+0.001441) | 0.014359 → 0.015937 (+0.0015777) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011445 → 0.013151 (+0.001706) | 0.014352 → 0.015904 (+0.0015513) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013601 → 0.016075 (+0.0024736) | 0.016973 → 0.019513 (+0.0025394) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01299 → 0.015412 (+0.0024221) | 0.016973 → 0.019513 (+0.0025394) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012805 → 0.015326 (+0.0025206) | 0.016974 → 0.019624 (+0.0026506) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012632 → 0.015003 (+0.0023708) | 0.015109 → 0.017785 (+0.0026752) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01192 → 0.014589 (+0.0026694) | 0.015109 → 0.017785 (+0.0026752) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011609 → 0.014415 (+0.0028063) | 0.015106 → 0.017886 (+0.0027798) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010586 → 0.013094 (+0.0025081) | 0.012548 → 0.014845 (+0.0022974) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010266 → 0.012881 (+0.0026152) | 0.012548 → 0.014845 (+0.0022974) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0098863 → 0.012633 (+0.002747) | 0.012544 → 0.014879 (+0.0023346) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011743 → 0.015022 (+0.0032795) | 0.014021 → 0.017235 (+0.0032142) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011059 → 0.014312 (+0.0032534) | 0.014021 → 0.017235 (+0.0032142) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010853 → 0.014159 (+0.0033058) | 0.01401 → 0.017237 (+0.0032263) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010922 → 0.013942 (+0.0030208) | 0.0128 → 0.015756 (+0.0029551) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010194 → 0.013455 (+0.0032616) | 0.0128 → 0.015756 (+0.0029551) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0099598 → 0.013216 (+0.003256) | 0.012786 → 0.015798 (+0.0030121) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0092319 → 0.011937 (+0.0027048) | 0.011182 → 0.013462 (+0.00228) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0090522 → 0.011758 (+0.0027062) | 0.011182 → 0.013462 (+0.00228) | 0 → 0 (+0) | 0 → 0 (+0) | 0.008812 → 0.011523 (+0.0027109) | 0.011182 → 0.013603 (+0.0024209) | 0 → 0 (+0) | 0 → 0 (+0) |

### channel-eye link leg: T-09, columns 13–16 of 16

| Corner | `t09_over_cb` (ratio) | `t09_under_cb` (ratio) | `t09_longest_over_cb` (s) | `t09_longest_under_cb` (s) |
|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.015081 → 0.01618 (+0.0010985) | 0.017333 → 0.017618 (+0.00028541) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.014088 → 0.015248 (+0.0011592) | 0.016001 → 0.016475 (+0.0004739) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.012087 → 0.014344 (+0.0022571) | 0.013041 → 0.014216 (+0.001175) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013552 → 0.016606 (+0.0030537) | 0.01573 → 0.017986 (+0.0022561) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012523 → 0.015593 (+0.00307) | 0.014017 → 0.016245 (+0.0022273) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010622 → 0.013608 (+0.0029858) | 0.011419 → 0.013352 (+0.0019334) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011501 → 0.015295 (+0.0037943) | 0.01293 → 0.016207 (+0.0032776) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010712 → 0.014193 (+0.003481) | 0.011954 → 0.014542 (+0.0025876) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0091259 → 0.012376 (+0.0032502) | 0.010073 → 0.012268 (+0.0021949) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.01446 → 0.016048 (+0.0015882) | 0.017033 → 0.017908 (+0.00087471) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.013433 → 0.014731 (+0.0012987) | 0.015237 → 0.015816 (+0.00057913) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.01272 → 0.013453 (+0.00073274) | 0.013423 → 0.01349 (+6.728e-5) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.014885 → 0.016178 (+0.0012927) | 0.016607 → 0.017269 (+0.00066187) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.013937 → 0.015258 (+0.0013206) | 0.014996 → 0.016092 (+0.0010953) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.012329 → 0.014207 (+0.0018777) | 0.012945 → 0.014092 (+0.001147) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.013123 → 0.016506 (+0.0033835) | 0.01434 → 0.016801 (+0.0024612) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.012429 → 0.015611 (+0.0031816) | 0.013023 → 0.015486 (+0.0024629) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.010887 → 0.013841 (+0.0029539) | 0.011422 → 0.013437 (+0.0020147) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.013689 → 0.016709 (+0.0030207) | 0.016719 → 0.018226 (+0.0015074) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.012362 → 0.015282 (+0.0029195) | 0.01463 → 0.01649 (+0.00186) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.009858 → 0.013033 (+0.0031754) | 0.010884 → 0.012883 (+0.0019992) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.011138 → 0.014981 (+0.0038426) | 0.013801 → 0.01673 (+0.0029293) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.010406 → 0.013831 (+0.0034251) | 0.012339 → 0.014742 (+0.0024028) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.0083841 → 0.011656 (+0.0032724) | 0.0096076 → 0.011637 (+0.0020291) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.0095285 → 0.013141 (+0.0036128) | 0.011738 → 0.014383 (+0.0026453) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.0085801 → 0.012243 (+0.0036628) | 0.01061 → 0.013156 (+0.0025466) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0070447 → 0.01042 (+0.0033758) | 0.0082685 → 0.010486 (+0.0022171) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.015445 → 0.017174 (+0.0017294) | 0.015617 → 0.015899 (+0.00028213) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.014407 → 0.01639 (+0.0019832) | 0.014467 → 0.014736 (+0.00026882) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.012081 → 0.015149 (+0.0030681) | 0.011723 → 0.012594 (+0.00087137) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013483 → 0.016877 (+0.0033946) | 0.014404 → 0.016378 (+0.001974) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012236 → 0.015939 (+0.0037024) | 0.012982 → 0.014804 (+0.0018218) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010565 → 0.013979 (+0.0034134) | 0.010314 → 0.011993 (+0.0016793) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011478 → 0.015338 (+0.0038595) | 0.011929 → 0.014975 (+0.0030468) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010387 → 0.014397 (+0.0040107) | 0.011021 → 0.01345 (+0.0024296) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0091568 → 0.012705 (+0.0035483) | 0.0089858 → 0.010972 (+0.0019865) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.014404 → 0.015363 (+0.00095946) | 0.018956 → 0.019614 (+0.00065803) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.013544 → 0.014317 (+0.00077224) | 0.017446 → 0.01828 (+0.00083453) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.011956 → 0.013283 (+0.0013271) | 0.014352 → 0.015856 (+0.0015039) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013601 → 0.016092 (+0.0024907) | 0.016974 → 0.019594 (+0.0026203) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012632 → 0.015017 (+0.0023853) | 0.015106 → 0.017869 (+0.0027637) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010586 → 0.013124 (+0.0025376) | 0.012544 → 0.01487 (+0.0023257) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011743 → 0.015047 (+0.0033043) | 0.01401 → 0.017211 (+0.0032006) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010922 → 0.013964 (+0.0030424) | 0.012786 → 0.015786 (+0.0030001) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0092319 → 0.011971 (+0.0027389) | 0.011182 → 0.013582 (+0.0023994) | 0 → 0 (+0) | 0 → 0 (+0) |

### channel-eye link leg: T-15

| Corner | `t15_ar_bf_long` (s) | `t15_ar_bf_short` (s) | `t15_af_br_long` (s) | `t15_af_br_short` (s) |
|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | -5.8764e-13 → 4.2237e-12 (+4.8113e-12) | -1.2245e-12 → 3.3088e-12 (+4.5333e-12) | 5.3756e-13 → -4.2946e-12 (+-4.8322e-12) | 1.2245e-12 → -3.3095e-12 (+-4.534e-12) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 7.9178e-13 → 6.2359e-12 (+5.4441e-12) | 9.7611e-15 → 5.1077e-12 (+5.0979e-12) | -8.5262e-13 → -6.322e-12 (+-5.4694e-12) | -9.7515e-15 → -5.1085e-12 (+-5.0988e-12) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 8.7553e-13 → 5.2979e-12 (+4.4224e-12) | -4.631e-14 → 3.9363e-12 (+3.9826e-12) | -9.4078e-13 → -5.3944e-12 (+-4.4536e-12) | 4.6318e-14 → -3.9373e-12 (+-3.9837e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | -9.0498e-13 → 5.0349e-12 (+5.9399e-12) | -1.3353e-12 → 4.3687e-12 (+5.704e-12) | 8.711e-13 → -5.0861e-12 (+-5.9572e-12) | 1.3353e-12 → -4.3691e-12 (+-5.7044e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 1.2319e-12 → 6.4328e-12 (+5.2009e-12) | 7.0973e-13 → 5.6034e-12 (+4.8937e-12) | -1.2729e-12 → -6.4969e-12 (+-5.2241e-12) | -7.0973e-13 → -5.6038e-12 (+-4.8941e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 2.5655e-12 → 6.0132e-12 (+3.4477e-12) | 1.9375e-12 → 5.008e-12 (+3.0705e-12) | -2.6095e-12 → -6.0849e-12 (+-3.4754e-12) | -1.9375e-12 → -5.0085e-12 (+-3.071e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | -9.6514e-13 → 3.4279e-12 (+4.393e-12) | -1.2271e-12 → 2.9543e-12 (+4.1814e-12) | 9.4424e-13 → -3.4649e-12 (+-4.4091e-12) | 1.2271e-12 → -2.9545e-12 (+-4.1816e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 1.4721e-12 → 6.0108e-12 (+4.5387e-12) | 1.1562e-12 → 5.4429e-12 (+4.2868e-12) | -1.4969e-12 → -6.0548e-12 (+-4.5579e-12) | -1.1562e-12 → -5.4431e-12 (+-4.2869e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 3.6444e-12 → 7.0065e-12 (+3.3622e-12) | 3.2466e-12 → 6.2898e-12 (+3.0432e-12) | -3.6725e-12 → -7.058e-12 (+-3.3856e-12) | -3.2465e-12 → -6.2901e-12 (+-3.0436e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.0998e-12 → 1.2297e-11 (+8.1974e-12) | 3.3667e-12 → 1.1223e-11 (+7.8566e-12) | -4.1572e-12 → -1.2378e-11 (+-8.2209e-12) | -3.3666e-12 → -1.122e-11 (+-7.8531e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 6.1796e-12 → 1.4808e-11 (+8.628e-12) | 5.2652e-12 → 1.3408e-11 (+8.1423e-12) | -6.2506e-12 → -1.4908e-11 (+-8.6576e-12) | -5.2652e-12 → -1.3406e-11 (+-8.1412e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 6.4665e-12 → 1.3519e-11 (+7.0522e-12) | 5.3185e-12 → 1.177e-11 (+6.4517e-12) | -6.5532e-12 → -1.3642e-11 (+-7.0886e-12) | -5.3185e-12 → -1.1773e-11 (+-6.4545e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 7.1716e-12 → 1.2687e-11 (+5.5155e-12) | 6.6624e-12 → 1.1956e-11 (+5.2938e-12) | -7.2118e-12 → -1.2744e-11 (+-5.5322e-12) | -6.6624e-12 → -1.1957e-11 (+-5.2943e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 8.1907e-12 → 1.4342e-11 (+6.1516e-12) | 7.5297e-12 → 1.3406e-11 (+5.8762e-12) | -8.2424e-12 → -1.4414e-11 (+-6.1719e-12) | -7.5297e-12 → -1.3406e-11 (+-5.8768e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 7.9796e-12 → 1.3578e-11 (+5.5986e-12) | 7.1305e-12 → 1.2343e-11 (+5.2125e-12) | -8.044e-12 → -1.367e-11 (+-5.6262e-12) | -7.1304e-12 → -1.2344e-11 (+-5.2135e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 6.0129e-12 → 1.2797e-11 (+6.7841e-12) | 5.6468e-12 → 1.2244e-11 (+6.5975e-12) | -6.0419e-12 → -1.284e-11 (+-6.7983e-12) | -5.6472e-12 → -1.2244e-11 (+-6.5973e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 8.8907e-12 → 1.4071e-11 (+5.1802e-12) | 8.4244e-12 → 1.3348e-11 (+4.9232e-12) | -8.9287e-12 → -1.4127e-11 (+-5.1983e-12) | -8.4245e-12 → -1.3348e-11 (+-4.9234e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 9.6483e-12 → 1.3387e-11 (+3.7383e-12) | 9.0288e-12 → 1.2433e-11 (+3.4046e-12) | -9.6957e-12 → -1.3458e-11 (+-3.7624e-12) | -9.0289e-12 → -1.2434e-11 (+-3.4051e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | -8.7069e-12 → -4.2648e-12 (+4.4421e-12) | -9.2063e-12 → -5.0494e-12 (+4.1569e-12) | 8.6678e-12 → 4.2039e-12 (+-4.4639e-12) | 9.2063e-12 → 5.049e-12 (+-4.1573e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | -6.8423e-12 → -2.8669e-12 (+3.9754e-12) | -7.43e-12 → -3.8002e-12 (+3.6297e-12) | 6.7963e-12 → 2.7956e-12 (+-4.0006e-12) | 7.4299e-12 → 3.7998e-12 (+-3.6301e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | -4.9325e-12 → -2.8596e-12 (+2.0729e-12) | -5.474e-12 → -3.7959e-12 (+1.6781e-12) | 4.9073e-12 → 2.8088e-12 (+-2.0985e-12) | 5.4739e-12 → 3.7954e-12 (+-1.6784e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | -7.5869e-12 → -5.2479e-12 (+2.3389e-12) | -7.8574e-12 → -5.7693e-12 (+2.0881e-12) | 7.5656e-12 → 5.2073e-12 (+-2.3583e-12) | 7.8573e-12 → 5.7692e-12 (+-2.0882e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | -5.6367e-12 → -3.2444e-12 (+2.3923e-12) | -5.9789e-12 → -3.8679e-12 (+2.111e-12) | 5.6103e-12 → 3.1965e-12 (+-2.4137e-12) | 5.9788e-12 → 3.8677e-12 (+-2.1111e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | -4.0063e-12 → -1.7838e-12 (+2.2225e-12) | -4.3031e-12 → -2.4057e-12 (+1.8974e-12) | 3.9931e-12 → 1.7511e-12 (+-2.242e-12) | 4.3031e-12 → 2.4055e-12 (+-1.8976e-12) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | -5.0544e-12 → -4.4243e-12 (+6.3012e-13) | -5.2438e-12 → -4.7478e-12 (+4.9603e-13) | 5.0393e-12 → 4.3985e-12 (+-6.4084e-13) | 5.2438e-12 → 4.7477e-12 (+-4.9615e-13) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | -3.5215e-12 → -2.6458e-12 (+8.7572e-13) | -3.7523e-12 → -3.027e-12 (+7.2528e-13) | 3.5035e-12 → 2.6164e-12 (+-8.871e-13) | 3.7522e-12 → 3.0269e-12 (+-7.2533e-13) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | -2.4524e-12 → -1.0861e-12 (+1.3662e-12) | -2.6482e-12 → -1.4838e-12 (+1.1644e-12) | 2.4443e-12 → 1.0658e-12 (+-1.3785e-12) | 2.6483e-12 → 1.4838e-12 (+-1.1645e-12) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | -3.6534e-12 → -2.2122e-12 (+1.4413e-12) | -4.2693e-12 → -3.1686e-12 (+1.1007e-12) | 3.605e-12 → 2.1434e-12 (+-1.4616e-12) | 4.2693e-12 → 3.1688e-12 (+-1.1005e-12) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | -1.4795e-12 → 7.6356e-13 (+2.243e-12) | -2.2296e-12 → -3.3711e-13 (+1.8925e-12) | 1.4215e-12 → -8.4587e-13 (+-2.2674e-12) | 2.2296e-12 → 3.3628e-13 (+-1.8933e-12) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | -7.2568e-13 → 1.0989e-12 (+1.8246e-12) | -1.5471e-12 → -1.4475e-13 (+1.4023e-12) | 6.7426e-13 → -1.1799e-12 (+-1.8541e-12) | 1.5471e-12 → 1.439e-13 (+-1.4032e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | -2.7164e-12 → 1.4702e-12 (+4.1866e-12) | -3.1299e-12 → 8.2862e-13 (+3.9585e-12) | 2.6837e-12 → -1.5203e-12 (+-4.204e-12) | 3.1299e-12 → -8.289e-13 (+-3.9588e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 2.337e-13 → 3.3608e-12 (+3.127e-12) | -2.7728e-13 → 2.5707e-12 (+2.8479e-12) | -2.736e-13 → -3.4216e-12 (+-3.148e-12) | 2.7727e-13 → -2.571e-12 (+-2.8483e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 1.9624e-12 → 3.3529e-12 (+1.3904e-12) | 1.3956e-12 → 2.4383e-12 (+1.0427e-12) | -1.9978e-12 → -3.4124e-12 (+-1.4147e-12) | -1.3957e-12 → -2.4388e-12 (+-1.0431e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | -4.493e-12 → -3.9255e-13 (+4.1004e-12) | -4.7115e-12 → -8.2489e-13 (+3.8866e-12) | 4.4764e-12 → 3.5898e-13 (+-4.1174e-12) | 4.7115e-12 → 8.2477e-13 (+-3.8867e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | -1.1302e-12 → 3.1552e-12 (+4.2854e-12) | -1.4255e-12 → 2.6028e-12 (+4.0282e-12) | 1.1075e-12 → -3.1978e-12 (+-4.3053e-12) | 1.4255e-12 → -2.6029e-12 (+-4.0284e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 2.64e-12 → 4.9549e-12 (+2.3149e-12) | 2.2836e-12 → 4.2949e-12 (+2.0112e-12) | -2.6615e-12 → -4.9976e-12 (+-2.3361e-12) | -2.2837e-12 → -4.2951e-12 (+-2.0114e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 1.5407e-12 → 9.5803e-12 (+8.0396e-12) | 8.8275e-13 → 8.647e-12 (+7.7642e-12) | -1.5925e-12 → -9.6526e-12 (+-8.0601e-12) | -8.8276e-13 → -8.6477e-12 (+-7.7649e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 2.1779e-12 → 1.0523e-11 (+8.3454e-12) | 1.3616e-12 → 9.354e-12 (+7.9924e-12) | -2.2416e-12 → -1.0613e-11 (+-8.3712e-12) | -1.3616e-12 → -9.3549e-12 (+-7.9933e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 1.8147e-12 → 8.4223e-12 (+6.6076e-12) | 8.2378e-13 → 6.9636e-12 (+6.1398e-12) | -1.8888e-12 → -8.5297e-12 (+-6.6409e-12) | -8.2378e-13 → -6.9647e-12 (+-6.141e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 9.9129e-13 → 7.56e-12 (+6.5687e-12) | 5.5718e-13 → 6.8801e-12 (+6.3229e-12) | -1.0256e-12 → -7.6132e-12 (+-6.5876e-12) | -5.5719e-13 → -6.8805e-12 (+-6.3233e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 2.0131e-12 → 8.34e-12 (+6.3269e-12) | 1.4769e-12 → 7.4827e-12 (+6.0058e-12) | -2.0551e-12 → -8.4065e-12 (+-6.3513e-12) | -1.4769e-12 → -7.4832e-12 (+-6.0062e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 2.5673e-12 → 7.5595e-12 (+4.9922e-12) | 1.8943e-12 → 6.491e-12 (+4.5966e-12) | -2.618e-12 → -7.639e-12 (+-5.0209e-12) | -1.8943e-12 → -6.4911e-12 (+-4.5968e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 1.916e-12 → 6.4488e-12 (+4.5329e-12) | 1.641e-12 → 5.9724e-12 (+4.3314e-12) | -1.9377e-12 → -6.4861e-12 (+-4.5485e-12) | -1.641e-12 → -5.9726e-12 (+-4.3315e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 3.4493e-12 → 7.8414e-12 (+4.3921e-12) | 3.0864e-12 → 7.2595e-12 (+4.1732e-12) | -3.4773e-12 → -7.889e-12 (+-4.4117e-12) | -3.0865e-12 → -7.2596e-12 (+-4.1731e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 4.2305e-12 → 7.9304e-12 (+3.6998e-12) | 3.7948e-12 → 7.1629e-12 (+3.368e-12) | -4.2634e-12 → -7.9877e-12 (+-3.7243e-12) | -3.7947e-12 → -7.1633e-12 (+-3.3685e-12) |

### channel-eye link leg: T-16

| Corner | `t16_dr_cr_long` (s) | `t16_dr_cr_short` (s) | `t16_dr_cf_long` (s) | `t16_dr_cf_short` (s) | `t16_df_cr_long` (s) | `t16_df_cr_short` (s) | `t16_df_cf_long` (s) | `t16_df_cf_short` (s) |
|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.9942e-10 → 5.0152e-10 (+2.101e-12) | 4.9942e-10 → 5.0153e-10 (+2.104e-12) | 4.9942e-10 → 5.0147e-10 (+2.051e-12) | 4.9942e-10 → 5.0147e-10 (+2.051e-12) | 5.0015e-10 → 4.9749e-10 (+-2.653e-12) | 5.0065e-10 → 4.9822e-10 (+-2.431e-12) | 4.9996e-10 → 4.9718e-10 (+-2.781e-12) | 5.0065e-10 → 4.9817e-10 (+-2.483e-12) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 5e-10 → 5.0238e-10 (+2.378e-12) | 5e-10 → 5.0238e-10 (+2.379e-12) | 5e-10 → 5.0234e-10 (+2.332e-12) | 5e-10 → 5.0233e-10 (+2.329e-12) | 4.9938e-10 → 4.9638e-10 (+-2.997e-12) | 4.9999e-10 → 4.9728e-10 (+-2.719e-12) | 4.9915e-10 → 4.9601e-10 (+-3.137e-12) | 4.9999e-10 → 4.9723e-10 (+-2.769e-12) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.9998e-10 → 5.0179e-10 (+1.811e-12) | 4.9998e-10 → 5.0179e-10 (+1.816e-12) | 4.9998e-10 → 5.0174e-10 (+1.766e-12) | 4.9998e-10 → 5.0175e-10 (+1.767e-12) | 4.9928e-10 → 4.9676e-10 (+-2.524e-12) | 5.0003e-10 → 4.9786e-10 (+-2.168e-12) | 4.9904e-10 → 4.9635e-10 (+-2.687e-12) | 5.0003e-10 → 4.9781e-10 (+-2.216e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 4.9942e-10 → 5.0197e-10 (+2.544e-12) | 4.9942e-10 → 5.0197e-10 (+2.544e-12) | 4.9942e-10 → 5.0193e-10 (+2.508e-12) | 4.9942e-10 → 5.0193e-10 (+2.505e-12) | 5.0042e-10 → 4.9707e-10 (+-3.347e-12) | 5.0076e-10 → 4.976e-10 (+-3.161e-12) | 5.0029e-10 → 4.9684e-10 (+-3.449e-12) | 5.0076e-10 → 4.9756e-10 (+-3.199e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.0032e-10 → 5.0261e-10 (+2.287e-12) | 5.0033e-10 → 5.0261e-10 (+2.284e-12) | 5.0032e-10 → 5.0258e-10 (+2.254e-12) | 5.0033e-10 → 5.0257e-10 (+2.248e-12) | 4.992e-10 → 4.9635e-10 (+-2.85e-12) | 4.9962e-10 → 4.9701e-10 (+-2.61e-12) | 4.9905e-10 → 4.9608e-10 (+-2.971e-12) | 4.9962e-10 → 4.9697e-10 (+-2.646e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.0091e-10 → 5.0235e-10 (+1.44e-12) | 5.0091e-10 → 5.0235e-10 (+1.44e-12) | 5.0091e-10 → 5.0232e-10 (+1.406e-12) | 5.0091e-10 → 5.0231e-10 (+1.403e-12) | 4.9847e-10 → 4.9653e-10 (+-1.932e-12) | 4.9897e-10 → 4.9734e-10 (+-1.631e-12) | 4.983e-10 → 4.9623e-10 (+-2.069e-12) | 4.9897e-10 → 4.973e-10 (+-1.668e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 4.9943e-10 → 5.0131e-10 (+1.882e-12) | 4.9943e-10 → 5.0131e-10 (+1.881e-12) | 4.9943e-10 → 5.0128e-10 (+1.857e-12) | 4.9943e-10 → 5.0128e-10 (+1.856e-12) | 5.0045e-10 → 4.9798e-10 (+-2.468e-12) | 5.0065e-10 → 4.9835e-10 (+-2.301e-12) | 5.0037e-10 → 4.9782e-10 (+-2.552e-12) | 5.0065e-10 → 4.9833e-10 (+-2.326e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 5.0055e-10 → 5.0247e-10 (+1.926e-12) | 5.0055e-10 → 5.0247e-10 (+1.924e-12) | 5.0055e-10 → 5.0245e-10 (+1.904e-12) | 5.0055e-10 → 5.0245e-10 (+1.9e-12) | 4.9914e-10 → 4.9658e-10 (+-2.56e-12) | 4.9939e-10 → 4.9703e-10 (+-2.364e-12) | 4.9905e-10 → 4.964e-10 (+-2.653e-12) | 4.9939e-10 → 4.9701e-10 (+-2.387e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 5.015e-10 → 5.0297e-10 (+1.47e-12) | 5.015e-10 → 5.0297e-10 (+1.466e-12) | 5.015e-10 → 5.0294e-10 (+1.445e-12) | 5.015e-10 → 5.0294e-10 (+1.439e-12) | 4.9793e-10 → 4.961e-10 (+-1.828e-12) | 4.9825e-10 → 4.9668e-10 (+-1.578e-12) | 4.9782e-10 → 4.9588e-10 (+-1.94e-12) | 4.9825e-10 → 4.9665e-10 (+-1.605e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 5.0163e-10 → 5.0521e-10 (+3.577e-12) | 5.0163e-10 → 5.0521e-10 (+3.575e-12) | 5.0163e-10 → 5.0514e-10 (+3.512e-12) | 5.0163e-10 → 5.0514e-10 (+3.507e-12) | 4.9769e-10 → 4.9313e-10 (+-4.559e-12) | 4.9827e-10 → 4.9399e-10 (+-4.279e-12) | 4.9747e-10 → 4.9277e-10 (+-4.709e-12) | 4.9827e-10 → 4.9392e-10 (+-4.35e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 5.0256e-10 → 5.0636e-10 (+3.805e-12) | 5.0256e-10 → 5.0635e-10 (+3.79e-12) | 5.0256e-10 → 5.063e-10 (+3.745e-12) | 5.0256e-10 → 5.0629e-10 (+3.726e-12) | 4.9657e-10 → 4.9183e-10 (+-4.742e-12) | 4.973e-10 → 4.9294e-10 (+-4.351e-12) | 4.9631e-10 → 4.914e-10 (+-4.912e-12) | 4.973e-10 → 4.9288e-10 (+-4.417e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 5.0249e-10 → 5.0548e-10 (+2.986e-12) | 5.025e-10 → 5.0549e-10 (+2.992e-12) | 5.0249e-10 → 5.0542e-10 (+2.927e-12) | 5.025e-10 → 5.0542e-10 (+2.927e-12) | 4.9626e-10 → 4.923e-10 (+-3.967e-12) | 4.9718e-10 → 4.9371e-10 (+-3.462e-12) | 4.9594e-10 → 4.9178e-10 (+-4.161e-12) | 4.9718e-10 → 4.9365e-10 (+-3.524e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.0315e-10 → 5.0569e-10 (+2.54e-12) | 5.0315e-10 → 5.0569e-10 (+2.542e-12) | 5.0315e-10 → 5.0564e-10 (+2.495e-12) | 5.0315e-10 → 5.0564e-10 (+2.495e-12) | 4.9608e-10 → 4.9315e-10 (+-2.929e-12) | 4.9649e-10 → 4.9373e-10 (+-2.752e-12) | 4.9594e-10 → 4.929e-10 (+-3.036e-12) | 4.9649e-10 → 4.9369e-10 (+-2.799e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.0362e-10 → 5.0638e-10 (+2.756e-12) | 5.0362e-10 → 5.0638e-10 (+2.759e-12) | 5.0362e-10 → 5.0633e-10 (+2.712e-12) | 5.0362e-10 → 5.0634e-10 (+2.712e-12) | 4.9557e-10 → 4.9223e-10 (+-3.34e-12) | 4.9609e-10 → 4.9298e-10 (+-3.118e-12) | 4.9538e-10 → 4.9192e-10 (+-3.46e-12) | 4.9609e-10 → 4.9293e-10 (+-3.164e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.0338e-10 → 5.0571e-10 (+2.326e-12) | 5.0338e-10 → 5.0571e-10 (+2.329e-12) | 5.0338e-10 → 5.0567e-10 (+2.282e-12) | 5.0338e-10 → 5.0566e-10 (+2.281e-12) | 4.9558e-10 → 4.9238e-10 (+-3.196e-12) | 4.9625e-10 → 4.9337e-10 (+-2.884e-12) | 4.9534e-10 → 4.92e-10 (+-3.344e-12) | 4.9625e-10 → 4.9332e-10 (+-2.931e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 5.0242e-10 → 5.0561e-10 (+3.189e-12) | 5.0242e-10 → 5.0561e-10 (+3.187e-12) | 5.0242e-10 → 5.0558e-10 (+3.155e-12) | 5.0242e-10 → 5.0557e-10 (+3.152e-12) | 4.9649e-10 → 4.9293e-10 (+-3.556e-12) | 4.9677e-10 → 4.9336e-10 (+-3.41e-12) | 4.9638e-10 → 4.9274e-10 (+-3.643e-12) | 4.9677e-10 → 4.9333e-10 (+-3.446e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 5.0376e-10 → 5.0637e-10 (+2.615e-12) | 5.0376e-10 → 5.0637e-10 (+2.614e-12) | 5.0376e-10 → 5.0634e-10 (+2.582e-12) | 5.0376e-10 → 5.0634e-10 (+2.578e-12) | 4.9496e-10 → 4.9245e-10 (+-2.511e-12) | 4.9533e-10 → 4.9302e-10 (+-2.309e-12) | 4.9483e-10 → 4.9221e-10 (+-2.615e-12) | 4.9533e-10 → 4.9299e-10 (+-2.344e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 5.0433e-10 → 5.0593e-10 (+1.604e-12) | 5.0433e-10 → 5.0593e-10 (+1.602e-12) | 5.0433e-10 → 5.059e-10 (+1.569e-12) | 5.0433e-10 → 5.0589e-10 (+1.565e-12) | 4.9481e-10 → 4.9274e-10 (+-2.068e-12) | 4.953e-10 → 4.935e-10 (+-1.802e-12) | 4.9463e-10 → 4.9244e-10 (+-2.194e-12) | 4.953e-10 → 4.9346e-10 (+-1.839e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.961e-10 → 4.9769e-10 (+1.588e-12) | 4.961e-10 → 4.9769e-10 (+1.587e-12) | 4.961e-10 → 4.9765e-10 (+1.546e-12) | 4.961e-10 → 4.9764e-10 (+1.544e-12) | 5.0491e-10 → 5.0212e-10 (+-2.795e-12) | 5.0531e-10 → 5.0274e-10 (+-2.571e-12) | 5.0477e-10 → 5.0185e-10 (+-2.918e-12) | 5.0531e-10 → 5.0269e-10 (+-2.614e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.9674e-10 → 4.9821e-10 (+1.477e-12) | 4.9674e-10 → 4.9821e-10 (+1.475e-12) | 4.9674e-10 → 4.9817e-10 (+1.438e-12) | 4.9674e-10 → 4.9817e-10 (+1.435e-12) | 5.037e-10 → 5.0127e-10 (+-2.43e-12) | 5.0417e-10 → 5.0201e-10 (+-2.155e-12) | 5.0353e-10 → 5.0097e-10 (+-2.562e-12) | 5.0417e-10 → 5.0197e-10 (+-2.195e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.9755e-10 → 4.9819e-10 (+6.45e-13) | 4.9755e-10 → 4.982e-10 (+6.48e-13) | 4.9755e-10 → 4.9815e-10 (+6.06e-13) | 4.9755e-10 → 4.9816e-10 (+6.07e-13) | 5.0257e-10 → 5.0121e-10 (+-1.354e-12) | 5.0302e-10 → 5.0199e-10 (+-1.031e-12) | 5.0246e-10 → 5.0096e-10 (+-1.493e-12) | 5.0302e-10 → 5.0195e-10 (+-1.071e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 4.9632e-10 → 4.9735e-10 (+1.024e-12) | 4.9632e-10 → 4.9735e-10 (+1.024e-12) | 4.9632e-10 → 4.9732e-10 (+9.98e-13) | 4.9632e-10 → 4.9732e-10 (+9.97e-13) | 5.0397e-10 → 5.027e-10 (+-1.262e-12) | 5.0418e-10 → 5.0311e-10 (+-1.064e-12) | 5.0389e-10 → 5.0253e-10 (+-1.361e-12) | 5.0418e-10 → 5.0309e-10 (+-1.091e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 4.9715e-10 → 4.9821e-10 (+1.065e-12) | 4.9715e-10 → 4.9822e-10 (+1.068e-12) | 4.9715e-10 → 4.9819e-10 (+1.04e-12) | 4.9715e-10 → 4.9819e-10 (+1.041e-12) | 5.0286e-10 → 5.0159e-10 (+-1.269e-12) | 5.0312e-10 → 5.0208e-10 (+-1.043e-12) | 5.0276e-10 → 5.0139e-10 (+-1.375e-12) | 5.0312e-10 → 5.0205e-10 (+-1.07e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 4.9809e-10 → 4.9886e-10 (+7.69e-13) | 4.9809e-10 → 4.9885e-10 (+7.67e-13) | 4.9809e-10 → 4.9883e-10 (+7.4e-13) | 4.9809e-10 → 4.9882e-10 (+7.38e-13) | 5.0214e-10 → 5.0074e-10 (+-1.395e-12) | 5.0239e-10 → 5.0126e-10 (+-1.13e-12) | 5.0208e-10 → 5.0058e-10 (+-1.501e-12) | 5.0239e-10 → 5.0123e-10 (+-1.159e-12) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 4.9737e-10 → 4.9768e-10 (+3.1e-13) | 4.9737e-10 → 4.9768e-10 (+3.09e-13) | 4.9737e-10 → 4.9766e-10 (+2.91e-13) | 4.9737e-10 → 4.9766e-10 (+2.9e-13) | 5.0247e-10 → 5.0217e-10 (+-2.92e-13) | 5.0262e-10 → 5.0243e-10 (+-1.87e-13) | 5.0241e-10 → 5.0206e-10 (+-3.51e-13) | 5.0262e-10 → 5.0241e-10 (+-2.06e-13) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 4.9818e-10 → 4.9847e-10 (+2.92e-13) | 4.9818e-10 → 4.9847e-10 (+2.91e-13) | 4.9818e-10 → 4.9846e-10 (+2.77e-13) | 4.9818e-10 → 4.9846e-10 (+2.74e-13) | 5.0175e-10 → 5.012e-10 (+-5.53e-13) | 5.0193e-10 → 5.015e-10 (+-4.35e-13) | 5.0168e-10 → 5.0107e-10 (+-6.11e-13) | 5.0193e-10 → 5.0148e-10 (+-4.52e-13) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 4.9873e-10 → 4.9928e-10 (+5.51e-13) | 4.9873e-10 → 4.9929e-10 (+5.55e-13) | 4.9873e-10 → 4.9927e-10 (+5.32e-13) | 4.9873e-10 → 4.9927e-10 (+5.36e-13) | 5.0122e-10 → 5.0044e-10 (+-7.78e-13) | 5.0138e-10 → 5.0077e-10 (+-6.1e-13) | 5.0118e-10 → 5.0033e-10 (+-8.47e-13) | 5.0138e-10 → 5.0075e-10 (+-6.29e-13) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.9808e-10 → 4.9855e-10 (+4.67e-13) | 4.9808e-10 → 4.9853e-10 (+4.51e-13) | 4.9808e-10 → 4.9849e-10 (+4.08e-13) | 4.9808e-10 → 4.9847e-10 (+3.9e-13) | 5.0186e-10 → 5.0094e-10 (+-9.19e-13) | 5.0235e-10 → 5.017e-10 (+-6.5e-13) | 5.0168e-10 → 5.0063e-10 (+-1.053e-12) | 5.0235e-10 → 5.0164e-10 (+-7.1e-13) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.99e-10 → 4.998e-10 (+8.08e-13) | 4.99e-10 → 4.9981e-10 (+8.09e-13) | 4.99e-10 → 4.9975e-10 (+7.53e-13) | 4.99e-10 → 4.9975e-10 (+7.52e-13) | 5.0063e-10 → 4.9926e-10 (+-1.368e-12) | 5.0123e-10 → 5.0014e-10 (+-1.085e-12) | 5.0042e-10 → 4.989e-10 (+-1.514e-12) | 5.0123e-10 → 5.0009e-10 (+-1.141e-12) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.9932e-10 → 4.9989e-10 (+5.68e-13) | 4.9932e-10 → 4.9989e-10 (+5.75e-13) | 4.9932e-10 → 4.9983e-10 (+5.14e-13) | 4.9932e-10 → 4.9984e-10 (+5.19e-13) | 5.002e-10 → 4.9902e-10 (+-1.175e-12) | 5.0087e-10 → 5.0004e-10 (+-8.28e-13) | 4.9999e-10 → 4.9865e-10 (+-1.341e-12) | 5.0087e-10 → 4.9998e-10 (+-8.83e-13) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 4.9885e-10 → 5.003e-10 (+1.457e-12) | 4.9885e-10 → 5.003e-10 (+1.456e-12) | 4.9885e-10 → 5.0026e-10 (+1.414e-12) | 4.9885e-10 → 5.0026e-10 (+1.412e-12) | 5.0165e-10 → 4.9897e-10 (+-2.682e-12) | 5.0198e-10 → 4.9948e-10 (+-2.502e-12) | 5.0153e-10 → 4.9874e-10 (+-2.789e-12) | 5.0198e-10 → 4.9943e-10 (+-2.546e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 4.9989e-10 → 5.0109e-10 (+1.197e-12) | 4.9989e-10 → 5.0109e-10 (+1.197e-12) | 4.9989e-10 → 5.0105e-10 (+1.156e-12) | 4.9989e-10 → 5.0105e-10 (+1.154e-12) | 4.9976e-10 → 4.9789e-10 (+-1.872e-12) | 5.0017e-10 → 4.9852e-10 (+-1.651e-12) | 4.9962e-10 → 4.9762e-10 (+-1.992e-12) | 5.0017e-10 → 4.9847e-10 (+-1.694e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.006e-10 → 5.0104e-10 (+4.38e-13) | 5.006e-10 → 5.0104e-10 (+4.41e-13) | 5.006e-10 → 5.01e-10 (+3.96e-13) | 5.006e-10 → 5.01e-10 (+3.97e-13) | 4.9874e-10 → 4.9786e-10 (+-8.85e-13) | 4.9921e-10 → 4.986e-10 (+-6.02e-13) | 4.986e-10 → 4.9758e-10 (+-1.02e-12) | 4.9921e-10 → 4.9856e-10 (+-6.46e-13) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 4.9811e-10 → 4.9963e-10 (+1.517e-12) | 4.9811e-10 → 4.9963e-10 (+1.516e-12) | 4.9811e-10 → 4.9959e-10 (+1.485e-12) | 4.9811e-10 → 4.9959e-10 (+1.485e-12) | 5.0265e-10 → 5.0011e-10 (+-2.537e-12) | 5.0282e-10 → 5.0045e-10 (+-2.37e-12) | 5.0259e-10 → 4.9995e-10 (+-2.631e-12) | 5.0282e-10 → 5.0042e-10 (+-2.401e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 4.9943e-10 → 5.0099e-10 (+1.563e-12) | 4.9943e-10 → 5.0099e-10 (+1.563e-12) | 4.9943e-10 → 5.0096e-10 (+1.533e-12) | 4.9943e-10 → 5.0096e-10 (+1.532e-12) | 5.0062e-10 → 4.9795e-10 (+-2.669e-12) | 5.0085e-10 → 4.9839e-10 (+-2.466e-12) | 5.0053e-10 → 4.9776e-10 (+-2.772e-12) | 5.0085e-10 → 4.9836e-10 (+-2.497e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 5.0094e-10 → 5.0185e-10 (+9.07e-13) | 5.0094e-10 → 5.0185e-10 (+9.05e-13) | 5.0094e-10 → 5.0181e-10 (+8.75e-13) | 5.0094e-10 → 5.0181e-10 (+8.71e-13) | 4.9836e-10 → 4.9701e-10 (+-1.349e-12) | 4.9866e-10 → 4.9755e-10 (+-1.107e-12) | 4.9828e-10 → 4.9682e-10 (+-1.46e-12) | 4.9866e-10 → 4.9752e-10 (+-1.141e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 5.0043e-10 → 5.0427e-10 (+3.835e-12) | 5.0043e-10 → 5.0427e-10 (+3.833e-12) | 5.0043e-10 → 5.0423e-10 (+3.793e-12) | 5.0043e-10 → 5.0422e-10 (+3.788e-12) | 4.9903e-10 → 4.9488e-10 (+-4.148e-12) | 4.9955e-10 → 4.9562e-10 (+-3.931e-12) | 4.9884e-10 → 4.9457e-10 (+-4.267e-12) | 4.9955e-10 → 4.9558e-10 (+-3.976e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 5.0068e-10 → 5.0465e-10 (+3.973e-12) | 5.0068e-10 → 5.0465e-10 (+3.972e-12) | 5.0068e-10 → 5.0461e-10 (+3.935e-12) | 5.0068e-10 → 5.0461e-10 (+3.93e-12) | 4.9867e-10 → 4.9437e-10 (+-4.303e-12) | 4.9932e-10 → 4.9529e-10 (+-4.021e-12) | 4.9843e-10 → 4.94e-10 (+-4.435e-12) | 4.9932e-10 → 4.9525e-10 (+-4.063e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 5.0041e-10 → 5.0339e-10 (+2.985e-12) | 5.0041e-10 → 5.034e-10 (+2.989e-12) | 5.0041e-10 → 5.0336e-10 (+2.948e-12) | 5.0041e-10 → 5.0335e-10 (+2.946e-12) | 4.988e-10 → 4.9527e-10 (+-3.529e-12) | 4.9958e-10 → 4.9643e-10 (+-3.152e-12) | 4.9852e-10 → 4.9483e-10 (+-3.691e-12) | 4.9958e-10 → 4.9639e-10 (+-3.193e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.0028e-10 → 5.034e-10 (+3.119e-12) | 5.0028e-10 → 5.034e-10 (+3.116e-12) | 5.0028e-10 → 5.0337e-10 (+3.09e-12) | 5.0028e-10 → 5.0337e-10 (+3.084e-12) | 4.9938e-10 → 4.9599e-10 (+-3.398e-12) | 4.9973e-10 → 4.9652e-10 (+-3.206e-12) | 4.9926e-10 → 4.9576e-10 (+-3.498e-12) | 4.9973e-10 → 4.9649e-10 (+-3.238e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.0077e-10 → 5.0375e-10 (+2.982e-12) | 5.0077e-10 → 5.0375e-10 (+2.978e-12) | 5.0077e-10 → 5.0373e-10 (+2.955e-12) | 5.0077e-10 → 5.0372e-10 (+2.947e-12) | 4.9887e-10 → 4.9559e-10 (+-3.277e-12) | 4.9929e-10 → 4.9627e-10 (+-3.029e-12) | 4.9871e-10 → 4.9532e-10 (+-3.395e-12) | 4.9929e-10 → 4.9623e-10 (+-3.059e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.0096e-10 → 5.0322e-10 (+2.257e-12) | 5.0096e-10 → 5.0322e-10 (+2.255e-12) | 5.0096e-10 → 5.0319e-10 (+2.229e-12) | 5.0096e-10 → 5.0318e-10 (+2.223e-12) | 4.9853e-10 → 4.9588e-10 (+-2.655e-12) | 4.9907e-10 → 4.9672e-10 (+-2.343e-12) | 4.9834e-10 → 4.9555e-10 (+-2.791e-12) | 4.9907e-10 → 4.9669e-10 (+-2.374e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 5.0087e-10 → 5.0301e-10 (+2.144e-12) | 5.0087e-10 → 5.0301e-10 (+2.144e-12) | 5.0087e-10 → 5.0299e-10 (+2.125e-12) | 5.0087e-10 → 5.0299e-10 (+2.123e-12) | 4.9901e-10 → 4.9666e-10 (+-2.346e-12) | 4.9923e-10 → 4.9704e-10 (+-2.188e-12) | 4.9893e-10 → 4.9651e-10 (+-2.422e-12) | 4.9923e-10 → 4.9702e-10 (+-2.208e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 5.0167e-10 → 5.0376e-10 (+2.089e-12) | 5.0166e-10 → 5.0376e-10 (+2.097e-12) | 5.0168e-10 → 5.0375e-10 (+2.065e-12) | 5.0166e-10 → 5.0374e-10 (+2.077e-12) | 4.983e-10 → 4.9605e-10 (+-2.256e-12) | 4.9858e-10 → 4.965e-10 (+-2.076e-12) | 4.982e-10 → 4.9586e-10 (+-2.346e-12) | 4.9858e-10 → 4.9648e-10 (+-2.095e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 5.0198e-10 → 5.0364e-10 (+1.662e-12) | 5.0198e-10 → 5.0364e-10 (+1.655e-12) | 5.0198e-10 → 5.0362e-10 (+1.643e-12) | 5.0198e-10 → 5.0362e-10 (+1.633e-12) | 4.9784e-10 → 4.9587e-10 (+-1.971e-12) | 4.9819e-10 → 4.9647e-10 (+-1.713e-12) | 4.9772e-10 → 4.9564e-10 (+-2.081e-12) | 4.9819e-10 → 4.9645e-10 (+-1.735e-12) |

### channel-eye link leg: T-18, columns 1–12 of 41

| Corner | `eye_win_00` (V) | `eye_win_01` (V) | `eye_win_02` (V) | `eye_win_03` (V) | `eye_win_04` (V) | `eye_win_05` (V) | `eye_win_06` (V) | `eye_win_07` (V) | `eye_win_08` (V) | `eye_win_09` (V) | `eye_win_10` (V) | `eye_win_11` (V) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0045569 → 0.0012833 (+-0.0032736) | 0.0045569 → 0.0012833 (+-0.0032736) | 0.0045569 → 0.0012833 (+-0.0032736) | 0.0045569 → 0.0012833 (+-0.0032736) | 0.0045569 → 0.0012833 (+-0.0032736) | 0.0045569 → 0.0012833 (+-0.0032736) | 0.25082 → 0.0012833 (+-0.24954) | 0.42643 → 0.23331 (+-0.19312) | 0.50305 → 0.38881 (+-0.11424) | 0.52769 → 0.47032 (+-0.057374) | 0.53572 → 0.50708 (+-0.028645) | 0.53866 → 0.525 (+-0.01366) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 6.4943e-5 → 0.0046283 (+0.0045634) | 6.4943e-5 → 0.0046283 (+0.0045634) | 6.4943e-5 → 0.0046283 (+0.0045634) | 6.4943e-5 → 0.0046283 (+0.0045634) | 6.4943e-5 → 0.0046283 (+0.0045634) | 6.4943e-5 → 0.0046283 (+0.0045634) | 0.24772 → 0.0046283 (+-0.24309) | 0.42211 → 0.23248 (+-0.18963) | 0.49829 → 0.38535 (+-0.11294) | 0.52511 → 0.46685 (+-0.058262) | 0.53446 → 0.50451 (+-0.02995) | 0.53814 → 0.52342 (+-0.014725) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.006696 → 0.00083835 (+-0.0058577) | 0.006696 → 0.00083835 (+-0.0058577) | 0.006696 → 0.00083835 (+-0.0058577) | 0.006696 → 0.00083835 (+-0.0058577) | 0.006696 → 0.00083835 (+-0.0058577) | 0.006696 → 0.00083835 (+-0.0058577) | 0.22045 → 0.00083835 (+-0.21961) | 0.39529 → 0.21236 (+-0.18294) | 0.48275 → 0.36262 (+-0.12013) | 0.51841 → 0.44901 (+-0.069405) | 0.53156 → 0.49261 (+-0.038947) | 0.53703 → 0.51654 (+-0.020486) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.012571 → 7.5969e-5 (+-0.012495) | 0.012571 → 7.5969e-5 (+-0.012495) | 0.012571 → 7.5969e-5 (+-0.012495) | 0.012571 → 7.5969e-5 (+-0.012495) | 0.012571 → 7.5969e-5 (+-0.012495) | 0.2567 → 7.5969e-5 (+-0.25663) | 0.50282 → 0.31143 (+-0.19139) | 0.57106 → 0.47524 (+-0.09582) | 0.59191 → 0.55055 (+-0.041361) | 0.59769 → 0.57819 (+-0.019498) | 0.59932 → 0.59034 (+-0.0089746) | 0.59981 → 0.59562 (+-0.0041984) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.0080481 → 0.0047927 (+-0.0032555) | 0.0080481 → 0.0047927 (+-0.0032555) | 0.0080481 → 0.0047927 (+-0.0032555) | 0.0080481 → 0.0047927 (+-0.0032555) | 0.0080481 → 0.0047927 (+-0.0032555) | 0.22647 → 0.0047927 (+-0.22168) | 0.48254 → 0.27959 (+-0.20295) | 0.56187 → 0.45634 (+-0.10553) | 0.58818 → 0.53985 (+-0.048331) | 0.59635 → 0.57308 (+-0.023273) | 0.59882 → 0.58744 (+-0.011378) | 0.59965 → 0.59427 (+-0.0053852) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.00029414 → 0.00046099 (+0.00016684) | 0.00029414 → 0.00046099 (+0.00016684) | 0.00029414 → 0.00046099 (+0.00016684) | 0.00029414 → 0.00046099 (+0.00016684) | 0.00029414 → 0.00046099 (+0.00016684) | 0.16988 → 0.00046099 (+-0.16942) | 0.42797 → 0.22108 (+-0.20689) | 0.54056 → 0.41149 (+-0.12906) | 0.58054 → 0.51169 (+-0.068854) | 0.59379 → 0.55824 (+-0.035555) | 0.59777 → 0.5792 (+-0.018569) | 0.59928 → 0.58996 (+-0.0093142) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.017877 → 4.7767e-5 (+-0.017829) | 0.017877 → 4.7767e-5 (+-0.017829) | 0.017877 → 4.7767e-5 (+-0.017829) | 0.017877 → 4.7767e-5 (+-0.017829) | 0.1342 → 4.7767e-5 (+-0.13415) | 0.49966 → 0.24852 (+-0.25114) | 0.62126 → 0.51503 (+-0.10623) | 0.65027 → 0.60054 (+-0.049726) | 0.65751 → 0.63783 (+-0.019684) | 0.65942 → 0.65034 (+-0.009081) | 0.65983 → 0.65552 (+-0.0043096) | 0.65994 → 0.65763 (+-0.0023132) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.011667 → 0.014473 (+0.0028062) | 0.011667 → 0.014473 (+0.0028062) | 0.011667 → 0.014473 (+0.0028062) | 0.011667 → 0.014473 (+0.0028062) | 0.072229 → 0.014473 (+-0.057756) | 0.45333 → 0.19668 (+-0.25665) | 0.60513 → 0.4788 (+-0.12634) | 0.64481 → 0.58408 (+-0.060728) | 0.65572 → 0.63018 (+-0.025539) | 0.65886 → 0.64665 (+-0.012211) | 0.65964 → 0.65388 (+-0.005758) | 0.65991 → 0.65689 (+-0.0030146) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0075714 → 0.0048488 (+-0.0027226) | 0.0075714 → 0.0048488 (+-0.0027226) | 0.0075714 → 0.0048488 (+-0.0027226) | 0.0075714 → 0.0048488 (+-0.0027226) | 0.0075714 → 0.0048488 (+-0.0027226) | 0.36375 → 0.11514 (+-0.24861) | 0.56785 → 0.40437 (+-0.16349) | 0.63342 → 0.54494 (+-0.088473) | 0.6519 → 0.60969 (+-0.042207) | 0.65751 → 0.63686 (+-0.020658) | 0.6592 → 0.64859 (+-0.010606) | 0.65976 → 0.65472 (+-0.0050424) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0015198 → 0.00017657 (+-0.0013433) | 0.0015198 → 0.00017657 (+-0.0013433) | 0.0015198 → 0.00017657 (+-0.0013433) | 0.0015198 → 0.00017657 (+-0.0013433) | 0.0015198 → 0.00017657 (+-0.0013433) | 0.0015198 → 0.00017657 (+-0.0013433) | 0.0015198 → 0.00017657 (+-0.0013433) | 0.22366 → 0.00017657 (+-0.22348) | 0.39886 → 0.17021 (+-0.22865) | 0.48636 → 0.33335 (+-0.15301) | 0.51879 → 0.43141 (+-0.087381) | 0.53208 → 0.48929 (+-0.042788) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00067102 → 6.074e-5 (+-0.00061028) | 0.00067102 → 6.074e-5 (+-0.00061028) | 0.00067102 → 6.074e-5 (+-0.00061028) | 0.00067102 → 6.074e-5 (+-0.00061028) | 0.00067102 → 6.074e-5 (+-0.00061028) | 0.00067102 → 6.074e-5 (+-0.00061028) | 0.00067415 → 6.074e-5 (+-0.00061341) | 0.21569 → 6.074e-5 (+-0.21563) | 0.38971 → 0.1636 (+-0.22612) | 0.4803 → 0.32525 (+-0.15505) | 0.51412 → 0.42467 (+-0.089449) | 0.5297 → 0.48458 (+-0.045122) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.0075806 → 0.0026865 (+-0.0048941) | 0.0075806 → 0.0026865 (+-0.0048941) | 0.0075806 → 0.0026865 (+-0.0048941) | 0.0075806 → 0.0026865 (+-0.0048941) | 0.0075806 → 0.0026865 (+-0.0048941) | 0.0075806 → 0.0026865 (+-0.0048941) | 0.0080911 → 0.0026865 (+-0.0054046) | 0.19629 → 0.0026865 (+-0.19361) | 0.36346 → 0.15287 (+-0.21059) | 0.46075 → 0.30553 (+-0.15522) | 0.50546 → 0.40567 (+-0.099794) | 0.52644 → 0.4701 (+-0.056337) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.0015616 → 0.0043054 (+0.0027438) | 0.0015616 → 0.0043054 (+0.0027438) | 0.0015616 → 0.0043054 (+0.0027438) | 0.0015616 → 0.0043054 (+0.0027438) | 0.0015616 → 0.0043054 (+0.0027438) | 0.016563 → 0.0043054 (+-0.012257) | 0.34514 → 0.065319 (+-0.27982) | 0.51645 → 0.32128 (+-0.19517) | 0.57217 → 0.47622 (+-0.095953) | 0.59054 → 0.54594 (+-0.044604) | 0.59665 → 0.57552 (+-0.021128) | 0.59894 → 0.58914 (+-0.009799) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.0013921 → 0.0010024 (+-0.00038971) | 0.0013921 → 0.0010024 (+-0.00038971) | 0.0013921 → 0.0010024 (+-0.00038971) | 0.0013921 → 0.0010024 (+-0.00038971) | 0.0013921 → 0.0010024 (+-0.00038971) | 0.012707 → 0.0010024 (+-0.011705) | 0.29967 → 0.024019 (+-0.27565) | 0.49003 → 0.28023 (+-0.2098) | 0.56118 → 0.44885 (+-0.11234) | 0.58571 → 0.53156 (+-0.054156) | 0.5945 → 0.56806 (+-0.026446) | 0.59809 → 0.58538 (+-0.01271) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 3.4112e-5 → 0.002429 (+0.0023949) | 3.4112e-5 → 0.002429 (+0.0023949) | 3.4112e-5 → 0.002429 (+0.0023949) | 3.4112e-5 → 0.002429 (+0.0023949) | 3.4112e-5 → 0.002429 (+0.0023949) | 3.4112e-5 → 0.002429 (+0.0023949) | 0.22953 → 0.0047444 (+-0.22478) | 0.43625 → 0.21938 (+-0.21687) | 0.53871 → 0.39789 (+-0.14082) | 0.57788 → 0.49944 (+-0.078443) | 0.59082 → 0.54924 (+-0.041577) | 0.59653 → 0.57553 (+-0.020992) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.0021839 → 0.0024293 (+0.00024546) | 0.0021839 → 0.0024293 (+0.00024546) | 0.0021839 → 0.0024293 (+0.00024546) | 0.0021839 → 0.0024293 (+0.00024546) | 0.0021839 → 0.0024293 (+0.00024546) | 0.3037 → 0.012452 (+-0.29125) | 0.56939 → 0.36595 (+-0.20344) | 0.63186 → 0.53795 (+-0.093914) | 0.65163 → 0.61373 (+-0.037906) | 0.65752 → 0.63986 (+-0.01766) | 0.65922 → 0.65063 (+-0.0085886) | 0.65978 → 0.65549 (+-0.0042943) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.00041197 → 0.011403 (+0.010991) | 0.00041197 → 0.011403 (+0.010991) | 0.00041197 → 0.011403 (+0.010991) | 0.00041197 → 0.011403 (+0.010991) | 0.00041197 → 0.011403 (+0.010991) | 0.22983 → 0.011403 (+-0.21843) | 0.52955 → 0.29396 (+-0.23559) | 0.61751 → 0.50043 (+-0.11708) | 0.64595 → 0.59529 (+-0.050657) | 0.65541 → 0.63174 (+-0.023664) | 0.65842 → 0.64685 (+-0.011574) | 0.6595 → 0.65354 (+-0.0059675) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.010921 → 0.0038617 (+-0.0070595) | 0.010921 → 0.0038617 (+-0.0070595) | 0.010921 → 0.0038617 (+-0.0070595) | 0.010921 → 0.0038617 (+-0.0070595) | 0.010921 → 0.0038617 (+-0.0070595) | 0.13508 → 0.0038617 (+-0.13122) | 0.44251 → 0.19437 (+-0.24814) | 0.58743 → 0.42784 (+-0.15959) | 0.63564 → 0.55329 (+-0.082354) | 0.65124 → 0.61084 (+-0.040398) | 0.65664 → 0.63599 (+-0.020647) | 0.65884 → 0.64864 (+-0.010199) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0025037 → 0.0028987 (+0.00039495) | 0.0025037 → 0.0028987 (+0.00039495) | 0.0025037 → 0.0028987 (+0.00039495) | 0.0025037 → 0.0028987 (+0.00039495) | 0.0025037 → 0.0028987 (+0.00039495) | 0.19532 → 0.0028987 (+-0.19242) | 0.43885 → 0.26421 (+-0.17464) | 0.51079 → 0.41435 (+-0.096442) | 0.53233 → 0.48772 (+-0.044605) | 0.53802 → 0.51634 (+-0.021679) | 0.53943 → 0.52923 (+-0.010196) | 0.53986 → 0.53511 (+-0.004751) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00059676 → 0.00225 (+0.0016533) | 0.00059676 → 0.00225 (+0.0016533) | 0.00059676 → 0.00225 (+0.0016533) | 0.00059676 → 0.00225 (+0.0016533) | 0.00059676 → 0.00225 (+0.0016533) | 0.19675 → 0.00225 (+-0.1945) | 0.42859 → 0.25672 (+-0.17187) | 0.50525 → 0.40706 (+-0.098185) | 0.52992 → 0.48207 (+-0.047849) | 0.53715 → 0.51319 (+-0.023961) | 0.53912 → 0.52721 (+-0.011908) | 0.53976 → 0.53407 (+-0.0056928) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.00026164 → 0.0047522 (+0.0044906) | 0.00026164 → 0.0047522 (+0.0044906) | 0.00026164 → 0.0047522 (+0.0044906) | 0.00026164 → 0.0047522 (+0.0044906) | 0.00026164 → 0.0047522 (+0.0044906) | 0.17586 → 0.0047522 (+-0.1711) | 0.39199 → 0.22529 (+-0.1667) | 0.4856 → 0.37905 (+-0.10654) | 0.52083 → 0.46219 (+-0.058635) | 0.53345 → 0.50185 (+-0.031597) | 0.53759 → 0.52048 (+-0.01711) | 0.53919 → 0.53033 (+-0.0088556) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.0050675 → 0.0098412 (+0.0047737) | 0.0050675 → 0.0098412 (+0.0047737) | 0.0050675 → 0.0098412 (+0.0047737) | 0.0050675 → 0.0098412 (+0.0047737) | 0.089461 → 0.0098412 (+-0.079619) | 0.4552 → 0.24135 (+-0.21385) | 0.56972 → 0.46833 (+-0.1014) | 0.59341 → 0.54421 (+-0.049206) | 0.59852 → 0.57857 (+-0.019947) | 0.59972 → 0.59062 (+-0.009104) | 0.59993 → 0.59572 (+-0.0042009) | 0.59997 → 0.59819 (+-0.0017786) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.018281 → 0.0040114 (+-0.01427) | 0.018281 → 0.0040114 (+-0.01427) | 0.018281 → 0.0040114 (+-0.01427) | 0.018281 → 0.0040114 (+-0.01427) | 0.069804 → 0.0040114 (+-0.065793) | 0.42845 → 0.21465 (+-0.21381) | 0.55742 → 0.44595 (+-0.11147) | 0.58963 → 0.53305 (+-0.056586) | 0.59739 → 0.57281 (+-0.02458) | 0.59942 → 0.58767 (+-0.011749) | 0.59986 → 0.59428 (+-0.0055785) | 0.59996 → 0.59745 (+-0.0025169) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.0002838 → 0.0017979 (+0.0015141) | 0.0002838 → 0.0017979 (+0.0015141) | 0.0002838 → 0.0017979 (+0.0015141) | 0.0002838 → 0.0017979 (+0.0015141) | 0.0099036 → 0.0017979 (+-0.0081058) | 0.36564 → 0.15997 (+-0.20567) | 0.52333 → 0.39417 (+-0.12916) | 0.57668 → 0.50417 (+-0.07251) | 0.59277 → 0.55678 (+-0.035992) | 0.59786 → 0.57958 (+-0.018277) | 0.59929 → 0.58972 (+-0.009566) | 0.59977 → 0.59519 (+-0.0045824) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.032026 → 0.015016 (+-0.017009) | 0.032026 → 0.015016 (+-0.017009) | 0.032026 → 0.015016 (+-0.017009) | 0.032026 → 0.015016 (+-0.017009) | 0.35362 → 0.083831 (+-0.26978) | 0.60013 → 0.43073 (+-0.1694) | 0.64939 → 0.58468 (+-0.064709) | 0.65819 → 0.62895 (+-0.029243) | 0.65966 → 0.64825 (+-0.01141) | 0.65987 → 0.65519 (+-0.0046805) | 0.65996 → 0.65779 (+-0.002168) | 0.65997 → 0.65874 (+-0.0012388) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.0025294 → 0.011254 (+0.0087248) | 0.0025294 → 0.011254 (+0.0087248) | 0.0025294 → 0.011254 (+0.0087248) | 0.0025294 → 0.011254 (+0.0087248) | 0.30232 → 0.039938 (+-0.26238) | 0.57325 → 0.39312 (+-0.18013) | 0.64148 → 0.56356 (+-0.077919) | 0.65639 → 0.61987 (+-0.036525) | 0.65922 → 0.64374 (+-0.015476) | 0.65982 → 0.65316 (+-0.0066566) | 0.65994 → 0.6568 (+-0.0031431) | 0.65997 → 0.65844 (+-0.0015319) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.01512 → 0.0035221 (+-0.011598) | 0.01512 → 0.0035221 (+-0.011598) | 0.01512 → 0.0035221 (+-0.011598) | 0.01512 → 0.0035221 (+-0.011598) | 0.20053 → 0.0035221 (+-0.19701) | 0.51096 → 0.32057 (+-0.19039) | 0.61797 → 0.51563 (+-0.10235) | 0.64902 → 0.59679 (+-0.052234) | 0.65692 → 0.63216 (+-0.024754) | 0.65917 → 0.64725 (+-0.011921) | 0.65973 → 0.65383 (+-0.0059075) | 0.65989 → 0.65715 (+-0.0027368) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0019122 → 0.0040399 (+0.0021277) | 0.0019122 → 0.0040399 (+0.0021277) | 0.0019122 → 0.0040399 (+0.0021277) | 0.0019122 → 0.0040399 (+0.0021277) | 0.0019122 → 0.0040399 (+0.0021277) | 0.0019122 → 0.0040399 (+0.0021277) | 0.23838 → 0.0061937 (+-0.23219) | 0.41372 → 0.22828 (+-0.18544) | 0.49757 → 0.3832 (+-0.11437) | 0.52664 → 0.46527 (+-0.061367) | 0.53552 → 0.50451 (+-0.031018) | 0.53871 → 0.52357 (+-0.015137) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00087156 → 0.0012424 (+0.00037081) | 0.00087156 → 0.0012424 (+0.00037081) | 0.00087156 → 0.0012424 (+0.00037081) | 0.00087156 → 0.0012424 (+0.00037081) | 0.00087156 → 0.0012424 (+0.00037081) | 0.00087156 → 0.0012424 (+0.00037081) | 0.23463 → 0.017168 (+-0.21747) | 0.40891 → 0.22715 (+-0.18175) | 0.49347 → 0.37935 (+-0.11412) | 0.52446 → 0.46174 (+-0.062717) | 0.53452 → 0.50181 (+-0.032712) | 0.53831 → 0.52189 (+-0.016415) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.007268 → 0.0067708 (+-0.00049725) | 0.007268 → 0.0067708 (+-0.00049725) | 0.007268 → 0.0067708 (+-0.00049725) | 0.007268 → 0.0067708 (+-0.00049725) | 0.007268 → 0.0067708 (+-0.00049725) | 0.007268 → 0.0067708 (+-0.00049725) | 0.20632 → 0.0093183 (+-0.197) | 0.38078 → 0.20649 (+-0.17429) | 0.47396 → 0.35486 (+-0.11911) | 0.51439 → 0.44281 (+-0.07158) | 0.52966 → 0.48876 (+-0.040891) | 0.53624 → 0.51433 (+-0.021909) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.0052222 → 0.009207 (+0.0039848) | 0.0052222 → 0.009207 (+0.0039848) | 0.0052222 → 0.009207 (+0.0039848) | 0.0052222 → 0.009207 (+0.0039848) | 0.0052222 → 0.009207 (+0.0039848) | 0.25167 → 0.009207 (+-0.24246) | 0.49622 → 0.31452 (+-0.1817) | 0.57337 → 0.47234 (+-0.10103) | 0.59331 → 0.54918 (+-0.044134) | 0.59847 → 0.5774 (+-0.021066) | 0.59958 → 0.58999 (+-0.009592) | 0.5999 → 0.5955 (+-0.0044014) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012961 → 0.0066495 (+-0.0063119) | 0.012961 → 0.0066495 (+-0.0063119) | 0.012961 → 0.0066495 (+-0.0063119) | 0.012961 → 0.0066495 (+-0.0063119) | 0.012961 → 0.0066495 (+-0.0063119) | 0.21936 → 0.0066495 (+-0.21271) | 0.47148 → 0.28174 (+-0.18973) | 0.56322 → 0.45258 (+-0.11064) | 0.58982 → 0.53796 (+-0.051867) | 0.59736 → 0.57198 (+-0.02538) | 0.59922 → 0.58688 (+-0.012345) | 0.5998 → 0.59407 (+-0.0057298) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.0014684 → 0.0038097 (+0.0023413) | 0.0014684 → 0.0038097 (+0.0023413) | 0.0014684 → 0.0038097 (+0.0023413) | 0.0014684 → 0.0038097 (+0.0023413) | 0.0014684 → 0.0038097 (+0.0023413) | 0.16112 → 0.0038097 (+-0.15731) | 0.41326 → 0.22069 (+-0.19257) | 0.53405 → 0.40619 (+-0.12785) | 0.57771 → 0.50817 (+-0.06954) | 0.59277 → 0.55623 (+-0.03654) | 0.59748 → 0.57803 (+-0.019457) | 0.5992 → 0.58941 (+-0.0097891) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.0028106 → 0.010985 (+0.0081747) | 0.0028106 → 0.010985 (+0.0081747) | 0.0028106 → 0.010985 (+0.0081747) | 0.0028106 → 0.010985 (+0.0081747) | 0.12894 → 0.010985 (+-0.11795) | 0.49657 → 0.25127 (+-0.2453) | 0.62735 → 0.51496 (+-0.11238) | 0.65349 → 0.59999 (+-0.053499) | 0.65856 → 0.63746 (+-0.021106) | 0.6597 → 0.65047 (+-0.0092326) | 0.6599 → 0.65553 (+-0.0043739) | 0.65997 → 0.65803 (+-0.0019358) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.013263 → 0.0067637 (+-0.0064992) | 0.013263 → 0.0067637 (+-0.0064992) | 0.013263 → 0.0067637 (+-0.0064992) | 0.013263 → 0.0067637 (+-0.0064992) | 0.067465 → 0.0067637 (+-0.060702) | 0.44285 → 0.19903 (+-0.24382) | 0.60817 → 0.47794 (+-0.13023) | 0.64851 → 0.58281 (+-0.0657) | 0.65729 → 0.6295 (+-0.027798) | 0.65935 → 0.64659 (+-0.012755) | 0.65983 → 0.6538 (+-0.0060289) | 0.65996 → 0.65717 (+-0.0027861) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.00051046 → 0.013717 (+0.013207) | 0.00051046 → 0.013717 (+0.013207) | 0.00051046 → 0.013717 (+0.013207) | 0.00051046 → 0.013717 (+0.013207) | 0.00051046 → 0.013717 (+0.013207) | 0.35219 → 0.1196 (+-0.2326) | 0.56004 → 0.40144 (+-0.1586) | 0.63106 → 0.54235 (+-0.088712) | 0.65155 → 0.60815 (+-0.043396) | 0.6576 → 0.6362 (+-0.0214) | 0.65926 → 0.64827 (+-0.010986) | 0.65979 → 0.65456 (+-0.005229) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0028581 → 0.0091583 (+0.0063003) | 0.0028581 → 0.0091583 (+0.0063003) | 0.0028581 → 0.0091583 (+0.0063003) | 0.0028581 → 0.0091583 (+0.0063003) | 0.0028581 → 0.0091583 (+0.0063003) | 0.0028581 → 0.0091583 (+0.0063003) | 0.25232 → 0.0091583 (+-0.24317) | 0.41968 → 0.23472 (+-0.18495) | 0.49556 → 0.39294 (+-0.10261) | 0.52405 → 0.47411 (+-0.049947) | 0.53406 → 0.50795 (+-0.026108) | 0.53801 → 0.52523 (+-0.012788) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00027371 → 0.0085413 (+0.0082676) | 0.00027371 → 0.0085413 (+0.0082676) | 0.00027371 → 0.0085413 (+0.0082676) | 0.00027371 → 0.0085413 (+0.0082676) | 0.00027371 → 0.0085413 (+0.0082676) | 0.00027371 → 0.0085413 (+0.0082676) | 0.24472 → 0.0085413 (+-0.23618) | 0.40935 → 0.22849 (+-0.18086) | 0.48818 → 0.38583 (+-0.10234) | 0.52012 → 0.46733 (+-0.05279) | 0.53208 → 0.50331 (+-0.028762) | 0.53716 → 0.52247 (+-0.014684) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.0055488 → 0.00065477 (+-0.004894) | 0.0055488 → 0.00065477 (+-0.004894) | 0.0055488 → 0.00065477 (+-0.004894) | 0.0055488 → 0.00065477 (+-0.004894) | 0.0055488 → 0.00065477 (+-0.004894) | 0.0055488 → 0.00065477 (+-0.004894) | 0.22154 → 0.0065143 (+-0.21503) | 0.39421 → 0.20691 (+-0.1873) | 0.47829 → 0.36217 (+-0.11612) | 0.51479 → 0.45001 (+-0.064789) | 0.5293 → 0.4934 (+-0.035903) | 0.53589 → 0.51711 (+-0.018771) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.012585 → 0.0053575 (+-0.007228) | 0.012585 → 0.0053575 (+-0.007228) | 0.012585 → 0.0053575 (+-0.007228) | 0.012585 → 0.0053575 (+-0.007228) | 0.012585 → 0.0053575 (+-0.007228) | 0.26194 → 0.0068466 (+-0.25509) | 0.4904 → 0.3076 (+-0.18281) | 0.56493 → 0.47744 (+-0.087486) | 0.58931 → 0.55 (+-0.039314) | 0.5968 → 0.57774 (+-0.019062) | 0.59895 → 0.58957 (+-0.0093838) | 0.59971 → 0.59501 (+-0.0046993) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.0092861 → 0.0049258 (+-0.0043603) | 0.0092861 → 0.0049258 (+-0.0043603) | 0.0092861 → 0.0049258 (+-0.0043603) | 0.0092861 → 0.0049258 (+-0.0043603) | 0.0092861 → 0.0049258 (+-0.0043603) | 0.22652 → 0.0049258 (+-0.22159) | 0.4653 → 0.27128 (+-0.19402) | 0.55307 → 0.45594 (+-0.097129) | 0.58419 → 0.53811 (+-0.04609) | 0.59483 → 0.57143 (+-0.023397) | 0.59817 → 0.58632 (+-0.011853) | 0.59943 → 0.59337 (+-0.0060637) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.0050881 → 0.0071012 (+0.0020131) | 0.0050881 → 0.0071012 (+0.0020131) | 0.0050881 → 0.0071012 (+0.0020131) | 0.0050881 → 0.0071012 (+0.0020131) | 0.0050881 → 0.0071012 (+0.0020131) | 0.16618 → 0.0071012 (+-0.15908) | 0.42841 → 0.21179 (+-0.21662) | 0.53466 → 0.40945 (+-0.12521) | 0.57587 → 0.51081 (+-0.065063) | 0.59131 → 0.558 (+-0.033316) | 0.59668 → 0.57913 (+-0.017547) | 0.59885 → 0.58993 (+-0.0089227) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.0072746 → 0.0082147 (+0.00094013) | 0.0072746 → 0.0082147 (+0.00094013) | 0.0072746 → 0.0082147 (+0.00094013) | 0.0072746 → 0.0082147 (+0.00094013) | 0.14336 → 0.0082147 (+-0.13515) | 0.48957 → 0.24693 (+-0.24263) | 0.61397 → 0.51323 (+-0.10074) | 0.64777 → 0.59936 (+-0.048414) | 0.65654 → 0.63614 (+-0.020397) | 0.65911 → 0.64932 (+-0.0097888) | 0.65973 → 0.65471 (+-0.0050166) | 0.65991 → 0.6572 (+-0.0027075) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.0016012 → 0.0002608 (+-0.0013404) | 0.0016012 → 0.0002608 (+-0.0013404) | 0.0016012 → 0.0002608 (+-0.0013404) | 0.0016012 → 0.0002608 (+-0.0013404) | 0.069822 → 0.0002608 (+-0.069562) | 0.44472 → 0.18935 (+-0.25537) | 0.59374 → 0.47428 (+-0.11946) | 0.64052 → 0.58226 (+-0.058257) | 0.65397 → 0.6277 (+-0.026275) | 0.65828 → 0.64562 (+-0.012663) | 0.65943 → 0.65274 (+-0.0066846) | 0.65984 → 0.65625 (+-0.0035909) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.00054882 → 0.0057847 (+0.0052359) | 0.00054882 → 0.0057847 (+0.0052359) | 0.00054882 → 0.0057847 (+0.0052359) | 0.00054882 → 0.0057847 (+0.0052359) | 0.00054882 → 0.0057847 (+0.0052359) | 0.36369 → 0.10189 (+-0.26181) | 0.5612 → 0.39872 (+-0.16248) | 0.62729 → 0.5427 (+-0.084592) | 0.64892 → 0.60863 (+-0.040285) | 0.65641 → 0.6363 (+-0.020113) | 0.65874 → 0.64832 (+-0.01042) | 0.65961 → 0.65457 (+-0.0050329) |

### channel-eye link leg: T-18, columns 13–24 of 41

| Corner | `eye_win_12` (V) | `eye_win_13` (V) | `eye_win_14` (V) | `eye_win_15` (V) | `eye_win_16` (V) | `eye_win_17` (V) | `eye_win_18` (V) | `eye_win_19` (V) | `eye_mx_01` (V) | `eye_mx_02` (V) | `eye_mx_03` (V) | `eye_mx_04` (V) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53953 → 0.53256 (+-0.0069662) | 0.53911 → 0.53656 (+-0.0025457) | 0.5391 → 0.53809 (+-0.0010042) | 0.5391 → 0.53874 (+-0.0003547) | 0.3585 → 0.5064 (+0.1479) | 0.059127 → 0.25878 (+0.19965) | 0.0045569 → 0.0025821 (+-0.0019748) | 0.0045569 → 0.0012833 (+-0.0032736) | 0.0045569 → 0.0012833 (+-0.0032736) | 0.0045569 → 0.0012833 (+-0.0032736) | 0.0045569 → 0.0012833 (+-0.0032736) | 0.0045569 → 0.0012833 (+-0.0032736) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.5393 → 0.53145 (+-0.0078587) | 0.53909 → 0.53597 (+-0.0031105) | 0.53907 → 0.53787 (+-0.0011961) | 0.53907 → 0.53872 (+-0.0003538) | 0.35334 → 0.4966 (+0.14326) | 0.05542 → 0.25678 (+0.20136) | 6.4943e-5 → 0.012396 (+0.012332) | 6.4943e-5 → 0.0046283 (+0.0045634) | 6.4943e-5 → 0.0046283 (+0.0045634) | 6.4943e-5 → 0.0046283 (+0.0045634) | 6.4943e-5 → 0.0046283 (+0.0045634) | 6.4943e-5 → 0.0046283 (+0.0045634) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53883 → 0.52721 (+-0.011621) | 0.53903 → 0.53351 (+-0.0055186) | 0.53902 → 0.53663 (+-0.0023844) | 0.53902 → 0.53808 (+-0.0009379) | 0.34011 → 0.47325 (+0.13314) | 0.061713 → 0.25304 (+0.19133) | 0.006696 → 0.0030468 (+-0.0036492) | 0.006696 → 0.00083835 (+-0.0058577) | 0.006696 → 0.00083835 (+-0.0058577) | 0.006696 → 0.00083835 (+-0.0058577) | 0.006696 → 0.00083835 (+-0.0058577) | 0.006696 → 0.00083835 (+-0.0058577) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59993 → 0.59769 (+-0.0022479) | 0.59914 → 0.59858 (+-0.0005585) | 0.59914 → 0.59899 (+-0.0001476) | 0.59658 → 0.59899 (+0.0024195) | 0.13714 → 0.39383 (+0.25669) | 0.012571 → 0.00027071 (+-0.0123) | 0.012571 → 7.5969e-5 (+-0.012495) | 0.012571 → 7.5969e-5 (+-0.012495) | 0.012571 → 7.5969e-5 (+-0.012495) | 0.012571 → 7.5969e-5 (+-0.012495) | 0.012571 → 7.5969e-5 (+-0.012495) | 0.012571 → 7.5969e-5 (+-0.012495) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59988 → 0.59695 (+-0.0029287) | 0.5991 → 0.59823 (+-0.0008688) | 0.5991 → 0.59891 (+-0.0001976) | 0.5911 → 0.59891 (+0.0078031) | 0.1698 → 0.40318 (+0.23338) | 0.0080481 → 0.018929 (+0.010881) | 0.0080481 → 0.0047927 (+-0.0032555) | 0.0080481 → 0.0047927 (+-0.0032555) | 0.0080481 → 0.0047927 (+-0.0032555) | 0.0080481 → 0.0047927 (+-0.0032555) | 0.0080481 → 0.0047927 (+-0.0032555) | 0.0080481 → 0.0047927 (+-0.0032555) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59973 → 0.59458 (+-0.0051479) | 0.59903 → 0.59747 (+-0.0015587) | 0.59903 → 0.5985 (+-0.0005332) | 0.57504 → 0.59874 (+0.023696) | 0.21089 → 0.40704 (+0.19615) | 0.00029414 → 0.067266 (+0.066972) | 0.00029414 → 0.00046099 (+0.00016684) | 0.00029414 → 0.00046099 (+0.00016684) | 0.00029414 → 0.00046099 (+0.00016684) | 0.00029414 → 0.00046099 (+0.00016684) | 0.00029414 → 0.00046099 (+0.00016684) | 0.00029414 → 0.00046099 (+0.00016684) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65998 → 0.65873 (+-0.0012554) | 0.65917 → 0.65891 (+-0.0002558) | 0.65917 → 0.65899 (+-0.0001726) | 0.57435 → 0.65899 (+0.084642) | 0.017877 → 0.1929 (+0.17502) | 0.017877 → 4.7767e-5 (+-0.017829) | 0.017877 → 4.7767e-5 (+-0.017829) | 0.017877 → 4.7767e-5 (+-0.017829) | 0.017877 → 4.7767e-5 (+-0.017829) | 0.017877 → 4.7767e-5 (+-0.017829) | 0.017877 → 4.7767e-5 (+-0.017829) | 0.1342 → 4.7767e-5 (+-0.13415) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65997 → 0.65829 (+-0.0016734) | 0.65912 → 0.65865 (+-0.0004629) | 0.65912 → 0.65882 (+-0.0002942) | 0.57244 → 0.65895 (+0.086505) | 0.011667 → 0.2241 (+0.21243) | 0.011667 → 0.014473 (+0.0028062) | 0.011667 → 0.014473 (+0.0028062) | 0.011667 → 0.014473 (+0.0028062) | 0.011667 → 0.014473 (+0.0028062) | 0.011667 → 0.014473 (+0.0028062) | 0.011667 → 0.014473 (+0.0028062) | 0.072229 → 0.014473 (+-0.057756) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.6599 → 0.65708 (+-0.0028211) | 0.65903 → 0.65807 (+-0.0009581) | 0.65903 → 0.65864 (+-0.0003947) | 0.56374 → 0.65114 (+0.087396) | 0.043222 → 0.29227 (+0.24904) | 0.0075714 → 0.0048488 (+-0.0027226) | 0.0075714 → 0.0048488 (+-0.0027226) | 0.0075714 → 0.0048488 (+-0.0027226) | 0.0075714 → 0.0048488 (+-0.0027226) | 0.0075714 → 0.0048488 (+-0.0027226) | 0.0075714 → 0.0048488 (+-0.0027226) | 0.0075714 → 0.0048488 (+-0.0027226) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53678 → 0.5143 (+-0.02248) | 0.53881 → 0.52782 (+-0.010996) | 0.53903 → 0.53392 (+-0.0051066) | 0.53903 → 0.53682 (+-0.0022071) | 0.49725 → 0.53789 (+0.040632) | 0.25333 → 0.43517 (+0.18183) | 0.0029821 → 0.22734 (+0.22435) | 0.0015198 → 0.0113 (+0.0097803) | 0.0015198 → 0.00017657 (+-0.0013433) | 0.0015198 → 0.00017657 (+-0.0013433) | 0.0015198 → 0.00017657 (+-0.0013433) | 0.0015198 → 0.00017657 (+-0.0013433) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53556 → 0.5113 (+-0.024253) | 0.53825 → 0.52605 (+-0.0122) | 0.53901 → 0.5327 (+-0.0063113) | 0.53901 → 0.53609 (+-0.0029199) | 0.49102 → 0.53746 (+0.046443) | 0.25677 → 0.42814 (+0.17138) | 0.00067102 → 0.21572 (+0.21505) | 0.00067102 → 0.0071489 (+0.0064779) | 0.00067102 → 6.074e-5 (+-0.00061028) | 0.00067102 → 6.074e-5 (+-0.00061028) | 0.00067102 → 6.074e-5 (+-0.00061028) | 0.00067102 → 6.074e-5 (+-0.00061028) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53391 → 0.5016 (+-0.032319) | 0.53745 → 0.52018 (+-0.017279) | 0.53889 → 0.52914 (+-0.0097445) | 0.53896 → 0.534 (+-0.0049594) | 0.47025 → 0.53629 (+0.066039) | 0.25618 → 0.41628 (+0.1601) | 0.0075806 → 0.21931 (+0.21173) | 0.0075806 → 0.0045749 (+-0.0030057) | 0.0075806 → 0.0026865 (+-0.0048941) | 0.0075806 → 0.0026865 (+-0.0048941) | 0.0075806 → 0.0026865 (+-0.0048941) | 0.0075806 → 0.0026865 (+-0.0048941) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59962 → 0.59463 (+-0.0049847) | 0.59911 → 0.59707 (+-0.0020426) | 0.5991 → 0.59852 (+-0.000584) | 0.5991 → 0.59862 (+-0.0004822) | 0.34411 → 0.539 (+0.19489) | 0.0015616 → 0.20561 (+0.20405) | 0.0015616 → 0.0043054 (+0.0027438) | 0.0015616 → 0.0043054 (+0.0027438) | 0.0015616 → 0.0043054 (+0.0027438) | 0.0015616 → 0.0043054 (+0.0027438) | 0.0015616 → 0.0043054 (+0.0027438) | 0.0015616 → 0.0043054 (+0.0027438) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59927 → 0.59263 (+-0.0066327) | 0.59907 → 0.59599 (+-0.0030764) | 0.59906 → 0.59791 (+-0.0011436) | 0.59906 → 0.59833 (+-0.0007274) | 0.37225 → 0.5348 (+0.16255) | 0.0013921 → 0.22764 (+0.22625) | 0.0013921 → 0.0010024 (+-0.00038971) | 0.0013921 → 0.0010024 (+-0.00038971) | 0.0013921 → 0.0010024 (+-0.00038971) | 0.0013921 → 0.0010024 (+-0.00038971) | 0.0013921 → 0.0010024 (+-0.00038971) | 0.0013921 → 0.0010024 (+-0.00038971) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59856 → 0.58696 (+-0.011596) | 0.599 → 0.59351 (+-0.0054947) | 0.59898 → 0.59645 (+-0.0025302) | 0.59898 → 0.59764 (+-0.0013458) | 0.38872 → 0.53416 (+0.14544) | 0.049723 → 0.2709 (+0.22118) | 3.4112e-5 → 0.002429 (+0.0023949) | 3.4112e-5 → 0.002429 (+0.0023949) | 3.4112e-5 → 0.002429 (+0.0023949) | 3.4112e-5 → 0.002429 (+0.0023949) | 3.4112e-5 → 0.002429 (+0.0023949) | 3.4112e-5 → 0.002429 (+0.0023949) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65991 → 0.65765 (+-0.0022559) | 0.65914 → 0.65852 (+-0.0006212) | 0.65914 → 0.65872 (+-0.000425) | 0.65019 → 0.65889 (+0.0087005) | 0.10986 → 0.38756 (+0.2777) | 0.0021839 → 0.0024293 (+0.00024546) | 0.0021839 → 0.0024293 (+0.00024546) | 0.0021839 → 0.0024293 (+0.00024546) | 0.0021839 → 0.0024293 (+0.00024546) | 0.0021839 → 0.0024293 (+0.00024546) | 0.0021839 → 0.0024293 (+0.00024546) | 0.0021839 → 0.0024293 (+0.00024546) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65982 → 0.6566 (+-0.0032177) | 0.65909 → 0.65798 (+-0.0011129) | 0.65909 → 0.65849 (+-0.0005961) | 0.65114 → 0.65881 (+0.007673) | 0.16391 → 0.41797 (+0.25406) | 0.00041197 → 0.012762 (+0.01235) | 0.00041197 → 0.011403 (+0.010991) | 0.00041197 → 0.011403 (+0.010991) | 0.00041197 → 0.011403 (+0.010991) | 0.00041197 → 0.011403 (+0.010991) | 0.00041197 → 0.011403 (+0.010991) | 0.00041197 → 0.011403 (+0.010991) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65955 → 0.65397 (+-0.0055824) | 0.659 → 0.65694 (+-0.0020632) | 0.659 → 0.65809 (+-0.0009048) | 0.64287 → 0.65833 (+0.015456) | 0.24356 → 0.46831 (+0.22475) | 0.010921 → 0.076817 (+0.065896) | 0.010921 → 0.0038617 (+-0.0070595) | 0.010921 → 0.0038617 (+-0.0070595) | 0.010921 → 0.0038617 (+-0.0070595) | 0.010921 → 0.0038617 (+-0.0070595) | 0.010921 → 0.0038617 (+-0.0070595) | 0.010921 → 0.0038617 (+-0.0070595) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53996 → 0.53744 (+-0.0025218) | 0.53916 → 0.53855 (+-0.0006062) | 0.53916 → 0.53855 (+-0.0006062) | 0.5389 → 0.53905 (+0.0001454) | 0.13499 → 0.35921 (+0.22422) | 0.0025037 → 0.029576 (+0.027073) | 0.0025037 → 0.0028987 (+0.00039495) | 0.0025037 → 0.0028987 (+0.00039495) | 0.0025037 → 0.0028987 (+0.00039495) | 0.0025037 → 0.0028987 (+0.00039495) | 0.0025037 → 0.0028987 (+0.00039495) | 0.0025037 → 0.0028987 (+0.00039495) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53992 → 0.53683 (+-0.0030951) | 0.53913 → 0.53855 (+-0.0005835) | 0.53913 → 0.5386 (+-0.0005341) | 0.52922 → 0.53898 (+0.0097628) | 0.1399 → 0.35085 (+0.21095) | 0.00059676 → 0.029624 (+0.029027) | 0.00059676 → 0.00225 (+0.0016533) | 0.00059676 → 0.00225 (+0.0016533) | 0.00059676 → 0.00225 (+0.0016533) | 0.00059676 → 0.00225 (+0.0016533) | 0.00059676 → 0.00225 (+0.0016533) | 0.00059676 → 0.00225 (+0.0016533) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53967 → 0.53466 (+-0.0050113) | 0.53904 → 0.53759 (+-0.0014543) | 0.53904 → 0.53831 (+-0.0007301) | 0.50592 → 0.53884 (+0.032916) | 0.15577 → 0.33501 (+0.17924) | 0.00026164 → 0.044184 (+0.043922) | 0.00026164 → 0.0047522 (+0.0044906) | 0.00026164 → 0.0047522 (+0.0044906) | 0.00026164 → 0.0047522 (+0.0044906) | 0.00026164 → 0.0047522 (+0.0044906) | 0.00026164 → 0.0047522 (+0.0044906) | 0.00026164 → 0.0047522 (+0.0044906) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59999 → 0.5988 (+-0.0011865) | 0.59919 → 0.5988 (+-0.0003865) | 0.59919 → 0.599 (+-0.0001887) | 0.51524 → 0.599 (+0.083756) | 0.0050675 → 0.15062 (+0.14556) | 0.0050675 → 0.0098412 (+0.0047737) | 0.0050675 → 0.0098412 (+0.0047737) | 0.0050675 → 0.0098412 (+0.0047737) | 0.0050675 → 0.0098412 (+0.0047737) | 0.0050675 → 0.0098412 (+0.0047737) | 0.0050675 → 0.0098412 (+0.0047737) | 0.089461 → 0.0098412 (+-0.079619) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59998 → 0.59856 (+-0.0014256) | 0.59914 → 0.59879 (+-0.0003517) | 0.59914 → 0.59899 (+-0.0001539) | 0.50087 → 0.59321 (+0.092338) | 0.018281 → 0.17791 (+0.15963) | 0.018281 → 0.0040114 (+-0.01427) | 0.018281 → 0.0040114 (+-0.01427) | 0.018281 → 0.0040114 (+-0.01427) | 0.018281 → 0.0040114 (+-0.01427) | 0.018281 → 0.0040114 (+-0.01427) | 0.018281 → 0.0040114 (+-0.01427) | 0.069804 → 0.0040114 (+-0.065793) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59989 → 0.59726 (+-0.0026287) | 0.59904 → 0.59832 (+-0.0007287) | 0.59904 → 0.59865 (+-0.0003917) | 0.48162 → 0.57604 (+0.094416) | 0.0002838 → 0.21352 (+0.21323) | 0.0002838 → 0.0017979 (+0.0015141) | 0.0002838 → 0.0017979 (+0.0015141) | 0.0002838 → 0.0017979 (+0.0015141) | 0.0002838 → 0.0017979 (+0.0015141) | 0.0002838 → 0.0017979 (+0.0015141) | 0.0002838 → 0.0017979 (+0.0015141) | 0.0099036 → 0.0017979 (+-0.0081058) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65999 → 0.65874 (+-0.0012501) | 0.65921 → 0.65874 (+-0.0004707) | 0.65921 → 0.65874 (+-0.0004707) | 0.41277 → 0.58929 (+0.17652) | 0.032026 → 0.015016 (+-0.017009) | 0.032026 → 0.015016 (+-0.017009) | 0.032026 → 0.015016 (+-0.017009) | 0.032026 → 0.015016 (+-0.017009) | 0.032026 → 0.015016 (+-0.017009) | 0.032026 → 0.015016 (+-0.017009) | 0.032026 → 0.015016 (+-0.017009) | 0.35362 → 0.083831 (+-0.26978) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65999 → 0.65871 (+-0.0012794) | 0.65915 → 0.65873 (+-0.0004262) | 0.65915 → 0.6588 (+-0.0003531) | 0.41661 → 0.5827 (+0.1661) | 0.0025294 → 0.011254 (+0.0087248) | 0.0025294 → 0.011254 (+0.0087248) | 0.0025294 → 0.011254 (+0.0087248) | 0.0025294 → 0.011254 (+0.0087248) | 0.0025294 → 0.011254 (+0.0087248) | 0.0025294 → 0.011254 (+0.0087248) | 0.0025294 → 0.011254 (+0.0087248) | 0.30232 → 0.039938 (+-0.26238) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65994 → 0.65812 (+-0.0018161) | 0.65905 → 0.65841 (+-0.0006363) | 0.65905 → 0.65851 (+-0.0005408) | 0.4218 → 0.56851 (+0.14671) | 0.01512 → 0.072817 (+0.057697) | 0.01512 → 0.0035221 (+-0.011598) | 0.01512 → 0.0035221 (+-0.011598) | 0.01512 → 0.0035221 (+-0.011598) | 0.01512 → 0.0035221 (+-0.011598) | 0.01512 → 0.0035221 (+-0.011598) | 0.01512 → 0.0035221 (+-0.011598) | 0.20053 → 0.0035221 (+-0.19701) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53956 → 0.53179 (+-0.0077745) | 0.53911 → 0.53611 (+-0.0030029) | 0.53911 → 0.53776 (+-0.0013548) | 0.53911 → 0.53851 (+-0.000609) | 0.3185 → 0.47784 (+0.15934) | 0.057279 → 0.22961 (+0.17233) | 0.0019122 → 0.0040399 (+0.0021277) | 0.0019122 → 0.0040399 (+0.0021277) | 0.0019122 → 0.0040399 (+0.0021277) | 0.0019122 → 0.0040399 (+0.0021277) | 0.0019122 → 0.0040399 (+0.0021277) | 0.0019122 → 0.0040399 (+0.0021277) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.5394 → 0.53059 (+-0.0088081) | 0.53909 → 0.53549 (+-0.0035971) | 0.53909 → 0.53772 (+-0.0013709) | 0.53909 → 0.53849 (+-0.0006025) | 0.31754 → 0.4681 (+0.15056) | 0.053729 → 0.22837 (+0.17465) | 0.00087156 → 0.0012424 (+0.00037081) | 0.00087156 → 0.0012424 (+0.00037081) | 0.00087156 → 0.0012424 (+0.00037081) | 0.00087156 → 0.0012424 (+0.00037081) | 0.00087156 → 0.0012424 (+0.00037081) | 0.00087156 → 0.0012424 (+0.00037081) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53848 → 0.52585 (+-0.012631) | 0.53902 → 0.53279 (+-0.0062315) | 0.53902 → 0.5368 (+-0.0022209) | 0.53902 → 0.53806 (+-0.0009587) | 0.31369 → 0.44652 (+0.13283) | 0.059728 → 0.22935 (+0.16962) | 0.007268 → 0.0067708 (+-0.00049725) | 0.007268 → 0.0067708 (+-0.00049725) | 0.007268 → 0.0067708 (+-0.00049725) | 0.007268 → 0.0067708 (+-0.00049725) | 0.007268 → 0.0067708 (+-0.00049725) | 0.007268 → 0.0067708 (+-0.00049725) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59997 → 0.59752 (+-0.0024466) | 0.59916 → 0.59833 (+-0.0008271) | 0.59916 → 0.59833 (+-0.0008271) | 0.57924 → 0.59858 (+0.019346) | 0.11272 → 0.34456 (+0.23184) | 0.0052222 → 0.015171 (+0.009949) | 0.0052222 → 0.009207 (+0.0039848) | 0.0052222 → 0.009207 (+0.0039848) | 0.0052222 → 0.009207 (+0.0039848) | 0.0052222 → 0.009207 (+0.0039848) | 0.0052222 → 0.009207 (+0.0039848) | 0.0052222 → 0.009207 (+0.0039848) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59994 → 0.59674 (+-0.0031923) | 0.59912 → 0.59829 (+-0.00083) | 0.59912 → 0.59841 (+-0.0007027) | 0.57251 → 0.59856 (+0.026054) | 0.14522 → 0.36125 (+0.21603) | 0.012961 → 0.03178 (+0.018819) | 0.012961 → 0.0066495 (+-0.0063119) | 0.012961 → 0.0066495 (+-0.0063119) | 0.012961 → 0.0066495 (+-0.0063119) | 0.012961 → 0.0066495 (+-0.0063119) | 0.012961 → 0.0066495 (+-0.0063119) | 0.012961 → 0.0066495 (+-0.0063119) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.5997 → 0.5942 (+-0.0055001) | 0.59903 → 0.59745 (+-0.0015802) | 0.59903 → 0.59814 (+-0.0008877) | 0.55581 → 0.59831 (+0.042509) | 0.19381 → 0.37253 (+0.17872) | 0.0014684 → 0.077952 (+0.076484) | 0.0014684 → 0.0038097 (+0.0023413) | 0.0014684 → 0.0038097 (+0.0023413) | 0.0014684 → 0.0038097 (+0.0023413) | 0.0014684 → 0.0038097 (+0.0023413) | 0.0014684 → 0.0038097 (+0.0023413) | 0.0014684 → 0.0038097 (+0.0023413) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65998 → 0.65834 (+-0.0016404) | 0.65919 → 0.65834 (+-0.0008475) | 0.65919 → 0.65841 (+-0.0007778) | 0.53003 → 0.649 (+0.11897) | 0.0028106 → 0.15323 (+0.15042) | 0.0028106 → 0.010985 (+0.0081747) | 0.0028106 → 0.010985 (+0.0081747) | 0.0028106 → 0.010985 (+0.0081747) | 0.0028106 → 0.010985 (+0.0081747) | 0.0028106 → 0.010985 (+0.0081747) | 0.0028106 → 0.010985 (+0.0081747) | 0.12894 → 0.010985 (+-0.11795) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65997 → 0.65829 (+-0.0016799) | 0.65913 → 0.65829 (+-0.0008441) | 0.65913 → 0.65843 (+-0.0006991) | 0.53804 → 0.64661 (+0.10857) | 0.013263 → 0.20827 (+0.19501) | 0.013263 → 0.0067637 (+-0.0064992) | 0.013263 → 0.0067637 (+-0.0064992) | 0.013263 → 0.0067637 (+-0.0064992) | 0.013263 → 0.0067637 (+-0.0064992) | 0.013263 → 0.0067637 (+-0.0064992) | 0.013263 → 0.0067637 (+-0.0064992) | 0.067465 → 0.0067637 (+-0.060702) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65991 → 0.65685 (+-0.0030637) | 0.65903 → 0.65799 (+-0.0010414) | 0.65903 → 0.65832 (+-0.0007145) | 0.5292 → 0.63471 (+0.10551) | 0.056957 → 0.2703 (+0.21334) | 0.00051046 → 0.013717 (+0.013207) | 0.00051046 → 0.013717 (+0.013207) | 0.00051046 → 0.013717 (+0.013207) | 0.00051046 → 0.013717 (+0.013207) | 0.00051046 → 0.013717 (+0.013207) | 0.00051046 → 0.013717 (+0.013207) | 0.00051046 → 0.013717 (+0.013207) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53926 → 0.53247 (+-0.0067836) | 0.5391 → 0.53599 (+-0.0031062) | 0.53908 → 0.53795 (+-0.0011307) | 0.53908 → 0.53864 (+-0.0004408) | 0.3803 → 0.5073 (+0.127) | 0.062314 → 0.25194 (+0.18963) | 0.0028581 → 0.010394 (+0.0075364) | 0.0028581 → 0.0091583 (+0.0063003) | 0.0028581 → 0.0091583 (+0.0063003) | 0.0028581 → 0.0091583 (+0.0063003) | 0.0028581 → 0.0091583 (+0.0063003) | 0.0028581 → 0.0091583 (+0.0063003) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53887 → 0.53092 (+-0.0079562) | 0.53906 → 0.53508 (+-0.0039795) | 0.53906 → 0.53742 (+-0.0016329) | 0.53906 → 0.53838 (+-0.0006755) | 0.36155 → 0.48945 (+0.12791) | 0.059009 → 0.24191 (+0.1829) | 0.00027371 → 0.011903 (+0.01163) | 0.00027371 → 0.0085413 (+0.0082676) | 0.00027371 → 0.0085413 (+0.0082676) | 0.00027371 → 0.0085413 (+0.0082676) | 0.00027371 → 0.0085413 (+0.0082676) | 0.00027371 → 0.0085413 (+0.0082676) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53825 → 0.52764 (+-0.010613) | 0.53901 → 0.53376 (+-0.0052433) | 0.539 → 0.53626 (+-0.0027416) | 0.539 → 0.53781 (+-0.0011909) | 0.36022 → 0.4788 (+0.11858) | 0.070684 → 0.25157 (+0.18088) | 0.0055488 → 0.00065477 (+-0.004894) | 0.0055488 → 0.00065477 (+-0.004894) | 0.0055488 → 0.00065477 (+-0.004894) | 0.0055488 → 0.00065477 (+-0.004894) | 0.0055488 → 0.00065477 (+-0.004894) | 0.0055488 → 0.00065477 (+-0.004894) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59989 → 0.59733 (+-0.0025557) | 0.59913 → 0.59833 (+-0.0008088) | 0.59913 → 0.59887 (+-0.0002647) | 0.59913 → 0.59896 (+-0.0001769) | 0.15083 → 0.37749 (+0.22666) | 0.012585 → 0.0053575 (+-0.007228) | 0.012585 → 0.0053575 (+-0.007228) | 0.012585 → 0.0053575 (+-0.007228) | 0.012585 → 0.0053575 (+-0.007228) | 0.012585 → 0.0053575 (+-0.007228) | 0.012585 → 0.0053575 (+-0.007228) | 0.012585 → 0.0053575 (+-0.007228) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59978 → 0.59642 (+-0.0033567) | 0.59908 → 0.59789 (+-0.0011927) | 0.59908 → 0.5985 (+-0.0005826) | 0.59908 → 0.5989 (+-0.0001804) | 0.16868 → 0.37932 (+0.21064) | 0.0092861 → 0.020811 (+0.011525) | 0.0092861 → 0.0049258 (+-0.0043603) | 0.0092861 → 0.0049258 (+-0.0043603) | 0.0092861 → 0.0049258 (+-0.0043603) | 0.0092861 → 0.0049258 (+-0.0043603) | 0.0092861 → 0.0049258 (+-0.0043603) | 0.0092861 → 0.0049258 (+-0.0043603) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59955 → 0.59464 (+-0.0049084) | 0.599 → 0.59707 (+-0.0019279) | 0.599 → 0.59809 (+-0.0009068) | 0.59021 → 0.5987 (+0.0084975) | 0.21387 → 0.40536 (+0.19149) | 0.0050881 → 0.070884 (+0.065796) | 0.0050881 → 0.0071012 (+0.0020131) | 0.0050881 → 0.0071012 (+0.0020131) | 0.0050881 → 0.0071012 (+0.0020131) | 0.0050881 → 0.0071012 (+0.0020131) | 0.0050881 → 0.0071012 (+0.0020131) | 0.0050881 → 0.0071012 (+0.0020131) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65997 → 0.65856 (+-0.001415) | 0.65915 → 0.65879 (+-0.000363) | 0.65915 → 0.65897 (+-0.0001873) | 0.59886 → 0.65897 (+0.060109) | 0.0072746 → 0.16615 (+0.15887) | 0.0072746 → 0.0082147 (+0.00094013) | 0.0072746 → 0.0082147 (+0.00094013) | 0.0072746 → 0.0082147 (+0.00094013) | 0.0072746 → 0.0082147 (+0.00094013) | 0.0072746 → 0.0082147 (+0.00094013) | 0.0072746 → 0.0082147 (+0.00094013) | 0.14336 → 0.0082147 (+-0.13515) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65995 → 0.65788 (+-0.0020684) | 0.65909 → 0.65845 (+-0.0006385) | 0.65909 → 0.65875 (+-0.0003329) | 0.59664 → 0.65892 (+0.062281) | 0.0016012 → 0.20586 (+0.20426) | 0.0016012 → 0.0002608 (+-0.0013404) | 0.0016012 → 0.0002608 (+-0.0013404) | 0.0016012 → 0.0002608 (+-0.0013404) | 0.0016012 → 0.0002608 (+-0.0013404) | 0.0016012 → 0.0002608 (+-0.0013404) | 0.0016012 → 0.0002608 (+-0.0013404) | 0.069822 → 0.0002608 (+-0.069562) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65984 → 0.65692 (+-0.0029168) | 0.65899 → 0.65815 (+-0.0008441) | 0.65899 → 0.65853 (+-0.0004562) | 0.59355 → 0.65873 (+0.065186) | 0.045232 → 0.27933 (+0.2341) | 0.00054882 → 0.0057847 (+0.0052359) | 0.00054882 → 0.0057847 (+0.0052359) | 0.00054882 → 0.0057847 (+0.0052359) | 0.00054882 → 0.0057847 (+0.0052359) | 0.00054882 → 0.0057847 (+0.0052359) | 0.00054882 → 0.0057847 (+0.0052359) | 0.00054882 → 0.0057847 (+0.0052359) |

### channel-eye link leg: T-18, columns 25–36 of 41

| Corner | `eye_mx_05` (V) | `eye_mx_06` (V) | `eye_mx_07` (V) | `eye_mx_08` (V) | `eye_mx_09` (V) | `eye_mx_10` (V) | `eye_mx_11` (V) | `eye_mx_12` (V) | `eye_mx_13` (V) | `eye_mx_14` (V) | `eye_mx_15` (V) | `eye_mx_16` (V) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0045569 → 0.0012833 (+-0.0032736) | 0.25082 → 0.0012833 (+-0.24954) | 0.42643 → 0.23331 (+-0.19312) | 0.50305 → 0.38881 (+-0.11424) | 0.52769 → 0.47032 (+-0.057374) | 0.53572 → 0.50708 (+-0.028645) | 0.53866 → 0.525 (+-0.01366) | 0.53953 → 0.53256 (+-0.0069662) | 0.53953 → 0.53656 (+-0.0029646) | 0.53953 → 0.53809 (+-0.0014336) | 0.53953 → 0.53874 (+-0.0007841) | 0.53953 → 0.53874 (+-0.0007841) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 6.4943e-5 → 0.0046283 (+0.0045634) | 0.24772 → 0.0046283 (+-0.24309) | 0.42211 → 0.23248 (+-0.18963) | 0.49829 → 0.38535 (+-0.11294) | 0.52511 → 0.46685 (+-0.058262) | 0.53446 → 0.50451 (+-0.02995) | 0.53814 → 0.52342 (+-0.014725) | 0.5393 → 0.53145 (+-0.0078587) | 0.5393 → 0.53597 (+-0.00333) | 0.5393 → 0.53787 (+-0.0014299) | 0.5393 → 0.53872 (+-0.0005876) | 0.5393 → 0.53872 (+-0.0005876) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.006696 → 0.00083835 (+-0.0058577) | 0.22045 → 0.00083835 (+-0.21961) | 0.39529 → 0.21236 (+-0.18294) | 0.48275 → 0.36262 (+-0.12013) | 0.51841 → 0.44901 (+-0.069405) | 0.53156 → 0.49261 (+-0.038947) | 0.53703 → 0.51654 (+-0.020486) | 0.53883 → 0.52721 (+-0.011621) | 0.53903 → 0.53351 (+-0.0055186) | 0.53903 → 0.53663 (+-0.0023993) | 0.53903 → 0.53808 (+-0.0009528) | 0.53903 → 0.53808 (+-0.0009528) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.2567 → 7.5969e-5 (+-0.25663) | 0.50282 → 0.31143 (+-0.19139) | 0.57106 → 0.47524 (+-0.09582) | 0.59191 → 0.55055 (+-0.041361) | 0.59769 → 0.57819 (+-0.019498) | 0.59932 → 0.59034 (+-0.0089746) | 0.59981 → 0.59562 (+-0.0041984) | 0.59993 → 0.59769 (+-0.0022479) | 0.59993 → 0.59858 (+-0.0013507) | 0.59993 → 0.59899 (+-0.0009398) | 0.59993 → 0.59899 (+-0.0009398) | 0.59993 → 0.59899 (+-0.0009398) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.22647 → 0.0047927 (+-0.22168) | 0.48254 → 0.27959 (+-0.20295) | 0.56187 → 0.45634 (+-0.10553) | 0.58818 → 0.53985 (+-0.048331) | 0.59635 → 0.57308 (+-0.023273) | 0.59882 → 0.58744 (+-0.011378) | 0.59965 → 0.59427 (+-0.0053852) | 0.59988 → 0.59695 (+-0.0029287) | 0.59988 → 0.59823 (+-0.0016409) | 0.59988 → 0.59891 (+-0.0009697) | 0.59988 → 0.59891 (+-0.0009697) | 0.59988 → 0.59891 (+-0.0009697) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.16988 → 0.00046099 (+-0.16942) | 0.42797 → 0.22108 (+-0.20689) | 0.54056 → 0.41149 (+-0.12906) | 0.58054 → 0.51169 (+-0.068854) | 0.59379 → 0.55824 (+-0.035555) | 0.59777 → 0.5792 (+-0.018569) | 0.59928 → 0.58996 (+-0.0093142) | 0.59973 → 0.59458 (+-0.0051479) | 0.59973 → 0.59747 (+-0.0022601) | 0.59973 → 0.5985 (+-0.0012346) | 0.59973 → 0.59874 (+-0.0009974) | 0.59973 → 0.59874 (+-0.0009974) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.49966 → 0.24852 (+-0.25114) | 0.62126 → 0.51503 (+-0.10623) | 0.65027 → 0.60054 (+-0.049726) | 0.65751 → 0.63783 (+-0.019684) | 0.65942 → 0.65034 (+-0.009081) | 0.65983 → 0.65552 (+-0.0043096) | 0.65994 → 0.65763 (+-0.0023132) | 0.65998 → 0.65873 (+-0.0012554) | 0.65998 → 0.65891 (+-0.0010698) | 0.65998 → 0.65899 (+-0.0009866) | 0.65998 → 0.65899 (+-0.0009866) | 0.65998 → 0.65899 (+-0.0009866) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.45333 → 0.19668 (+-0.25665) | 0.60513 → 0.4788 (+-0.12634) | 0.64481 → 0.58408 (+-0.060728) | 0.65572 → 0.63018 (+-0.025539) | 0.65886 → 0.64665 (+-0.012211) | 0.65964 → 0.65388 (+-0.005758) | 0.65991 → 0.65689 (+-0.0030146) | 0.65997 → 0.65829 (+-0.0016734) | 0.65997 → 0.65865 (+-0.0013131) | 0.65997 → 0.65882 (+-0.0011444) | 0.65997 → 0.65895 (+-0.0010211) | 0.65997 → 0.65895 (+-0.0010211) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.36375 → 0.11514 (+-0.24861) | 0.56785 → 0.40437 (+-0.16349) | 0.63342 → 0.54494 (+-0.088473) | 0.6519 → 0.60969 (+-0.042207) | 0.65751 → 0.63686 (+-0.020658) | 0.6592 → 0.64859 (+-0.010606) | 0.65976 → 0.65472 (+-0.0050424) | 0.6599 → 0.65708 (+-0.0028211) | 0.6599 → 0.65807 (+-0.0018314) | 0.6599 → 0.65864 (+-0.001268) | 0.6599 → 0.65864 (+-0.001268) | 0.6599 → 0.65864 (+-0.001268) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0015198 → 0.00017657 (+-0.0013433) | 0.0015198 → 0.00017657 (+-0.0013433) | 0.22366 → 0.00017657 (+-0.22348) | 0.39886 → 0.17021 (+-0.22865) | 0.48636 → 0.33335 (+-0.15301) | 0.51879 → 0.43141 (+-0.087381) | 0.53208 → 0.48929 (+-0.042788) | 0.53678 → 0.5143 (+-0.02248) | 0.53881 → 0.52782 (+-0.010996) | 0.53903 → 0.53392 (+-0.0051066) | 0.53903 → 0.53682 (+-0.0022071) | 0.53903 → 0.53789 (+-0.0011442) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00067102 → 6.074e-5 (+-0.00061028) | 0.00067415 → 6.074e-5 (+-0.00061341) | 0.21569 → 6.074e-5 (+-0.21563) | 0.38971 → 0.1636 (+-0.22612) | 0.4803 → 0.32525 (+-0.15505) | 0.51412 → 0.42467 (+-0.089449) | 0.5297 → 0.48458 (+-0.045122) | 0.53556 → 0.5113 (+-0.024253) | 0.53825 → 0.52605 (+-0.0122) | 0.53901 → 0.5327 (+-0.0063113) | 0.53901 → 0.53609 (+-0.0029199) | 0.53901 → 0.53746 (+-0.0015463) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.0075806 → 0.0026865 (+-0.0048941) | 0.0080911 → 0.0026865 (+-0.0054046) | 0.19629 → 0.0026865 (+-0.19361) | 0.36346 → 0.15287 (+-0.21059) | 0.46075 → 0.30553 (+-0.15522) | 0.50546 → 0.40567 (+-0.099794) | 0.52644 → 0.4701 (+-0.056337) | 0.53391 → 0.5016 (+-0.032319) | 0.53745 → 0.52018 (+-0.017279) | 0.53889 → 0.52914 (+-0.0097445) | 0.53896 → 0.534 (+-0.0049594) | 0.53896 → 0.53629 (+-0.0026634) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.016563 → 0.0043054 (+-0.012257) | 0.34514 → 0.065319 (+-0.27982) | 0.51645 → 0.32128 (+-0.19517) | 0.57217 → 0.47622 (+-0.095953) | 0.59054 → 0.54594 (+-0.044604) | 0.59665 → 0.57552 (+-0.021128) | 0.59894 → 0.58914 (+-0.009799) | 0.59962 → 0.59463 (+-0.0049847) | 0.59962 → 0.59707 (+-0.002552) | 0.59962 → 0.59852 (+-0.0010999) | 0.59962 → 0.59862 (+-0.0009981) | 0.59962 → 0.59862 (+-0.0009981) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012707 → 0.0010024 (+-0.011705) | 0.29967 → 0.024019 (+-0.27565) | 0.49003 → 0.28023 (+-0.2098) | 0.56118 → 0.44885 (+-0.11234) | 0.58571 → 0.53156 (+-0.054156) | 0.5945 → 0.56806 (+-0.026446) | 0.59809 → 0.58538 (+-0.01271) | 0.59927 → 0.59263 (+-0.0066327) | 0.59927 → 0.59599 (+-0.0032724) | 0.59927 → 0.59791 (+-0.0013518) | 0.59927 → 0.59833 (+-0.0009356) | 0.59927 → 0.59833 (+-0.0009356) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 3.4112e-5 → 0.002429 (+0.0023949) | 0.22953 → 0.0047444 (+-0.22478) | 0.43625 → 0.21938 (+-0.21687) | 0.53871 → 0.39789 (+-0.14082) | 0.57788 → 0.49944 (+-0.078443) | 0.59082 → 0.54924 (+-0.041577) | 0.59653 → 0.57553 (+-0.020992) | 0.59856 → 0.58696 (+-0.011596) | 0.599 → 0.59351 (+-0.0054947) | 0.599 → 0.59645 (+-0.0025488) | 0.599 → 0.59764 (+-0.0013644) | 0.599 → 0.59764 (+-0.0013644) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.3037 → 0.012452 (+-0.29125) | 0.56939 → 0.36595 (+-0.20344) | 0.63186 → 0.53795 (+-0.093914) | 0.65163 → 0.61373 (+-0.037906) | 0.65752 → 0.63986 (+-0.01766) | 0.65922 → 0.65063 (+-0.0085886) | 0.65978 → 0.65549 (+-0.0042943) | 0.65991 → 0.65765 (+-0.0022559) | 0.65991 → 0.65852 (+-0.0013889) | 0.65991 → 0.65872 (+-0.0011927) | 0.65991 → 0.65889 (+-0.0010187) | 0.65991 → 0.65889 (+-0.0010187) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.22983 → 0.011403 (+-0.21843) | 0.52955 → 0.29396 (+-0.23559) | 0.61751 → 0.50043 (+-0.11708) | 0.64595 → 0.59529 (+-0.050657) | 0.65541 → 0.63174 (+-0.023664) | 0.65842 → 0.64685 (+-0.011574) | 0.6595 → 0.65354 (+-0.0059675) | 0.65982 → 0.6566 (+-0.0032177) | 0.65982 → 0.65798 (+-0.0018386) | 0.65982 → 0.65849 (+-0.0013218) | 0.65982 → 0.65881 (+-0.0010022) | 0.65982 → 0.65881 (+-0.0010022) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.13508 → 0.0038617 (+-0.13122) | 0.44251 → 0.19437 (+-0.24814) | 0.58743 → 0.42784 (+-0.15959) | 0.63564 → 0.55329 (+-0.082354) | 0.65124 → 0.61084 (+-0.040398) | 0.65664 → 0.63599 (+-0.020647) | 0.65884 → 0.64864 (+-0.010199) | 0.65955 → 0.65397 (+-0.0055824) | 0.65955 → 0.65694 (+-0.0026162) | 0.65955 → 0.65809 (+-0.0014578) | 0.65955 → 0.65833 (+-0.001224) | 0.65955 → 0.65833 (+-0.001224) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.19532 → 0.0028987 (+-0.19242) | 0.43885 → 0.26421 (+-0.17464) | 0.51079 → 0.41435 (+-0.096442) | 0.53233 → 0.48772 (+-0.044605) | 0.53802 → 0.51634 (+-0.021679) | 0.53943 → 0.52923 (+-0.010196) | 0.53986 → 0.53511 (+-0.004751) | 0.53996 → 0.53744 (+-0.0025218) | 0.53996 → 0.53855 (+-0.001404) | 0.53996 → 0.53855 (+-0.001404) | 0.53996 → 0.53905 (+-0.000909) | 0.53996 → 0.53905 (+-0.000909) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.19675 → 0.00225 (+-0.1945) | 0.42859 → 0.25672 (+-0.17187) | 0.50525 → 0.40706 (+-0.098185) | 0.52992 → 0.48207 (+-0.047849) | 0.53715 → 0.51319 (+-0.023961) | 0.53912 → 0.52721 (+-0.011908) | 0.53976 → 0.53407 (+-0.0056928) | 0.53992 → 0.53683 (+-0.0030951) | 0.53992 → 0.53855 (+-0.0013769) | 0.53992 → 0.5386 (+-0.0013275) | 0.53992 → 0.53898 (+-0.0009407) | 0.53992 → 0.53898 (+-0.0009407) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.17586 → 0.0047522 (+-0.1711) | 0.39199 → 0.22529 (+-0.1667) | 0.4856 → 0.37905 (+-0.10654) | 0.52083 → 0.46219 (+-0.058635) | 0.53345 → 0.50185 (+-0.031597) | 0.53759 → 0.52048 (+-0.01711) | 0.53919 → 0.53033 (+-0.0088556) | 0.53967 → 0.53466 (+-0.0050113) | 0.53967 → 0.53759 (+-0.0020849) | 0.53967 → 0.53831 (+-0.0013607) | 0.53967 → 0.53884 (+-0.0008365) | 0.53967 → 0.53884 (+-0.0008365) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.4552 → 0.24135 (+-0.21385) | 0.56972 → 0.46833 (+-0.1014) | 0.59341 → 0.54421 (+-0.049206) | 0.59852 → 0.57857 (+-0.019947) | 0.59972 → 0.59062 (+-0.009104) | 0.59993 → 0.59572 (+-0.0042009) | 0.59997 → 0.59819 (+-0.0017786) | 0.59999 → 0.5988 (+-0.0011865) | 0.59999 → 0.5988 (+-0.0011865) | 0.59999 → 0.599 (+-0.0009887) | 0.59999 → 0.599 (+-0.0009887) | 0.59999 → 0.599 (+-0.0009887) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.42845 → 0.21465 (+-0.21381) | 0.55742 → 0.44595 (+-0.11147) | 0.58963 → 0.53305 (+-0.056586) | 0.59739 → 0.57281 (+-0.02458) | 0.59942 → 0.58767 (+-0.011749) | 0.59986 → 0.59428 (+-0.0055785) | 0.59996 → 0.59745 (+-0.0025169) | 0.59998 → 0.59856 (+-0.0014256) | 0.59998 → 0.59879 (+-0.0011907) | 0.59998 → 0.59899 (+-0.0009929) | 0.59998 → 0.59899 (+-0.0009929) | 0.59998 → 0.59899 (+-0.0009929) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.36564 → 0.15997 (+-0.20567) | 0.52333 → 0.39417 (+-0.12916) | 0.57668 → 0.50417 (+-0.07251) | 0.59277 → 0.55678 (+-0.035992) | 0.59786 → 0.57958 (+-0.018277) | 0.59929 → 0.58972 (+-0.009566) | 0.59977 → 0.59519 (+-0.0045824) | 0.59989 → 0.59726 (+-0.0026287) | 0.59989 → 0.59832 (+-0.0015731) | 0.59989 → 0.59865 (+-0.0012361) | 0.59989 → 0.59865 (+-0.0012361) | 0.59989 → 0.59865 (+-0.0012361) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.60013 → 0.43073 (+-0.1694) | 0.64939 → 0.58468 (+-0.064709) | 0.65819 → 0.62895 (+-0.029243) | 0.65966 → 0.64825 (+-0.01141) | 0.65987 → 0.65519 (+-0.0046805) | 0.65996 → 0.65779 (+-0.002168) | 0.65997 → 0.65874 (+-0.0012388) | 0.65999 → 0.65874 (+-0.0012501) | 0.65999 → 0.65874 (+-0.0012501) | 0.65999 → 0.65874 (+-0.0012501) | 0.65999 → 0.65874 (+-0.0012501) | 0.65999 → 0.65874 (+-0.0012501) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.57325 → 0.39312 (+-0.18013) | 0.64148 → 0.56356 (+-0.077919) | 0.65639 → 0.61987 (+-0.036525) | 0.65922 → 0.64374 (+-0.015476) | 0.65982 → 0.65316 (+-0.0066566) | 0.65994 → 0.6568 (+-0.0031431) | 0.65997 → 0.65844 (+-0.0015319) | 0.65999 → 0.65871 (+-0.0012794) | 0.65999 → 0.65873 (+-0.0012582) | 0.65999 → 0.6588 (+-0.0011851) | 0.65999 → 0.6588 (+-0.0011851) | 0.65999 → 0.6588 (+-0.0011851) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.51096 → 0.32057 (+-0.19039) | 0.61797 → 0.51563 (+-0.10235) | 0.64902 → 0.59679 (+-0.052234) | 0.65692 → 0.63216 (+-0.024754) | 0.65917 → 0.64725 (+-0.011921) | 0.65973 → 0.65383 (+-0.0059075) | 0.65989 → 0.65715 (+-0.0027368) | 0.65994 → 0.65812 (+-0.0018161) | 0.65994 → 0.65841 (+-0.0015232) | 0.65994 → 0.65851 (+-0.0014277) | 0.65994 → 0.65851 (+-0.0014277) | 0.65994 → 0.65851 (+-0.0014277) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0019122 → 0.0040399 (+0.0021277) | 0.23838 → 0.0061937 (+-0.23219) | 0.41372 → 0.22828 (+-0.18544) | 0.49757 → 0.3832 (+-0.11437) | 0.52664 → 0.46527 (+-0.061367) | 0.53552 → 0.50451 (+-0.031018) | 0.53871 → 0.52357 (+-0.015137) | 0.53956 → 0.53179 (+-0.0077745) | 0.53956 → 0.53611 (+-0.003452) | 0.53956 → 0.53776 (+-0.0018039) | 0.53956 → 0.53851 (+-0.0010581) | 0.53956 → 0.53851 (+-0.0010581) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00087156 → 0.0012424 (+0.00037081) | 0.23463 → 0.017168 (+-0.21747) | 0.40891 → 0.22715 (+-0.18175) | 0.49347 → 0.37935 (+-0.11412) | 0.52446 → 0.46174 (+-0.062717) | 0.53452 → 0.50181 (+-0.032712) | 0.53831 → 0.52189 (+-0.016415) | 0.5394 → 0.53059 (+-0.0088081) | 0.5394 → 0.53549 (+-0.0039062) | 0.5394 → 0.53772 (+-0.0016826) | 0.5394 → 0.53849 (+-0.0009142) | 0.5394 → 0.53849 (+-0.0009142) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.007268 → 0.0067708 (+-0.00049725) | 0.20632 → 0.0093183 (+-0.197) | 0.38078 → 0.20649 (+-0.17429) | 0.47396 → 0.35486 (+-0.11911) | 0.51439 → 0.44281 (+-0.07158) | 0.52966 → 0.48876 (+-0.040891) | 0.53624 → 0.51433 (+-0.021909) | 0.53848 → 0.52585 (+-0.012631) | 0.53902 → 0.53279 (+-0.0062315) | 0.53902 → 0.5368 (+-0.0022265) | 0.53902 → 0.53806 (+-0.0009643) | 0.53902 → 0.53806 (+-0.0009643) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.25167 → 0.009207 (+-0.24246) | 0.49622 → 0.31452 (+-0.1817) | 0.57337 → 0.47234 (+-0.10103) | 0.59331 → 0.54918 (+-0.044134) | 0.59847 → 0.5774 (+-0.021066) | 0.59958 → 0.58999 (+-0.009592) | 0.5999 → 0.5955 (+-0.0044014) | 0.59997 → 0.59752 (+-0.0024466) | 0.59997 → 0.59833 (+-0.0016377) | 0.59997 → 0.59833 (+-0.0016377) | 0.59997 → 0.59858 (+-0.0013854) | 0.59997 → 0.59858 (+-0.0013854) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.21936 → 0.0066495 (+-0.21271) | 0.47148 → 0.28174 (+-0.18973) | 0.56322 → 0.45258 (+-0.11064) | 0.58982 → 0.53796 (+-0.051867) | 0.59736 → 0.57198 (+-0.02538) | 0.59922 → 0.58688 (+-0.012345) | 0.5998 → 0.59407 (+-0.0057298) | 0.59994 → 0.59674 (+-0.0031923) | 0.59994 → 0.59829 (+-0.0016487) | 0.59994 → 0.59841 (+-0.0015214) | 0.59994 → 0.59856 (+-0.0013734) | 0.59994 → 0.59856 (+-0.0013734) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.16112 → 0.0038097 (+-0.15731) | 0.41326 → 0.22069 (+-0.19257) | 0.53405 → 0.40619 (+-0.12785) | 0.57771 → 0.50817 (+-0.06954) | 0.59277 → 0.55623 (+-0.03654) | 0.59748 → 0.57803 (+-0.019457) | 0.5992 → 0.58941 (+-0.0097891) | 0.5997 → 0.5942 (+-0.0055001) | 0.5997 → 0.59745 (+-0.0022531) | 0.5997 → 0.59814 (+-0.0015606) | 0.5997 → 0.59831 (+-0.0013892) | 0.5997 → 0.59831 (+-0.0013892) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.49657 → 0.25127 (+-0.2453) | 0.62735 → 0.51496 (+-0.11238) | 0.65349 → 0.59999 (+-0.053499) | 0.65856 → 0.63746 (+-0.021106) | 0.6597 → 0.65047 (+-0.0092326) | 0.6599 → 0.65553 (+-0.0043739) | 0.65997 → 0.65803 (+-0.0019358) | 0.65998 → 0.65834 (+-0.0016404) | 0.65998 → 0.65834 (+-0.0016404) | 0.65998 → 0.65841 (+-0.0015707) | 0.65998 → 0.65841 (+-0.0015707) | 0.65998 → 0.65841 (+-0.0015707) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.44285 → 0.19903 (+-0.24382) | 0.60817 → 0.47794 (+-0.13023) | 0.64851 → 0.58281 (+-0.0657) | 0.65729 → 0.6295 (+-0.027798) | 0.65935 → 0.64659 (+-0.012755) | 0.65983 → 0.6538 (+-0.0060289) | 0.65996 → 0.65717 (+-0.0027861) | 0.65997 → 0.65829 (+-0.0016799) | 0.65997 → 0.65829 (+-0.0016799) | 0.65997 → 0.65843 (+-0.0015349) | 0.65997 → 0.65843 (+-0.0015349) | 0.65997 → 0.65843 (+-0.0015349) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.35219 → 0.1196 (+-0.2326) | 0.56004 → 0.40144 (+-0.1586) | 0.63106 → 0.54235 (+-0.088712) | 0.65155 → 0.60815 (+-0.043396) | 0.6576 → 0.6362 (+-0.0214) | 0.65926 → 0.64827 (+-0.010986) | 0.65979 → 0.65456 (+-0.005229) | 0.65991 → 0.65685 (+-0.0030637) | 0.65991 → 0.65799 (+-0.0019211) | 0.65991 → 0.65832 (+-0.0015942) | 0.65991 → 0.65832 (+-0.0015942) | 0.65991 → 0.65832 (+-0.0015942) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0028581 → 0.0091583 (+0.0063003) | 0.25232 → 0.0091583 (+-0.24317) | 0.41968 → 0.23472 (+-0.18495) | 0.49556 → 0.39294 (+-0.10261) | 0.52405 → 0.47411 (+-0.049947) | 0.53406 → 0.50795 (+-0.026108) | 0.53801 → 0.52523 (+-0.012788) | 0.53926 → 0.53247 (+-0.0067836) | 0.53926 → 0.53599 (+-0.0032647) | 0.53926 → 0.53795 (+-0.0013028) | 0.53926 → 0.53864 (+-0.0006129) | 0.53926 → 0.53864 (+-0.0006129) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00027371 → 0.0085413 (+0.0082676) | 0.24472 → 0.0085413 (+-0.23618) | 0.40935 → 0.22849 (+-0.18086) | 0.48818 → 0.38583 (+-0.10234) | 0.52012 → 0.46733 (+-0.05279) | 0.53208 → 0.50331 (+-0.028762) | 0.53716 → 0.52247 (+-0.014684) | 0.53887 → 0.53092 (+-0.0079562) | 0.53906 → 0.53508 (+-0.0039795) | 0.53906 → 0.53742 (+-0.0016377) | 0.53906 → 0.53838 (+-0.0006803) | 0.53906 → 0.53838 (+-0.0006803) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.0055488 → 0.00065477 (+-0.004894) | 0.22154 → 0.0065143 (+-0.21503) | 0.39421 → 0.20691 (+-0.1873) | 0.47829 → 0.36217 (+-0.11612) | 0.51479 → 0.45001 (+-0.064789) | 0.5293 → 0.4934 (+-0.035903) | 0.53589 → 0.51711 (+-0.018771) | 0.53825 → 0.52764 (+-0.010613) | 0.53901 → 0.53376 (+-0.0052433) | 0.53901 → 0.53626 (+-0.002749) | 0.53901 → 0.53781 (+-0.0011983) | 0.53901 → 0.53781 (+-0.0011983) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.26194 → 0.0068466 (+-0.25509) | 0.4904 → 0.3076 (+-0.18281) | 0.56493 → 0.47744 (+-0.087486) | 0.58931 → 0.55 (+-0.039314) | 0.5968 → 0.57774 (+-0.019062) | 0.59895 → 0.58957 (+-0.0093838) | 0.59971 → 0.59501 (+-0.0046993) | 0.59989 → 0.59733 (+-0.0025557) | 0.59989 → 0.59833 (+-0.0015629) | 0.59989 → 0.59887 (+-0.0010188) | 0.59989 → 0.59896 (+-0.000931) | 0.59989 → 0.59896 (+-0.000931) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.22652 → 0.0049258 (+-0.22159) | 0.4653 → 0.27128 (+-0.19402) | 0.55307 → 0.45594 (+-0.097129) | 0.58419 → 0.53811 (+-0.04609) | 0.59483 → 0.57143 (+-0.023397) | 0.59817 → 0.58632 (+-0.011853) | 0.59943 → 0.59337 (+-0.0060637) | 0.59978 → 0.59642 (+-0.0033567) | 0.59978 → 0.59789 (+-0.0018953) | 0.59978 → 0.5985 (+-0.0012852) | 0.59978 → 0.5989 (+-0.000883) | 0.59978 → 0.5989 (+-0.000883) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.16618 → 0.0071012 (+-0.15908) | 0.42841 → 0.21179 (+-0.21662) | 0.53466 → 0.40945 (+-0.12521) | 0.57587 → 0.51081 (+-0.065063) | 0.59131 → 0.558 (+-0.033316) | 0.59668 → 0.57913 (+-0.017547) | 0.59885 → 0.58993 (+-0.0089227) | 0.59955 → 0.59464 (+-0.0049084) | 0.59955 → 0.59707 (+-0.002478) | 0.59955 → 0.59809 (+-0.0014569) | 0.59955 → 0.5987 (+-0.0008437) | 0.59955 → 0.5987 (+-0.0008437) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.48957 → 0.24693 (+-0.24263) | 0.61397 → 0.51323 (+-0.10074) | 0.64777 → 0.59936 (+-0.048414) | 0.65654 → 0.63614 (+-0.020397) | 0.65911 → 0.64932 (+-0.0097888) | 0.65973 → 0.65471 (+-0.0050166) | 0.65991 → 0.6572 (+-0.0027075) | 0.65997 → 0.65856 (+-0.001415) | 0.65997 → 0.65879 (+-0.0011813) | 0.65997 → 0.65897 (+-0.0010056) | 0.65997 → 0.65897 (+-0.0010056) | 0.65997 → 0.65897 (+-0.0010056) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.44472 → 0.18935 (+-0.25537) | 0.59374 → 0.47428 (+-0.11946) | 0.64052 → 0.58226 (+-0.058257) | 0.65397 → 0.6277 (+-0.026275) | 0.65828 → 0.64562 (+-0.012663) | 0.65943 → 0.65274 (+-0.0066846) | 0.65984 → 0.65625 (+-0.0035909) | 0.65995 → 0.65788 (+-0.0020684) | 0.65995 → 0.65845 (+-0.0014984) | 0.65995 → 0.65875 (+-0.0011928) | 0.65995 → 0.65892 (+-0.0010259) | 0.65995 → 0.65892 (+-0.0010259) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.36369 → 0.10189 (+-0.26181) | 0.5612 → 0.39872 (+-0.16248) | 0.62729 → 0.5427 (+-0.084592) | 0.64892 → 0.60863 (+-0.040285) | 0.65641 → 0.6363 (+-0.020113) | 0.65874 → 0.64832 (+-0.01042) | 0.65961 → 0.65457 (+-0.0050329) | 0.65984 → 0.65692 (+-0.0029168) | 0.65984 → 0.65815 (+-0.0016929) | 0.65984 → 0.65853 (+-0.001305) | 0.65984 → 0.65873 (+-0.0011048) | 0.65984 → 0.65873 (+-0.0011048) |

### channel-eye link leg: T-18, columns 37–41 of 41

| Corner | `eye_mx_17` (V) | `eye_mx_18` (V) | `eye_h_best_v` (V) | `t18_eye_windows_open` (count) | `t18_eye_height_ok_v` (V) |
|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53953 → 0.53874 (+-0.0007841) | 0.53953 → 0.53874 (+-0.0007841) | 0.53953 → 0.53874 (+-0.0007841) | 11 → 11 (+0) | 0.53953 → 0.53874 (+-0.0007841) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.5393 → 0.53872 (+-0.0005876) | 0.5393 → 0.53872 (+-0.0005876) | 0.5393 → 0.53872 (+-0.0005876) | 11 → 11 (+0) | 0.5393 → 0.53872 (+-0.0005876) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53903 → 0.53808 (+-0.0009528) | 0.53903 → 0.53808 (+-0.0009528) | 0.53903 → 0.53808 (+-0.0009528) | 11 → 11 (+0) | 0.53903 → 0.53808 (+-0.0009528) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59993 → 0.59899 (+-0.0009398) | 0.59993 → 0.59899 (+-0.0009398) | 0.59993 → 0.59899 (+-0.0009398) | 12 → 11 (+-1) | 0.59993 → 0.59899 (+-0.0009398) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59988 → 0.59891 (+-0.0009697) | 0.59988 → 0.59891 (+-0.0009697) | 0.59988 → 0.59891 (+-0.0009697) | 12 → 11 (+-1) | 0.59988 → 0.59891 (+-0.0009697) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59973 → 0.59874 (+-0.0009974) | 0.59973 → 0.59874 (+-0.0009974) | 0.59973 → 0.59874 (+-0.0009974) | 12 → 11 (+-1) | 0.59973 → 0.59874 (+-0.0009974) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65998 → 0.65899 (+-0.0009866) | 0.65998 → 0.65899 (+-0.0009866) | 0.65998 → 0.65899 (+-0.0009866) | 12 → 12 (+0) | 0.65998 → 0.65899 (+-0.0009866) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65997 → 0.65895 (+-0.0010211) | 0.65997 → 0.65895 (+-0.0010211) | 0.65997 → 0.65895 (+-0.0010211) | 11 → 12 (+1) | 0.65997 → 0.65895 (+-0.0010211) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.6599 → 0.65864 (+-0.001268) | 0.6599 → 0.65864 (+-0.001268) | 0.6599 → 0.65864 (+-0.001268) | 11 → 12 (+1) | 0.6599 → 0.65864 (+-0.001268) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53903 → 0.53789 (+-0.0011442) | 0.53903 → 0.53789 (+-0.0011442) | 0.53903 → 0.53789 (+-0.0011442) | 11 → 11 (+0) | 0.53903 → 0.53789 (+-0.0011442) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53901 → 0.53746 (+-0.0015463) | 0.53901 → 0.53746 (+-0.0015463) | 0.53901 → 0.53746 (+-0.0015463) | 11 → 11 (+0) | 0.53901 → 0.53746 (+-0.0015463) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53896 → 0.53629 (+-0.0026634) | 0.53896 → 0.53629 (+-0.0026634) | 0.53896 → 0.53629 (+-0.0026634) | 11 → 11 (+0) | 0.53896 → 0.53629 (+-0.0026634) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59962 → 0.59862 (+-0.0009981) | 0.59962 → 0.59862 (+-0.0009981) | 0.59962 → 0.59862 (+-0.0009981) | 11 → 11 (+0) | 0.59962 → 0.59862 (+-0.0009981) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59927 → 0.59833 (+-0.0009356) | 0.59927 → 0.59833 (+-0.0009356) | 0.59927 → 0.59833 (+-0.0009356) | 11 → 11 (+0) | 0.59927 → 0.59833 (+-0.0009356) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.599 → 0.59764 (+-0.0013644) | 0.599 → 0.59764 (+-0.0013644) | 0.599 → 0.59764 (+-0.0013644) | 11 → 11 (+0) | 0.599 → 0.59764 (+-0.0013644) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65991 → 0.65889 (+-0.0010187) | 0.65991 → 0.65889 (+-0.0010187) | 0.65991 → 0.65889 (+-0.0010187) | 12 → 11 (+-1) | 0.65991 → 0.65889 (+-0.0010187) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65982 → 0.65881 (+-0.0010022) | 0.65982 → 0.65881 (+-0.0010022) | 0.65982 → 0.65881 (+-0.0010022) | 12 → 11 (+-1) | 0.65982 → 0.65881 (+-0.0010022) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65955 → 0.65833 (+-0.001224) | 0.65955 → 0.65833 (+-0.001224) | 0.65955 → 0.65833 (+-0.001224) | 12 → 11 (+-1) | 0.65955 → 0.65833 (+-0.001224) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53996 → 0.53905 (+-0.000909) | 0.53996 → 0.53905 (+-0.000909) | 0.53996 → 0.53905 (+-0.000909) | 12 → 11 (+-1) | 0.53996 → 0.53905 (+-0.000909) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53992 → 0.53898 (+-0.0009407) | 0.53992 → 0.53898 (+-0.0009407) | 0.53992 → 0.53898 (+-0.0009407) | 12 → 11 (+-1) | 0.53992 → 0.53898 (+-0.0009407) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53967 → 0.53884 (+-0.0008365) | 0.53967 → 0.53884 (+-0.0008365) | 0.53967 → 0.53884 (+-0.0008365) | 12 → 11 (+-1) | 0.53967 → 0.53884 (+-0.0008365) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59999 → 0.599 (+-0.0009887) | 0.59999 → 0.599 (+-0.0009887) | 0.59999 → 0.599 (+-0.0009887) | 11 → 12 (+1) | 0.59999 → 0.599 (+-0.0009887) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59998 → 0.59899 (+-0.0009929) | 0.59998 → 0.59899 (+-0.0009929) | 0.59998 → 0.59899 (+-0.0009929) | 11 → 12 (+1) | 0.59998 → 0.59899 (+-0.0009929) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59989 → 0.59865 (+-0.0012361) | 0.59989 → 0.59865 (+-0.0012361) | 0.59989 → 0.59865 (+-0.0012361) | 11 → 12 (+1) | 0.59989 → 0.59865 (+-0.0012361) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65999 → 0.65874 (+-0.0012501) | 0.65999 → 0.65874 (+-0.0012501) | 0.65999 → 0.65874 (+-0.0012501) | 12 → 11 (+-1) | 0.65999 → 0.65874 (+-0.0012501) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65999 → 0.6588 (+-0.0011851) | 0.65999 → 0.6588 (+-0.0011851) | 0.65999 → 0.6588 (+-0.0011851) | 12 → 11 (+-1) | 0.65999 → 0.6588 (+-0.0011851) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65994 → 0.65851 (+-0.0014277) | 0.65994 → 0.65851 (+-0.0014277) | 0.65994 → 0.65851 (+-0.0014277) | 12 → 11 (+-1) | 0.65994 → 0.65851 (+-0.0014277) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53956 → 0.53851 (+-0.0010581) | 0.53956 → 0.53851 (+-0.0010581) | 0.53956 → 0.53851 (+-0.0010581) | 11 → 11 (+0) | 0.53956 → 0.53851 (+-0.0010581) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.5394 → 0.53849 (+-0.0009142) | 0.5394 → 0.53849 (+-0.0009142) | 0.5394 → 0.53849 (+-0.0009142) | 11 → 11 (+0) | 0.5394 → 0.53849 (+-0.0009142) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53902 → 0.53806 (+-0.0009643) | 0.53902 → 0.53806 (+-0.0009643) | 0.53902 → 0.53806 (+-0.0009643) | 11 → 11 (+0) | 0.53902 → 0.53806 (+-0.0009643) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59997 → 0.59858 (+-0.0013854) | 0.59997 → 0.59858 (+-0.0013854) | 0.59997 → 0.59858 (+-0.0013854) | 12 → 11 (+-1) | 0.59997 → 0.59858 (+-0.0013854) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59994 → 0.59856 (+-0.0013734) | 0.59994 → 0.59856 (+-0.0013734) | 0.59994 → 0.59856 (+-0.0013734) | 12 → 11 (+-1) | 0.59994 → 0.59856 (+-0.0013734) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.5997 → 0.59831 (+-0.0013892) | 0.5997 → 0.59831 (+-0.0013892) | 0.5997 → 0.59831 (+-0.0013892) | 12 → 11 (+-1) | 0.5997 → 0.59831 (+-0.0013892) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65998 → 0.65841 (+-0.0015707) | 0.65998 → 0.65841 (+-0.0015707) | 0.65998 → 0.65841 (+-0.0015707) | 12 → 12 (+0) | 0.65998 → 0.65841 (+-0.0015707) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65997 → 0.65843 (+-0.0015349) | 0.65997 → 0.65843 (+-0.0015349) | 0.65997 → 0.65843 (+-0.0015349) | 11 → 12 (+1) | 0.65997 → 0.65843 (+-0.0015349) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65991 → 0.65832 (+-0.0015942) | 0.65991 → 0.65832 (+-0.0015942) | 0.65991 → 0.65832 (+-0.0015942) | 11 → 12 (+1) | 0.65991 → 0.65832 (+-0.0015942) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53926 → 0.53864 (+-0.0006129) | 0.53926 → 0.53864 (+-0.0006129) | 0.53926 → 0.53864 (+-0.0006129) | 11 → 11 (+0) | 0.53926 → 0.53864 (+-0.0006129) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53906 → 0.53838 (+-0.0006803) | 0.53906 → 0.53838 (+-0.0006803) | 0.53906 → 0.53838 (+-0.0006803) | 11 → 11 (+0) | 0.53906 → 0.53838 (+-0.0006803) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53901 → 0.53781 (+-0.0011983) | 0.53901 → 0.53781 (+-0.0011983) | 0.53901 → 0.53781 (+-0.0011983) | 11 → 11 (+0) | 0.53901 → 0.53781 (+-0.0011983) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59989 → 0.59896 (+-0.000931) | 0.59989 → 0.59896 (+-0.000931) | 0.59989 → 0.59896 (+-0.000931) | 12 → 11 (+-1) | 0.59989 → 0.59896 (+-0.000931) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59978 → 0.5989 (+-0.000883) | 0.59978 → 0.5989 (+-0.000883) | 0.59978 → 0.5989 (+-0.000883) | 12 → 11 (+-1) | 0.59978 → 0.5989 (+-0.000883) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59955 → 0.5987 (+-0.0008437) | 0.59955 → 0.5987 (+-0.0008437) | 0.59955 → 0.5987 (+-0.0008437) | 12 → 11 (+-1) | 0.59955 → 0.5987 (+-0.0008437) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65997 → 0.65897 (+-0.0010056) | 0.65997 → 0.65897 (+-0.0010056) | 0.65997 → 0.65897 (+-0.0010056) | 12 → 12 (+0) | 0.65997 → 0.65897 (+-0.0010056) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65995 → 0.65892 (+-0.0010259) | 0.65995 → 0.65892 (+-0.0010259) | 0.65995 → 0.65892 (+-0.0010259) | 11 → 12 (+1) | 0.65995 → 0.65892 (+-0.0010259) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65984 → 0.65873 (+-0.0011048) | 0.65984 → 0.65873 (+-0.0011048) | 0.65984 → 0.65873 (+-0.0011048) | 11 → 12 (+1) | 0.65984 → 0.65873 (+-0.0011048) |

### channel-eye link leg: T-26

| Corner | `t26_energy_per_bit_simulated_j` (J) | `e_lane_a_tx_j` (J) | `e_lane_a_rx_j` (J) | `e_clock_lane_j` (J) |
|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.0781e-13 → 4.6225e-13 (+5.4443e-14) | 3.7362e-11 → 4.2846e-11 (+5.4841e-12) | 6.8411e-12 → 7.1208e-12 (+2.7972e-13) | 1.5177e-10 → 1.7478e-10 (+2.3008e-11) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.1217e-13 → 4.6543e-13 (+5.3266e-14) | 3.7711e-11 → 4.307e-11 (+5.3589e-12) | 6.977e-12 → 7.2579e-12 (+2.8088e-13) | 1.5315e-10 → 1.7565e-10 (+2.2502e-11) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.2004e-13 → 4.7231e-13 (+5.2276e-14) | 3.8447e-11 → 4.37e-11 (+5.2536e-12) | 7.0912e-12 → 7.3727e-12 (+2.8146e-13) | 1.5614e-10 → 1.7822e-10 (+2.2081e-11) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.2168e-13 → 5.8719e-13 (+6.5502e-14) | 4.663e-11 → 5.3214e-11 (+6.5843e-12) | 1.0153e-11 → 1.0505e-11 (+3.514e-13) | 1.8941e-10 → 2.1706e-10 (+2.766e-11) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.2537e-13 → 5.8964e-13 (+6.4273e-14) | 4.7146e-11 → 5.3602e-11 (+6.4561e-12) | 1.0003e-11 → 1.0352e-11 (+3.489e-13) | 1.9147e-10 → 2.1862e-10 (+2.715e-11) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.3283e-13 → 5.9638e-13 (+6.3553e-14) | 4.8136e-11 → 5.4513e-11 (+6.3767e-12) | 9.7555e-12 → 1.0108e-11 (+3.5222e-13) | 1.9554e-10 → 2.2239e-10 (+2.6845e-11) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 6.5685e-13 → 7.3359e-13 (+7.6748e-14) | 5.7274e-11 → 6.4981e-11 (+7.7071e-12) | 1.4515e-11 → 1.4933e-11 (+4.18e-13) | 2.3261e-10 → 2.6505e-10 (+3.2439e-11) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 6.5824e-13 → 7.3399e-13 (+7.5747e-14) | 5.7956e-11 → 6.5557e-11 (+7.6005e-12) | 1.3871e-11 → 1.4289e-11 (+4.182e-13) | 2.3539e-10 → 2.6741e-10 (+3.2021e-11) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 6.6359e-13 → 7.3918e-13 (+7.5594e-14) | 5.9199e-11 → 6.6773e-11 (+7.5736e-12) | 1.3049e-11 → 1.3479e-11 (+4.303e-13) | 2.4056e-10 → 2.7249e-10 (+3.1931e-11) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 3.8964e-13 → 4.4347e-13 (+5.3836e-14) | 3.6866e-11 → 4.2463e-11 (+5.597e-12) | 5.1307e-12 → 5.1976e-12 (+6.693e-14) | 1.4974e-10 → 1.7321e-10 (+2.3465e-11) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 3.9411e-13 → 4.4778e-13 (+5.3668e-14) | 3.7102e-11 → 4.258e-11 (+5.4775e-12) | 5.4179e-12 → 5.6075e-12 (+1.8965e-13) | 1.5065e-10 → 1.7363e-10 (+2.2975e-11) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.0095e-13 → 4.5395e-13 (+5.2995e-14) | 3.7595e-11 → 4.295e-11 (+5.3549e-12) | 5.6946e-12 → 5.9469e-12 (+2.5229e-13) | 1.5262e-10 → 1.7508e-10 (+2.2466e-11) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 4.9479e-13 → 5.6201e-13 (+6.7212e-14) | 4.5807e-11 → 5.2585e-11 (+6.7778e-12) | 7.7303e-12 → 8.0665e-12 (+3.3622e-13) | 1.8603e-10 → 2.1447e-10 (+2.8437e-11) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 4.9939e-13 → 5.6536e-13 (+6.5974e-14) | 4.6186e-11 → 5.2828e-11 (+6.6418e-12) | 7.8599e-12 → 8.2023e-12 (+3.4236e-13) | 1.8752e-10 → 2.1541e-10 (+2.789e-11) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.0654e-13 → 5.7145e-13 (+6.4905e-14) | 4.69e-11 → 5.3428e-11 (+6.5279e-12) | 7.9101e-12 → 8.2536e-12 (+3.4354e-13) | 1.9041e-10 → 2.1784e-10 (+2.743e-11) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 6.1898e-13 → 6.9848e-13 (+7.9499e-14) | 5.6013e-11 → 6.4002e-11 (+7.9886e-12) | 1.1225e-11 → 1.1654e-11 (+4.296e-13) | 2.2745e-10 → 2.6101e-10 (+3.3564e-11) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 6.2253e-13 → 7.0086e-13 (+7.833e-14) | 5.6541e-11 → 6.441e-11 (+7.8681e-12) | 1.1043e-11 → 1.1469e-11 (+4.257e-13) | 2.2955e-10 → 2.6263e-10 (+3.3081e-11) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 6.287e-13 → 7.0633e-13 (+7.7636e-14) | 5.7484e-11 → 6.5279e-11 (+7.7948e-12) | 1.069e-11 → 1.1115e-11 (+4.255e-13) | 2.3342e-10 → 2.6621e-10 (+3.2793e-11) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.3146e-13 → 4.8442e-13 (+5.2953e-14) | 3.8052e-11 → 4.3378e-11 (+5.3263e-12) | 9.0138e-12 → 9.2938e-12 (+2.8003e-13) | 1.5461e-10 → 1.7699e-10 (+2.2376e-11) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.3498e-13 → 4.8681e-13 (+5.1823e-14) | 3.8526e-11 → 4.3734e-11 (+5.2075e-12) | 8.89e-12 → 9.1689e-12 (+2.7889e-13) | 1.5653e-10 → 1.7843e-10 (+2.1903e-11) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.4537e-13 → 4.9649e-13 (+5.1127e-14) | 3.9665e-11 → 4.4793e-11 (+5.1278e-12) | 8.8415e-12 → 9.1269e-12 (+2.8534e-13) | 1.611e-10 → 1.827e-10 (+2.16e-11) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.5556e-13 → 6.1863e-13 (+6.3064e-14) | 4.7724e-11 → 5.406e-11 (+6.3357e-12) | 1.3138e-11 → 1.3477e-11 (+3.398e-13) | 1.939e-10 → 2.2058e-10 (+2.6673e-11) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.5717e-13 → 6.1919e-13 (+6.2017e-14) | 4.8377e-11 → 5.4601e-11 (+6.2234e-12) | 1.2555e-11 → 1.2896e-11 (+3.413e-13) | 1.9658e-10 → 2.2281e-10 (+2.623e-11) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.6654e-13 → 6.283e-13 (+6.1756e-14) | 4.982e-11 → 5.6001e-11 (+6.1812e-12) | 1.201e-11 → 1.2367e-11 (+3.57e-13) | 2.0242e-10 → 2.2852e-10 (+2.6095e-11) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 7.0285e-13 → 7.7604e-13 (+7.3196e-14) | 5.8892e-11 → 6.6237e-11 (+7.3445e-12) | 1.8405e-11 → 1.8808e-11 (+4.028e-13) | 2.3929e-10 → 2.7026e-10 (+3.097e-11) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 7.0071e-13 → 7.7313e-13 (+7.2424e-14) | 5.9721e-11 → 6.6976e-11 (+7.2551e-12) | 1.7135e-11 → 1.7545e-11 (+4.102e-13) | 2.4269e-10 → 2.7334e-10 (+3.0651e-11) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 7.0709e-13 → 7.8006e-13 (+7.2971e-14) | 6.1445e-11 → 6.8731e-11 (+7.2858e-12) | 1.5868e-11 → 1.6307e-11 (+4.39e-13) | 2.4974e-10 → 2.8059e-10 (+3.0851e-11) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.0304e-13 → 4.5713e-13 (+5.4087e-14) | 3.7447e-11 → 4.2918e-11 (+5.4711e-12) | 6.1344e-12 → 6.3846e-12 (+2.5027e-13) | 1.5211e-10 → 1.7507e-10 (+2.2952e-11) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.0806e-13 → 4.6114e-13 (+5.3084e-14) | 3.7788e-11 → 4.3141e-11 (+5.3531e-12) | 6.362e-12 → 6.6267e-12 (+2.6469e-13) | 1.5347e-10 → 1.7594e-10 (+2.2475e-11) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.1641e-13 → 4.6867e-13 (+5.2257e-14) | 3.8488e-11 → 4.3742e-11 (+5.2549e-12) | 6.5818e-12 → 6.8595e-12 (+2.7763e-13) | 1.5629e-10 → 1.7837e-10 (+2.2085e-11) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.1478e-13 → 5.8013e-13 (+6.5352e-14) | 4.6753e-11 → 5.332e-11 (+6.5673e-12) | 9.1286e-12 → 9.4814e-12 (+3.5272e-13) | 1.899e-10 → 2.1749e-10 (+2.7592e-11) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.1963e-13 → 5.8386e-13 (+6.4237e-14) | 4.725e-11 → 5.3701e-11 (+6.4512e-12) | 9.1471e-12 → 9.4977e-12 (+3.5061e-13) | 1.919e-10 → 2.1903e-10 (+2.7128e-11) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.2802e-13 → 5.9165e-13 (+6.3622e-14) | 4.8191e-11 → 5.4571e-11 (+6.3805e-12) | 9.0815e-12 → 9.4382e-12 (+3.5669e-13) | 1.9575e-10 → 2.226e-10 (+2.6855e-11) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 6.4741e-13 → 7.2404e-13 (+7.6632e-14) | 5.7437e-11 → 6.5129e-11 (+7.6915e-12) | 1.312e-11 → 1.3542e-11 (+4.219e-13) | 2.3327e-10 → 2.6565e-10 (+3.2377e-11) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 6.5057e-13 → 7.2635e-13 (+7.5786e-14) | 5.8086e-11 → 6.5687e-11 (+7.6012e-12) | 1.274e-11 → 1.3163e-11 (+4.228e-13) | 2.3592e-10 → 2.6794e-10 (+3.2017e-11) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 6.5738e-13 → 7.3313e-13 (+7.5752e-14) | 5.9261e-11 → 6.6845e-11 (+7.584e-12) | 1.2187e-11 → 1.2625e-11 (+4.383e-13) | 2.4079e-10 → 2.7276e-10 (+3.1968e-11) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.13e-13 → 4.6766e-13 (+5.4654e-14) | 3.7259e-11 → 4.276e-11 (+5.5012e-12) | 7.6253e-12 → 7.9111e-12 (+2.8585e-13) | 1.5135e-10 → 1.7443e-10 (+2.3081e-11) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.1637e-13 → 4.6978e-13 (+5.3412e-14) | 3.7603e-11 → 4.2975e-11 (+5.3725e-12) | 7.6409e-12 → 7.9238e-12 (+2.829e-13) | 1.5271e-10 → 1.7527e-10 (+2.256e-11) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.2385e-13 → 4.7619e-13 (+5.2338e-14) | 3.8389e-11 → 4.365e-11 (+5.2609e-12) | 7.6452e-12 → 7.9256e-12 (+2.8044e-13) | 1.559e-10 → 1.7801e-10 (+2.211e-11) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.2893e-13 → 5.9465e-13 (+6.5718e-14) | 4.6473e-11 → 5.3083e-11 (+6.6099e-12) | 1.1264e-11 → 1.1612e-11 (+3.479e-13) | 1.8877e-10 → 2.1653e-10 (+2.7766e-11) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.31e-13 → 5.9542e-13 (+6.4421e-14) | 4.6989e-11 → 5.3463e-11 (+6.4742e-12) | 1.0907e-11 → 1.1252e-11 (+3.459e-13) | 1.9084e-10 → 2.1806e-10 (+2.7225e-11) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.3763e-13 → 6.0124e-13 (+6.3606e-14) | 4.8045e-11 → 5.4431e-11 (+6.3863e-12) | 1.0476e-11 → 1.0823e-11 (+3.475e-13) | 1.9517e-10 → 2.2205e-10 (+2.6882e-11) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 6.6639e-13 → 7.4337e-13 (+7.6983e-14) | 5.7057e-11 → 6.4792e-11 (+7.7354e-12) | 1.5988e-11 → 1.6402e-11 (+4.139e-13) | 2.3174e-10 → 2.6429e-10 (+3.2552e-11) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 6.6547e-13 → 7.4136e-13 (+7.5897e-14) | 5.7746e-11 → 6.5366e-11 (+7.6201e-12) | 1.5041e-11 → 1.5456e-11 (+4.141e-13) | 2.3454e-10 → 2.6664e-10 (+3.2096e-11) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 6.6953e-13 → 7.4517e-13 (+7.5633e-14) | 5.9073e-11 → 6.6657e-11 (+7.5839e-12) | 1.3956e-11 → 1.4379e-11 (+4.229e-13) | 2.4004e-10 → 2.7201e-10 (+3.1973e-11) |

### clock-path link leg: T-02

| Corner | `t02_dr_cr` (s) | `t02_df_cf` (s) | `t02_cr_df` (s) | `t02_cf_dr` (s) |
|---|---|---|---|---|
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 4.7198e-10 → 4.6494e-10 (+-7.038e-12) | 1.2694e-10 → -1.0847e-10 (+-2.354e-10) | 8.5696e-10 → 1.0948e-9 (+2.3786e-10) | 5.4413e-10 → 5.487e-10 (+4.57e-12) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/27C` | 4.4808e-10 → 4.2877e-10 (+-1.9313e-11) | 1.6628e-10 → -3.2912e-11 (+-1.992e-10) | 8.1956e-10 → 1.0218e-9 (+2.0223e-10) | 5.6608e-10 → 5.8236e-10 (+1.628e-11) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/125C` | 4.1123e-10 → 3.7868e-10 (+-3.2549e-11) | 1.8902e-10 → 2.3533e-11 (+-1.6548e-10) | 7.9607e-10 → 9.6302e-10 (+1.6695e-10) | 6.0368e-10 → 6.3477e-10 (+3.1089e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 4.6777e-10 → 4.5026e-10 (+-1.7509e-11) | 2.5516e-10 → 8.8735e-11 (+-1.6642e-10) | 7.3384e-10 → 9.019e-10 (+1.6806e-10) | 5.4323e-10 → 5.591e-10 (+1.5874e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/27C` | 4.4836e-10 → 4.242e-10 (+-2.4163e-11) | 2.5998e-10 → 1.1072e-10 (+-1.4926e-10) | 7.3045e-10 → 8.8183e-10 (+1.5137e-10) | 5.6121e-10 → 5.8325e-10 (+2.2046e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/125C` | 4.1675e-10 → 3.8282e-10 (+-3.3932e-11) | 2.5187e-10 → 1.1778e-10 (+-1.3409e-10) | 7.3754e-10 → 8.728e-10 (+1.3526e-10) | 5.9384e-10 → 6.266e-10 (+3.2756e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 4.6588e-10 → 4.4871e-10 (+-1.717e-11) | 3.2261e-10 → 2.0062e-10 (+-1.2198e-10) | 6.6907e-10 → 7.9254e-10 (+1.2347e-10) | 5.4244e-10 → 5.5812e-10 (+1.5682e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/27C` | 4.495e-10 → 4.264e-10 (+-2.3101e-11) | 3.1544e-10 → 2.0006e-10 (+-1.1537e-10) | 6.7759e-10 → 7.9465e-10 (+1.1706e-10) | 5.5747e-10 → 5.7889e-10 (+2.1417e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/125C` | 4.2176e-10 → 3.8947e-10 (+-3.2288e-11) | 2.95e-10 → 1.841e-10 (+-1.109e-10) | 6.9711e-10 → 8.0888e-10 (+1.1177e-10) | 5.8613e-10 → 6.1754e-10 (+3.1417e-11) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 5.0272e-10 → — (—) | -2.1368e-10 → — (—) | 1.2006e-9 → — (—) | 5.1038e-10 → — (—) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/27C` | 4.6287e-10 → 5.6498e-10 (+1.0212e-10) | -6.4431e-11 → -3.8695e-10 (+-3.2252e-10) | 1.0533e-9 → 1.3813e-9 (+3.2803e-10) | 5.4825e-10 → 4.4062e-10 (+-1.0763e-10) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/125C` | 4.1282e-10 → 4.2066e-10 (+7.841e-12) | 4.5857e-11 → -2.0477e-10 (+-2.5063e-10) | 9.4251e-10 → 1.1965e-9 (+2.5403e-10) | 5.9882e-10 → 5.8757e-10 (+-1.1249e-11) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 4.6891e-10 → 4.7073e-10 (+1.825e-12) | 9.2076e-11 → -1.7613e-10 (+-2.6821e-10) | 9.0003e-10 → 1.172e-9 (+2.7199e-10) | 5.3898e-10 → 5.3337e-10 (+-5.611e-12) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/27C` | 4.4791e-10 → 4.3667e-10 (+-1.124e-11) | 1.3319e-10 → -9.6984e-11 (+-2.3018e-10) | 8.6079e-10 → 1.0952e-9 (+2.3439e-10) | 5.5811e-10 → 5.6514e-10 (+7.025e-12) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/125C` | 4.1355e-10 → 3.8749e-10 (+-2.6066e-11) | 1.5945e-10 → -3.306e-11 (+-1.9252e-10) | 8.3404e-10 → 1.0293e-9 (+1.9529e-10) | 5.9295e-10 → 6.1624e-10 (+2.3291e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 4.6567e-10 → 4.475e-10 (+-1.8168e-11) | 2.3396e-10 → 4.2959e-11 (+-1.91e-10) | 7.6163e-10 → 9.5469e-10 (+1.9307e-10) | 5.3875e-10 → 5.5484e-10 (+1.6098e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/27C` | 4.4824e-10 → 4.2412e-10 (+-2.4123e-11) | 2.3913e-10 → 6.667e-11 (+-1.7246e-10) | 7.5795e-10 → 9.3308e-10 (+1.7513e-10) | 5.5468e-10 → 5.7614e-10 (+2.146e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/125C` | 4.185e-10 → 3.8535e-10 (+-3.3143e-11) | 2.3153e-10 → 7.6565e-11 (+-1.5497e-10) | 7.6493e-10 → 9.2192e-10 (+1.5699e-10) | 5.8504e-10 → 6.1617e-10 (+3.1123e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 4.6751e-10 → 4.5015e-10 (+-1.736e-11) | 2.7561e-10 → 1.3279e-10 (+-1.4282e-10) | 7.0686e-10 → 8.4964e-10 (+1.4278e-10) | 5.5002e-10 → 5.6742e-10 (+1.74e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/27C` | 4.4703e-10 → 4.2267e-10 (+-2.436e-11) | 2.7891e-10 → 1.5106e-10 (+-1.2785e-10) | 7.0476e-10 → 8.3291e-10 (+1.2815e-10) | 5.693e-10 → 5.9335e-10 (+2.4059e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/125C` | 4.1453e-10 → 3.8014e-10 (+-3.4389e-11) | 2.6944e-10 → 1.541e-10 (+-1.1534e-10) | 7.127e-10 → 8.272e-10 (+1.145e-10) | 6.0333e-10 → 6.3856e-10 (+3.5223e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 4.6587e-10 → 4.4903e-10 (+-1.6841e-11) | 3.3576e-10 → 2.3152e-10 (+-1.0425e-10) | 6.5013e-10 → 7.55e-10 (+1.0487e-10) | 5.4823e-10 → 5.6445e-10 (+1.6216e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/27C` | 4.4867e-10 → 4.2575e-10 (+-2.2918e-11) | 3.278e-10 → 2.2889e-10 (+-9.8909e-11) | 6.5909e-10 → 7.5863e-10 (+9.9541e-11) | 5.6444e-10 → 5.8673e-10 (+2.2286e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/125C` | 4.202e-10 → 3.8805e-10 (+-3.215e-11) | 3.0727e-10 → 2.1135e-10 (+-9.5924e-11) | 6.7832e-10 → 7.7369e-10 (+9.537e-11) | 5.942e-10 → 6.2691e-10 (+3.2704e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 4.6499e-10 → 4.485e-10 (+-1.6483e-11) | 3.7002e-10 → 2.9039e-10 (+-7.9635e-11) | 6.1819e-10 → 6.9782e-10 (+7.9626e-11) | 5.4679e-10 → 5.6329e-10 (+1.6494e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/27C` | 4.497e-10 → 4.2831e-10 (+-2.1391e-11) | 3.5868e-10 → 2.7949e-10 (+-7.9186e-11) | 6.3068e-10 → 7.0982e-10 (+7.9145e-11) | 5.6094e-10 → 5.8237e-10 (+2.1432e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/125C` | 4.2423e-10 → 3.9454e-10 (+-2.97e-11) | 3.3441e-10 → 2.5282e-10 (+-8.1587e-11) | 6.5398e-10 → 7.3463e-10 (+8.065e-11) | 5.8737e-10 → 6.1801e-10 (+3.0637e-11) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 4.7973e-10 → 5.0385e-10 (+2.4118e-11) | -2.0838e-11 → -3.2442e-10 (+-3.0359e-10) | 9.9712e-10 → 1.2982e-9 (+3.0111e-10) | 5.44e-10 → 5.2236e-10 (+-2.164e-11) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/27C` | 4.5609e-10 → 4.5759e-10 (+1.503e-12) | 5.326e-11 → -1.9866e-10 (+-2.5192e-10) | 9.2495e-10 → 1.1751e-9 (+2.5018e-10) | 5.657e-10 → 5.6593e-10 (+2.3e-13) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/125C` | 4.213e-10 → 4.0206e-10 (+-1.9235e-11) | 1.0363e-10 → -1.0083e-10 (+-2.0445e-10) | 8.7332e-10 → 1.0749e-9 (+2.0161e-10) | 6.0176e-10 → 6.2383e-10 (+2.2074e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 4.7135e-10 → 4.571e-10 (+-1.4252e-11) | 1.7591e-10 → -3.3584e-11 (+-2.0949e-10) | 8.0758e-10 → 1.0149e-9 (+2.0729e-10) | 5.4516e-10 → 5.6162e-10 (+1.6461e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/27C` | 4.5372e-10 → 4.3277e-10 (+-2.0949e-11) | 1.9126e-10 → 6.1224e-12 (+-1.8513e-10) | 7.9346e-10 → 9.7699e-10 (+1.8353e-10) | 5.6156e-10 → 5.8412e-10 (+2.2552e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/125C` | 4.2461e-10 → 3.9443e-10 (+-3.0175e-11) | 1.9225e-10 → 2.9328e-11 (+-1.6292e-10) | 7.908e-10 → 9.5149e-10 (+1.6069e-10) | 5.9235e-10 → 6.2475e-10 (+3.2408e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 4.6888e-10 → 4.526e-10 (+-1.6279e-11) | 2.7409e-10 → 1.2196e-10 (+-1.5213e-10) | 7.1367e-10 → 8.6411e-10 (+1.5044e-10) | 5.4336e-10 → 5.6133e-10 (+1.7973e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/27C` | 4.5405e-10 → 4.3233e-10 (+-2.1723e-11) | 2.6959e-10 → 1.2747e-10 (+-1.4212e-10) | 7.1917e-10 → 8.5983e-10 (+1.4066e-10) | 5.5719e-10 → 5.8038e-10 (+2.3185e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/125C` | 4.2859e-10 → 3.984e-10 (+-3.0182e-11) | 2.5099e-10 → 1.1671e-10 (+-1.3428e-10) | 7.3611e-10 → 8.6825e-10 (+1.3214e-10) | 5.8431e-10 → 6.1663e-10 (+3.2319e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 4.6468e-10 → 4.4648e-10 (+-1.8198e-11) | 2.2975e-10 → 4.7894e-11 (+-1.8186e-10) | 7.6197e-10 → 9.5106e-10 (+1.8909e-10) | 5.436e-10 → 5.5457e-10 (+1.0968e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/27C` | 4.3927e-10 → 4.1237e-10 (+-2.6898e-11) | 2.4879e-10 → 9.2088e-11 (+-1.5671e-10) | 7.4471e-10 → 9.0886e-10 (+1.6415e-10) | 5.6723e-10 → 5.8668e-10 (+1.9451e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/125C` | 4.0008e-10 → 3.6109e-10 (+-3.8985e-11) | 2.5505e-10 → 1.2137e-10 (+-1.3368e-10) | 7.3801e-10 → 8.7699e-10 (+1.3897e-10) | 6.0686e-10 → 6.4056e-10 (+3.3693e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 4.625e-10 → 4.4293e-10 (+-1.957e-11) | 3.1398e-10 → 1.8244e-10 (+-1.3153e-10) | 6.8077e-10 → 8.1748e-10 (+1.3671e-10) | 5.4275e-10 → 5.5715e-10 (+1.4398e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/27C` | 4.4162e-10 → 4.1505e-10 (+-2.6575e-11) | 3.1252e-10 → 1.9288e-10 (+-1.1963e-10) | 6.837e-10 → 8.0882e-10 (+1.2512e-10) | 5.6216e-10 → 5.8325e-10 (+2.1084e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/125C` | 4.0777e-10 → 3.7082e-10 (+-3.6955e-11) | 2.9931e-10 → 1.8958e-10 (+-1.0973e-10) | 6.9631e-10 → 8.1019e-10 (+1.1388e-10) | 5.9661e-10 → 6.2941e-10 (+3.2804e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 4.6158e-10 → 4.431e-10 (+-1.8473e-11) | 3.6031e-10 → 2.6309e-10 (+-9.7225e-11) | 6.3561e-10 → 7.3707e-10 (+1.0146e-10) | 5.425e-10 → 5.5674e-10 (+1.4235e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/27C` | 4.4392e-10 → 4.1907e-10 (+-2.4846e-11) | 3.5174e-10 → 2.5833e-10 (+-9.3407e-11) | 6.457e-10 → 7.4347e-10 (+9.7762e-11) | 5.5864e-10 → 5.7913e-10 (+2.049e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/125C` | 4.1406e-10 → 3.7954e-10 (+-3.4518e-11) | 3.307e-10 → 2.3883e-10 (+-9.1866e-11) | 6.6638e-10 → 7.6156e-10 (+9.5173e-11) | 5.8886e-10 → 6.2007e-10 (+3.1211e-11) |

### clock-path link leg: T-04

| Corner | `t04_xlevel_pin_r_v` (V) | `t04_xlevel_pin_f_v` (V) | `t04_xlevel_out_r_v` (V) | `t04_xlevel_out_f_v` (V) | `t04_latency_s` (s) |
|---|---|---|---|---|---|
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/-40C` | -0.0037563 → 0.0087331 (+0.012489) | -0.0037562 → 0.010512 (+0.014268) | -0.246 → -0.1671 (+0.078907) | -0.246 → -0.15435 (+0.091658) | 3.2627e-10 → 3.9689e-10 (+7.0618e-11) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/27C` | 3.4381e-5 → 0.013283 (+0.013249) | 3.4376e-5 → 0.014944 (+0.014909) | -0.21004 → -0.13395 (+0.076091) | -0.21004 → -0.1216 (+0.088442) | 3.2132e-10 → 3.9027e-10 (+6.8948e-11) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/125C` | -0.00013578 → 0.0097317 (+0.0098675) | -0.0001358 → 0.010942 (+0.011078) | -0.20497 → -0.14693 (+0.058049) | -0.20497 → -0.13662 (+0.068356) | 3.1776e-10 → 3.8492e-10 (+6.7157e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/-40C` | -0.0050524 → 0.014054 (+0.019106) | -0.0050524 → 0.016027 (+0.021079) | -0.23616 → -0.15932 (+0.076836) | -0.23616 → -0.14459 (+0.091568) | 2.5726e-10 → 3.1157e-10 (+5.4307e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/27C` | 0.0025503 → 0.018038 (+0.015488) | 0.0025503 → 0.019923 (+0.017373) | -0.19232 → -0.12254 (+0.069789) | -0.19232 → -0.10795 (+0.084377) | 2.5945e-10 → 3.1377e-10 (+5.4322e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/125C` | 0.0069073 → 0.015627 (+0.00872) | 0.0069073 → 0.017267 (+0.010359) | -0.19176 → -0.13728 (+0.054479) | -0.19176 → -0.12434 (+0.067419) | 2.6461e-10 → 3.1941e-10 (+5.4794e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/-40C` | -0.007758 → 0.013388 (+0.021146) | -0.007758 → 0.015556 (+0.023314) | -0.2228 → -0.15177 (+0.071028) | -0.2228 → -0.13427 (+0.088532) | 2.1345e-10 → 2.5854e-10 (+4.5085e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/27C` | 0.0063569 → 0.022022 (+0.015665) | 0.0063569 → 0.023903 (+0.017547) | -0.17586 → -0.11351 (+0.062355) | -0.17586 → -0.096553 (+0.079309) | 2.1922e-10 → 2.6472e-10 (+4.5506e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/125C` | 0.014809 → 0.024051 (+0.009242) | 0.014809 → 0.025643 (+0.010834) | -0.17885 → -0.13089 (+0.047958) | -0.17885 → -0.11591 (+0.062939) | 2.2884e-10 → 2.7545e-10 (+4.6609e-11) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 0.0089263 → 0.02468 (+0.015754) | 0.0089264 → 0.025585 (+0.016658) | -0.17176 → -0.089652 (+0.082109) | -0.17176 → -0.07901 (+0.092751) | 4.0299e-10 → 4.9249e-10 (+8.9494e-11) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/27C` | 0.013456 → 0.028852 (+0.015396) | 0.013456 → 0.029564 (+0.016107) | -0.14045 → -0.061691 (+0.078761) | -0.14045 → -0.051672 (+0.08878) | 3.9984e-10 → 4.88e-10 (+8.8158e-11) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/125C` | 0.012734 → 0.024508 (+0.011773) | 0.012734 → 0.024664 (+0.01193) | -0.1364 → -0.07924 (+0.057165) | -0.1364 → -0.071502 (+0.064903) | 3.9452e-10 → 4.8043e-10 (+8.5909e-11) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 0.022232 → 0.037052 (+0.01482) | 0.022232 → 0.03912 (+0.016889) | -0.14755 → -0.069076 (+0.078479) | -0.14755 → -0.053429 (+0.094126) | 3.076e-10 → 3.7474e-10 (+6.7137e-11) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/27C` | 0.025064 → 0.039866 (+0.014801) | 0.025064 → 0.041803 (+0.016739) | -0.10525 → -0.035608 (+0.069642) | -0.10525 → -0.020854 (+0.084396) | 3.1323e-10 → 3.8098e-10 (+6.7753e-11) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/125C` | 0.022916 → 0.0341 (+0.011184) | 0.022916 → 0.035547 (+0.012631) | -0.10208 → -0.054388 (+0.047688) | -0.10208 → -0.041877 (+0.060199) | 3.2005e-10 → 3.8849e-10 (+6.8441e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 0.023683 → 0.043771 (+0.020088) | 0.023683 → 0.045863 (+0.02218) | -0.10863 → -0.055929 (+0.052703) | -0.10863 → -0.038672 (+0.06996) | 2.5118e-10 → 3.044e-10 (+5.3219e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/27C` | 0.032389 → 0.047234 (+0.014845) | 0.032389 → 0.049361 (+0.016972) | -0.066457 → -0.017705 (+0.048751) | -0.066457 → -0.0012171 (+0.065239) | 2.6006e-10 → 3.1486e-10 (+5.4806e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/125C` | 0.034627 → 0.042294 (+0.0076674) | 0.034627 → 0.044184 (+0.0095574) | -0.070663 → -0.034725 (+0.035939) | -0.070663 → -0.019845 (+0.050818) | 2.7186e-10 → 3.2885e-10 (+5.6993e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/-40C` | -0.030243 → -0.015503 (+0.01474) | -0.030243 → -0.013742 (+0.016501) | -0.31389 → -0.24649 (+0.067397) | -0.31389 → -0.23375 (+0.080138) | 2.6337e-10 → 3.1817e-10 (+5.4796e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/27C` | -0.024316 → -0.011786 (+0.01253) | -0.024316 → -0.010137 (+0.014179) | -0.28163 → -0.21821 (+0.063428) | -0.28163 → -0.206 (+0.075634) | 2.6028e-10 → 3.1393e-10 (+5.3648e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/125C` | -0.017825 → -0.011414 (+0.0064113) | -0.017825 → -0.010057 (+0.0077685) | -0.28021 → -0.23186 (+0.048355) | -0.28021 → -0.2209 (+0.059309) | 2.6001e-10 → 3.1276e-10 (+5.2752e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/-40C` | -0.045341 → -0.024289 (+0.021052) | -0.045341 → -0.022223 (+0.023118) | -0.33248 → -0.25733 (+0.075146) | -0.33248 → -0.24243 (+0.090048) | 2.1298e-10 → 2.5731e-10 (+4.4328e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/27C` | -0.031716 → -0.015273 (+0.016443) | -0.031716 → -0.013399 (+0.018317) | -0.29431 → -0.22587 (+0.068439) | -0.29431 → -0.21118 (+0.083133) | 2.1515e-10 → 2.5926e-10 (+4.4113e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/125C` | -0.018807 → -0.00891 (+0.0098967) | -0.018807 → -0.0073729 (+0.011434) | -0.29436 → -0.24049 (+0.053872) | -0.29436 → -0.22807 (+0.066289) | 2.212e-10 → 2.6553e-10 (+4.4333e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/-40C` | -0.045709 → -0.031613 (+0.014095) | -0.045709 → -0.029202 (+0.016507) | -0.34773 → -0.27798 (+0.069757) | -0.34773 → -0.26329 (+0.084437) | 1.7915e-10 → 2.1647e-10 (+3.7323e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/27C` | -0.029143 → -0.018045 (+0.011098) | -0.029143 → -0.015935 (+0.013208) | -0.2977 → -0.241 (+0.056692) | -0.2977 → -0.22635 (+0.071349) | 1.8415e-10 → 2.2196e-10 (+3.7802e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/125C` | -0.016407 → -0.0073081 (+0.0090984) | -0.016407 → -0.0057007 (+0.010706) | -0.29231 → -0.25271 (+0.039602) | -0.29231 → -0.23796 (+0.054352) | 1.9369e-10 → 2.3251e-10 (+3.8813e-11) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/-40C` | -0.013595 → -0.0086527 (+0.0049425) | -0.013595 → -0.0069906 (+0.0066047) | -0.34355 → -0.29397 (+0.049575) | -0.34355 → -0.28292 (+0.060633) | 3.2663e-10 → 3.9638e-10 (+6.9749e-11) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/27C` | -0.0068963 → -0.00096703 (+0.0059293) | -0.0068963 → 0.00058507 (+0.0074813) | -0.30842 → -0.25925 (+0.049173) | -0.30842 → -0.24782 (+0.060598) | 3.2133e-10 → 3.8932e-10 (+6.7996e-11) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/125C` | -0.0045298 → -0.00033404 (+0.0041957) | -0.0045298 → 0.0007875 (+0.0053173) | -0.30282 → -0.26196 (+0.040856) | -0.30282 → -0.25218 (+0.050641) | 3.1749e-10 → 3.8369e-10 (+6.6204e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/-40C` | -0.011234 → 0.0025429 (+0.013777) | -0.011234 → 0.0045947 (+0.015829) | -0.33844 → -0.29247 (+0.045968) | -0.33844 → -0.27865 (+0.059796) | 2.566e-10 → 3.1004e-10 (+5.3436e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/27C` | -0.00098293 → 0.0084088 (+0.0093918) | -0.00098294 → 0.010383 (+0.011366) | -0.29771 → -0.25568 (+0.042025) | -0.29771 → -0.24218 (+0.05553) | 2.5879e-10 → 3.1218e-10 (+5.3387e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/125C` | 0.0050888 → 0.0076399 (+0.0025511) | 0.0050888 → 0.0093343 (+0.0042455) | -0.29604 → -0.26075 (+0.035292) | -0.29604 → -0.24812 (+0.04792) | 2.639e-10 → 3.1776e-10 (+5.386e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/-40C` | -0.02791 → -0.0037255 (+0.024184) | -0.02791 → -0.0019372 (+0.025972) | -0.32405 → -0.28714 (+0.036916) | -0.32405 → -0.27322 (+0.050829) | 2.128e-10 → 2.5696e-10 (+4.4159e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/27C` | -0.007472 → 0.010277 (+0.017749) | -0.0074719 → 0.011921 (+0.019393) | -0.27888 → -0.24827 (+0.030609) | -0.27888 → -0.23321 (+0.045669) | 2.1859e-10 → 2.6323e-10 (+4.4641e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/125C` | 0.010094 → 0.016717 (+0.0066237) | 0.010094 → 0.018345 (+0.0082508) | -0.28829 → -0.25897 (+0.02932) | -0.28829 → -0.24553 (+0.042764) | 2.2811e-10 → 2.7389e-10 (+4.5779e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 0.0026564 → 0.022847 (+0.020191) | 0.0026564 → 0.024669 (+0.022012) | -0.13038 → -0.024015 (+0.10636) | -0.13038 → -0.010913 (+0.11946) | 3.2619e-10 → 3.9775e-10 (+7.1564e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/27C` | 0.0040548 → 0.024077 (+0.020022) | 0.0040548 → 0.025711 (+0.021656) | -0.098262 → -0.00066494 (+0.097597) | -0.098262 → 0.01154 (+0.1098) | 3.2313e-10 → 3.9343e-10 (+7.0296e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/125C` | 0.0023876 → 0.017054 (+0.014666) | 0.0023876 → 0.018203 (+0.015816) | -0.0966 → -0.026941 (+0.069658) | -0.0966 → -0.016652 (+0.079948) | 3.206e-10 → 3.8928e-10 (+6.8675e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 0.0021599 → 0.022038 (+0.019878) | 0.0021599 → 0.023934 (+0.021774) | -0.11516 → -0.01453 (+0.10063) | -0.11516 → 0.0013914 (+0.11655) | 2.5767e-10 → 3.1276e-10 (+5.5091e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/27C` | 0.0053299 → 0.023757 (+0.018427) | 0.0053299 → 0.025602 (+0.020272) | -0.077158 → 0.012115 (+0.089273) | -0.077158 → 0.027573 (+0.10473) | 2.6099e-10 → 3.1641e-10 (+5.5417e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/125C` | 0.0066575 → 0.020011 (+0.013353) | 0.0066575 → 0.021613 (+0.014956) | -0.080439 → -0.014903 (+0.065536) | -0.080439 → -0.0012298 (+0.079209) | 2.6698e-10 → 3.2303e-10 (+5.6051e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 0.010354 → 0.026703 (+0.016349) | 0.010354 → 0.029146 (+0.018792) | -0.11208 → -0.011489 (+0.10059) | -0.11208 → 0.0073548 (+0.11944) | 2.1385e-10 → 2.5963e-10 (+4.5784e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/27C` | 0.016913 → 0.028953 (+0.01204) | 0.016913 → 0.031091 (+0.014179) | -0.065428 → 0.019325 (+0.084753) | -0.065428 → 0.037868 (+0.1033) | 2.2046e-10 → 2.6686e-10 (+4.6397e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/125C` | 0.01694 → 0.026702 (+0.0097624) | 0.016939 → 0.028604 (+0.011665) | -0.066424 → -0.0065391 (+0.059885) | -0.06643 → 0.0099194 (+0.076349) | 2.3079e-10 → 2.7845e-10 (+4.7656e-11) |

### clock-path link leg: T-17

| Corner | `t17_hi_c` (s) | `t17_per_c` (s) | `t17_dcd_c` (ratio) | `t17_hi_cb` (s) | `t17_per_cb` (s) | `t17_dcd_cb` (ratio) |
|---|---|---|---|---|---|---|
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 9.9614e-10 → 1.0025e-9 (+6.365e-12) | 2e-9 → 2e-9 (+0) | -0.0019276 → 0.0012575 (+0.0031851) | 9.9614e-10 → 1.0016e-9 (+5.475e-12) | 2e-9 → 2e-9 (+0) | -0.0019277 → 0.00080853 (+0.0027362) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/27C` | 9.9835e-10 → 1.0046e-9 (+6.245e-12) | 2e-9 → 2e-9 (+0) | -0.00082256 → 0.0022993 (+0.0031219) | 9.9835e-10 → 1.0037e-9 (+5.355e-12) | 2e-9 → 2e-9 (+0) | -0.00082255 → 0.0018549 (+0.0026775) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/125C` | 9.9943e-10 → 1.0045e-9 (+5.067e-12) | 2e-9 → 2e-9 (+0) | -0.00028343 → 0.0022517 (+0.0025352) | 9.9943e-10 → 1.0036e-9 (+4.197e-12) | 2e-9 → 2e-9 (+0) | -0.00028343 → 0.0018153 (+0.0020987) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 9.9901e-10 → 1.0031e-9 (+4.082e-12) | 2e-9 → 2e-9 (+0) | -0.00049587 → 0.0015457 (+0.0020416) | 9.9901e-10 → 1.0025e-9 (+3.472e-12) | 2e-9 → 2e-9 (+0) | -0.00049587 → 0.0012407 (+0.0017365) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/27C` | 1.0002e-9 → 1.0049e-9 (+4.7e-12) | 2e-9 → 2e-9 (+0) | 0.00011575 → 0.0024674 (+0.0023516) | 1.0002e-9 → 1.0043e-9 (+4.06e-12) | 2e-9 → 2e-9 (+0) | 0.00011575 → 0.0021462 (+0.0020304) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/125C` | 1.0008e-9 → 1.0052e-9 (+4.47e-12) | 2e-9 → 2e-9 (+0) | 0.0003871 → 0.0026184 (+0.0022313) | 1.0008e-9 → 1.0046e-9 (+3.8e-12) | 2e-9 → 2e-9 (+0) | 0.00038711 → 0.0022857 (+0.0018986) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 9.9898e-10 → 1.0029e-9 (+3.937e-12) | 2e-9 → 2e-9 (+0) | -0.0005086 → 0.0014592 (+0.0019678) | 9.9898e-10 → 1.0024e-9 (+3.437e-12) | 2e-9 → 2e-9 (+0) | -0.00050861 → 0.0012084 (+0.001717) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/27C` | 9.997e-10 → 1.0042e-9 (+4.502e-12) | 2e-9 → 2e-9 (+0) | -0.00015083 → 0.0021006 (+0.0022515) | 9.997e-10 → 1.0037e-9 (+3.962e-12) | 2e-9 → 2e-9 (+0) | -0.00015083 → 0.001832 (+0.0019828) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/125C` | 1.0002e-9 → 1.0046e-9 (+4.4e-12) | 2e-9 → 2e-9 (+0) | 0.00011541 → 0.0023158 (+0.0022004) | 1.0002e-9 → 1.0041e-9 (+3.85e-12) | 2e-9 → 2e-9 (+0) | 0.00011541 → 0.0020384 (+0.001923) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 1.003e-9 → 1.0124e-9 (+9.34e-12) | 2e-9 → 2e-9 (+0) | 0.0015089 → 0.0061825 (+0.0046736) | 1.003e-9 → 1.0114e-9 (+8.33e-12) | 2e-9 → 2e-9 (+0) | 0.0015089 → 0.005673 (+0.0041642) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/27C` | 1.0047e-9 → 1.0143e-9 (+9.58e-12) | 2e-9 → 2e-9 (+0) | 0.0023506 → 0.0071405 (+0.0047899) | 1.0047e-9 → 1.0132e-9 (+8.55e-12) | 2e-9 → 2e-9 (+0) | 0.0023506 → 0.0066247 (+0.0042741) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/125C` | 1.005e-9 → 1.0123e-9 (+7.28e-12) | 2e-9 → 2e-9 (+0) | 0.0024855 → 0.0061233 (+0.0036378) | 1.005e-9 → 1.0112e-9 (+6.27e-12) | 2e-9 → 2e-9 (+0) | 0.0024855 → 0.0056179 (+0.0031324) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 1.0026e-9 → 1.0101e-9 (+7.52e-12) | 2e-9 → 2e-9 (+0) | 0.0012746 → 0.0050333 (+0.0037587) | 1.0026e-9 → 1.0093e-9 (+6.71e-12) | 2e-9 → 2e-9 (+0) | 0.0012747 → 0.0046319 (+0.0033572) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/27C` | 1.0047e-9 → 1.0124e-9 (+7.77e-12) | 2e-9 → 2e-9 (+0) | 0.0023338 → 0.0062211 (+0.0038872) | 1.0047e-9 → 1.0116e-9 (+6.97e-12) | 2e-9 → 2e-9 (+0) | 0.0023338 → 0.0058178 (+0.003484) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/125C` | 1.0062e-9 → 1.0127e-9 (+6.49e-12) | 2e-9 → 2e-9 (+0) | 0.0030829 → 0.0063291 (+0.0032461) | 1.0062e-9 → 1.0118e-9 (+5.66e-12) | 2e-9 → 2e-9 (+0) | 0.0030829 → 0.0059133 (+0.0028303) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 1.0031e-9 → 1.0083e-9 (+5.22e-12) | 2e-9 → 2e-9 (+0) | 0.001555 → 0.0041641 (+0.0026091) | 1.0031e-9 → 1.0077e-9 (+4.64e-12) | 2e-9 → 2e-9 (+0) | 0.001555 → 0.0038751 (+0.00232) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/27C` | 1.0048e-9 → 1.0106e-9 (+5.88e-12) | 2e-9 → 2e-9 (+0) | 0.0023743 → 0.0053142 (+0.0029399) | 1.0048e-9 → 1.01e-9 (+5.27e-12) | 2e-9 → 2e-9 (+0) | 0.0023743 → 0.0050097 (+0.0026354) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/125C` | 1.0062e-9 → 1.012e-9 (+5.85e-12) | 2e-9 → 2e-9 (+0) | 0.0030919 → 0.0060136 (+0.0029217) | 1.0062e-9 → 1.0114e-9 (+5.19e-12) | 2e-9 → 2e-9 (+0) | 0.0030919 → 0.0056861 (+0.0025942) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 9.9366e-10 → 9.9535e-10 (+1.697e-12) | 2e-9 → 2e-9 (+0) | -0.0031716 → -0.0023232 (+0.00084843) | 9.9366e-10 → 9.9469e-10 (+1.036e-12) | 2e-9 → 2e-9 (+0) | -0.0031716 → -0.0026536 (+0.00051802) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/27C` | 9.9481e-10 → 9.9704e-10 (+2.235e-12) | 2e-9 → 2e-9 (+0) | -0.002597 → -0.0014795 (+0.0011174) | 9.9481e-10 → 9.9637e-10 (+1.561e-12) | 2e-9 → 2e-9 (+0) | -0.002597 → -0.0018162 (+0.00078071) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/125C` | 9.9515e-10 → 9.9713e-10 (+1.989e-12) | 2e-9 → 2e-9 (+0) | -0.0024273 → -0.0014331 (+0.00099418) | 9.9515e-10 → 9.9646e-10 (+1.316e-12) | 2e-9 → 2e-9 (+0) | -0.0024273 → -0.0017693 (+0.00065801) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 9.9556e-10 → 9.9754e-10 (+1.987e-12) | 2e-9 → 2e-9 (+0) | -0.0022212 → -0.0012277 (+0.0009935) | 9.9556e-10 → 9.9704e-10 (+1.482e-12) | 2e-9 → 2e-9 (+0) | -0.0022212 → -0.0014802 (+0.00074104) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/27C` | 9.9594e-10 → 9.9836e-10 (+2.42e-12) | 2e-9 → 2e-9 (+0) | -0.0020276 → -0.00081753 (+0.0012101) | 9.9594e-10 → 9.9783e-10 (+1.89e-12) | 2e-9 → 2e-9 (+0) | -0.0020276 → -0.0010825 (+0.00094509) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/125C` | 9.9599e-10 → 9.9811e-10 (+2.124e-12) | 2e-9 → 2e-9 (+0) | -0.0020066 → -0.00094438 (+0.0010622) | 9.9599e-10 → 9.9758e-10 (+1.591e-12) | 2e-9 → 2e-9 (+0) | -0.0020066 → -0.0012109 (+0.00079568) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 9.9646e-10 → 9.9778e-10 (+1.321e-12) | 2e-9 → 2e-9 (+0) | -0.0017709 → -0.0011105 (+0.00066033) | 9.9646e-10 → 9.9735e-10 (+8.96e-13) | 2e-9 → 2e-9 (+0) | -0.0017708 → -0.0013231 (+0.00044764) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/27C` | 9.9641e-10 → 9.9828e-10 (+1.875e-12) | 2e-9 → 2e-9 (+0) | -0.0017952 → -0.00085747 (+0.0009377) | 9.9641e-10 → 9.9784e-10 (+1.426e-12) | 2e-9 → 2e-9 (+0) | -0.0017952 → -0.0010821 (+0.00071304) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/125C` | 9.9645e-10 → 9.9824e-10 (+1.795e-12) | 2e-9 → 2e-9 (+0) | -0.0017757 → -0.00087796 (+0.00089771) | 9.9645e-10 → 9.978e-10 (+1.348e-12) | 2e-9 → 2e-9 (+0) | -0.0017757 → -0.0011017 (+0.00067398) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 9.9171e-10 → 9.9626e-10 (+4.552e-12) | 2e-9 → 2e-9 (+0) | -0.0041434 → -0.0018676 (+0.0022757) | 9.9171e-10 → 9.9542e-10 (+3.705e-12) | 2e-9 → 2e-9 (+0) | -0.0041434 → -0.002291 (+0.0018524) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/27C` | 9.9484e-10 → 9.9929e-10 (+4.448e-12) | 2e-9 → 2e-9 (+0) | -0.0025807 → -0.00035667 (+0.0022241) | 9.9484e-10 → 9.9845e-10 (+3.613e-12) | 2e-9 → 2e-9 (+0) | -0.0025808 → -0.00077439 (+0.0018064) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/125C` | 9.9764e-10 → 1.0008e-9 (+3.138e-12) | 2e-9 → 2e-9 (+0) | -0.0011792 → 0.00039031 (+0.0015695) | 9.9764e-10 → 9.9995e-10 (+2.307e-12) | 2e-9 → 2e-9 (+0) | -0.0011792 → -2.5474e-5 (+0.0011537) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 9.9636e-10 → 9.982e-10 (+1.844e-12) | 2e-9 → 2e-9 (+0) | -0.0018209 → -0.00089876 (+0.00092215) | 9.9636e-10 → 9.9763e-10 (+1.274e-12) | 2e-9 → 2e-9 (+0) | -0.0018209 → -0.0011838 (+0.00063711) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/27C` | 9.9798e-10 → 1.0005e-9 (+2.546e-12) | 2e-9 → 2e-9 (+0) | -0.001008 → 0.00026713 (+0.0012751) | 9.9798e-10 → 9.9996e-10 (+1.975e-12) | 2e-9 → 2e-9 (+0) | -0.001008 → -2.0743e-5 (+0.00098722) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/125C` | 9.993e-10 → 1.002e-9 (+2.667e-12) | 2e-9 → 2e-9 (+0) | -0.0003484 → 0.000983 (+0.0013314) | 9.993e-10 → 1.0014e-9 (+2.057e-12) | 2e-9 → 2e-9 (+0) | -0.00034839 → 0.00067875 (+0.0010271) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 9.9813e-10 → 9.9981e-10 (+1.685e-12) | 2e-9 → 2e-9 (+0) | -0.00093723 → -9.4514e-5 (+0.00084271) | 9.9813e-10 → 9.9937e-10 (+1.24e-12) | 2e-9 → 2e-9 (+0) | -0.00093723 → -0.00031698 (+0.00062024) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/27C` | 9.9884e-10 → 1.0012e-9 (+2.375e-12) | 2e-9 → 2e-9 (+0) | -0.00058273 → 0.00060359 (+0.0011863) | 9.9884e-10 → 1.0007e-9 (+1.905e-12) | 2e-9 → 2e-9 (+0) | -0.00058273 → 0.00036893 (+0.00095167) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/125C` | 9.9962e-10 → 1.0021e-9 (+2.428e-12) | 2e-9 → 2e-9 (+0) | -0.00018899 → 0.0010234 (+0.0012124) | 9.9962e-10 → 1.0016e-9 (+1.948e-12) | 2e-9 → 2e-9 (+0) | -0.00018899 → 0.00078293 (+0.00097192) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 1.0005e-9 → 1.0084e-9 (+7.88e-12) | 2e-9 → 2e-9 (+0) | 0.00026909 → 0.0042093 (+0.0039402) | 1.0005e-9 → 1.0075e-9 (+6.95e-12) | 2e-9 → 2e-9 (+0) | 0.00026909 → 0.0037426 (+0.0034735) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/27C` | 1.0016e-9 → 1.0093e-9 (+7.71e-12) | 2e-9 → 2e-9 (+0) | 0.00080519 → 0.0046582 (+0.003853) | 1.0016e-9 → 1.0084e-9 (+6.75e-12) | 2e-9 → 2e-9 (+0) | 0.00080519 → 0.004182 (+0.0033768) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/125C` | 1.0011e-9 → 1.0075e-9 (+6.42e-12) | 2e-9 → 2e-9 (+0) | 0.00056539 → 0.0037745 (+0.0032091) | 1.0011e-9 → 1.0066e-9 (+5.46e-12) | 2e-9 → 2e-9 (+0) | 0.00056539 → 0.0032959 (+0.0027305) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 1.0016e-9 → 1.0074e-9 (+5.81e-12) | 2e-9 → 2e-9 (+0) | 0.00078055 → 0.0036835 (+0.0029029) | 1.0016e-9 → 1.0067e-9 (+5.13e-12) | 2e-9 → 2e-9 (+0) | 0.00078055 → 0.0033451 (+0.0025645) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/27C` | 1.0024e-9 → 1.0086e-9 (+6.17e-12) | 2e-9 → 2e-9 (+0) | 0.0011989 → 0.0042852 (+0.0030863) | 1.0024e-9 → 1.0078e-9 (+5.45e-12) | 2e-9 → 2e-9 (+0) | 0.0011989 → 0.0039244 (+0.0027255) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/125C` | 1.0023e-9 → 1.0078e-9 (+5.57e-12) | 2e-9 → 2e-9 (+0) | 0.0011375 → 0.0039211 (+0.0027836) | 1.0023e-9 → 1.0071e-9 (+4.81e-12) | 2e-9 → 2e-9 (+0) | 0.0011375 → 0.0035416 (+0.0024041) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 1e-9 → 1.0056e-9 (+5.54e-12) | 2e-9 → 2e-9 (+0) | 1.8692e-5 → 0.0027885 (+0.0027698) | 1e-9 → 1.005e-9 (+4.98e-12) | 2e-9 → 2e-9 (+0) | 1.8682e-5 → 0.0025113 (+0.0024927) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/27C` | 1.0008e-9 → 1.0067e-9 (+5.88e-12) | 2e-9 → 2e-9 (+0) | 0.00041291 → 0.0033534 (+0.0029405) | 1.0008e-9 → 1.0061e-9 (+5.28e-12) | 2e-9 → 2e-9 (+0) | 0.0004129 → 0.0030549 (+0.0026419) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/125C` | 1.0012e-9 → 1.0068e-9 (+5.52e-12) | 2e-9 → 2e-9 (+0) | 0.00061807 → 0.0033783 (+0.0027602) | 1.0012e-9 → 1.0061e-9 (+4.88e-12) | 2e-9 → 2e-9 (+0) | 0.00061822 → 0.0030614 (+0.0024431) |

Each cell of a link leg's tables is `schematic → extracted (Δ)`, Δ the absolute difference in the column's unit, and **bold** marks a side that misses its own limit. A column with no limit (`—` in the summary) is a report-only measurement: both sides read `pass` whatever their value, so its number is an observation, never a verdict. The corner id names the family's supplies (`vdd_*`), which the grid sweeps together.
<!-- /delta-tables -->

**The schematic side is the circuit item 5 measured.** Against item 5's cited records, the link
schematic legs reproduce: `channel_eye` matches `sim/channel-eye/records/20261212T210051Z-ch` on
4410 common values with 4363 identical to the digit and the other 47, all integrated energies
(`t26_energy_per_bit_simulated_j`, `e_*_j`), within 1.9e-5 relative; `clock_path` matches
`sim/clock-path/records/20261205T101615Z` on 675 common values with 585 identical, and the 90 that
differ are exactly the two T-04 `pin` levels at all 45 corners, which read another node by design.
T-17's six measurements are identical at every corner. So a delta below is the extraction's.

**T-01 fails extracted at one corner** and is tracked in #577. At `mos_ss/1.080V/-40C` no sampling
phase of the twenty reads all 127 period bits of both lanes: the best phase misreads 32, where the
schematic side has 6 phases open, and the DOUT edge count falls from 57 to 31. At `mos_ss/1.080V/27C`
the open phases fall from 10 to 4 and the row still passes. Every other corner passes. The
pre-layout row passes at all 45.

**T-17 passes extracted at all 45 corners** with DCD −0.234 % … +0.784 % on clk and clkb against ± 3 %,
from −0.414 % … +0.309 % on the schematic side, the largest extracted value at
`mos_ss/1.080V/27C`. The clock-path report's own status is nevertheless `error`: its four
report-only T-02 measurements, which are not item 7 rows (DR-0026) and carry no bound, find no 6th
DOUT crossing of the data lane on the extracted side at `mos_ss/1.080V/-40C` and produce a value at
the other 44 corners. The grader reads that as `check_failed` for the whole citation, so
`clock_path.pex.report.json` is cited `unmet` / `check_failed` for a row that passes; T-01's
failure at the same corner in the channel-eye leg (#577) is the same phenomenon. The measurements
were kept as the family defines them: dropping them after seeing the result would be selecting the
evidence. The report-only clock-path latency (`t04_latency_s`) is 213–490 ps extracted against
179–403 ps.

**T-09, T-15, T-16, T-18 and T-26 pass extracted at every corner.** The largest pin peak is
0.01964 × VOS extracted (0.01896 × VOS schematic) against 0.25, with every single excursion 0 s
against 0.4 ns. With `ch_device_load = 0` the pins are copies of the channel's far end, so these
peaks reflect the TX cells' extraction and the channel. Pair skew (T-15) grows from
−9.70 … +9.65 ps to −16.06 … +15.96 ps against ± 60 ps. The data-to-clock offsets (T-16)
run 490.97–507.03 ps extracted (494.6–505.3 ps schematic) against 470–530 ps, 20.97 ps from the
nearer bound. The eye height (T-18) is 0.5371–0.6590 V against 90 mV, and the
number of open eye windows (report-only) is 11 or 12 at every corner on both sides. Energy per bit
(T-26) is 0.4484–0.7890 pJ simulated (0.3896–0.7071 pJ schematic) against 1 pJ.
The largest value is at `mos_ff/1.320V/125C`.

## The two defects (both fixed in klt 0.10.0; kept as the record of what blocked the item)

Both are reproduced by `records/20261113T130846Z/` (`run_pex.sh probe`), which runs each leg
twice for exactly this purpose. The reproduction used klt 0.9.0. The pin, 0.10.0
(`signoff/KLT_VERSION`), includes [PR 5501](https://github.com/2AMLogic/klayout-tools/pull/5501)
for defect 1 and [PR 5506](https://github.com/2AMLogic/klayout-tools/pull/5506) for defect 2.
The same probe under the pin is `records/20261210T210105Z/`: all four legs load and simulate,
0 of 48 `delta[]` rows error where the 0.9.0 record has 48 of 48, and the `envbackend` legs
return the `named` legs' values to the digit. Each section below keeps the defect as it was
reproduced; the `--device-model` refusal and neither rejection was used to get past it.

0.10.0 also includes [PR 5523](https://github.com/2AMLogic/klayout-tools/pull/5523), which
lifts the one-`--top` limit; see "One extracted top per run".

### Defect 1 — `options.osdi_preload` is dropped when the backend is not named

*Filed as [2AMLogic/klayout-tools#5492](https://github.com/2AMLogic/klayout-tools/issues/5492).
Does not block this item: every committed
request here states its own `backend`, so the campaign never takes this path.*

When neither `--backend` is given nor the testbench request carries a `backend` field,
`klt pex` resolves the backend from `$KLT_SIM_BACKEND` (which this fleet exports as `batch`),
strips every `options.osdi_preload` entry as "the runner will resolve it" — and then runs the
deck on the **local** ngspice anyway (`environment.engine_host: "local"`). The generated
corner deck carries no `pre_osdi` line, so every PSP103 device is unknown and both legs die:

```
Warning: Model issue on line 232 :
  .model xtx_h.xesd.xmn1:sg13g2_lv_nmos_psp psp103va type=+1 level=103.60  ...
Unknown model type psp103va - ignored
...
Error on line 265 or its substitute:
  n.xtx_h.xesd.xmn1.nsg13_lv_nmos pad_h 0 0 0 xtx_h.xesd.xmn1:sg13g2_lv_nmos_psp w= ...
Unable to find definition of model xtx_h.xesd.xmn1:sg13g2_lv_nmos_psp
```

(`records/20261113T130846Z/aib_io_tx.envbackend.schematic.ngspice.log`.) Adding `--backend
local` to the same command emits the four `pre_osdi` lines and the leg passes — so the option
is understood, just discarded on one resolution path. `klt sim` run directly on the same
request always emits them, whatever the backend resolution.

### Defect 2 — the `sg13g2` deck writes `dantenna`/`dpantenna` as a `D` card the PDK cannot resolve

*Filed as [2AMLogic/klayout-tools#5491](https://github.com/2AMLogic/klayout-tools/issues/5491).
**This blocked the item 7 reproduction on klt 0.9.0.***

The extracted netlist is otherwise fully simulatable: MOS devices come out as `X` calls to the
PDK subcircuits (`X$1 … sg13_lv_nmos L=0.35U W=2U AS=… PS=…`) and so do the poly resistors
(`X$134 … rppd l=2U w=2U`). The antenna diodes do not — they come out as bare `D` cards naming
a `.model`:

```
D$133 PAD__t0 VDDIO__t3 dpantenna A=20.25P P=18U
```

The SG13G2 ngspice PDK defines `dpantenna` (and `dantenna`) **only as a `.subckt`** —
`libs.tech/ngspice/models/diodes.lib`, a three-diode composite parameterised by `l`/`w`:

```
.subckt dpantenna 1 2
.params l=780n w=780n DEV_A=(l*w)/1p DEV_P=(l+w)/0.5u DEV_C=4
D1 1 2 dparea area=DEV_A
D2 1 2 dpperim area=DEV_P
D3 1 2 dpcorner area=DEV_C
.ends
```

There is no `.model dpantenna` anywhere in the PDK, so ngspice stops at netlist load:

```
Error on line 413 or its substitute:
  d.xtx_h.d$132 xtx_h.\$3__t1 xtx_h.vddio__t6 dpantenna a=4p p=8u
could not find a valid modelname
    Simulation interrupted due to error!
```

(`records/20261113T130846Z/aib_io_tx.named.extracted.ngspice.log`; the RX leg fails the same
way at its own line.) **Every** I/O cell this block draws contains `aib_pad_esd`, which is two
antenna diodes, so no top short of a diode-free cell avoids it — and there is no diode-free
cell, nor should there be.

`--device-model CLASS=SUBCKT` is the flag shaped for exactly this, and it refuses the class:

```
$ klt pex … --device-model dpantenna=dpantenna --extract-only
extraction failed: --device-model class 'dpantenna' is not a bipolar class of
deck 'sg13g2' (bindable classes: none)
```

#### What was considered and rejected

- **A `.model dpantenna d …` shim in the bench body.** ngspice would resolve the `D` card, and
  the schematic side would keep using the PDK `.subckt`, so both legs would run. Rejected: no
  single `.model` reproduces a three-diode area/perimeter/corner composite, so the two legs
  would model the ESD diode differently and every `delta[]` row — T-24 above all, which *is*
  the diode's capacitance — would report a hand-fitted model error as a parasitic effect. That
  is a worse outcome than no number.
- **`--measure-command` with a netlist rewritten from `D … A=,P=` back to `X … l=,w=`.** The
  inverse is exact (`A = w·l`, `P = 2(w+l)` ⇒ `w = l = 4.5 µm` and `2 µm`, matching
  `design/aib_pad_esd.spice`), so this would work and would produce rows. Rejected: it moves
  the measurement outside `klt pex`'s own testbench contract *and* silently simulates something
  other than the netlist the report pins by `extraction.netlist_sha256`. A citation whose
  provenance chain says "the extracted netlist" while the numbers came from a repo-side rewrite
  of it is not evidence this project should file.
- **Waiting for a pin bump.** At the time, the newest dev build had the same defect. It is what
  was eventually done: the campaign above ran once 0.10.0, a published release, carried PR 5506.

## Extraction model: what the numbers do and do not include

Quoted from the reports' own `extraction.model` field (`records/*/*.report.json`), not restated:
the lumped-RC model is

- **capacitance** — net-to-ground for every net's own (non-coupled) area/perimeter, plus
  net-to-net for vertical-overlap coupling;
- **coupling** — vertical overlap (crossover) unconditionally; lateral (same-layer, sidewall)
  coupling **only** for a net pair naming a declared `--critical-net`, and these runs declare
  none (`extraction.critical_nets: []`), so no lateral coupling is modelled at all. Fringe
  shielding is not modelled;
- **resistance** — a single lumped series resistance per net, distributed as a star across that
  net's device terminals, not a per-segment RC ladder (`extraction.distributed_rc: false`);
- **frequency** — quasi-static: one frequency-independent R and C per net, no skin effect, no
  distributed transmission-line behaviour;
- **substrate** — tied to ground through 1e12 Ω, i.e. capacitively floating in transient
  analysis, DC reference only.

Three consequences of that model are visible in the campaign above. The ground capacitors return
through the synthesized substrate net, which the 1e12 Ω tie holds at DC and not at AC, so a
capacitance read on an extracted netlist depends on what else shares that net unless the bench
holds it, as the T-24 pin benches now do ("Substrate reference of the T-24 benches"; "What the
campaign measured", point 2). A net drawn on several layers is charged each layer's own
capacitance to ground, which is the pad stack (point 3). And a net's wire resistance appears as
a resistor on each of its device terminals, which is the T-08 path (point 4).

Every result above is therefore a **layout-extracted estimate, not silicon**, and specifically
one with no lateral coupling and no distributed RC. For the I/O column that matters most where
two pad nets run alongside each other over a 55 µm pitch — the array-skew risk this canary names
— so no skew claim may be read from these records: a campaign that wants one declares
`--critical-net` on the pad nets first.

### The T-15 column-skew bench (item 6): what the pinned grader can extract, the composed bench, and its `klt pex` leg

Item 6 gives a conditional extrapolation of the 20-lane T-15 exceedance probability
from the pair statistics (`sim/mc/README.md`). The bound assumes independent, identically
distributed lane delays on ideal rails and Gaussian edge-pair tails out to 7σ, with each
population μ ± 7σ window inside ±60 ps. The layout-dependent part of that skew is declared
not covered in [DR-0038](../../spec/decisions/0038-t15-item6-coverage-disposition.md): the
shared `VDDIO`/`VSS` rails, which join by abutment across the cells so that the impedance
from the feed to lane *i* depends on where the feed enters, which `layout/` does not define;
neighbour coupling at the column edges; and the route from the data path to each lane's
`DIN` stub. Issue #541 owns the bench: the `klt pex` leg is below ("The `klt pex` leg"),
its 45-corner campaign has not completed yet ("The 45-corner campaign"), and the nine TT cases on the
strapped stream are below ("The nine TT cases on the strapped stream"). The original extraction and the
two-corner probe ran on the pre-DR-0040 stream `d44ff0ab…` with klt 0.10.0.

**No extraction of the assembled column yields a usable rail.** `aib_io_column_tx` (3312
devices, 293 nets) and `aib_io_column_rx` (1228 devices, 164 nets) both extract under the
pin, in 31 s and 16 s, `body_bias: "biased"`. The three net-resistance models were read on
the TX column:

1. **The default model.** `VDDIO` reports `resistance_ohm` 2982.56 (Metal1 1958.0, Metal2
   694.1, Metal3 330.4) and gives each of its 3696 device terminals its own leg to one hub,
   the subcircuit pin. The hub is ideal, so no lane sees rail impedance and the gradient
   along the column is zero by construction.
2. **`--distributed-rc`** (with `--critical-net VDDIO --critical-net VSS --critical-net-pattern
   'PAD*'`, 40 s) replaces the star with a 3695-segment ladder through all 3696 terminals in
   column order. Its segments sum to 2984.1 Ω, the net's series total: **123 Ω per 55 µm slot
   and about 1492 Ω from the pin to either end** (VSS: 1228 Ω). The strip itself is a few ohm per slot (next
   paragraph); the total is the cells' terminal stubs, summed in series and spread along the
   chain, as the tool documents ("the ladder redistributes the same totals … it cannot
   repair parallel resistance"). It is not a model of a rail with taps.
3. **`--resistance-graph`** on the column falls back with `graph_too_large`: 7152 terminals
   on `VDDIO` and 5136 on `VSS` against the default cap of 64. On the unit cell, with the
   caps raised (500 terminals, 20000 cells, 30000 nodes, 100000 edges), the graph is
   `unsupported` for another reason: `via_resistance_unknown` on every `metal0`→`metal1` and
   `metal1`→`metal2` landing. So `--resistance-network` is out of reach
   on this deck today.

Two things follow. A same-layer neighbour search finds nothing to couple either:
`parasitics.lateral_coupling` reads `"unmodelled"`, because the `sg13g2` deck of 0.10.0
curates no `metal_sidewalls` (2AMLogic/klayout-tools#9653, closed 2026-12-10, after the
pin; the `v0.10.1`…`v0.10.3` tags are not pinned). And the rail between the cells has to be
composed in the bench, from what the stream draws.

**The composed bench.** `column_rail_probe.py` builds the 24 slots of
`layout/gen_io_column.py` (`D0..D10`, `CLK|CLKB`, `D11..D19`, `SP0`, `SP1`) from the four
drawn cells using the manifest's single-top extraction options. For each cell, the probe
checks the stream against the report's input hash and the emitted netlist against
`extraction.netlist_sha256` in the December 21 extraction record. Between adjacent slots' rail pins it puts
the drawn Metal3 strip. On the original stream its width as
drawn, area over length, 1.8896 µm (the generator's 1.6 µm rectangle plus the router's
anchors; the bare rectangle would read 3.025 Ω), the 55 µm pitch, and the deck's own 0.088
Ω/□, read from the pinned deck at run time: **2.561 Ω per slot, 61.47 Ω end to end**. Since
#609 the stream also draws a TopMetal1 power strap over each rail (`layout/README.md`,
"Power straps over the rails"), joined to the rail by one via stack per cell, and the probe
puts the strip and the strap in parallel, each measured off the stream: on `c98eb155…` a
20 µm band at the deck's 0.018 Ω/□ beside the strip, **0.0486 Ω per slot, 1.17 Ω end to
end** (`benches/column_plan.json`). The stack's own resistance, a few milliohms over nine
cuts, and the cell's own piece of band are in that cell's extracted netlist. The
CLK and CLKB share a cell that attaches at the column centre. All 24 wires cross the
declared channel (`ch_device_load = 1`, as in `sim/mc/tb_t15_arr.cir`) to their receiver
pads, with 5 fF on each receiver output. Every wire switches at 2 ns with a 100 ps
ramp between ground and the selected supply voltage. CLK and SP0 follow D0. CLKB
switches opposite to CLK, and SP1 follows D1. OE stays high. The ideal supply feeds
the rail at one end, the centre, or both ends. The TX and RX columns use the same
feed position on separate dies. The rails carry the capacitance of the extracted
cell pins, and the substrate is at AC ground. A data lane's arrival is measured when
its RX pad crosses its own receiver's mid-rail.

**The two-corner probe (pre-DR-0040, stream `d44ff0ab…`).** The probe used the pinned klt 0.10.0 environment with KLayout 0.30.14
and ngspice-47. Spread is the latest minus the earliest arrival over the 20 data
lanes, D0..D19. T-15's pair limit is ±60 ps.

| Corner | Feed | All 20 lanes rise | All 20 lanes fall | 10 rise, 10 fall | Min TX VDDIO at D19, all rise (V) |
|---|---|---:|---:|---:|---:|
| `tt/1.200V/27C` | one end | 863.44 ps | 940.21 ps | 959.19 ps | 0.6503 |
| `tt/1.200V/27C` | centre | 211.35 ps | 234.71 ps | 237.44 ps | 0.8041 |
| `tt/1.200V/27C` | both ends | 218.35 ps | 251.54 ps | 256.02 ps | 1.0203 |
| `ss/1.080V/125C` | one end | 934.86 ps | 1029.53 ps | 1062.96 ps | 0.6372 |
| `ss/1.080V/125C` | centre | 224.10 ps | 248.55 ps | 265.43 ps | 0.7889 |
| `ss/1.080V/125C` | both ends | 236.08 ps | 271.36 ps | 287.44 ps | 0.9529 |

With all data lanes rising at `tt` and the feed at one end, D0 crosses first and
D19 crosses 863.44 ps later. D10 and D11 arrive 379.23 and 536.38 ps after D0.
With the centre feed, D10 and D11 cross together, followed by D19 at 193.78 ps
and D0 at 211.35 ps. The centre feed gives the smallest spread at both corners
for each pattern measured. Feeding both ends keeps D19's minimum `VDDIO` highest
during the rising edge. Every measured spread exceeds the 60 ps magnitude of
the T-15 pair limit.

On the DR-0040 stream (`40c21f25…`), a local `--feeds end --patterns all_rise`
replay at `tt/1.200V/27C` measured all 20 crossings, with a spread of 874.99 ps and a
minimum TX VDDIO of 0.6486 V at D19.

**What the probe is.** A diagnostic, not a record: two corners, local, no Monte Carlo, and
nothing in it grades T-15.

**The diagnosis before the fix (#609).** On `b5fe8a73…`, the stream before the straps, both
rails' ohms per slot were scaled on the composed bench at `tt/1.200V/27C`, one end fed, all
lanes rising:

| Ohms per slot | 2.561 (as drawn) | 0.256 | 0.0768 | 0.0256 | 0 |
|---|---:|---:|---:|---:|---:|
| Spread D0..D19, ps | 852.38 | 90.63 | 27.36 | 9.19 | 0.00 |

The spread is the rail's resistance: linear at about 355 ps per Ω per slot below 0.3 Ω,
and zero on ideal rails, so nothing else in the composed column separates the lanes. With
one end fed and all lanes rising, TX VDDIO at D19's slot fell to 0.6500 V; all falling,
TX VSS there rose to 0.1642 V. `layout/README.md` ("Power straps over the rails") draws
the fix: a TopMetal1 band over each rail.

**The nine TT cases on the strapped stream (`c98eb155…`, #609).** `run_pex.sh probe column`
on this stream, local, klt 0.10.0, 207 `delta[]` rows, 0 error rows, `status: pass`: every
`t15_column_*` is within ±60 ps on the schematic and the extracted side. Spread is the
latest minus the earliest arrival over the 20 data lanes, extracted side; the pair named
is the earliest and the latest lane.

| Feed | All 20 lanes rise | All 20 lanes fall | 10 rise, 10 fall | Min TX VDDIO at D19, all rise (V) | Max TX VSS at D19, all fall (V) |
|---|---:|---:|---:|---:|---:|
| `tt/1.200V/27C` one end | 17.42 ps (D0, D19) | 19.92 ps (D0, D19) | 28.49 ps (D0, D19) | 1.1199 | 0.0717 |
| `tt/1.200V/27C` centre | 3.56 ps (D10, D0) | 4.24 ps (D10, D0) | 13.53 ps (D10, D1) | 1.1775 | 0.0203 |
| `tt/1.200V/27C` both ends | 4.09 ps (D0, D10) | 4.94 ps (D0, D10) | 14.17 ps (D0, D11) | 1.1914 | 0.0077 |

The schematic side reads 14.31 / 18.66 / 19.29 ps from one end, 2.89 / 4.07 / 6.13 ps from
the centre and 3.35 / 4.68 / 6.72 ps from both ends, so the rail's skew is 20 ps there
before any parasitic, against 681.57 ps before the straps. The same nine cases read 206 to
929 ps on `bb8237d6…` (`records/20261221T035111Z/`). With one end fed and all lanes rising,
D19 still arrives last, 17.42 ps after D0, and TX VDDIO at its slot bottoms at 1.1199 V:
the feed position is unchanged in the model, and a one-end feed keeps the largest spread of
the three at every pattern. The alternate pattern keeps about 9–11 ps between a rising lane
and its falling neighbour, the same at both ends of the column: that is the rise/fall
asymmetry of the driver on the modeled channel, not the rail. A first strap of 10 µm
(0.095 Ω per slot) read
45.59 ps worst at TT and 57.54 ps at `ss/1.080V/125C` for the one-end alternate case (a
single standalone probe run, not a record), 4 % under the limit; at 20 µm the same
standalone probe reads 37.65 ps there. The two ngspice logs are stored losslessly as
`.ngspice.log.gz`. [Column probe](records/20261224T034255Z/record.json)

**The nine TT cases on the shipped stream (`f9d84ab6…`, #591 and #182).** `run_pex.sh
probe column` on this stream, local on a dispatch worker, klt 0.10.0, 207 `delta[]` rows,
0 error rows, `status: pass`: the four drawn cells extract to the current extraction
record's netlists (`records/20261224T110047Z/`, 136 / 52 / 272 / 80 devices), and every
`t15_column_*` is within ±60 ps on both sides. Spread as above, extracted side; the pair
named is the earliest and the latest lane.

| Feed | All 20 lanes rise | All 20 lanes fall | 10 rise, 10 fall | Min TX VDDIO at D19, all rise (V) | Max TX VSS at D19, all fall (V) |
|---|---:|---:|---:|---:|---:|
| `mos_tt/1.200V/27C` one end | 17.48 ps (D0, D19) | 19.96 ps (D0, D19) | 28.46 ps (D0, D19) | 1.1198 | 0.0717 |
| `mos_tt/1.200V/27C` centre | 3.58 ps (D10, D0) | 4.24 ps (D10, D0) | 13.48 ps (D10, D1) | 1.1775 | 0.0203 |
| `mos_tt/1.200V/27C` both ends | 4.11 ps (D0, D11) | 4.95 ps (D0, D11) | 14.12 ps (D0, D11) | 1.1914 | 0.0077 |

The schematic side reads 14.35 / 18.68 / 19.25 ps from one end, 2.90 / 4.08 / 6.08 ps from
the centre and 3.37 / 4.68 / 6.68 ps from both ends. Against `c98eb155…` no spread moved
by more than 0.053 ps: the DR-0042 pair in the data receiver (#591) and the L1 route with
its capacitors (#182) draw no rail and no strap, and they leave the column's rail skew
where the straps put it. The three questions the campaign has to state are unchanged: the
feed position, whether the clock and spare slots switch with the data lanes, and the
absence of any model of the feed or of lateral coupling.

This run also priced the bench. On a loaded 8-vCPU dispatch worker the schematic side
took about 1 min and the extracted side 11.5 min, nine steps each, so one extracted corner
is about 690 s of the request's 1160 s `timeout_s` at this corner.
[Column probe](records/20261224T160755Z/record.json)

**The `klt pex` leg.** `gen_pex_benches.py` writes the leg as `column_skew`
(`benches/tb_link_column_skew.cir`, `benches/request_link_column_skew.json`), and
`run_pex.sh probe|delta column` runs it. The four drawn cells extract in one multi-top run
behind the link legs' `--pins` set, as for the two families; every slot is its own instance,
and the rails between the slots are the probe's ladder. The generator is klayout-free, so
the plan it builds from -- slot order, pitch, the strip's and the strap's widths, the deck's two sheet
resistances -- is measured on the stream by `column_rail_probe.py --write-plan` into
`benches/column_plan.json`, with the stream's sha256: `gen_pex_benches.py --check` fails the
moment the stream moves, and the probe's own run refuses a plan that is not what it measures.
The switching and the rail model are the probe's functions, imported, so the diagnostic and
the committed bench cannot disagree. What the leg adds over the probe is the feed and the
switching pattern as **analysis steps**: every tap is a resistor (1 mΩ where a step feeds
the rail, 1 GΩ where it does not; a VDDIO tap from the supply, a VSS tap from ground, as
the probe's zero-volt sources), every TX wire has a polarity control that selects the
rising or the falling stimulus for its `DIN`, and each of the nine steps (one end, the
centre, both ends × all rise, all fall, alternate) resets the circuit and sets all thirty-six
in full. Without the reset a later step inherits the previous transient's solver state and
loses its crossings; with it, each step is its own deck. Each step measures the twenty data
lanes' crossings (`t_d0..t_d19`, when its RX pad crosses its own receiver's mid-rail) and
the TX VDDIO minimum and VSS maximum at D19's slot; the top-level measurement
`t15_column_<step>` is the latest minus the earliest arrival, graded at the **channel-eye
family's own T-15 limits** (`gen_channel_eye.py`, read, not restated): a spread within
±60 ps is exactly every pair of lanes within it. The two clk lanes and the two spares
switch with the data lanes but are not measured, as in the probe.

**The leg's one-corner check on the fleet.** The committed request narrowed to
`mos_tt/1.200V/27C` ran as one batch job per side under klt 0.10.0: 207 `delta[]` rows, 0
error rows, every step's twenty crossings present on both sides, and the nine spreads
missing the ±60 ps limit on both. Its extracted spreads are the probe's at this corner to
within 0.03 ps: 863.46 / 940.23 / 959.22 ps from one end,
211.37 / 234.73 / 237.46 ps from the centre and
218.37 / 251.55 / 256.03 ps from both ends, with the minimum TX `VDDIO`
at D19's slot 0.6503 V from one end, all lanes rising, against the
probe's 0.6503 V; the schematic side reads 681.57 ps for the
same step, so the rail's skew is there before any parasitic. That check is what found the
leg's own defects before any campaign: a VSS feed wired to the supply instead of ground
(every cell without a supply, and crossings at noise level), a twenty-argument `max`
(ngspice's take two; the spread is a balanced tree now), the missing `reset`, and
`fail_on_diagnostic: ["nonconvergence"]` grading a corner inconclusive whose operating
point had recovered through a second homotopy, which is why the request, like the link
legs', carries none. This worker's local ngspice-47 dies on every OSDI deck with
`internal error -- illegal instruction`, the committed clock-path bench included, so the
check ran on the fleet rather than as `run_pex.sh probe column`.

**The 45-corner campaign.** `run_pex.sh delta column` (the committed request in place,
PVT-FULL, batch fleet) has been submitted four times and has not completed. On 2026-12-15
two of its shards were spot-interrupted. On 2026-12-23 all 30 shards were lost before any
corner ran: 17 to the `batch-runner-submit` credential blink (2AMLogic/2am#10176) and 13
to `batch_no_capacity`. On 2026-12-24 at 02:11Z 28 of 30 were refused `batch_no_capacity`
and the two that ran were schematic shards whose extracted twins were lost. On
2026-12-24 at 16:00Z, on the shipped stream `f9d84ab6…`, the four cells extracted and the
first schematic shard's launch was refused `batch_no_capacity` until the run was stopped.
The capacity cause has been one since December 23: durable `request-*` admission holds
that belong to no live launch, five then and six on December 24, take 160 to 192 of the
fleet's 224 vCPU (2AMLogic/2am#10101), so one launch is admitted at a time and the
request's 15 simultaneous waiters refuse each other (2AMLogic/2am#10172). A record is
committed only complete: `unfinished: []`, every corner measured; no partial one is kept,
and nothing ran locally in place of the fleet. The
campaign cannot be made narrow instead. One extracted corner is about 11.5 min
single-threaded on this stream (the probe above), so the 45 are about 8.6 h on one admitted
launch, against about 40 min in the request's 15 parallel shards. #541 is parked on that
defect; the T-15 gap text in `signoff/block-manifest.json` quotes the probes until then.
When the fleet admits again, the next increment is the same command, then
`delta_tables.py layout/pex/records/<UTC>`, the README block, the T-15 gap re-cite and the
signoff re-render. One thing to watch in that run: on this worker's timing a three-corner
extracted shard is about 35 min of the fleet's 3600 s whole-job ceiling.

### `body_bias`: `biased`, checked, on every report

Every report here carries `body_bias.status: "biased"` with `unbiased_device_count: 0` and
empty `unbiased_nets` / `unbiased_pmos_body_nets`, the two delta reports of
`records/20261210T210852Z/` included. That is the tool positively stating it
checked and found every device body on a DC bias path — distinct from a record that never
reported the field. No `--tie-net` is needed, and the "`klt signoff` renders `met` on an
unbiased netlist without grading it" hazard does not apply to these runs.

## One extracted top per run, and no cell holds both ends of a link

`klt pex` extracted **one** `--top` per run until klt 0.10.0. The drawn cell tree is

```
aib_io_column > aib_io_column_tx / aib_io_column_rx
                  > aib_io_tx, aib_io_tx_clk (2 x aib_io_tx)
                  / aib_io_rx, aib_io_rx_clk (2 x aib_io_rx)
```

so no cell below the 48-unit column top contains both a TX and an RX. The `channel-eye` and
`clock-path` benches are **link** benches: they instantiate a transmitter, the declared channel
and a receiver in one netlist. Under the one-top limit a link bench meant extracting **one end
at a time** — TX extracted against a schematic RX, then the reverse. Extracting the whole
column to get both ends in one top is 4320 devices over 45 corners of a 141 ns transient for no
new row coverage, and is not done.

That limitation was filed upstream as a generic gap,
[2AMLogic/klayout-tools#5494](https://github.com/2AMLogic/klayout-tools/issues/5494); it was
first filed as
[#5493](https://github.com/2AMLogic/klayout-tools/issues/5493), which closed as docs-only on
2026-11-13. #5494 closed on 2026-11-28 and 0.10.0 ships it: `--top` is repeatable, every named
cell is extracted on its own and the results are concatenated into the one `-o` netlist, and the
schematic DUT must then declare a `.SUBCKT` for every `--top`.

So a both-ends-extracted link leg is available from one run since the pin, and the two link
families have one each since 2026-12-13: "The link legs" (`records/20261213T064802Z/`). The mode
sets three rules the link benches follow (`gen_pex_benches.py`, `LINKS`): the one DUT file
declares a `.subckt` for every `--top`; content both legs need is inlined into the bench body and
never folded into the DUT, which the extracted side replaces, so the declared channel and the
family's stimulus are in the bench; and one `--pins` set serves every top, ordered so that each
cell's `.SUBCKT` header keeps its LVS reference order (`link_pins`, checked against every
reference). `--tie-declared-pins` is refused with two or more `--top`; the link legs run without
it, which changes nothing on this stream: it tied no pin on the pin legs (no report carries
`pin_ties`) and the unit cells' extractions in the link netlist are byte-identical to the pin-leg
record's. What the mode still does not do is model anything between the cells: each is extracted on
its own, so the inter-cell routing, the shared rails and the neighbour coupling of the column are
in no record here; the 20-lane skew bench is composed instead ("The T-15 column-skew bench"; #541).

## Row split across the TX and RX pads

The column draws 24 TX pads (`aib_io_tx`, ESD plus driver) and 24 RX pads
(`aib_io_rx`, ESD plus receiver). The item 5 schematic uses separate TX and RX
pads. Each PEX leg can probe only its own extracted top.

| Leg (`--top`) | Rows | Steps |
|---|---|---|
| `aib_io_tx` | T-06, T-08 (drive levels, output resistance), T-07 (pin leakage), T-28 (weak pulls), T-24 (pad capacitance at the TX pin) | `drv_nl`, `drv_ld`, `lk_{0,5,10}`, `pu_on`, `pd_on`, `cap_{0,5,10}` |
| `aib_io_rx` | T-07 (pin leakage), T-11 (receiver hysteresis), T-24 (pad capacitance at the RX pin) | `lk_{0,5,10}`, `cap_{0,5,10}`, `rx_up`, `rx_dn` |
| `channel-eye` link (all four `--top`) | T-01, T-09, T-15, T-16, T-18, T-26 | the family's 98 measurements |
| `clock-path` link (all four `--top`) | T-17 (T-04 and T-02 report-only) | the family's 15 measurements |

`aib_io_rx` is the data-pin leg of T-24. The clock RX pins also need their own
capacitance sweep. T-28 is TX-only: the receiver cell has no weak pulls, so the two pull steps are dropped
from that leg rather than reported from a default state under a T-28 name
(`gen_pex_benches.py`, `MEASUREMENT_NEEDS`). Each PEX leg uses the same limits as `sim/dc-static/gen_dc_static.py`, so the spec
bound stays the only threshold and no delta tolerance is invented.

### What the split already shows pre-layout (schematic leg, verified)

The following comparison predates the DR-0031 diode adoption and RX pad correction. At `tt / 1.200 V / 27 C` it reproduces item
5's committed record (`sim/dc-static/records/20261112T001207Z/report.json`) **exactly** for
every row whose circuit the merge does not change — T-06 (`8.559169e-08` V droop,
`1.446819e-07` V VOL), T-08 (`56.26209` / `52.69882` Ω), T-28 (`13340.54` / `13047.72` Ω) — which
is the check that the assembled DUTs are the same circuit item 5 measured.

Where it differs, it differs for a stated reason:

| Measurement | Item 5 (combined pin) | TX pad | RX pad |
|---|---|---|---|
| `t24_cpin_ff` (`cap_0` / `cap_5` / `cap_10`) | 81.7 / 91.1 / 87.2 fF | 76.9 / 78.4 / 83.2 fF | 33.5 / 41.0 / 33.4 fF |
| `t07_t28_ipin_a` (`lk_0`) | 2.63e-9 A | 2.59e-9 A | 4.80e-11 A |
| `t11_hyst_mv` | 0.00096 mV | — | 0.00084 mV |

The historical item 5 bench carried **one** ESD structure shared by a driver and a receiver; the two
drawn pads carry one each, which is why TX + RX exceeds the combined figure. **This is not a
post-layout result and is not cited as evidence** — it is the pre-layout value of the same
circuit at the pins the layout actually draws, and it says that T-24's pre-layout margin at the
real pins (76.9 fF and 33.5 fF against ≤ 100 fF) is wider than the 96.4 fF worst case item 5
records for the combined pin. For today's DUTs the same check is the campaign's schematic leg
against item 5's cited record (`sim/dc-static/records/20261205T073331Z`, "What the campaign
measured"), and whether the layout consumes that margin is answered under "Results".

## Files

| File | What |
|---|---|
| `gen_pex_benches.py` | writes everything in `benches/`; `--check` fails on a stale file |
| `benches/<top>.dut.spice` | the schematic assembly for one I/O cell: a `.subckt` with the pin list and order of `layout/lvs/<top>.ref.spice`, calling the item 1 cells, whose text is inlined verbatim from `design/`. One self-contained file, so the bench has exactly one `.include` |
| `benches/tb_dc_static_<top>.cir` | the bench body: that single `.include`, the supply, and this leg's stimulus |
| `benches/request_dc_static_<top>.json` | the `klt sim` request; corner grid, steps, measurement names and limits imported from `sim/dc-static/gen_dc_static.py`, never restated |
| `benches/link.dut.spice` | the one schematic DUT of the two link benches: a `.subckt` for every drawn cell (`--top` is repeatable, so all four extract into one netlist), then the item 1 cells inlined verbatim |
| `benches/tb_link_<family>.cir` | the link bench body of `channel_eye` and `clock_path`: the single `.include`, the declared channel inlined verbatim (`spec/channel/channel_rc.cir`, `sim/harness/channel_link.inc`), the family's stimulus, and the schematic link bench's cells swapped for the drawn cells |
| `benches/request_link_<family>.json` | the family's own `klt sim` request (`sim/channel-eye/gen_channel_eye.py`, `sim/clock-path/gen_clock_path.py`) re-pointed at the link bench: corner grid, analysis, measurement names, limits and T-01's reference stimulus, never restated |
| `benches/column_plan.json` | what the `column_skew` leg is built from, measured on the stream by `column_rail_probe.py --write-plan`: the slot order and pitch, the rail strip's width, each rail's TopMetal1 strap width, the deck's two sheet resistances and the stream's sha256. `gen_pex_benches.py --check` fails the moment the hash is no longer the stream's |
| `benches/tb_link_column_skew.cir` | the T-15 column bench body: the single `.include` of the link DUT, the declared channel inlined, the 24 slots of the column as instances of the four drawn cells, the composed VDDIO/VSS rails between them, and the feed taps as resistors the request's steps set |
| `benches/request_link_column_skew.json` | the column leg's request: PVT-FULL on the one supply `vsup`, nine analysis steps (three feeds × three switching patterns), each step's twenty lane crossings and the TX rails at D19's slot, and nine T-15 spreads graded at the channel-eye family's own limits |
| `benches/extraction.json` | layout, deck, PDK, `--label-layer` roles and the per-top `--pins` list, in one machine-readable place the script, both local probes and the record read. It is also the script's list of legs, in its order: a top with spec rows is a pin leg, and every `links` entry a multi-top leg |
| `extraction_args.py` | the manifest's `klt pex` arguments, translated once: a single top's (both local probes import `single_top`) and a link leg's multi-top ones, behind the same deck, PDK and label-layer formatting; `run_pex.sh` reads either off its command line (`layout`, `options <top>`, `link <leg>`) |
| `run_pex.sh` | `extract` / `probe` / `delta`; `probe` and `delta` take `pins` (default), `links`, `column` or `all`, whose pin and link legs are the manifest's, so a leg added to the generator needs no edit here; `delta` hands `klt pex` each committed request in place, `probe` a staged one-corner copy; writes one append-only record per run |
| `records/<UTC>/` | append-only reports, `record.json`, and the log that names each outcome: the ngspice log for a local `probe`, `klt`'s stderr for a fleet `delta` |
| `delta_tables.py` | derives the "Results" tables from a delta record; `--check` fails when the README block differs. For a column-skew record: the nine spreads, each step's lane arrivals relative to the earliest lane, and the rails |
| `t24_reference_probe.py` | the local one-corner diagnostic behind "Substrate reference of the T-24 benches" and "What the campaign measured", point 3: the extracted netlist of each pin leg in five benches, the committed bodies as committed and with the bench's `vsubs` card deleted, plus the pin behind `CPAD`. Needs the PDK; not a record |
| `column_rail_probe.py` | local diagnostic for the 24 drawn slots on the Metal3 rails and their TopMetal1 straps, in parallel, with three feed positions; reads its geometry and extracts its cells from the stream `benches/extraction.json` names. `--write-plan` measures the same into `benches/column_plan.json` for the generator, and a run refuses a plan that is not what the stream measures. Needs the PDK and the pinned deck. `--selftest` checks the generated deck without either dependency |
| `test_pex_benches.py` | offline self-test of the invariants `klt pex` needs (one `.include`, DUT pins == LVS pins, each DUT cell flattened is its LVS reference's circuit, node counts, row split, 45 corners, capacity wait), of the substrate reference (the T-24 benches' one `Vvsubs` card, the generator's refusals, the probe's distinct floating and tied cases and no deck with two sources on `vsubs`), of the column-skew leg (the plan is the shipped stream's, the bench is the probe's column, every step sets the feed and the switching in full, T-15's limits are the family's), of the delta records the README cites and of their tables, and of the one translation of the manifest into single-top and link arguments: the runner's command line and both local probes carry it, the manifest's stream included |
| `test_run_pex.sh` | offline self-test of the runner's abort contract, of `extract`'s and every delta leg's command line (`delta` in place, `probe` staged), of the record's request pins, of the single-top arguments every `extract` call and pin leg carries and of the link arguments every link leg carries, whole and in order, that a failed argument helper stops the run before `klt pex` or a record, that a link family added to the generator runs under `links` and `all` with no runner edit, and that an unreadable leg list stops the run the same way, against a stubbed `klt pex` |

`layout/lvs/<top>.ref.spice` is the LVS **comparison** form — plain `M …/X …/D …` element cards
against device-class names (`nfet`, `rppd`, `dpantenna`). It is not simulatable, which is why
the schematic DUTs here are generated separately rather than reusing it.

## Records

| Record | Mode | What it establishes |
|---|---|---|
| `20261113T130842Z` | `extract` | extraction of all four drawn cells: device/net counts, `extraction.model`, `body_bias: biased`. Input hash is the **pre-#248** stream, superseded by `20261114T025329Z` below — history, not the cited evidence |
| `20261113T130846Z` | `probe` | the reproduction of both defects under klt 0.9.0: `*.envbackend.*` (defect 1) and `*.named.*` (defect 2, with the schematic side passing) |
| `20261114T025329Z` | `extract` | the same extraction re-run after #248 regenerated `layout/aib_io_column.gds` for the DR-0016 spare placement — superseded by `20261120T202530Z` below, history |
| `20261120T202530Z` | `extract` | the same extraction re-run after #387 redrew `Resd` at the netlist size (`l = 1 um`): input hash `54b42956…`, superseded by `20261123T093102Z` below, history |
| `20261123T093102Z` | `extract` | the same extraction after #398 regenerated the stream for the adopted supply-referenced receiver: input hash `d44ff0ab…`, `aib_io_rx` 52 devices / 9 nets. Includes both clock tops |
| `20261210T210105Z` | `probe` | the 0.9.0 reproduction replayed under the pin, klt 0.10.0: both defects gone, 0 of 48 `delta[]` rows error |
| `20261210T210852Z` | `delta` | superseded pin-leg baseline on pre-DR-0040 stream `d44ff0ab…`: 1080 `delta[]` rows, 0 errors; T-24 and T-08 fail extracted (#552 baseline; history) |
| `20261213T064320Z` | `probe` | the two link legs, one corner (`mos_tt`, 1.200 V, 27 C), local, klt 0.10.0, before the link submit: both load and simulate, 113 `delta[]` rows, 0 errors, and the unit cells extract to the pin-leg record's netlists |
| `20261213T064802Z` | `delta` | superseded link-leg baseline on pre-DR-0040 stream `d44ff0ab…`: 5085 `delta[]` rows, 4 error rows (report-only T-02, one corner); T-01 fails extracted at one corner (history) |
| `20261213T160125Z` | `delta` | archived pin-leg campaign on DR-0040 stream `40c21f25…`: TX, RX, and clock TX (`aib_io_tx_clk`) legs, PVT-FULL, batch fleet, klt 0.10.0. 1620 `delta[]` rows, 0 errors; T-06, T-07, T-08 (data and clock TX, 270/270), T-11, and T-28 pass extracted; T-24 fails (#551). Cited under 7.analog before the December 21 redraw |
| `20261213T161444Z` | `delta` | archived link-leg campaign on DR-0040 stream `40c21f25…`: `channel-eye` and `clock-path` link requests, PVT-FULL, batch fleet, klt 0.10.0, every drawn cell extracted in one run per family. 5085 `delta[]` rows, 4 error rows (report-only T-02, one corner); T-09, T-15, T-16, T-17, T-18, T-26 pass extracted; T-01 fails at one corner (#577). Cited under 7.analog before the December 21 redraw |
| `20261221T211917Z` | `extract` | extraction of all four drawn cells on stream `b5fe8a73…` (#608's final stream): 50 / 80 / 136 / 272 devices, 9 / 10 / 17 / 29 nets, `body_bias: biased`; superseded by `20261224T034051Z` |
| `20261224T022845Z` | `probe` | the three pin legs with the substrate tied (#551), one corner (`tt`, 1.200 V, 27 C), local, klt 0.10.0, before the fleet submit: every leg loads and simulates on both sides in both variants, 0 error rows; all 36 schematic values are the archived campaign's at that corner, and the data RX pin reads 124.72 / 125.73 / 126.53 fF extracted against 59.64 / 66.43 / 79.23 fF schematic. Not cited |
| `20261224T034051Z` | `extract` | the same extraction on stream `c98eb155…` (#609, TopMetal1 straps over the rails): the same device and net counts, each `extraction.netlist_sha256` moved (every unit now carries its piece of strap) |
| `20261224T034255Z` | `probe` | the column-skew leg, one corner (`mos_tt`, 1.200 V, 27 C), local, klt 0.10.0, on stream `c98eb155…`: nine steps, 207 `delta[]` rows, 0 errors, every `t15_column_*` within ±60 ps on both sides. Superseded by `20261224T160755Z` |
| `20261224T160755Z` | `probe` | the column-skew leg, one corner (`mos_tt`, 1.200 V, 27 C), local, klt 0.10.0, on the shipped stream `f9d84ab6…`: nine steps, 207 `delta[]` rows, 0 errors, every `t15_column_*` within ±60 ps on both sides, and the four cells' netlists the current extraction record's (`20261224T110047Z`). Cited under T-15 in `measurements/row-evidence.json` |

`20261120T202530Z` re-binds the extraction to the stream the repo ships after the #387
`Resd` resize. Unlike #248's label rename, the resize does move geometry inside the unit
cells, so each new `*.extract.report.json` differs from its `20261114T025329Z` predecessor
in `provenance.input.content_hash` **and** `extraction.netlist_sha256` (the extracted
`rppd` cards carry the new `l`); the device counts (42/84/138/276) and net counts
(6/10/17/29) are unchanged, as is `extraction.pdk.version` (`fetched:0.3.0`) and
`benches/extraction.json`. The #226 delta campaign ran on this record's successor's stream.
`20261114T025329Z` re-bound the extraction to the stream the repo shipped after
#248 and in doing so
measures the claim #248 made in passing — that renaming 24 `TM1lbl` strings inside
`aib_io_column_tx`/`aib_io_column_rx` cannot move an extraction of the **unit** cells. It
cannot: each new `*.extract.report.json` differs from its `20261113T130842Z` predecessor in
exactly one field, `provenance.input.content_hash`. All four `extraction.netlist_sha256` are
unchanged, so is `extraction.pdk.version` (`fetched:0.3.0`), so are the device counts
(42/84/138/276) and net counts (6/10/17/29), and `benches/extraction.json` is byte-identical.
The `20261113T130846Z` probe record still binds the pre-#248 hash and is deliberately left
alone: it is never cited as 7.analog evidence, and what it establishes — an ngspice
netlist-**load** failure — is independent of the stream.

Every record is append-only. `20261113T130846Z` keeps the request it ran with, which is **not**
today's committed request: #210 (merged after that branch was cut) paired the diode section
with the MOS corner in `sim/pvt_full.py` (#184), so regenerating
`benches/request_dc_static_<top>.json` moved `ss` to `dio_ss` and `ff` to `dio_ff`. The `tt`
bundle — `mos_tt` / `res_typ` / `dio_tt` — is byte-identical before and after that change, and
that probe narrowed the grid to the single corner `tt / 1.200 V / 27 C` (`record.json` →
`request_modifications`), so the schematic-leg reproduction above was taken on the same corner
bundle the table defines today. The delta record ran the committed requests unchanged: its
`request_dc_static_<top>.json` files are byte-identical to the ones in `benches/`.

`--extract-only` reports carry `status: "not_checked"` and exit 4 by contract: they graded
nothing, which is a result, not a failure. Extracted device counts cross-check against the LVS
run on the antenna-diode references for that stream — `aib_io_tx` 138, `aib_io_rx` 42, `aib_io_tx_clk` 276 (= 2 x 138),
`aib_io_rx_clk` 84 (= 2 x 42), and 24 x 138 + 24 x 42 = 4320, the figure
`layout/lvs/README.md` records for the whole column. On the #398 stream the counts
are 138 / 52 / 276 / 84, the "Drawn devices" column of that README's DR-0031 table.

The first pin-leg `delta` campaign ran on 2026-12-10 (`records/20261210T210852Z`). Both defects
had prevented the tool from loading a netlist, so 45 corners x
2 legs x 2 sides of guaranteed load failure would have said what the one-corner probe says, at
180 times the cost. `run_pex.sh delta` sent each side of each leg as 15 batch jobs of at most 3
corners (`--backend batch --wait-for-capacity 600 --max-units-per-job 3`), 60 jobs in all, and
both legs waited out `batch_no_capacity` refusals without losing a shard (`unfinished: []`,
`runner_compatibility: match`, runner klt 0.10.0). A shard's job reads `failed` with exit code 3
when one of its corners misses a limit — klt's own exit 3, a result, which is why 45 of the 60
read that way and the RX schematic side's 15 read `done`. There is no local loop and no
fallback. The wall clock was 15 min 8 s for the two legs, fleet queue included.

The first link-leg campaign (`run_pex.sh delta links`) ran on 2026-12-13
(`records/20261213T064802Z`). It used the same 15 batch jobs of at most 3 corners per side per leg, 60 jobs
in all, `--backend batch --wait-for-capacity 600 --max-units-per-job 3`, every job
`runner_compatibility: match` on runner klt 0.10.0, `unfinished: []`. The extracted channel-eye
corner is the expensive one: its jobs ran up to 344 s for three corners, against the request's
1160 s timeout; the schematic side's took at most 60 s. The wall clock was 15 min 32 s for the two
legs, fleet queue included.

## Reproduce

From the repo root, with the pinned grader (`signoff/KLT_VERSION`) and `PDK_ROOT` set
(`sim/README.md`):

```bash
python3 -I layout/pex/gen_pex_benches.py --check                        # benches are fresh
python3 -I layout/pex/test_pex_benches.py                               # invariants hold (offline, PDK-free)
python3 -I layout/pex/delta_tables.py layout/pex/records/20261213T160125Z --check  # README tables, DR-0040 pin legs
python3 -I layout/pex/delta_tables.py layout/pex/records/20261213T161444Z --check  # README tables, DR-0040 link legs
python3 -I layout/pex/delta_tables.py layout/pex/records/20261210T210852Z --check  # README tables, archived pin legs
python3 -I layout/pex/delta_tables.py layout/pex/records/20261213T064802Z --check  # README tables, archived link legs

source sim/harness/env.sh
K="uvx --from klayout-tools==$(cat signoff/KLT_VERSION) --with klayout==0.30.14"
$K python -I layout/pex/column_rail_probe.py --write-plan   # after any stream change: re-measure benches/column_plan.json
layout/pex/run_pex.sh extract                      # four extractions, local, ~4 s
layout/pex/run_pex.sh probe                        # the two defects' reproduction, one corner, local
layout/pex/run_pex.sh delta                        # the pin-leg campaign: PVT-FULL on the batch fleet, ~15 min
layout/pex/run_pex.sh probe links                  # both link legs, one corner, local, ~5 min
layout/pex/run_pex.sh delta links                  # the link-leg campaign: PVT-FULL on the batch fleet
layout/pex/run_pex.sh probe column                  # the T-15 column-skew leg, one corner, local
layout/pex/run_pex.sh delta column                  # the column-skew campaign: PVT-FULL on the batch fleet
python3 -I layout/pex/t24_reference_probe.py       # substrate-reference probe on the current GDS
uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" --with klayout==0.30.14 python -I layout/pex/column_rail_probe.py --feeds end --patterns all_rise  # December 21 standalone replay
uvx --from klayout-tools==$(cat signoff/KLT_VERSION) python -I layout/pex/column_rail_probe.py --process ss --supply-v 1.08 --temperature 125
python3 -I layout/pex/delta_tables.py layout/pex/records/<new UTC>   # tables for a new delta record
uvx --from klayout-tools==$(cat signoff/KLT_VERSION) python -I layout/pex/column_rail_probe.py --write-plan   # after the stream moves: measure the plan again, then gen_pex_benches.py
```

`run_pex.sh` refuses to overwrite a record directory and `--check`s the generator before it
runs anything. CI runs the six offline commands above (`scripts/ci/check_local.sh evidence`).
Set up the PDK to replay the extractions and simulations. A new delta record needs its own marker
pair in this README before the last command will write into it.
