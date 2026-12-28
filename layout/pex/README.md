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
reports have zero delta rows, so on their own `7.analog` graded `unmet / nothing_checked`;
since the link record below it grades `met`, and these reports are cited here rather than in
the manifest.
[Current extraction record](records/20261224T110047Z/record.json)

**The link legs on `f9d84ab6…` are `records/20261227T232055Z/`** ("The link campaign on the
shipped stream" below): T-01 passes at all 45 corners with both ends extracted, `t01_bit_errors`
0 everywhere, and every other row the two families measure passes with it. Until it landed, five
submissions of the same campaign had been refused by the fleet: on 2026-12-24 every shard was
refused (`batch_no_capacity`, then `lost_shard` on the provisioning budget); on 2026-12-25 at
20:58Z 27 of 30 `channel_eye` shards were submitted but never launched after 6 attempts each
against a budget held by in-flight and durable holds; and on 2026-12-27 (`origin/main`
`99ff099`) three runs between 16:27Z and 17:10Z lost shards the same way against a 640 vCPU
budget oversubscribed at most readings (up to 50 waiting launches holding 1.7 k vCPU of it).

**The pin legs on `f9d84ab6…` are `records/20261228T045443Z/`** ("The pin campaign on the shipped
stream" below): T-06, T-07, T-08, T-11 and T-28 pass on the extracted side in all three legs, and T-24 fails
as recorded, 217.5-224.1 fF on the data TX pad and 127.3-129.5 fF on the data RX pad against <= 100 fF
(#551). The column leg's 45-corner campaign is the one still open: it has run twice on this
stream with its shards paced and both runs were refused by the fleet ("The 45-corner campaign"
below).
None of the refused submissions wrote a record and nothing ran locally. The link and column
requests carry `batch.max_concurrent_jobs: 6` (`gen_pex_benches.py`, `LINK_MAX_CONCURRENT_JOBS`,
#680; the column request since #591's 2026-12-28 pass), so each
shard's capacity wait starts with its own launch and a leg holds at most six launch
reservations at a time; the 23:20Z link run went through on that. The refusals were tracked in
2AMLogic/2am#10327, #10309 and #10251. The older streams' 32 errors at `mos_ss/1.080V/-40C`
(`records/20261213T064802Z`, `records/20261213T161444Z`) are superseded for the shipped
stream and kept as history. The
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
| `records/20261227T232055Z` | channel eye, clock path: both ends extracted, T-01 passes at 45 of 45 corners | `f9d84ab6…` | current: the shipped stream's link campaign on the DR-0042 receiver (#591), 5085 delta rows, 0 fail, 0 error |
| `records/20261224T034255Z` | column skew, one corner, T-15 within 60 ps in all nine cases | `c98eb155…` | superseded by `20261224T160755Z`; measured before the L1 route (#182), which draws no rail and no strap |
| `records/20261224T160755Z` | column skew, one corner, T-15 within 60 ps in all nine cases | `f9d84ab6…` | current, graded under T-15: the shipped stream, its four cells extracted as `20261224T110047Z` has them |
| `records/20261228T045443Z` | data RX, data TX and clock TX pins: T-06 / T-07 / T-08 / T-11 / T-28 pass extracted in every leg, T-24 fails as recorded | `f9d84ab6…` | current: the shipped stream's pin campaign on the DR-0042 receiver (#591), 1620 delta rows, 270 fail (T-24 only), 0 error |

The column-skew records are cited in `measurements/row-evidence.json`: the
`bb8237d6…` one made the characterization report grade T-15 `fail`, and the
`c98eb155…` one grades it `pass` at that corner, as does the `f9d84ab6…` one. Both the link and the pin legs have
since run on the shipped stream `f9d84ab6…` (`records/20261227T232055Z` and
`records/20261228T045443Z`); the column leg's 45-corner campaign is the one still open. A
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
   the shipped stream's re-run with it is `records/20261228T045443Z/`, where T-24 still fails. The DC rows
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

#### The pin campaign on the shipped stream (`records/20261228T045443Z/`, stream `f9d84ab6…`)

<!-- delta-tables:layout/pex/records/20261228T045443Z -->
Source: `layout/pex/records/20261228T045443Z/` (`aib_io_tx.pex.report.json`, `aib_io_rx.pex.report.json`, `aib_io_tx_clk.pex.report.json`), klt 0.10.0, input `f9d84ab6…`. Derived from the record's `delta[]` by `python3 -I layout/pex/delta_tables.py layout/pex/records/20261228T045443Z`; CI fails when this block differs from what that prints.

### TX leg (`aib_io_tx`) summary

630 delta rows over 45 corners: 495 pass, 135 fail, 0 error on the extracted side; `schematic_failed` is 135.

| Row | Measurement | Limit | Pass | Fail | Error | Schematic min … max | Extracted min … max | Δ min … max | Binding corner (extracted) |
|---|---|---|---:|---:|---:|---|---|---|---|
| T-06 | `drv_nl.t06_voh_droop_v` | ≤ 0.1 V | 45 | 0 | 0 | 2.9067e-9 … 1.5485e-5 | 3.0123e-9 … 1.64e-5 | +3.299 … +5.907 | ff/1.320V/125C (1.64e-5 V) |
| T-06 | `drv_nl.t06_vol_v` | ≤ 0.1 V | 45 | 0 | 0 | 1.6083e-9 … 4.4438e-5 | 1.4899e-9 … 4.7403e-5 | -7.365 … +7.091 | ff/1.320V/125C (4.7403e-5 V) |
| T-06 | `drv_ld.t06_voh_droop_v` | ≤ 0.1 V | 45 | 0 | 0 | 0.042863 … 0.075102 | 0.045601 … 0.07784 | +3.647 … +6.388 | ss/1.080V/125C (0.07784 V) |
| T-06 | `drv_ld.t06_vol_v` | ≤ 0.1 V | 45 | 0 | 0 | 0.044377 … 0.072746 | 0.047909 … 0.076281 | +4.859 … +7.959 | ss/1.080V/125C (0.076281 V) |
| T-07 | `lk_0.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 9.5437e-12 … 8.4197e-7 | 7.4405e-12 … 8.4186e-7 | -22.037 … -0.01 | ff/1.320V/125C (8.4186e-7 A) |
| T-07 | `lk_5.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 2.7503e-12 … 3.2076e-7 | 1.5985e-12 … 3.2064e-7 | -41.88 … +3.484 | ff/1.320V/125C (3.2064e-7 A) |
| T-07 | `lk_10.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 4.2809e-12 … 3.333e-7 | 4.3352e-12 … 3.3331e-7 | -0.055 … +1.94 | ff/1.320V/125C (3.3331e-7 A) |
| T-08 | `drv_ld.t08_rout_up_ohm` | 40 – 80 ohm | 45 | 0 | 0 | 42.863 … 75.102 | 45.601 … 77.84 | +3.647 … +6.388 | ss/1.080V/125C (77.84 ohm) |
| T-08 | `drv_ld.t08_rout_dn_ohm` | 40 – 80 ohm | 45 | 0 | 0 | 44.377 … 72.746 | 47.909 … 76.281 | +4.859 … +7.959 | ss/1.080V/125C (76.281 ohm) |
| T-24 | `cap_0.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 102.3 … 110.5 | 217.49 … 221.53 | +100.472 … +112.599 | ss/1.080V/125C (**221.53** fF) |
| T-24 | `cap_5.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 107.78 … 117.31 | 217.53 … 221.2 | +88.557 … +101.827 | ss/1.080V/125C (**221.2** fF) |
| T-24 | `cap_10.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 120.72 … 135.4 | 220.43 … 224.1 | +65.508 … +82.593 | ss/1.080V/125C (**224.1** fF) |
| T-28 | `pu_on.t28_rpu_ohm` | 10000 – 20000 ohm | 45 | 0 | 0 | 11681 … 15301 | 11692 … 15312 | +0.073 … +0.094 | ff/1.320V/-40C (11692 ohm) |
| T-28 | `pd_on.t28_rpd_ohm` | 10000 – 20000 ohm | 45 | 0 | 0 | 11573 … 14933 | 11589 … 14949 | +0.105 … +0.136 | ff/1.320V/-40C (11589 ohm) |

### RX leg (`aib_io_rx`) summary

450 delta rows over 45 corners: 315 pass, 135 fail, 0 error on the extracted side; `schematic_failed` is 0.

| Row | Measurement | Limit | Pass | Fail | Error | Schematic min … max | Extracted min … max | Δ min … max | Binding corner (extracted) |
|---|---|---|---:|---:|---:|---|---|---|---|
| T-07 | `lk_0.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 4.872e-12 … 2.5532e-10 | 2.7117e-12 … 1.3879e-10 | -95.104 … -3.38 | ff/1.320V/125C (1.3879e-10 A) |
| T-07 | `lk_5.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 2.7136e-13 … 1.0625e-7 | 5.4079e-13 … 1.0637e-7 | +0.051 … +394.315 | ff/1.320V/125C (1.0637e-7 A) |
| T-07 | `lk_10.t07_t28_ipin_a` | ≤ 1e-6 A | 45 | 0 | 0 | 2.3727e-11 … 1.717e-7 | 2.3269e-11 … 1.7165e-7 | -2.005 … -0.011 | ff/1.320V/125C (1.7165e-7 A) |
| T-11 | `t11_hyst_mv` | ≤ 60 mV | 45 | 0 | 0 | 0 … 0.0033 | 0 … 0.003564 | -100 … +200 | ff/1.320V/-40C (0.003564 mV) |
| T-24 | `cap_0.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 59.436 … 64.571 | 127.31 … 127.87 | +98.02 … +114.265 | sf/1.080V/125C (**127.87** fF) |
| T-24 | `cap_5.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 65.888 … 72.596 | 127.48 … 129.54 | +76.502 … +94.462 | ff/1.320V/-40C (**129.54** fF) |
| T-24 | `cap_10.t24_cpin_ff` | ≤ 100 fF | 0 | 45 | 0 | 75.335 … 87.541 | 127.55 … 128.18 | +46.353 … +69.323 | ff/1.080V/-40C (**128.18** fF) |
| — | `rx_up.vth_up` | — | 45 | 0 | 0 | 0.49889 … 0.50913 | 0.49887 … 0.50911 | -0.005 … -0.002 | — |
| — | `rx_up.vddio_v` | — | 45 | 0 | 0 | 1.08 … 1.32 | 1.08 … 1.32 | +0 … +0 | — |
| — | `rx_dn.vth_dn` | — | 45 | 0 | 0 | 0.49889 … 0.50913 | 0.49887 … 0.50911 | -0.005 … -0.002 | — |

### Clock TX leg (`aib_io_tx_clk`) summary

540 delta rows over 45 corners: 540 pass, 0 fail, 0 error on the extracted side; `schematic_failed` is 0.

| Row | Measurement | Limit | Pass | Fail | Error | Schematic min … max | Extracted min … max | Δ min … max | Binding corner (extracted) |
|---|---|---|---:|---:|---:|---|---|---|---|
| T-06 | `drv_nl.t06_voh_droop_v` | ≤ 0.1 V | 45 | 0 | 0 | 2.9067e-9 … 1.5485e-5 | 3.0154e-9 … 1.6401e-5 | +3.31 … +5.912 | ff/1.320V/125C (1.6401e-5 V) |
| T-06 | `drv_nl.t06_vol_v` | ≤ 0.1 V | 45 | 0 | 0 | 1.6083e-9 … 4.4438e-5 | 1.4908e-9 … 4.7415e-5 | -7.309 … +7.127 | ff/1.320V/125C (4.7415e-5 V) |
| T-06 | `drv_ld.t06_voh_droop_v` | ≤ 0.1 V | 45 | 0 | 0 | 0.042863 … 0.075102 | 0.045603 … 0.077843 | +3.651 … +6.394 | ss/1.080V/125C (0.077843 V) |
| T-06 | `drv_ld.t06_vol_v` | ≤ 0.1 V | 45 | 0 | 0 | 0.044377 … 0.072746 | 0.047924 … 0.076298 | +4.882 … +7.994 | ss/1.080V/125C (0.076298 V) |
| T-06 | `drv_nl_b.t06_voh_droop_v` | ≤ 0.1 V | 45 | 0 | 0 | 2.9067e-9 … 1.5485e-5 | 3.0147e-9 … 1.6401e-5 | +3.276 … +5.912 | ff/1.320V/125C (1.6401e-5 V) |
| T-06 | `drv_nl_b.t06_vol_v` | ≤ 0.1 V | 45 | 0 | 0 | 1.6083e-9 … 4.4438e-5 | 1.4908e-9 … 4.7415e-5 | -7.309 … +7.127 | ff/1.320V/125C (4.7415e-5 V) |
| T-06 | `drv_ld_b.t06_voh_droop_v` | ≤ 0.1 V | 45 | 0 | 0 | 0.042863 … 0.075102 | 0.045603 … 0.077843 | +3.651 … +6.394 | ss/1.080V/125C (0.077843 V) |
| T-06 | `drv_ld_b.t06_vol_v` | ≤ 0.1 V | 45 | 0 | 0 | 0.044377 … 0.072746 | 0.047924 … 0.076298 | +4.882 … +7.994 | ss/1.080V/125C (0.076298 V) |
| T-08 | `drv_ld.t08_rout_up_ohm` | 40 – 80 ohm | 45 | 0 | 0 | 42.863 … 75.102 | 45.603 … 77.843 | +3.651 … +6.394 | ss/1.080V/125C (77.843 ohm) |
| T-08 | `drv_ld.t08_rout_dn_ohm` | 40 – 80 ohm | 45 | 0 | 0 | 44.377 … 72.746 | 47.924 … 76.298 | +4.882 … +7.994 | ss/1.080V/125C (76.298 ohm) |
| T-08 | `drv_ld_b.t08_rout_up_ohm` | 40 – 80 ohm | 45 | 0 | 0 | 42.863 … 75.102 | 45.603 … 77.843 | +3.651 … +6.394 | ss/1.080V/125C (77.843 ohm) |
| T-08 | `drv_ld_b.t08_rout_dn_ohm` | 40 – 80 ohm | 45 | 0 | 0 | 44.377 … 72.746 | 47.924 … 76.298 | +4.882 … +7.994 | ss/1.080V/125C (76.298 ohm) |

### Drive levels and output resistance (T-06, T-08; TX leg)

| Corner | VOH droop, unloaded (V) | VOL, unloaded (V) | VOH droop at 1 mA (V) | VOL at 1 mA (V) | Output resistance, pull-up (ohm) | Output resistance, pull-down (ohm) |
|---|---|---|---|---|---|---|
| `tt/1.080V/-40C` | 9.1208e-9 → 9.4545e-9 (+3.658) | 7.7845e-9 → 7.8429e-9 (+0.75) | 0.05934 → 0.062079 (+4.615) | 0.057568 → 0.061102 (+6.139) | 59.34 → 62.079 (+4.615) | 57.568 → 61.102 (+6.139) |
| `tt/1.080V/27C` | 8.243e-8 → 8.5994e-8 (+4.324) | 1.3947e-7 → 1.4735e-7 (+5.65) | 0.062023 → 0.064761 (+4.416) | 0.059586 → 0.062661 (+5.162) | 62.023 → 64.761 (+4.416) | 59.586 → 62.661 (+5.162) |
| `tt/1.080V/125C` | 4.4705e-6 → 4.6645e-6 (+4.34) | 8.6316e-6 → 9.096e-6 (+5.38) | 0.064512 → 0.067251 (+4.245) | 0.066633 → 0.070167 (+5.304) | 64.512 → 67.251 (+4.245) | 66.633 → 70.167 (+5.304) |
| `tt/1.200V/-40C` | 1.1243e-8 → 1.1672e-8 (+3.814) | 1.0378e-8 → 1.0448e-8 (+0.676) | 0.05363 → 0.056368 (+5.106) | 0.050266 → 0.053799 (+7.028) | 53.63 → 56.368 (+5.106) | 50.266 → 53.799 (+7.028) |
| `tt/1.200V/27C` | 8.5592e-8 → 8.9556e-8 (+4.631) | 1.4445e-7 → 1.5325e-7 (+6.095) | 0.056262 → 0.059 (+4.867) | 0.052699 → 0.056175 (+6.596) | 56.262 → 59 (+4.867) | 52.699 → 56.175 (+6.596) |
| `tt/1.200V/125C` | 4.4412e-6 → 4.6499e-6 (+4.7) | 8.5099e-6 → 9.0181e-6 (+5.972) | 0.059048 → 0.061786 (+4.638) | 0.059344 → 0.062877 (+5.954) | 59.048 → 61.786 (+4.638) | 59.344 → 62.877 (+5.954) |
| `tt/1.320V/-40C` | 1.4028e-8 → 1.4586e-8 (+3.982) | 1.4839e-8 → 1.4921e-8 (+0.553) | 0.049909 → 0.052648 (+5.486) | 0.045903 → 0.049436 (+7.695) | 49.909 → 52.648 (+5.486) | 45.903 → 49.436 (+7.695) |
| `tt/1.320V/27C` | 9.0933e-8 → 9.534e-8 (+4.846) | 1.5751e-7 → 1.6738e-7 (+6.266) | 0.052419 → 0.055157 (+5.224) | 0.048438 → 0.051992 (+7.337) | 52.419 → 55.157 (+5.224) | 48.438 → 51.992 (+7.337) |
| `tt/1.320V/125C` | 4.4681e-6 → 4.6913e-6 (+4.995) | 8.6243e-6 → 9.1802e-6 (+6.446) | 0.055255 → 0.057993 (+4.956) | 0.054604 → 0.058137 (+6.47) | 55.255 → 57.993 (+4.956) | 54.604 → 58.137 (+6.47) |
| `ss/1.080V/-40C` | 2.9067e-9 → 3.0123e-9 (+3.632) | 1.6083e-9 → 1.4899e-9 (-7.365) | 0.068397 → 0.071136 (+4.004) | 0.062908 → 0.066443 (+5.62) | 68.397 → 71.136 (+4.004) | 62.908 → 66.443 (+5.62) |
| `ss/1.080V/27C` | 8.7093e-9 → 9.0272e-9 (+3.65) | 1.0905e-8 → 1.1241e-8 (+3.08) | 0.071997 → 0.074736 (+3.804) | 0.065072 → 0.068607 (+5.432) | 71.997 → 74.736 (+3.804) | 65.072 → 68.607 (+5.432) |
| `ss/1.080V/125C` | 6.3844e-7 → 6.6249e-7 (+3.767) | 1.5286e-6 → 1.5975e-6 (+4.514) | 0.075102 → 0.07784 (+3.647) | 0.072746 → 0.076281 (+4.859) | 75.102 → 77.84 (+3.647) | 72.746 → 76.281 (+4.859) |
| `ss/1.200V/-40C` | 3.6276e-9 → 3.7637e-9 (+3.753) | 2.3055e-9 → 2.191e-9 (-4.967) | 0.060469 → 0.063207 (+4.529) | 0.053508 → 0.057041 (+6.603) | 60.469 → 63.207 (+4.529) | 53.508 → 57.041 (+6.603) |
| `ss/1.200V/27C` | 9.9168e-9 → 1.0299e-8 (+3.855) | 1.221e-8 → 1.2617e-8 (+3.334) | 0.063936 → 0.066674 (+4.283) | 0.056138 → 0.059672 (+6.294) | 63.936 → 66.674 (+4.283) | 56.138 → 59.672 (+6.294) |
| `ss/1.200V/125C` | 6.2747e-7 → 6.5338e-7 (+4.128) | 1.4936e-6 → 1.5712e-6 (+5.193) | 0.067492 → 0.07023 (+4.058) | 0.063337 → 0.06687 (+5.579) | 67.492 → 70.23 (+4.058) | 63.337 → 66.87 (+5.579) |
| `ss/1.320V/-40C` | 4.603e-9 → 4.7904e-9 (+4.072) | 3.5968e-9 → 3.4895e-9 (-2.983) | 0.055575 → 0.058313 (+4.927) | 0.048158 → 0.05169 (+7.335) | 55.575 → 58.313 (+4.927) | 48.158 → 51.69 (+7.335) |
| `ss/1.320V/27C` | 1.1627e-8 → 1.2103e-8 (+4.092) | 1.5301e-8 → 1.5823e-8 (+3.41) | 0.058826 → 0.061565 (+4.655) | 0.05087 → 0.054402 (+6.944) | 58.826 → 61.565 (+4.655) | 50.87 → 54.402 (+6.944) |
| `ss/1.320V/125C` | 6.2773e-7 → 6.5552e-7 (+4.427) | 1.5105e-6 → 1.5972e-6 (+5.739) | 0.062437 → 0.065175 (+4.386) | 0.057487 → 0.06102 (+6.145) | 62.437 → 65.175 (+4.386) | 57.487 → 61.02 (+6.145) |
| `ff/1.080V/-40C` | 3.1218e-8 → 3.2499e-8 (+4.104) | 6.4081e-8 → 6.7108e-8 (+4.724) | 0.049829 → 0.052568 (+5.496) | 0.053185 → 0.056719 (+6.644) | 49.829 → 52.568 (+5.496) | 53.185 → 56.719 (+6.644) |
| `ff/1.080V/27C` | 4.1309e-7 → 4.3459e-7 (+5.205) | 1.2499e-6 → 1.3289e-6 (+6.319) | 0.051647 → 0.054386 (+5.302) | 0.055673 → 0.059206 (+6.347) | 51.647 → 54.386 (+5.302) | 55.673 → 59.206 (+6.347) |
| `ff/1.080V/125C` | 1.5304e-5 → 1.61e-5 (+5.207) | 4.3596e-5 → 4.6105e-5 (+5.754) | 0.053395 → 0.056134 (+5.13) | 0.062721 → 0.066257 (+5.637) | 53.395 → 56.134 (+5.13) | 62.721 → 66.257 (+5.637) |
| `ff/1.200V/-40C` | 3.6825e-8 → 3.8402e-8 (+4.281) | 7.5173e-8 → 7.8543e-8 (+4.482) | 0.045665 → 0.048403 (+5.996) | 0.047762 → 0.051294 (+7.396) | 45.665 → 48.403 (+5.996) | 47.762 → 51.294 (+7.396) |
| `ff/1.200V/27C` | 4.2298e-7 → 4.4654e-7 (+5.57) | 1.2875e-6 → 1.3751e-6 (+6.804) | 0.047472 → 0.05021 (+5.768) | 0.050467 → 0.053999 (+7) | 47.472 → 50.21 (+5.768) | 50.467 → 53.999 (+7) |
| `ff/1.200V/125C` | 1.5316e-5 → 1.6172e-5 (+5.591) | 4.3538e-5 → 4.6265e-5 (+6.264) | 0.04943 → 0.052168 (+5.541) | 0.057062 → 0.060596 (+6.195) | 49.43 → 52.168 (+5.541) | 57.062 → 60.596 (+6.195) |
| `ff/1.320V/-40C` | 4.4123e-8 → 4.6055e-8 (+4.378) | 9.3814e-8 → 9.753e-8 (+3.962) | 0.042863 → 0.045601 (+6.388) | 0.044377 → 0.047909 (+7.959) | 42.863 → 45.601 (+6.388) | 44.377 → 47.909 (+7.959) |
| `ff/1.320V/27C` | 4.4035e-7 → 4.6606e-7 (+5.84) | 1.3696e-6 → 1.4668e-6 (+7.091) | 0.044603 → 0.047341 (+6.139) | 0.047112 → 0.050644 (+7.497) | 44.603 → 47.341 (+6.139) | 47.112 → 50.644 (+7.497) |
| `ff/1.320V/125C` | 1.5485e-5 → 1.64e-5 (+5.907) | 4.4438e-5 → 4.7403e-5 (+6.671) | 0.046608 → 0.049347 (+5.876) | 0.053245 → 0.05678 (+6.639) | 46.608 → 49.347 (+5.876) | 53.245 → 56.78 (+6.639) |
| `sf/1.080V/-40C` | 1.191e-8 → 1.2302e-8 (+3.299) | 1.6578e-8 → 1.7314e-8 (+4.441) | 0.055067 → 0.057805 (+4.973) | 0.05947 → 0.063005 (+5.944) | 55.067 → 57.805 (+4.973) | 59.47 → 63.005 (+5.944) |
| `sf/1.080V/27C` | 3.4742e-8 → 3.607e-8 (+3.822) | 4.4176e-7 → 4.6764e-7 (+5.859) | 0.057312 → 0.060051 (+4.778) | 0.06153 → 0.065065 (+5.744) | 57.312 → 60.051 (+4.778) | 61.53 → 65.065 (+5.744) |
| `sf/1.080V/125C` | 1.5262e-6 → 1.5972e-6 (+4.656) | 2.0628e-5 → 2.172e-5 (+5.294) | 0.059438 → 0.062177 (+4.607) | 0.068866 → 0.072401 (+5.134) | 59.438 → 62.177 (+4.607) | 68.866 → 72.401 (+5.134) |
| `sf/1.200V/-40C` | 1.4932e-8 → 1.5435e-8 (+3.37) | 1.8082e-8 → 1.8949e-8 (+4.794) | 0.050194 → 0.052932 (+5.455) | 0.051198 → 0.054732 (+6.901) | 50.194 → 52.932 (+5.455) | 51.198 → 54.732 (+6.901) |
| `sf/1.200V/27C` | 4.0024e-8 → 4.1604e-8 (+3.948) | 4.3944e-7 → 4.6832e-7 (+6.572) | 0.05241 → 0.055148 (+5.225) | 0.053706 → 0.057239 (+6.579) | 52.41 → 55.148 (+5.225) | 53.706 → 57.239 (+6.579) |
| `sf/1.200V/125C` | 1.532e-6 → 1.6087e-6 (+5.003) | 2.0089e-5 → 2.128e-5 (+5.927) | 0.054783 → 0.057521 (+4.998) | 0.060608 → 0.064142 (+5.831) | 54.783 → 57.521 (+4.998) | 60.608 → 64.142 (+5.831) |
| `sf/1.320V/-40C` | 1.8762e-8 → 1.9419e-8 (+3.503) | 2.1277e-8 → 2.2304e-8 (+4.827) | 0.046961 → 0.049699 (+5.83) | 0.046369 → 0.049901 (+7.618) | 46.961 → 49.699 (+5.83) | 46.369 → 49.901 (+7.618) |
| `sf/1.320V/27C` | 4.6905e-8 → 4.8788e-8 (+4.015) | 4.553e-7 → 4.8759e-7 (+7.091) | 0.049086 → 0.051824 (+5.578) | 0.048973 → 0.052516 (+7.234) | 49.086 → 51.824 (+5.578) | 48.973 → 52.516 (+7.234) |
| `sf/1.320V/125C` | 1.5566e-6 → 1.6388e-6 (+5.28) | 2.0156e-5 → 2.1454e-5 (+6.44) | 0.051507 → 0.054245 (+5.316) | 0.055351 → 0.058885 (+6.384) | 51.507 → 54.245 (+5.316) | 55.351 → 58.885 (+6.384) |
| `fs/1.080V/-40C` | 1.0184e-8 → 1.061e-8 (+4.191) | 8.5936e-9 → 8.4204e-9 (-2.016) | 0.062991 → 0.06573 (+4.348) | 0.055846 → 0.059379 (+6.328) | 62.991 → 65.73 (+4.348) | 55.846 → 59.379 (+6.328) |
| `fs/1.080V/27C` | 1.9977e-7 → 2.0821e-7 (+4.225) | 4.6204e-8 → 4.7956e-8 (+3.792) | 0.066104 → 0.068843 (+4.143) | 0.058121 → 0.061655 (+6.08) | 66.104 → 68.843 (+4.143) | 58.121 → 61.655 (+6.08) |
| `fs/1.080V/125C` | 9.6659e-6 → 1.0061e-5 (+4.088) | 3.3507e-6 → 3.5281e-6 (+5.295) | 0.0689 → 0.071639 (+3.975) | 0.065166 → 0.068699 (+5.423) | 68.9 → 71.639 (+3.975) | 65.166 → 68.699 (+5.423) |
| `fs/1.200V/-40C` | 1.1852e-8 → 1.2363e-8 (+4.319) | 1.3398e-8 → 1.3166e-8 (-1.727) | 0.056283 → 0.059021 (+4.865) | 0.04957 → 0.053103 (+7.127) | 56.283 → 59.021 (+4.865) | 49.57 → 53.103 (+7.127) |
| `fs/1.200V/27C` | 1.9952e-7 → 2.0877e-7 (+4.638) | 5.5676e-8 → 5.7569e-8 (+3.399) | 0.059311 → 0.062049 (+4.617) | 0.05215 → 0.055683 (+6.774) | 59.311 → 62.049 (+4.617) | 52.15 → 55.683 (+6.774) |
| `fs/1.200V/125C` | 9.5187e-6 → 9.9435e-6 (+4.462) | 3.3621e-6 → 3.5575e-6 (+5.812) | 0.062468 → 0.065207 (+4.384) | 0.05876 → 0.062293 (+6.012) | 62.468 → 65.207 (+4.384) | 58.76 → 62.293 (+6.012) |
| `fs/1.320V/-40C` | 1.4215e-8 → 1.4853e-8 (+4.491) | 2.1308e-8 → 2.0988e-8 (-1.502) | 0.05202 → 0.054758 (+5.264) | 0.045734 → 0.049266 (+7.723) | 52.02 → 54.758 (+5.264) | 45.734 → 49.266 (+7.723) |
| `fs/1.320V/27C` | 2.0381e-7 → 2.139e-7 (+4.951) | 7.2395e-8 → 7.4431e-8 (+2.811) | 0.054884 → 0.057623 (+4.989) | 0.048376 → 0.051931 (+7.348) | 54.884 → 57.623 (+4.989) | 48.376 → 51.931 (+7.348) |
| `fs/1.320V/125C` | 9.5124e-6 → 9.9662e-6 (+4.77) | 3.4667e-6 → 3.6816e-6 (+6.197) | 0.058094 → 0.060832 (+4.714) | 0.054514 → 0.058046 (+6.48) | 58.094 → 60.832 (+4.714) | 54.514 → 58.046 (+6.48) |

### Pin leakage, both legs (T-07), and the weak pulls (T-28; TX leg)

| Corner | TX pad at 0 (A) | TX pad at VDDIO/2 (A) | TX pad at VDDIO (A) | RX pad at 0 (A) | RX pad at VDDIO/2 (A) | RX pad at VDDIO (A) | Weak pull-up (ohm) | Weak pull-down (ohm) |
|---|---|---|---|---|---|---|---|---|
| `tt/1.080V/-40C` | 7.0658e-11 → 6.8555e-11 (-2.977) | 1.9447e-11 → 1.8371e-11 (-5.536) | 3.4829e-11 → 3.4875e-11 (+0.132) | 1.0607e-11 → 8.4464e-12 (-20.368) | 6.7374e-12 → 7.7943e-12 (+15.688) | 9.8667e-11 → 9.6926e-11 (-1.764) | 13303 → 13315 (+0.083) | 13035 → 13051 (+0.121) |
| `tt/1.080V/27C` | 2.304e-9 → 2.3016e-9 (-0.105) | 6.8424e-10 → 6.8275e-10 (-0.218) | 1.1711e-9 → 1.1712e-9 (+0.013) | 1.5174e-11 → 1.2702e-11 (-16.289) | 3.6649e-10 → 3.6785e-10 (+0.371) | 7.4544e-10 → 7.4267e-10 (-0.372) | 13496 → 13507 (+0.082) | 13194 → 13210 (+0.119) |
| `tt/1.080V/125C` | 1.338e-7 → 1.3368e-7 (-0.087) | 4.4423e-8 → 4.4308e-8 (-0.259) | 7.0669e-8 → 7.067e-8 (+0) | 1.3606e-10 → 2.0007e-11 (-85.295) | 2.3084e-8 → 2.3199e-8 (+0.498) | 3.6904e-8 → 3.6899e-8 (-0.012) | 13798 → 13809 (+0.08) | 13607 → 13623 (+0.115) |
| `tt/1.200V/-40C` | 8.4781e-11 → 8.2444e-11 (-2.756) | 2.0994e-11 → 1.9705e-11 (-6.141) | 4.4838e-11 → 4.4972e-11 (+0.3) | 1.4976e-11 → 1.2576e-11 (-16.028) | 7.8615e-12 → 9.0246e-12 (+14.794) | 1.6375e-10 → 1.607e-10 (-1.864) | 13150 → 13161 (+0.084) | 12879 → 12895 (+0.122) |
| `tt/1.200V/27C` | 2.5854e-9 → 2.5828e-9 (-0.102) | 7.1256e-10 → 7.1101e-10 (-0.217) | 1.2806e-9 → 1.2809e-9 (+0.019) | 2.1712e-11 → 1.9e-11 (-12.489) | 3.9499e-10 → 3.9645e-10 (+0.37) | 9.006e-10 → 8.9571e-10 (-0.543) | 13341 → 13352 (+0.083) | 13048 → 13063 (+0.12) |
| `tt/1.200V/125C` | 1.4605e-7 → 1.4593e-7 (-0.08) | 4.5616e-8 → 4.5501e-8 (-0.253) | 7.5981e-8 → 7.5981e-8 (+0) | 1.4624e-10 → 2.995e-11 (-79.52) | 2.4673e-8 → 2.4788e-8 (+0.466) | 3.986e-8 → 3.9852e-8 (-0.021) | 13652 → 13663 (+0.081) | 13452 → 13468 (+0.117) |
| `tt/1.320V/-40C` | 1.0656e-10 → 1.0399e-10 (-2.412) | 2.2662e-11 → 2.1422e-11 (-5.473) | 5.9247e-11 → 5.9402e-11 (+0.262) | 2.069e-11 → 1.8049e-11 (-12.762) | 9.2026e-12 → 1.0466e-11 (+13.727) | 2.6568e-10 → 2.6054e-10 (-1.932) | 13048 → 13059 (+0.084) | 12784 → 12800 (+0.123) |
| `tt/1.320V/27C` | 2.9209e-9 → 2.9181e-9 (-0.099) | 7.4572e-10 → 7.4402e-10 (-0.228) | 1.3963e-9 → 1.3964e-9 (+0.01) | 3.0367e-11 → 2.7416e-11 (-9.72) | 4.2357e-10 → 4.2512e-10 (+0.367) | 1.1163e-9 → 1.108e-9 (-0.742) | 13236 → 13247 (+0.083) | 12955 → 12971 (+0.121) |
| `tt/1.320V/125C` | 1.5948e-7 → 1.5936e-7 (-0.073) | 4.7008e-8 → 4.6893e-8 (-0.245) | 8.1182e-8 → 8.1183e-8 (+0.001) | 1.5988e-10 → 4.3345e-11 (-72.889) | 2.6238e-8 → 2.6353e-8 (+0.439) | 4.2863e-8 → 4.2849e-8 (-0.033) | 13550 → 13561 (+0.081) | 13349 → 13365 (+0.118) |
| `ss/1.080V/-40C` | 9.5437e-12 → 7.4405e-12 (-22.037) | 2.7503e-12 → 1.5985e-12 (-41.88) | 4.2809e-12 → 4.3352e-12 (+1.269) | 4.872e-12 → 2.7117e-12 (-44.343) | 5.3651e-13 → 5.4079e-13 (+0.797) | 2.3727e-11 → 2.3269e-11 (-1.931) | 14718 → 14729 (+0.075) | 14323 → 14339 (+0.11) |
| `ss/1.080V/27C` | 1.4821e-10 → 1.458e-10 (-1.629) | 4.7441e-11 → 4.6051e-11 (-2.929) | 6.4955e-11 → 6.4922e-11 (-0.051) | 6.4069e-12 → 3.9354e-12 (-38.577) | 1.8157e-11 → 1.9544e-11 (+7.639) | 6.9622e-11 → 6.8886e-11 (-1.056) | 14946 → 14957 (+0.074) | 14496 → 14512 (+0.109) |
| `ss/1.080V/125C` | 2.1951e-8 → 2.1835e-8 (-0.528) | 8.2163e-9 → 8.1012e-9 (-1.401) | 8.6992e-9 → 8.6995e-9 (+0.003) | 1.2203e-10 → 5.9747e-12 (-95.104) | 2.8145e-9 → 2.9295e-9 (+4.087) | 4.7013e-9 → 4.7002e-9 (-0.024) | 15301 → 15312 (+0.073) | 14933 → 14949 (+0.105) |
| `ss/1.200V/-40C` | 1.2545e-11 → 1.0208e-11 (-18.628) | 3.0746e-12 → 1.789e-12 (-41.812) | 6.6341e-12 → 6.7628e-12 (+1.94) | 6.4642e-12 → 4.0638e-12 (-37.134) | 4.4968e-13 → 7.4452e-13 (+65.565) | 4.2026e-11 → 4.1195e-11 (-1.979) | 14508 → 14519 (+0.076) | 14127 → 14142 (+0.111) |
| `ss/1.200V/27C` | 1.7233e-10 → 1.6968e-10 (-1.537) | 5.0123e-11 → 4.871e-11 (-2.818) | 7.4291e-11 → 7.4271e-11 (-0.027) | 8.66e-12 → 5.9484e-12 (-31.312) | 1.9766e-11 → 2.1267e-11 (+7.594) | 1.021e-10 → 1.0077e-10 (-1.307) | 14733 → 14744 (+0.075) | 14310 → 14326 (+0.11) |
| `ss/1.200V/125C` | 2.4135e-8 → 2.4018e-8 (-0.481) | 8.6571e-9 → 8.5419e-9 (-1.33) | 9.3621e-9 → 9.3623e-9 (+0.002) | 1.2537e-10 → 9.0736e-12 (-92.762) | 3.0155e-9 → 3.1307e-9 (+3.819) | 5.1061e-9 → 5.1039e-9 (-0.042) | 15100 → 15111 (+0.073) | 14740 → 14755 (+0.106) |
| `ss/1.320V/-40C` | 1.9549e-11 → 1.6979e-11 (-13.149) | 3.4055e-12 → 2.0783e-12 (-38.971) | 1.056e-11 → 1.0599e-11 (+0.368) | 8.5121e-12 → 5.8717e-12 (-31.019) | 3.0693e-13 → 1.0021e-12 (+226.482) | 7.1792e-11 → 7.0353e-11 (-2.005) | 14375 → 14386 (+0.077) | 14012 → 14027 (+0.112) |
| `ss/1.320V/27C` | 2.1348e-10 → 2.106e-10 (-1.35) | 5.311e-11 → 5.1505e-11 (-3.022) | 8.6086e-11 → 8.6132e-11 (+0.053) | 1.1616e-11 → 8.6644e-12 (-25.41) | 2.1459e-11 → 2.3072e-11 (+7.515) | 1.5327e-10 → 1.5095e-10 (-1.513) | 14595 → 14606 (+0.076) | 14198 → 14213 (+0.111) |
| `ss/1.320V/125C` | 2.6569e-8 → 2.6453e-8 (-0.438) | 9.1244e-9 → 9.009e-9 (-1.265) | 1.0015e-8 → 1.0015e-8 (+0.003) | 1.2983e-10 → 1.3298e-11 (-89.757) | 3.2138e-9 → 3.3291e-9 (+3.586) | 5.5364e-9 → 5.5325e-9 (-0.07) | 14964 → 14975 (+0.074) | 14615 → 14631 (+0.107) |
| `ff/1.080V/-40C` | 9.5936e-10 → 9.5726e-10 (-0.219) | 3.8778e-10 → 3.8673e-10 (-0.271) | 2.7128e-10 → 2.7163e-10 (+0.13) | 2.7486e-11 → 2.5326e-11 (-7.86) | 6.9833e-11 → 7.0829e-11 (+1.426) | 4.1857e-10 → 4.125e-10 (-1.451) | 11872 → 11883 (+0.093) | 11764 → 11780 (+0.134) |
| `ff/1.080V/27C` | 2.2523e-8 → 2.252e-8 (-0.011) | 9.3871e-9 → 9.3857e-9 (-0.015) | 7.5492e-9 → 7.5494e-9 (+0.004) | 4.2462e-11 → 3.999e-11 (-5.821) | 2.3365e-9 → 2.3378e-9 (+0.054) | 4.3217e-9 → 4.312e-9 (-0.225) | 12027 → 12038 (+0.092) | 11925 → 11941 (+0.132) |
| `ff/1.080V/125C` | 7.1271e-7 → 7.1259e-7 (-0.016) | 3.0172e-7 → 3.0161e-7 (-0.038) | 2.906e-7 → 2.906e-7 (+0) | 1.8203e-10 → 6.5981e-11 (-63.753) | 9.3673e-8 → 9.3788e-8 (+0.123) | 1.4829e-7 → 1.4827e-7 (-0.011) | 12221 → 12232 (+0.089) | 12382 → 12398 (+0.128) |
| `ff/1.200V/-40C` | 1.0999e-9 → 1.0976e-9 (-0.212) | 4.1251e-10 → 4.1115e-10 (-0.329) | 3.1933e-10 → 3.1974e-10 (+0.129) | 3.9809e-11 → 3.7408e-11 (-6.03) | 7.7467e-11 → 7.8537e-11 (+1.382) | 6.4054e-10 → 6.3013e-10 (-1.626) | 11758 → 11769 (+0.094) | 11647 → 11663 (+0.135) |
| `ff/1.200V/27C` | 2.5043e-8 → 2.504e-8 (-0.011) | 9.816e-9 → 9.8144e-9 (-0.016) | 8.208e-9 → 8.2082e-9 (+0.004) | 6.18e-11 → 5.9089e-11 (-4.388) | 2.5135e-9 → 2.5148e-9 (+0.053) | 4.9874e-9 → 4.9706e-9 (-0.337) | 11913 → 11924 (+0.093) | 11812 → 11828 (+0.133) |
| `ff/1.200V/125C` | 7.7464e-7 → 7.7452e-7 (-0.015) | 3.1076e-7 → 3.1064e-7 (-0.037) | 3.1219e-7 → 3.1219e-7 (+0) | 2.1351e-10 → 9.7216e-11 (-54.467) | 1.0001e-7 → 1.0013e-7 (+0.115) | 1.5994e-7 → 1.5991e-7 (-0.018) | 12120 → 12131 (+0.09) | 12253 → 12269 (+0.13) |
| `ff/1.320V/-40C` | 1.2683e-9 → 1.2657e-9 (-0.203) | 4.3931e-10 → 4.3789e-10 (-0.322) | 3.803e-10 → 3.8063e-10 (+0.087) | 5.5959e-11 → 5.3319e-11 (-4.718) | 8.5831e-11 → 8.696e-11 (+1.316) | 9.7546e-10 → 9.5834e-10 (-1.755) | 11681 → 11692 (+0.094) | 11573 → 11589 (+0.136) |
| `ff/1.320V/27C` | 2.7872e-8 → 2.7869e-8 (-0.01) | 1.0287e-8 → 1.0286e-8 (-0.017) | 8.8802e-9 → 8.8805e-9 (+0.004) | 8.7327e-11 → 8.4376e-11 (-3.38) | 2.6898e-9 → 2.6911e-9 (+0.051) | 5.8409e-9 → 5.813e-9 (-0.478) | 11834 → 11845 (+0.093) | 11739 → 11755 (+0.134) |
| `ff/1.320V/125C` | 8.4197e-7 → 8.4186e-7 (-0.014) | 3.2076e-7 → 3.2064e-7 (-0.036) | 3.333e-7 → 3.3331e-7 (+0) | 2.5532e-10 → 1.3879e-10 (-45.641) | 1.0625e-7 → 1.0637e-7 (+0.108) | 1.717e-7 → 1.7165e-7 (-0.028) | 12048 → 12059 (+0.091) | 12165 → 12181 (+0.13) |
| `sf/1.080V/-40C` | 2.545e-10 → 2.524e-10 (-0.826) | 1.2749e-10 → 1.264e-10 (-0.851) | 1.0582e-11 → 1.0607e-11 (+0.24) | 1.6307e-11 → 1.4147e-11 (-13.248) | 2.7136e-13 → 1.3414e-12 (+394.315) | 4.8282e-11 → 4.7372e-11 (-1.884) | 13186 → 13197 (+0.084) | 13076 → 13092 (+0.12) |
| `sf/1.080V/27C` | 7.3887e-9 → 7.3863e-9 (-0.033) | 4.3468e-9 → 4.3455e-9 (-0.031) | 2.8672e-10 → 2.8659e-10 (-0.045) | 2.3973e-11 → 2.1502e-11 (-10.31) | 8.7522e-11 → 8.8899e-11 (+1.574) | 2.2205e-10 → 2.2058e-10 (-0.659) | 13365 → 13376 (+0.082) | 13237 → 13253 (+0.119) |
| `sf/1.080V/125C` | 3.1158e-7 → 3.1147e-7 (-0.037) | 1.9463e-7 → 1.9451e-7 (-0.059) | 2.5647e-8 → 2.5647e-8 (+0.002) | 1.5003e-10 → 3.3979e-11 (-77.352) | 8.4075e-9 → 8.5226e-9 (+1.368) | 1.361e-8 → 1.3608e-8 (-0.018) | 13608 → 13619 (+0.081) | 13706 → 13722 (+0.115) |
| `sf/1.200V/-40C` | 2.9652e-10 → 2.9418e-10 (-0.788) | 1.3723e-10 → 1.3606e-10 (-0.859) | 1.5219e-11 → 1.5321e-11 (+0.668) | 2.3377e-11 → 2.0977e-11 (-10.268) | 4.4424e-13 → 1.6271e-12 (+266.274) | 8.3504e-11 → 8.1879e-11 (-1.947) | 13054 → 13065 (+0.084) | 12900 → 12916 (+0.122) |
| `sf/1.200V/27C` | 8.2471e-9 → 8.2442e-9 (-0.035) | 4.5896e-9 → 4.588e-9 (-0.035) | 3.1771e-10 → 3.1758e-10 (-0.038) | 3.4667e-11 → 3.1956e-11 (-7.822) | 9.4374e-11 → 9.5861e-11 (+1.575) | 2.9183e-10 → 2.8921e-10 (-0.898) | 13232 → 13243 (+0.083) | 13071 → 13087 (+0.12) |
| `sf/1.200V/125C` | 3.3934e-7 → 3.3922e-7 (-0.034) | 2.0308e-7 → 2.0297e-7 (-0.057) | 2.7585e-8 → 2.7585e-8 (+0.001) | 1.6671e-10 → 5.0419e-11 (-69.757) | 8.9913e-9 → 9.1065e-9 (+1.28) | 1.4734e-8 → 1.473e-8 (-0.03) | 13487 → 13498 (+0.081) | 13527 → 13543 (+0.117) |
| `sf/1.320V/-40C` | 3.5147e-10 → 3.489e-10 (-0.731) | 1.4769e-10 → 1.4646e-10 (-0.831) | 2.247e-11 → 2.2704e-11 (+1.042) | 3.2624e-11 → 2.9983e-11 (-8.093) | 6.7937e-13 → 1.9711e-12 (+190.137) | 1.3979e-10 → 1.3701e-10 (-1.987) | 12966 → 12977 (+0.085) | 12795 → 12811 (+0.123) |
| `sf/1.320V/27C` | 9.2287e-9 → 9.2258e-9 (-0.031) | 4.8462e-9 → 4.8443e-9 (-0.04) | 3.5273e-10 → 3.5276e-10 (+0.008) | 4.8785e-11 → 4.5833e-11 (-6.05) | 1.0128e-10 → 1.0287e-10 (+1.572) | 3.9632e-10 → 3.9182e-10 (-1.134) | 13141 → 13152 (+0.084) | 12968 → 12984 (+0.121) |
| `sf/1.320V/125C` | 3.6962e-7 → 3.695e-7 (-0.032) | 2.119e-7 → 2.1179e-7 (-0.055) | 2.9488e-8 → 2.9488e-8 (+0.002) | 1.8891e-10 → 7.238e-11 (-61.686) | 9.5668e-9 → 9.6821e-9 (+1.205) | 1.5898e-8 → 1.589e-8 (-0.048) | 13402 → 13412 (+0.082) | 13410 → 13426 (+0.118) |
| `fs/1.080V/-40C` | 2.1615e-11 → 1.9512e-11 (-9.73) | 3.3549e-11 → 3.4623e-11 (+3.203) | 9.5574e-11 → 9.5521e-11 (-0.055) | 7.478e-12 → 5.3176e-12 (-28.89) | 2.2845e-11 → 2.3879e-11 (+4.526) | 1.9978e-10 → 1.9651e-10 (-1.636) | 13404 → 13415 (+0.083) | 12998 → 13014 (+0.121) |
| `fs/1.080V/27C` | 5.9698e-10 → 5.9457e-10 (-0.404) | 1.4589e-9 → 1.4603e-9 (+0.092) | 3.0034e-9 → 3.0035e-9 (+0) | 1.0619e-11 → 8.1471e-12 (-23.276) | 9.3666e-10 → 9.3799e-10 (+0.142) | 1.8006e-9 → 1.7954e-9 (-0.288) | 13609 → 13619 (+0.079) | 13162 → 13178 (+0.119) |
| `fs/1.080V/125C` | 5.2549e-8 → 5.2433e-8 (-0.221) | 5.7653e-8 → 5.7768e-8 (+0.2) | 1.4421e-7 → 1.4421e-7 (+0) | 1.2937e-10 → 1.3313e-11 (-89.709) | 4.6833e-8 → 4.6948e-8 (+0.245) | 7.4446e-8 → 7.4437e-8 (-0.011) | 13954 → 13965 (+0.08) | 13542 → 13557 (+0.115) |
| `fs/1.200V/-40C` | 2.727e-11 → 2.4933e-11 (-8.569) | 3.667e-11 → 3.7817e-11 (+3.128) | 1.1697e-10 → 1.17e-10 (+0.026) | 1.035e-11 → 7.95e-12 (-23.191) | 2.5936e-11 → 2.7063e-11 (+4.348) | 3.1908e-10 → 3.1343e-10 (-1.771) | 13224 → 13235 (+0.084) | 12864 → 12880 (+0.122) |
| `fs/1.200V/27C` | 6.7724e-10 → 6.7459e-10 (-0.391) | 1.5724e-9 → 1.574e-9 (+0.099) | 3.2736e-9 → 3.2736e-9 (+0.001) | 1.4968e-11 → 1.2257e-11 (-18.116) | 1.0087e-9 → 1.0101e-9 (+0.14) | 2.1179e-9 → 2.1088e-9 (-0.427) | 13426 → 13437 (+0.082) | 13035 → 13051 (+0.12) |
| `fs/1.200V/125C` | 5.7546e-8 → 5.743e-8 (-0.202) | 6.2062e-8 → 6.2177e-8 (+0.186) | 1.5499e-7 → 1.5499e-7 (+0) | 1.3637e-10 → 2.0078e-11 (-85.277) | 5.0027e-8 → 5.0142e-8 (+0.23) | 8.0344e-8 → 8.0329e-8 (-0.019) | 13781 → 13792 (+0.081) | 13407 → 13423 (+0.117) |
| `fs/1.320V/-40C` | 3.823e-11 → 3.566e-11 (-6.724) | 3.996e-11 → 4.1353e-11 (+3.484) | 1.4589e-10 → 1.4593e-10 (+0.032) | 1.4107e-11 → 1.1466e-11 (-18.718) | 2.9484e-11 → 3.0697e-11 (+4.111) | 5.0227e-10 → 4.929e-10 (-1.865) | 13107 → 13118 (+0.084) | 12780 → 12796 (+0.123) |
| `fs/1.320V/27C` | 7.8449e-10 → 7.8161e-10 (-0.367) | 1.6838e-9 → 1.6852e-9 (+0.088) | 3.5531e-9 → 3.553e-9 (-0.001) | 2.0746e-11 → 1.7795e-11 (-14.227) | 1.0807e-9 → 1.0822e-9 (+0.137) | 2.5403e-9 → 2.5252e-9 (-0.595) | 13305 → 13316 (+0.083) | 12953 → 12969 (+0.121) |
| `fs/1.320V/125C` | 6.3067e-8 → 6.2951e-8 (-0.185) | 6.6318e-8 → 6.6434e-8 (+0.174) | 1.6554e-7 → 1.6554e-7 (+0) | 1.4581e-10 → 2.9282e-11 (-79.919) | 5.3175e-8 → 5.329e-8 (+0.216) | 8.6308e-8 → 8.6282e-8 (-0.03) | 13661 → 13672 (+0.081) | 13317 → 13332 (+0.117) |

### Pad plus ESD capacitance, both legs (T-24)

| Corner | TX pad at 0 (fF) | TX pad at VDDIO/2 (fF) | TX pad at VDDIO (fF) | RX pad at 0 (fF) | RX pad at VDDIO/2 (fF) | RX pad at VDDIO (fF) |
|---|---|---|---|---|---|---|
| `tt/1.080V/-40C` | **105.72** → **219.43** (+107.558) | **111.13** → **219.74** (+97.738) | **122.08** → **221.96** (+81.817) | 61.165 → **127.41** (+108.307) | 67.103 → **128.92** (+92.121) | 75.837 → **128.04** (+68.838) |
| `tt/1.080V/27C` | **107.8** → **219.78** (+103.868) | **113.82** → **219.94** (+93.237) | **126.9** → **222.3** (+75.178) | 63.009 → **127.47** (+102.301) | 69.291 → **128.39** (+85.289) | 80.368 → **128.01** (+59.282) |
| `tt/1.080V/125C` | **109.83** → **220.7** (+100.955) | **116.73** → **220.48** (+88.877) | **134.77** → **223.3** (+65.697) | 64.489 → **127.76** (+98.105) | 71.914 → **127.73** (+77.618) | 87.379 → **128** (+46.484) |
| `tt/1.200V/-40C` | **104.21** → **218.77** (+109.926) | **109.67** → **218.94** (+99.632) | **121.6** → **221.47** (+82.133) | 60.295 → **127.4** (+111.297) | 66.306 → **128.76** (+94.183) | 75.651 → **127.85** (+68.996) |
| `tt/1.200V/27C` | **106.19** → **219.11** (+106.333) | **112.26** → **219.15** (+95.213) | **126.42** → **221.81** (+75.453) | 62.04 → **127.46** (+105.452) | 68.969 → **128.01** (+85.608) | 80.19 → **127.83** (+59.403) |
| `tt/1.200V/125C` | **108.05** → **220.03** (+103.624) | **114.96** → **219.67** (+91.09) | **134.29** → **222.81** (+65.919) | 63.368 → **127.75** (+101.603) | 71.284 → **127.89** (+79.412) | 87.207 → **127.82** (+46.566) |
| `tt/1.320V/-40C` | **102.81** → **218.15** (+112.177) | **108.28** → **218.17** (+101.487) | **121.14** → **221** (+82.433) | 59.488 → **127.39** (+114.144) | 66.746 → **128.6** (+92.674) | 75.464 → **127.65** (+69.156) |
| `tt/1.320V/27C` | **104.7** → **218.48** (+108.673) | **110.78** → **218.39** (+97.14) | **125.97** → **221.34** (+75.714) | 61.145 → **127.45** (+108.44) | 69.047 → **128.37** (+85.919) | 80.01 → **127.64** (+59.527) |
| `tt/1.320V/125C` | **106.43** → **219.39** (+106.141) | **113.28** → **218.89** (+93.228) | **133.83** → **222.34** (+66.131) | 62.345 → **127.74** (+104.896) | 70.781 → **128.09** (+80.971) | 87.033 → **127.63** (+46.65) |
| `ss/1.080V/-40C` | **106.26** → **220.11** (+107.145) | **111.61** → **220.35** (+97.434) | **122.53** → **222.56** (+81.634) | 61.141 → **127.44** (+108.431) | 67.158 → **128.35** (+91.122) | 75.683 → **127.92** (+69.027) |
| `ss/1.080V/27C` | **108.39** → **220.51** (+103.436) | **114.34** → **220.6** (+92.933) | **127.42** → **222.97** (+74.989) | 63.009 → **127.52** (+102.383) | 69.236 → **128.23** (+85.211) | 80.216 → **127.9** (+59.441) |
| `ss/1.080V/125C` | **110.5** → **221.53** (+100.472) | **117.31** → **221.2** (+88.557) | **135.4** → **224.1** (+65.508) | 64.526 → **127.85** (+98.137) | 71.46 → **127.48** (+78.389) | 87.233 → **127.89** (+46.605) |
| `ss/1.200V/-40C` | **104.76** → **219.46** (+109.481) | **110.18** → **219.58** (+99.295) | **122.06** → **222.08** (+81.94) | 60.273 → **127.43** (+111.42) | 66.216 → **128.75** (+94.431) | 75.511 → **127.74** (+69.172) |
| `ss/1.200V/27C` | **106.79** → **219.85** (+105.87) | **112.8** → **219.83** (+94.881) | **126.95** → **222.49** (+75.256) | 62.042 → **127.52** (+105.531) | 68.347 → **127.77** (+86.944) | 80.053 → **127.73** (+59.552) |
| `ss/1.200V/125C` | **108.74** → **220.87** (+103.106) | **115.55** → **220.4** (+90.745) | **134.94** → **223.62** (+65.724) | 63.408 → **127.85** (+101.628) | 70.736 → **127.58** (+80.356) | 87.075 → **127.72** (+46.681) |
| `ss/1.320V/-40C` | **103.37** → **218.85** (+111.702) | **108.81** → **218.83** (+101.116) | **121.61** → **221.62** (+82.23) | 59.467 → **127.42** (+114.265) | 65.888 → **128.13** (+94.462) | 75.335 → **127.56** (+69.323) |
| `ss/1.320V/27C` | **105.31** → **219.24** (+108.179) | **111.33** → **219.08** (+96.777) | **126.51** → **222.03** (+75.509) | 61.15 → **127.51** (+108.516) | 68.232 → **127.89** (+87.432) | 79.883 → **127.55** (+59.668) |
| `ss/1.320V/125C` | **107.13** → **220.24** (+105.59) | **113.88** → **219.63** (+92.856) | **134.49** → **223.16** (+65.93) | 62.388 → **127.84** (+104.914) | 70.124 → **127.71** (+82.12) | 86.911 → **127.55** (+46.76) |
| `ff/1.080V/-40C` | **105.23** → **218.8** (+107.918) | **110.68** → **219.16** (+98.002) | **121.69** → **221.43** (+81.956) | 61.211 → **127.41** (+108.146) | 67.207 → **129** (+91.942) | 76.009 → **128.18** (+68.633) |
| `ff/1.080V/27C` | **107.26** → **219.09** (+104.249) | **113.35** → **219.33** (+93.502) | **126.44** → **221.69** (+75.328) | 63.031 → **127.44** (+102.184) | 69.855 → **128.2** (+83.523) | 80.536 → **128.14** (+59.111) |
| `ff/1.080V/125C` | **109.22** → **219.95** (+101.374) | **116.22** → **219.83** (+89.149) | **134.22** → **222.58** (+65.833) | 64.488 → **127.7** (+98.02) | 72.596 → **128.13** (+76.502) | 87.541 → **128.12** (+46.353) |
| `ff/1.200V/-40C` | **103.71** → **218.12** (+110.318) | **109.2** → **218.33** (+99.933) | **121.19** → **220.92** (+82.284) | 60.338 → **127.4** (+111.137) | 67.247 → **128.72** (+91.406) | 75.808 → **127.97** (+68.804) |
| `ff/1.200V/27C` | **105.64** → **218.41** (+106.748) | **111.77** → **218.52** (+95.51) | **125.95** → **221.18** (+75.612) | 62.058 → **127.43** (+105.337) | 70.046 → **128.6** (+83.598) | 80.344 → **127.94** (+59.243) |
| `ff/1.200V/125C` | **107.44** → **219.26** (+104.078) | **114.43** → **219** (+91.39) | **133.73** → **222.07** (+66.063) | 63.36 → **127.69** (+101.527) | 72.098 → **128.39** (+78.077) | 87.356 → **127.93** (+46.442) |
| `ff/1.320V/-40C` | **102.3** → **217.49** (+112.599) | **107.78** → **217.53** (+101.827) | **120.72** → **220.43** (+82.593) | 59.529 → **127.38** (+113.983) | 68.323 → **129.54** (+89.6) | 75.609 → **127.76** (+68.976) |
| `ff/1.320V/27C` | **104.14** → **217.77** (+109.119) | **110.26** → **217.73** (+97.471) | **125.48** → **220.7** (+75.882) | 61.161 → **127.42** (+108.327) | 70.191 → **129.09** (+83.916) | 80.152 → **127.74** (+59.375) |
| `ff/1.320V/125C` | **105.8** → **218.61** (+106.629) | **112.73** → **218.21** (+93.557) | **133.26** → **221.59** (+66.282) | 62.332 → **127.67** (+104.828) | 71.743 → **128.71** (+79.405) | 87.171 → **127.73** (+46.532) |
| `sf/1.080V/-40C` | **105.62** → **219.34** (+107.673) | **111.1** → **219.7** (+97.76) | **122.15** → **222.01** (+81.757) | 61.222 → **127.49** (+108.248) | 66.977 → **128.75** (+92.222) | 75.773 → **128** (+68.919) |
| `sf/1.080V/27C` | **107.72** → **219.7** (+103.959) | **113.79** → **219.91** (+93.26) | **126.94** → **222.32** (+75.141) | 63.076 → **127.56** (+102.234) | 69.323 → **127.81** (+84.37) | 80.302 → **127.96** (+59.353) |
| `sf/1.080V/125C` | **109.79** → **220.68** (+101.008) | **116.7** → **220.45** (+88.897) | **134.76** → **223.26** (+65.679) | 64.571 → **127.87** (+98.025) | 71.983 → **127.78** (+77.515) | 87.311 → **127.95** (+46.54) |
| `sf/1.200V/-40C` | **104.1** → **218.67** (+110.053) | **109.64** → **218.9** (+99.659) | **121.67** → **221.52** (+82.067) | 60.351 → **127.48** (+111.235) | 66.689 → **128.22** (+92.259) | 75.594 → **127.81** (+69.071) |
| `sf/1.200V/27C` | **106.1** → **219.03** (+106.436) | **112.23** → **219.11** (+95.239) | **126.46** → **221.83** (+75.411) | 62.106 → **127.55** (+105.382) | 69.137 → **128.03** (+85.185) | 80.131 → **127.78** (+59.47) |
| `sf/1.200V/125C` | **108.01** → **220** (+103.685) | **114.92** → **219.64** (+91.113) | **134.28** → **222.77** (+65.899) | 63.45 → **127.86** (+101.517) | 71.382 → **127.98** (+79.283) | 87.146 → **127.77** (+46.62) |
| `sf/1.320V/-40C` | **102.7** → **218.04** (+112.315) | **108.24** → **218.12** (+101.518) | **121.22** → **221.06** (+82.363) | 59.543 → **127.47** (+114.079) | 67.094 → **128.69** (+91.807) | 75.412 → **127.62** (+69.227) |
| `sf/1.320V/27C` | **104.6** → **218.4** (+108.785) | **110.74** → **218.34** (+97.169) | **126.01** → **221.36** (+75.668) | 61.211 → **127.54** (+108.366) | 69.07 → **128.38** (+85.865) | 79.956 → **127.6** (+59.589) |
| `sf/1.320V/125C` | **106.38** → **219.36** (+106.21) | **113.24** → **218.85** (+93.254) | **133.83** → **222.31** (+66.108) | 62.427 → **127.85** (+104.804) | 70.947 → **128.23** (+80.742) | 86.977 → **127.6** (+46.701) |
| `fs/1.080V/-40C` | **105.84** → **219.54** (+107.43) | **111.17** → **219.78** (+97.706) | **122.03** → **221.93** (+81.868) | 61.113 → **127.33** (+108.36) | 67.21 → **128.97** (+91.891) | 75.902 → **128.09** (+68.754) |
| `fs/1.080V/27C` | **107.9** → **219.86** (+103.763) | **113.86** → **219.99** (+93.205) | **126.88** → **222.3** (+75.207) | 62.947 → **127.38** (+102.362) | 69.374 → **128.54** (+85.29) | 80.435 → **128.06** (+59.21) |
| `fs/1.080V/125C` | **109.88** → **220.74** (+100.887) | **116.78** → **220.53** (+88.846) | **134.8** → **223.36** (+65.703) | 64.415 → **127.65** (+98.175) | 71.907 → **127.73** (+77.638) | 87.447 → **128.05** (+46.426) |
| `fs/1.200V/-40C` | **104.34** → **218.88** (+109.786) | **109.72** → **218.99** (+99.597) | **121.54** → **221.43** (+82.189) | 60.243 → **127.33** (+111.353) | 66.384 → **128.94** (+94.234) | 75.711 → **127.89** (+68.918) |
| `fs/1.200V/27C` | **106.3** → **219.2** (+106.219) | **112.31** → **219.21** (+95.179) | **126.39** → **221.8** (+75.486) | 61.978 → **127.37** (+105.516) | 68.696 → **128.1** (+86.474) | 80.251 → **127.87** (+59.335) |
| `fs/1.200V/125C` | **108.12** → **220.07** (+103.547) | **115** → **219.72** (+91.056) | **134.32** → **222.87** (+65.928) | 63.293 → **127.65** (+101.679) | 71.306 → **127.89** (+79.352) | 87.27 → **127.86** (+46.512) |
| `fs/1.320V/-40C` | **102.94** → **218.27** (+112.026) | **108.32** → **218.22** (+101.449) | **121.08** → **220.96** (+82.493) | 59.436 → **127.31** (+114.202) | 66.107 → **128.55** (+94.453) | 75.518 → **127.69** (+69.083) |
| `fs/1.320V/27C` | **104.81** → **218.58** (+108.549) | **110.82** → **218.44** (+97.103) | **125.94** → **221.33** (+75.751) | 61.083 → **127.36** (+108.508) | 69.04 → **128.4** (+85.973) | 80.066 → **127.68** (+59.463) |
| `fs/1.320V/125C` | **106.49** → **219.44** (+106.056) | **113.33** → **218.94** (+93.191) | **133.86** → **222.4** (+66.143) | 62.269 → **127.64** (+104.978) | 70.795 → **128.08** (+80.911) | 87.091 → **127.67** (+46.599) |

### Receiver input thresholds (T-11; RX leg)

| Corner | Threshold, rising (frac) | Threshold, falling (frac) | VDDIO at the crossing (V) | Hysteresis (mV) |
|---|---|---|---|---|
| `tt/1.080V/-40C` | 0.4997 → 0.49969 (-0.003) | 0.4997 → 0.49968 (-0.003) | 1.08 → 1.08 (+0) | 0.000108 → 0.000324 (+200) |
| `tt/1.080V/27C` | 0.501 → 0.50099 (-0.003) | 0.501 → 0.50099 (-0.003) | 1.08 → 1.08 (+0) | 0.000216 → 0.000324 (+50) |
| `tt/1.080V/125C` | 0.50446 → 0.50444 (-0.003) | 0.50446 → 0.50444 (-0.003) | 1.08 → 1.08 (+0) | 0.000108 → 0 (-100) |
| `tt/1.200V/-40C` | 0.50088 → 0.50086 (-0.003) | 0.50088 → 0.50086 (-0.003) | 1.2 → 1.2 (+0) | 0 → 0.00024 (+0) |
| `tt/1.200V/27C` | 0.50232 → 0.5023 (-0.003) | 0.50232 → 0.5023 (-0.003) | 1.2 → 1.2 (+0) | 0.00024 → 0.00024 (+0) |
| `tt/1.200V/125C` | 0.50576 → 0.50574 (-0.003) | 0.50576 → 0.50574 (-0.003) | 1.2 → 1.2 (+0) | 0.00012 → 0.00012 (+0) |
| `tt/1.320V/-40C` | 0.50199 → 0.50197 (-0.004) | 0.50199 → 0.50197 (-0.004) | 1.32 → 1.32 (+0) | 0.000792 → 0.000132 (-83.333) |
| `tt/1.320V/27C` | 0.5035 → 0.50348 (-0.003) | 0.5035 → 0.50348 (-0.003) | 1.32 → 1.32 (+0) | 0.000132 → 0.000132 (+0) |
| `tt/1.320V/125C` | 0.50695 → 0.50694 (-0.003) | 0.50695 → 0.50694 (-0.003) | 1.32 → 1.32 (+0) | 0.002112 → 0.002376 (+12.5) |
| `ss/1.080V/-40C` | 0.49961 → 0.4996 (-0.002) | 0.49961 → 0.4996 (-0.002) | 1.08 → 1.08 (+0) | 0.000216 → 0.000216 (+0) |
| `ss/1.080V/27C` | 0.50048 → 0.50047 (-0.002) | 0.50048 → 0.50047 (-0.002) | 1.08 → 1.08 (+0) | 0 → 0.000108 (+0) |
| `ss/1.080V/125C` | 0.50326 → 0.50325 (-0.002) | 0.50326 → 0.50325 (-0.002) | 1.08 → 1.08 (+0) | 0 → 0 (+0) |
| `ss/1.200V/-40C` | 0.50063 → 0.50061 (-0.002) | 0.50063 → 0.50061 (-0.002) | 1.2 → 1.2 (+0) | 0.00012 → 0 (-100) |
| `ss/1.200V/27C` | 0.50165 → 0.50164 (-0.002) | 0.50165 → 0.50164 (-0.002) | 1.2 → 1.2 (+0) | 0.00024 → 0.00024 (+0) |
| `ss/1.200V/125C` | 0.50447 → 0.50445 (-0.002) | 0.50447 → 0.50445 (-0.002) | 1.2 → 1.2 (+0) | 0 → 0.00012 (+0) |
| `ss/1.320V/-40C` | 0.50159 → 0.50158 (-0.003) | 0.50159 → 0.50158 (-0.003) | 1.32 → 1.32 (+0) | 0.000132 → 0 (-100) |
| `ss/1.320V/27C` | 0.50273 → 0.50271 (-0.003) | 0.50273 → 0.50271 (-0.003) | 1.32 → 1.32 (+0) | 0 → 0.000132 (+0) |
| `ss/1.320V/125C` | 0.50555 → 0.50553 (-0.003) | 0.50555 → 0.50553 (-0.003) | 1.32 → 1.32 (+0) | 0.000132 → 0.000132 (+0) |
| `ff/1.080V/-40C` | 0.50042 → 0.5004 (-0.003) | 0.50042 → 0.5004 (-0.003) | 1.08 → 1.08 (+0) | 0 → 0.000108 (+0) |
| `ff/1.080V/27C` | 0.50217 → 0.50216 (-0.003) | 0.50218 → 0.50216 (-0.003) | 1.08 → 1.08 (+0) | 0.000324 → 0.000432 (+33.333) |
| `ff/1.080V/125C` | 0.50641 → 0.5064 (-0.003) | 0.50641 → 0.5064 (-0.003) | 1.08 → 1.08 (+0) | 0.000108 → 0.000108 (+0) |
| `ff/1.200V/-40C` | 0.50175 → 0.50173 (-0.004) | 0.50175 → 0.50173 (-0.004) | 1.2 → 1.2 (+0) | 0.00012 → 0.00012 (+0) |
| `ff/1.200V/27C` | 0.50359 → 0.50357 (-0.004) | 0.50359 → 0.50357 (-0.004) | 1.2 → 1.2 (+0) | 0.00012 → 0.00012 (+0) |
| `ff/1.200V/125C` | 0.5078 → 0.50778 (-0.003) | 0.5078 → 0.50778 (-0.003) | 1.2 → 1.2 (+0) | 0.00216 → 0.00024 (-88.889) |
| `ff/1.320V/-40C` | 0.50297 → 0.50295 (-0.005) | 0.50297 → 0.50294 (-0.005) | 1.32 → 1.32 (+0) | 0.0033 → 0.003564 (+8) |
| `ff/1.320V/27C` | 0.50486 → 0.50483 (-0.005) | 0.50486 → 0.50483 (-0.004) | 1.32 → 1.32 (+0) | 0.000264 → 0.000132 (-50) |
| `ff/1.320V/125C` | 0.50913 → 0.50911 (-0.004) | 0.50913 → 0.50911 (-0.004) | 1.32 → 1.32 (+0) | 0.001716 → 0.001716 (+0) |
| `sf/1.080V/-40C` | 0.50072 → 0.50071 (-0.002) | 0.50072 → 0.50071 (-0.002) | 1.08 → 1.08 (+0) | 0.000216 → 0.000216 (+0) |
| `sf/1.080V/27C` | 0.50196 → 0.50195 (-0.002) | 0.50196 → 0.50195 (-0.003) | 1.08 → 1.08 (+0) | 0 → 0.001512 (+0) |
| `sf/1.080V/125C` | 0.5054 → 0.50539 (-0.002) | 0.5054 → 0.50539 (-0.002) | 1.08 → 1.08 (+0) | 0.000108 → 0.000108 (+0) |
| `sf/1.200V/-40C` | 0.50175 → 0.50174 (-0.003) | 0.50175 → 0.50174 (-0.003) | 1.2 → 1.2 (+0) | 0.00024 → 0.00024 (+0) |
| `sf/1.200V/27C` | 0.50312 → 0.5031 (-0.003) | 0.50312 → 0.5031 (-0.003) | 1.2 → 1.2 (+0) | 0.00024 → 0.00024 (+0) |
| `sf/1.200V/125C` | 0.50661 → 0.5066 (-0.002) | 0.50661 → 0.5066 (-0.002) | 1.2 → 1.2 (+0) | 0.00024 → 0.00024 (+0) |
| `sf/1.320V/-40C` | 0.50273 → 0.50271 (-0.003) | 0.50273 → 0.50271 (-0.003) | 1.32 → 1.32 (+0) | 0.000132 → 0.000132 (+0) |
| `sf/1.320V/27C` | 0.50418 → 0.50417 (-0.003) | 0.50418 → 0.50417 (-0.003) | 1.32 → 1.32 (+0) | 0.000264 → 0.000264 (+0) |
| `sf/1.320V/125C` | 0.50779 → 0.50777 (-0.003) | 0.50779 → 0.50778 (-0.003) | 1.32 → 1.32 (+0) | 0 → 0.000396 (+0) |
| `fs/1.080V/-40C` | 0.49889 → 0.49887 (-0.003) | 0.49889 → 0.49887 (-0.003) | 1.08 → 1.08 (+0) | 0.000864 → 0.000972 (+12.5) |
| `fs/1.080V/27C` | 0.50025 → 0.50024 (-0.003) | 0.50025 → 0.50024 (-0.003) | 1.08 → 1.08 (+0) | 0.000864 → 0.000864 (+0) |
| `fs/1.080V/125C` | 0.50391 → 0.50389 (-0.003) | 0.50391 → 0.50389 (-0.003) | 1.08 → 1.08 (+0) | 0 → 0.000108 (+0) |
| `fs/1.200V/-40C` | 0.50022 → 0.5002 (-0.004) | 0.50022 → 0.5002 (-0.004) | 1.2 → 1.2 (+0) | 0.00036 → 0.00036 (+0) |
| `fs/1.200V/27C` | 0.50173 → 0.50171 (-0.003) | 0.50172 → 0.50171 (-0.003) | 1.2 → 1.2 (+0) | 0.00168 → 0 (-100) |
| `fs/1.200V/125C` | 0.50537 → 0.50535 (-0.003) | 0.50537 → 0.50535 (-0.003) | 1.2 → 1.2 (+0) | 0.00012 → 0.00012 (+0) |
| `fs/1.320V/-40C` | 0.50145 → 0.50143 (-0.004) | 0.50145 → 0.50143 (-0.004) | 1.32 → 1.32 (+0) | 0 → 0.000132 (+0) |
| `fs/1.320V/27C` | 0.50307 → 0.50305 (-0.004) | 0.50307 → 0.50305 (-0.004) | 1.32 → 1.32 (+0) | 0.000924 → 0.000792 (-14.286) |
| `fs/1.320V/125C` | 0.50664 → 0.50662 (-0.003) | 0.50664 → 0.50662 (-0.003) | 1.32 → 1.32 (+0) | 0.000132 → 0.000132 (+0) |

### Drive levels and output resistance, clock TX pair (T-06, T-08; clock TX leg)

| Corner | CLK VOH droop at 1 mA (V) | CLKB VOL at 1 mA (V) | CLK pull-up resistance (ohm) | CLKB pull-down resistance (ohm) | CLKB VOH droop at 1 mA (V) | CLK VOL at 1 mA (V) | CLKB pull-up resistance (ohm) | CLK pull-down resistance (ohm) |
|---|---|---|---|---|---|---|---|---|
| `tt/1.080V/-40C` | 0.05934 → 0.062081 (+4.62) | 0.057568 → 0.061119 (+6.168) | 59.34 → 62.081 (+4.62) | 57.568 → 61.119 (+6.168) | 0.05934 → 0.062081 (+4.62) | 0.057568 → 0.061119 (+6.168) | 59.34 → 62.081 (+4.62) | 57.568 → 61.119 (+6.168) |
| `tt/1.080V/27C` | 0.062023 → 0.06476 (+4.413) | 0.059586 → 0.063117 (+5.927) | 62.023 → 64.76 (+4.413) | 59.586 → 63.117 (+5.927) | 0.062023 → 0.06476 (+4.413) | 0.059586 → 0.063117 (+5.927) | 62.023 → 64.76 (+4.413) | 59.586 → 63.117 (+5.927) |
| `tt/1.080V/125C` | 0.064512 → 0.067253 (+4.249) | 0.066633 → 0.070184 (+5.329) | 64.512 → 67.253 (+4.249) | 66.633 → 70.184 (+5.329) | 0.064512 → 0.067253 (+4.249) | 0.066633 → 0.070184 (+5.329) | 64.512 → 67.253 (+4.249) | 66.633 → 70.184 (+5.329) |
| `tt/1.200V/-40C` | 0.05363 → 0.056371 (+5.111) | 0.050266 → 0.053815 (+7.06) | 53.63 → 56.371 (+5.111) | 50.266 → 53.815 (+7.06) | 0.05363 → 0.056371 (+5.111) | 0.050266 → 0.053815 (+7.06) | 53.63 → 56.371 (+5.111) | 50.266 → 53.815 (+7.06) |
| `tt/1.200V/27C` | 0.056262 → 0.059003 (+4.872) | 0.052699 → 0.056247 (+6.734) | 56.262 → 59.003 (+4.872) | 52.699 → 56.247 (+6.734) | 0.056262 → 0.059002 (+4.87) | 0.052699 → 0.056244 (+6.727) | 56.262 → 59.002 (+4.87) | 52.699 → 56.244 (+6.727) |
| `tt/1.200V/125C` | 0.059048 → 0.061789 (+4.642) | 0.059344 → 0.062893 (+5.981) | 59.048 → 61.789 (+4.642) | 59.344 → 62.893 (+5.981) | 0.059048 → 0.061789 (+4.642) | 0.059344 → 0.062893 (+5.981) | 59.048 → 61.789 (+4.642) | 59.344 → 62.893 (+5.981) |
| `tt/1.320V/-40C` | 0.049909 → 0.05265 (+5.491) | 0.045903 → 0.049451 (+7.729) | 49.909 → 52.65 (+5.491) | 45.903 → 49.451 (+7.729) | 0.049909 → 0.05265 (+5.491) | 0.045903 → 0.049451 (+7.729) | 49.909 → 52.65 (+5.491) | 45.903 → 49.451 (+7.729) |
| `tt/1.320V/27C` | 0.052419 → 0.05516 (+5.228) | 0.048438 → 0.051986 (+7.324) | 52.419 → 55.16 (+5.228) | 48.438 → 51.986 (+7.324) | 0.052419 → 0.05516 (+5.228) | 0.048438 → 0.051997 (+7.347) | 52.419 → 55.16 (+5.228) | 48.438 → 51.997 (+7.347) |
| `tt/1.320V/125C` | 0.055255 → 0.057996 (+4.961) | 0.054604 → 0.058153 (+6.498) | 55.255 → 57.996 (+4.961) | 54.604 → 58.153 (+6.498) | 0.055255 → 0.057996 (+4.961) | 0.054604 → 0.058153 (+6.498) | 55.255 → 57.996 (+4.961) | 54.604 → 58.153 (+6.498) |
| `ss/1.080V/-40C` | 0.068397 → 0.071139 (+4.009) | 0.062908 → 0.06646 (+5.646) | 68.397 → 71.139 (+4.009) | 62.908 → 66.46 (+5.646) | 0.068397 → 0.071139 (+4.009) | 0.062908 → 0.06646 (+5.646) | 68.397 → 71.139 (+4.009) | 62.908 → 66.46 (+5.646) |
| `ss/1.080V/27C` | 0.071997 → 0.074739 (+3.808) | 0.065072 → 0.068624 (+5.458) | 71.997 → 74.739 (+3.808) | 65.072 → 68.624 (+5.458) | 0.071997 → 0.074739 (+3.808) | 0.065072 → 0.068624 (+5.458) | 71.997 → 74.739 (+3.808) | 65.072 → 68.624 (+5.458) |
| `ss/1.080V/125C` | 0.075102 → 0.077843 (+3.651) | 0.072746 → 0.076298 (+4.882) | 75.102 → 77.843 (+3.651) | 72.746 → 76.298 (+4.882) | 0.075102 → 0.077843 (+3.651) | 0.072746 → 0.076298 (+4.882) | 75.102 → 77.843 (+3.651) | 72.746 → 76.298 (+4.882) |
| `ss/1.200V/-40C` | 0.060469 → 0.06321 (+4.533) | 0.053508 → 0.057057 (+6.633) | 60.469 → 63.21 (+4.533) | 53.508 → 57.057 (+6.633) | 0.060469 → 0.06321 (+4.533) | 0.053508 → 0.057057 (+6.633) | 60.469 → 63.21 (+4.533) | 53.508 → 57.057 (+6.633) |
| `ss/1.200V/27C` | 0.063936 → 0.066677 (+4.287) | 0.056138 → 0.059688 (+6.322) | 63.936 → 66.677 (+4.287) | 56.138 → 59.688 (+6.322) | 0.063936 → 0.066677 (+4.287) | 0.056138 → 0.059688 (+6.322) | 63.936 → 66.677 (+4.287) | 56.138 → 59.688 (+6.322) |
| `ss/1.200V/125C` | 0.067492 → 0.070233 (+4.061) | 0.063337 → 0.066886 (+5.604) | 67.492 → 70.233 (+4.061) | 63.337 → 66.886 (+5.604) | 0.067492 → 0.070233 (+4.061) | 0.063337 → 0.066886 (+5.604) | 67.492 → 70.233 (+4.061) | 63.337 → 66.886 (+5.604) |
| `ss/1.320V/-40C` | 0.055575 → 0.058315 (+4.932) | 0.048158 → 0.051706 (+7.368) | 55.575 → 58.315 (+4.932) | 48.158 → 51.706 (+7.368) | 0.055575 → 0.058315 (+4.932) | 0.048158 → 0.051706 (+7.368) | 55.575 → 58.315 (+4.932) | 48.158 → 51.706 (+7.368) |
| `ss/1.320V/27C` | 0.058826 → 0.061567 (+4.659) | 0.05087 → 0.054418 (+6.975) | 58.826 → 61.567 (+4.659) | 50.87 → 54.418 (+6.975) | 0.058826 → 0.061567 (+4.659) | 0.05087 → 0.054418 (+6.975) | 58.826 → 61.567 (+4.659) | 50.87 → 54.418 (+6.975) |
| `ss/1.320V/125C` | 0.062437 → 0.065178 (+4.39) | 0.057487 → 0.061035 (+6.172) | 62.437 → 65.178 (+4.39) | 57.487 → 61.035 (+6.172) | 0.062437 → 0.065178 (+4.39) | 0.057487 → 0.061035 (+6.172) | 62.437 → 65.178 (+4.39) | 57.487 → 61.035 (+6.172) |
| `ff/1.080V/-40C` | 0.049829 → 0.05257 (+5.501) | 0.053185 → 0.056735 (+6.674) | 49.829 → 52.57 (+5.501) | 53.185 → 56.735 (+6.674) | 0.049829 → 0.05257 (+5.501) | 0.053185 → 0.056735 (+6.674) | 49.829 → 52.57 (+5.501) | 53.185 → 56.735 (+6.674) |
| `ff/1.080V/27C` | 0.051647 → 0.054388 (+5.307) | 0.055673 → 0.059222 (+6.375) | 51.647 → 54.388 (+5.307) | 55.673 → 59.222 (+6.375) | 0.051647 → 0.054388 (+5.307) | 0.055673 → 0.059222 (+6.375) | 51.647 → 54.388 (+5.307) | 55.673 → 59.222 (+6.375) |
| `ff/1.080V/125C` | 0.053395 → 0.056137 (+5.135) | 0.062721 → 0.066273 (+5.662) | 53.395 → 56.137 (+5.135) | 62.721 → 66.273 (+5.662) | 0.053395 → 0.056137 (+5.135) | 0.062721 → 0.066273 (+5.662) | 53.395 → 56.137 (+5.135) | 62.721 → 66.273 (+5.662) |
| `ff/1.200V/-40C` | 0.045665 → 0.048406 (+6.002) | 0.047762 → 0.05131 (+7.429) | 45.665 → 48.406 (+6.002) | 47.762 → 51.31 (+7.429) | 0.045665 → 0.048406 (+6.002) | 0.047762 → 0.05131 (+7.429) | 45.665 → 48.406 (+6.002) | 47.762 → 51.31 (+7.429) |
| `ff/1.200V/27C` | 0.047472 → 0.050213 (+5.773) | 0.050467 → 0.054015 (+7.031) | 47.472 → 50.213 (+5.773) | 50.467 → 54.015 (+7.031) | 0.047472 → 0.050213 (+5.773) | 0.050467 → 0.054015 (+7.031) | 47.472 → 50.213 (+5.773) | 50.467 → 54.015 (+7.031) |
| `ff/1.200V/125C` | 0.04943 → 0.052171 (+5.546) | 0.057062 → 0.060612 (+6.222) | 49.43 → 52.171 (+5.546) | 57.062 → 60.612 (+6.222) | 0.04943 → 0.052171 (+5.546) | 0.057062 → 0.060612 (+6.222) | 49.43 → 52.171 (+5.546) | 57.062 → 60.612 (+6.222) |
| `ff/1.320V/-40C` | 0.042863 → 0.045603 (+6.394) | 0.044377 → 0.047924 (+7.994) | 42.863 → 45.603 (+6.394) | 44.377 → 47.924 (+7.994) | 0.042863 → 0.045603 (+6.394) | 0.044377 → 0.047924 (+7.994) | 42.863 → 45.603 (+6.394) | 44.377 → 47.924 (+7.994) |
| `ff/1.320V/27C` | 0.044603 → 0.047344 (+6.144) | 0.047112 → 0.050659 (+7.53) | 44.603 → 47.344 (+6.144) | 47.112 → 50.659 (+7.53) | 0.044603 → 0.047344 (+6.144) | 0.047112 → 0.050659 (+7.53) | 44.603 → 47.344 (+6.144) | 47.112 → 50.659 (+7.53) |
| `ff/1.320V/125C` | 0.046608 → 0.04935 (+5.882) | 0.053245 → 0.056795 (+6.668) | 46.608 → 49.35 (+5.882) | 53.245 → 56.795 (+6.668) | 0.046608 → 0.04935 (+5.882) | 0.053245 → 0.056795 (+6.668) | 46.608 → 49.35 (+5.882) | 53.245 → 56.795 (+6.668) |
| `sf/1.080V/-40C` | 0.055067 → 0.057808 (+4.978) | 0.05947 → 0.063021 (+5.971) | 55.067 → 57.808 (+4.978) | 59.47 → 63.021 (+5.971) | 0.055067 → 0.057808 (+4.978) | 0.05947 → 0.063021 (+5.971) | 55.067 → 57.808 (+4.978) | 59.47 → 63.021 (+5.971) |
| `sf/1.080V/27C` | 0.057312 → 0.060051 (+4.779) | 0.06153 → 0.065044 (+5.71) | 57.312 → 60.051 (+4.779) | 61.53 → 65.044 (+5.71) | 0.057312 → 0.060051 (+4.779) | 0.06153 → 0.065044 (+5.71) | 57.312 → 60.051 (+4.779) | 61.53 → 65.044 (+5.71) |
| `sf/1.080V/125C` | 0.059438 → 0.062179 (+4.612) | 0.068866 → 0.072418 (+5.158) | 59.438 → 62.179 (+4.612) | 68.866 → 72.418 (+5.158) | 0.059438 → 0.062179 (+4.612) | 0.068866 → 0.072418 (+5.158) | 59.438 → 62.179 (+4.612) | 68.866 → 72.418 (+5.158) |
| `sf/1.200V/-40C` | 0.050194 → 0.052934 (+5.46) | 0.051198 → 0.054747 (+6.932) | 50.194 → 52.934 (+5.46) | 51.198 → 54.747 (+6.932) | 0.050194 → 0.052934 (+5.46) | 0.051198 → 0.054747 (+6.932) | 50.194 → 52.934 (+5.46) | 51.198 → 54.747 (+6.932) |
| `sf/1.200V/27C` | 0.05241 → 0.055151 (+5.23) | 0.053706 → 0.057255 (+6.608) | 52.41 → 55.151 (+5.23) | 53.706 → 57.255 (+6.608) | 0.05241 → 0.055151 (+5.23) | 0.053706 → 0.057255 (+6.608) | 52.41 → 55.151 (+5.23) | 53.706 → 57.255 (+6.608) |
| `sf/1.200V/125C` | 0.054783 → 0.057524 (+5.003) | 0.060608 → 0.064158 (+5.858) | 54.783 → 57.524 (+5.003) | 60.608 → 64.158 (+5.858) | 0.054783 → 0.057524 (+5.003) | 0.060608 → 0.064158 (+5.858) | 54.783 → 57.524 (+5.003) | 60.608 → 64.158 (+5.858) |
| `sf/1.320V/-40C` | 0.046961 → 0.049702 (+5.836) | 0.046369 → 0.049917 (+7.652) | 46.961 → 49.702 (+5.836) | 46.369 → 49.917 (+7.652) | 0.046961 → 0.049702 (+5.836) | 0.046369 → 0.049917 (+7.652) | 46.961 → 49.702 (+5.836) | 46.369 → 49.917 (+7.652) |
| `sf/1.320V/27C` | 0.049086 → 0.051827 (+5.583) | 0.048973 → 0.052499 (+7.2) | 49.086 → 51.827 (+5.583) | 48.973 → 52.499 (+7.2) | 0.049086 → 0.051827 (+5.583) | 0.048973 → 0.052521 (+7.245) | 49.086 → 51.827 (+5.583) | 48.973 → 52.521 (+7.245) |
| `sf/1.320V/125C` | 0.051507 → 0.054248 (+5.321) | 0.055351 → 0.058901 (+6.412) | 51.507 → 54.248 (+5.321) | 55.351 → 58.901 (+6.412) | 0.051507 → 0.054248 (+5.321) | 0.055351 → 0.058901 (+6.412) | 51.507 → 54.248 (+5.321) | 55.351 → 58.901 (+6.412) |
| `fs/1.080V/-40C` | 0.062991 → 0.065732 (+4.352) | 0.055846 → 0.059395 (+6.357) | 62.991 → 65.732 (+4.352) | 55.846 → 59.395 (+6.357) | 0.062991 → 0.065732 (+4.352) | 0.055846 → 0.059395 (+6.357) | 62.991 → 65.732 (+4.352) | 55.846 → 59.395 (+6.357) |
| `fs/1.080V/27C` | 0.066104 → 0.068846 (+4.147) | 0.058121 → 0.061671 (+6.107) | 66.104 → 68.846 (+4.147) | 58.121 → 61.671 (+6.107) | 0.066104 → 0.068846 (+4.147) | 0.058121 → 0.061671 (+6.107) | 66.104 → 68.846 (+4.147) | 58.121 → 61.671 (+6.107) |
| `fs/1.080V/125C` | 0.0689 → 0.071642 (+3.979) | 0.065166 → 0.068716 (+5.447) | 68.9 → 71.642 (+3.979) | 65.166 → 68.716 (+5.447) | 0.0689 → 0.071642 (+3.979) | 0.065166 → 0.068716 (+5.447) | 68.9 → 71.642 (+3.979) | 65.166 → 68.716 (+5.447) |
| `fs/1.200V/-40C` | 0.056283 → 0.059024 (+4.87) | 0.04957 → 0.053119 (+7.158) | 56.283 → 59.024 (+4.87) | 49.57 → 53.119 (+7.158) | 0.056283 → 0.059024 (+4.87) | 0.04957 → 0.053119 (+7.158) | 56.283 → 59.024 (+4.87) | 49.57 → 53.119 (+7.158) |
| `fs/1.200V/27C` | 0.059311 → 0.062052 (+4.621) | 0.05215 → 0.055674 (+6.757) | 59.311 → 62.052 (+4.621) | 52.15 → 55.674 (+6.757) | 0.059311 → 0.06205 (+4.619) | 0.05215 → 0.055697 (+6.8) | 59.311 → 62.05 (+4.619) | 52.15 → 55.697 (+6.8) |
| `fs/1.200V/125C` | 0.062468 → 0.06521 (+4.388) | 0.05876 → 0.062309 (+6.039) | 62.468 → 65.21 (+4.388) | 58.76 → 62.309 (+6.039) | 0.062468 → 0.06521 (+4.388) | 0.05876 → 0.062309 (+6.039) | 62.468 → 65.21 (+4.388) | 58.76 → 62.309 (+6.039) |
| `fs/1.320V/-40C` | 0.05202 → 0.054761 (+5.269) | 0.045734 → 0.049281 (+7.757) | 52.02 → 54.761 (+5.269) | 45.734 → 49.281 (+7.757) | 0.05202 → 0.054761 (+5.269) | 0.045734 → 0.049281 (+7.757) | 52.02 → 54.761 (+5.269) | 45.734 → 49.281 (+7.757) |
| `fs/1.320V/27C` | 0.054884 → 0.057625 (+4.994) | 0.048376 → 0.051893 (+7.27) | 54.884 → 57.625 (+4.994) | 48.376 → 51.893 (+7.27) | 0.054884 → 0.057625 (+4.993) | 0.048376 → 0.051923 (+7.332) | 54.884 → 57.625 (+4.993) | 48.376 → 51.923 (+7.332) |
| `fs/1.320V/125C` | 0.058094 → 0.060835 (+4.719) | 0.054514 → 0.058062 (+6.508) | 58.094 → 60.835 (+4.719) | 54.514 → 58.062 (+6.508) | 0.058094 → 0.060835 (+4.719) | 0.054514 → 0.058062 (+6.508) | 58.094 → 60.835 (+4.719) | 54.514 → 58.062 (+6.508) |

Each cell is `schematic → extracted (delta %)` and **bold** marks a side that misses its own limit. `delta %` is `klt pex`'s `100 (extracted − schematic) / |schematic|`, so it is noise where the schematic value is near zero (leakage at pA levels, the µV hysteresis). The complete rows, limits and per-side statuses are in the reports' `delta[]`; the TX pin's T-24 is supplementary to the receiver pin's.
<!-- /delta-tables -->

What it measured. The three pin legs on the shipped stream, PVT-FULL at 45 corners each, `run_pex.sh delta pins` on the batch fleet under the pinned klt 0.10.0 (`--backend batch --wait-for-capacity 600 --max-units-per-job 3`, `--resume` on the kept `PEX_WORK` tree): 1620 delta rows, 135 fail, 0 error, every fail a T-24 `t24_cpin_ff` row. **T-06, T-07, T-08, T-11 and T-28 pass on the extracted side in every leg.** The data TX driver's loaded output resistance reads 45.6-77.8 ohm pull-up and 47.9-76.3 ohm pull-down against 40-80 ohm (binding `ss/1.080V/125C`, 2.2 ohm of margin), 3.6-8.0 % above its schematic reading, with the loaded droop and VOL within 0.078 V against 0.1 V; pin leakage at most 0.84 uA against 1 uA (`ff/1.320V/125C`, pad at 0 V), digit for digit the schematic's; the weak pulls within 0.14 % of schematic; the data RX thresholds within 0.003 of VDDIO/2 on both sides with hysteresis at most 0.0036 mV against 60 mV; the clock TX pair reads the data TX's figures digit for digit. The schematic side is the dc-static re-run's (`sim/dc-static/records/20261228T013832Z`) to the digit.

**T-24 fails on the extracted side as recorded, 270 of 270 rows**, and the record keeps the failing grade. The extracted pin capacitance is 217.5-224.1 fF on the data TX pad and 127.3-129.5 fF on the data RX pad against <= 100 fF, where the schematic bench reads 102.3-135.4 fF and 59.4-87.5 fF: +46 to +114 % over schematic, the deck's known shape on this stream (the curated deck omits both ESD diodes per unit, so what the extracted side adds over the schematic bench is the pad stack and the L1 route with its capacitors, #609's straps included). On the DR-0040 stream (`records/20261213T160125Z/`) the same rows read 198.0-210.2 fF (TX) and 101.4-116.2 fF (RX); this stream's L1 route and straps are the difference on the TX pad. The row's disposition is unchanged and outside this campaign's scope (#551; the supplementary substrate-referenced readings under "Promoted pad before the TopMetal2 stack" stand; a total T-24 reading needs the diode and its parasitics). Nothing was tuned, and the three reports are not cited under item 7 for that reason, as the DR-0040 pin record's are not.

The campaign. Submitted 04:29:59Z against a fleet queue that refused launches through the whole window (`batch_no_capacity` on most first attempts, each waited out). The TX leg's first pass lost one schematic shard when its 600 s capacity wait ran out (42 of 630 rows errored, `lost_shard`): the runner stopped with exit 7 and no record, and the resumed pass (04:54:43Z, the same `PEX_WORK`) reused the 45 extracted units, launched the one missing schematic shard and went on to the RX and clock TX legs, each in one pass. Every report has `unfinished: []` and `delta_errors: 0`. Nothing ran locally.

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

The tables for this record are not carried inline, which keeps this README under GitHub's
500 KiB render limit; print them with
`python3 -I layout/pex/delta_tables.py layout/pex/records/20261210T210852Z --print`.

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

#### The link campaign on the shipped stream (`records/20261227T232055Z/`, stream `f9d84ab6…`)

<!-- delta-tables:layout/pex/records/20261227T232055Z -->
Source: `layout/pex/records/20261227T232055Z/` (`channel_eye.pex.report.json`, `clock_path.pex.report.json`), klt 0.10.0, input `f9d84ab6…`. Derived from the record's `delta[]` by `python3 -I layout/pex/delta_tables.py layout/pex/records/20261227T232055Z`; CI fails when this block differs from what that prints.

### channel-eye link leg (`channel_eye`) summary

4410 delta rows over 45 corners: 4410 pass, 0 fail, 0 error on the extracted side; `schematic_failed` is 0.

| Row | Measurement | Limit | Pass | Fail | Error | Schematic min … max | Extracted min … max | Δ min … max | Binding corner (extracted) |
|---|---|---|---:|---:|---:|---|---|---|---|
| T-01 | `t01_dout_edges_a` | — | 45 | 0 | 0 | 57 … 57 | 57 … 57 | +0 … +0 | — |
| T-01 | `t01_dout_edges_b` | — | 45 | 0 | 0 | 57 … 57 | 57 … 57 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph00` | — | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph01` | — | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph02` | — | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph03` | — | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph04` | — | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph05` | — | 45 | 0 | 0 | 0 … 64 | 0 … 0 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph06` | — | 45 | 0 | 0 | 0 … 128 | 0 … 64 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph07` | — | 45 | 0 | 0 | 0 … 128 | 0 … 128 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph08` | — | 45 | 0 | 0 | 0 … 128 | 0 … 128 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph09` | — | 45 | 0 | 0 | 0 … 128 | 0 … 128 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph10` | — | 45 | 0 | 0 | 0 … 128 | 0 … 128 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph11` | — | 45 | 0 | 0 | 128 … 128 | 0 … 128 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph12` | — | 45 | 0 | 0 | 128 … 128 | 0 … 128 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph13` | — | 45 | 0 | 0 | 128 … 128 | 0 … 128 | -100 … +0 | — |
| T-01 | `t01_bit_err_ph14` | — | 45 | 0 | 0 | 128 … 128 | 128 … 128 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph15` | — | 45 | 0 | 0 | 128 … 128 | 128 … 128 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph16` | — | 45 | 0 | 0 | 128 … 128 | 128 … 128 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph17` | — | 45 | 0 | 0 | 128 … 128 | 128 … 128 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph18` | — | 45 | 0 | 0 | 128 … 128 | 128 … 128 | +0 … +0 | — |
| T-01 | `t01_bit_err_ph19` | — | 45 | 0 | 0 | 128 … 128 | 128 … 128 | +0 … +0 | — |
| T-01 | `t01_bit_errors` | ≤ 0 count | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 count) |
| T-01 | `t01_open_phases` | — | 45 | 0 | 0 | 5 … 11 | 6 … 14 | +11.111 … +33.333 | — |
| T-01 | `t01_samples_compared` | 2539.5 – 2540.5 count | 45 | 0 | 0 | 2540 … 2540 | 2540 … 2540 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (2540 count) |
| T-09 | `t09_over_a` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0070447 … 0.015445 | 0.010355 … 0.017337 | +5.933 … +46.997 | mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.017337 ratio) |
| T-09 | `t09_under_a` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0082724 … 0.018963 | 0.010302 … 0.019514 | +0.957 … +24.537 | mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.019514 ratio) |
| T-09 | `t09_longest_over_a` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_longest_under_a` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_over_b` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.007031 … 0.014985 | 0.01032 … 0.01708 | +5.515 … +46.78 | mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.01708 ratio) |
| T-09 | `t09_under_b` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0082727 … 0.018963 | 0.010302 … 0.019519 | +0.977 … +24.533 | mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.019519 ratio) |
| T-09 | `t09_longest_over_b` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_longest_under_b` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_over_c` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0069293 … 0.014851 | 0.010161 … 0.017028 | +6.451 … +46.638 | mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.017028 ratio) |
| T-09 | `t09_under_c` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0082727 … 0.018956 | 0.010317 … 0.019596 | +0.598 … +24.715 | mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.019596 ratio) |
| T-09 | `t09_longest_over_c` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_longest_under_c` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_over_cb` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0070447 … 0.015445 | 0.010372 … 0.017401 | +7.036 … +47.236 | mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.017401 ratio) |
| T-09 | `t09_under_cb` | ≤ 0.25 ratio | 45 | 0 | 0 | 0.0082685 … 0.018956 | 0.010317 … 0.019572 | +0.473 … +24.778 | mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0.019572 ratio) |
| T-09 | `t09_longest_over_cb` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-09 | `t09_longest_under_cb` | ≤ 4e-10 s | 45 | 0 | 0 | 0 … 0 | 0 … 0 | +0 … +0 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (0 s) |
| T-15 | `t15_ar_bf_long` | -6e-11 – 6e-11 s | 45 | 0 | 0 | -8.7069e-12 … 9.6483e-12 | -4.9479e-12 … 1.5632e-11 | +19.088 … +1806.57 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (1.5632e-11 s) |
| T-15 | `t15_ar_bf_short` | -6e-11 – 6e-11 s | 45 | 0 | 0 | -9.2063e-12 … 9.0288e-12 | -5.4751e-12 … 1.4399e-11 | +15.675 … +59875 | mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C (1.4399e-11 s) |
| T-15 | `t15_af_br_long` | -6e-11 – 6e-11 s | 45 | 0 | 0 | -9.6957e-12 … 8.6678e-12 | -1.5732e-11 … 4.9066e-12 | -1550.78 … -19.368 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (-1.5732e-11 s) |
| T-15 | `t15_af_br_short` | -6e-11 – 6e-11 s | 45 | 0 | 0 | -9.0289e-12 … 9.2063e-12 | -1.4399e-11 … 5.475e-12 | -59939 … -15.676 | mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C (-1.4399e-11 s) |
| T-16 | `t16_dr_cr_long` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.961e-10 … 5.0433e-10 | 4.9751e-10 … 5.068e-10 | +0.083 … +0.839 | mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C (5.068e-10 s) |
| T-16 | `t16_dr_cr_short` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.961e-10 … 5.0433e-10 | 4.9751e-10 … 5.068e-10 | +0.082 … +0.838 | mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C (5.068e-10 s) |
| T-16 | `t16_dr_cf_long` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.961e-10 … 5.0433e-10 | 4.9751e-10 … 5.068e-10 | +0.083 … +0.839 | mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C (5.068e-10 s) |
| T-16 | `t16_dr_cf_short` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.961e-10 … 5.0433e-10 | 4.9751e-10 … 5.068e-10 | +0.082 … +0.838 | mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C (5.068e-10 s) |
| T-16 | `t16_df_cr_long` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.9481e-10 … 5.0491e-10 | 4.9141e-10 … 5.0257e-10 | -1.039 … -0.104 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (4.9141e-10 s) |
| T-16 | `t16_df_cr_short` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.953e-10 … 5.0531e-10 | 4.924e-10 … 5.0298e-10 | -0.973 … -0.082 | mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C (4.924e-10 s) |
| T-16 | `t16_df_cf_long` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.9463e-10 … 5.0477e-10 | 4.9104e-10 … 5.0242e-10 | -1.061 … -0.112 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C (4.9104e-10 s) |
| T-16 | `t16_df_cf_short` | 4.7e-10 – 5.3e-10 s | 45 | 0 | 0 | 4.953e-10 … 5.0531e-10 | 4.924e-10 … 5.0298e-10 | -0.973 … -0.083 | mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C (4.924e-10 s) |
| T-18 | `eye_win_00` | — | 45 | 0 | 0 | 3.4104e-5 … 0.032026 | 2.7563e-5 … 0.027429 | -99.287 … +8137.06 | — |
| T-18 | `eye_win_01` | — | 45 | 0 | 0 | 3.4104e-5 … 0.032026 | 2.7563e-5 … 0.027429 | -99.287 … +8137.06 | — |
| T-18 | `eye_win_02` | — | 45 | 0 | 0 | 3.4104e-5 … 0.032026 | 2.7563e-5 … 0.027429 | -99.287 … +8137.06 | — |
| T-18 | `eye_win_03` | — | 45 | 0 | 0 | 3.4104e-5 … 0.032026 | 2.7563e-5 … 0.027429 | -99.287 … +8137.06 | — |
| T-18 | `eye_win_04` | — | 45 | 0 | 0 | 3.4104e-5 … 0.35362 | 2.7563e-5 … 0.10192 | -99.766 … +8137.06 | — |
| T-18 | `eye_win_05` | — | 45 | 0 | 0 | 3.4104e-5 … 0.60013 | 2.7563e-5 … 0.46177 | -99.971 … +8137.06 | — |
| T-18 | `eye_win_06` | — | 45 | 0 | 0 | 0.00067415 … 0.64939 | 2.7563e-5 … 0.61003 | -99.318 … -6.062 | — |
| T-18 | `eye_win_07` | — | 45 | 0 | 0 | 0.19629 … 0.65819 | 2.7563e-5 … 0.64221 | -99.988 … -2.428 | — |
| T-18 | `eye_win_08` | — | 45 | 0 | 0 | 0.36346 … 0.65966 | 0.15449 … 0.65545 | -57.613 … -0.638 | — |
| T-18 | `eye_win_09` | — | 45 | 0 | 0 | 0.46075 … 0.65987 | 0.31156 … 0.65844 | -32.379 … -0.217 | — |
| T-18 | `eye_win_10` | — | 45 | 0 | 0 | 0.50546 … 0.65996 | 0.41504 … 0.6593 | -17.888 … -0.1 | — |
| T-18 | `eye_win_11` | — | 45 | 0 | 0 | 0.52644 … 0.65997 | 0.47962 … 0.65938 | -8.893 … -0.085 | — |
| T-18 | `eye_win_12` | — | 45 | 0 | 0 | 0.53391 … 0.65999 | 0.50943 … 0.65945 | -4.586 … -0.081 | — |
| T-18 | `eye_win_13` | — | 45 | 0 | 0 | 0.53745 … 0.65921 | 0.5258 … 0.6591 | -2.169 … -0.006 | — |
| T-18 | `eye_win_14` | — | 45 | 0 | 0 | 0.53889 … 0.65921 | 0.53309 … 0.65903 | -1.076 … -0.019 | — |
| T-18 | `eye_win_15` | — | 45 | 0 | 0 | 0.41277 … 0.65114 | 0.53668 … 0.65898 | -0.423 … +43.511 | — |
| T-18 | `eye_win_16` | — | 45 | 0 | 0 | 0.0002838 … 0.49725 | 0.0067335 … 0.53873 | -14.352 … +74560.6 | — |
| T-18 | `eye_win_17` | — | 45 | 0 | 0 | 0.00026164 … 0.25677 | 0.00016309 … 0.43687 | -99.108 … +20546.5 | — |
| T-18 | `eye_win_18` | — | 45 | 0 | 0 | 3.4104e-5 … 0.032026 | 6.6177e-5 … 0.22376 | -99.287 … +31602.3 | — |
| T-18 | `eye_win_19` | — | 45 | 0 | 0 | 3.4104e-5 … 0.032026 | 6.6177e-5 … 0.027429 | -99.287 … +8137.06 | — |
| T-18 | `eye_mx_01` | — | 45 | 0 | 0 | 3.4104e-5 … 0.032026 | 2.7563e-5 … 0.027429 | -99.287 … +8137.06 | — |
| T-18 | `eye_mx_02` | — | 45 | 0 | 0 | 3.4104e-5 … 0.032026 | 2.7563e-5 … 0.027429 | -99.287 … +8137.06 | — |
| T-18 | `eye_mx_03` | — | 45 | 0 | 0 | 3.4104e-5 … 0.032026 | 2.7563e-5 … 0.027429 | -99.287 … +8137.06 | — |
| T-18 | `eye_mx_04` | — | 45 | 0 | 0 | 3.4104e-5 … 0.35362 | 2.7563e-5 … 0.10192 | -99.766 … +8137.06 | — |
| T-18 | `eye_mx_05` | — | 45 | 0 | 0 | 3.4104e-5 … 0.60013 | 2.7563e-5 … 0.46177 | -99.971 … +8137.06 | — |
| T-18 | `eye_mx_06` | — | 45 | 0 | 0 | 0.00067415 … 0.64939 | 2.7563e-5 … 0.61003 | -99.318 … -6.062 | — |
| T-18 | `eye_mx_07` | — | 45 | 0 | 0 | 0.19629 … 0.65819 | 2.7563e-5 … 0.64221 | -99.988 … -2.428 | — |
| T-18 | `eye_mx_08` | — | 45 | 0 | 0 | 0.36346 … 0.65966 | 0.15449 … 0.65545 | -57.613 … -0.638 | — |
| T-18 | `eye_mx_09` | — | 45 | 0 | 0 | 0.46075 … 0.65987 | 0.31156 … 0.65844 | -32.379 … -0.217 | — |
| T-18 | `eye_mx_10` | — | 45 | 0 | 0 | 0.50546 … 0.65996 | 0.41504 … 0.6593 | -17.888 … -0.1 | — |
| T-18 | `eye_mx_11` | — | 45 | 0 | 0 | 0.52644 … 0.65997 | 0.47962 … 0.65938 | -8.893 … -0.085 | — |
| T-18 | `eye_mx_12` | — | 45 | 0 | 0 | 0.53391 … 0.65999 | 0.50943 … 0.65945 | -4.586 … -0.081 | — |
| T-18 | `eye_mx_13` | — | 45 | 0 | 0 | 0.53745 … 0.65999 | 0.5258 … 0.65945 | -2.169 … -0.081 | — |
| T-18 | `eye_mx_14` | — | 45 | 0 | 0 | 0.53889 … 0.65999 | 0.53309 … 0.65945 | -1.076 … -0.032 | — |
| T-18 | `eye_mx_15` | — | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53668 … 0.65945 | -0.423 … -0.032 | — |
| T-18 | `eye_mx_16` | — | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53819 … 0.65945 | -0.153 … -0.032 | — |
| T-18 | `eye_mx_17` | — | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53819 … 0.65945 | -0.153 … -0.032 | — |
| T-18 | `eye_mx_18` | — | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53819 … 0.65945 | -0.153 … -0.032 | — |
| T-18 | `eye_h_best_v` | — | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53819 … 0.65945 | -0.153 … -0.032 | — |
| T-18 | `t18_eye_windows_open` | ≥ 1 count | 45 | 0 | 0 | 11 … 12 | 11 … 12 | -8.333 … +9.091 | mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C (11 count) |
| T-18 | `t18_eye_height_ok_v` | ≥ 0.09 V | 45 | 0 | 0 | 0.53896 … 0.65999 | 0.53819 … 0.65945 | -0.153 … -0.032 | mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C (0.53819 V) |
| T-26 | `t26_energy_per_bit_simulated_j` | ≤ 1e-12 J | 45 | 0 | 0 | 3.897e-13 … 6.9909e-13 | 4.4668e-13 … 7.7457e-13 | +10.797 … +14.621 | mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C (7.7457e-13 J) |
| T-26 | `e_lane_a_tx_j` | — | 45 | 0 | 0 | 3.6866e-11 … 6.1445e-11 | 4.2573e-11 … 6.8976e-11 | +12.256 … +15.48 | — |
| T-26 | `e_lane_a_rx_j` | — | 45 | 0 | 0 | 5.1388e-12 … 1.7635e-11 | 5.4713e-12 … 1.8082e-11 | +2.534 … +6.472 | — |
| T-26 | `e_clock_lane_j` | — | 45 | 0 | 0 | 1.4974e-10 … 2.4974e-10 | 1.7368e-10 … 2.8156e-10 | +12.744 … +15.985 | — |

### clock-path link leg (`clock_path`) summary

675 delta rows over 45 corners: 675 pass, 0 fail, 0 error on the extracted side; `schematic_failed` is 0.

| Row | Measurement | Limit | Pass | Fail | Error | Schematic min … max | Extracted min … max | Δ min … max | Binding corner (extracted) |
|---|---|---|---:|---:|---:|---|---|---|---|
| T-02 | `t02_dr_cr` | — | 45 | 0 | 0 | 3.973e-10 … 4.7216e-10 | 3.5223e-10 … 4.5099e-10 | -11.877 … -3.775 | — |
| T-02 | `t02_df_cf` | — | 45 | 0 | 0 | 3.671e-10 … 4.4692e-10 | 3.008e-10 … 4.187e-10 | -18.06 … -5.969 | — |
| T-02 | `t02_cr_df` | — | 45 | 0 | 0 | 5.4294e-10 … 6.2127e-10 | 5.7015e-10 … 6.9233e-10 | +5.012 … +11.836 | — |
| T-02 | `t02_cf_dr` | — | 45 | 0 | 0 | 5.4192e-10 … 6.0964e-10 | 5.6051e-10 … 6.5195e-10 | +2.969 … +7.073 | — |
| T-04 | `t04_xlevel_pin_r_v` | — | 45 | 0 | 0 | -0.045709 … 0.034627 | -0.031032 … 0.050864 | +32.109 … +44558.9 | — |
| T-04 | `t04_xlevel_pin_f_v` | — | 45 | 0 | 0 | -0.045709 … 0.034627 | -0.029298 … 0.052547 | +35.903 … +48335.5 | — |
| T-04 | `t04_xlevel_out_r_v` | — | 45 | 0 | 0 | -0.34773 … -0.065428 | -0.26308 … 0.023072 | +19.472 … +135.263 | — |
| T-04 | `t04_xlevel_out_f_v` | — | 45 | 0 | 0 | -0.34773 … -0.065428 | -0.25878 … 0.031379 | +21.382 … +147.96 | — |
| T-04 | `t04_latency_s` | — | 45 | 0 | 0 | 1.7915e-10 … 4.0299e-10 | 2.1638e-10 … 4.9228e-10 | +20.296 … +22.155 | — |
| T-17 | `t17_hi_c` | — | 45 | 0 | 0 | 9.9171e-10 … 1.0062e-9 | 9.9594e-10 … 1.015e-9 | +0.173 … +1.026 | — |
| T-17 | `t17_per_c` | — | 45 | 0 | 0 | 2e-9 … 2e-9 | 2e-9 … 2e-9 | +0 … +0 | — |
| T-17 | `t17_dcd_c` | -0.03 – 0.03 ratio | 45 | 0 | 0 | -0.0041434 … 0.0030919 | -0.0020286 … 0.0075026 | +36.038 … +14809.9 | mos_ss/vdd_rx=1.080_vdd_tx=1.080V/27C (0.0075026 ratio) |
| T-17 | `t17_hi_cb` | — | 45 | 0 | 0 | 9.9171e-10 … 1.0062e-9 | 9.9542e-10 … 1.0142e-9 | +0.139 … +0.944 | — |
| T-17 | `t17_per_cb` | — | 45 | 0 | 0 | 2e-9 … 2e-9 | 2e-9 … 2e-9 | +0 … +0 | — |
| T-17 | `t17_dcd_cb` | -0.03 – 0.03 ratio | 45 | 0 | 0 | -0.0041434 … 0.0030919 | -0.0022905 … 0.0070921 | +27.781 … +13648.1 | mos_ss/vdd_rx=1.080_vdd_tx=1.080V/27C (0.0070921 ratio) |

### channel-eye link leg: T-01, columns 1–12 of 25

| Corner | `t01_dout_edges_a` (count) | `t01_dout_edges_b` (count) | `t01_bit_err_ph00` (count) | `t01_bit_err_ph01` (count) | `t01_bit_err_ph02` (count) | `t01_bit_err_ph03` (count) | `t01_bit_err_ph04` (count) | `t01_bit_err_ph05` (count) | `t01_bit_err_ph06` (count) | `t01_bit_err_ph07` (count) | `t01_bit_err_ph08` (count) | `t01_bit_err_ph09` (count) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 0 (+-128) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 64 (+-64) | 128 → 128 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 0 (+-128) | 128 → 64 (+-64) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 0 (+-128) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 0 (+-128) | 128 → 128 (+0) | 128 → 128 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 0 (+-128) | 128 → 128 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 0 (+-128) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 0 (+-128) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 120 → 0 (+-120) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 64 (+-64) | 128 → 128 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 0 (+-128) | 128 → 64 (+-64) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 0 (+-128) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 0 (+-128) | 128 → 128 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 0 (+-128) | 128 → 64 (+-64) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 0 (+-128) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 0 (+-128) | 128 → 128 (+0) | 128 → 128 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 0 (+-128) | 128 → 128 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 0 (+-128) | 128 → 128 (+0) | 128 → 128 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 0 (+-128) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 64 (+-64) | 128 → 64 (+-64) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 0 (+-128) | 128 → 64 (+-64) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 0 (+-128) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 0 (+-128) | 128 → 128 (+0) | 128 → 128 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 0 (+-128) | 128 → 128 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 0 (+-128) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 64 (+-64) | 128 → 128 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 64 → 0 (+-64) | 128 → 0 (+-128) | 128 → 128 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 0 (+-128) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 128 (+0) | 128 → 128 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 57 → 57 (+0) | 57 → 57 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 0 (+-128) | 128 → 128 (+0) |

### channel-eye link leg: T-01, columns 13–24 of 25

| Corner | `t01_bit_err_ph10` (count) | `t01_bit_err_ph11` (count) | `t01_bit_err_ph12` (count) | `t01_bit_err_ph13` (count) | `t01_bit_err_ph14` (count) | `t01_bit_err_ph15` (count) | `t01_bit_err_ph16` (count) | `t01_bit_err_ph17` (count) | `t01_bit_err_ph18` (count) | `t01_bit_err_ph19` (count) | `t01_bit_errors` (count) | `t01_open_phases` (count) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 128 → 0 (+-128) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 11 (+2) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 128 → 0 (+-128) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 11 (+2) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 7 (+1) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 8 (+2) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 64 → 0 (+-64) | 128 → 0 (+-128) | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 10 → 12 (+2) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 64 → 0 (+-64) | 128 → 0 (+-128) | 128 → 0 (+-128) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 10 → 13 (+3) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0 → 0 (+0) | 128 → 0 (+-128) | 128 → 0 (+-128) | 128 → 0 (+-128) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 11 → 14 (+3) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 128 → 0 (+-128) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 11 (+2) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 7 (+1) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 8 (+2) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 5 → 6 (+1) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 7 (+1) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 8 (+2) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 128 → 64 (+-64) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 10 (+1) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 128 → 0 (+-128) | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 11 (+2) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 7 (+1) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 8 (+2) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 128 → 64 (+-64) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 128 → 0 (+-128) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 11 (+2) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 128 → 0 (+-128) | 128 → 0 (+-128) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 9 → 12 (+3) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 8 → 10 (+2) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 6 → 7 (+1) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 8 (+1) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 128 → 128 (+0) | 0 → 0 (+0) | 7 → 9 (+2) |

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
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.015081 → 0.016382 (+0.0013014) | 0.017332 → 0.017611 (+0.0002782) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014685 → 0.015955 (+0.0012699) | 0.017332 → 0.017611 (+0.00027813) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014536 → 0.015879 (+0.0013426) | 0.017333 → 0.017736 (+0.00040336) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.014088 → 0.015425 (+0.0013363) | 0.016009 → 0.016422 (+0.00041284) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013626 → 0.015279 (+0.001653) | 0.016009 → 0.016422 (+0.00041316) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013508 → 0.015223 (+0.0017149) | 0.016001 → 0.016547 (+0.0005453) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.012087 → 0.01446 (+0.0023734) | 0.013048 → 0.014208 (+0.0011601) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011955 → 0.014309 (+0.0023542) | 0.013048 → 0.014208 (+0.0011601) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011724 → 0.014114 (+0.0023904) | 0.013041 → 0.014221 (+0.0011802) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013552 → 0.016732 (+0.0031793) | 0.01573 → 0.017716 (+0.0019861) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012908 → 0.01624 (+0.0033322) | 0.01573 → 0.017716 (+0.0019861) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012775 → 0.016073 (+0.0032976) | 0.01573 → 0.017721 (+0.0019905) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012523 → 0.015747 (+0.0032239) | 0.014017 → 0.015969 (+0.0019521) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01208 → 0.015152 (+0.0030723) | 0.014017 → 0.015969 (+0.0019521) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011837 → 0.014907 (+0.0030699) | 0.014017 → 0.015991 (+0.0019738) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010622 → 0.013752 (+0.0031304) | 0.011422 → 0.013234 (+0.0018126) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010459 → 0.013474 (+0.0030156) | 0.011422 → 0.013234 (+0.0018126) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010171 → 0.013146 (+0.0029754) | 0.011419 → 0.013237 (+0.0018182) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011501 → 0.015365 (+0.0038639) | 0.012937 → 0.015729 (+0.0027922) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010991 → 0.014492 (+0.0035003) | 0.01296 → 0.015729 (+0.0027684) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010905 → 0.014224 (+0.0033192) | 0.01296 → 0.015741 (+0.0027805) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010712 → 0.014305 (+0.0035928) | 0.011969 → 0.014114 (+0.0021452) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010447 → 0.013635 (+0.0031874) | 0.011983 → 0.014114 (+0.0021317) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010255 → 0.013508 (+0.003253) | 0.011983 → 0.014121 (+0.0021383) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0091259 → 0.012461 (+0.0033354) | 0.010072 → 0.011978 (+0.0019064) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0090663 → 0.012192 (+0.0031259) | 0.010072 → 0.011978 (+0.0019063) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0089341 → 0.011871 (+0.0029374) | 0.010073 → 0.011987 (+0.0019138) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.01446 → 0.016126 (+0.0016662) | 0.017033 → 0.017752 (+0.00071891) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013909 → 0.015314 (+0.0014053) | 0.017033 → 0.017752 (+0.00071867) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013818 → 0.015279 (+0.0014604) | 0.017033 → 0.017663 (+0.00062997) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.013433 → 0.014784 (+0.0013516) | 0.015244 → 0.015833 (+0.00058952) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01319 → 0.014281 (+0.001091) | 0.015244 → 0.015834 (+0.00059005) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01314 → 0.014287 (+0.0011467) | 0.015237 → 0.015736 (+0.0004983) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.01272 → 0.013475 (+0.00075463) | 0.013423 → 0.013551 (+0.00012841) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012601 → 0.013296 (+0.00069489) | 0.013423 → 0.013554 (+0.00013117) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012456 → 0.013259 (+0.00080346) | 0.013423 → 0.013503 (+8.033e-5) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.014885 → 0.016345 (+0.0014601) | 0.016614 → 0.017103 (+0.0004884) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014176 → 0.015989 (+0.0018138) | 0.016614 → 0.017105 (+0.00049033) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014102 → 0.015972 (+0.0018702) | 0.016607 → 0.01717 (+0.00056212) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.013937 → 0.01541 (+0.0014727) | 0.015002 → 0.015913 (+0.00091005) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013436 → 0.015184 (+0.0017477) | 0.015002 → 0.015916 (+0.00091381) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013321 → 0.015138 (+0.0018177) | 0.014996 → 0.016037 (+0.0010406) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.012329 → 0.014272 (+0.0019431) | 0.012952 → 0.014055 (+0.0011028) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011935 → 0.014201 (+0.0022653) | 0.012952 → 0.014055 (+0.0011028) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011734 → 0.014152 (+0.0024179) | 0.012945 → 0.014091 (+0.0011456) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.013123 → 0.016618 (+0.0034955) | 0.014334 → 0.016509 (+0.0021748) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012655 → 0.015999 (+0.0033434) | 0.014334 → 0.016509 (+0.0021748) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012516 → 0.015827 (+0.0033109) | 0.01434 → 0.016505 (+0.0021651) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.012429 → 0.015716 (+0.0032866) | 0.013025 → 0.015178 (+0.0021527) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01199 → 0.015165 (+0.0031756) | 0.013025 → 0.015178 (+0.0021527) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011807 → 0.014952 (+0.0031451) | 0.013023 → 0.0152 (+0.0021774) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.010887 → 0.013908 (+0.0030215) | 0.011426 → 0.013277 (+0.0018507) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010514 → 0.013706 (+0.0031914) | 0.011426 → 0.013277 (+0.0018507) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01039 → 0.013545 (+0.0031542) | 0.011422 → 0.013278 (+0.0018561) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.013689 → 0.016845 (+0.0031565) | 0.016726 → 0.018014 (+0.0012879) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013011 → 0.016391 (+0.0033807) | 0.016726 → 0.018014 (+0.0012879) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012869 → 0.016195 (+0.0033264) | 0.016719 → 0.018028 (+0.0013094) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.012362 → 0.015497 (+0.0031344) | 0.01463 → 0.016317 (+0.0016877) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011944 → 0.015136 (+0.0031915) | 0.01463 → 0.016317 (+0.0016877) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0116 → 0.014975 (+0.0033754) | 0.01463 → 0.016324 (+0.0016935) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.009858 → 0.013144 (+0.0032858) | 0.010889 → 0.012759 (+0.0018706) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0098323 → 0.013058 (+0.0032258) | 0.010889 → 0.012759 (+0.0018706) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0096743 → 0.012752 (+0.0030782) | 0.010884 → 0.012774 (+0.0018902) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.011138 → 0.015103 (+0.0039645) | 0.013817 → 0.016392 (+0.0025753) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010938 → 0.014369 (+0.0034313) | 0.013859 → 0.016392 (+0.0025334) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010796 → 0.014241 (+0.003445) | 0.013859 → 0.016408 (+0.0025492) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.010406 → 0.013858 (+0.0034524) | 0.012349 → 0.01447 (+0.002121) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0099857 → 0.013493 (+0.0035069) | 0.01236 → 0.01447 (+0.0021101) | 0 → 0 (+0) | 0 → 0 (+0) | 0.009628 → 0.013217 (+0.003589) | 0.01236 → 0.01448 (+0.0021201) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.0083841 → 0.011709 (+0.003325) | 0.0096071 → 0.011341 (+0.0017337) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0083315 → 0.011629 (+0.0032973) | 0.0096071 → 0.011341 (+0.0017337) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0080318 → 0.011313 (+0.0032808) | 0.0096076 → 0.011354 (+0.0017468) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.0095285 → 0.013157 (+0.0036287) | 0.011737 → 0.014076 (+0.0023392) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0088238 → 0.012588 (+0.0037637) | 0.011737 → 0.014079 (+0.0023424) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0087985 → 0.012445 (+0.0036466) | 0.011738 → 0.014073 (+0.0023352) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.0085801 → 0.012196 (+0.0036161) | 0.010609 → 0.012898 (+0.002289) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0084606 → 0.01194 (+0.0034799) | 0.010609 → 0.012898 (+0.002289) | 0 → 0 (+0) | 0 → 0 (+0) | 0.00832 → 0.011748 (+0.0034277) | 0.01061 → 0.012906 (+0.002296) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0070447 → 0.010355 (+0.0033108) | 0.0082724 → 0.010302 (+0.0020298) | 0 → 0 (+0) | 0 → 0 (+0) | 0.007031 → 0.01032 (+0.0032891) | 0.0082727 → 0.010302 (+0.0020295) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0069293 → 0.010161 (+0.0032316) | 0.0082727 → 0.010317 (+0.0020446) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.015445 → 0.017337 (+0.0018924) | 0.015617 → 0.015867 (+0.00025007) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014985 → 0.01708 (+0.0020951) | 0.015617 → 0.015867 (+0.00025007) | 0 → 0 (+0) | 0 → 0 (+0) | 0.014851 → 0.017028 (+0.0021767) | 0.015617 → 0.016016 (+0.00039872) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.014407 → 0.016521 (+0.0021138) | 0.014475 → 0.014706 (+0.0002309) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013941 → 0.01633 (+0.0023887) | 0.014475 → 0.014706 (+0.0002309) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01363 → 0.016313 (+0.0026825) | 0.014467 → 0.014834 (+0.0003671) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.012081 → 0.015193 (+0.0031119) | 0.01173 → 0.012653 (+0.00092249) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012 → 0.015106 (+0.003106) | 0.01173 → 0.012653 (+0.00092249) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011825 → 0.014986 (+0.0031605) | 0.011723 → 0.012657 (+0.00093403) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013483 → 0.017076 (+0.0035929) | 0.01441 → 0.016151 (+0.0017404) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012657 → 0.016535 (+0.0038787) | 0.01441 → 0.016151 (+0.0017404) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012446 → 0.016412 (+0.0039653) | 0.014404 → 0.016161 (+0.0017577) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012236 → 0.016027 (+0.0037905) | 0.012982 → 0.014644 (+0.0016623) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011986 → 0.015609 (+0.0036234) | 0.012982 → 0.014644 (+0.0016623) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011807 → 0.015364 (+0.0035577) | 0.012982 → 0.014657 (+0.0016751) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010565 → 0.01405 (+0.0034844) | 0.010318 → 0.011915 (+0.0015973) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010488 → 0.013905 (+0.0034173) | 0.010318 → 0.011915 (+0.0015973) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010302 → 0.013611 (+0.003309) | 0.010314 → 0.011924 (+0.0016097) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011478 → 0.015298 (+0.0038203) | 0.011926 → 0.014495 (+0.0025694) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010736 → 0.01472 (+0.0039843) | 0.012015 → 0.014495 (+0.0024802) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010501 → 0.014523 (+0.0040216) | 0.012015 → 0.014511 (+0.0024955) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010387 → 0.014416 (+0.0040291) | 0.01103 → 0.013076 (+0.0020454) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010183 → 0.01389 (+0.0037072) | 0.01103 → 0.013076 (+0.0020454) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010082 → 0.013583 (+0.0035011) | 0.011021 → 0.013085 (+0.0020639) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0091568 → 0.0127 (+0.0035434) | 0.0089846 → 0.01074 (+0.0017557) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0090312 → 0.012576 (+0.0035444) | 0.0089846 → 0.01074 (+0.0017558) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0087549 → 0.012303 (+0.0035483) | 0.0089858 → 0.010754 (+0.0017682) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.014404 → 0.015569 (+0.0011647) | 0.018963 → 0.019514 (+0.00055078) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013969 → 0.015004 (+0.0010353) | 0.018963 → 0.019519 (+0.00055552) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013922 → 0.014902 (+0.00097984) | 0.018956 → 0.019596 (+0.00064) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.013544 → 0.014512 (+0.00096726) | 0.017453 → 0.018171 (+0.00071811) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01328 → 0.01418 (+0.00090057) | 0.017453 → 0.018175 (+0.00072139) | 0 → 0 (+0) | 0 → 0 (+0) | 0.013143 → 0.014088 (+0.00094446) | 0.017446 → 0.018257 (+0.00081145) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.011956 → 0.013447 (+0.0014914) | 0.014359 → 0.015774 (+0.001415) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011724 → 0.01334 (+0.0016158) | 0.014359 → 0.015774 (+0.001415) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011445 → 0.013279 (+0.0018344) | 0.014352 → 0.015801 (+0.0014486) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013601 → 0.016252 (+0.0026506) | 0.016973 → 0.019237 (+0.0022633) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01299 → 0.01556 (+0.00257) | 0.016973 → 0.019237 (+0.0022633) | 0 → 0 (+0) | 0 → 0 (+0) | 0.012805 → 0.015504 (+0.0026984) | 0.016974 → 0.01924 (+0.0022661) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012632 → 0.015191 (+0.002559) | 0.015109 → 0.01751 (+0.0024005) | 0 → 0 (+0) | 0 → 0 (+0) | 0.01192 → 0.014745 (+0.0028256) | 0.015109 → 0.01751 (+0.0024005) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011609 → 0.014616 (+0.0030069) | 0.015106 → 0.017525 (+0.002419) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010586 → 0.013318 (+0.0027313) | 0.012548 → 0.014641 (+0.0020927) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010266 → 0.013031 (+0.002765) | 0.012548 → 0.014641 (+0.0020927) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0098863 → 0.012846 (+0.0029594) | 0.012544 → 0.014645 (+0.002101) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011743 → 0.015185 (+0.0034417) | 0.014021 → 0.016869 (+0.0028483) | 0 → 0 (+0) | 0 → 0 (+0) | 0.011059 → 0.014406 (+0.0033473) | 0.014021 → 0.016869 (+0.0028483) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010853 → 0.014277 (+0.0034242) | 0.01401 → 0.016878 (+0.0028678) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010922 → 0.014028 (+0.0031065) | 0.0128 → 0.015424 (+0.0026237) | 0 → 0 (+0) | 0 → 0 (+0) | 0.010194 → 0.013566 (+0.0033726) | 0.0128 → 0.015424 (+0.0026237) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0099598 → 0.013366 (+0.0034062) | 0.012786 → 0.015437 (+0.0026518) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0092319 → 0.012123 (+0.0028908) | 0.011182 → 0.01326 (+0.0020785) | 0 → 0 (+0) | 0 → 0 (+0) | 0.0090522 → 0.011846 (+0.002794) | 0.011182 → 0.01326 (+0.0020785) | 0 → 0 (+0) | 0 → 0 (+0) | 0.008812 → 0.011663 (+0.0028507) | 0.011182 → 0.013264 (+0.0020814) | 0 → 0 (+0) | 0 → 0 (+0) |

### channel-eye link leg: T-09, columns 13–16 of 16

| Corner | `t09_over_cb` (ratio) | `t09_under_cb` (ratio) | `t09_longest_over_cb` (s) | `t09_longest_under_cb` (s) |
|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.015081 → 0.016417 (+0.0013361) | 0.017333 → 0.017715 (+0.00038198) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.014088 → 0.015458 (+0.0013697) | 0.016001 → 0.016537 (+0.00053545) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.012087 → 0.014518 (+0.0024313) | 0.013041 → 0.014218 (+0.0011772) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013552 → 0.01675 (+0.0031978) | 0.01573 → 0.017718 (+0.0019882) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012523 → 0.015765 (+0.0032425) | 0.014017 → 0.015989 (+0.0019716) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010622 → 0.013781 (+0.0031589) | 0.011419 → 0.013236 (+0.0018172) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011501 → 0.01538 (+0.0038784) | 0.01293 → 0.015741 (+0.0028109) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010712 → 0.014318 (+0.0036067) | 0.011954 → 0.01412 (+0.0021663) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0091259 → 0.012482 (+0.0033556) | 0.010073 → 0.011986 (+0.0019133) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.01446 → 0.016214 (+0.0017547) | 0.017033 → 0.017663 (+0.00062988) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.013433 → 0.014879 (+0.0014468) | 0.015237 → 0.015733 (+0.00049541) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.01272 → 0.013615 (+0.00089493) | 0.013423 → 0.013486 (+6.346e-5) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.014885 → 0.016369 (+0.0014839) | 0.016607 → 0.017155 (+0.00054751) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.013937 → 0.01544 (+0.0015021) | 0.014996 → 0.016023 (+0.0010271) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.012329 → 0.014331 (+0.0020018) | 0.012945 → 0.014087 (+0.0011414) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.013123 → 0.016633 (+0.0035099) | 0.01434 → 0.016506 (+0.0021655) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.012429 → 0.015732 (+0.0033025) | 0.013023 → 0.015198 (+0.0021753) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.010887 → 0.013937 (+0.0030503) | 0.011422 → 0.013276 (+0.001854) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.013689 → 0.016872 (+0.0031838) | 0.016719 → 0.018025 (+0.0013066) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.012362 → 0.015524 (+0.0031615) | 0.01463 → 0.016321 (+0.0016913) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.009858 → 0.013181 (+0.0033231) | 0.010884 → 0.012773 (+0.0018898) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.011138 → 0.015122 (+0.0039834) | 0.013801 → 0.016408 (+0.0026067) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.010406 → 0.013878 (+0.0034722) | 0.012339 → 0.01448 (+0.0021408) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.0083841 → 0.011732 (+0.0033476) | 0.0096076 → 0.011354 (+0.0017467) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.0095285 → 0.013173 (+0.0036443) | 0.011738 → 0.014036 (+0.0022985) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.0085801 → 0.012212 (+0.0036317) | 0.01061 → 0.012905 (+0.0022957) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0070447 → 0.010372 (+0.0033276) | 0.0082685 → 0.010317 (+0.0020488) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.015445 → 0.017401 (+0.0019557) | 0.015617 → 0.016004 (+0.00038654) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.014407 → 0.016586 (+0.002179) | 0.014467 → 0.014829 (+0.00036192) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.012081 → 0.01529 (+0.0032085) | 0.011723 → 0.012655 (+0.00093239) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013483 → 0.017102 (+0.0036191) | 0.014404 → 0.016159 (+0.0017551) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012236 → 0.016058 (+0.0038212) | 0.012982 → 0.014656 (+0.0016734) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010565 → 0.01409 (+0.0035249) | 0.010314 → 0.011923 (+0.001609) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011478 → 0.015319 (+0.0038406) | 0.011929 → 0.01451 (+0.0025819) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010387 → 0.014436 (+0.0040495) | 0.011021 → 0.013084 (+0.0020635) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0091568 → 0.012726 (+0.0035687) | 0.0089858 → 0.010754 (+0.0017679) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.014404 → 0.015579 (+0.0011756) | 0.018956 → 0.019572 (+0.00061623) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.013544 → 0.014517 (+0.0009729) | 0.017446 → 0.018238 (+0.00079182) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.011956 → 0.01347 (+0.0015143) | 0.014352 → 0.015795 (+0.0014424) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.013601 → 0.016264 (+0.0026631) | 0.016974 → 0.01924 (+0.0022661) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012632 → 0.0152 (+0.0025679) | 0.015106 → 0.017524 (+0.0024181) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.010586 → 0.013332 (+0.0027457) | 0.012544 → 0.014645 (+0.002101) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.011743 → 0.015199 (+0.0034561) | 0.01401 → 0.016878 (+0.0028678) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.010922 → 0.014039 (+0.0031174) | 0.012786 → 0.015437 (+0.002652) | 0 → 0 (+0) | 0 → 0 (+0) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0092319 → 0.012137 (+0.0029053) | 0.011182 → 0.013263 (+0.0020807) | 0 → 0 (+0) | 0 → 0 (+0) |

### channel-eye link leg: T-15

| Corner | `t15_ar_bf_long` (s) | `t15_ar_bf_short` (s) | `t15_af_br_long` (s) | `t15_af_br_short` (s) |
|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | -5.8764e-13 → 5.1023e-12 (+5.69e-12) | -1.2245e-12 → 4.1832e-12 (+5.4077e-12) | 5.3756e-13 → -5.1736e-12 (+-5.7112e-12) | 1.2245e-12 → -4.1836e-12 (+-5.4081e-12) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 7.9178e-13 → 6.9789e-12 (+6.1871e-12) | 9.7597e-15 → 5.8534e-12 (+5.8436e-12) | -8.5262e-13 → -7.0653e-12 (+-6.2127e-12) | -9.7501e-15 → -5.8539e-12 (+-5.8441e-12) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 8.7553e-13 → 6.0015e-12 (+5.1259e-12) | -4.6312e-14 → 4.6484e-12 (+4.6947e-12) | -9.4078e-13 → -6.0983e-12 (+-5.1575e-12) | 4.632e-14 → -4.649e-12 (+-4.6953e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | -9.0498e-13 → 5.6607e-12 (+6.5656e-12) | -1.3353e-12 → 4.9992e-12 (+6.3345e-12) | 8.711e-13 → -5.7125e-12 (+-6.5836e-12) | 1.3353e-12 → -4.9994e-12 (+-6.3347e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 1.2319e-12 → 7.118e-12 (+5.8861e-12) | 7.0973e-13 → 6.2962e-12 (+5.5865e-12) | -1.2729e-12 → -7.1819e-12 (+-5.909e-12) | -7.0973e-13 → -6.2965e-12 (+-5.5868e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 2.5655e-12 → 6.7581e-12 (+4.1926e-12) | 1.9375e-12 → 5.7638e-12 (+3.8263e-12) | -2.6095e-12 → -6.8298e-12 (+-4.2202e-12) | -1.9375e-12 → -5.764e-12 (+-3.8265e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | -9.6514e-13 → 3.7339e-12 (+4.699e-12) | -1.2271e-12 → 3.2993e-12 (+4.5264e-12) | 9.4424e-13 → -3.768e-12 (+-4.7122e-12) | 1.2271e-12 → -3.2994e-12 (+-4.5265e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 1.4721e-12 → 6.4156e-12 (+4.9435e-12) | 1.1562e-12 → 5.8494e-12 (+4.6933e-12) | -1.4969e-12 → -6.4596e-12 (+-4.9627e-12) | -1.1562e-12 → -5.8495e-12 (+-4.6933e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 3.6444e-12 → 7.6721e-12 (+4.0277e-12) | 3.2466e-12 → 6.9679e-12 (+3.7213e-12) | -3.6725e-12 → -7.723e-12 (+-4.0505e-12) | -3.2465e-12 → -6.968e-12 (+-3.7215e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.0998e-12 → 1.3193e-11 (+9.0929e-12) | 3.3667e-12 → 1.2145e-11 (+8.7781e-12) | -4.1572e-12 → -1.3274e-11 (+-9.1164e-12) | -3.3666e-12 → -1.2145e-11 (+-8.7788e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 6.1796e-12 → 1.5632e-11 (+9.4525e-12) | 5.2652e-12 → 1.4314e-11 (+9.049e-12) | -6.2506e-12 → -1.5732e-11 (+-9.4819e-12) | -5.2652e-12 → -1.4315e-11 (+-9.0498e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 6.4665e-12 → 1.4361e-11 (+7.8949e-12) | 5.3185e-12 → 1.271e-11 (+7.3916e-12) | -6.5532e-12 → -1.4485e-11 (+-7.9314e-12) | -5.3185e-12 → -1.2711e-11 (+-7.3927e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 7.1716e-12 → 1.3692e-11 (+6.5207e-12) | 6.6624e-12 → 1.2958e-11 (+6.2959e-12) | -7.2118e-12 → -1.375e-11 (+-6.5379e-12) | -6.6624e-12 → -1.2959e-11 (+-6.2962e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 8.1907e-12 → 1.5231e-11 (+7.0408e-12) | 7.5297e-12 → 1.4295e-11 (+6.7652e-12) | -8.2424e-12 → -1.5304e-11 (+-7.0613e-12) | -7.5297e-12 → -1.4295e-11 (+-6.7655e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 7.9796e-12 → 1.4403e-11 (+6.4236e-12) | 7.1305e-12 → 1.3177e-11 (+6.0467e-12) | -8.044e-12 → -1.4496e-11 (+-6.4515e-12) | -7.1304e-12 → -1.3178e-11 (+-6.0474e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 6.0129e-12 → 1.3661e-11 (+7.6484e-12) | 5.6468e-12 → 1.3114e-11 (+7.4669e-12) | -6.0419e-12 → -1.3704e-11 (+-7.6624e-12) | -5.6472e-12 → -1.3114e-11 (+-7.4666e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 8.8907e-12 → 1.5116e-11 (+6.2254e-12) | 8.4244e-12 → 1.4399e-11 (+5.9741e-12) | -8.9287e-12 → -1.5172e-11 (+-6.2434e-12) | -8.4245e-12 → -1.4399e-11 (+-5.9742e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 9.6483e-12 → 1.4421e-11 (+4.7726e-12) | 9.0288e-12 → 1.3476e-11 (+4.4468e-12) | -9.6957e-12 → -1.4493e-11 (+-4.7969e-12) | -9.0289e-12 → -1.3476e-11 (+-4.447e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | -8.7069e-12 → -3.7782e-12 (+4.9288e-12) | -9.2063e-12 → -4.5595e-12 (+4.6468e-12) | 8.6678e-12 → 3.7174e-12 (+-4.9504e-12) | 9.2063e-12 → 4.5592e-12 (+-4.6471e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | -6.8423e-12 → -2.3992e-12 (+4.4431e-12) | -7.43e-12 → -3.3246e-12 (+4.1053e-12) | 6.7963e-12 → 2.3282e-12 (+-4.4681e-12) | 7.4299e-12 → 3.3244e-12 (+-4.1056e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | -4.9325e-12 → -2.2919e-12 (+2.6406e-12) | -5.474e-12 → -3.2214e-12 (+2.2526e-12) | 4.9073e-12 → 2.241e-12 (+-2.6663e-12) | 5.4739e-12 → 3.2211e-12 (+-2.2527e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | -7.5869e-12 → -4.9479e-12 (+2.639e-12) | -7.8575e-12 → -5.4751e-12 (+2.3824e-12) | 7.5656e-12 → 4.9066e-12 (+-2.659e-12) | 7.8573e-12 → 5.475e-12 (+-2.3823e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | -5.6367e-12 → -3.045e-12 (+2.5917e-12) | -5.9789e-12 → -3.6253e-12 (+2.3536e-12) | 5.6103e-12 → 2.9966e-12 (+-2.6136e-12) | 5.9788e-12 → 3.6251e-12 (+-2.3536e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | -4.0063e-12 → -1.5006e-12 (+2.5057e-12) | -4.3031e-12 → -2.1124e-12 (+2.1907e-12) | 3.9931e-12 → 1.468e-12 (+-2.5252e-12) | 4.3031e-12 → 2.1123e-12 (+-2.1908e-12) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | -5.0544e-12 → -4.0896e-12 (+9.648e-13) | -5.2438e-12 → -4.4219e-12 (+8.2196e-13) | 5.0393e-12 → 4.0634e-12 (+-9.76e-13) | 5.2438e-12 → 4.4218e-12 (+-8.2204e-13) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | -3.5215e-12 → -2.3631e-12 (+1.1584e-12) | -3.7523e-12 → -2.7521e-12 (+1.0002e-12) | 3.5035e-12 → 2.333e-12 (+-1.1705e-12) | 3.7522e-12 → 2.7519e-12 (+-1.0003e-12) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | -2.4524e-12 → -1.0156e-12 (+1.4367e-12) | -2.6482e-12 → -1.4135e-12 (+1.2348e-12) | 2.4443e-12 → 9.9503e-13 (+-1.4493e-12) | 2.6483e-12 → 1.4135e-12 (+-1.2348e-12) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | -3.6535e-12 → -8.7622e-13 (+2.7772e-12) | -4.2693e-12 → -1.768e-12 (+2.5013e-12) | 3.605e-12 → 8.0737e-13 (+-2.7976e-12) | 4.2693e-12 → 1.7676e-12 (+-2.5017e-12) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | -1.4795e-12 → 1.965e-12 (+3.4445e-12) | -2.2296e-12 → 8.8633e-13 (+3.1159e-12) | 1.4215e-12 → -2.0474e-12 (+-3.4688e-12) | 2.2296e-12 → -8.8673e-13 (+-3.1163e-12) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | -7.2568e-13 → 2.2009e-12 (+2.9266e-12) | -1.5471e-12 → 9.6763e-13 (+2.5147e-12) | 6.7426e-13 → -2.2821e-12 (+-2.9564e-12) | 1.5471e-12 → -9.6807e-13 (+-2.5151e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | -2.7164e-12 → 2.4917e-12 (+5.2081e-12) | -3.1298e-12 → 1.854e-12 (+4.9839e-12) | 2.6837e-12 → -2.5417e-12 (+-5.2254e-12) | 3.1299e-12 → -1.8542e-12 (+-4.9841e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 2.337e-13 → 4.4557e-12 (+4.222e-12) | -2.7727e-13 → 3.6702e-12 (+3.9475e-12) | -2.736e-13 → -4.5165e-12 (+-4.2429e-12) | 2.7725e-13 → -3.6704e-12 (+-3.9477e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 1.9624e-12 → 4.5185e-12 (+2.5561e-12) | 1.3956e-12 → 3.6092e-12 (+2.2136e-12) | -1.9978e-12 → -4.5783e-12 (+-2.5806e-12) | -1.3957e-12 → -3.6094e-12 (+-2.2138e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | -4.493e-12 → -1.7752e-14 (+4.4752e-12) | -4.7115e-12 → -4.4916e-13 (+4.2624e-12) | 4.4764e-12 → -1.6004e-14 (+-4.4924e-12) | 4.7115e-12 → 4.491e-13 (+-4.2624e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | -1.1302e-12 → 3.6874e-12 (+4.8176e-12) | -1.4255e-12 → 3.1438e-12 (+4.5693e-12) | 1.1075e-12 → -3.7297e-12 (+-4.8372e-12) | 1.4255e-12 → -3.1439e-12 (+-4.5694e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 2.64e-12 → 5.9497e-12 (+3.3097e-12) | 2.2836e-12 → 5.3021e-12 (+3.0185e-12) | -2.6615e-12 → -5.9921e-12 (+-3.3306e-12) | -2.2837e-12 → -5.3023e-12 (+-3.0186e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 1.5407e-12 → 9.9583e-12 (+8.4176e-12) | 8.8275e-13 → 9.0271e-12 (+8.1444e-12) | -1.5925e-12 → -1.0031e-11 (+-8.4383e-12) | -8.8276e-13 → -9.0276e-12 (+-8.1448e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 2.1779e-12 → 1.0804e-11 (+8.6256e-12) | 1.3616e-12 → 9.6385e-12 (+8.2769e-12) | -2.2416e-12 → -1.0893e-11 (+-8.6516e-12) | -1.3616e-12 → -9.6391e-12 (+-8.2775e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 1.8147e-12 → 8.7438e-12 (+6.9291e-12) | 8.2378e-13 → 7.2951e-12 (+6.4713e-12) | -1.8888e-12 → -8.8516e-12 (+-6.9628e-12) | -8.2378e-13 → -7.2957e-12 (+-6.4719e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 9.9129e-13 → 7.9112e-12 (+6.92e-12) | 5.5719e-13 → 7.2339e-12 (+6.6767e-12) | -1.0256e-12 → -7.9644e-12 (+-6.9388e-12) | -5.5719e-13 → -7.2341e-12 (+-6.6769e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 2.0131e-12 → 8.6571e-12 (+6.644e-12) | 1.4769e-12 → 7.8071e-12 (+6.3301e-12) | -2.0551e-12 → -8.7234e-12 (+-6.6683e-12) | -1.4769e-12 → -7.8073e-12 (+-6.3304e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 2.5673e-12 → 7.9235e-12 (+5.3562e-12) | 1.8943e-12 → 6.8634e-12 (+4.9691e-12) | -2.618e-12 → -8.003e-12 (+-5.385e-12) | -1.8943e-12 → -6.8638e-12 (+-4.9694e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 1.916e-12 → 6.703e-12 (+4.7871e-12) | 1.641e-12 → 6.2221e-12 (+4.5811e-12) | -1.9377e-12 → -6.7408e-12 (+-4.8032e-12) | -1.641e-12 → -6.2222e-12 (+-4.5812e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 3.4493e-12 → 8.2105e-12 (+4.7612e-12) | 3.0863e-12 → 7.6313e-12 (+4.545e-12) | -3.4773e-12 → -8.2558e-12 (+-4.7785e-12) | -3.0865e-12 → -7.6315e-12 (+-4.545e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 4.2305e-12 → 8.3426e-12 (+4.112e-12) | 3.7948e-12 → 7.586e-12 (+3.7911e-12) | -4.2634e-12 → -8.3997e-12 (+-4.1363e-12) | -3.7947e-12 → -7.5862e-12 (+-3.7915e-12) |

### channel-eye link leg: T-16

| Corner | `t16_dr_cr_long` (s) | `t16_dr_cr_short` (s) | `t16_dr_cf_long` (s) | `t16_dr_cf_short` (s) | `t16_df_cr_long` (s) | `t16_df_cr_short` (s) | `t16_df_cf_long` (s) | `t16_df_cf_short` (s) |
|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.9942e-10 → 5.0193e-10 (+2.508e-12) | 4.9942e-10 → 5.0193e-10 (+2.505e-12) | 4.9942e-10 → 5.0193e-10 (+2.51e-12) | 4.9942e-10 → 5.0193e-10 (+2.505e-12) | 5.0015e-10 → 4.9702e-10 (+-3.124e-12) | 5.0065e-10 → 4.9775e-10 (+-2.904e-12) | 4.9996e-10 → 4.9676e-10 (+-3.201e-12) | 5.0065e-10 → 4.9775e-10 (+-2.903e-12) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 5e-10 → 5.0273e-10 (+2.73e-12) | 5e-10 → 5.0273e-10 (+2.726e-12) | 5e-10 → 5.0274e-10 (+2.733e-12) | 5e-10 → 5.0273e-10 (+2.726e-12) | 4.9938e-10 → 4.9599e-10 (+-3.387e-12) | 4.9999e-10 → 4.9688e-10 (+-3.118e-12) | 4.9915e-10 → 4.9567e-10 (+-3.48e-12) | 4.9999e-10 → 4.9688e-10 (+-3.118e-12) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.9998e-10 → 5.0213e-10 (+2.149e-12) | 4.9998e-10 → 5.0212e-10 (+2.145e-12) | 4.9998e-10 → 5.0213e-10 (+2.151e-12) | 4.9998e-10 → 5.0212e-10 (+2.145e-12) | 4.9928e-10 → 4.9639e-10 (+-2.89e-12) | 5.0003e-10 → 4.9747e-10 (+-2.551e-12) | 4.9904e-10 → 4.9603e-10 (+-3.005e-12) | 5.0003e-10 → 4.9747e-10 (+-2.55e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 4.9942e-10 → 5.0222e-10 (+2.803e-12) | 4.9942e-10 → 5.0222e-10 (+2.802e-12) | 4.9942e-10 → 5.0223e-10 (+2.805e-12) | 4.9942e-10 → 5.0222e-10 (+2.802e-12) | 5.0042e-10 → 4.967e-10 (+-3.713e-12) | 5.0076e-10 → 4.9723e-10 (+-3.533e-12) | 5.0029e-10 → 4.9652e-10 (+-3.778e-12) | 5.0076e-10 → 4.9723e-10 (+-3.533e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.0032e-10 → 5.0292e-10 (+2.598e-12) | 5.0033e-10 → 5.0292e-10 (+2.593e-12) | 5.0032e-10 → 5.0292e-10 (+2.6e-12) | 5.0033e-10 → 5.0292e-10 (+2.593e-12) | 4.992e-10 → 4.9598e-10 (+-3.226e-12) | 4.9962e-10 → 4.9662e-10 (+-2.993e-12) | 4.9905e-10 → 4.9574e-10 (+-3.309e-12) | 4.9962e-10 → 4.9662e-10 (+-2.993e-12) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.0091e-10 → 5.0271e-10 (+1.797e-12) | 5.0091e-10 → 5.027e-10 (+1.793e-12) | 5.0091e-10 → 5.0271e-10 (+1.799e-12) | 5.0091e-10 → 5.027e-10 (+1.793e-12) | 4.9847e-10 → 4.9615e-10 (+-2.32e-12) | 4.9897e-10 → 4.9694e-10 (+-2.034e-12) | 4.983e-10 → 4.9588e-10 (+-2.421e-12) | 4.9897e-10 → 4.9694e-10 (+-2.034e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 4.9943e-10 → 5.0146e-10 (+2.038e-12) | 4.9943e-10 → 5.0146e-10 (+2.037e-12) | 4.9943e-10 → 5.0147e-10 (+2.038e-12) | 4.9943e-10 → 5.0146e-10 (+2.037e-12) | 5.0045e-10 → 4.9782e-10 (+-2.625e-12) | 5.0065e-10 → 4.9816e-10 (+-2.491e-12) | 5.0037e-10 → 4.977e-10 (+-2.674e-12) | 5.0065e-10 → 4.9816e-10 (+-2.491e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 5.0055e-10 → 5.0268e-10 (+2.136e-12) | 5.0055e-10 → 5.0268e-10 (+2.133e-12) | 5.0055e-10 → 5.0268e-10 (+2.137e-12) | 5.0055e-10 → 5.0268e-10 (+2.133e-12) | 4.9914e-10 → 4.9639e-10 (+-2.755e-12) | 4.9939e-10 → 4.9683e-10 (+-2.561e-12) | 4.9905e-10 → 4.9623e-10 (+-2.824e-12) | 4.9939e-10 → 4.9683e-10 (+-2.561e-12) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 5.015e-10 → 5.0327e-10 (+1.77e-12) | 5.015e-10 → 5.0327e-10 (+1.765e-12) | 5.015e-10 → 5.0327e-10 (+1.772e-12) | 5.015e-10 → 5.0327e-10 (+1.765e-12) | 4.9793e-10 → 4.9574e-10 (+-2.194e-12) | 4.9825e-10 → 4.963e-10 (+-1.957e-12) | 4.9782e-10 → 4.9555e-10 (+-2.278e-12) | 4.9825e-10 → 4.963e-10 (+-1.957e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 5.0163e-10 → 5.0564e-10 (+4.006e-12) | 5.0163e-10 → 5.0564e-10 (+4.004e-12) | 5.0163e-10 → 5.0564e-10 (+4.008e-12) | 5.0163e-10 → 5.0564e-10 (+4.004e-12) | 4.9769e-10 → 4.9266e-10 (+-5.025e-12) | 4.9827e-10 → 4.9349e-10 (+-4.775e-12) | 4.9747e-10 → 4.9237e-10 (+-5.108e-12) | 4.9827e-10 → 4.9349e-10 (+-4.775e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 5.0256e-10 → 5.0677e-10 (+4.214e-12) | 5.0256e-10 → 5.0677e-10 (+4.212e-12) | 5.0256e-10 → 5.0678e-10 (+4.216e-12) | 5.0256e-10 → 5.0677e-10 (+4.212e-12) | 4.9657e-10 → 4.9141e-10 (+-5.157e-12) | 4.973e-10 → 4.9246e-10 (+-4.838e-12) | 4.9631e-10 → 4.9104e-10 (+-5.264e-12) | 4.973e-10 → 4.9246e-10 (+-4.838e-12) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 5.0249e-10 → 5.059e-10 (+3.407e-12) | 5.025e-10 → 5.059e-10 (+3.408e-12) | 5.0249e-10 → 5.059e-10 (+3.41e-12) | 5.025e-10 → 5.059e-10 (+3.408e-12) | 4.9626e-10 → 4.9187e-10 (+-4.389e-12) | 4.9718e-10 → 4.9319e-10 (+-3.984e-12) | 4.9594e-10 → 4.9142e-10 (+-4.521e-12) | 4.9718e-10 → 4.9319e-10 (+-3.983e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.0315e-10 → 5.0614e-10 (+2.997e-12) | 5.0315e-10 → 5.0614e-10 (+2.994e-12) | 5.0315e-10 → 5.0615e-10 (+2.998e-12) | 5.0315e-10 → 5.0614e-10 (+2.993e-12) | 4.9608e-10 → 4.9261e-10 (+-3.477e-12) | 4.9649e-10 → 4.9318e-10 (+-3.303e-12) | 4.9594e-10 → 4.924e-10 (+-3.539e-12) | 4.9649e-10 → 4.9318e-10 (+-3.303e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.0362e-10 → 5.0679e-10 (+3.169e-12) | 5.0362e-10 → 5.0679e-10 (+3.166e-12) | 5.0362e-10 → 5.0679e-10 (+3.171e-12) | 5.0362e-10 → 5.0679e-10 (+3.166e-12) | 4.9557e-10 → 4.9176e-10 (+-3.816e-12) | 4.9609e-10 → 4.9249e-10 (+-3.6e-12) | 4.9538e-10 → 4.9149e-10 (+-3.89e-12) | 4.9609e-10 → 4.9249e-10 (+-3.599e-12) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.0338e-10 → 5.061e-10 (+2.716e-12) | 5.0338e-10 → 5.0609e-10 (+2.712e-12) | 5.0338e-10 → 5.061e-10 (+2.719e-12) | 5.0338e-10 → 5.0609e-10 (+2.712e-12) | 4.9558e-10 → 4.9195e-10 (+-3.63e-12) | 4.9625e-10 → 4.9292e-10 (+-3.334e-12) | 4.9534e-10 → 4.9161e-10 (+-3.732e-12) | 4.9625e-10 → 4.9292e-10 (+-3.334e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 5.0242e-10 → 5.0588e-10 (+3.454e-12) | 5.0242e-10 → 5.0587e-10 (+3.452e-12) | 5.0242e-10 → 5.0588e-10 (+3.455e-12) | 5.0242e-10 → 5.0587e-10 (+3.452e-12) | 4.9649e-10 → 4.9233e-10 (+-4.156e-12) | 4.9677e-10 → 4.9276e-10 (+-4.015e-12) | 4.9638e-10 → 4.9217e-10 (+-4.207e-12) | 4.9677e-10 → 4.9276e-10 (+-4.015e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 5.0376e-10 → 5.068e-10 (+3.041e-12) | 5.0376e-10 → 5.068e-10 (+3.039e-12) | 5.0376e-10 → 5.068e-10 (+3.043e-12) | 5.0376e-10 → 5.068e-10 (+3.039e-12) | 4.9496e-10 → 4.9183e-10 (+-3.131e-12) | 4.9533e-10 → 4.924e-10 (+-2.935e-12) | 4.9483e-10 → 4.9163e-10 (+-3.199e-12) | 4.9533e-10 → 4.924e-10 (+-2.935e-12) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 5.0433e-10 → 5.0642e-10 (+2.093e-12) | 5.0433e-10 → 5.0641e-10 (+2.088e-12) | 5.0433e-10 → 5.0642e-10 (+2.095e-12) | 5.0433e-10 → 5.0641e-10 (+2.088e-12) | 4.9481e-10 → 4.9219e-10 (+-2.613e-12) | 4.953e-10 → 4.9294e-10 (+-2.359e-12) | 4.9463e-10 → 4.9193e-10 (+-2.702e-12) | 4.953e-10 → 4.9294e-10 (+-2.358e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.961e-10 → 4.9792e-10 (+1.822e-12) | 4.961e-10 → 4.9792e-10 (+1.819e-12) | 4.961e-10 → 4.9792e-10 (+1.824e-12) | 4.961e-10 → 4.9792e-10 (+1.819e-12) | 5.0491e-10 → 5.0186e-10 (+-3.047e-12) | 5.0531e-10 → 5.0248e-10 (+-2.828e-12) | 5.0477e-10 → 5.0164e-10 (+-3.127e-12) | 5.0531e-10 → 5.0248e-10 (+-2.828e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.9674e-10 → 4.9844e-10 (+1.704e-12) | 4.9674e-10 → 4.9844e-10 (+1.7e-12) | 4.9674e-10 → 4.9844e-10 (+1.705e-12) | 4.9674e-10 → 4.9844e-10 (+1.7e-12) | 5.037e-10 → 5.0103e-10 (+-2.671e-12) | 5.0417e-10 → 5.0176e-10 (+-2.406e-12) | 5.0353e-10 → 5.0077e-10 (+-2.762e-12) | 5.0417e-10 → 5.0176e-10 (+-2.406e-12) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.9755e-10 → 4.9848e-10 (+9.28e-13) | 4.9755e-10 → 4.9847e-10 (+9.26e-13) | 4.9755e-10 → 4.9848e-10 (+9.3e-13) | 4.9755e-10 → 4.9847e-10 (+9.26e-13) | 5.0257e-10 → 5.0093e-10 (+-1.638e-12) | 5.0302e-10 → 5.0169e-10 (+-1.327e-12) | 5.0246e-10 → 5.0072e-10 (+-1.737e-12) | 5.0302e-10 → 5.0169e-10 (+-1.327e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 4.9632e-10 → 4.9751e-10 (+1.188e-12) | 4.9632e-10 → 4.9751e-10 (+1.188e-12) | 4.9632e-10 → 4.9751e-10 (+1.19e-12) | 4.9632e-10 → 4.9751e-10 (+1.188e-12) | 5.0397e-10 → 5.0257e-10 (+-1.396e-12) | 5.0418e-10 → 5.0298e-10 (+-1.194e-12) | 5.0389e-10 → 5.0242e-10 (+-1.469e-12) | 5.0418e-10 → 5.0298e-10 (+-1.194e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 4.9715e-10 → 4.983e-10 (+1.153e-12) | 4.9715e-10 → 4.983e-10 (+1.154e-12) | 4.9715e-10 → 4.983e-10 (+1.154e-12) | 4.9715e-10 → 4.983e-10 (+1.154e-12) | 5.0286e-10 → 5.0147e-10 (+-1.384e-12) | 5.0312e-10 → 5.0193e-10 (+-1.199e-12) | 5.0276e-10 → 5.013e-10 (+-1.461e-12) | 5.0312e-10 → 5.0193e-10 (+-1.199e-12) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 4.9809e-10 → 4.9901e-10 (+9.21e-13) | 4.9809e-10 → 4.9901e-10 (+9.19e-13) | 4.9809e-10 → 4.9901e-10 (+9.23e-13) | 4.9809e-10 → 4.9901e-10 (+9.19e-13) | 5.0214e-10 → 5.0061e-10 (+-1.526e-12) | 5.0239e-10 → 5.0112e-10 (+-1.272e-12) | 5.0208e-10 → 5.0048e-10 (+-1.602e-12) | 5.0239e-10 → 5.0112e-10 (+-1.272e-12) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 4.9737e-10 → 4.9778e-10 (+4.11e-13) | 4.9737e-10 → 4.9778e-10 (+4.08e-13) | 4.9737e-10 → 4.9778e-10 (+4.12e-13) | 4.9737e-10 → 4.9778e-10 (+4.08e-13) | 5.0247e-10 → 5.0194e-10 (+-5.24e-13) | 5.0262e-10 → 5.022e-10 (+-4.14e-13) | 5.0241e-10 → 5.0185e-10 (+-5.65e-13) | 5.0262e-10 → 5.022e-10 (+-4.15e-13) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 4.9818e-10 → 4.9863e-10 (+4.5e-13) | 4.9818e-10 → 4.9863e-10 (+4.48e-13) | 4.9818e-10 → 4.9863e-10 (+4.51e-13) | 4.9818e-10 → 4.9863e-10 (+4.48e-13) | 5.0175e-10 → 5.0107e-10 (+-6.76e-13) | 5.0193e-10 → 5.0138e-10 (+-5.53e-13) | 5.0168e-10 → 5.0096e-10 (+-7.21e-13) | 5.0193e-10 → 5.0138e-10 (+-5.53e-13) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 4.9873e-10 → 4.9932e-10 (+5.88e-13) | 4.9873e-10 → 4.9932e-10 (+5.9e-13) | 4.9873e-10 → 4.9932e-10 (+5.88e-13) | 4.9873e-10 → 4.9932e-10 (+5.9e-13) | 5.0122e-10 → 5.004e-10 (+-8.12e-13) | 5.0138e-10 → 5.0074e-10 (+-6.46e-13) | 5.0118e-10 → 5.0032e-10 (+-8.62e-13) | 5.0138e-10 → 5.0074e-10 (+-6.46e-13) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.9808e-10 → 4.9914e-10 (+1.06e-12) | 4.9808e-10 → 4.9914e-10 (+1.057e-12) | 4.9808e-10 → 4.9914e-10 (+1.061e-12) | 4.9808e-10 → 4.9914e-10 (+1.057e-12) | 5.0186e-10 → 5.002e-10 (+-1.662e-12) | 5.0235e-10 → 5.0091e-10 (+-1.444e-12) | 5.0168e-10 → 4.9995e-10 (+-1.736e-12) | 5.0235e-10 → 5.0091e-10 (+-1.444e-12) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.99e-10 → 5.0034e-10 (+1.344e-12) | 4.99e-10 → 5.0034e-10 (+1.342e-12) | 4.99e-10 → 5.0034e-10 (+1.346e-12) | 4.99e-10 → 5.0034e-10 (+1.342e-12) | 5.0063e-10 → 4.986e-10 (+-2.033e-12) | 5.0123e-10 → 4.9945e-10 (+-1.775e-12) | 5.0042e-10 → 4.9829e-10 (+-2.123e-12) | 5.0123e-10 → 4.9945e-10 (+-1.774e-12) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.9932e-10 → 5.0038e-10 (+1.057e-12) | 4.9932e-10 → 5.0038e-10 (+1.055e-12) | 4.9932e-10 → 5.0038e-10 (+1.059e-12) | 4.9932e-10 → 5.0038e-10 (+1.055e-12) | 5.002e-10 → 4.9841e-10 (+-1.788e-12) | 5.0087e-10 → 4.9941e-10 (+-1.46e-12) | 4.9999e-10 → 4.981e-10 (+-1.898e-12) | 5.0087e-10 → 4.9941e-10 (+-1.46e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 4.9885e-10 → 5.0073e-10 (+1.878e-12) | 4.9885e-10 → 5.0073e-10 (+1.877e-12) | 4.9885e-10 → 5.0073e-10 (+1.879e-12) | 4.9885e-10 → 5.0073e-10 (+1.877e-12) | 5.0165e-10 → 4.9837e-10 (+-3.283e-12) | 5.0198e-10 → 4.9887e-10 (+-3.108e-12) | 5.0153e-10 → 4.9818e-10 (+-3.345e-12) | 5.0198e-10 → 4.9887e-10 (+-3.107e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 4.9989e-10 → 5.0155e-10 (+1.657e-12) | 4.9989e-10 → 5.0155e-10 (+1.655e-12) | 4.9989e-10 → 5.0155e-10 (+1.658e-12) | 4.9989e-10 → 5.0155e-10 (+1.655e-12) | 4.9976e-10 → 4.9725e-10 (+-2.508e-12) | 5.0017e-10 → 4.9787e-10 (+-2.293e-12) | 4.9962e-10 → 4.9703e-10 (+-2.584e-12) | 5.0017e-10 → 4.9787e-10 (+-2.293e-12) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.006e-10 → 5.0156e-10 (+9.59e-13) | 5.006e-10 → 5.0156e-10 (+9.58e-13) | 5.006e-10 → 5.0156e-10 (+9.61e-13) | 5.006e-10 → 5.0156e-10 (+9.58e-13) | 4.9874e-10 → 4.9722e-10 (+-1.528e-12) | 4.9921e-10 → 4.9795e-10 (+-1.256e-12) | 4.986e-10 → 4.9698e-10 (+-1.62e-12) | 4.9921e-10 → 4.9795e-10 (+-1.256e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 4.9811e-10 → 4.9977e-10 (+1.665e-12) | 4.9811e-10 → 4.9977e-10 (+1.664e-12) | 4.9811e-10 → 4.9977e-10 (+1.664e-12) | 4.9811e-10 → 4.9977e-10 (+1.664e-12) | 5.0265e-10 → 4.9988e-10 (+-2.764e-12) | 5.0282e-10 → 5.0022e-10 (+-2.598e-12) | 5.0259e-10 → 4.9976e-10 (+-2.828e-12) | 5.0282e-10 → 5.0022e-10 (+-2.598e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 4.9943e-10 → 5.0121e-10 (+1.781e-12) | 4.9943e-10 → 5.0121e-10 (+1.781e-12) | 4.9943e-10 → 5.0121e-10 (+1.781e-12) | 4.9943e-10 → 5.0121e-10 (+1.781e-12) | 5.0062e-10 → 4.9763e-10 (+-2.984e-12) | 5.0085e-10 → 4.9806e-10 (+-2.789e-12) | 5.0053e-10 → 4.9748e-10 (+-3.055e-12) | 5.0085e-10 → 4.9806e-10 (+-2.789e-12) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 5.0094e-10 → 5.0226e-10 (+1.316e-12) | 5.0094e-10 → 5.0225e-10 (+1.313e-12) | 5.0094e-10 → 5.0226e-10 (+1.318e-12) | 5.0094e-10 → 5.0225e-10 (+1.313e-12) | 4.9836e-10 → 4.9643e-10 (+-1.935e-12) | 4.9866e-10 → 4.9695e-10 (+-1.706e-12) | 4.9828e-10 → 4.9626e-10 (+-2.012e-12) | 4.9866e-10 → 4.9695e-10 (+-1.706e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 5.0043e-10 → 5.0445e-10 (+4.013e-12) | 5.0043e-10 → 5.0444e-10 (+4.009e-12) | 5.0043e-10 → 5.0445e-10 (+4.016e-12) | 5.0043e-10 → 5.0444e-10 (+4.009e-12) | 4.9903e-10 → 4.9468e-10 (+-4.347e-12) | 4.9955e-10 → 4.9541e-10 (+-4.136e-12) | 4.9884e-10 → 4.9442e-10 (+-4.422e-12) | 4.9955e-10 → 4.9542e-10 (+-4.135e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 5.0068e-10 → 5.0479e-10 (+4.111e-12) | 5.0068e-10 → 5.0478e-10 (+4.106e-12) | 5.0068e-10 → 5.0479e-10 (+4.115e-12) | 5.0068e-10 → 5.0478e-10 (+4.105e-12) | 4.9867e-10 → 4.9423e-10 (+-4.445e-12) | 4.9932e-10 → 4.9514e-10 (+-4.173e-12) | 4.9843e-10 → 4.939e-10 (+-4.536e-12) | 4.9932e-10 → 4.9514e-10 (+-4.172e-12) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 5.0041e-10 → 5.0357e-10 (+3.158e-12) | 5.0041e-10 → 5.0356e-10 (+3.153e-12) | 5.0041e-10 → 5.0357e-10 (+3.162e-12) | 5.0041e-10 → 5.0356e-10 (+3.153e-12) | 4.988e-10 → 4.9512e-10 (+-3.677e-12) | 4.9958e-10 → 4.9627e-10 (+-3.319e-12) | 4.9852e-10 → 4.9472e-10 (+-3.799e-12) | 4.9958e-10 → 4.9627e-10 (+-3.318e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.0028e-10 → 5.0359e-10 (+3.306e-12) | 5.0028e-10 → 5.0359e-10 (+3.302e-12) | 5.0028e-10 → 5.0359e-10 (+3.308e-12) | 5.0028e-10 → 5.0359e-10 (+3.302e-12) | 4.9938e-10 → 4.9582e-10 (+-3.563e-12) | 4.9973e-10 → 4.9635e-10 (+-3.374e-12) | 4.9926e-10 → 4.9563e-10 (+-3.631e-12) | 4.9973e-10 → 4.9635e-10 (+-3.374e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.0077e-10 → 5.0393e-10 (+3.156e-12) | 5.0077e-10 → 5.0392e-10 (+3.151e-12) | 5.0077e-10 → 5.0393e-10 (+3.159e-12) | 5.0077e-10 → 5.0392e-10 (+3.151e-12) | 4.9887e-10 → 4.9545e-10 (+-3.421e-12) | 4.9929e-10 → 4.9611e-10 (+-3.179e-12) | 4.9871e-10 → 4.9521e-10 (+-3.509e-12) | 4.9929e-10 → 4.9611e-10 (+-3.179e-12) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.0096e-10 → 5.0342e-10 (+2.46e-12) | 5.0096e-10 → 5.0341e-10 (+2.455e-12) | 5.0096e-10 → 5.0342e-10 (+2.463e-12) | 5.0096e-10 → 5.0341e-10 (+2.455e-12) | 4.9853e-10 → 4.9571e-10 (+-2.816e-12) | 4.9907e-10 → 4.9655e-10 (+-2.515e-12) | 4.9834e-10 → 4.9542e-10 (+-2.921e-12) | 4.9907e-10 → 4.9655e-10 (+-2.515e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 5.0087e-10 → 5.0317e-10 (+2.304e-12) | 5.0087e-10 → 5.0317e-10 (+2.304e-12) | 5.0087e-10 → 5.0317e-10 (+2.305e-12) | 5.0087e-10 → 5.0317e-10 (+2.303e-12) | 4.9901e-10 → 4.9657e-10 (+-2.439e-12) | 4.9923e-10 → 4.9695e-10 (+-2.278e-12) | 4.9893e-10 → 4.9643e-10 (+-2.497e-12) | 4.9923e-10 → 4.9695e-10 (+-2.278e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 5.0167e-10 → 5.0393e-10 (+2.259e-12) | 5.0166e-10 → 5.0393e-10 (+2.266e-12) | 5.0168e-10 → 5.0393e-10 (+2.255e-12) | 5.0166e-10 → 5.0393e-10 (+2.266e-12) | 4.983e-10 → 4.9584e-10 (+-2.46e-12) | 4.9858e-10 → 4.963e-10 (+-2.278e-12) | 4.982e-10 → 4.9568e-10 (+-2.524e-12) | 4.9858e-10 → 4.963e-10 (+-2.278e-12) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 5.0198e-10 → 5.0385e-10 (+1.875e-12) | 5.0198e-10 → 5.0385e-10 (+1.868e-12) | 5.0198e-10 → 5.0386e-10 (+1.877e-12) | 5.0198e-10 → 5.0385e-10 (+1.868e-12) | 4.9784e-10 → 4.9567e-10 (+-2.17e-12) | 4.9819e-10 → 4.9626e-10 (+-1.924e-12) | 4.9772e-10 → 4.9546e-10 (+-2.259e-12) | 4.9819e-10 → 4.9626e-10 (+-1.923e-12) |

### channel-eye link leg: T-18, columns 1–12 of 41

| Corner | `eye_win_00` (V) | `eye_win_01` (V) | `eye_win_02` (V) | `eye_win_03` (V) | `eye_win_04` (V) | `eye_win_05` (V) | `eye_win_06` (V) | `eye_win_07` (V) | `eye_win_08` (V) | `eye_win_09` (V) | `eye_win_10` (V) | `eye_win_11` (V) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0045569 → 0.0017111 (+-0.0028458) | 0.0045569 → 0.0017111 (+-0.0028458) | 0.0045569 → 0.0017111 (+-0.0028458) | 0.0045569 → 0.0017111 (+-0.0028458) | 0.0045569 → 0.0017111 (+-0.0028458) | 0.0045569 → 0.0017111 (+-0.0028458) | 0.25082 → 0.0017111 (+-0.24911) | 0.42643 → 0.23957 (+-0.18687) | 0.50305 → 0.40069 (+-0.10236) | 0.52769 → 0.4826 (+-0.045093) | 0.53572 → 0.51602 (+-0.0197) | 0.53866 → 0.53072 (+-0.0079391) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 6.495e-5 → 0.00535 (+0.0052851) | 6.495e-5 → 0.00535 (+0.0052851) | 6.495e-5 → 0.00535 (+0.0052851) | 6.495e-5 → 0.00535 (+0.0052851) | 6.495e-5 → 0.00535 (+0.0052851) | 6.495e-5 → 0.00535 (+0.0052851) | 0.24772 → 0.00535 (+-0.24237) | 0.42211 → 0.23906 (+-0.18306) | 0.49829 → 0.39754 (+-0.10075) | 0.52511 → 0.47925 (+-0.045862) | 0.53446 → 0.51378 (+-0.020678) | 0.53814 → 0.52952 (+-0.0086249) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.006696 → 0.0016015 (+-0.0050945) | 0.006696 → 0.0016015 (+-0.0050945) | 0.006696 → 0.0016015 (+-0.0050945) | 0.006696 → 0.0016015 (+-0.0050945) | 0.006696 → 0.0016015 (+-0.0050945) | 0.006696 → 0.0016015 (+-0.0050945) | 0.22045 → 0.0016015 (+-0.21885) | 0.39529 → 0.21831 (+-0.17699) | 0.48275 → 0.37397 (+-0.10878) | 0.51841 → 0.46121 (+-0.057203) | 0.53156 → 0.50262 (+-0.028946) | 0.53703 → 0.5236 (+-0.013425) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.012571 → 0.0035955 (+-0.0089752) | 0.012571 → 0.0035955 (+-0.0089752) | 0.012571 → 0.0035955 (+-0.0089752) | 0.012571 → 0.0035955 (+-0.0089752) | 0.012571 → 0.0035955 (+-0.0089752) | 0.2567 → 0.0035955 (+-0.25311) | 0.50282 → 0.323 (+-0.17983) | 0.57106 → 0.49498 (+-0.076081) | 0.59191 → 0.56445 (+-0.027462) | 0.59769 → 0.587 (+-0.01069) | 0.59932 → 0.59527 (+-0.0040473) | 0.59981 → 0.59822 (+-0.0015939) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.0080481 → 0.0080511 (+2.977e-6) | 0.0080481 → 0.0080511 (+2.977e-6) | 0.0080481 → 0.0080511 (+2.977e-6) | 0.0080481 → 0.0080511 (+2.977e-6) | 0.0080481 → 0.0080511 (+2.977e-6) | 0.22647 → 0.0080511 (+-0.21842) | 0.48254 → 0.28971 (+-0.19283) | 0.56187 → 0.47531 (+-0.086565) | 0.58818 → 0.55457 (+-0.033613) | 0.59635 → 0.58286 (+-0.013487) | 0.59882 → 0.59349 (+-0.0053325) | 0.59965 → 0.5974 (+-0.0022474) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.00029414 → 0.00043656 (+0.00014242) | 0.00029414 → 0.00043656 (+0.00014242) | 0.00029414 → 0.00043656 (+0.00014242) | 0.00029414 → 0.00043656 (+0.00014242) | 0.00029414 → 0.00043656 (+0.00014242) | 0.16988 → 0.00043656 (+-0.16945) | 0.42797 → 0.22888 (+-0.19909) | 0.54056 → 0.42757 (+-0.11298) | 0.58054 → 0.52722 (+-0.053325) | 0.59379 → 0.56963 (+-0.024168) | 0.59777 → 0.58696 (+-0.010813) | 0.59928 → 0.59483 (+-0.0044463) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.017877 → 0.0038851 (+-0.013992) | 0.017877 → 0.0038851 (+-0.013992) | 0.017877 → 0.0038851 (+-0.013992) | 0.017877 → 0.0038851 (+-0.013992) | 0.1342 → 0.0038851 (+-0.13032) | 0.49966 → 0.26041 (+-0.23925) | 0.62126 → 0.5424 (+-0.078855) | 0.65027 → 0.61824 (+-0.032033) | 0.65751 → 0.64771 (+-0.0097981) | 0.65942 → 0.65532 (+-0.0041052) | 0.65983 → 0.6584 (+-0.0014288) | 0.65994 → 0.65938 (+-0.0005578) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.011667 → 0.0062821 (+-0.0053845) | 0.011667 → 0.0062821 (+-0.0053845) | 0.011667 → 0.0062821 (+-0.0053845) | 0.011667 → 0.0062821 (+-0.0053845) | 0.072229 → 0.0062821 (+-0.065947) | 0.45333 → 0.20563 (+-0.2477) | 0.60513 → 0.50399 (+-0.10114) | 0.64481 → 0.60332 (+-0.041489) | 0.65572 → 0.64221 (+-0.013508) | 0.65886 → 0.65331 (+-0.0055551) | 0.65964 → 0.65743 (+-0.0022069) | 0.65991 → 0.65904 (+-0.0008646) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.0075714 → 0.0082472 (+0.00067578) | 0.0075714 → 0.0082472 (+0.00067578) | 0.0075714 → 0.0082472 (+0.00067578) | 0.0075714 → 0.0082472 (+0.00067578) | 0.0075714 → 0.0082472 (+0.00067578) | 0.36375 → 0.12036 (+-0.24339) | 0.56785 → 0.42406 (+-0.14379) | 0.63342 → 0.56498 (+-0.068439) | 0.6519 → 0.62441 (+-0.027491) | 0.65751 → 0.64607 (+-0.011449) | 0.6592 → 0.65448 (+-0.0047219) | 0.65976 → 0.65792 (+-0.001845) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0015198 → 2.7563e-5 (+-0.0014923) | 0.0015198 → 2.7563e-5 (+-0.0014923) | 0.0015198 → 2.7563e-5 (+-0.0014923) | 0.0015198 → 2.7563e-5 (+-0.0014923) | 0.0015198 → 2.7563e-5 (+-0.0014923) | 0.0015198 → 2.7563e-5 (+-0.0014923) | 0.0015198 → 2.7563e-5 (+-0.0014923) | 0.22366 → 2.7563e-5 (+-0.22363) | 0.39886 → 0.17167 (+-0.22719) | 0.48636 → 0.33962 (+-0.14674) | 0.51879 → 0.44123 (+-0.077561) | 0.53208 → 0.49842 (+-0.033658) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00067102 → 0.00044698 (+-0.00022404) | 0.00067102 → 0.00044698 (+-0.00022404) | 0.00067102 → 0.00044698 (+-0.00022404) | 0.00067102 → 0.00044698 (+-0.00022404) | 0.00067102 → 0.00044698 (+-0.00022404) | 0.00067102 → 0.00044698 (+-0.00022404) | 0.00067415 → 0.00044698 (+-0.00022717) | 0.21569 → 0.00044698 (+-0.21525) | 0.38971 → 0.16519 (+-0.22453) | 0.4803 → 0.33159 (+-0.14871) | 0.51412 → 0.43457 (+-0.079548) | 0.5297 → 0.49396 (+-0.03574) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.0075806 → 0.0031368 (+-0.0044438) | 0.0075806 → 0.0031368 (+-0.0044438) | 0.0075806 → 0.0031368 (+-0.0044438) | 0.0075806 → 0.0031368 (+-0.0044438) | 0.0075806 → 0.0031368 (+-0.0044438) | 0.0075806 → 0.0031368 (+-0.0044438) | 0.0080911 → 0.0031368 (+-0.0049542) | 0.19629 → 0.0031368 (+-0.19316) | 0.36346 → 0.15449 (+-0.20896) | 0.46075 → 0.31156 (+-0.14919) | 0.50546 → 0.41504 (+-0.090418) | 0.52644 → 0.47962 (+-0.046817) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.0015616 → 0.0034319 (+0.0018704) | 0.0015616 → 0.0034319 (+0.0018704) | 0.0015616 → 0.0034319 (+0.0018704) | 0.0015616 → 0.0034319 (+0.0018704) | 0.0015616 → 0.0034319 (+0.0018704) | 0.016563 → 0.0034319 (+-0.013131) | 0.34514 → 0.065637 (+-0.2795) | 0.51645 → 0.33018 (+-0.18627) | 0.57217 → 0.49118 (+-0.080994) | 0.59054 → 0.55862 (+-0.031925) | 0.59665 → 0.58397 (+-0.012679) | 0.59894 → 0.59376 (+-0.0051786) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.0013921 → 0.00085201 (+-0.00054005) | 0.0013921 → 0.00085201 (+-0.00054005) | 0.0013921 → 0.00085201 (+-0.00054005) | 0.0013921 → 0.00085201 (+-0.00054005) | 0.0013921 → 0.00085201 (+-0.00054005) | 0.012707 → 0.00085201 (+-0.011855) | 0.29967 → 0.024038 (+-0.27563) | 0.49003 → 0.28701 (+-0.20302) | 0.56118 → 0.46271 (+-0.098476) | 0.58571 → 0.5449 (+-0.040812) | 0.5945 → 0.57759 (+-0.016918) | 0.59809 → 0.59088 (+-0.0072177) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 3.4104e-5 → 0.0023389 (+0.0023048) | 3.4104e-5 → 0.0023389 (+0.0023048) | 3.4104e-5 → 0.0023389 (+0.0023048) | 3.4104e-5 → 0.0023389 (+0.0023048) | 3.4104e-5 → 0.0023389 (+0.0023048) | 3.4104e-5 → 0.0023389 (+0.0023048) | 0.22953 → 0.004696 (+-0.22483) | 0.43625 → 0.22378 (+-0.21247) | 0.53871 → 0.40913 (+-0.12958) | 0.57788 → 0.51273 (+-0.065153) | 0.59082 → 0.56016 (+-0.030657) | 0.59653 → 0.58314 (+-0.013383) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.0021837 → 0.0089218 (+0.0067382) | 0.0021837 → 0.0089218 (+0.0067382) | 0.0021837 → 0.0089218 (+0.0067382) | 0.0021837 → 0.0089218 (+0.0067382) | 0.0021837 → 0.0089218 (+0.0067382) | 0.3037 → 0.01581 (+-0.28789) | 0.56939 → 0.37808 (+-0.1913) | 0.63186 → 0.55963 (+-0.072236) | 0.65163 → 0.62783 (+-0.023802) | 0.65752 → 0.64748 (+-0.010042) | 0.65922 → 0.65494 (+-0.0042724) | 0.65978 → 0.65807 (+-0.0017139) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.00041199 → 0.0098534 (+0.0094414) | 0.00041199 → 0.0098534 (+0.0094414) | 0.00041199 → 0.0098534 (+0.0094414) | 0.00041199 → 0.0098534 (+0.0094414) | 0.00041199 → 0.0098534 (+0.0094414) | 0.22983 → 0.0098534 (+-0.21998) | 0.52955 → 0.30157 (+-0.22799) | 0.61751 → 0.52036 (+-0.097153) | 0.64595 → 0.6113 (+-0.034648) | 0.65541 → 0.64092 (+-0.014489) | 0.65842 → 0.65218 (+-0.006243) | 0.6595 → 0.65671 (+-0.0027954) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.010921 → 0.0035118 (+-0.0074094) | 0.010921 → 0.0035118 (+-0.0074094) | 0.010921 → 0.0035118 (+-0.0074094) | 0.010921 → 0.0035118 (+-0.0074094) | 0.010921 → 0.0035118 (+-0.0074094) | 0.13508 → 0.0035118 (+-0.13157) | 0.44251 → 0.19848 (+-0.24404) | 0.58743 → 0.44241 (+-0.14501) | 0.63564 → 0.57023 (+-0.065412) | 0.65124 → 0.62357 (+-0.027664) | 0.65664 → 0.6447 (+-0.011936) | 0.65884 → 0.65405 (+-0.0047901) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0025037 → 0.00041531 (+-0.0020884) | 0.0025037 → 0.00041531 (+-0.0020884) | 0.0025037 → 0.00041531 (+-0.0020884) | 0.0025037 → 0.00041531 (+-0.0020884) | 0.0025037 → 0.00041531 (+-0.0020884) | 0.19532 → 0.00041531 (+-0.19491) | 0.43885 → 0.27453 (+-0.16432) | 0.51079 → 0.43168 (+-0.079105) | 0.53233 → 0.50076 (+-0.031564) | 0.53802 → 0.52497 (+-0.013059) | 0.53943 → 0.53448 (+-0.0049508) | 0.53986 → 0.53806 (+-0.0018013) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00059677 → 0.0005294 (+-6.7362e-5) | 0.00059677 → 0.0005294 (+-6.7362e-5) | 0.00059677 → 0.0005294 (+-6.7362e-5) | 0.00059677 → 0.0005294 (+-6.7362e-5) | 0.00059677 → 0.0005294 (+-6.7362e-5) | 0.19675 → 0.0005294 (+-0.19622) | 0.42859 → 0.26744 (+-0.16116) | 0.50525 → 0.42402 (+-0.08123) | 0.52992 → 0.4955 (+-0.034419) | 0.53715 → 0.5223 (+-0.014851) | 0.53912 → 0.53304 (+-0.0060775) | 0.53976 → 0.53746 (+-0.0023013) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.00026164 → 0.0054598 (+0.0051982) | 0.00026164 → 0.0054598 (+0.0051982) | 0.00026164 → 0.0054598 (+0.0051982) | 0.00026164 → 0.0054598 (+0.0051982) | 0.00026164 → 0.0054598 (+0.0051982) | 0.17586 → 0.0054598 (+-0.1704) | 0.39199 → 0.23501 (+-0.15698) | 0.4856 → 0.3942 (+-0.091399) | 0.52083 → 0.47613 (+-0.044702) | 0.53345 → 0.51204 (+-0.02141) | 0.53759 → 0.52758 (+-0.010006) | 0.53919 → 0.53486 (+-0.0043319) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.0050675 → 0.0020757 (+-0.0029918) | 0.0050675 → 0.0020757 (+-0.0029918) | 0.0050675 → 0.0020757 (+-0.0029918) | 0.0050675 → 0.0020757 (+-0.0029918) | 0.089461 → 0.0020757 (+-0.087385) | 0.4552 → 0.25524 (+-0.19996) | 0.56972 → 0.49311 (+-0.076615) | 0.59341 → 0.56033 (+-0.033084) | 0.59852 → 0.58861 (+-0.0099067) | 0.59972 → 0.59589 (+-0.003827) | 0.59993 → 0.59863 (+-0.0012944) | 0.59997 → 0.59944 (+-0.000523) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.018281 → 0.00016309 (+-0.018118) | 0.018281 → 0.00016309 (+-0.018118) | 0.018281 → 0.00016309 (+-0.018118) | 0.018281 → 0.00016309 (+-0.018118) | 0.069804 → 0.00016309 (+-0.069641) | 0.42845 → 0.2269 (+-0.20156) | 0.55742 → 0.46977 (+-0.087648) | 0.58963 → 0.55009 (+-0.039545) | 0.59739 → 0.58396 (+-0.013432) | 0.59942 → 0.59395 (+-0.0054614) | 0.59986 → 0.59788 (+-0.0019791) | 0.59996 → 0.59928 (+-0.0006816) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.0002838 → 0.0016037 (+0.0013199) | 0.0002838 → 0.0016037 (+0.0013199) | 0.0002838 → 0.0016037 (+0.0013199) | 0.0002838 → 0.0016037 (+0.0013199) | 0.0099036 → 0.0016037 (+-0.0083) | 0.36564 → 0.16875 (+-0.19689) | 0.52333 → 0.41479 (+-0.10854) | 0.57668 → 0.52196 (+-0.054721) | 0.59277 → 0.56982 (+-0.02295) | 0.59786 → 0.58776 (+-0.010096) | 0.59929 → 0.59498 (+-0.0043068) | 0.59977 → 0.59807 (+-0.0016952) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.032026 → 0.027429 (+-0.0045962) | 0.032026 → 0.027429 (+-0.0045962) | 0.032026 → 0.027429 (+-0.0045962) | 0.032026 → 0.027429 (+-0.0045962) | 0.35362 → 0.10192 (+-0.2517) | 0.60013 → 0.46177 (+-0.13836) | 0.64939 → 0.61003 (+-0.039365) | 0.65819 → 0.64221 (+-0.015983) | 0.65966 → 0.65545 (+-0.0042119) | 0.65987 → 0.65844 (+-0.0014289) | 0.65996 → 0.6593 (+-0.000662) | 0.65997 → 0.6593 (+-0.0006774) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.0025297 → 0.0067335 (+0.0042038) | 0.0025297 → 0.0067335 (+0.0042038) | 0.0025297 → 0.0067335 (+0.0042038) | 0.0025297 → 0.0067335 (+0.0042038) | 0.30232 → 0.053404 (+-0.24892) | 0.57325 → 0.41897 (+-0.15428) | 0.64148 → 0.58957 (+-0.051907) | 0.65639 → 0.63461 (+-0.021782) | 0.65922 → 0.65251 (+-0.0067047) | 0.65982 → 0.65741 (+-0.0024062) | 0.65994 → 0.65913 (+-0.0008077) | 0.65997 → 0.65933 (+-0.0006373) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.01512 → 0.016652 (+0.0015325) | 0.01512 → 0.016652 (+0.0015325) | 0.01512 → 0.016652 (+0.0015325) | 0.01512 → 0.016652 (+0.0015325) | 0.20053 → 0.016652 (+-0.18388) | 0.51096 → 0.33999 (+-0.17097) | 0.61797 → 0.54137 (+-0.076606) | 0.64902 → 0.61403 (+-0.034985) | 0.65692 → 0.64347 (+-0.013446) | 0.65917 → 0.65379 (+-0.0053838) | 0.65973 → 0.65758 (+-0.0021488) | 0.65989 → 0.65914 (+-0.000747) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0019122 → 0.0053051 (+0.0033929) | 0.0019122 → 0.0053051 (+0.0033929) | 0.0019122 → 0.0053051 (+0.0033929) | 0.0019122 → 0.0053051 (+0.0033929) | 0.0019122 → 0.0053051 (+0.0033929) | 0.0019122 → 0.0053051 (+0.0033929) | 0.23838 → 0.013332 (+-0.22505) | 0.41372 → 0.23278 (+-0.18094) | 0.49757 → 0.39322 (+-0.10435) | 0.52664 → 0.47677 (+-0.049867) | 0.53552 → 0.51333 (+-0.022193) | 0.53871 → 0.52934 (+-0.0093662) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00087154 → 0.0020505 (+0.001179) | 0.00087154 → 0.0020505 (+0.001179) | 0.00087154 → 0.0020505 (+0.001179) | 0.00087154 → 0.0020505 (+0.001179) | 0.00087154 → 0.0020505 (+0.001179) | 0.00087154 → 0.0020505 (+0.001179) | 0.23463 → 0.016678 (+-0.21796) | 0.40891 → 0.23183 (+-0.17707) | 0.49347 → 0.38966 (+-0.1038) | 0.52446 → 0.47334 (+-0.051121) | 0.53452 → 0.51093 (+-0.023592) | 0.53831 → 0.52804 (+-0.010275) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.007268 → 0.0038714 (+-0.0033966) | 0.007268 → 0.0038714 (+-0.0033966) | 0.007268 → 0.0038714 (+-0.0033966) | 0.007268 → 0.0038714 (+-0.0033966) | 0.007268 → 0.0038714 (+-0.0033966) | 0.007268 → 0.0038714 (+-0.0033966) | 0.20632 → 0.0091347 (+-0.19719) | 0.38078 → 0.21059 (+-0.17019) | 0.47396 → 0.36447 (+-0.10949) | 0.51439 → 0.45407 (+-0.060321) | 0.52966 → 0.49851 (+-0.031143) | 0.53624 → 0.5214 (+-0.014848) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.0052222 → 0.0041902 (+-0.001032) | 0.0052222 → 0.0041902 (+-0.001032) | 0.0052222 → 0.0041902 (+-0.001032) | 0.0052222 → 0.0041902 (+-0.001032) | 0.0052222 → 0.0041902 (+-0.001032) | 0.25167 → 0.011171 (+-0.2405) | 0.49622 → 0.32427 (+-0.17194) | 0.57337 → 0.49008 (+-0.083294) | 0.59331 → 0.56287 (+-0.030437) | 0.59847 → 0.58602 (+-0.01245) | 0.59958 → 0.59519 (+-0.0043942) | 0.5999 → 0.59838 (+-0.0015265) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012961 → 0.0091922 (+-0.0037692) | 0.012961 → 0.0091922 (+-0.0037692) | 0.012961 → 0.0091922 (+-0.0037692) | 0.012961 → 0.0091922 (+-0.0037692) | 0.012961 → 0.0091922 (+-0.0037692) | 0.21936 → 0.0091922 (+-0.21017) | 0.47148 → 0.2899 (+-0.18158) | 0.56322 → 0.46936 (+-0.093857) | 0.58982 → 0.55235 (+-0.037477) | 0.59736 → 0.58155 (+-0.015807) | 0.59922 → 0.59296 (+-0.0062688) | 0.5998 → 0.59759 (+-0.0022095) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.0014684 → 0.0015396 (+7.1245e-5) | 0.0014684 → 0.0015396 (+7.1245e-5) | 0.0014684 → 0.0015396 (+7.1245e-5) | 0.0014684 → 0.0015396 (+7.1245e-5) | 0.0014684 → 0.0015396 (+7.1245e-5) | 0.16112 → 0.0015396 (+-0.15958) | 0.41326 → 0.22672 (+-0.18654) | 0.53405 → 0.41996 (+-0.11409) | 0.57771 → 0.52302 (+-0.054697) | 0.59277 → 0.56732 (+-0.025449) | 0.59748 → 0.58579 (+-0.011698) | 0.5992 → 0.59432 (+-0.0048776) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.0028106 → 0.015392 (+0.012581) | 0.0028106 → 0.015392 (+0.012581) | 0.0028106 → 0.015392 (+0.012581) | 0.0028106 → 0.015392 (+0.012581) | 0.12894 → 0.015392 (+-0.11354) | 0.49657 → 0.25918 (+-0.23739) | 0.62735 → 0.54105 (+-0.086293) | 0.65349 → 0.61684 (+-0.036654) | 0.65856 → 0.64814 (+-0.010419) | 0.6597 → 0.65591 (+-0.0037902) | 0.6599 → 0.65861 (+-0.001297) | 0.65997 → 0.65902 (+-0.0009414) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.013263 → 0.0017374 (+-0.011525) | 0.013263 → 0.0017374 (+-0.011525) | 0.013263 → 0.0017374 (+-0.011525) | 0.013263 → 0.0017374 (+-0.011525) | 0.067465 → 0.0017374 (+-0.065728) | 0.44285 → 0.20437 (+-0.23848) | 0.60817 → 0.50119 (+-0.10697) | 0.64851 → 0.60112 (+-0.047384) | 0.65729 → 0.64166 (+-0.015631) | 0.65935 → 0.65331 (+-0.0060384) | 0.65983 → 0.65777 (+-0.002054) | 0.65996 → 0.65906 (+-0.0008991) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.00051046 → 0.014378 (+0.013867) | 0.00051046 → 0.014378 (+0.013867) | 0.00051046 → 0.014378 (+0.013867) | 0.00051046 → 0.014378 (+0.013867) | 0.00051046 → 0.014378 (+0.013867) | 0.35219 → 0.12207 (+-0.23013) | 0.56004 → 0.41855 (+-0.14149) | 0.63106 → 0.56112 (+-0.069943) | 0.65155 → 0.62251 (+-0.029032) | 0.6576 → 0.64529 (+-0.012312) | 0.65926 → 0.65417 (+-0.0050897) | 0.65979 → 0.65783 (+-0.0019536) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0028581 → 0.0073004 (+0.0044423) | 0.0028581 → 0.0073004 (+0.0044423) | 0.0028581 → 0.0073004 (+0.0044423) | 0.0028581 → 0.0073004 (+0.0044423) | 0.0028581 → 0.0073004 (+0.0044423) | 0.0028581 → 0.0073004 (+0.0044423) | 0.25232 → 0.0073004 (+-0.24502) | 0.41968 → 0.24253 (+-0.17715) | 0.49556 → 0.40679 (+-0.088772) | 0.52405 → 0.48415 (+-0.039902) | 0.53406 → 0.51524 (+-0.018819) | 0.53801 → 0.52997 (+-0.008041) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00027371 → 0.0066276 (+0.0063539) | 0.00027371 → 0.0066276 (+0.0063539) | 0.00027371 → 0.0066276 (+0.0063539) | 0.00027371 → 0.0066276 (+0.0063539) | 0.00027371 → 0.0066276 (+0.0063539) | 0.00027371 → 0.0066276 (+0.0063539) | 0.24472 → 0.0066276 (+-0.2381) | 0.40935 → 0.2364 (+-0.17295) | 0.48818 → 0.39969 (+-0.088488) | 0.52012 → 0.47735 (+-0.042774) | 0.53208 → 0.51094 (+-0.021133) | 0.53716 → 0.52762 (+-0.0095381) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.0055488 → 0.0028294 (+-0.0027194) | 0.0055488 → 0.0028294 (+-0.0027194) | 0.0055488 → 0.0028294 (+-0.0027194) | 0.0055488 → 0.0028294 (+-0.0027194) | 0.0055488 → 0.0028294 (+-0.0027194) | 0.0055488 → 0.0028294 (+-0.0027194) | 0.22154 → 0.0084317 (+-0.21311) | 0.39421 → 0.21408 (+-0.18013) | 0.47829 → 0.37484 (+-0.10344) | 0.51479 → 0.46298 (+-0.051813) | 0.5293 → 0.50376 (+-0.025545) | 0.53589 → 0.52422 (+-0.011661) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.012585 → 0.00069445 (+-0.011891) | 0.012585 → 0.00069445 (+-0.011891) | 0.012585 → 0.00069445 (+-0.011891) | 0.012585 → 0.00069445 (+-0.011891) | 0.012585 → 0.00069445 (+-0.011891) | 0.26194 → 0.00069445 (+-0.26124) | 0.4904 → 0.32121 (+-0.16919) | 0.56493 → 0.49589 (+-0.069037) | 0.58931 → 0.56133 (+-0.02798) | 0.5968 → 0.58485 (+-0.011948) | 0.59895 → 0.59397 (+-0.0049876) | 0.59971 → 0.59771 (+-0.0020049) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.0092861 → 6.6177e-5 (+-0.0092199) | 0.0092861 → 6.6177e-5 (+-0.0092199) | 0.0092861 → 6.6177e-5 (+-0.0092199) | 0.0092861 → 6.6177e-5 (+-0.0092199) | 0.0092861 → 6.6177e-5 (+-0.0092199) | 0.22652 → 6.6177e-5 (+-0.22645) | 0.4653 → 0.28311 (+-0.18219) | 0.55307 → 0.47476 (+-0.078309) | 0.58419 → 0.55004 (+-0.034155) | 0.59483 → 0.57937 (+-0.015465) | 0.59817 → 0.59144 (+-0.0067292) | 0.59943 → 0.59656 (+-0.0028703) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.0050881 → 0.0021221 (+-0.0029661) | 0.0050881 → 0.0021221 (+-0.0029661) | 0.0050881 → 0.0021221 (+-0.0029661) | 0.0050881 → 0.0021221 (+-0.0029661) | 0.0050881 → 0.0021221 (+-0.0029661) | 0.16618 → 0.0021221 (+-0.16406) | 0.42841 → 0.22089 (+-0.20752) | 0.53466 → 0.42718 (+-0.10748) | 0.57587 → 0.52699 (+-0.048877) | 0.59131 → 0.56979 (+-0.021527) | 0.59668 → 0.58691 (+-0.0097645) | 0.59885 → 0.59454 (+-0.0043086) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.0072746 → 0.0032743 (+-0.0040003) | 0.0072746 → 0.0032743 (+-0.0040003) | 0.0072746 → 0.0032743 (+-0.0040003) | 0.0072746 → 0.0032743 (+-0.0040003) | 0.14336 → 0.0032743 (+-0.14009) | 0.48957 → 0.26257 (+-0.22699) | 0.61397 → 0.53807 (+-0.075907) | 0.64777 → 0.61345 (+-0.034325) | 0.65654 → 0.64501 (+-0.011525) | 0.65911 → 0.65419 (+-0.004918) | 0.65973 → 0.65795 (+-0.001776) | 0.65991 → 0.65921 (+-0.0007035) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.0016012 → 0.0069878 (+0.0053866) | 0.0016012 → 0.0069878 (+0.0053866) | 0.0016012 → 0.0069878 (+0.0053866) | 0.0016012 → 0.0069878 (+0.0053866) | 0.069822 → 0.0069878 (+-0.062835) | 0.44472 → 0.20133 (+-0.24339) | 0.59374 → 0.5009 (+-0.09284) | 0.64052 → 0.59713 (+-0.043391) | 0.65397 → 0.63788 (+-0.016096) | 0.65828 → 0.65135 (+-0.0069354) | 0.65943 → 0.65666 (+-0.0027621) | 0.65984 → 0.6587 (+-0.0011422) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.00054882 → 0.00045435 (+-9.4465e-5) | 0.00054882 → 0.00045435 (+-9.4465e-5) | 0.00054882 → 0.00045435 (+-9.4465e-5) | 0.00054882 → 0.00045435 (+-9.4465e-5) | 0.00054882 → 0.00045435 (+-9.4465e-5) | 0.36369 → 0.10931 (+-0.25439) | 0.5612 → 0.42007 (+-0.14114) | 0.62729 → 0.56377 (+-0.063519) | 0.64892 → 0.62381 (+-0.025112) | 0.65641 → 0.64572 (+-0.010686) | 0.65874 → 0.65406 (+-0.0046798) | 0.65961 → 0.65768 (+-0.0019251) |

### channel-eye link leg: T-18, columns 13–24 of 41

| Corner | `eye_win_12` (V) | `eye_win_13` (V) | `eye_win_14` (V) | `eye_win_15` (V) | `eye_win_16` (V) | `eye_win_17` (V) | `eye_win_18` (V) | `eye_win_19` (V) | `eye_mx_01` (V) | `eye_mx_02` (V) | `eye_mx_03` (V) | `eye_mx_04` (V) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53953 → 0.5362 (+-0.0033307) | 0.53911 → 0.53848 (+-0.0006263) | 0.5391 → 0.53891 (+-0.0001909) | 0.5391 → 0.53891 (+-0.0001909) | 0.3585 → 0.50821 (+0.14971) | 0.059127 → 0.25822 (+0.19909) | 0.0045569 → 0.0028748 (+-0.0016821) | 0.0045569 → 0.0017111 (+-0.0028458) | 0.0045569 → 0.0017111 (+-0.0028458) | 0.0045569 → 0.0017111 (+-0.0028458) | 0.0045569 → 0.0017111 (+-0.0028458) | 0.0045569 → 0.0017111 (+-0.0028458) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.5393 → 0.53545 (+-0.0038549) | 0.53909 → 0.53812 (+-0.0009664) | 0.53907 → 0.53886 (+-0.0002066) | 0.53907 → 0.53886 (+-0.0002066) | 0.35334 → 0.49846 (+0.14512) | 0.05542 → 0.25624 (+0.20082) | 6.495e-5 → 0.010494 (+0.010429) | 6.495e-5 → 0.00535 (+0.0052851) | 6.495e-5 → 0.00535 (+0.0052851) | 6.495e-5 → 0.00535 (+0.0052851) | 6.495e-5 → 0.00535 (+0.0052851) | 6.495e-5 → 0.00535 (+0.0052851) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53883 → 0.53218 (+-0.006648) | 0.53903 → 0.53669 (+-0.0023358) | 0.53902 → 0.53857 (+-0.0004469) | 0.53902 → 0.53876 (+-0.0002536) | 0.34011 → 0.47531 (+0.1352) | 0.061713 → 0.25291 (+0.1912) | 0.006696 → 0.0077625 (+0.0010665) | 0.006696 → 0.0016015 (+-0.0050945) | 0.006696 → 0.0016015 (+-0.0050945) | 0.006696 → 0.0016015 (+-0.0050945) | 0.006696 → 0.0016015 (+-0.0050945) | 0.006696 → 0.0016015 (+-0.0050945) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59993 → 0.59931 (+-0.0006277) | 0.59914 → 0.59907 (+-7e-5) | 0.59914 → 0.59898 (+-0.0001625) | 0.59658 → 0.59898 (+0.0024046) | 0.13714 → 0.39521 (+0.25806) | 0.012571 → 0.0095521 (+-0.0030186) | 0.012571 → 0.0035955 (+-0.0089752) | 0.012571 → 0.0035955 (+-0.0089752) | 0.012571 → 0.0035955 (+-0.0089752) | 0.012571 → 0.0035955 (+-0.0089752) | 0.012571 → 0.0035955 (+-0.0089752) | 0.012571 → 0.0035955 (+-0.0089752) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59988 → 0.59897 (+-0.0009053) | 0.5991 → 0.59903 (+-7.72e-5) | 0.5991 → 0.59894 (+-0.0001684) | 0.5911 → 0.59894 (+0.0078323) | 0.1698 → 0.40169 (+0.23189) | 0.0080481 → 0.01056 (+0.002512) | 0.0080481 → 0.0080511 (+2.977e-6) | 0.0080481 → 0.0080511 (+2.977e-6) | 0.0080481 → 0.0080511 (+2.977e-6) | 0.0080481 → 0.0080511 (+2.977e-6) | 0.0080481 → 0.0080511 (+2.977e-6) | 0.0080481 → 0.0080511 (+2.977e-6) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59973 → 0.59764 (+-0.0020962) | 0.59903 → 0.59893 (+-0.0001046) | 0.59903 → 0.59882 (+-0.0002127) | 0.57504 → 0.59882 (+0.023779) | 0.21089 → 0.40892 (+0.19804) | 0.00029414 → 0.06073 (+0.060436) | 0.00029414 → 0.00043656 (+0.00014242) | 0.00029414 → 0.00043656 (+0.00014242) | 0.00029414 → 0.00043656 (+0.00014242) | 0.00029414 → 0.00043656 (+0.00014242) | 0.00029414 → 0.00043656 (+0.00014242) | 0.00029414 → 0.00043656 (+0.00014242) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65998 → 0.65945 (+-0.0005335) | 0.65917 → 0.65907 (+-9.4e-5) | 0.65917 → 0.65898 (+-0.0001861) | 0.57435 → 0.65898 (+0.084629) | 0.017877 → 0.18573 (+0.16786) | 0.017877 → 0.0038851 (+-0.013992) | 0.017877 → 0.0038851 (+-0.013992) | 0.017877 → 0.0038851 (+-0.013992) | 0.017877 → 0.0038851 (+-0.013992) | 0.017877 → 0.0038851 (+-0.013992) | 0.017877 → 0.0038851 (+-0.013992) | 0.1342 → 0.0038851 (+-0.13032) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65997 → 0.6594 (+-0.0005712) | 0.65912 → 0.65902 (+-9.33e-5) | 0.65912 → 0.65893 (+-0.0001869) | 0.57244 → 0.65893 (+0.086489) | 0.011667 → 0.21826 (+0.20659) | 0.011667 → 0.0062821 (+-0.0053845) | 0.011667 → 0.0062821 (+-0.0053845) | 0.011667 → 0.0062821 (+-0.0053845) | 0.011667 → 0.0062821 (+-0.0053845) | 0.011667 → 0.0062821 (+-0.0053845) | 0.011667 → 0.0062821 (+-0.0053845) | 0.072229 → 0.0062821 (+-0.065947) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.6599 → 0.65902 (+-0.0008848) | 0.65903 → 0.65891 (+-0.0001208) | 0.65903 → 0.65883 (+-0.0002054) | 0.56374 → 0.65289 (+0.089145) | 0.043222 → 0.28833 (+0.24511) | 0.0075714 → 0.0082472 (+0.00067578) | 0.0075714 → 0.0082472 (+0.00067578) | 0.0075714 → 0.0082472 (+0.00067578) | 0.0075714 → 0.0082472 (+0.00067578) | 0.0075714 → 0.0082472 (+0.00067578) | 0.0075714 → 0.0082472 (+0.00067578) | 0.0075714 → 0.0082472 (+0.00067578) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53678 → 0.5211 (+-0.015686) | 0.53881 → 0.53219 (+-0.0066172) | 0.53903 → 0.53669 (+-0.0023442) | 0.53903 → 0.53838 (+-0.0006514) | 0.49725 → 0.53857 (+0.041321) | 0.25333 → 0.43687 (+0.18354) | 0.0029821 → 0.22376 (+0.22078) | 0.0015198 → 0.0081797 (+0.0066599) | 0.0015198 → 2.7563e-5 (+-0.0014923) | 0.0015198 → 2.7563e-5 (+-0.0014923) | 0.0015198 → 2.7563e-5 (+-0.0014923) | 0.0015198 → 2.7563e-5 (+-0.0014923) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53556 → 0.51849 (+-0.017061) | 0.53825 → 0.53085 (+-0.0074029) | 0.53901 → 0.53585 (+-0.0031573) | 0.53901 → 0.538 (+-0.0010036) | 0.49102 → 0.53853 (+0.047507) | 0.25677 → 0.42703 (+0.17026) | 0.00067102 → 0.21273 (+0.21206) | 0.00067102 → 0.0035901 (+0.0029191) | 0.00067102 → 0.00044698 (+-0.00022404) | 0.00067102 → 0.00044698 (+-0.00022404) | 0.00067102 → 0.00044698 (+-0.00022404) | 0.00067102 → 0.00044698 (+-0.00022404) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53391 → 0.50943 (+-0.024484) | 0.53745 → 0.5258 (+-0.011658) | 0.53889 → 0.53309 (+-0.0057961) | 0.53896 → 0.53668 (+-0.0022772) | 0.47025 → 0.53819 (+0.067939) | 0.25618 → 0.41788 (+0.1617) | 0.0075806 → 0.21682 (+0.20924) | 0.0075806 → 0.0082691 (+0.00068849) | 0.0075806 → 0.0031368 (+-0.0044438) | 0.0075806 → 0.0031368 (+-0.0044438) | 0.0075806 → 0.0031368 (+-0.0044438) | 0.0075806 → 0.0031368 (+-0.0044438) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59962 → 0.5972 (+-0.0024182) | 0.59911 → 0.59875 (+-0.0003571) | 0.5991 → 0.59888 (+-0.0002263) | 0.5991 → 0.59888 (+-0.0002263) | 0.34411 → 0.53873 (+0.19462) | 0.0015616 → 0.19982 (+0.19825) | 0.0015616 → 0.0034319 (+0.0018704) | 0.0015616 → 0.0034319 (+0.0018704) | 0.0015616 → 0.0034319 (+0.0018704) | 0.0015616 → 0.0034319 (+0.0018704) | 0.0015616 → 0.0034319 (+0.0018704) | 0.0015616 → 0.0034319 (+0.0018704) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59927 → 0.59587 (+-0.0033952) | 0.59907 → 0.59804 (+-0.0010336) | 0.59906 → 0.5988 (+-0.0002613) | 0.59906 → 0.5988 (+-0.0002613) | 0.37225 → 0.53465 (+0.16241) | 0.0013921 → 0.22287 (+0.22147) | 0.0013921 → 0.00085201 (+-0.00054005) | 0.0013921 → 0.00085201 (+-0.00054005) | 0.0013921 → 0.00085201 (+-0.00054005) | 0.0013921 → 0.00085201 (+-0.00054005) | 0.0013921 → 0.00085201 (+-0.00054005) | 0.0013921 → 0.00085201 (+-0.00054005) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59856 → 0.59222 (+-0.0063386) | 0.599 → 0.59681 (+-0.002191) | 0.59898 → 0.59851 (+-0.0004725) | 0.59898 → 0.59864 (+-0.0003442) | 0.38872 → 0.53638 (+0.14766) | 0.049723 → 0.26732 (+0.2176) | 3.4104e-5 → 0.0023389 (+0.0023048) | 3.4104e-5 → 0.0023389 (+0.0023048) | 3.4104e-5 → 0.0023389 (+0.0023048) | 3.4104e-5 → 0.0023389 (+0.0023048) | 3.4104e-5 → 0.0023389 (+0.0023048) | 3.4104e-5 → 0.0023389 (+0.0023048) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65991 → 0.65923 (+-0.000683) | 0.65914 → 0.65904 (+-0.0001031) | 0.65914 → 0.65895 (+-0.0001885) | 0.65019 → 0.65895 (+0.0087629) | 0.10986 → 0.38478 (+0.27492) | 0.0021837 → 0.0089218 (+0.0067382) | 0.0021837 → 0.0089218 (+0.0067382) | 0.0021837 → 0.0089218 (+0.0067382) | 0.0021837 → 0.0089218 (+0.0067382) | 0.0021837 → 0.0089218 (+0.0067382) | 0.0021837 → 0.0089218 (+0.0067382) | 0.0021837 → 0.0089218 (+0.0067382) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65982 → 0.65874 (+-0.0010719) | 0.65909 → 0.65897 (+-0.0001189) | 0.65909 → 0.65888 (+-0.0002046) | 0.65114 → 0.65888 (+0.0077449) | 0.16391 → 0.41607 (+0.25215) | 0.00041199 → 0.015281 (+0.014869) | 0.00041199 → 0.0098534 (+0.0094414) | 0.00041199 → 0.0098534 (+0.0094414) | 0.00041199 → 0.0098534 (+0.0094414) | 0.00041199 → 0.0098534 (+0.0094414) | 0.00041199 → 0.0098534 (+0.0094414) | 0.00041199 → 0.0098534 (+0.0094414) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65955 → 0.65739 (+-0.0021661) | 0.659 → 0.65883 (+-0.0001677) | 0.659 → 0.65872 (+-0.0002804) | 0.64287 → 0.65872 (+0.015847) | 0.24356 → 0.46728 (+0.22372) | 0.010921 → 0.069825 (+0.058904) | 0.010921 → 0.0035118 (+-0.0074094) | 0.010921 → 0.0035118 (+-0.0074094) | 0.010921 → 0.0035118 (+-0.0074094) | 0.010921 → 0.0035118 (+-0.0074094) | 0.010921 → 0.0035118 (+-0.0074094) | 0.010921 → 0.0035118 (+-0.0074094) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53996 → 0.53915 (+-0.0008084) | 0.53916 → 0.53912 (+-3.5e-5) | 0.53916 → 0.53902 (+-0.0001389) | 0.5389 → 0.53902 (+0.0001177) | 0.13499 → 0.36062 (+0.22563) | 0.0025037 → 0.025291 (+0.022788) | 0.0025037 → 0.00041531 (+-0.0020884) | 0.0025037 → 0.00041531 (+-0.0020884) | 0.0025037 → 0.00041531 (+-0.0020884) | 0.0025037 → 0.00041531 (+-0.0020884) | 0.0025037 → 0.00041531 (+-0.0020884) | 0.0025037 → 0.00041531 (+-0.0020884) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53992 → 0.53885 (+-0.0010687) | 0.53913 → 0.53909 (+-3.42e-5) | 0.53913 → 0.539 (+-0.0001292) | 0.52922 → 0.539 (+0.0097809) | 0.1399 → 0.35217 (+0.21227) | 0.00059677 → 0.025763 (+0.025166) | 0.00059677 → 0.0005294 (+-6.7362e-5) | 0.00059677 → 0.0005294 (+-6.7362e-5) | 0.00059677 → 0.0005294 (+-6.7362e-5) | 0.00059677 → 0.0005294 (+-6.7362e-5) | 0.00059677 → 0.0005294 (+-6.7362e-5) | 0.00059677 → 0.0005294 (+-6.7362e-5) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53967 → 0.53754 (+-0.0021319) | 0.53904 → 0.53901 (+-3.66e-5) | 0.53904 → 0.53891 (+-0.0001311) | 0.50592 → 0.53891 (+0.03299) | 0.15577 → 0.33639 (+0.18062) | 0.00026164 → 0.041685 (+0.041424) | 0.00026164 → 0.0054598 (+0.0051982) | 0.00026164 → 0.0054598 (+0.0051982) | 0.00026164 → 0.0054598 (+0.0051982) | 0.00026164 → 0.0054598 (+0.0051982) | 0.00026164 → 0.0054598 (+0.0051982) | 0.00026164 → 0.0054598 (+0.0051982) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59999 → 0.59944 (+-0.0005428) | 0.59919 → 0.59912 (+-6.93e-5) | 0.59919 → 0.59903 (+-0.000154) | 0.51524 → 0.59903 (+0.083791) | 0.0050675 → 0.14738 (+0.14231) | 0.0050675 → 0.0020757 (+-0.0029918) | 0.0050675 → 0.0020757 (+-0.0029918) | 0.0050675 → 0.0020757 (+-0.0029918) | 0.0050675 → 0.0020757 (+-0.0029918) | 0.0050675 → 0.0020757 (+-0.0029918) | 0.0050675 → 0.0020757 (+-0.0029918) | 0.089461 → 0.0020757 (+-0.087385) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59998 → 0.59948 (+-0.000505) | 0.59914 → 0.59909 (+-5.61e-5) | 0.59914 → 0.59899 (+-0.0001504) | 0.50087 → 0.59484 (+0.093971) | 0.018281 → 0.17522 (+0.15694) | 0.018281 → 0.00016309 (+-0.018118) | 0.018281 → 0.00016309 (+-0.018118) | 0.018281 → 0.00016309 (+-0.018118) | 0.018281 → 0.00016309 (+-0.018118) | 0.018281 → 0.00016309 (+-0.018118) | 0.018281 → 0.00016309 (+-0.018118) | 0.069804 → 0.00016309 (+-0.069641) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59989 → 0.59903 (+-0.0008614) | 0.59904 → 0.599 (+-4.76e-5) | 0.59904 → 0.59893 (+-0.0001165) | 0.48162 → 0.57835 (+0.096729) | 0.0002838 → 0.21189 (+0.21161) | 0.0002838 → 0.0016037 (+0.0013199) | 0.0002838 → 0.0016037 (+0.0013199) | 0.0002838 → 0.0016037 (+0.0013199) | 0.0002838 → 0.0016037 (+0.0013199) | 0.0002838 → 0.0016037 (+0.0013199) | 0.0002838 → 0.0016037 (+0.0013199) | 0.0099036 → 0.0016037 (+-0.0083) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65999 → 0.6593 (+-0.0006887) | 0.65921 → 0.6591 (+-0.000104) | 0.65921 → 0.65903 (+-0.0001756) | 0.41277 → 0.59237 (+0.1796) | 0.032026 → 0.027429 (+-0.0045962) | 0.032026 → 0.027429 (+-0.0045962) | 0.032026 → 0.027429 (+-0.0045962) | 0.032026 → 0.027429 (+-0.0045962) | 0.032026 → 0.027429 (+-0.0045962) | 0.032026 → 0.027429 (+-0.0045962) | 0.032026 → 0.027429 (+-0.0045962) | 0.35362 → 0.10192 (+-0.2517) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65999 → 0.65933 (+-0.000651) | 0.65915 → 0.65906 (+-9.24e-5) | 0.65915 → 0.65898 (+-0.0001713) | 0.41661 → 0.58751 (+0.1709) | 0.0025297 → 0.0067335 (+0.0042038) | 0.0025297 → 0.0067335 (+0.0042038) | 0.0025297 → 0.0067335 (+0.0042038) | 0.0025297 → 0.0067335 (+0.0042038) | 0.0025297 → 0.0067335 (+0.0042038) | 0.0025297 → 0.0067335 (+0.0042038) | 0.0025297 → 0.0067335 (+0.0042038) | 0.30232 → 0.053404 (+-0.24892) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65994 → 0.65915 (+-0.0007843) | 0.65905 → 0.65898 (+-7.07e-5) | 0.65905 → 0.6589 (+-0.0001439) | 0.4218 → 0.57245 (+0.15065) | 0.01512 → 0.065454 (+0.050335) | 0.01512 → 0.016652 (+0.0015325) | 0.01512 → 0.016652 (+0.0015325) | 0.01512 → 0.016652 (+0.0015325) | 0.01512 → 0.016652 (+0.0015325) | 0.01512 → 0.016652 (+0.0015325) | 0.01512 → 0.016652 (+0.0015325) | 0.20053 → 0.016652 (+-0.18388) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53956 → 0.53555 (+-0.0040109) | 0.53911 → 0.53838 (+-0.0007382) | 0.53911 → 0.5389 (+-0.0002132) | 0.53911 → 0.5389 (+-0.0002132) | 0.3185 → 0.48019 (+0.16168) | 0.057279 → 0.22949 (+0.17221) | 0.0019122 → 0.0053051 (+0.0033929) | 0.0019122 → 0.0053051 (+0.0033929) | 0.0019122 → 0.0053051 (+0.0033929) | 0.0019122 → 0.0053051 (+0.0033929) | 0.0019122 → 0.0053051 (+0.0033929) | 0.0019122 → 0.0053051 (+0.0033929) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.5394 → 0.53471 (+-0.0046862) | 0.53909 → 0.53802 (+-0.001069) | 0.53909 → 0.53885 (+-0.000236) | 0.53909 → 0.53885 (+-0.000236) | 0.31754 → 0.47044 (+0.1529) | 0.053729 → 0.22834 (+0.17461) | 0.00087154 → 0.0020505 (+0.001179) | 0.00087154 → 0.0020505 (+0.001179) | 0.00087154 → 0.0020505 (+0.001179) | 0.00087154 → 0.0020505 (+0.001179) | 0.00087154 → 0.0020505 (+0.001179) | 0.00087154 → 0.0020505 (+0.001179) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53848 → 0.53095 (+-0.0075327) | 0.53902 → 0.5361 (+-0.0029243) | 0.53902 → 0.53872 (+-0.0003013) | 0.53902 → 0.53875 (+-0.0002659) | 0.31369 → 0.44884 (+0.13515) | 0.059728 → 0.22989 (+0.17016) | 0.007268 → 0.0038714 (+-0.0033966) | 0.007268 → 0.0038714 (+-0.0033966) | 0.007268 → 0.0038714 (+-0.0033966) | 0.007268 → 0.0038714 (+-0.0033966) | 0.007268 → 0.0038714 (+-0.0033966) | 0.007268 → 0.0038714 (+-0.0033966) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59997 → 0.5991 (+-0.0008667) | 0.59916 → 0.5991 (+-6.21e-5) | 0.59916 → 0.59902 (+-0.000133) | 0.57924 → 0.59902 (+0.019788) | 0.11272 → 0.34584 (+0.23312) | 0.0052222 → 0.0041902 (+-0.001032) | 0.0052222 → 0.0041902 (+-0.001032) | 0.0052222 → 0.0041902 (+-0.001032) | 0.0052222 → 0.0041902 (+-0.001032) | 0.0052222 → 0.0041902 (+-0.001032) | 0.0052222 → 0.0041902 (+-0.001032) | 0.0052222 → 0.0041902 (+-0.001032) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59994 → 0.59886 (+-0.0010808) | 0.59912 → 0.59904 (+-7.34e-5) | 0.59912 → 0.59896 (+-0.0001573) | 0.57251 → 0.59896 (+0.026451) | 0.14522 → 0.36276 (+0.21754) | 0.012961 → 0.022216 (+0.0092546) | 0.012961 → 0.0091922 (+-0.0037692) | 0.012961 → 0.0091922 (+-0.0037692) | 0.012961 → 0.0091922 (+-0.0037692) | 0.012961 → 0.0091922 (+-0.0037692) | 0.012961 → 0.0091922 (+-0.0037692) | 0.012961 → 0.0091922 (+-0.0037692) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.5997 → 0.5974 (+-0.0023015) | 0.59903 → 0.59894 (+-8.6e-5) | 0.59903 → 0.59885 (+-0.000179) | 0.55581 → 0.59885 (+0.043047) | 0.19381 → 0.3744 (+0.18059) | 0.0014684 → 0.072759 (+0.07129) | 0.0014684 → 0.0015396 (+7.1245e-5) | 0.0014684 → 0.0015396 (+7.1245e-5) | 0.0014684 → 0.0015396 (+7.1245e-5) | 0.0014684 → 0.0015396 (+7.1245e-5) | 0.0014684 → 0.0015396 (+7.1245e-5) | 0.0014684 → 0.0015396 (+7.1245e-5) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65998 → 0.65902 (+-0.0009541) | 0.65919 → 0.65902 (+-0.0001612) | 0.65919 → 0.65901 (+-0.0001711) | 0.53003 → 0.65097 (+0.12093) | 0.0028106 → 0.15127 (+0.14846) | 0.0028106 → 0.015392 (+0.012581) | 0.0028106 → 0.015392 (+0.012581) | 0.0028106 → 0.015392 (+0.012581) | 0.0028106 → 0.015392 (+0.012581) | 0.0028106 → 0.015392 (+0.012581) | 0.0028106 → 0.015392 (+0.012581) | 0.12894 → 0.015392 (+-0.11354) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65997 → 0.65906 (+-0.0009102) | 0.65913 → 0.65906 (+-7.44e-5) | 0.65913 → 0.65896 (+-0.0001717) | 0.53804 → 0.64866 (+0.11062) | 0.013263 → 0.20723 (+0.19397) | 0.013263 → 0.0017374 (+-0.011525) | 0.013263 → 0.0017374 (+-0.011525) | 0.013263 → 0.0017374 (+-0.011525) | 0.013263 → 0.0017374 (+-0.011525) | 0.013263 → 0.0017374 (+-0.011525) | 0.013263 → 0.0017374 (+-0.011525) | 0.067465 → 0.0017374 (+-0.065728) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65991 → 0.65892 (+-0.000999) | 0.65903 → 0.65893 (+-0.0001034) | 0.65903 → 0.65889 (+-0.0001475) | 0.5292 → 0.63723 (+0.10803) | 0.056957 → 0.27042 (+0.21346) | 0.00051046 → 0.014378 (+0.013867) | 0.00051046 → 0.014378 (+0.013867) | 0.00051046 → 0.014378 (+0.013867) | 0.00051046 → 0.014378 (+0.013867) | 0.00051046 → 0.014378 (+0.013867) | 0.00051046 → 0.014378 (+0.013867) | 0.00051046 → 0.014378 (+0.013867) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53926 → 0.53551 (+-0.0037421) | 0.5391 → 0.53795 (+-0.0011518) | 0.53908 → 0.53893 (+-0.0001545) | 0.53908 → 0.53893 (+-0.0001545) | 0.3803 → 0.50728 (+0.12697) | 0.062314 → 0.24839 (+0.18607) | 0.0028581 → 0.012561 (+0.0097031) | 0.0028581 → 0.0073004 (+0.0044423) | 0.0028581 → 0.0073004 (+0.0044423) | 0.0028581 → 0.0073004 (+0.0044423) | 0.0028581 → 0.0073004 (+0.0044423) | 0.0028581 → 0.0073004 (+0.0044423) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53887 → 0.53432 (+-0.0045512) | 0.53906 → 0.53735 (+-0.001716) | 0.53906 → 0.53889 (+-0.000169) | 0.53906 → 0.53889 (+-0.000169) | 0.36155 → 0.48949 (+0.12795) | 0.059009 → 0.23875 (+0.17974) | 0.00027371 → 0.0084754 (+0.0082017) | 0.00027371 → 0.0066276 (+0.0063539) | 0.00027371 → 0.0066276 (+0.0063539) | 0.00027371 → 0.0066276 (+0.0063539) | 0.00027371 → 0.0066276 (+0.0063539) | 0.00027371 → 0.0066276 (+0.0063539) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53825 → 0.53247 (+-0.0057811) | 0.53901 → 0.53651 (+-0.002497) | 0.539 → 0.53827 (+-0.0007264) | 0.539 → 0.53878 (+-0.000219) | 0.36022 → 0.47887 (+0.11865) | 0.070684 → 0.24902 (+0.17833) | 0.0055488 → 0.0028294 (+-0.0027194) | 0.0055488 → 0.0028294 (+-0.0027194) | 0.0055488 → 0.0028294 (+-0.0027194) | 0.0055488 → 0.0028294 (+-0.0027194) | 0.0055488 → 0.0028294 (+-0.0027194) | 0.0055488 → 0.0028294 (+-0.0027194) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59989 → 0.59911 (+-0.0007812) | 0.59913 → 0.59906 (+-7.28e-5) | 0.59913 → 0.59894 (+-0.0001924) | 0.59913 → 0.59894 (+-0.0001924) | 0.15083 → 0.37586 (+0.22503) | 0.012585 → 0.013856 (+0.001271) | 0.012585 → 0.00069445 (+-0.011891) | 0.012585 → 0.00069445 (+-0.011891) | 0.012585 → 0.00069445 (+-0.011891) | 0.012585 → 0.00069445 (+-0.011891) | 0.012585 → 0.00069445 (+-0.011891) | 0.012585 → 0.00069445 (+-0.011891) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59978 → 0.59861 (+-0.0011666) | 0.59908 → 0.59902 (+-6.15e-5) | 0.59908 → 0.5989 (+-0.0001829) | 0.59908 → 0.5989 (+-0.0001829) | 0.16868 → 0.37798 (+0.2093) | 0.0092861 → 0.013851 (+0.0045653) | 0.0092861 → 6.6177e-5 (+-0.0092199) | 0.0092861 → 6.6177e-5 (+-0.0092199) | 0.0092861 → 6.6177e-5 (+-0.0092199) | 0.0092861 → 6.6177e-5 (+-0.0092199) | 0.0092861 → 6.6177e-5 (+-0.0092199) | 0.0092861 → 6.6177e-5 (+-0.0092199) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59955 → 0.59764 (+-0.0019033) | 0.599 → 0.59891 (+-8.93e-5) | 0.599 → 0.59879 (+-0.0002048) | 0.59021 → 0.59879 (+0.0085863) | 0.21387 → 0.40441 (+0.19054) | 0.0050881 → 0.065461 (+0.060372) | 0.0050881 → 0.0021221 (+-0.0029661) | 0.0050881 → 0.0021221 (+-0.0029661) | 0.0050881 → 0.0021221 (+-0.0029661) | 0.0050881 → 0.0021221 (+-0.0029661) | 0.0050881 → 0.0021221 (+-0.0029661) | 0.0050881 → 0.0021221 (+-0.0029661) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65997 → 0.65939 (+-0.0005829) | 0.65915 → 0.65905 (+-9.84e-5) | 0.65915 → 0.65895 (+-0.0001994) | 0.59886 → 0.65895 (+0.060096) | 0.0072746 → 0.15937 (+0.1521) | 0.0072746 → 0.0032743 (+-0.0040003) | 0.0072746 → 0.0032743 (+-0.0040003) | 0.0072746 → 0.0032743 (+-0.0040003) | 0.0072746 → 0.0032743 (+-0.0040003) | 0.0072746 → 0.0032743 (+-0.0040003) | 0.0072746 → 0.0032743 (+-0.0040003) | 0.14336 → 0.0032743 (+-0.14009) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65995 → 0.65924 (+-0.0007053) | 0.65909 → 0.659 (+-9.08e-5) | 0.65909 → 0.6589 (+-0.0001831) | 0.59664 → 0.6589 (+0.062263) | 0.0016012 → 0.2005 (+0.1989) | 0.0016012 → 0.0069878 (+0.0053866) | 0.0016012 → 0.0069878 (+0.0053866) | 0.0016012 → 0.0069878 (+0.0053866) | 0.0016012 → 0.0069878 (+0.0053866) | 0.0016012 → 0.0069878 (+0.0053866) | 0.0016012 → 0.0069878 (+0.0053866) | 0.069822 → 0.0069878 (+-0.062835) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65984 → 0.65903 (+-0.0008098) | 0.65899 → 0.65888 (+-0.0001122) | 0.65899 → 0.65878 (+-0.00021) | 0.59355 → 0.65878 (+0.065232) | 0.045232 → 0.27576 (+0.23053) | 0.00054882 → 0.00045435 (+-9.4465e-5) | 0.00054882 → 0.00045435 (+-9.4465e-5) | 0.00054882 → 0.00045435 (+-9.4465e-5) | 0.00054882 → 0.00045435 (+-9.4465e-5) | 0.00054882 → 0.00045435 (+-9.4465e-5) | 0.00054882 → 0.00045435 (+-9.4465e-5) | 0.00054882 → 0.00045435 (+-9.4465e-5) |

### channel-eye link leg: T-18, columns 25–36 of 41

| Corner | `eye_mx_05` (V) | `eye_mx_06` (V) | `eye_mx_07` (V) | `eye_mx_08` (V) | `eye_mx_09` (V) | `eye_mx_10` (V) | `eye_mx_11` (V) | `eye_mx_12` (V) | `eye_mx_13` (V) | `eye_mx_14` (V) | `eye_mx_15` (V) | `eye_mx_16` (V) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0045569 → 0.0017111 (+-0.0028458) | 0.25082 → 0.0017111 (+-0.24911) | 0.42643 → 0.23957 (+-0.18687) | 0.50305 → 0.40069 (+-0.10236) | 0.52769 → 0.4826 (+-0.045093) | 0.53572 → 0.51602 (+-0.0197) | 0.53866 → 0.53072 (+-0.0079391) | 0.53953 → 0.5362 (+-0.0033307) | 0.53953 → 0.53848 (+-0.0010452) | 0.53953 → 0.53891 (+-0.0006203) | 0.53953 → 0.53891 (+-0.0006203) | 0.53953 → 0.53891 (+-0.0006203) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 6.495e-5 → 0.00535 (+0.0052851) | 0.24772 → 0.00535 (+-0.24237) | 0.42211 → 0.23906 (+-0.18306) | 0.49829 → 0.39754 (+-0.10075) | 0.52511 → 0.47925 (+-0.045862) | 0.53446 → 0.51378 (+-0.020678) | 0.53814 → 0.52952 (+-0.0086249) | 0.5393 → 0.53545 (+-0.0038549) | 0.5393 → 0.53812 (+-0.0011859) | 0.5393 → 0.53886 (+-0.0004404) | 0.5393 → 0.53886 (+-0.0004404) | 0.5393 → 0.53886 (+-0.0004404) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.006696 → 0.0016015 (+-0.0050945) | 0.22045 → 0.0016015 (+-0.21885) | 0.39529 → 0.21831 (+-0.17699) | 0.48275 → 0.37397 (+-0.10878) | 0.51841 → 0.46121 (+-0.057203) | 0.53156 → 0.50262 (+-0.028946) | 0.53703 → 0.5236 (+-0.013425) | 0.53883 → 0.53218 (+-0.006648) | 0.53903 → 0.53669 (+-0.0023358) | 0.53903 → 0.53857 (+-0.0004618) | 0.53903 → 0.53876 (+-0.0002685) | 0.53903 → 0.53876 (+-0.0002685) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.2567 → 0.0035955 (+-0.25311) | 0.50282 → 0.323 (+-0.17983) | 0.57106 → 0.49498 (+-0.076081) | 0.59191 → 0.56445 (+-0.027462) | 0.59769 → 0.587 (+-0.01069) | 0.59932 → 0.59527 (+-0.0040473) | 0.59981 → 0.59822 (+-0.0015939) | 0.59993 → 0.59931 (+-0.0006277) | 0.59993 → 0.59931 (+-0.0006277) | 0.59993 → 0.59931 (+-0.0006277) | 0.59993 → 0.59931 (+-0.0006277) | 0.59993 → 0.59931 (+-0.0006277) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.22647 → 0.0080511 (+-0.21842) | 0.48254 → 0.28971 (+-0.19283) | 0.56187 → 0.47531 (+-0.086565) | 0.58818 → 0.55457 (+-0.033613) | 0.59635 → 0.58286 (+-0.013487) | 0.59882 → 0.59349 (+-0.0053325) | 0.59965 → 0.5974 (+-0.0022474) | 0.59988 → 0.59897 (+-0.0009053) | 0.59988 → 0.59903 (+-0.0008493) | 0.59988 → 0.59903 (+-0.0008493) | 0.59988 → 0.59903 (+-0.0008493) | 0.59988 → 0.59903 (+-0.0008493) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.16988 → 0.00043656 (+-0.16945) | 0.42797 → 0.22888 (+-0.19909) | 0.54056 → 0.42757 (+-0.11298) | 0.58054 → 0.52722 (+-0.053325) | 0.59379 → 0.56963 (+-0.024168) | 0.59777 → 0.58696 (+-0.010813) | 0.59928 → 0.59483 (+-0.0044463) | 0.59973 → 0.59764 (+-0.0020962) | 0.59973 → 0.59893 (+-0.000806) | 0.59973 → 0.59893 (+-0.000806) | 0.59973 → 0.59893 (+-0.000806) | 0.59973 → 0.59893 (+-0.000806) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.49966 → 0.26041 (+-0.23925) | 0.62126 → 0.5424 (+-0.078855) | 0.65027 → 0.61824 (+-0.032033) | 0.65751 → 0.64771 (+-0.0097981) | 0.65942 → 0.65532 (+-0.0041052) | 0.65983 → 0.6584 (+-0.0014288) | 0.65994 → 0.65938 (+-0.0005578) | 0.65998 → 0.65945 (+-0.0005335) | 0.65998 → 0.65945 (+-0.0005335) | 0.65998 → 0.65945 (+-0.0005335) | 0.65998 → 0.65945 (+-0.0005335) | 0.65998 → 0.65945 (+-0.0005335) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.45333 → 0.20563 (+-0.2477) | 0.60513 → 0.50399 (+-0.10114) | 0.64481 → 0.60332 (+-0.041489) | 0.65572 → 0.64221 (+-0.013508) | 0.65886 → 0.65331 (+-0.0055551) | 0.65964 → 0.65743 (+-0.0022069) | 0.65991 → 0.65904 (+-0.0008646) | 0.65997 → 0.6594 (+-0.0005712) | 0.65997 → 0.6594 (+-0.0005712) | 0.65997 → 0.6594 (+-0.0005712) | 0.65997 → 0.6594 (+-0.0005712) | 0.65997 → 0.6594 (+-0.0005712) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.36375 → 0.12036 (+-0.24339) | 0.56785 → 0.42406 (+-0.14379) | 0.63342 → 0.56498 (+-0.068439) | 0.6519 → 0.62441 (+-0.027491) | 0.65751 → 0.64607 (+-0.011449) | 0.6592 → 0.65448 (+-0.0047219) | 0.65976 → 0.65792 (+-0.001845) | 0.6599 → 0.65902 (+-0.0008848) | 0.6599 → 0.65902 (+-0.0008848) | 0.6599 → 0.65902 (+-0.0008848) | 0.6599 → 0.65902 (+-0.0008848) | 0.6599 → 0.65902 (+-0.0008848) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0015198 → 2.7563e-5 (+-0.0014923) | 0.0015198 → 2.7563e-5 (+-0.0014923) | 0.22366 → 2.7563e-5 (+-0.22363) | 0.39886 → 0.17167 (+-0.22719) | 0.48636 → 0.33962 (+-0.14674) | 0.51879 → 0.44123 (+-0.077561) | 0.53208 → 0.49842 (+-0.033658) | 0.53678 → 0.5211 (+-0.015686) | 0.53881 → 0.53219 (+-0.0066172) | 0.53903 → 0.53669 (+-0.0023442) | 0.53903 → 0.53838 (+-0.0006514) | 0.53903 → 0.53857 (+-0.0004553) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00067102 → 0.00044698 (+-0.00022404) | 0.00067415 → 0.00044698 (+-0.00022717) | 0.21569 → 0.00044698 (+-0.21525) | 0.38971 → 0.16519 (+-0.22453) | 0.4803 → 0.33159 (+-0.14871) | 0.51412 → 0.43457 (+-0.079548) | 0.5297 → 0.49396 (+-0.03574) | 0.53556 → 0.51849 (+-0.017061) | 0.53825 → 0.53085 (+-0.0074029) | 0.53901 → 0.53585 (+-0.0031573) | 0.53901 → 0.538 (+-0.0010036) | 0.53901 → 0.53853 (+-0.0004824) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.0075806 → 0.0031368 (+-0.0044438) | 0.0080911 → 0.0031368 (+-0.0049542) | 0.19629 → 0.0031368 (+-0.19316) | 0.36346 → 0.15449 (+-0.20896) | 0.46075 → 0.31156 (+-0.14919) | 0.50546 → 0.41504 (+-0.090418) | 0.52644 → 0.47962 (+-0.046817) | 0.53391 → 0.50943 (+-0.024484) | 0.53745 → 0.5258 (+-0.011658) | 0.53889 → 0.53309 (+-0.0057961) | 0.53896 → 0.53668 (+-0.0022772) | 0.53896 → 0.53819 (+-0.0007635) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.016563 → 0.0034319 (+-0.013131) | 0.34514 → 0.065637 (+-0.2795) | 0.51645 → 0.33018 (+-0.18627) | 0.57217 → 0.49118 (+-0.080994) | 0.59054 → 0.55862 (+-0.031925) | 0.59665 → 0.58397 (+-0.012679) | 0.59894 → 0.59376 (+-0.0051786) | 0.59962 → 0.5972 (+-0.0024182) | 0.59962 → 0.59875 (+-0.0008665) | 0.59962 → 0.59888 (+-0.0007422) | 0.59962 → 0.59888 (+-0.0007422) | 0.59962 → 0.59888 (+-0.0007422) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.012707 → 0.00085201 (+-0.011855) | 0.29967 → 0.024038 (+-0.27563) | 0.49003 → 0.28701 (+-0.20302) | 0.56118 → 0.46271 (+-0.098476) | 0.58571 → 0.5449 (+-0.040812) | 0.5945 → 0.57759 (+-0.016918) | 0.59809 → 0.59088 (+-0.0072177) | 0.59927 → 0.59587 (+-0.0033952) | 0.59927 → 0.59804 (+-0.0012296) | 0.59927 → 0.5988 (+-0.0004695) | 0.59927 → 0.5988 (+-0.0004695) | 0.59927 → 0.5988 (+-0.0004695) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 3.4104e-5 → 0.0023389 (+0.0023048) | 0.22953 → 0.004696 (+-0.22483) | 0.43625 → 0.22378 (+-0.21247) | 0.53871 → 0.40913 (+-0.12958) | 0.57788 → 0.51273 (+-0.065153) | 0.59082 → 0.56016 (+-0.030657) | 0.59653 → 0.58314 (+-0.013383) | 0.59856 → 0.59222 (+-0.0063386) | 0.599 → 0.59681 (+-0.002191) | 0.599 → 0.59851 (+-0.0004911) | 0.599 → 0.59864 (+-0.0003628) | 0.599 → 0.59864 (+-0.0003628) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.3037 → 0.01581 (+-0.28789) | 0.56939 → 0.37808 (+-0.1913) | 0.63186 → 0.55963 (+-0.072236) | 0.65163 → 0.62783 (+-0.023802) | 0.65752 → 0.64748 (+-0.010042) | 0.65922 → 0.65494 (+-0.0042724) | 0.65978 → 0.65807 (+-0.0017139) | 0.65991 → 0.65923 (+-0.000683) | 0.65991 → 0.65923 (+-0.000683) | 0.65991 → 0.65923 (+-0.000683) | 0.65991 → 0.65923 (+-0.000683) | 0.65991 → 0.65923 (+-0.000683) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.22983 → 0.0098534 (+-0.21998) | 0.52955 → 0.30157 (+-0.22799) | 0.61751 → 0.52036 (+-0.097153) | 0.64595 → 0.6113 (+-0.034648) | 0.65541 → 0.64092 (+-0.014489) | 0.65842 → 0.65218 (+-0.006243) | 0.6595 → 0.65671 (+-0.0027954) | 0.65982 → 0.65874 (+-0.0010719) | 0.65982 → 0.65897 (+-0.0008446) | 0.65982 → 0.65897 (+-0.0008446) | 0.65982 → 0.65897 (+-0.0008446) | 0.65982 → 0.65897 (+-0.0008446) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.13508 → 0.0035118 (+-0.13157) | 0.44251 → 0.19848 (+-0.24404) | 0.58743 → 0.44241 (+-0.14501) | 0.63564 → 0.57023 (+-0.065412) | 0.65124 → 0.62357 (+-0.027664) | 0.65664 → 0.6447 (+-0.011936) | 0.65884 → 0.65405 (+-0.0047901) | 0.65955 → 0.65739 (+-0.0021661) | 0.65955 → 0.65883 (+-0.0007207) | 0.65955 → 0.65883 (+-0.0007207) | 0.65955 → 0.65883 (+-0.0007207) | 0.65955 → 0.65883 (+-0.0007207) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.19532 → 0.00041531 (+-0.19491) | 0.43885 → 0.27453 (+-0.16432) | 0.51079 → 0.43168 (+-0.079105) | 0.53233 → 0.50076 (+-0.031564) | 0.53802 → 0.52497 (+-0.013059) | 0.53943 → 0.53448 (+-0.0049508) | 0.53986 → 0.53806 (+-0.0018013) | 0.53996 → 0.53915 (+-0.0008084) | 0.53996 → 0.53915 (+-0.0008084) | 0.53996 → 0.53915 (+-0.0008084) | 0.53996 → 0.53915 (+-0.0008084) | 0.53996 → 0.53915 (+-0.0008084) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.19675 → 0.0005294 (+-0.19622) | 0.42859 → 0.26744 (+-0.16116) | 0.50525 → 0.42402 (+-0.08123) | 0.52992 → 0.4955 (+-0.034419) | 0.53715 → 0.5223 (+-0.014851) | 0.53912 → 0.53304 (+-0.0060775) | 0.53976 → 0.53746 (+-0.0023013) | 0.53992 → 0.53885 (+-0.0010687) | 0.53992 → 0.53909 (+-0.0008276) | 0.53992 → 0.53909 (+-0.0008276) | 0.53992 → 0.53909 (+-0.0008276) | 0.53992 → 0.53909 (+-0.0008276) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.17586 → 0.0054598 (+-0.1704) | 0.39199 → 0.23501 (+-0.15698) | 0.4856 → 0.3942 (+-0.091399) | 0.52083 → 0.47613 (+-0.044702) | 0.53345 → 0.51204 (+-0.02141) | 0.53759 → 0.52758 (+-0.010006) | 0.53919 → 0.53486 (+-0.0043319) | 0.53967 → 0.53754 (+-0.0021319) | 0.53967 → 0.53901 (+-0.0006672) | 0.53967 → 0.53901 (+-0.0006672) | 0.53967 → 0.53901 (+-0.0006672) | 0.53967 → 0.53901 (+-0.0006672) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.4552 → 0.25524 (+-0.19996) | 0.56972 → 0.49311 (+-0.076615) | 0.59341 → 0.56033 (+-0.033084) | 0.59852 → 0.58861 (+-0.0099067) | 0.59972 → 0.59589 (+-0.003827) | 0.59993 → 0.59863 (+-0.0012944) | 0.59997 → 0.59944 (+-0.000523) | 0.59999 → 0.59944 (+-0.0005428) | 0.59999 → 0.59944 (+-0.0005428) | 0.59999 → 0.59944 (+-0.0005428) | 0.59999 → 0.59944 (+-0.0005428) | 0.59999 → 0.59944 (+-0.0005428) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.42845 → 0.2269 (+-0.20156) | 0.55742 → 0.46977 (+-0.087648) | 0.58963 → 0.55009 (+-0.039545) | 0.59739 → 0.58396 (+-0.013432) | 0.59942 → 0.59395 (+-0.0054614) | 0.59986 → 0.59788 (+-0.0019791) | 0.59996 → 0.59928 (+-0.0006816) | 0.59998 → 0.59948 (+-0.000505) | 0.59998 → 0.59948 (+-0.000505) | 0.59998 → 0.59948 (+-0.000505) | 0.59998 → 0.59948 (+-0.000505) | 0.59998 → 0.59948 (+-0.000505) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.36564 → 0.16875 (+-0.19689) | 0.52333 → 0.41479 (+-0.10854) | 0.57668 → 0.52196 (+-0.054721) | 0.59277 → 0.56982 (+-0.02295) | 0.59786 → 0.58776 (+-0.010096) | 0.59929 → 0.59498 (+-0.0043068) | 0.59977 → 0.59807 (+-0.0016952) | 0.59989 → 0.59903 (+-0.0008614) | 0.59989 → 0.59903 (+-0.0008614) | 0.59989 → 0.59903 (+-0.0008614) | 0.59989 → 0.59903 (+-0.0008614) | 0.59989 → 0.59903 (+-0.0008614) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.60013 → 0.46177 (+-0.13836) | 0.64939 → 0.61003 (+-0.039365) | 0.65819 → 0.64221 (+-0.015983) | 0.65966 → 0.65545 (+-0.0042119) | 0.65987 → 0.65844 (+-0.0014289) | 0.65996 → 0.6593 (+-0.000662) | 0.65997 → 0.6593 (+-0.0006774) | 0.65999 → 0.6593 (+-0.0006887) | 0.65999 → 0.6593 (+-0.0006887) | 0.65999 → 0.6593 (+-0.0006887) | 0.65999 → 0.6593 (+-0.0006887) | 0.65999 → 0.6593 (+-0.0006887) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.57325 → 0.41897 (+-0.15428) | 0.64148 → 0.58957 (+-0.051907) | 0.65639 → 0.63461 (+-0.021782) | 0.65922 → 0.65251 (+-0.0067047) | 0.65982 → 0.65741 (+-0.0024062) | 0.65994 → 0.65913 (+-0.0008077) | 0.65997 → 0.65933 (+-0.0006373) | 0.65999 → 0.65933 (+-0.000651) | 0.65999 → 0.65933 (+-0.000651) | 0.65999 → 0.65933 (+-0.000651) | 0.65999 → 0.65933 (+-0.000651) | 0.65999 → 0.65933 (+-0.000651) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.51096 → 0.33999 (+-0.17097) | 0.61797 → 0.54137 (+-0.076606) | 0.64902 → 0.61403 (+-0.034985) | 0.65692 → 0.64347 (+-0.013446) | 0.65917 → 0.65379 (+-0.0053838) | 0.65973 → 0.65758 (+-0.0021488) | 0.65989 → 0.65914 (+-0.000747) | 0.65994 → 0.65915 (+-0.0007843) | 0.65994 → 0.65915 (+-0.0007843) | 0.65994 → 0.65915 (+-0.0007843) | 0.65994 → 0.65915 (+-0.0007843) | 0.65994 → 0.65915 (+-0.0007843) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0019122 → 0.0053051 (+0.0033929) | 0.23838 → 0.013332 (+-0.22505) | 0.41372 → 0.23278 (+-0.18094) | 0.49757 → 0.39322 (+-0.10435) | 0.52664 → 0.47677 (+-0.049867) | 0.53552 → 0.51333 (+-0.022193) | 0.53871 → 0.52934 (+-0.0093662) | 0.53956 → 0.53555 (+-0.0040109) | 0.53956 → 0.53838 (+-0.0011873) | 0.53956 → 0.5389 (+-0.0006623) | 0.53956 → 0.5389 (+-0.0006623) | 0.53956 → 0.5389 (+-0.0006623) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00087154 → 0.0020505 (+0.001179) | 0.23463 → 0.016678 (+-0.21796) | 0.40891 → 0.23183 (+-0.17707) | 0.49347 → 0.38966 (+-0.1038) | 0.52446 → 0.47334 (+-0.051121) | 0.53452 → 0.51093 (+-0.023592) | 0.53831 → 0.52804 (+-0.010275) | 0.5394 → 0.53471 (+-0.0046862) | 0.5394 → 0.53802 (+-0.0013781) | 0.5394 → 0.53885 (+-0.0005477) | 0.5394 → 0.53885 (+-0.0005477) | 0.5394 → 0.53885 (+-0.0005477) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.007268 → 0.0038714 (+-0.0033966) | 0.20632 → 0.0091347 (+-0.19719) | 0.38078 → 0.21059 (+-0.17019) | 0.47396 → 0.36447 (+-0.10949) | 0.51439 → 0.45407 (+-0.060321) | 0.52966 → 0.49851 (+-0.031143) | 0.53624 → 0.5214 (+-0.014848) | 0.53848 → 0.53095 (+-0.0075327) | 0.53902 → 0.5361 (+-0.0029243) | 0.53902 → 0.53872 (+-0.0003069) | 0.53902 → 0.53875 (+-0.0002715) | 0.53902 → 0.53875 (+-0.0002715) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.25167 → 0.011171 (+-0.2405) | 0.49622 → 0.32427 (+-0.17194) | 0.57337 → 0.49008 (+-0.083294) | 0.59331 → 0.56287 (+-0.030437) | 0.59847 → 0.58602 (+-0.01245) | 0.59958 → 0.59519 (+-0.0043942) | 0.5999 → 0.59838 (+-0.0015265) | 0.59997 → 0.5991 (+-0.0008667) | 0.59997 → 0.5991 (+-0.0008667) | 0.59997 → 0.5991 (+-0.0008667) | 0.59997 → 0.5991 (+-0.0008667) | 0.59997 → 0.5991 (+-0.0008667) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.21936 → 0.0091922 (+-0.21017) | 0.47148 → 0.2899 (+-0.18158) | 0.56322 → 0.46936 (+-0.093857) | 0.58982 → 0.55235 (+-0.037477) | 0.59736 → 0.58155 (+-0.015807) | 0.59922 → 0.59296 (+-0.0062688) | 0.5998 → 0.59759 (+-0.0022095) | 0.59994 → 0.59886 (+-0.0010808) | 0.59994 → 0.59904 (+-0.0008921) | 0.59994 → 0.59904 (+-0.0008921) | 0.59994 → 0.59904 (+-0.0008921) | 0.59994 → 0.59904 (+-0.0008921) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.16112 → 0.0015396 (+-0.15958) | 0.41326 → 0.22672 (+-0.18654) | 0.53405 → 0.41996 (+-0.11409) | 0.57771 → 0.52302 (+-0.054697) | 0.59277 → 0.56732 (+-0.025449) | 0.59748 → 0.58579 (+-0.011698) | 0.5992 → 0.59432 (+-0.0048776) | 0.5997 → 0.5974 (+-0.0023015) | 0.5997 → 0.59894 (+-0.0007589) | 0.5997 → 0.59894 (+-0.0007589) | 0.5997 → 0.59894 (+-0.0007589) | 0.5997 → 0.59894 (+-0.0007589) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.49657 → 0.25918 (+-0.23739) | 0.62735 → 0.54105 (+-0.086293) | 0.65349 → 0.61684 (+-0.036654) | 0.65856 → 0.64814 (+-0.010419) | 0.6597 → 0.65591 (+-0.0037902) | 0.6599 → 0.65861 (+-0.001297) | 0.65997 → 0.65902 (+-0.0009414) | 0.65998 → 0.65902 (+-0.0009541) | 0.65998 → 0.65902 (+-0.0009541) | 0.65998 → 0.65902 (+-0.0009541) | 0.65998 → 0.65902 (+-0.0009541) | 0.65998 → 0.65902 (+-0.0009541) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.44285 → 0.20437 (+-0.23848) | 0.60817 → 0.50119 (+-0.10697) | 0.64851 → 0.60112 (+-0.047384) | 0.65729 → 0.64166 (+-0.015631) | 0.65935 → 0.65331 (+-0.0060384) | 0.65983 → 0.65777 (+-0.002054) | 0.65996 → 0.65906 (+-0.0008991) | 0.65997 → 0.65906 (+-0.0009102) | 0.65997 → 0.65906 (+-0.0009102) | 0.65997 → 0.65906 (+-0.0009102) | 0.65997 → 0.65906 (+-0.0009102) | 0.65997 → 0.65906 (+-0.0009102) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.35219 → 0.12207 (+-0.23013) | 0.56004 → 0.41855 (+-0.14149) | 0.63106 → 0.56112 (+-0.069943) | 0.65155 → 0.62251 (+-0.029032) | 0.6576 → 0.64529 (+-0.012312) | 0.65926 → 0.65417 (+-0.0050897) | 0.65979 → 0.65783 (+-0.0019536) | 0.65991 → 0.65892 (+-0.000999) | 0.65991 → 0.65893 (+-0.0009831) | 0.65991 → 0.65893 (+-0.0009831) | 0.65991 → 0.65893 (+-0.0009831) | 0.65991 → 0.65893 (+-0.0009831) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.0028581 → 0.0073004 (+0.0044423) | 0.25232 → 0.0073004 (+-0.24502) | 0.41968 → 0.24253 (+-0.17715) | 0.49556 → 0.40679 (+-0.088772) | 0.52405 → 0.48415 (+-0.039902) | 0.53406 → 0.51524 (+-0.018819) | 0.53801 → 0.52997 (+-0.008041) | 0.53926 → 0.53551 (+-0.0037421) | 0.53926 → 0.53795 (+-0.0013102) | 0.53926 → 0.53893 (+-0.0003265) | 0.53926 → 0.53893 (+-0.0003265) | 0.53926 → 0.53893 (+-0.0003265) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.00027371 → 0.0066276 (+0.0063539) | 0.24472 → 0.0066276 (+-0.2381) | 0.40935 → 0.2364 (+-0.17295) | 0.48818 → 0.39969 (+-0.088488) | 0.52012 → 0.47735 (+-0.042774) | 0.53208 → 0.51094 (+-0.021133) | 0.53716 → 0.52762 (+-0.0095381) | 0.53887 → 0.53432 (+-0.0045512) | 0.53906 → 0.53735 (+-0.001716) | 0.53906 → 0.53889 (+-0.0001738) | 0.53906 → 0.53889 (+-0.0001738) | 0.53906 → 0.53889 (+-0.0001738) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.0055488 → 0.0028294 (+-0.0027194) | 0.22154 → 0.0084317 (+-0.21311) | 0.39421 → 0.21408 (+-0.18013) | 0.47829 → 0.37484 (+-0.10344) | 0.51479 → 0.46298 (+-0.051813) | 0.5293 → 0.50376 (+-0.025545) | 0.53589 → 0.52422 (+-0.011661) | 0.53825 → 0.53247 (+-0.0057811) | 0.53901 → 0.53651 (+-0.002497) | 0.53901 → 0.53827 (+-0.0007338) | 0.53901 → 0.53878 (+-0.0002264) | 0.53901 → 0.53878 (+-0.0002264) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.26194 → 0.00069445 (+-0.26124) | 0.4904 → 0.32121 (+-0.16919) | 0.56493 → 0.49589 (+-0.069037) | 0.58931 → 0.56133 (+-0.02798) | 0.5968 → 0.58485 (+-0.011948) | 0.59895 → 0.59397 (+-0.0049876) | 0.59971 → 0.59771 (+-0.0020049) | 0.59989 → 0.59911 (+-0.0007812) | 0.59989 → 0.59911 (+-0.0007812) | 0.59989 → 0.59911 (+-0.0007812) | 0.59989 → 0.59911 (+-0.0007812) | 0.59989 → 0.59911 (+-0.0007812) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.22652 → 6.6177e-5 (+-0.22645) | 0.4653 → 0.28311 (+-0.18219) | 0.55307 → 0.47476 (+-0.078309) | 0.58419 → 0.55004 (+-0.034155) | 0.59483 → 0.57937 (+-0.015465) | 0.59817 → 0.59144 (+-0.0067292) | 0.59943 → 0.59656 (+-0.0028703) | 0.59978 → 0.59861 (+-0.0011666) | 0.59978 → 0.59902 (+-0.0007641) | 0.59978 → 0.59902 (+-0.0007641) | 0.59978 → 0.59902 (+-0.0007641) | 0.59978 → 0.59902 (+-0.0007641) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.16618 → 0.0021221 (+-0.16406) | 0.42841 → 0.22089 (+-0.20752) | 0.53466 → 0.42718 (+-0.10748) | 0.57587 → 0.52699 (+-0.048877) | 0.59131 → 0.56979 (+-0.021527) | 0.59668 → 0.58691 (+-0.0097645) | 0.59885 → 0.59454 (+-0.0043086) | 0.59955 → 0.59764 (+-0.0019033) | 0.59955 → 0.59891 (+-0.0006394) | 0.59955 → 0.59891 (+-0.0006394) | 0.59955 → 0.59891 (+-0.0006394) | 0.59955 → 0.59891 (+-0.0006394) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.48957 → 0.26257 (+-0.22699) | 0.61397 → 0.53807 (+-0.075907) | 0.64777 → 0.61345 (+-0.034325) | 0.65654 → 0.64501 (+-0.011525) | 0.65911 → 0.65419 (+-0.004918) | 0.65973 → 0.65795 (+-0.001776) | 0.65991 → 0.65921 (+-0.0007035) | 0.65997 → 0.65939 (+-0.0005829) | 0.65997 → 0.65939 (+-0.0005829) | 0.65997 → 0.65939 (+-0.0005829) | 0.65997 → 0.65939 (+-0.0005829) | 0.65997 → 0.65939 (+-0.0005829) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.44472 → 0.20133 (+-0.24339) | 0.59374 → 0.5009 (+-0.09284) | 0.64052 → 0.59713 (+-0.043391) | 0.65397 → 0.63788 (+-0.016096) | 0.65828 → 0.65135 (+-0.0069354) | 0.65943 → 0.65666 (+-0.0027621) | 0.65984 → 0.6587 (+-0.0011422) | 0.65995 → 0.65924 (+-0.0007053) | 0.65995 → 0.65924 (+-0.0007053) | 0.65995 → 0.65924 (+-0.0007053) | 0.65995 → 0.65924 (+-0.0007053) | 0.65995 → 0.65924 (+-0.0007053) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.36369 → 0.10931 (+-0.25439) | 0.5612 → 0.42007 (+-0.14114) | 0.62729 → 0.56377 (+-0.063519) | 0.64892 → 0.62381 (+-0.025112) | 0.65641 → 0.64572 (+-0.010686) | 0.65874 → 0.65406 (+-0.0046798) | 0.65961 → 0.65768 (+-0.0019251) | 0.65984 → 0.65903 (+-0.0008098) | 0.65984 → 0.65903 (+-0.0008098) | 0.65984 → 0.65903 (+-0.0008098) | 0.65984 → 0.65903 (+-0.0008098) | 0.65984 → 0.65903 (+-0.0008098) |

### channel-eye link leg: T-18, columns 37–41 of 41

| Corner | `eye_mx_17` (V) | `eye_mx_18` (V) | `eye_h_best_v` (V) | `t18_eye_windows_open` (count) | `t18_eye_height_ok_v` (V) |
|---|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53953 → 0.53891 (+-0.0006203) | 0.53953 → 0.53891 (+-0.0006203) | 0.53953 → 0.53891 (+-0.0006203) | 11 → 11 (+0) | 0.53953 → 0.53891 (+-0.0006203) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.5393 → 0.53886 (+-0.0004404) | 0.5393 → 0.53886 (+-0.0004404) | 0.5393 → 0.53886 (+-0.0004404) | 11 → 11 (+0) | 0.5393 → 0.53886 (+-0.0004404) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53903 → 0.53876 (+-0.0002685) | 0.53903 → 0.53876 (+-0.0002685) | 0.53903 → 0.53876 (+-0.0002685) | 11 → 11 (+0) | 0.53903 → 0.53876 (+-0.0002685) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59993 → 0.59931 (+-0.0006277) | 0.59993 → 0.59931 (+-0.0006277) | 0.59993 → 0.59931 (+-0.0006277) | 12 → 11 (+-1) | 0.59993 → 0.59931 (+-0.0006277) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59988 → 0.59903 (+-0.0008493) | 0.59988 → 0.59903 (+-0.0008493) | 0.59988 → 0.59903 (+-0.0008493) | 12 → 11 (+-1) | 0.59988 → 0.59903 (+-0.0008493) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59973 → 0.59893 (+-0.000806) | 0.59973 → 0.59893 (+-0.000806) | 0.59973 → 0.59893 (+-0.000806) | 12 → 11 (+-1) | 0.59973 → 0.59893 (+-0.000806) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65998 → 0.65945 (+-0.0005335) | 0.65998 → 0.65945 (+-0.0005335) | 0.65998 → 0.65945 (+-0.0005335) | 12 → 12 (+0) | 0.65998 → 0.65945 (+-0.0005335) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65997 → 0.6594 (+-0.0005712) | 0.65997 → 0.6594 (+-0.0005712) | 0.65997 → 0.6594 (+-0.0005712) | 11 → 12 (+1) | 0.65997 → 0.6594 (+-0.0005712) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.6599 → 0.65902 (+-0.0008848) | 0.6599 → 0.65902 (+-0.0008848) | 0.6599 → 0.65902 (+-0.0008848) | 11 → 12 (+1) | 0.6599 → 0.65902 (+-0.0008848) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53903 → 0.53857 (+-0.0004553) | 0.53903 → 0.53857 (+-0.0004553) | 0.53903 → 0.53857 (+-0.0004553) | 11 → 11 (+0) | 0.53903 → 0.53857 (+-0.0004553) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53901 → 0.53853 (+-0.0004824) | 0.53901 → 0.53853 (+-0.0004824) | 0.53901 → 0.53853 (+-0.0004824) | 11 → 11 (+0) | 0.53901 → 0.53853 (+-0.0004824) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53896 → 0.53819 (+-0.0007635) | 0.53896 → 0.53819 (+-0.0007635) | 0.53896 → 0.53819 (+-0.0007635) | 11 → 11 (+0) | 0.53896 → 0.53819 (+-0.0007635) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59962 → 0.59888 (+-0.0007422) | 0.59962 → 0.59888 (+-0.0007422) | 0.59962 → 0.59888 (+-0.0007422) | 11 → 11 (+0) | 0.59962 → 0.59888 (+-0.0007422) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59927 → 0.5988 (+-0.0004695) | 0.59927 → 0.5988 (+-0.0004695) | 0.59927 → 0.5988 (+-0.0004695) | 11 → 11 (+0) | 0.59927 → 0.5988 (+-0.0004695) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.599 → 0.59864 (+-0.0003628) | 0.599 → 0.59864 (+-0.0003628) | 0.599 → 0.59864 (+-0.0003628) | 11 → 11 (+0) | 0.599 → 0.59864 (+-0.0003628) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65991 → 0.65923 (+-0.000683) | 0.65991 → 0.65923 (+-0.000683) | 0.65991 → 0.65923 (+-0.000683) | 12 → 11 (+-1) | 0.65991 → 0.65923 (+-0.000683) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65982 → 0.65897 (+-0.0008446) | 0.65982 → 0.65897 (+-0.0008446) | 0.65982 → 0.65897 (+-0.0008446) | 12 → 11 (+-1) | 0.65982 → 0.65897 (+-0.0008446) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65955 → 0.65883 (+-0.0007207) | 0.65955 → 0.65883 (+-0.0007207) | 0.65955 → 0.65883 (+-0.0007207) | 12 → 11 (+-1) | 0.65955 → 0.65883 (+-0.0007207) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53996 → 0.53915 (+-0.0008084) | 0.53996 → 0.53915 (+-0.0008084) | 0.53996 → 0.53915 (+-0.0008084) | 12 → 11 (+-1) | 0.53996 → 0.53915 (+-0.0008084) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53992 → 0.53909 (+-0.0008276) | 0.53992 → 0.53909 (+-0.0008276) | 0.53992 → 0.53909 (+-0.0008276) | 12 → 11 (+-1) | 0.53992 → 0.53909 (+-0.0008276) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53967 → 0.53901 (+-0.0006672) | 0.53967 → 0.53901 (+-0.0006672) | 0.53967 → 0.53901 (+-0.0006672) | 12 → 11 (+-1) | 0.53967 → 0.53901 (+-0.0006672) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59999 → 0.59944 (+-0.0005428) | 0.59999 → 0.59944 (+-0.0005428) | 0.59999 → 0.59944 (+-0.0005428) | 11 → 12 (+1) | 0.59999 → 0.59944 (+-0.0005428) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59998 → 0.59948 (+-0.000505) | 0.59998 → 0.59948 (+-0.000505) | 0.59998 → 0.59948 (+-0.000505) | 11 → 12 (+1) | 0.59998 → 0.59948 (+-0.000505) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59989 → 0.59903 (+-0.0008614) | 0.59989 → 0.59903 (+-0.0008614) | 0.59989 → 0.59903 (+-0.0008614) | 11 → 12 (+1) | 0.59989 → 0.59903 (+-0.0008614) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65999 → 0.6593 (+-0.0006887) | 0.65999 → 0.6593 (+-0.0006887) | 0.65999 → 0.6593 (+-0.0006887) | 12 → 12 (+0) | 0.65999 → 0.6593 (+-0.0006887) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65999 → 0.65933 (+-0.000651) | 0.65999 → 0.65933 (+-0.000651) | 0.65999 → 0.65933 (+-0.000651) | 12 → 11 (+-1) | 0.65999 → 0.65933 (+-0.000651) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65994 → 0.65915 (+-0.0007843) | 0.65994 → 0.65915 (+-0.0007843) | 0.65994 → 0.65915 (+-0.0007843) | 12 → 11 (+-1) | 0.65994 → 0.65915 (+-0.0007843) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53956 → 0.5389 (+-0.0006623) | 0.53956 → 0.5389 (+-0.0006623) | 0.53956 → 0.5389 (+-0.0006623) | 11 → 11 (+0) | 0.53956 → 0.5389 (+-0.0006623) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.5394 → 0.53885 (+-0.0005477) | 0.5394 → 0.53885 (+-0.0005477) | 0.5394 → 0.53885 (+-0.0005477) | 11 → 11 (+0) | 0.5394 → 0.53885 (+-0.0005477) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53902 → 0.53875 (+-0.0002715) | 0.53902 → 0.53875 (+-0.0002715) | 0.53902 → 0.53875 (+-0.0002715) | 11 → 11 (+0) | 0.53902 → 0.53875 (+-0.0002715) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59997 → 0.5991 (+-0.0008667) | 0.59997 → 0.5991 (+-0.0008667) | 0.59997 → 0.5991 (+-0.0008667) | 12 → 11 (+-1) | 0.59997 → 0.5991 (+-0.0008667) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59994 → 0.59904 (+-0.0008921) | 0.59994 → 0.59904 (+-0.0008921) | 0.59994 → 0.59904 (+-0.0008921) | 12 → 11 (+-1) | 0.59994 → 0.59904 (+-0.0008921) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.5997 → 0.59894 (+-0.0007589) | 0.5997 → 0.59894 (+-0.0007589) | 0.5997 → 0.59894 (+-0.0007589) | 12 → 11 (+-1) | 0.5997 → 0.59894 (+-0.0007589) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65998 → 0.65902 (+-0.0009541) | 0.65998 → 0.65902 (+-0.0009541) | 0.65998 → 0.65902 (+-0.0009541) | 12 → 12 (+0) | 0.65998 → 0.65902 (+-0.0009541) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65997 → 0.65906 (+-0.0009102) | 0.65997 → 0.65906 (+-0.0009102) | 0.65997 → 0.65906 (+-0.0009102) | 11 → 12 (+1) | 0.65997 → 0.65906 (+-0.0009102) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65991 → 0.65893 (+-0.0009831) | 0.65991 → 0.65893 (+-0.0009831) | 0.65991 → 0.65893 (+-0.0009831) | 11 → 12 (+1) | 0.65991 → 0.65893 (+-0.0009831) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 0.53926 → 0.53893 (+-0.0003265) | 0.53926 → 0.53893 (+-0.0003265) | 0.53926 → 0.53893 (+-0.0003265) | 11 → 11 (+0) | 0.53926 → 0.53893 (+-0.0003265) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 0.53906 → 0.53889 (+-0.0001738) | 0.53906 → 0.53889 (+-0.0001738) | 0.53906 → 0.53889 (+-0.0001738) | 11 → 11 (+0) | 0.53906 → 0.53889 (+-0.0001738) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 0.53901 → 0.53878 (+-0.0002264) | 0.53901 → 0.53878 (+-0.0002264) | 0.53901 → 0.53878 (+-0.0002264) | 11 → 11 (+0) | 0.53901 → 0.53878 (+-0.0002264) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 0.59989 → 0.59911 (+-0.0007812) | 0.59989 → 0.59911 (+-0.0007812) | 0.59989 → 0.59911 (+-0.0007812) | 12 → 11 (+-1) | 0.59989 → 0.59911 (+-0.0007812) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 0.59978 → 0.59902 (+-0.0007641) | 0.59978 → 0.59902 (+-0.0007641) | 0.59978 → 0.59902 (+-0.0007641) | 12 → 11 (+-1) | 0.59978 → 0.59902 (+-0.0007641) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 0.59955 → 0.59891 (+-0.0006394) | 0.59955 → 0.59891 (+-0.0006394) | 0.59955 → 0.59891 (+-0.0006394) | 12 → 11 (+-1) | 0.59955 → 0.59891 (+-0.0006394) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 0.65997 → 0.65939 (+-0.0005829) | 0.65997 → 0.65939 (+-0.0005829) | 0.65997 → 0.65939 (+-0.0005829) | 12 → 12 (+0) | 0.65997 → 0.65939 (+-0.0005829) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 0.65995 → 0.65924 (+-0.0007053) | 0.65995 → 0.65924 (+-0.0007053) | 0.65995 → 0.65924 (+-0.0007053) | 11 → 12 (+1) | 0.65995 → 0.65924 (+-0.0007053) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 0.65984 → 0.65903 (+-0.0008098) | 0.65984 → 0.65903 (+-0.0008098) | 0.65984 → 0.65903 (+-0.0008098) | 11 → 12 (+1) | 0.65984 → 0.65903 (+-0.0008098) |

### channel-eye link leg: T-26

| Corner | `t26_energy_per_bit_simulated_j` (J) | `e_lane_a_tx_j` (J) | `e_lane_a_rx_j` (J) | `e_clock_lane_j` (J) |
|---|---|---|---|---|
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.0694e-13 → 4.6277e-13 (+5.5836e-14) | 3.7362e-11 → 4.2957e-11 (+5.5951e-12) | 6.7306e-12 → 7.0524e-12 (+3.2182e-13) | 1.5177e-10 → 1.7525e-10 (+2.3483e-11) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.1093e-13 → 4.6526e-13 (+5.4327e-14) | 3.7711e-11 → 4.315e-11 (+5.4397e-12) | 6.8198e-12 → 7.1365e-12 (+3.1675e-13) | 1.5315e-10 → 1.7601e-10 (+2.2861e-11) |
| `mos_tt/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.1791e-13 → 4.7096e-13 (+5.3047e-14) | 3.8447e-11 → 4.3755e-11 (+5.3084e-12) | 6.8209e-12 → 7.1325e-12 (+3.1159e-13) | 1.5614e-10 → 1.7848e-10 (+2.234e-11) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.1953e-13 → 5.868e-13 (+6.7267e-14) | 4.663e-11 → 5.3368e-11 (+6.738e-12) | 9.8796e-12 → 1.0269e-11 (+3.8958e-13) | 1.8941e-10 → 2.1771e-10 (+2.8306e-11) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.2279e-13 → 5.8852e-13 (+6.5734e-14) | 4.7146e-11 → 5.3724e-11 (+6.5787e-12) | 9.6749e-12 → 1.0061e-11 (+3.8569e-13) | 1.9147e-10 → 2.1915e-10 (+2.7674e-11) |
| `mos_tt/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.2912e-13 → 5.9387e-13 (+6.4756e-14) | 4.8136e-11 → 5.4613e-11 (+6.4766e-12) | 9.2848e-12 → 9.6682e-12 (+3.8343e-13) | 1.9554e-10 → 2.2282e-10 (+2.7279e-11) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 6.5267e-13 → 7.3187e-13 (+7.9197e-14) | 5.7274e-11 → 6.5202e-11 (+7.9272e-12) | 1.3984e-11 → 1.4448e-11 (+4.633e-13) | 2.3261e-10 → 2.6596e-10 (+3.3352e-11) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 6.5366e-13 → 7.3155e-13 (+7.7892e-14) | 5.7956e-11 → 6.5746e-11 (+7.7902e-12) | 1.329e-11 → 1.3751e-11 (+4.614e-13) | 2.3539e-10 → 2.682e-10 (+3.2809e-11) |
| `mos_tt/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 6.5771e-13 → 7.3519e-13 (+7.7482e-14) | 5.9199e-11 → 6.6943e-11 (+7.7445e-12) | 1.2303e-11 → 1.2767e-11 (+4.638e-13) | 2.4056e-10 → 2.732e-10 (+3.264e-11) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 3.897e-13 → 4.4668e-13 (+5.6979e-14) | 3.6866e-11 → 4.2573e-11 (+5.7069e-12) | 5.1388e-12 → 5.4713e-12 (+3.3258e-13) | 1.4974e-10 → 1.7368e-10 (+2.3936e-11) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 3.937e-13 → 4.4919e-13 (+5.5485e-14) | 3.7102e-11 → 4.2657e-11 (+5.5546e-12) | 5.3651e-12 → 5.691e-12 (+3.2587e-13) | 1.5065e-10 → 1.7397e-10 (+2.3324e-11) |
| `mos_ss/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 3.9975e-13 → 4.537e-13 (+5.3953e-14) | 3.7595e-11 → 4.2995e-11 (+5.4002e-12) | 5.5417e-12 → 5.8583e-12 (+3.1662e-13) | 1.5262e-10 → 1.7532e-10 (+2.2702e-11) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 4.9364e-13 → 5.6274e-13 (+6.9107e-14) | 4.5807e-11 → 5.2729e-11 (+6.9218e-12) | 7.583e-12 → 7.9853e-12 (+4.0224e-13) | 1.8603e-10 → 2.1508e-10 (+2.9049e-11) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 4.9787e-13 → 5.653e-13 (+6.7433e-14) | 4.6186e-11 → 5.2936e-11 (+6.7498e-12) | 7.6673e-12 → 8.0633e-12 (+3.9602e-13) | 1.8752e-10 → 2.1588e-10 (+2.8362e-11) |
| `mos_ss/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.041e-13 → 5.701e-13 (+6.6005e-14) | 4.69e-11 → 5.3505e-11 (+6.6047e-12) | 7.5997e-12 → 7.9884e-12 (+3.8865e-13) | 1.9041e-10 → 2.182e-10 (+2.7786e-11) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 6.1625e-13 → 6.9797e-13 (+8.1724e-14) | 5.6013e-11 → 6.4196e-11 (+8.1829e-12) | 1.0878e-11 → 1.1355e-11 (+4.771e-13) | 2.2745e-10 → 2.6182e-10 (+3.4378e-11) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 6.1945e-13 → 6.9964e-13 (+8.0191e-14) | 5.6541e-11 → 6.4566e-11 (+8.0248e-12) | 1.0651e-11 → 1.1123e-11 (+4.72e-13) | 2.2955e-10 → 2.633e-10 (+3.3748e-11) |
| `mos_ss/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 6.2449e-13 → 7.0369e-13 (+7.9196e-14) | 5.7484e-11 → 6.5406e-11 (+7.9226e-12) | 1.0156e-11 → 1.0624e-11 (+4.678e-13) | 2.3342e-10 → 2.6677e-10 (+3.335e-11) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.297e-13 → 4.8403e-13 (+5.4328e-14) | 3.8052e-11 → 4.3497e-11 (+5.4452e-12) | 8.79e-12 → 9.1006e-12 (+3.1063e-13) | 1.5461e-10 → 1.7749e-10 (+2.2877e-11) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.3278e-13 → 4.8573e-13 (+5.2948e-14) | 3.8526e-11 → 4.3828e-11 (+5.3013e-12) | 8.6104e-12 → 8.9184e-12 (+3.0797e-13) | 1.5653e-10 → 1.7883e-10 (+2.2304e-11) |
| `mos_ff/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.4208e-13 → 4.9412e-13 (+5.2044e-14) | 3.9665e-11 → 4.487e-11 (+5.2051e-12) | 8.4243e-12 → 8.7323e-12 (+3.0797e-13) | 1.611e-10 → 1.8304e-10 (+2.1932e-11) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.5205e-13 → 6.1709e-13 (+6.5041e-14) | 4.7724e-11 → 5.4237e-11 (+6.513e-12) | 1.2691e-11 → 1.3068e-11 (+3.77e-13) | 1.939e-10 → 2.2131e-10 (+2.7405e-11) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.5319e-13 → 6.1694e-13 (+6.3754e-14) | 4.8377e-11 → 5.4754e-11 (+6.3771e-12) | 1.2048e-11 → 1.2425e-11 (+3.763e-13) | 1.9658e-10 → 2.2344e-10 (+2.6868e-11) |
| `mos_ff/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.6124e-13 → 6.2454e-13 (+6.3305e-14) | 4.982e-11 → 5.6144e-11 (+6.3243e-12) | 1.1336e-11 → 1.1718e-11 (+3.814e-13) | 2.0242e-10 → 2.2911e-10 (+2.6681e-11) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 6.9678e-13 → 7.729e-13 (+7.6126e-14) | 5.8892e-11 → 6.6509e-11 (+7.6171e-12) | 1.7635e-11 → 1.8082e-11 (+4.469e-13) | 2.3929e-10 → 2.7137e-10 (+3.208e-11) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 6.9422e-13 → 7.6933e-13 (+7.5108e-14) | 5.9721e-11 → 6.7226e-11 (+7.5049e-12) | 1.6311e-11 → 1.6761e-11 (+4.505e-13) | 2.4269e-10 → 2.7436e-10 (+3.1664e-11) |
| `mos_ff/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 6.9909e-13 → 7.7457e-13 (+7.548e-14) | 6.1445e-11 → 6.8976e-11 (+7.5309e-12) | 1.4853e-11 → 1.5317e-11 (+4.637e-13) | 2.4974e-10 → 2.8156e-10 (+3.1825e-11) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.0174e-13 → 4.5749e-13 (+5.5756e-14) | 3.7447e-11 → 4.303e-11 (+5.5828e-12) | 5.9679e-12 → 6.2946e-12 (+3.2668e-13) | 1.5211e-10 → 1.7554e-10 (+2.343e-11) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.0629e-13 → 4.6061e-13 (+5.4313e-14) | 3.7788e-11 → 4.3223e-11 (+5.4345e-12) | 6.1375e-12 → 6.4588e-12 (+3.2132e-13) | 1.5347e-10 → 1.763e-10 (+2.2837e-11) |
| `mos_sf/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.1361e-13 → 4.6672e-13 (+5.3107e-14) | 3.8488e-11 → 4.3799e-11 (+5.3112e-12) | 6.2267e-12 → 6.5425e-12 (+3.1587e-13) | 1.5629e-10 → 1.7864e-10 (+2.2349e-11) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.118e-13 → 5.7897e-13 (+6.7172e-14) | 4.6753e-11 → 5.3476e-11 (+6.7228e-12) | 8.7499e-12 → 9.1456e-12 (+3.9572e-13) | 1.899e-10 → 2.1815e-10 (+2.8246e-11) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.1618e-13 → 5.8193e-13 (+6.575e-14) | 4.725e-11 → 5.3826e-11 (+6.5757e-12) | 8.7095e-12 → 9.101e-12 (+3.915e-13) | 1.919e-10 → 2.1956e-10 (+2.766e-11) |
| `mos_sf/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.2335e-13 → 5.8821e-13 (+6.486e-14) | 4.8191e-11 → 5.4674e-11 (+6.4832e-12) | 8.4879e-12 → 8.8769e-12 (+3.8903e-13) | 1.9575e-10 → 2.2305e-10 (+2.73e-11) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 6.4199e-13 → 7.2113e-13 (+7.9138e-14) | 5.7438e-11 → 6.5352e-11 (+7.9147e-12) | 1.2432e-11 → 1.2903e-11 (+4.708e-13) | 2.3327e-10 → 2.6657e-10 (+3.33e-11) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 6.4474e-13 → 7.2272e-13 (+7.7981e-14) | 5.8086e-11 → 6.588e-11 (+7.7942e-12) | 1.2e-11 → 1.2469e-11 (+4.685e-13) | 2.3592e-10 → 2.6874e-10 (+3.282e-11) |
| `mos_sf/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 6.5021e-13 → 7.2788e-13 (+7.7671e-14) | 5.9261e-11 → 6.702e-11 (+7.7593e-12) | 1.1276e-11 → 1.1747e-11 (+4.704e-13) | 2.4079e-10 → 2.7349e-10 (+3.2693e-11) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/-40C` | 4.1247e-13 → 4.6844e-13 (+5.5965e-14) | 3.7259e-11 → 4.2871e-11 (+5.6122e-12) | 7.5577e-12 → 7.8753e-12 (+3.1756e-13) | 1.5135e-10 → 1.749e-10 (+2.3555e-11) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/27C` | 4.1553e-13 → 4.6995e-13 (+5.4422e-14) | 3.7603e-11 → 4.3056e-11 (+5.453e-12) | 7.5343e-12 → 7.847e-12 (+3.1268e-13) | 1.5271e-10 → 1.7563e-10 (+2.2917e-11) |
| `mos_fs/vdd_arx=1.080_vdd_atx=1.080_vdd_brx=1.080_vdd_btx=1.080_vdd_crx=1.080_vdd_ctx=1.080V/125C` | 4.2226e-13 → 4.7533e-13 (+5.3074e-14) | 3.8389e-11 → 4.3704e-11 (+5.3145e-12) | 7.4428e-12 → 7.7504e-12 (+3.0757e-13) | 1.559e-10 → 1.7827e-10 (+2.2366e-11) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/-40C` | 5.2739e-13 → 5.9484e-13 (+6.7453e-14) | 4.6473e-11 → 5.3235e-11 (+6.7625e-12) | 1.1067e-11 → 1.1451e-11 (+3.837e-13) | 1.8877e-10 → 2.1717e-10 (+2.8406e-11) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/27C` | 5.2908e-13 → 5.9493e-13 (+6.5847e-14) | 4.6989e-11 → 5.3584e-11 (+6.5953e-12) | 1.0663e-11 → 1.1043e-11 (+3.801e-13) | 1.9084e-10 → 2.1858e-10 (+2.7741e-11) |
| `mos_fs/vdd_arx=1.200_vdd_atx=1.200_vdd_brx=1.200_vdd_btx=1.200_vdd_crx=1.200_vdd_ctx=1.200V/125C` | 5.3471e-13 → 5.9949e-13 (+6.4779e-14) | 4.8045e-11 → 5.4529e-11 (+6.4836e-12) | 1.0105e-11 → 1.0483e-11 (+3.782e-13) | 1.9517e-10 → 2.2247e-10 (+2.7304e-11) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/-40C` | 6.6316e-13 → 7.4254e-13 (+7.938e-14) | 5.7056e-11 → 6.5009e-11 (+7.9531e-12) | 1.5578e-11 → 1.6034e-11 (+4.554e-13) | 2.3173e-10 → 2.6519e-10 (+3.3456e-11) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/27C` | 6.6187e-13 → 7.3986e-13 (+7.799e-14) | 5.7746e-11 → 6.5552e-11 (+7.8064e-12) | 1.4585e-11 → 1.5039e-11 (+4.547e-13) | 2.3454e-10 → 2.6741e-10 (+3.2873e-11) |
| `mos_fs/vdd_arx=1.320_vdd_atx=1.320_vdd_brx=1.320_vdd_btx=1.320_vdd_crx=1.320_vdd_ctx=1.320V/125C` | 6.6473e-13 → 7.4222e-13 (+7.7493e-14) | 5.9073e-11 → 6.6824e-11 (+7.751e-12) | 1.3346e-11 → 1.3803e-11 (+4.571e-13) | 2.4004e-10 → 2.7271e-10 (+3.2669e-11) |

### clock-path link leg: T-02

| Corner | `t02_dr_cr` (s) | `t02_df_cf` (s) | `t02_cr_df` (s) | `t02_cf_dr` (s) |
|---|---|---|---|---|
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 4.6679e-10 → 4.4427e-10 (+-2.2521e-11) | 4.0491e-10 → 3.5366e-10 (+-5.1254e-11) | 5.7898e-10 → 6.3413e-10 (+5.5151e-11) | 5.4932e-10 → 5.6794e-10 (+1.8624e-11) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/27C` | 4.4351e-10 → 4.1297e-10 (+-3.0548e-11) | 3.9878e-10 → 3.4638e-10 (+-5.2404e-11) | 5.8706e-10 → 6.4362e-10 (+5.6561e-11) | 5.7064e-10 → 5.9703e-10 (+2.6391e-11) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/125C` | 4.0972e-10 → 3.6792e-10 (+-4.1807e-11) | 3.8643e-10 → 3.3276e-10 (+-5.3672e-11) | 5.9866e-10 → 6.5493e-10 (+5.6269e-11) | 6.0519e-10 → 6.444e-10 (+3.9211e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 4.6463e-10 → 4.4355e-10 (+-2.1088e-11) | 4.2592e-10 → 3.852e-10 (+-4.0719e-11) | 5.6308e-10 → 6.067e-10 (+4.3622e-11) | 5.4637e-10 → 5.6455e-10 (+1.8185e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/27C` | 4.4583e-10 → 4.1822e-10 (+-2.7611e-11) | 4.1824e-10 → 3.7592e-10 (+-4.2317e-11) | 5.722e-10 → 6.1767e-10 (+4.5472e-11) | 5.6373e-10 → 5.8819e-10 (+2.4456e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/125C` | 4.1729e-10 → 3.8013e-10 (+-3.7166e-11) | 4.0384e-10 → 3.5896e-10 (+-4.4881e-11) | 5.8557e-10 → 6.3269e-10 (+4.7121e-11) | 5.933e-10 → 6.2822e-10 (+3.4925e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 4.6395e-10 → 4.4478e-10 (+-1.917e-11) | 4.3837e-10 → 4.0591e-10 (+-3.2463e-11) | 5.5331e-10 → 5.8839e-10 (+3.5082e-11) | 5.4436e-10 → 5.6091e-10 (+1.655e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/27C` | 4.483e-10 → 4.2343e-10 (+-2.4871e-11) | 4.3075e-10 → 3.9588e-10 (+-3.4871e-11) | 5.6228e-10 → 5.9978e-10 (+3.7508e-11) | 5.5867e-10 → 5.809e-10 (+2.2233e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/125C` | 4.2368e-10 → 3.9011e-10 (+-3.3569e-11) | 4.1617e-10 → 3.776e-10 (+-3.8573e-11) | 5.7594e-10 → 6.1639e-10 (+4.0448e-11) | 5.8421e-10 → 6.159e-10 (+3.1694e-11) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 4.6779e-10 → 4.4251e-10 (+-2.5272e-11) | 3.8295e-10 → 3.197e-10 (+-6.3255e-11) | 6.0394e-10 → 6.737e-10 (+6.9762e-11) | 5.4532e-10 → 5.6408e-10 (+1.8765e-11) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/27C` | 4.4182e-10 → 4.0735e-10 (+-3.4469e-11) | 3.7718e-10 → 3.1165e-10 (+-6.5523e-11) | 6.1171e-10 → 6.8411e-10 (+7.24e-11) | 5.6929e-10 → 5.9688e-10 (+2.7592e-11) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/125C` | 4.0276e-10 → 3.5492e-10 (+-4.7835e-11) | 3.671e-10 → 3.008e-10 (+-6.6298e-11) | 6.2127e-10 → 6.9233e-10 (+7.1067e-11) | 6.0888e-10 → 6.5195e-10 (+4.3065e-11) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 4.6337e-10 → 4.3988e-10 (+-2.3486e-11) | 4.1113e-10 → 3.6258e-10 (+-4.8553e-11) | 5.8098e-10 → 6.3478e-10 (+5.3806e-11) | 5.4453e-10 → 5.6276e-10 (+1.8233e-11) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/27C` | 4.4293e-10 → 4.1208e-10 (+-3.0852e-11) | 4.0355e-10 → 3.5242e-10 (+-5.113e-11) | 5.9043e-10 → 6.4704e-10 (+5.6605e-11) | 5.6309e-10 → 5.8846e-10 (+2.5376e-11) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/125C` | 4.1115e-10 → 3.6914e-10 (+-4.2004e-11) | 3.8998e-10 → 3.361e-10 (+-5.3879e-11) | 6.0352e-10 → 6.6145e-10 (+5.7937e-11) | 5.9536e-10 → 6.3331e-10 (+3.7946e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 4.625e-10 → 4.4037e-10 (+-2.2131e-11) | 4.2929e-10 → 3.8951e-10 (+-3.9778e-11) | 5.6629e-10 → 6.096e-10 (+4.3311e-11) | 5.4192e-10 → 5.6051e-10 (+1.8597e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/27C` | 4.4557e-10 → 4.1736e-10 (+-2.8211e-11) | 4.2085e-10 → 3.7867e-10 (+-4.2179e-11) | 5.7623e-10 → 6.2237e-10 (+4.6135e-11) | 5.5734e-10 → 5.816e-10 (+2.4255e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/125C` | 4.1849e-10 → 3.8089e-10 (+-3.7596e-11) | 4.058e-10 → 3.6027e-10 (+-4.5535e-11) | 5.9066e-10 → 6.3951e-10 (+4.8854e-11) | 5.8505e-10 → 6.1933e-10 (+3.4276e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 4.6453e-10 → 4.4376e-10 (+-2.0775e-11) | 4.2395e-10 → 3.8342e-10 (+-4.0528e-11) | 5.5852e-10 → 6.0019e-10 (+4.1669e-11) | 5.53e-10 → 5.7263e-10 (+1.9635e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/27C` | 4.4486e-10 → 4.1736e-10 (+-2.7494e-11) | 4.1657e-10 → 3.7497e-10 (+-4.1592e-11) | 5.671e-10 → 6.0994e-10 (+4.2838e-11) | 5.7147e-10 → 5.9772e-10 (+2.6248e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/125C` | 4.1604e-10 → 3.7916e-10 (+-3.6881e-11) | 4.0209e-10 → 3.5845e-10 (+-4.3639e-11) | 5.8005e-10 → 6.2385e-10 (+4.3798e-11) | 6.0182e-10 → 6.3854e-10 (+3.6721e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 4.6409e-10 → 4.4533e-10 (+-1.876e-11) | 4.3729e-10 → 4.0557e-10 (+-3.172e-11) | 5.4861e-10 → 5.8177e-10 (+3.3158e-11) | 5.5001e-10 → 5.6733e-10 (+1.7322e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/27C` | 4.4778e-10 → 4.2325e-10 (+-2.453e-11) | 4.2956e-10 → 3.9587e-10 (+-3.369e-11) | 5.5733e-10 → 5.9232e-10 (+3.4996e-11) | 5.6534e-10 → 5.8857e-10 (+2.3226e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/125C` | 4.2296e-10 → 3.8993e-10 (+-3.3028e-11) | 4.149e-10 → 3.7781e-10 (+-3.7087e-11) | 5.707e-10 → 6.0804e-10 (+3.734e-11) | 5.9145e-10 → 6.2422e-10 (+3.2775e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 4.6403e-10 → 4.4651e-10 (+-1.7519e-11) | 4.4528e-10 → 4.187e-10 (+-2.6579e-11) | 5.4294e-10 → 5.7015e-10 (+2.7211e-11) | 5.4776e-10 → 5.6464e-10 (+1.6888e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/27C` | 4.4976e-10 → 4.276e-10 (+-2.2164e-11) | 4.3786e-10 → 4.0931e-10 (+-2.8545e-11) | 5.515e-10 → 5.8058e-10 (+2.9073e-11) | 5.6088e-10 → 5.8252e-10 (+2.1636e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/125C` | 4.2795e-10 → 3.9829e-10 (+-2.9656e-11) | 4.239e-10 → 3.9154e-10 (+-3.2365e-11) | 5.6449e-10 → 5.9664e-10 (+3.2154e-11) | 5.8366e-10 → 6.1353e-10 (+2.9866e-11) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 4.7216e-10 → 4.5099e-10 (+-2.1177e-11) | 3.9175e-10 → 3.3789e-10 (+-5.3864e-11) | 5.8452e-10 → 6.3881e-10 (+5.4285e-11) | 5.5156e-10 → 5.7232e-10 (+2.0756e-11) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/27C` | 4.5123e-10 → 4.2262e-10 (+-2.8617e-11) | 3.8481e-10 → 3.2902e-10 (+-5.5788e-11) | 5.934e-10 → 6.4998e-10 (+5.6587e-11) | 5.7056e-10 → 5.9838e-10 (+2.7819e-11) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/125C` | 4.2096e-10 → 3.82e-10 (+-3.8958e-11) | 3.7146e-10 → 3.1367e-10 (+-5.7795e-11) | 6.0548e-10 → 6.628e-10 (+5.7319e-11) | 6.021e-10 → 6.4154e-10 (+3.9434e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 4.6886e-10 → 4.4894e-10 (+-1.9911e-11) | 4.1573e-10 → 3.7255e-10 (+-4.3181e-11) | 5.6776e-10 → 6.1122e-10 (+4.3457e-11) | 5.4765e-10 → 5.6729e-10 (+1.9634e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/27C` | 4.5216e-10 → 4.2618e-10 (+-2.598e-11) | 4.0744e-10 → 3.6213e-10 (+-4.5306e-11) | 5.7727e-10 → 6.232e-10 (+4.5929e-11) | 5.6312e-10 → 5.8848e-10 (+2.5356e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/125C` | 4.2681e-10 → 3.9205e-10 (+-3.4757e-11) | 3.9211e-10 → 3.4381e-10 (+-4.83e-11) | 5.9094e-10 → 6.3914e-10 (+4.8199e-11) | 5.9015e-10 → 6.25e-10 (+3.4858e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 4.6761e-10 → 4.4932e-10 (+-1.829e-11) | 4.304e-10 → 3.9558e-10 (+-3.4816e-11) | 5.5737e-10 → 5.9276e-10 (+3.5398e-11) | 5.4463e-10 → 5.6234e-10 (+1.7708e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/27C` | 4.5378e-10 → 4.3031e-10 (+-2.3461e-11) | 4.2211e-10 → 3.8462e-10 (+-3.7491e-11) | 5.6665e-10 → 6.0475e-10 (+3.8101e-11) | 5.5747e-10 → 5.8032e-10 (+2.2851e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/125C` | 4.32e-10 → 4.0061e-10 (+-3.1389e-11) | 4.0661e-10 → 3.651e-10 (+-4.1508e-11) | 5.8049e-10 → 6.2192e-10 (+4.1425e-11) | 5.809e-10 → 6.1237e-10 (+3.1471e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 4.5944e-10 → 4.3497e-10 (+-2.4465e-11) | 4.199e-10 → 3.7297e-10 (+-4.6928e-11) | 5.7182e-10 → 6.2584e-10 (+5.4016e-11) | 5.4884e-10 → 5.6622e-10 (+1.7376e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/27C` | 4.3422e-10 → 4.0125e-10 (+-3.2974e-11) | 4.1386e-10 → 3.6613e-10 (+-4.7732e-11) | 5.7964e-10 → 6.3449e-10 (+5.4855e-11) | 5.7227e-10 → 5.9813e-10 (+2.5852e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/125C` | 3.973e-10 → 3.5223e-10 (+-4.5077e-11) | 4.0175e-10 → 3.5303e-10 (+-4.8718e-11) | 5.9131e-10 → 6.4522e-10 (+5.3912e-11) | 6.0964e-10 → 6.4952e-10 (+3.9883e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 4.5892e-10 → 4.3624e-10 (+-2.2675e-11) | 4.3701e-10 → 3.9991e-10 (+-3.7094e-11) | 5.5774e-10 → 5.9996e-10 (+4.2224e-11) | 5.4634e-10 → 5.6388e-10 (+1.7546e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/27C` | 4.3837e-10 → 4.0874e-10 (+-2.9635e-11) | 4.2958e-10 → 3.911e-10 (+-3.8484e-11) | 5.6663e-10 → 6.104e-10 (+4.3769e-11) | 5.6541e-10 → 5.8976e-10 (+2.4349e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/125C` | 4.0698e-10 → 3.6713e-10 (+-3.9857e-11) | 4.1565e-10 → 3.7484e-10 (+-4.0814e-11) | 5.7996e-10 → 6.249e-10 (+4.4933e-11) | 5.974e-10 → 6.3314e-10 (+3.5739e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 4.5919e-10 → 4.3882e-10 (+-2.0369e-11) | 4.4692e-10 → 4.1751e-10 (+-2.9402e-11) | 5.4901e-10 → 5.826e-10 (+3.3595e-11) | 5.4489e-10 → 5.6106e-10 (+1.6176e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/27C` | 4.4203e-10 → 4.1542e-10 (+-2.6609e-11) | 4.3966e-10 → 4.0804e-10 (+-3.1619e-11) | 5.5778e-10 → 5.9361e-10 (+3.5822e-11) | 5.6053e-10 → 5.8294e-10 (+2.2406e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/125C` | 4.1476e-10 → 3.7883e-10 (+-3.5922e-11) | 4.2573e-10 → 3.9053e-10 (+-3.52e-11) | 5.7135e-10 → 6.0985e-10 (+3.8501e-11) | 5.8816e-10 → 6.2078e-10 (+3.262e-11) |

### clock-path link leg: T-04

| Corner | `t04_xlevel_pin_r_v` (V) | `t04_xlevel_pin_f_v` (V) | `t04_xlevel_out_r_v` (V) | `t04_xlevel_out_f_v` (V) | `t04_latency_s` (s) |
|---|---|---|---|---|---|
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/-40C` | -0.0037563 → 0.011158 (+0.014914) | -0.0037562 → 0.012521 (+0.016277) | -0.246 → -0.14754 (+0.098467) | -0.246 → -0.14218 (+0.10383) | 3.2627e-10 → 3.9674e-10 (+7.0476e-11) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/27C` | 3.4381e-5 → 0.015354 (+0.01532) | 3.4382e-5 → 0.016653 (+0.016619) | -0.21004 → -0.11806 (+0.091979) | -0.21004 → -0.113 (+0.097041) | 3.2132e-10 → 3.9041e-10 (+6.9096e-11) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/125C` | -0.00013579 → 0.011622 (+0.011758) | -0.00013579 → 0.012605 (+0.01274) | -0.20497 → -0.13237 (+0.072606) | -0.20497 → -0.12874 (+0.076234) | 3.1776e-10 → 3.8553e-10 (+6.7764e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/-40C` | -0.0050524 → 0.016315 (+0.021367) | -0.0050524 → 0.017889 (+0.022941) | -0.23616 → -0.13679 (+0.099368) | -0.23616 → -0.12981 (+0.10635) | 2.5726e-10 → 3.1168e-10 (+5.4417e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/27C` | 0.0025503 → 0.020407 (+0.017856) | 0.0025503 → 0.021981 (+0.01943) | -0.19232 → -0.10361 (+0.08871) | -0.19232 → -0.096807 (+0.095518) | 2.5945e-10 → 3.1415e-10 (+5.4693e-11) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/125C` | 0.0069073 → 0.018214 (+0.011307) | 0.0069073 → 0.019635 (+0.012728) | -0.19176 → -0.11978 (+0.071974) | -0.19176 → -0.11416 (+0.077597) | 2.6461e-10 → 3.2015e-10 (+5.5534e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/-40C` | -0.007758 → 0.01551 (+0.023268) | -0.007758 → 0.017273 (+0.025031) | -0.2228 → -0.12496 (+0.097842) | -0.2228 → -0.1171 (+0.1057) | 2.1345e-10 → 2.5883e-10 (+4.5373e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/27C` | 0.0063569 → 0.024542 (+0.018186) | 0.0063569 → 0.026103 (+0.019746) | -0.17586 → -0.090829 (+0.085033) | -0.17586 → -0.083374 (+0.092488) | 2.1922e-10 → 2.6528e-10 (+4.6064e-11) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/125C` | 0.014809 → 0.026921 (+0.012112) | 0.014809 → 0.028332 (+0.013523) | -0.17885 → -0.11007 (+0.068777) | -0.17885 → -0.10373 (+0.075117) | 2.2884e-10 → 2.7633e-10 (+4.7488e-11) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 0.0089263 → 0.02691 (+0.017984) | 0.0089264 → 0.027471 (+0.018544) | -0.17176 → -0.069199 (+0.10256) | -0.17176 → -0.066333 (+0.10543) | 4.0299e-10 → 4.9228e-10 (+8.9284e-11) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/27C` | 0.013456 → 0.03094 (+0.017484) | 0.013456 → 0.031312 (+0.017856) | -0.14045 → -0.044384 (+0.096068) | -0.14045 → -0.04224 (+0.098212) | 3.9984e-10 → 4.881e-10 (+8.8267e-11) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/125C` | 0.012734 → 0.026369 (+0.013634) | 0.012734 → 0.026337 (+0.013603) | -0.1364 → -0.063597 (+0.072808) | -0.1364 → -0.063041 (+0.073364) | 3.9452e-10 → 4.8104e-10 (+8.6524e-11) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 0.022232 → 0.040015 (+0.017783) | 0.022232 → 0.041625 (+0.019394) | -0.14755 → -0.044105 (+0.10345) | -0.14755 → -0.03722 (+0.11034) | 3.076e-10 → 3.7484e-10 (+6.7239e-11) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/27C` | 0.025064 → 0.042591 (+0.017527) | 0.025064 → 0.044103 (+0.019038) | -0.10525 → -0.014286 (+0.090964) | -0.10525 → -0.0081176 (+0.097132) | 3.1323e-10 → 3.814e-10 (+6.8172e-11) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/125C` | 0.022916 → 0.036736 (+0.01382) | 0.022916 → 0.037868 (+0.014952) | -0.10208 → -0.034673 (+0.067403) | -0.10208 → -0.030292 (+0.071784) | 3.2005e-10 → 3.8935e-10 (+6.9298e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 0.023683 → 0.047162 (+0.023479) | 0.023683 → 0.048814 (+0.025131) | -0.10863 → -0.024375 (+0.084257) | -0.10863 → -0.016424 (+0.092208) | 2.5118e-10 → 3.0484e-10 (+5.3665e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/27C` | 0.032389 → 0.050864 (+0.018475) | 0.032389 → 0.052547 (+0.020158) | -0.066457 → 0.0091587 (+0.075615) | -0.066456 → 0.016654 (+0.08311) | 2.6006e-10 → 3.1556e-10 (+5.5502e-11) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/125C` | 0.034627 → 0.046102 (+0.011475) | 0.034627 → 0.047676 (+0.013049) | -0.070663 → -0.010461 (+0.060203) | -0.070663 → -0.004126 (+0.066537) | 2.7186e-10 → 3.299e-10 (+5.8036e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/-40C` | -0.030243 → -0.013916 (+0.016327) | -0.030243 → -0.012447 (+0.017795) | -0.31389 → -0.23092 (+0.082966) | -0.31389 → -0.22467 (+0.089221) | 2.6337e-10 → 3.1805e-10 (+5.4679e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/27C` | -0.024316 → -0.010271 (+0.014045) | -0.024316 → -0.0088499 (+0.015466) | -0.28163 → -0.20507 (+0.076567) | -0.28163 → -0.19935 (+0.082283) | 2.6028e-10 → 3.1407e-10 (+5.3793e-11) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/125C` | -0.017825 → -0.0097789 (+0.0080463) | -0.017825 → -0.0085475 (+0.0092777) | -0.28021 → -0.21859 (+0.061621) | -0.28021 → -0.21386 (+0.066349) | 2.6001e-10 → 3.1329e-10 (+5.3278e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/-40C` | -0.045341 → -0.024051 (+0.021291) | -0.045341 → -0.02246 (+0.022881) | -0.33248 → -0.24134 (+0.091136) | -0.33248 → -0.2351 (+0.097374) | 2.1298e-10 → 2.5732e-10 (+4.434e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/27C` | -0.031716 → -0.014784 (+0.016932) | -0.031716 → -0.013344 (+0.018372) | -0.29431 → -0.21218 (+0.082134) | -0.29431 → -0.2059 (+0.08841) | 2.1515e-10 → 2.5951e-10 (+4.4364e-11) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/125C` | -0.018807 → -0.0079833 (+0.010823) | -0.018807 → -0.0067694 (+0.012037) | -0.29436 → -0.22692 (+0.067443) | -0.29436 → -0.22203 (+0.072332) | 2.212e-10 → 2.6611e-10 (+4.491e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/-40C` | -0.045709 → -0.031032 (+0.014676) | -0.045709 → -0.029298 (+0.016411) | -0.34773 → -0.26271 (+0.085019) | -0.34773 → -0.25621 (+0.091518) | 1.7915e-10 → 2.1638e-10 (+3.7232e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/27C` | -0.029143 → -0.017259 (+0.011884) | -0.029143 → -0.015714 (+0.013429) | -0.2977 → -0.22715 (+0.070542) | -0.2977 → -0.22146 (+0.076231) | 1.8415e-10 → 2.2211e-10 (+3.7959e-11) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/125C` | -0.016407 → -0.0071166 (+0.0092899) | -0.016407 → -0.0059273 (+0.010479) | -0.29231 → -0.23539 (+0.05692) | -0.29231 → -0.22981 (+0.062503) | 1.9369e-10 → 2.33e-10 (+3.9311e-11) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/-40C` | -0.013595 → -0.0050587 (+0.0085365) | -0.013595 → -0.0037987 (+0.0097965) | -0.34355 → -0.26308 (+0.080469) | -0.34355 → -0.25878 (+0.084773) | 3.2663e-10 → 3.964e-10 (+6.9776e-11) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/27C` | -0.0068963 → 0.0022247 (+0.009121) | -0.0068963 → 0.0034047 (+0.010301) | -0.30842 → -0.23176 (+0.076658) | -0.30842 → -0.22748 (+0.080942) | 3.2133e-10 → 3.8965e-10 (+6.8325e-11) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/125C` | -0.0045298 → 0.0023753 (+0.0069052) | -0.0045298 → 0.003227 (+0.0077568) | -0.30282 → -0.23823 (+0.064591) | -0.30282 → -0.23521 (+0.067609) | 3.1749e-10 → 3.8448e-10 (+6.6995e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/-40C` | -0.011234 → 0.0060844 (+0.017319) | -0.011234 → 0.0075869 (+0.018821) | -0.33844 → -0.25625 (+0.082195) | -0.33844 → -0.25032 (+0.08812) | 2.566e-10 → 3.1032e-10 (+5.372e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/27C` | -0.00098293 → 0.012153 (+0.013136) | -0.00098293 → 0.013682 (+0.014665) | -0.29771 → -0.22293 (+0.074775) | -0.29771 → -0.21672 (+0.080983) | 2.5879e-10 → 3.1274e-10 (+5.3951e-11) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/125C` | 0.0050888 → 0.011489 (+0.0064001) | 0.0050888 → 0.012846 (+0.0077573) | -0.29604 → -0.23123 (+0.064812) | -0.29604 → -0.22627 (+0.069767) | 2.639e-10 → 3.1868e-10 (+5.4783e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/-40C` | -0.02791 → -0.002091 (+0.025819) | -0.02791 → -0.00055128 (+0.027358) | -0.32405 → -0.24368 (+0.080374) | -0.32405 → -0.23666 (+0.087389) | 2.128e-10 → 2.5745e-10 (+4.4649e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/27C` | -0.007472 → 0.012827 (+0.020299) | -0.007472 → 0.014241 (+0.021713) | -0.27888 → -0.20769 (+0.071191) | -0.27888 → -0.20108 (+0.077803) | 2.1859e-10 → 2.6397e-10 (+4.5379e-11) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/125C` | 0.010094 → 0.020724 (+0.01063) | 0.010094 → 0.022095 (+0.012001) | -0.28829 → -0.22394 (+0.064349) | -0.28829 → -0.21847 (+0.069823) | 2.2811e-10 → 2.7493e-10 (+4.6816e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 0.0026564 → 0.023971 (+0.021315) | 0.0026564 → 0.02543 (+0.022774) | -0.13038 → -0.021285 (+0.10909) | -0.13038 → -0.015145 (+0.11523) | 3.2619e-10 → 3.9744e-10 (+7.125e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/27C` | 0.0040548 → 0.025031 (+0.020976) | 0.0040548 → 0.026396 (+0.022341) | -0.098262 → 5.7317e-5 (+0.098319) | -0.098262 → 0.005576 (+0.10384) | 3.2313e-10 → 3.9341e-10 (+7.0279e-11) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/125C` | 0.0023876 → 0.018102 (+0.015715) | 0.0023876 → 0.019147 (+0.016759) | -0.0966 → -0.024053 (+0.072546) | -0.0966 → -0.020017 (+0.076582) | 3.206e-10 → 3.8973e-10 (+6.9126e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 0.0021599 → 0.023382 (+0.021222) | 0.0021599 → 0.025064 (+0.022904) | -0.11516 → -0.010296 (+0.10486) | -0.11516 → -0.0024689 (+0.11269) | 2.5767e-10 → 3.1271e-10 (+5.504e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/27C` | 0.0053299 → 0.024944 (+0.019614) | 0.0053299 → 0.026597 (+0.021267) | -0.077158 → 0.01434 (+0.091498) | -0.077158 → 0.021767 (+0.098925) | 2.6099e-10 → 3.1663e-10 (+5.5634e-11) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/125C` | 0.0066575 → 0.0214 (+0.014743) | 0.0066575 → 0.022886 (+0.016228) | -0.080439 → -0.010698 (+0.069742) | -0.080439 → -0.0045345 (+0.075905) | 2.6698e-10 → 3.2363e-10 (+5.6644e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 0.010354 → 0.029426 (+0.019072) | 0.010354 → 0.03132 (+0.020966) | -0.11208 → -0.0063127 (+0.10577) | -0.11208 → 0.0022073 (+0.11429) | 2.1385e-10 → 2.5976e-10 (+4.5918e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/27C` | 0.016913 → 0.031575 (+0.014662) | 0.016913 → 0.033232 (+0.01632) | -0.065428 → 0.023072 (+0.0885) | -0.065428 → 0.031379 (+0.096807) | 2.2046e-10 → 2.6728e-10 (+4.682e-11) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/125C` | 0.01694 → 0.028708 (+0.011768) | 0.016939 → 0.03019 (+0.013251) | -0.066424 → -0.00093959 (+0.065484) | -0.06643 → 0.0060528 (+0.072483) | 2.3079e-10 → 2.7918e-10 (+4.839e-11) |

### clock-path link leg: T-17

| Corner | `t17_hi_c` (s) | `t17_per_c` (s) | `t17_dcd_c` (ratio) | `t17_hi_cb` (s) | `t17_per_cb` (s) | `t17_dcd_cb` (ratio) |
|---|---|---|---|---|---|---|
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 9.9614e-10 → 1.003e-9 (+6.905e-12) | 2e-9 → 2e-9 (+0) | -0.0019276 → 0.0015247 (+0.0034523) | 9.9614e-10 → 1.0023e-9 (+6.185e-12) | 2e-9 → 2e-9 (+0) | -0.0019277 → 0.0011674 (+0.0030951) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/27C` | 9.9835e-10 → 1.0051e-9 (+6.735e-12) | 2e-9 → 2e-9 (+0) | -0.00082255 → 0.0025437 (+0.0033663) | 9.9835e-10 → 1.0044e-9 (+6.035e-12) | 2e-9 → 2e-9 (+0) | -0.00082255 → 0.0021929 (+0.0030154) |
| `mos_tt/vdd_rx=1.080_vdd_tx=1.080V/125C` | 9.9943e-10 → 1.005e-9 (+5.557e-12) | 2e-9 → 2e-9 (+0) | -0.00028343 → 0.0024958 (+0.0027792) | 9.9943e-10 → 1.0043e-9 (+4.877e-12) | 2e-9 → 2e-9 (+0) | -0.00028343 → 0.0021536 (+0.002437) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 9.9901e-10 → 1.0037e-9 (+4.672e-12) | 2e-9 → 2e-9 (+0) | -0.00049587 → 0.0018399 (+0.0023358) | 9.9901e-10 → 1.0032e-9 (+4.172e-12) | 2e-9 → 2e-9 (+0) | -0.00049587 → 0.0015908 (+0.0020867) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/27C` | 1.0002e-9 → 1.0054e-9 (+5.19e-12) | 2e-9 → 2e-9 (+0) | 0.00011575 → 0.0027093 (+0.0025935) | 1.0002e-9 → 1.0049e-9 (+4.67e-12) | 2e-9 → 2e-9 (+0) | 0.00011575 → 0.0024501 (+0.0023343) |
| `mos_tt/vdd_rx=1.200_vdd_tx=1.200V/125C` | 1.0008e-9 → 1.0057e-9 (+4.89e-12) | 2e-9 → 2e-9 (+0) | 0.00038711 → 0.00283 (+0.0024429) | 1.0008e-9 → 1.0051e-9 (+4.35e-12) | 2e-9 → 2e-9 (+0) | 0.00038711 → 0.002562 (+0.0021749) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 9.9898e-10 → 1.0035e-9 (+4.487e-12) | 2e-9 → 2e-9 (+0) | -0.00050861 → 0.0017352 (+0.0022438) | 9.9898e-10 → 1.0031e-9 (+4.077e-12) | 2e-9 → 2e-9 (+0) | -0.00050861 → 0.0015292 (+0.0020378) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/27C` | 9.997e-10 → 1.0047e-9 (+4.952e-12) | 2e-9 → 2e-9 (+0) | -0.00015083 → 0.0023258 (+0.0024766) | 9.997e-10 → 1.0042e-9 (+4.522e-12) | 2e-9 → 2e-9 (+0) | -0.00015083 → 0.00211 (+0.0022608) |
| `mos_tt/vdd_rx=1.320_vdd_tx=1.320V/125C` | 1.0002e-9 → 1.005e-9 (+4.82e-12) | 2e-9 → 2e-9 (+0) | 0.00011541 → 0.0025239 (+0.0024085) | 1.0002e-9 → 1.0046e-9 (+4.37e-12) | 2e-9 → 2e-9 (+0) | 0.00011541 → 0.0023012 (+0.0021858) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 1.003e-9 → 1.0132e-9 (+1.014e-11) | 2e-9 → 2e-9 (+0) | 0.0015089 → 0.006582 (+0.0050731) | 1.003e-9 → 1.0123e-9 (+9.33e-12) | 2e-9 → 2e-9 (+0) | 0.0015089 → 0.0061735 (+0.0046646) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/27C` | 1.0047e-9 → 1.015e-9 (+1.031e-11) | 2e-9 → 2e-9 (+0) | 0.0023506 → 0.0075026 (+0.005152) | 1.0047e-9 → 1.0142e-9 (+9.48e-12) | 2e-9 → 2e-9 (+0) | 0.0023506 → 0.0070921 (+0.0047415) |
| `mos_ss/vdd_rx=1.080_vdd_tx=1.080V/125C` | 1.005e-9 → 1.013e-9 (+8.01e-12) | 2e-9 → 2e-9 (+0) | 0.0024855 → 0.0064914 (+0.0040059) | 1.005e-9 → 1.0122e-9 (+7.19e-12) | 2e-9 → 2e-9 (+0) | 0.0024855 → 0.0060795 (+0.003594) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 1.0026e-9 → 1.0107e-9 (+8.13e-12) | 2e-9 → 2e-9 (+0) | 0.0012746 → 0.0053412 (+0.0040666) | 1.0026e-9 → 1.01e-9 (+7.49e-12) | 2e-9 → 2e-9 (+0) | 0.0012746 → 0.0050193 (+0.0037447) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/27C` | 1.0047e-9 → 1.013e-9 (+8.36e-12) | 2e-9 → 2e-9 (+0) | 0.0023338 → 0.0065159 (+0.004182) | 1.0047e-9 → 1.0124e-9 (+7.72e-12) | 2e-9 → 2e-9 (+0) | 0.0023338 → 0.0061935 (+0.0038596) |
| `mos_ss/vdd_rx=1.200_vdd_tx=1.200V/125C` | 1.0062e-9 → 1.0133e-9 (+7.14e-12) | 2e-9 → 2e-9 (+0) | 0.0030829 → 0.0066569 (+0.0035739) | 1.0062e-9 → 1.0127e-9 (+6.49e-12) | 2e-9 → 2e-9 (+0) | 0.0030829 → 0.0063294 (+0.0032465) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 1.0031e-9 → 1.009e-9 (+5.93e-12) | 2e-9 → 2e-9 (+0) | 0.001555 → 0.0045215 (+0.0029665) | 1.0031e-9 → 1.0086e-9 (+5.46e-12) | 2e-9 → 2e-9 (+0) | 0.001555 → 0.0042839 (+0.0027289) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/27C` | 1.0048e-9 → 1.0113e-9 (+6.51e-12) | 2e-9 → 2e-9 (+0) | 0.0023743 → 0.0056287 (+0.0032543) | 1.0048e-9 → 1.0108e-9 (+6.01e-12) | 2e-9 → 2e-9 (+0) | 0.0023743 → 0.0053802 (+0.0030059) |
| `mos_ss/vdd_rx=1.320_vdd_tx=1.320V/125C` | 1.0062e-9 → 1.0126e-9 (+6.43e-12) | 2e-9 → 2e-9 (+0) | 0.0030919 → 0.006303 (+0.0032112) | 1.0062e-9 → 1.0121e-9 (+5.89e-12) | 2e-9 → 2e-9 (+0) | 0.0030919 → 0.0060373 (+0.0029454) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 9.9366e-10 → 9.9594e-10 (+2.286e-12) | 2e-9 → 2e-9 (+0) | -0.0031716 → -0.0020286 (+0.001143) | 9.9366e-10 → 9.9542e-10 (+1.762e-12) | 2e-9 → 2e-9 (+0) | -0.0031716 → -0.0022905 (+0.00088112) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/27C` | 9.9481e-10 → 9.9751e-10 (+2.705e-12) | 2e-9 → 2e-9 (+0) | -0.002597 → -0.0012445 (+0.0013525) | 9.9481e-10 → 9.9698e-10 (+2.173e-12) | 2e-9 → 2e-9 (+0) | -0.002597 → -0.0015103 (+0.0010867) |
| `mos_ff/vdd_rx=1.080_vdd_tx=1.080V/125C` | 9.9515e-10 → 9.9753e-10 (+2.388e-12) | 2e-9 → 2e-9 (+0) | -0.0024273 → -0.0012334 (+0.0011939) | 9.9515e-10 → 9.97e-10 (+1.85e-12) | 2e-9 → 2e-9 (+0) | -0.0024273 → -0.0015023 (+0.00092493) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 9.9556e-10 → 9.979e-10 (+2.344e-12) | 2e-9 → 2e-9 (+0) | -0.0022212 → -0.0010488 (+0.0011724) | 9.9556e-10 → 9.975e-10 (+1.94e-12) | 2e-9 → 2e-9 (+0) | -0.0022212 → -0.001251 (+0.00097027) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/27C` | 9.9594e-10 → 9.9866e-10 (+2.71e-12) | 2e-9 → 2e-9 (+0) | -0.0020276 → -0.00067252 (+0.0013551) | 9.9594e-10 → 9.9823e-10 (+2.285e-12) | 2e-9 → 2e-9 (+0) | -0.0020276 → -0.0008849 (+0.0011427) |
| `mos_ff/vdd_rx=1.200_vdd_tx=1.200V/125C` | 9.9599e-10 → 9.9843e-10 (+2.443e-12) | 2e-9 → 2e-9 (+0) | -0.0020066 → -0.00078485 (+0.0012217) | 9.9599e-10 → 9.9801e-10 (+2.019e-12) | 2e-9 → 2e-9 (+0) | -0.0020066 → -0.00099683 (+0.0010098) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 9.9646e-10 → 9.9818e-10 (+1.721e-12) | 2e-9 → 2e-9 (+0) | -0.0017709 → -0.00091036 (+0.00086049) | 9.9646e-10 → 9.9785e-10 (+1.387e-12) | 2e-9 → 2e-9 (+0) | -0.0017708 → -0.0010776 (+0.0006932) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/27C` | 9.9641e-10 → 9.986e-10 (+2.192e-12) | 2e-9 → 2e-9 (+0) | -0.0017952 → -0.00069906 (+0.0010961) | 9.9641e-10 → 9.9825e-10 (+1.838e-12) | 2e-9 → 2e-9 (+0) | -0.0017952 → -0.00087599 (+0.00091918) |
| `mos_ff/vdd_rx=1.320_vdd_tx=1.320V/125C` | 9.9645e-10 → 9.9864e-10 (+2.193e-12) | 2e-9 → 2e-9 (+0) | -0.0017757 → -0.00067924 (+0.0010964) | 9.9645e-10 → 9.9829e-10 (+1.842e-12) | 2e-9 → 2e-9 (+0) | -0.0017757 → -0.00085463 (+0.00092104) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 9.9171e-10 → 9.9717e-10 (+5.452e-12) | 2e-9 → 2e-9 (+0) | -0.0041434 → -0.0014173 (+0.0027261) | 9.9171e-10 → 9.9649e-10 (+4.779e-12) | 2e-9 → 2e-9 (+0) | -0.0041434 → -0.001754 (+0.0023894) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/27C` | 9.9484e-10 → 1.0001e-9 (+5.281e-12) | 2e-9 → 2e-9 (+0) | -0.0025807 → 6.0263e-5 (+0.002641) | 9.9484e-10 → 9.9946e-10 (+4.625e-12) | 2e-9 → 2e-9 (+0) | -0.0025808 → -0.00026857 (+0.0023122) |
| `mos_sf/vdd_rx=1.080_vdd_tx=1.080V/125C` | 9.9764e-10 → 1.0016e-9 (+4.008e-12) | 2e-9 → 2e-9 (+0) | -0.0011792 → 0.00082599 (+0.0020052) | 9.9764e-10 → 1.001e-9 (+3.358e-12) | 2e-9 → 2e-9 (+0) | -0.0011792 → 0.00050221 (+0.0016814) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 9.9636e-10 → 9.9923e-10 (+2.87e-12) | 2e-9 → 2e-9 (+0) | -0.0018209 → -0.00038616 (+0.0014348) | 9.9636e-10 → 9.9876e-10 (+2.4e-12) | 2e-9 → 2e-9 (+0) | -0.0018209 → -0.00062084 (+0.0012001) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/27C` | 9.9798e-10 → 1.0015e-9 (+3.466e-12) | 2e-9 → 2e-9 (+0) | -0.001008 → 0.00072699 (+0.0017349) | 9.9798e-10 → 1.001e-9 (+2.996e-12) | 2e-9 → 2e-9 (+0) | -0.001008 → 0.00049055 (+0.0014985) |
| `mos_sf/vdd_rx=1.200_vdd_tx=1.200V/125C` | 9.993e-10 → 1.0028e-9 (+3.447e-12) | 2e-9 → 2e-9 (+0) | -0.00034839 → 0.0013754 (+0.0017238) | 9.993e-10 → 1.0023e-9 (+2.957e-12) | 2e-9 → 2e-9 (+0) | -0.00034839 → 0.0011285 (+0.0014769) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 9.9813e-10 → 1.0009e-9 (+2.814e-12) | 2e-9 → 2e-9 (+0) | -0.00093723 → 0.00046834 (+0.0014056) | 9.9813e-10 → 1.0006e-9 (+2.444e-12) | 2e-9 → 2e-9 (+0) | -0.00093723 → 0.00028385 (+0.0012211) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/27C` | 9.9884e-10 → 1.0022e-9 (+3.395e-12) | 2e-9 → 2e-9 (+0) | -0.00058273 → 0.001113 (+0.0016957) | 9.9884e-10 → 1.0018e-9 (+3.005e-12) | 2e-9 → 2e-9 (+0) | -0.00058273 → 0.00091936 (+0.0015021) |
| `mos_sf/vdd_rx=1.320_vdd_tx=1.320V/125C` | 9.9962e-10 → 1.003e-9 (+3.358e-12) | 2e-9 → 2e-9 (+0) | -0.00018899 → 0.0014882 (+0.0016772) | 9.9962e-10 → 1.0026e-9 (+2.958e-12) | 2e-9 → 2e-9 (+0) | -0.00018899 → 0.0012889 (+0.0014779) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/-40C` | 1.0005e-9 → 1.0087e-9 (+8.14e-12) | 2e-9 → 2e-9 (+0) | 0.00026909 → 0.0043407 (+0.0040716) | 1.0005e-9 → 1.0079e-9 (+7.4e-12) | 2e-9 → 2e-9 (+0) | 0.00026909 → 0.0039701 (+0.003701) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/27C` | 1.0016e-9 → 1.0095e-9 (+7.91e-12) | 2e-9 → 2e-9 (+0) | 0.00080519 → 0.0047578 (+0.0039526) | 1.0016e-9 → 1.0088e-9 (+7.17e-12) | 2e-9 → 2e-9 (+0) | 0.00080519 → 0.0043892 (+0.003584) |
| `mos_fs/vdd_rx=1.080_vdd_tx=1.080V/125C` | 1.0011e-9 → 1.0077e-9 (+6.59e-12) | 2e-9 → 2e-9 (+0) | 0.00056539 → 0.0038618 (+0.0032964) | 1.0011e-9 → 1.007e-9 (+5.85e-12) | 2e-9 → 2e-9 (+0) | 0.00056539 → 0.003489 (+0.0029236) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/-40C` | 1.0016e-9 → 1.0075e-9 (+5.93e-12) | 2e-9 → 2e-9 (+0) | 0.00078055 → 0.0037447 (+0.0029641) | 1.0016e-9 → 1.0069e-9 (+5.39e-12) | 2e-9 → 2e-9 (+0) | 0.00078055 → 0.0034756 (+0.002695) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/27C` | 1.0024e-9 → 1.0086e-9 (+6.23e-12) | 2e-9 → 2e-9 (+0) | 0.0011989 → 0.0043145 (+0.0031156) | 1.0024e-9 → 1.0081e-9 (+5.66e-12) | 2e-9 → 2e-9 (+0) | 0.0011989 → 0.0040324 (+0.0028335) |
| `mos_fs/vdd_rx=1.200_vdd_tx=1.200V/125C` | 1.0023e-9 → 1.0079e-9 (+5.65e-12) | 2e-9 → 2e-9 (+0) | 0.0011375 → 0.0039593 (+0.0028218) | 1.0023e-9 → 1.0073e-9 (+5.06e-12) | 2e-9 → 2e-9 (+0) | 0.0011375 → 0.003665 (+0.0025275) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/-40C` | 1e-9 → 1.0056e-9 (+5.53e-12) | 2e-9 → 2e-9 (+0) | 1.8691e-5 → 0.0027868 (+0.0027681) | 1e-9 → 1.0051e-9 (+5.1e-12) | 2e-9 → 2e-9 (+0) | 1.8682e-5 → 0.0025684 (+0.0025498) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/27C` | 1.0008e-9 → 1.0066e-9 (+5.81e-12) | 2e-9 → 2e-9 (+0) | 0.00041291 → 0.0033218 (+0.0029089) | 1.0008e-9 → 1.0062e-9 (+5.35e-12) | 2e-9 → 2e-9 (+0) | 0.0004129 → 0.0030884 (+0.0026755) |
| `mos_fs/vdd_rx=1.320_vdd_tx=1.320V/125C` | 1.0012e-9 → 1.0067e-9 (+5.48e-12) | 2e-9 → 2e-9 (+0) | 0.00061807 → 0.0033587 (+0.0027406) | 1.0012e-9 → 1.0062e-9 (+4.98e-12) | 2e-9 → 2e-9 (+0) | 0.00061822 → 0.0031122 (+0.0024939) |

Each cell of a link leg's tables is `schematic → extracted (Δ)`, Δ the absolute difference in the column's unit, and **bold** marks a side that misses its own limit. A column with no limit (`—` in the summary) is a report-only measurement: both sides read `pass` whatever their value, so its number is an observation, never a verdict. The corner id names the family's supplies (`vdd_*`), which the grid sweeps together.
<!-- /delta-tables -->

What it measured. **T-01 passes at all 45 corners with both ends extracted**: `t01_bit_errors`
is 0 at every corner on the extracted side and on the schematic side, `mos_ss/1.080V/-40C`
included, where the two older streams read 32 (`records/20261213T064802Z`,
`records/20261213T161444Z`). `t01_open_phases` reads 6 to 14 extracted against 5 to 11
schematic: the sampling window is wider, not narrower, with the extracted parasitics on the
DR-0042 receiver. `t01_samples_compared` is 2540 at every corner on both sides. T-09, T-15,
T-16, T-18 and T-26 pass with it, and T-17 on the clock-path leg reads -0.229 % to +0.750 %
extracted against +/-3 % (-0.414 % to +0.309 % schematic). 5085 delta rows over the two legs,
0 fail, 0 error; the archived campaign's four T-02 report-only errors are gone.

Every one of the 60 shards launched: `unfinished: []` on both legs, `runner_compatibility:
match` on every job, runner klt 0.10.0. The fleet refused `batch_no_capacity` eight times on
the `channel_eye` leg and twice on `clock_path`, and each refusal was waited out under the
request's `max_concurrent_jobs: 6` and `--wait-for-capacity 600`, where every earlier submission
of this campaign lost shards. The wall clock was 38 min for the two legs, fleet queue included,
against 15 min 32 s on 2026-12-13. The extracted netlists are the extraction record's:
`aib_io_rx` `d289cd6d…` (52 devices, the DR-0042 pair included) and `aib_io_tx` `b78eb816…`,
540 devices over the four cells. The three qualifications of the archived campaign travel with
these numbers unchanged: `model_mismatch` carries `diodevdd_2kv` on the schematic side only
(the deck omits the two ESD diodes per unit), each cell is extracted independently of the
others, and the deck's substrate net is a DC reference.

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

The tables for this record are not carried inline, which keeps this README under GitHub's
500 KiB render limit; print them with
`python3 -I layout/pex/delta_tables.py layout/pex/records/20261213T064802Z --print`.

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
PVT-FULL, batch fleet) has been submitted eight times, the eighth in flight, and has not
completed. On 2026-12-15
two of its shards were spot-interrupted. On 2026-12-23 all 30 shards were lost before any
corner ran: 17 to the `batch-runner-submit` credential blink (2AMLogic/2am#10176) and 13
to `batch_no_capacity`. On 2026-12-24 at 02:11Z 28 of 30 were refused `batch_no_capacity`
and the two that ran were schematic shards whose extracted twins were lost. On
2026-12-24 at 16:00Z, on the shipped stream `f9d84ab6…`, the four cells extracted and the
first schematic shard's launch was refused `batch_no_capacity` until the run was stopped.
On 2026-12-28 at 05:38Z, unpaced, the extracted side launched 12 of 15 and lost the 13th's
single 600 s wait. The capacity cause has been one since December 23: durable `request-*`
admission holds that belong to no live launch, five then and six on December 24, take 160 to
192 of the fleet's 224 vCPU (2AMLogic/2am#10101), so one launch is admitted at a time and the
request's 15 simultaneous waiters refuse each other (2AMLogic/2am#10172). A record is
committed only complete: `unfinished: []`, every corner measured; no partial one is kept,
and nothing ran locally in place of the fleet. The
campaign cannot be made narrow instead. One extracted corner is about 11.5 min
single-threaded on this stream (the probe above), so the 45 are about 8.6 h on one admitted
launch, against about 40 min in the request's 15 parallel shards. #541 tracks that bench;
the T-15 gap text in `signoff/block-manifest.json` quotes the probes until then.

**Paced, on 2026-12-28 (#591).** The column request now carries `batch.max_concurrent_jobs: 6`
(`LINK_MAX_CONCURRENT_JOBS`, the pacing the family link legs got in #680): before it, the 15
shards of a side all drew on one 600 s deadline from the start of the run. Two submissions
from one dispatch worker (`batch-runner-submit` profile, pinned klt 0.10.0,
`--wait-for-capacity 600 --max-units-per-job 3`, `PEX_WORK` kept) each got further than any
before them and were each refused by a different fleet cause, so neither wrote a record:

| Submit | Wall | Schematic side | Extracted side | Lost |
|---|---:|---|---|---|
| 11:04Z | 59 min 51 s | 15 of 15 | 14 of 15 | shard 6 (`mos_ff/1.080V/*`): `batch_no_capacity`, 5 launch attempts in its 600 s and none fit |
| 12:04Z | 60 min 46 s | 15 of 15 | 15 launched, 13 collected | shards 8 (`mos_ff/1.320V/*`) and 11 (`mos_sf/1.320V/*`): Spot-reclaimed at 12:48Z, `interrupted` past `batch.interrupted_grace_s = 300 s`, no re-launch |

The 11:04Z refusal's diagnostic, from `klt pex`: 544 vCPU already running + 480 vCPU in
flight (launches admitted but not yet in the inventory, 2AMLogic/2am#9936) + 64 vCPU under 2
durable `request-*` holds of finished jobs (2AMLogic/2am#10251) + 64 vCPU under 2 launches
with unconfirmed admission (2AMLogic/2am#10327) against `BATCH_MAX_VCPU = 1024`, so -64 vCPU
was left and no instance type fit. The two held blocks are the stranded-reservation defect
2AMLogic/2am#10366 tracks; without either one the 32 vCPU shard would have fit. The 12:04Z
run waited out all 10 of its `batch_no_capacity` refusals and lost nothing to capacity; its
two shards died on Spot. The 11:04Z run waited out 17 of 18. Every job that ran in either
was `runner_compatibility: match`. Both leg trees are kept under their `PEX_WORK`
(`/tmp/loom-nt/pex-work-591-110410/` and `/tmp/loom-nt/pex-work-591-attempt2/` on
`loom-crew-8`), with 621 and 1242 error rows over the three and six corners that never ran.
klt refuses `--resume` with two or more `--top` (`pex_multi_top_unsupported`,
2AMLogic/klayout-tools#11583), so a multi-top leg that loses one shard starts over where a
pin leg resumes. A third paced submission left at 13:07Z from the same worker.

When a run lands, the increment is `delta_tables.py layout/pex/records/<UTC>`, the README
block, the T-15 gap re-cite and the signoff re-render. One thing to watch in that run: on
the fleet's nodes a three-corner extracted shard is about 13 min (35 min on this worker's
timing), well inside the 3600 s whole-job ceiling.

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
| `test_run_pex.sh` | offline self-test of the runner's abort contract, of `extract`'s and every delta leg's command line (`delta` in place, `probe` staged), of the record's request pins, of the single-top arguments every `extract` call and pin leg carries and of the link arguments every link leg carries, whole and in order, that a failed argument helper stops the run before `klt pex` or a record, that a link family added to the generator runs under `links` and `all` with no runner edit, that an unreadable leg list stops the run the same way, and that reused directories, concurrent runs and fleet refusals preserve complete records and resumable pin legs, against a stubbed `klt pex` |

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
python3 -I layout/pex/delta_tables.py layout/pex/records/20261227T232055Z --check  # README tables, the shipped stream's link legs
python3 -I layout/pex/delta_tables.py layout/pex/records/20261228T045443Z --check  # README tables, the shipped stream's pin legs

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
runs anything. CI runs the four offline commands above (`scripts/ci/check_local.sh evidence`).
Set up the PDK to replay the extractions and simulations. A new delta record needs its own marker
pair in this README before the last command will write into it.

A `delta` leg stops the campaign with exit 7 when klt reports unfinished shards or a fleet
error in `backend_failure.code` or `delta[].error.code`. For example, an extracted-side
`batch_no_capacity` or a single corner's `batch_job_timeout` can leave `unfinished[]` empty.
On 2026-12-27 the three refused `channel_eye` submissions were stopped by hand after klt
returned 4. The runner now publishes a record only after all legs finish. A measurement outside
its limit keeps its failing grade in the record.

Set `PEX_WORK` to retain the work directory. Each invocation prints its own directory under
`PEX_WORK/run.*` for reports and logs. A second invocation using the same `PEX_WORK` exits 4
while the first holds the lock. With `PEX_WORK` unset, the runner removes its scratch directory
on exit.

The single-top pin legs use `--resume` with stable directories under `PEX_WORK/out/<leg>`.
After a refusal the printed command re-attaches to completed shards and dispatches the missing
ones. The multi-top link and column legs start in fresh directories. On a refusal the runner
prints the directory holding the shard map for `klt sim --attach`. klt tracks multi-top resume
support in [klayout-tools#11583](https://github.com/2AMLogic/klayout-tools/issues/11583).
