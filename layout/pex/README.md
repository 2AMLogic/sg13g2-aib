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
shipped stream" below): the extracted T-01 bit-error test passes at all 45 corners with both ends
extracted, `t01_bit_errors` 0 everywhere, and every other row the two families measure passes with it. Until it landed, five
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
campaign on the shipped stream keeps all nine inside the limit at every corner, 2.58 to
45.84 ps extracted ([records/20261228T134223Z](records/20261228T134223Z/record.json);
"Results" and "The 45-corner campaign" below; #541).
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
| `records/20261227T232055Z` | channel eye, clock path: both ends extracted, T-01 bit-error test passes at 45 of 45 corners | `f9d84ab6…` | current: the shipped stream's link campaign on the DR-0042 receiver (#591), 5085 delta rows, 0 fail, 0 error |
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
metal and multi-via resistor straps), not a sizing one; no cell's netlist moved. These campaigns
record T-24 and T-01 failing. T-24 is still open (#551). The T-01 failure was diagnosed in DR-0041
(see "The T-01 failure" below) and answered by the DR-0042 receiver change: the extracted T-01 bit-error
test passes at all 45 corners on the shipped stream (T-01 also carries T-14's skew limit, whose
pooled statistical gate still fails). Every value here is a layout-extracted estimate, not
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

What it measured. **The extracted T-01 bit-error test passes at all 45 corners with both ends
extracted**: `t01_bit_errors`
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

#### The column campaign on the shipped stream (`records/20261228T134223Z/`, stream `f9d84ab6…`)

<!-- delta-tables:layout/pex/records/20261228T134223Z -->
Source: `layout/pex/records/20261228T134223Z/` (`column_skew.pex.report.json`), klt 0.10.0, input `f9d84ab6…`. Derived from the record's `delta[]` by `python3 -I layout/pex/delta_tables.py layout/pex/records/20261228T134223Z`; CI fails when this block differs from what that prints.

### column-skew leg (`column_skew`) summary

9315 delta rows over 45 corners: 9315 pass, 0 fail, 0 error on the extracted side; `schematic_failed` is 0.

| Row | Measurement | Limit | Pass | Fail | Error | Schematic min … max | Extracted min … max | Δ min … max | Binding corner (extracted) |
|---|---|---|---:|---:|---:|---|---|---|---|
| T-15 | `t15_column_end_all_rise` | -6e-11 – 6e-11 s | 45 | 0 | 0 | 1.0459e-11 … 1.7179e-11 | 1.3527e-11 … 2.197e-11 | +18.889 … +34.129 | mos_ss/1.080V/-40C (2.197e-11 s) |
| T-15 | `t15_column_end_all_fall` | -6e-11 – 6e-11 s | 45 | 0 | 0 | 1.4629e-11 … 2.1892e-11 | 1.6623e-11 … 2.6138e-11 | +4.311 … +24.134 | mos_ss/1.080V/-40C (2.6138e-11 s) |
| T-15 | `t15_column_end_alternate` | -6e-11 – 6e-11 s | 45 | 0 | 0 | 1.1649e-11 … 2.809e-11 | 1.3963e-11 … 4.5843e-11 | -1.843 … +72.023 | mos_ss/1.080V/-40C (4.5843e-11 s) |
| T-15 | `t15_column_centre_all_rise` | -6e-11 – 6e-11 s | 45 | 0 | 0 | 1.972e-12 … 3.464e-12 | 2.576e-12 … 4.424e-12 | +20.234 … +36.26 | mos_ss/1.080V/-40C (4.424e-12 s) |
| T-15 | `t15_column_centre_all_fall` | -6e-11 – 6e-11 s | 45 | 0 | 0 | 2.744e-12 … 4.857e-12 | 3.193e-12 … 5.187e-12 | -0.827 … +29.926 | mos_ss/1.080V/-40C (5.187e-12 s) |
| T-15 | `t15_column_centre_alternate` | -6e-11 – 6e-11 s | 45 | 0 | 0 | 2.771e-12 … 1.374e-11 | 3.147e-12 … 2.5644e-11 | -54.234 … +233.211 | mos_ss/1.080V/27C (2.5644e-11 s) |
| T-15 | `t15_column_both_all_rise` | -6e-11 – 6e-11 s | 45 | 0 | 0 | 2.338e-12 … 4.032e-12 | 2.955e-12 … 5.094e-12 | +19.221 … +32.741 | mos_ss/1.080V/-40C (5.094e-12 s) |
| T-15 | `t15_column_both_all_fall` | -6e-11 – 6e-11 s | 45 | 0 | 0 | 3.038e-12 … 5.567e-12 | 3.647e-12 … 6.103e-12 | +0.898 … +32.001 | mos_ss/1.080V/-40C (6.103e-12 s) |
| T-15 | `t15_column_both_alternate` | -6e-11 – 6e-11 s | 45 | 0 | 0 | 3.022e-12 … 1.4286e-11 | 3.094e-12 … 2.6342e-11 | -53.406 … +211.633 | mos_ss/1.080V/27C (2.6342e-11 s) |
| — | `end_all_rise.t_d0` | — | 45 | 0 | 0 | 2.1728e-9 … 2.2958e-9 | 2.1966e-9 … 2.3496e-9 | +1.092 … +2.342 | — |
| — | `end_all_rise.t_d1` | — | 45 | 0 | 0 | 2.1735e-9 … 2.2969e-9 | 2.1975e-9 … 2.351e-9 | +1.102 … +2.353 | — |
| — | `end_all_rise.t_d2` | — | 45 | 0 | 0 | 2.1742e-9 … 2.298e-9 | 2.1984e-9 … 2.3523e-9 | +1.111 … +2.363 | — |
| — | `end_all_rise.t_d3` | — | 45 | 0 | 0 | 2.1749e-9 … 2.299e-9 | 2.1993e-9 … 2.3536e-9 | +1.12 … +2.373 | — |
| — | `end_all_rise.t_d4` | — | 45 | 0 | 0 | 2.1756e-9 … 2.3001e-9 | 2.2001e-9 … 2.3549e-9 | +1.127 … +2.385 | — |
| — | `end_all_rise.t_d5` | — | 45 | 0 | 0 | 2.1763e-9 … 2.301e-9 | 2.201e-9 … 2.3561e-9 | +1.133 … +2.397 | — |
| — | `end_all_rise.t_d6` | — | 45 | 0 | 0 | 2.177e-9 … 2.302e-9 | 2.2018e-9 … 2.3574e-9 | +1.142 … +2.409 | — |
| — | `end_all_rise.t_d7` | — | 45 | 0 | 0 | 2.1776e-9 … 2.303e-9 | 2.2027e-9 … 2.3587e-9 | +1.151 … +2.42 | — |
| — | `end_all_rise.t_d8` | — | 45 | 0 | 0 | 2.1782e-9 … 2.304e-9 | 2.2035e-9 … 2.36e-9 | +1.159 … +2.431 | — |
| — | `end_all_rise.t_d9` | — | 45 | 0 | 0 | 2.1788e-9 … 2.305e-9 | 2.2042e-9 … 2.3612e-9 | +1.167 … +2.441 | — |
| — | `end_all_rise.t_d10` | — | 45 | 0 | 0 | 2.1794e-9 … 2.3059e-9 | 2.2049e-9 … 2.3624e-9 | +1.174 … +2.451 | — |
| — | `end_all_rise.t_d11` | — | 45 | 0 | 0 | 2.1809e-9 … 2.3083e-9 | 2.2069e-9 … 2.3655e-9 | +1.194 … +2.478 | — |
| — | `end_all_rise.t_d12` | — | 45 | 0 | 0 | 2.1813e-9 … 2.3089e-9 | 2.2075e-9 … 2.3663e-9 | +1.2 … +2.486 | — |
| — | `end_all_rise.t_d13` | — | 45 | 0 | 0 | 2.1817e-9 … 2.3095e-9 | 2.2081e-9 … 2.3671e-9 | +1.206 … +2.493 | — |
| — | `end_all_rise.t_d14` | — | 45 | 0 | 0 | 2.1821e-9 … 2.3101e-9 | 2.2085e-9 … 2.3678e-9 | +1.211 … +2.5 | — |
| — | `end_all_rise.t_d15` | — | 45 | 0 | 0 | 2.1824e-9 … 2.3106e-9 | 2.209e-9 … 2.3685e-9 | +1.216 … +2.506 | — |
| — | `end_all_rise.t_d16` | — | 45 | 0 | 0 | 2.1827e-9 … 2.311e-9 | 2.2093e-9 … 2.369e-9 | +1.22 … +2.511 | — |
| — | `end_all_rise.t_d17` | — | 45 | 0 | 0 | 2.183e-9 … 2.3113e-9 | 2.2097e-9 … 2.3695e-9 | +1.223 … +2.516 | — |
| — | `end_all_rise.t_d18` | — | 45 | 0 | 0 | 2.1831e-9 … 2.3116e-9 | 2.2099e-9 … 2.3698e-9 | +1.226 … +2.519 | — |
| — | `end_all_rise.t_d19` | — | 45 | 0 | 0 | 2.1833e-9 … 2.3118e-9 | 2.2101e-9 … 2.3701e-9 | +1.228 … +2.522 | — |
| — | `end_all_rise.vddio_min_d19` | — | 45 | 0 | 0 | 1.0092 … 1.239 | 1.007 … 1.2366 | -0.246 … -0.088 | — |
| — | `end_all_rise.vss_max_d19` | — | 45 | 0 | 0 | 0.0092299 … 0.029842 | 0.0092884 … 0.028632 | -4.054 … +1.548 | — |
| — | `end_all_fall.t_d0` | — | 45 | 0 | 0 | 2.1687e-9 … 2.3045e-9 | 2.1938e-9 … 2.368e-9 | +1.157 … +2.802 | — |
| — | `end_all_fall.t_d1` | — | 45 | 0 | 0 | 2.1696e-9 … 2.3059e-9 | 2.1949e-9 … 2.3698e-9 | +1.166 … +2.816 | — |
| — | `end_all_fall.t_d2` | — | 45 | 0 | 0 | 2.1705e-9 … 2.3073e-9 | 2.1959e-9 … 2.3716e-9 | +1.173 … +2.83 | — |
| — | `end_all_fall.t_d3` | — | 45 | 0 | 0 | 2.1714e-9 … 2.3086e-9 | 2.1971e-9 … 2.3733e-9 | +1.179 … +2.843 | — |
| — | `end_all_fall.t_d4` | — | 45 | 0 | 0 | 2.1724e-9 … 2.3099e-9 | 2.1982e-9 … 2.3749e-9 | +1.189 … +2.856 | — |
| — | `end_all_fall.t_d5` | — | 45 | 0 | 0 | 2.1733e-9 … 2.3111e-9 | 2.1993e-9 … 2.3765e-9 | +1.197 … +2.869 | — |
| — | `end_all_fall.t_d6` | — | 45 | 0 | 0 | 2.1741e-9 … 2.3123e-9 | 2.2004e-9 … 2.3781e-9 | +1.206 … +2.881 | — |
| — | `end_all_fall.t_d7` | — | 45 | 0 | 0 | 2.175e-9 … 2.3134e-9 | 2.2014e-9 … 2.3797e-9 | +1.213 … +2.891 | — |
| — | `end_all_fall.t_d8` | — | 45 | 0 | 0 | 2.1759e-9 … 2.3146e-9 | 2.2024e-9 … 2.3813e-9 | +1.222 … +2.902 | — |
| — | `end_all_fall.t_d9` | — | 45 | 0 | 0 | 2.1767e-9 … 2.3157e-9 | 2.2035e-9 … 2.3828e-9 | +1.23 … +2.912 | — |
| — | `end_all_fall.t_d10` | — | 45 | 0 | 0 | 2.1775e-9 … 2.3168e-9 | 2.2045e-9 … 2.3841e-9 | +1.238 … +2.921 | — |
| — | `end_all_fall.t_d11` | — | 45 | 0 | 0 | 2.1797e-9 … 2.3196e-9 | 2.2071e-9 … 2.3878e-9 | +1.261 … +2.941 | — |
| — | `end_all_fall.t_d12` | — | 45 | 0 | 0 | 2.1803e-9 … 2.3205e-9 | 2.208e-9 … 2.3888e-9 | +1.27 … +2.946 | — |
| — | `end_all_fall.t_d13` | — | 45 | 0 | 0 | 2.181e-9 … 2.3213e-9 | 2.2087e-9 … 2.3898e-9 | +1.274 … +2.95 | — |
| — | `end_all_fall.t_d14` | — | 45 | 0 | 0 | 2.1815e-9 … 2.322e-9 | 2.2094e-9 … 2.3906e-9 | +1.278 … +2.954 | — |
| — | `end_all_fall.t_d15` | — | 45 | 0 | 0 | 2.1821e-9 … 2.3226e-9 | 2.21e-9 … 2.3913e-9 | +1.282 … +2.957 | — |
| — | `end_all_fall.t_d16` | — | 45 | 0 | 0 | 2.1825e-9 … 2.3232e-9 | 2.2106e-9 … 2.392e-9 | +1.285 … +2.96 | — |
| — | `end_all_fall.t_d17` | — | 45 | 0 | 0 | 2.1829e-9 … 2.3237e-9 | 2.211e-9 … 2.3925e-9 | +1.288 … +2.963 | — |
| — | `end_all_fall.t_d18` | — | 45 | 0 | 0 | 2.1832e-9 … 2.324e-9 | 2.2113e-9 … 2.3929e-9 | +1.29 … +2.965 | — |
| — | `end_all_fall.t_d19` | — | 45 | 0 | 0 | 2.1834e-9 … 2.3243e-9 | 2.2116e-9 … 2.3933e-9 | +1.293 … +2.966 | — |
| — | `end_all_fall.vddio_min_d19` | — | 45 | 0 | 0 | 1.0579 … 1.2958 | 1.0628 … 1.3014 | +0.088 … +0.827 | — |
| — | `end_all_fall.vss_max_d19` | — | 45 | 0 | 0 | 0.04332 … 0.114 | 0.042128 … 0.11175 | -3.701 … -1.698 | — |
| — | `end_alternate.t_d0` | — | 45 | 0 | 0 | 2.1728e-9 … 2.2958e-9 | 2.1965e-9 … 2.3495e-9 | +1.09 … +2.34 | — |
| — | `end_alternate.t_d1` | — | 45 | 0 | 0 | 2.1692e-9 … 2.3057e-9 | 2.1946e-9 … 2.3698e-9 | +1.169 … +2.825 | — |
| — | `end_alternate.t_d2` | — | 45 | 0 | 0 | 2.1742e-9 … 2.2978e-9 | 2.1981e-9 … 2.3519e-9 | +1.101 … +2.353 | — |
| — | `end_alternate.t_d3` | — | 45 | 0 | 0 | 2.1706e-9 … 2.308e-9 | 2.1964e-9 … 2.3733e-9 | +1.191 … +2.865 | — |
| — | `end_alternate.t_d4` | — | 45 | 0 | 0 | 2.1755e-9 … 2.2997e-9 | 2.1997e-9 … 2.3541e-9 | +1.112 … +2.364 | — |
| — | `end_alternate.t_d5` | — | 45 | 0 | 0 | 2.1719e-9 … 2.3103e-9 | 2.1983e-9 … 2.3766e-9 | +1.213 … +2.902 | — |
| — | `end_alternate.t_d6` | — | 45 | 0 | 0 | 2.1768e-9 … 2.3015e-9 | 2.2012e-9 … 2.3561e-9 | +1.12 … +2.376 | — |
| — | `end_alternate.t_d7` | — | 45 | 0 | 0 | 2.1732e-9 … 2.3126e-9 | 2.2001e-9 … 2.38e-9 | +1.235 … +2.937 | — |
| — | `end_alternate.t_d8` | — | 45 | 0 | 0 | 2.1781e-9 … 2.3033e-9 | 2.2026e-9 … 2.3583e-9 | +1.128 … +2.389 | — |
| — | `end_alternate.t_d9` | — | 45 | 0 | 0 | 2.1744e-9 … 2.3147e-9 | 2.2017e-9 … 2.3831e-9 | +1.255 … +2.967 | — |
| — | `end_alternate.t_d10` | — | 45 | 0 | 0 | 2.1792e-9 … 2.305e-9 | 2.204e-9 … 2.3604e-9 | +1.138 … +2.401 | — |
| — | `end_alternate.t_d11` | — | 45 | 0 | 0 | 2.1765e-9 … 2.3183e-9 | 2.2048e-9 … 2.3882e-9 | +1.3 … +3.016 | — |
| — | `end_alternate.t_d12` | — | 45 | 0 | 0 | 2.181e-9 … 2.3078e-9 | 2.2062e-9 … 2.3637e-9 | +1.153 … +2.422 | — |
| — | `end_alternate.t_d13` | — | 45 | 0 | 0 | 2.1775e-9 … 2.3199e-9 | 2.2061e-9 … 2.3903e-9 | +1.315 … +3.034 | — |
| — | `end_alternate.t_d14` | — | 45 | 0 | 0 | 2.1818e-9 … 2.3089e-9 | 2.207e-9 … 2.3649e-9 | +1.156 … +2.429 | — |
| — | `end_alternate.t_d15` | — | 45 | 0 | 0 | 2.1782e-9 … 2.3212e-9 | 2.2071e-9 … 2.3919e-9 | +1.328 … +3.048 | — |
| — | `end_alternate.t_d16` | — | 45 | 0 | 0 | 2.1824e-9 … 2.3097e-9 | 2.2077e-9 … 2.3659e-9 | +1.162 … +2.435 | — |
| — | `end_alternate.t_d17` | — | 45 | 0 | 0 | 2.1788e-9 … 2.3221e-9 | 2.208e-9 … 2.3931e-9 | +1.341 … +3.058 | — |
| — | `end_alternate.t_d18` | — | 45 | 0 | 0 | 2.1828e-9 … 2.3102e-9 | 2.2082e-9 … 2.3666e-9 | +1.165 … +2.439 | — |
| — | `end_alternate.t_d19` | — | 45 | 0 | 0 | 2.1792e-9 … 2.3227e-9 | 2.2086e-9 … 2.3939e-9 | +1.35 … +3.065 | — |
| — | `end_alternate.vddio_min_d19` | — | 45 | 0 | 0 | 1.0398 … 1.273 | 1.0403 … 1.2738 | +0.007 … +0.128 | — |
| — | `end_alternate.vss_max_d19` | — | 45 | 0 | 0 | 0.025782 … 0.068511 | 0.02502 … 0.066688 | -3.859 … -2.661 | — |
| — | `centre_all_rise.t_d0` | — | 45 | 0 | 0 | 2.175e-9 … 2.299e-9 | 2.1994e-9 … 2.3536e-9 | +1.122 … +2.374 | — |
| — | `centre_all_rise.t_d1` | — | 45 | 0 | 0 | 2.175e-9 … 2.2989e-9 | 2.1993e-9 … 2.3535e-9 | +1.121 … +2.374 | — |
| — | `centre_all_rise.t_d2` | — | 45 | 0 | 0 | 2.1749e-9 … 2.2988e-9 | 2.1992e-9 … 2.3534e-9 | +1.12 … +2.373 | — |
| — | `centre_all_rise.t_d3` | — | 45 | 0 | 0 | 2.1748e-9 … 2.2987e-9 | 2.1991e-9 … 2.3532e-9 | +1.118 … +2.371 | — |
| — | `centre_all_rise.t_d4` | — | 45 | 0 | 0 | 2.1746e-9 … 2.2984e-9 | 2.1989e-9 … 2.3529e-9 | +1.116 … +2.369 | — |
| — | `centre_all_rise.t_d5` | — | 45 | 0 | 0 | 2.1744e-9 … 2.2982e-9 | 2.1987e-9 … 2.3526e-9 | +1.114 … +2.366 | — |
| — | `centre_all_rise.t_d6` | — | 45 | 0 | 0 | 2.1742e-9 … 2.2979e-9 | 2.1984e-9 … 2.3522e-9 | +1.11 … +2.363 | — |
| — | `centre_all_rise.t_d7` | — | 45 | 0 | 0 | 2.174e-9 … 2.2975e-9 | 2.198e-9 … 2.3517e-9 | +1.107 … +2.36 | — |
| — | `centre_all_rise.t_d8` | — | 45 | 0 | 0 | 2.1737e-9 … 2.2971e-9 | 2.1977e-9 … 2.3512e-9 | +1.103 … +2.355 | — |
| — | `centre_all_rise.t_d9` | — | 45 | 0 | 0 | 2.1734e-9 … 2.2966e-9 | 2.1973e-9 … 2.3506e-9 | +1.099 … +2.35 | — |
| — | `centre_all_rise.t_d10` | — | 45 | 0 | 0 | 2.173e-9 … 2.2961e-9 | 2.1968e-9 … 2.3499e-9 | +1.095 … +2.345 | — |
| — | `centre_all_rise.t_d11` | — | 45 | 0 | 0 | 2.173e-9 … 2.2961e-9 | 2.1968e-9 … 2.3499e-9 | +1.095 … +2.345 | — |
| — | `centre_all_rise.t_d12` | — | 45 | 0 | 0 | 2.1734e-9 … 2.2966e-9 | 2.1973e-9 … 2.3506e-9 | +1.099 … +2.35 | — |
| — | `centre_all_rise.t_d13` | — | 45 | 0 | 0 | 2.1737e-9 … 2.2971e-9 | 2.1977e-9 … 2.3512e-9 | +1.103 … +2.355 | — |
| — | `centre_all_rise.t_d14` | — | 45 | 0 | 0 | 2.174e-9 … 2.2975e-9 | 2.198e-9 … 2.3517e-9 | +1.107 … +2.36 | — |
| — | `centre_all_rise.t_d15` | — | 45 | 0 | 0 | 2.1742e-9 … 2.2979e-9 | 2.1984e-9 … 2.3522e-9 | +1.11 … +2.363 | — |
| — | `centre_all_rise.t_d16` | — | 45 | 0 | 0 | 2.1744e-9 … 2.2982e-9 | 2.1987e-9 … 2.3526e-9 | +1.114 … +2.366 | — |
| — | `centre_all_rise.t_d17` | — | 45 | 0 | 0 | 2.1746e-9 … 2.2984e-9 | 2.1989e-9 … 2.3529e-9 | +1.116 … +2.369 | — |
| — | `centre_all_rise.t_d18` | — | 45 | 0 | 0 | 2.1748e-9 … 2.2987e-9 | 2.1991e-9 … 2.3532e-9 | +1.118 … +2.371 | — |
| — | `centre_all_rise.t_d19` | — | 45 | 0 | 0 | 2.1749e-9 … 2.2988e-9 | 2.1992e-9 … 2.3534e-9 | +1.12 … +2.373 | — |
| — | `centre_all_rise.vddio_min_d19` | — | 45 | 0 | 0 | 1.0601 … 1.2977 | 1.0593 … 1.2969 | -0.075 … -0.032 | — |
| — | `centre_all_rise.vss_max_d19` | — | 45 | 0 | 0 | 0.0022428 … 0.007565 | 0.0022649 … 0.007313 | -3.514 … +1.535 | — |
| — | `centre_all_fall.t_d0` | — | 45 | 0 | 0 | 2.1717e-9 … 2.3086e-9 | 2.1973e-9 … 2.3732e-9 | +1.177 … +2.839 | — |
| — | `centre_all_fall.t_d1` | — | 45 | 0 | 0 | 2.1717e-9 … 2.3085e-9 | 2.1972e-9 … 2.3731e-9 | +1.177 … +2.839 | — |
| — | `centre_all_fall.t_d2` | — | 45 | 0 | 0 | 2.1716e-9 … 2.3084e-9 | 2.1971e-9 … 2.3729e-9 | +1.177 … +2.837 | — |
| — | `centre_all_fall.t_d3` | — | 45 | 0 | 0 | 2.1714e-9 … 2.3082e-9 | 2.1969e-9 … 2.3727e-9 | +1.176 … +2.835 | — |
| — | `centre_all_fall.t_d4` | — | 45 | 0 | 0 | 2.1712e-9 … 2.3079e-9 | 2.1967e-9 … 2.3723e-9 | +1.176 … +2.833 | — |
| — | `centre_all_fall.t_d5` | — | 45 | 0 | 0 | 2.1709e-9 … 2.3075e-9 | 2.1964e-9 … 2.3719e-9 | +1.174 … +2.83 | — |
| — | `centre_all_fall.t_d6` | — | 45 | 0 | 0 | 2.1706e-9 … 2.3071e-9 | 2.1961e-9 … 2.3714e-9 | +1.172 … +2.826 | — |
| — | `centre_all_fall.t_d7` | — | 45 | 0 | 0 | 2.1703e-9 … 2.3067e-9 | 2.1956e-9 … 2.3708e-9 | +1.169 … +2.821 | — |
| — | `centre_all_fall.t_d8` | — | 45 | 0 | 0 | 2.1699e-9 … 2.3061e-9 | 2.1952e-9 … 2.3701e-9 | +1.166 … +2.816 | — |
| — | `centre_all_fall.t_d9` | — | 45 | 0 | 0 | 2.1695e-9 … 2.3055e-9 | 2.1947e-9 … 2.3693e-9 | +1.162 … +2.811 | — |
| — | `centre_all_fall.t_d10` | — | 45 | 0 | 0 | 2.169e-9 … 2.3049e-9 | 2.1941e-9 … 2.3685e-9 | +1.158 … +2.804 | — |
| — | `centre_all_fall.t_d11` | — | 45 | 0 | 0 | 2.169e-9 … 2.3049e-9 | 2.1941e-9 … 2.3685e-9 | +1.158 … +2.804 | — |
| — | `centre_all_fall.t_d12` | — | 45 | 0 | 0 | 2.1695e-9 … 2.3055e-9 | 2.1947e-9 … 2.3693e-9 | +1.162 … +2.811 | — |
| — | `centre_all_fall.t_d13` | — | 45 | 0 | 0 | 2.1699e-9 … 2.3061e-9 | 2.1952e-9 … 2.3701e-9 | +1.166 … +2.816 | — |
| — | `centre_all_fall.t_d14` | — | 45 | 0 | 0 | 2.1703e-9 … 2.3067e-9 | 2.1956e-9 … 2.3708e-9 | +1.169 … +2.821 | — |
| — | `centre_all_fall.t_d15` | — | 45 | 0 | 0 | 2.1706e-9 … 2.3071e-9 | 2.1961e-9 … 2.3714e-9 | +1.172 … +2.826 | — |
| — | `centre_all_fall.t_d16` | — | 45 | 0 | 0 | 2.1709e-9 … 2.3075e-9 | 2.1964e-9 … 2.3719e-9 | +1.174 … +2.83 | — |
| — | `centre_all_fall.t_d17` | — | 45 | 0 | 0 | 2.1712e-9 … 2.3079e-9 | 2.1967e-9 … 2.3723e-9 | +1.176 … +2.833 | — |
| — | `centre_all_fall.t_d18` | — | 45 | 0 | 0 | 2.1714e-9 … 2.3082e-9 | 2.1969e-9 … 2.3727e-9 | +1.176 … +2.835 | — |
| — | `centre_all_fall.t_d19` | — | 45 | 0 | 0 | 2.1716e-9 … 2.3084e-9 | 2.1971e-9 … 2.3729e-9 | +1.177 … +2.837 | — |
| — | `centre_all_fall.vddio_min_d19` | — | 45 | 0 | 0 | 1.0739 … 1.3136 | 1.0755 … 1.3154 | +0.01 … +0.278 | — |
| — | `centre_all_fall.vss_max_d19` | — | 45 | 0 | 0 | 0.011864 … 0.033329 | 0.011456 … 0.032389 | -4.716 … -2.55 | — |
| — | `centre_alternate.t_d0` | — | 45 | 0 | 0 | 2.175e-9 … 2.2987e-9 | 2.1991e-9 … 2.353e-9 | +1.109 … +2.359 | — |
| — | `centre_alternate.t_d1` | — | 45 | 0 | 0 | 2.1705e-9 … 2.3078e-9 | 2.1964e-9 … 2.3732e-9 | +1.194 … +2.865 | — |
| — | `centre_alternate.t_d2` | — | 45 | 0 | 0 | 2.1748e-9 … 2.2986e-9 | 2.1989e-9 … 2.3528e-9 | +1.108 … +2.358 | — |
| — | `centre_alternate.t_d3` | — | 45 | 0 | 0 | 2.1703e-9 … 2.3075e-9 | 2.1962e-9 … 2.3727e-9 | +1.191 … +2.86 | — |
| — | `centre_alternate.t_d4` | — | 45 | 0 | 0 | 2.1746e-9 … 2.2982e-9 | 2.1986e-9 … 2.3524e-9 | +1.105 … +2.356 | — |
| — | `centre_alternate.t_d5` | — | 45 | 0 | 0 | 2.17e-9 … 2.307e-9 | 2.1958e-9 … 2.3719e-9 | +1.185 … +2.85 | — |
| — | `centre_alternate.t_d6` | — | 45 | 0 | 0 | 2.1742e-9 … 2.2977e-9 | 2.1981e-9 … 2.3517e-9 | +1.101 … +2.353 | — |
| — | `centre_alternate.t_d7` | — | 45 | 0 | 0 | 2.1696e-9 … 2.3063e-9 | 2.1952e-9 … 2.3708e-9 | +1.177 … +2.837 | — |
| — | `centre_alternate.t_d8` | — | 45 | 0 | 0 | 2.1737e-9 … 2.2969e-9 | 2.1975e-9 … 2.3509e-9 | +1.096 … +2.348 | — |
| — | `centre_alternate.t_d9` | — | 45 | 0 | 0 | 2.1691e-9 … 2.3053e-9 | 2.1944e-9 … 2.3693e-9 | +1.167 … +2.82 | — |
| — | `centre_alternate.t_d10` | — | 45 | 0 | 0 | 2.173e-9 … 2.296e-9 | 2.1968e-9 … 2.3498e-9 | +1.092 … +2.342 | — |
| — | `centre_alternate.t_d11` | — | 45 | 0 | 0 | 2.1688e-9 … 2.3047e-9 | 2.1939e-9 … 2.3685e-9 | +1.16 … +2.81 | — |
| — | `centre_alternate.t_d12` | — | 45 | 0 | 0 | 2.1734e-9 … 2.2965e-9 | 2.1971e-9 … 2.3503e-9 | +1.094 … +2.344 | — |
| — | `centre_alternate.t_d13` | — | 45 | 0 | 0 | 2.1694e-9 … 2.3058e-9 | 2.1948e-9 … 2.3701e-9 | +1.172 … +2.828 | — |
| — | `centre_alternate.t_d14` | — | 45 | 0 | 0 | 2.174e-9 … 2.2973e-9 | 2.1978e-9 … 2.3513e-9 | +1.098 … +2.349 | — |
| — | `centre_alternate.t_d15` | — | 45 | 0 | 0 | 2.1699e-9 … 2.3067e-9 | 2.1955e-9 … 2.3714e-9 | +1.18 … +2.842 | — |
| — | `centre_alternate.t_d16` | — | 45 | 0 | 0 | 2.1744e-9 … 2.2979e-9 | 2.1984e-9 … 2.352e-9 | +1.102 … +2.353 | — |
| — | `centre_alternate.t_d17` | — | 45 | 0 | 0 | 2.1703e-9 … 2.3074e-9 | 2.1961e-9 … 2.3723e-9 | +1.187 … +2.853 | — |
| — | `centre_alternate.t_d18` | — | 45 | 0 | 0 | 2.1747e-9 … 2.2984e-9 | 2.1988e-9 … 2.3525e-9 | +1.105 … +2.355 | — |
| — | `centre_alternate.t_d19` | — | 45 | 0 | 0 | 2.1706e-9 … 2.3078e-9 | 2.1964e-9 … 2.373e-9 | +1.191 … +2.859 | — |
| — | `centre_alternate.vddio_min_d19` | — | 45 | 0 | 0 | 1.0695 … 1.308 | 1.0696 … 1.3082 | +0.007 … +0.04 | — |
| — | `centre_alternate.vss_max_d19` | — | 45 | 0 | 0 | 0.0069852 … 0.019568 | 0.0067647 … 0.019038 | -4.255 … -2.707 | — |
| — | `both_all_rise.t_d0` | — | 45 | 0 | 0 | 2.1726e-9 … 2.2955e-9 | 2.1964e-9 … 2.3492e-9 | +1.092 … +2.339 | — |
| — | `both_all_rise.t_d1` | — | 45 | 0 | 0 | 2.173e-9 … 2.2961e-9 | 2.1968e-9 … 2.3499e-9 | +1.095 … +2.345 | — |
| — | `both_all_rise.t_d2` | — | 45 | 0 | 0 | 2.1734e-9 … 2.2966e-9 | 2.1973e-9 … 2.3506e-9 | +1.099 … +2.35 | — |
| — | `both_all_rise.t_d3` | — | 45 | 0 | 0 | 2.1737e-9 … 2.2971e-9 | 2.1977e-9 … 2.3512e-9 | +1.102 … +2.355 | — |
| — | `both_all_rise.t_d4` | — | 45 | 0 | 0 | 2.174e-9 … 2.2975e-9 | 2.198e-9 … 2.3517e-9 | +1.106 … +2.359 | — |
| — | `both_all_rise.t_d5` | — | 45 | 0 | 0 | 2.1742e-9 … 2.2978e-9 | 2.1984e-9 … 2.3521e-9 | +1.109 … +2.362 | — |
| — | `both_all_rise.t_d6` | — | 45 | 0 | 0 | 2.1745e-9 … 2.2982e-9 | 2.1986e-9 … 2.3525e-9 | +1.112 … +2.365 | — |
| — | `both_all_rise.t_d7` | — | 45 | 0 | 0 | 2.1746e-9 … 2.2984e-9 | 2.1989e-9 … 2.3528e-9 | +1.115 … +2.367 | — |
| — | `both_all_rise.t_d8` | — | 45 | 0 | 0 | 2.1748e-9 … 2.2986e-9 | 2.1991e-9 … 2.3531e-9 | +1.117 … +2.369 | — |
| — | `both_all_rise.t_d9` | — | 45 | 0 | 0 | 2.1749e-9 … 2.2988e-9 | 2.1992e-9 … 2.3533e-9 | +1.118 … +2.371 | — |
| — | `both_all_rise.t_d10` | — | 45 | 0 | 0 | 2.175e-9 … 2.2989e-9 | 2.1993e-9 … 2.3534e-9 | +1.119 … +2.372 | — |
| — | `both_all_rise.t_d11` | — | 45 | 0 | 0 | 2.175e-9 … 2.2989e-9 | 2.1993e-9 … 2.3534e-9 | +1.119 … +2.372 | — |
| — | `both_all_rise.t_d12` | — | 45 | 0 | 0 | 2.1749e-9 … 2.2988e-9 | 2.1992e-9 … 2.3533e-9 | +1.118 … +2.371 | — |
| — | `both_all_rise.t_d13` | — | 45 | 0 | 0 | 2.1748e-9 … 2.2986e-9 | 2.1991e-9 … 2.3531e-9 | +1.117 … +2.369 | — |
| — | `both_all_rise.t_d14` | — | 45 | 0 | 0 | 2.1746e-9 … 2.2984e-9 | 2.1989e-9 … 2.3528e-9 | +1.115 … +2.367 | — |
| — | `both_all_rise.t_d15` | — | 45 | 0 | 0 | 2.1745e-9 … 2.2982e-9 | 2.1986e-9 … 2.3525e-9 | +1.112 … +2.365 | — |
| — | `both_all_rise.t_d16` | — | 45 | 0 | 0 | 2.1742e-9 … 2.2978e-9 | 2.1984e-9 … 2.3521e-9 | +1.109 … +2.362 | — |
| — | `both_all_rise.t_d17` | — | 45 | 0 | 0 | 2.174e-9 … 2.2975e-9 | 2.198e-9 … 2.3517e-9 | +1.106 … +2.359 | — |
| — | `both_all_rise.t_d18` | — | 45 | 0 | 0 | 2.1737e-9 … 2.2971e-9 | 2.1977e-9 … 2.3512e-9 | +1.102 … +2.355 | — |
| — | `both_all_rise.t_d19` | — | 45 | 0 | 0 | 2.1734e-9 … 2.2966e-9 | 2.1973e-9 … 2.3506e-9 | +1.099 … +2.35 | — |
| — | `both_all_rise.vddio_min_d19` | — | 45 | 0 | 0 | 1.0724 … 1.3115 | 1.0721 … 1.3112 | -0.027 … -0.011 | — |
| — | `both_all_rise.vss_max_d19` | — | 45 | 0 | 0 | 0.00093437 … 0.0032348 | 0.00093326 … 0.0030658 | -5.224 … +0.871 | — |
| — | `both_all_fall.t_d0` | — | 45 | 0 | 0 | 2.1685e-9 … 2.3042e-9 | 2.1935e-9 … 2.3676e-9 | +1.153 … +2.798 | — |
| — | `both_all_fall.t_d1` | — | 45 | 0 | 0 | 2.169e-9 … 2.3049e-9 | 2.1941e-9 … 2.3685e-9 | +1.158 … +2.805 | — |
| — | `both_all_fall.t_d2` | — | 45 | 0 | 0 | 2.1694e-9 … 2.3055e-9 | 2.1947e-9 … 2.3693e-9 | +1.163 … +2.812 | — |
| — | `both_all_fall.t_d3` | — | 45 | 0 | 0 | 2.1699e-9 … 2.3061e-9 | 2.1952e-9 … 2.3701e-9 | +1.166 … +2.818 | — |
| — | `both_all_fall.t_d4` | — | 45 | 0 | 0 | 2.1702e-9 … 2.3066e-9 | 2.1956e-9 … 2.3708e-9 | +1.17 … +2.823 | — |
| — | `both_all_fall.t_d5` | — | 45 | 0 | 0 | 2.1706e-9 … 2.3071e-9 | 2.196e-9 … 2.3714e-9 | +1.173 … +2.828 | — |
| — | `both_all_fall.t_d6` | — | 45 | 0 | 0 | 2.1708e-9 … 2.3075e-9 | 2.1964e-9 … 2.3719e-9 | +1.175 … +2.832 | — |
| — | `both_all_fall.t_d7` | — | 45 | 0 | 0 | 2.1711e-9 … 2.3078e-9 | 2.1966e-9 … 2.3723e-9 | +1.177 … +2.836 | — |
| — | `both_all_fall.t_d8` | — | 45 | 0 | 0 | 2.1713e-9 … 2.3081e-9 | 2.1969e-9 … 2.3727e-9 | +1.178 … +2.838 | — |
| — | `both_all_fall.t_d9` | — | 45 | 0 | 0 | 2.1714e-9 … 2.3083e-9 | 2.197e-9 … 2.373e-9 | +1.179 … +2.841 | — |
| — | `both_all_fall.t_d10` | — | 45 | 0 | 0 | 2.1715e-9 … 2.3084e-9 | 2.1971e-9 … 2.3731e-9 | +1.18 … +2.843 | — |
| — | `both_all_fall.t_d11` | — | 45 | 0 | 0 | 2.1715e-9 … 2.3084e-9 | 2.1971e-9 … 2.3731e-9 | +1.18 … +2.843 | — |
| — | `both_all_fall.t_d12` | — | 45 | 0 | 0 | 2.1714e-9 … 2.3083e-9 | 2.197e-9 … 2.373e-9 | +1.179 … +2.841 | — |
| — | `both_all_fall.t_d13` | — | 45 | 0 | 0 | 2.1713e-9 … 2.3081e-9 | 2.1969e-9 … 2.3727e-9 | +1.178 … +2.838 | — |
| — | `both_all_fall.t_d14` | — | 45 | 0 | 0 | 2.1711e-9 … 2.3078e-9 | 2.1966e-9 … 2.3723e-9 | +1.177 … +2.836 | — |
| — | `both_all_fall.t_d15` | — | 45 | 0 | 0 | 2.1708e-9 … 2.3075e-9 | 2.1964e-9 … 2.3719e-9 | +1.175 … +2.832 | — |
| — | `both_all_fall.t_d16` | — | 45 | 0 | 0 | 2.1706e-9 … 2.3071e-9 | 2.196e-9 … 2.3714e-9 | +1.173 … +2.828 | — |
| — | `both_all_fall.t_d17` | — | 45 | 0 | 0 | 2.1702e-9 … 2.3066e-9 | 2.1956e-9 … 2.3708e-9 | +1.17 … +2.823 | — |
| — | `both_all_fall.t_d18` | — | 45 | 0 | 0 | 2.1699e-9 … 2.3061e-9 | 2.1952e-9 … 2.3701e-9 | +1.166 … +2.818 | — |
| — | `both_all_fall.t_d19` | — | 45 | 0 | 0 | 2.1694e-9 … 2.3055e-9 | 2.1947e-9 … 2.3693e-9 | +1.163 … +2.812 | — |
| — | `both_all_fall.vddio_min_d19` | — | 45 | 0 | 0 | 1.0776 … 1.3174 | 1.0782 … 1.318 | +0.011 … +0.102 | — |
| — | `both_all_fall.vss_max_d19` | — | 45 | 0 | 0 | 0.0045114 … 0.012719 | 0.0043549 … 0.012356 | -4.764 … -2.632 | — |
| — | `both_alternate.t_d0` | — | 45 | 0 | 0 | 2.1727e-9 … 2.2955e-9 | 2.1963e-9 … 2.3492e-9 | +1.09 … +2.338 | — |
| — | `both_alternate.t_d1` | — | 45 | 0 | 0 | 2.1688e-9 … 2.3047e-9 | 2.1939e-9 … 2.3685e-9 | +1.161 … +2.81 | — |
| — | `both_alternate.t_d2` | — | 45 | 0 | 0 | 2.1734e-9 … 2.2965e-9 | 2.1971e-9 … 2.3504e-9 | +1.094 … +2.345 | — |
| — | `both_alternate.t_d3` | — | 45 | 0 | 0 | 2.1694e-9 … 2.3058e-9 | 2.1948e-9 … 2.3701e-9 | +1.172 … +2.829 | — |
| — | `both_alternate.t_d4` | — | 45 | 0 | 0 | 2.174e-9 … 2.2973e-9 | 2.1978e-9 … 2.3513e-9 | +1.099 … +2.35 | — |
| — | `both_alternate.t_d5` | — | 45 | 0 | 0 | 2.1699e-9 … 2.3067e-9 | 2.1955e-9 … 2.3714e-9 | +1.181 … +2.844 | — |
| — | `both_alternate.t_d6` | — | 45 | 0 | 0 | 2.1744e-9 … 2.298e-9 | 2.1984e-9 … 2.3521e-9 | +1.103 … +2.354 | — |
| — | `both_alternate.t_d7` | — | 45 | 0 | 0 | 2.1703e-9 … 2.3073e-9 | 2.1961e-9 … 2.3724e-9 | +1.187 … +2.855 | — |
| — | `both_alternate.t_d8` | — | 45 | 0 | 0 | 2.1747e-9 … 2.2984e-9 | 2.1988e-9 … 2.3526e-9 | +1.106 … +2.356 | — |
| — | `both_alternate.t_d9` | — | 45 | 0 | 0 | 2.1705e-9 … 2.3078e-9 | 2.1964e-9 … 2.373e-9 | +1.192 … +2.862 | — |
| — | `both_alternate.t_d10` | — | 45 | 0 | 0 | 2.1749e-9 … 2.2987e-9 | 2.199e-9 … 2.3529e-9 | +1.108 … +2.358 | — |
| — | `both_alternate.t_d11` | — | 45 | 0 | 0 | 2.1706e-9 … 2.3079e-9 | 2.1965e-9 … 2.3732e-9 | +1.193 … +2.864 | — |
| — | `both_alternate.t_d12` | — | 45 | 0 | 0 | 2.1749e-9 … 2.2986e-9 | 2.1989e-9 … 2.3527e-9 | +1.107 … +2.357 | — |
| — | `both_alternate.t_d13` | — | 45 | 0 | 0 | 2.1704e-9 … 2.3076e-9 | 2.1963e-9 … 2.3727e-9 | +1.19 … +2.858 | — |
| — | `both_alternate.t_d14` | — | 45 | 0 | 0 | 2.1746e-9 … 2.2982e-9 | 2.1986e-9 … 2.3523e-9 | +1.104 … +2.355 | — |
| — | `both_alternate.t_d15` | — | 45 | 0 | 0 | 2.1701e-9 … 2.307e-9 | 2.1958e-9 … 2.3719e-9 | +1.184 … +2.849 | — |
| — | `both_alternate.t_d16` | — | 45 | 0 | 0 | 2.1742e-9 … 2.2977e-9 | 2.1981e-9 … 2.3517e-9 | +1.101 … +2.352 | — |
| — | `both_alternate.t_d17` | — | 45 | 0 | 0 | 2.1697e-9 … 2.3063e-9 | 2.1952e-9 … 2.3708e-9 | +1.177 … +2.837 | — |
| — | `both_alternate.t_d18` | — | 45 | 0 | 0 | 2.1737e-9 … 2.2969e-9 | 2.1975e-9 … 2.3509e-9 | +1.096 … +2.347 | — |
| — | `both_alternate.t_d19` | — | 45 | 0 | 0 | 2.1691e-9 … 2.3053e-9 | 2.1944e-9 … 2.3693e-9 | +1.167 … +2.82 | — |
| — | `both_alternate.vddio_min_d19` | — | 45 | 0 | 0 | 1.0756 … 1.315 | 1.0756 … 1.3151 | +0.001 … +0.013 | — |
| — | `both_alternate.vss_max_d19` | — | 45 | 0 | 0 | 0.0026308 … 0.0073871 | 0.0025481 … 0.0071885 | -4.215 … -2.689 | — |

### column-skew leg: T-15 arrival spread, latest minus earliest data lane, per feed and switching pattern

| Corner | end_all_rise (ps) | end_all_fall (ps) | end_alternate (ps) | centre_all_rise (ps) | centre_all_fall (ps) | centre_alternate (ps) | both_all_rise (ps) | both_all_fall (ps) | both_alternate (ps) |
|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/1.080V/-40C` | 15.302 → 19.273 | 19.379 → 22.383 | 19.354 → 31.32 | 3.105 → 3.929 | 4.066 → 4.582 | 5.454 → 13.767 | 3.634 → 4.54 | 4.703 → 5.369 | 6.095 → 14.475 |
| `mos_tt/1.080V/27C` | 14.347 → 17.944 | 18.188 → 20.729 | 18.913 → 30.251 | 2.924 → 3.656 | 3.782 → 4.253 | 6.097 → 14.294 | 3.415 → 4.22 | 4.362 → 4.969 | 6.701 → 14.956 |
| `mos_tt/1.080V/125C` | 12.734 → 15.848 | 16.745 → 19.06 | 16.068 → 25.243 | 2.589 → 3.217 | 3.437 → 3.889 | 4.759 → 11.159 | 3.026 → 3.716 | 3.941 → 4.512 | 5.3 → 11.766 |
| `mos_tt/1.200V/-40C` | 15.211 → 18.789 | 21.116 → 22.169 | 20.168 → 30.222 | 2.964 → 3.782 | 4.58 → 4.793 | 4.912 → 13.311 | 3.451 → 4.354 | 5.242 → 5.603 | 5.537 → 13.993 |
| `mos_tt/1.200V/27C` | 14.352 → 17.477 | 18.676 → 19.955 | 19.251 → 28.457 | 2.901 → 3.575 | 4.077 → 4.242 | 6.082 → 13.479 | 3.366 → 4.106 | 4.683 → 4.95 | 6.676 → 14.119 |
| `mos_tt/1.200V/125C` | 12.501 → 15.301 | 15.8 → 17.56 | 16.516 → 23.901 | 2.563 → 3.144 | 3.382 → 3.66 | 5.873 → 11.175 | 2.992 → 3.626 | 3.885 → 4.244 | 6.399 → 11.765 |
| `mos_tt/1.320V/-40C` | 12.593 → 16.841 | 18.958 → 22.781 | 15.988 → 27.503 | 2.332 → 3.14 | 3.395 → 4.411 | 2.99 → 9.963 | 2.711 → 3.577 | 3.828 → 5.053 | 3.449 → 10.518 |
| `mos_tt/1.320V/27C` | 12.9 → 16.735 | 17.985 → 20.385 | 17.631 → 27.067 | 2.461 → 3.226 | 3.484 → 4.209 | 5.275 → 11.844 | 2.808 → 3.681 | 3.929 → 4.871 | 5.728 → 12.421 |
| `mos_tt/1.320V/125C` | 12.41 → 15.112 | 15.969 → 17.094 | 17.476 → 23.774 | 2.413 → 3.059 | 3.427 → 3.632 | 6.773 → 11.538 | 2.799 → 3.516 | 3.906 → 4.2 | 7.252 → 12.11 |
| `mos_ss/1.080V/-40C` | 17.179 → 21.97 | 21.707 → 26.138 | 28.09 → 45.843 | 3.464 → 4.424 | 4.259 → 5.187 | 11.794 → 24.39 | 4.032 → 5.094 | 4.94 → 6.103 | 12.471 → 25.147 |
| `mos_ss/1.080V/27C` | 16.162 → 20.478 | 19.949 → 23.668 | 28.09 → 44.821 | 3.256 → 4.149 | 3.959 → 4.727 | 13.348 → 25.644 | 3.785 → 4.764 | 4.585 → 5.571 | 13.987 → 26.342 |
| `mos_ss/1.080V/125C` | 14.335 → 17.894 | 18.265 → 20.819 | 24.778 → 37.606 | 2.896 → 3.638 | 3.694 → 4.215 | 11.781 → 21.386 | 3.369 → 4.191 | 4.257 → 4.931 | 12.368 → 22.033 |
| `mos_ss/1.200V/-40C` | 15.87 → 19.533 | 18.092 → 20.831 | 26.122 → 38.729 | 3.278 → 4.041 | 3.836 → 4.26 | 12.818 → 21.974 | 3.808 → 4.641 | 4.464 → 5.016 | 13.446 → 22.657 |
| `mos_ss/1.200V/27C` | 14.678 → 18.083 | 16.899 → 19.457 | 25.807 → 38.28 | 3.026 → 3.737 | 3.497 → 3.96 | 13.587 → 22.863 | 3.51 → 4.286 | 4.056 → 4.651 | 14.168 → 23.496 |
| `mos_ss/1.200V/125C` | 12.943 → 16.035 | 15.902 → 18.223 | 23.254 → 33.973 | 2.654 → 3.279 | 3.225 → 3.684 | 12.192 → 20.077 | 3.079 → 3.765 | 3.713 → 4.298 | 12.72 → 20.656 |
| `mos_ss/1.320V/-40C` | 15.361 → 19.279 | 19.834 → 20.689 | 26.521 → 37.147 | 2.897 → 3.794 | 4.318 → 4.446 | 11.811 → 21.053 | 3.324 → 4.331 | 4.991 → 5.234 | 12.361 → 21.685 |
| `mos_ss/1.320V/27C` | 14.782 → 17.929 | 17.078 → 18.42 | 26.012 → 35.916 | 2.966 → 3.65 | 3.776 → 3.87 | 13.74 → 21.732 | 3.401 → 4.166 | 4.365 → 4.541 | 14.286 → 22.336 |
| `mos_ss/1.320V/125C` | 12.767 → 15.602 | 14.629 → 16.623 | 23.024 → 31.67 | 2.631 → 3.214 | 3.046 → 3.415 | 12.879 → 19.265 | 3.049 → 3.683 | 3.51 → 3.978 | 13.397 → 19.829 |
| `mos_ff/1.080V/-40C` | 14.656 → 18.146 | 21.892 → 23.052 | 19.698 → 20.763 | 2.927 → 3.68 | 4.857 → 5.032 | 9.695 → 4.437 | 3.443 → 4.274 | 5.521 → 5.846 | 9.66 → 4.501 |
| `mos_ff/1.080V/27C` | 13.738 → 16.909 | 19.735 → 21.002 | 17.543 → 18.866 | 2.781 → 3.451 | 4.352 → 4.532 | 8.26 → 3.902 | 3.268 → 4.003 | 4.963 → 5.249 | 8.226 → 4.254 |
| `mos_ff/1.080V/125C` | 12.127 → 14.891 | 16.767 → 18.284 | 15.088 → 14.81 | 2.463 → 3.045 | 3.685 → 3.89 | 6.937 → 4.248 | 2.895 → 3.535 | 4.199 → 4.484 | 6.909 → 4.182 |
| `mos_ff/1.200V/-40C` | 12.839 → 16.831 | 19.428 → 23.651 | 17.835 → 19.935 | 2.397 → 3.194 | 3.577 → 4.411 | 8.788 → 5.839 | 2.831 → 3.68 | 3.982 → 5.055 | 8.759 → 5.764 |
| `mos_ff/1.200V/27C` | 12.734 → 16.263 | 18.502 → 21.616 | 16.02 → 17.915 | 2.37 → 3.171 | 3.53 → 4.319 | 7.104 → 4.497 | 2.774 → 3.676 | 3.95 → 4.912 | 7.076 → 4.424 |
| `mos_ff/1.200V/125C` | 11.964 → 14.64 | 17.176 → 18.475 | 14.092 → 15.02 | 2.333 → 2.942 | 3.665 → 3.98 | 5.838 → 3.648 | 2.734 → 3.413 | 4.102 → 4.566 | 5.815 → 3.586 |
| `mos_ff/1.320V/-40C` | 10.459 → 13.527 | 14.716 → 17.849 | 13.558 → 13.963 | 1.972 → 2.576 | 2.744 → 3.193 | 6.183 → 5.141 | 2.338 → 2.955 | 3.038 → 3.647 | 6.163 → 5.083 |
| `mos_ff/1.320V/27C` | 10.709 → 13.84 | 15.194 → 18.094 | 12.416 → 14.088 | 2.045 → 2.587 | 2.835 → 3.306 | 4.939 → 3.852 | 2.375 → 2.993 | 3.194 → 3.759 | 4.917 → 3.793 |
| `mos_ff/1.320V/125C` | 10.882 → 13.751 | 15.938 → 18.254 | 11.649 → 14.565 | 2.138 → 2.676 | 3.22 → 3.715 | 4.127 → 3.147 | 2.482 → 3.107 | 3.583 → 4.228 | 4.108 → 3.094 |
| `mos_sf/1.080V/-40C` | 14.201 → 17.942 | 19.593 → 23.094 | 16.004 → 25.668 | 2.829 → 3.611 | 4.02 → 4.643 | 5.015 → 7.679 | 3.341 → 4.214 | 4.636 → 5.42 | 4.981 → 8.384 |
| `mos_sf/1.080V/27C` | 13.346 → 16.729 | 18.492 → 21.278 | 15.71 → 25.469 | 2.683 → 3.377 | 3.786 → 4.306 | 3.103 → 9.126 | 3.157 → 3.924 | 4.362 → 5.02 | 3.363 → 9.774 |
| `mos_sf/1.080V/125C` | 11.919 → 14.849 | 17.335 → 19.712 | 14.195 → 22.07 | 2.403 → 3.007 | 3.516 → 3.978 | 2.771 → 7.436 | 2.825 → 3.494 | 4.024 → 4.611 | 3.022 → 8.028 |
| `mos_sf/1.200V/-40C` | 13.584 → 17.046 | 20.937 → 21.945 | 17.685 → 26.643 | 2.648 → 3.379 | 4.837 → 4.797 | 3.906 → 9.947 | 3.104 → 3.917 | 5.567 → 5.617 | 4.008 → 10.593 |
| `mos_sf/1.200V/27C` | 12.91 → 16.04 | 18.38 → 19.812 | 17.296 → 25.569 | 2.574 → 3.217 | 4.152 → 4.233 | 4.466 → 10.66 | 3.019 → 3.729 | 4.79 → 4.936 | 5.033 → 11.274 |
| `mos_sf/1.200V/125C` | 11.558 → 14.294 | 15.731 → 17.644 | 15.177 → 21.88 | 2.336 → 2.901 | 3.321 → 3.665 | 4.578 → 8.986 | 2.738 → 3.358 | 3.825 → 4.251 | 5.073 → 9.548 |
| `mos_sf/1.320V/-40C` | 11.228 → 15.06 | 20.987 → 24.064 | 16.474 → 25.198 | 2.107 → 2.871 | 3.968 → 4.895 | 5.346 → 6.616 | 2.495 → 3.296 | 4.405 → 5.632 | 5.319 → 7.164 |
| `mos_sf/1.320V/27C` | 11.473 → 14.944 | 19.218 → 20.842 | 16.123 → 24.982 | 2.182 → 2.905 | 3.865 → 4.559 | 2.909 → 9.472 | 2.543 → 3.332 | 4.388 → 5.267 | 3.215 → 10.019 |
| `mos_sf/1.320V/125C` | 11.19 → 13.839 | 15.942 → 17.018 | 16.229 → 22.22 | 2.21 → 2.784 | 3.528 → 3.638 | 5.513 → 9.916 | 2.569 → 3.209 | 4.033 → 4.212 | 5.962 → 10.452 |
| `mos_fs/1.080V/-40C` | 16.249 → 20.488 | 19.102 → 21.811 | 22.592 → 35.944 | 3.353 → 4.213 | 4.024 → 4.497 | 8.738 → 18.704 | 3.896 → 4.838 | 4.671 → 5.286 | 9.39 → 19.422 |
| `mos_fs/1.080V/27C` | 15.185 → 19.063 | 17.821 → 20.23 | 21.279 → 34.029 | 3.126 → 3.907 | 3.723 → 4.162 | 8.648 → 18.36 | 3.63 → 4.484 | 4.305 → 4.877 | 9.26 → 19.032 |
| `mos_fs/1.080V/125C` | 13.511 → 16.891 | 16.235 → 18.512 | 17.483 → 27.639 | 2.754 → 3.443 | 3.353 → 3.793 | 6.478 → 13.967 | 3.206 → 3.958 | 3.849 → 4.405 | 7.037 → 14.589 |
| `mos_fs/1.200V/-40C` | 16.932 → 20.364 | 20.266 → 21.831 | 21.621 → 32.283 | 3.391 → 4.232 | 4.161 → 4.604 | 6.903 → 15.556 | 3.924 → 4.848 | 4.75 → 5.383 | 7.56 → 16.276 |
| `mos_fs/1.200V/27C` | 15.584 → 18.586 | 18.164 → 19.682 | 20.146 → 29.967 | 3.242 → 3.898 | 3.822 → 4.134 | 7.307 → 15.181 | 3.746 → 4.466 | 4.377 → 4.822 | 7.936 → 15.856 |
| `mos_fs/1.200V/125C` | 13.27 → 16.088 | 15.624 → 17.315 | 17.074 → 24.883 | 2.758 → 3.352 | 3.331 → 3.609 | 6.536 → 12.38 | 3.21 → 3.856 | 3.821 → 4.182 | 7.089 → 12.994 |
| `mos_fs/1.320V/-40C` | 14.174 → 18.999 | 17.084 → 21.207 | 17.69 → 28.921 | 2.622 → 3.495 | 3.105 → 3.972 | 5.845 → 12.601 | 2.984 → 3.961 | 3.502 → 4.606 | 6.313 → 13.184 |
| `mos_fs/1.320V/27C` | 14.639 → 18.659 | 16.705 → 19.49 | 18.824 → 28.092 | 2.768 → 3.661 | 3.227 → 3.923 | 7.323 → 13.579 | 3.154 → 4.153 | 3.635 → 4.522 | 7.817 → 14.19 |
| `mos_fs/1.320V/125C` | 13.648 → 16.226 | 15.644 → 16.898 | 18.001 → 24.253 | 2.724 → 3.345 | 3.302 → 3.551 | 7.551 → 12.221 | 3.141 → 3.844 | 3.742 → 4.098 | 8.066 → 12.834 |

### column-skew leg: arrivals, end_all_rise, relative to that side's earliest lane

| Corner | D0 (ps) | D1 (ps) | D2 (ps) | D3 (ps) | D4 (ps) | D5 (ps) | D6 (ps) | D7 (ps) | D8 (ps) | D9 (ps) | D10 (ps) | D11 (ps) | D12 (ps) | D13 (ps) | D14 (ps) | D15 (ps) | D16 (ps) | D17 (ps) | D18 (ps) | D19 (ps) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/1.080V/-40C` | 0 → 0 | 1.172 → 1.463 | 2.311 → 2.89 | 3.413 → 4.278 | 4.479 → 5.617 | 5.506 → 6.906 | 6.494 → 8.15 | 7.439 → 9.341 | 8.337 → 10.474 | 9.189 → 11.546 | 9.991 → 12.557 | 12.118 → 15.233 | 12.721 → 15.995 | 13.268 → 16.686 | 13.756 → 17.304 | 14.186 → 17.852 | 14.557 → 18.324 | 14.867 → 18.718 | 15.115 → 19.035 | 15.302 → 19.273 |
| `mos_tt/1.080V/27C` | 0 → 0 | 1.108 → 1.376 | 2.185 → 2.709 | 3.228 → 3.998 | 4.233 → 5.246 | 5.199 → 6.455 | 6.124 → 7.611 | 7.007 → 8.715 | 7.851 → 9.763 | 8.651 → 10.765 | 9.403 → 11.708 | 11.375 → 14.19 | 11.933 → 14.897 | 12.439 → 15.544 | 12.898 → 16.121 | 13.301 → 16.629 | 13.649 → 17.065 | 13.939 → 17.431 | 14.172 → 17.723 | 14.347 → 17.944 |
| `mos_tt/1.080V/125C` | 0 → 0 | 0.993 → 1.221 | 1.955 → 2.404 | 2.884 → 3.551 | 3.778 → 4.663 | 4.637 → 5.731 | 5.458 → 6.752 | 6.245 → 7.724 | 6.995 → 8.655 | 7.703 → 9.539 | 8.368 → 10.37 | 10.108 → 12.552 | 10.599 → 13.173 | 11.051 → 13.741 | 11.456 → 14.248 | 11.812 → 14.694 | 12.118 → 15.078 | 12.374 → 15.398 | 12.579 → 15.655 | 12.734 → 15.848 |
| `mos_tt/1.200V/-40C` | 0 → 0 | 1.092 → 1.387 | 2.158 → 2.738 | 3.218 → 4.061 | 4.265 → 5.36 | 5.277 → 6.615 | 6.252 → 7.823 | 7.188 → 8.983 | 8.093 → 10.096 | 8.963 → 11.153 | 9.784 → 12.15 | 11.949 → 14.791 | 12.566 → 15.546 | 13.126 → 16.231 | 13.626 → 16.844 | 14.067 → 17.385 | 14.446 → 17.851 | 14.764 → 18.241 | 15.019 → 18.555 | 15.211 → 18.789 |
| `mos_tt/1.200V/27C` | 0 → 0 | 1.084 → 1.316 | 2.14 → 2.607 | 3.165 → 3.86 | 4.158 → 5.072 | 5.123 → 6.245 | 6.057 → 7.377 | 6.951 → 8.459 | 7.802 → 9.489 | 8.609 → 10.466 | 9.37 → 11.385 | 11.367 → 13.814 | 11.933 → 14.509 | 12.445 → 15.139 | 12.903 → 15.703 | 13.307 → 16.196 | 13.654 → 16.621 | 13.944 → 16.977 | 14.177 → 17.262 | 14.352 → 17.477 |
| `mos_tt/1.200V/125C` | 0 → 0 | 0.971 → 1.182 | 1.913 → 2.328 | 2.827 → 3.438 | 3.707 → 4.514 | 4.552 → 5.547 | 5.361 → 6.536 | 6.133 → 7.479 | 6.867 → 8.377 | 7.565 → 9.227 | 8.221 → 10.026 | 9.937 → 12.131 | 10.422 → 12.731 | 10.861 → 13.275 | 11.254 → 13.762 | 11.599 → 14.191 | 11.897 → 14.559 | 12.148 → 14.867 | 12.349 → 15.115 | 12.501 → 15.301 |
| `mos_tt/1.320V/-40C` | 0 → 0 | 0.864 → 1.086 | 1.708 → 2.218 | 2.528 → 3.337 | 3.323 → 4.421 | 4.093 → 5.468 | 4.851 → 6.493 | 5.64 → 7.542 | 6.392 → 8.544 | 7.107 → 9.497 | 7.781 → 10.397 | 9.562 → 12.899 | 10.12 → 13.636 | 10.642 → 14.306 | 11.109 → 14.907 | 11.521 → 15.436 | 11.876 → 15.893 | 12.174 → 16.276 | 12.413 → 16.598 | 12.593 → 16.841 |
| `mos_tt/1.320V/27C` | 0 → 0 | 0.854 → 1.146 | 1.731 → 2.322 | 2.612 → 3.464 | 3.462 → 4.57 | 4.282 → 5.638 | 5.07 → 6.71 | 5.824 → 7.75 | 6.582 → 8.741 | 7.34 → 9.682 | 8.055 → 10.571 | 9.937 → 13.005 | 10.473 → 13.706 | 10.958 → 14.342 | 11.41 → 14.912 | 11.824 → 15.414 | 12.181 → 15.846 | 12.479 → 16.215 | 12.719 → 16.512 | 12.9 → 16.735 |
| `mos_tt/1.320V/125C` | 0 → 0 | 0.908 → 1.141 | 1.813 → 2.252 | 2.689 → 3.329 | 3.534 → 4.369 | 4.347 → 5.374 | 5.128 → 6.355 | 5.9 → 7.291 | 6.646 → 8.18 | 7.352 → 9.022 | 8.017 → 9.814 | 9.758 → 11.929 | 10.251 → 12.533 | 10.706 → 13.08 | 11.116 → 13.568 | 11.477 → 13.998 | 11.787 → 14.368 | 12.046 → 14.677 | 12.253 → 14.925 | 12.41 → 15.112 |
| `mos_ss/1.080V/-40C` | 0 → 0 | 1.309 → 1.661 | 2.586 → 3.271 | 3.828 → 4.838 | 5.025 → 6.36 | 6.176 → 7.823 | 7.284 → 9.225 | 8.35 → 10.581 | 9.363 → 11.869 | 10.321 → 13.087 | 11.223 → 14.234 | 13.606 → 17.305 | 14.284 → 18.181 | 14.896 → 18.975 | 15.444 → 19.693 | 15.925 → 20.327 | 16.34 → 20.872 | 16.686 → 21.329 | 16.966 → 21.695 | 17.179 → 21.97 |
| `mos_ss/1.080V/27C` | 0 → 0 | 1.24 → 1.567 | 2.441 → 3.087 | 3.615 → 4.556 | 4.749 → 5.981 | 5.837 → 7.357 | 6.879 → 8.672 | 7.876 → 9.927 | 8.832 → 11.13 | 9.735 → 12.27 | 10.585 → 13.341 | 12.813 → 16.176 | 13.45 → 16.992 | 14.026 → 17.731 | 14.541 → 18.391 | 14.993 → 18.971 | 15.381 → 19.47 | 15.706 → 19.887 | 15.967 → 20.223 | 16.162 → 20.478 |
| `mos_ss/1.080V/125C` | 0 → 0 | 1.107 → 1.387 | 2.196 → 2.729 | 3.245 → 4.035 | 4.254 → 5.293 | 5.221 → 6.499 | 6.147 → 7.651 | 7.041 → 8.757 | 7.887 → 9.808 | 8.686 → 10.8 | 9.437 → 11.731 | 11.403 → 14.193 | 11.961 → 14.897 | 12.466 → 15.534 | 12.917 → 16.102 | 13.313 → 16.601 | 13.653 → 17.031 | 13.937 → 17.39 | 14.164 → 17.678 | 14.335 → 17.894 |
| `mos_ss/1.200V/-40C` | 0 → 0 | 1.227 → 1.494 | 2.418 → 2.947 | 3.568 → 4.358 | 4.682 → 5.723 | 5.756 → 7.038 | 6.789 → 8.298 | 7.766 → 9.503 | 8.696 → 10.651 | 9.578 → 11.737 | 10.409 → 12.758 | 12.597 → 15.455 | 13.216 → 16.227 | 13.778 → 16.927 | 14.28 → 17.554 | 14.722 → 18.104 | 15.103 → 18.578 | 15.422 → 18.975 | 15.678 → 19.293 | 15.87 → 19.533 |
| `mos_ss/1.200V/27C` | 0 → 0 | 1.139 → 1.395 | 2.246 → 2.747 | 3.315 → 4.057 | 4.344 → 5.321 | 5.335 → 6.538 | 6.286 → 7.704 | 7.194 → 8.816 | 8.057 → 9.872 | 8.873 → 10.871 | 9.641 → 11.814 | 11.66 → 14.306 | 12.235 → 15.018 | 12.754 → 15.663 | 13.217 → 16.24 | 13.624 → 16.753 | 13.974 → 17.195 | 14.267 → 17.564 | 14.501 → 17.86 | 14.678 → 18.083 |
| `mos_ss/1.200V/125C` | 0 → 0 | 1.012 → 1.236 | 1.993 → 2.437 | 2.94 → 3.6 | 3.853 → 4.72 | 4.73 → 5.795 | 5.569 → 6.823 | 6.369 → 7.813 | 7.127 → 8.754 | 7.844 → 9.642 | 8.517 → 10.477 | 10.288 → 12.686 | 10.793 → 13.322 | 11.249 → 13.898 | 11.657 → 14.413 | 12.016 → 14.865 | 12.324 → 15.253 | 12.581 → 15.578 | 12.788 → 15.839 | 12.943 → 16.035 |
| `mos_ss/1.320V/-40C` | 0 → 0 | 1.018 → 1.371 | 2.096 → 2.71 | 3.144 → 4.04 | 4.16 → 5.356 | 5.142 → 6.628 | 6.099 → 7.853 | 7.06 → 9.043 | 7.979 → 10.191 | 8.852 → 11.282 | 9.678 → 12.311 | 11.905 → 15.066 | 12.556 → 15.861 | 13.148 → 16.583 | 13.678 → 17.23 | 14.145 → 17.8 | 14.548 → 18.291 | 14.885 → 18.702 | 15.157 → 19.031 | 15.361 → 19.279 |
| `mos_ss/1.320V/27C` | 0 → 0 | 1.087 → 1.342 | 2.145 → 2.652 | 3.172 → 3.923 | 4.188 → 5.152 | 5.184 → 6.358 | 6.141 → 7.516 | 7.057 → 8.624 | 7.931 → 9.678 | 8.764 → 10.681 | 9.556 → 11.628 | 11.645 → 14.138 | 12.241 → 14.858 | 12.782 → 15.51 | 13.265 → 16.091 | 13.69 → 16.602 | 14.052 → 17.042 | 14.356 → 17.411 | 14.599 → 17.706 | 14.782 → 17.929 |
| `mos_ss/1.320V/125C` | 0 → 0 | 0.991 → 1.201 | 1.954 → 2.366 | 2.886 → 3.502 | 3.786 → 4.597 | 4.649 → 5.649 | 5.475 → 6.656 | 6.263 → 7.618 | 7.012 → 8.534 | 7.722 → 9.399 | 8.39 → 10.213 | 10.143 → 12.36 | 10.64 → 12.975 | 11.09 → 13.533 | 11.492 → 14.03 | 11.846 → 14.468 | 12.15 → 14.845 | 12.405 → 15.16 | 12.612 → 15.413 | 12.767 → 15.602 |
| `mos_ff/1.080V/-40C` | 0 → 0 | 1.093 → 1.359 | 2.159 → 2.686 | 3.197 → 3.98 | 4.215 → 5.236 | 5.197 → 6.449 | 6.142 → 7.616 | 7.048 → 8.737 | 7.913 → 9.807 | 8.739 → 10.822 | 9.521 → 11.781 | 11.576 → 14.315 | 12.158 → 15.038 | 12.686 → 15.694 | 13.159 → 16.282 | 13.575 → 16.799 | 13.934 → 17.246 | 14.234 → 17.62 | 14.475 → 17.92 | 14.656 → 18.146 |
| `mos_ff/1.080V/27C` | 0 → 0 | 1.045 → 1.286 | 2.063 → 2.537 | 3.05 → 3.751 | 4.008 → 4.929 | 4.934 → 6.065 | 5.823 → 7.156 | 6.673 → 8.201 | 7.482 → 9.196 | 8.25 → 10.14 | 8.977 → 11.03 | 10.886 → 13.375 | 11.426 → 14.044 | 11.915 → 14.65 | 12.353 → 15.193 | 12.738 → 15.67 | 13.069 → 16.081 | 13.347 → 16.425 | 13.57 → 16.702 | 13.738 → 16.909 |
| `mos_ff/1.080V/125C` | 0 → 0 | 0.939 → 1.144 | 1.849 → 2.262 | 2.729 → 3.342 | 3.578 → 4.385 | 4.397 → 5.387 | 5.184 → 6.349 | 5.935 → 7.27 | 6.648 → 8.146 | 7.323 → 8.974 | 7.959 → 9.753 | 9.627 → 11.805 | 10.101 → 12.391 | 10.531 → 12.921 | 10.915 → 13.394 | 11.252 → 13.811 | 11.543 → 14.169 | 11.786 → 14.469 | 11.981 → 14.71 | 12.127 → 14.891 |
| `mos_ff/1.200V/-40C` | 0 → 0 | 0.851 → 1.128 | 1.69 → 2.264 | 2.568 → 3.406 | 3.419 → 4.515 | 4.241 → 5.588 | 5.033 → 6.624 | 5.793 → 7.672 | 6.52 → 8.678 | 7.274 → 9.635 | 7.994 → 10.542 | 9.891 → 13.003 | 10.431 → 13.722 | 10.921 → 14.376 | 11.361 → 14.962 | 11.76 → 15.48 | 12.117 → 15.926 | 12.417 → 16.3 | 12.658 → 16.601 | 12.839 → 16.831 |
| `mos_ff/1.200V/27C` | 0 → 0 | 0.894 → 1.159 | 1.765 → 2.289 | 2.611 → 3.388 | 3.43 → 4.487 | 4.247 → 5.564 | 5.074 → 6.601 | 5.867 → 7.595 | 6.623 → 8.544 | 7.342 → 9.471 | 8.02 → 10.352 | 9.867 → 12.682 | 10.408 → 13.348 | 10.899 → 13.957 | 11.339 → 14.51 | 11.727 → 14.997 | 12.061 → 15.417 | 12.34 → 15.768 | 12.565 → 16.05 | 12.734 → 16.263 |
| `mos_ff/1.200V/125C` | 0 → 0 | 0.864 → 1.086 | 1.743 → 2.165 | 2.595 → 3.211 | 3.418 → 4.221 | 4.21 → 5.195 | 4.972 → 6.133 | 5.7 → 7.044 | 6.419 → 7.91 | 7.102 → 8.731 | 7.746 → 9.504 | 9.429 → 11.546 | 9.904 → 12.133 | 10.335 → 12.664 | 10.72 → 13.139 | 11.066 → 13.557 | 11.364 → 13.917 | 11.613 → 14.217 | 11.814 → 14.459 | 11.964 → 14.64 |
| `mos_ff/1.320V/-40C` | 0 → 0 | 0.712 → 0.926 | 1.408 → 1.83 | 2.084 → 2.712 | 2.791 → 3.569 | 3.478 → 4.408 | 4.141 → 5.273 | 4.778 → 6.103 | 5.389 → 6.898 | 5.972 → 7.653 | 6.524 → 8.369 | 8.056 → 10.36 | 8.507 → 10.956 | 8.917 → 11.497 | 9.285 → 11.982 | 9.61 → 12.411 | 9.891 → 12.78 | 10.126 → 13.09 | 10.316 → 13.339 | 10.459 → 13.527 |
| `mos_ff/1.320V/27C` | 0 → 0 | 0.725 → 0.918 | 1.455 → 1.858 | 2.197 → 2.793 | 2.917 → 3.699 | 3.614 → 4.574 | 4.286 → 5.419 | 4.932 → 6.231 | 5.55 → 7.069 | 6.138 → 7.865 | 6.736 → 8.617 | 8.316 → 10.609 | 8.765 → 11.18 | 9.175 → 11.74 | 9.542 → 12.243 | 9.865 → 12.687 | 10.145 → 13.069 | 10.379 → 13.389 | 10.568 → 13.647 | 10.709 → 13.84 |
| `mos_ff/1.320V/125C` | 0 → 0 | 0.795 → 0.991 | 1.574 → 1.955 | 2.331 → 2.89 | 3.064 → 3.796 | 3.772 → 4.694 | 4.452 → 5.583 | 5.106 → 6.434 | 5.763 → 7.244 | 6.387 → 8.013 | 6.976 → 8.738 | 8.523 → 10.723 | 8.961 → 11.296 | 9.359 → 11.815 | 9.715 → 12.28 | 10.028 → 12.689 | 10.31 → 13.041 | 10.547 → 13.336 | 10.738 → 13.573 | 10.882 → 13.751 |
| `mos_sf/1.080V/-40C` | 0 → 0 | 1.073 → 1.357 | 2.118 → 2.678 | 3.139 → 3.958 | 4.124 → 5.207 | 5.074 → 6.411 | 5.986 → 7.566 | 6.859 → 8.671 | 7.701 → 9.729 | 8.502 → 10.734 | 9.257 → 11.68 | 11.234 → 14.171 | 11.792 → 14.885 | 12.301 → 15.532 | 12.758 → 16.111 | 13.159 → 16.62 | 13.505 → 17.059 | 13.794 → 17.426 | 14.027 → 17.72 | 14.201 → 17.942 |
| `mos_sf/1.080V/27C` | 0 → 0 | 1.023 → 1.271 | 2.016 → 2.505 | 2.977 → 3.712 | 3.905 → 4.877 | 4.799 → 5.998 | 5.664 → 7.072 | 6.49 → 8.107 | 7.275 → 9.095 | 8.019 → 10.029 | 8.72 → 10.909 | 10.568 → 13.23 | 11.095 → 13.894 | 11.572 → 14.494 | 11.998 → 15.031 | 12.373 → 15.504 | 12.696 → 15.91 | 12.967 → 16.251 | 13.183 → 16.524 | 13.346 → 16.729 |
| `mos_sf/1.080V/125C` | 0 → 0 | 0.925 → 1.14 | 1.82 → 2.255 | 2.685 → 3.332 | 3.519 → 4.371 | 4.326 → 5.368 | 5.099 → 6.325 | 5.835 → 7.246 | 6.535 → 8.121 | 7.197 → 8.948 | 7.819 → 9.725 | 9.462 → 11.772 | 9.928 → 12.356 | 10.351 → 12.885 | 10.728 → 13.358 | 11.06 → 13.773 | 11.345 → 14.13 | 11.584 → 14.429 | 11.775 → 14.669 | 11.919 → 14.849 |
| `mos_sf/1.200V/-40C` | 0 → 0 | 0.975 → 1.232 | 1.95 → 2.447 | 2.899 → 3.647 | 3.82 → 4.811 | 4.712 → 5.937 | 5.572 → 7.022 | 6.421 → 8.081 | 7.233 → 9.092 | 8.004 → 10.053 | 8.733 → 10.96 | 10.655 → 13.374 | 11.208 → 14.066 | 11.71 → 14.695 | 12.16 → 15.258 | 12.555 → 15.754 | 12.897 → 16.182 | 13.182 → 16.541 | 13.412 → 16.829 | 13.584 → 17.046 |
| `mos_sf/1.200V/27C` | 0 → 0 | 0.96 → 1.197 | 1.895 → 2.363 | 2.804 → 3.494 | 3.701 → 4.59 | 4.57 → 5.666 | 5.406 → 6.7 | 6.206 → 7.69 | 6.97 → 8.633 | 7.695 → 9.528 | 8.384 → 10.381 | 10.196 → 12.631 | 10.71 → 13.273 | 11.175 → 13.856 | 11.591 → 14.378 | 11.958 → 14.839 | 12.273 → 15.237 | 12.538 → 15.571 | 12.75 → 15.838 | 12.91 → 16.04 |
| `mos_sf/1.200V/125C` | 0 → 0 | 0.887 → 1.089 | 1.753 → 2.146 | 2.591 → 3.181 | 3.398 → 4.179 | 4.175 → 5.139 | 4.919 → 6.059 | 5.632 → 6.938 | 6.315 → 7.779 | 6.962 → 8.577 | 7.571 → 9.328 | 9.163 → 11.304 | 9.613 → 11.867 | 10.021 → 12.378 | 10.386 → 12.839 | 10.711 → 13.244 | 10.992 → 13.593 | 11.227 → 13.884 | 11.416 → 14.118 | 11.558 → 14.294 |
| `mos_sf/1.320V/-40C` | 0 → 0 | 0.765 → 1.042 | 1.537 → 2.058 | 2.304 → 3.048 | 3.049 → 4.009 | 3.769 → 4.959 | 4.464 → 5.921 | 5.131 → 6.845 | 5.77 → 7.728 | 6.409 → 8.569 | 7.039 → 9.365 | 8.701 → 11.599 | 9.173 → 12.245 | 9.603 → 12.833 | 9.988 → 13.361 | 10.327 → 13.826 | 10.62 → 14.228 | 10.866 → 14.565 | 11.063 → 14.845 | 11.228 → 15.06 |
| `mos_sf/1.320V/27C` | 0 → 0 | 0.816 → 1.064 | 1.611 → 2.101 | 2.383 → 3.11 | 3.132 → 4.089 | 3.856 → 5.058 | 4.554 → 6.018 | 5.267 → 6.938 | 5.958 → 7.817 | 6.615 → 8.653 | 7.236 → 9.443 | 8.87 → 11.618 | 9.335 → 12.242 | 9.762 → 12.81 | 10.172 → 13.318 | 10.534 → 13.767 | 10.845 → 14.154 | 11.106 → 14.478 | 11.315 → 14.742 | 11.473 → 14.944 |
| `mos_sf/1.320V/125C` | 0 → 0 | 0.827 → 1.034 | 1.631 → 2.039 | 2.411 → 3.015 | 3.166 → 3.958 | 3.906 → 4.887 | 4.636 → 5.781 | 5.334 → 6.635 | 5.997 → 7.449 | 6.626 → 8.219 | 7.219 → 8.945 | 8.78 → 10.897 | 9.237 → 11.454 | 9.651 → 11.959 | 10.021 → 12.41 | 10.346 → 12.807 | 10.626 → 13.15 | 10.861 → 13.436 | 11.049 → 13.666 | 11.19 → 13.839 |
| `mos_fs/1.080V/-40C` | 0 → 0 | 1.261 → 1.568 | 2.487 → 3.088 | 3.664 → 4.563 | 4.799 → 5.993 | 5.89 → 7.367 | 6.937 → 8.683 | 7.938 → 9.945 | 8.889 → 11.149 | 9.789 → 12.286 | 10.636 → 13.357 | 12.868 → 16.194 | 13.51 → 17.006 | 14.091 → 17.741 | 14.61 → 18.399 | 15.066 → 18.976 | 15.459 → 19.477 | 15.787 → 19.897 | 16.051 → 20.234 | 16.249 → 20.488 |
| `mos_fs/1.080V/27C` | 0 → 0 | 1.182 → 1.466 | 2.329 → 2.885 | 3.436 → 4.256 | 4.5 → 5.585 | 5.522 → 6.868 | 6.5 → 8.094 | 7.433 → 9.263 | 8.323 → 10.38 | 9.166 → 11.442 | 9.958 → 12.439 | 12.036 → 15.071 | 12.626 → 15.83 | 13.166 → 16.516 | 13.652 → 17.129 | 14.079 → 17.668 | 14.447 → 18.131 | 14.754 → 18.519 | 15 → 18.83 | 15.185 → 19.063 |
| `mos_fs/1.080V/125C` | 0 → 0 | 1.054 → 1.297 | 2.074 → 2.561 | 3.058 → 3.789 | 4.005 → 4.969 | 4.913 → 6.102 | 5.787 → 7.187 | 6.622 → 8.235 | 7.414 → 9.228 | 8.162 → 10.165 | 8.865 → 11.045 | 10.715 → 13.38 | 11.247 → 14.048 | 11.728 → 14.652 | 12.157 → 15.191 | 12.535 → 15.665 | 12.859 → 16.073 | 13.131 → 16.413 | 13.348 → 16.686 | 13.511 → 16.891 |
| `mos_fs/1.200V/-40C` | 0 → 0 | 1.244 → 1.547 | 2.457 → 3.056 | 3.637 → 4.524 | 4.818 → 5.949 | 5.962 → 7.326 | 7.063 → 8.651 | 8.118 → 9.915 | 9.129 → 11.114 | 10.094 → 12.252 | 11.004 → 13.326 | 13.407 → 16.14 | 14.082 → 16.942 | 14.685 → 17.67 | 15.224 → 18.322 | 15.699 → 18.896 | 16.108 → 19.389 | 16.45 → 19.794 | 16.725 → 20.12 | 16.932 → 20.364 |
| `mos_fs/1.200V/27C` | 0 → 0 | 1.208 → 1.441 | 2.383 → 2.842 | 3.522 → 4.2 | 4.625 → 5.51 | 5.689 → 6.769 | 6.71 → 7.977 | 7.685 → 9.132 | 8.614 → 10.227 | 9.494 → 11.253 | 10.303 → 12.219 | 12.428 → 14.779 | 13.032 → 15.501 | 13.578 → 16.154 | 14.067 → 16.738 | 14.497 → 17.252 | 14.858 → 17.694 | 15.16 → 18.065 | 15.402 → 18.362 | 15.584 → 18.586 |
| `mos_fs/1.200V/125C` | 0 → 0 | 1.049 → 1.261 | 2.062 → 2.481 | 3.037 → 3.659 | 3.976 → 4.794 | 4.876 → 5.885 | 5.738 → 6.928 | 6.56 → 7.919 | 7.338 → 8.859 | 8.073 → 9.748 | 8.763 → 10.584 | 10.572 → 12.785 | 11.085 → 13.412 | 11.548 → 13.979 | 11.962 → 14.486 | 12.326 → 14.932 | 12.64 → 15.316 | 12.902 → 15.637 | 13.112 → 15.895 | 13.27 → 16.088 |
| `mos_fs/1.320V/-40C` | 0 → 0 | 0.916 → 1.22 | 1.809 → 2.432 | 2.71 → 3.697 | 3.646 → 4.921 | 4.548 → 6.104 | 5.414 → 7.249 | 6.244 → 8.437 | 7.036 → 9.571 | 7.84 → 10.647 | 8.646 → 11.664 | 10.775 → 14.522 | 11.383 → 15.354 | 11.935 → 16.11 | 12.431 → 16.788 | 12.915 → 17.392 | 13.332 → 17.925 | 13.682 → 18.371 | 13.963 → 18.73 | 14.174 → 18.999 |
| `mos_fs/1.320V/27C` | 0 → 0 | 0.962 → 1.311 | 1.899 → 2.63 | 2.908 → 3.909 | 3.886 → 5.147 | 4.826 → 6.379 | 5.728 → 7.587 | 6.59 → 8.742 | 7.463 → 9.842 | 8.325 → 10.893 | 9.137 → 11.905 | 11.281 → 14.586 | 11.892 → 15.355 | 12.472 → 16.054 | 12.992 → 16.679 | 13.45 → 17.23 | 13.844 → 17.704 | 14.175 → 18.101 | 14.44 → 18.419 | 14.639 → 18.659 |
| `mos_fs/1.320V/125C` | 0 → 0 | 1.036 → 1.243 | 2.04 → 2.449 | 3.01 → 3.616 | 3.946 → 4.754 | 4.845 → 5.851 | 5.738 → 6.901 | 6.595 → 7.903 | 7.409 → 8.855 | 8.178 → 9.761 | 8.902 → 10.612 | 10.806 → 12.853 | 11.346 → 13.492 | 11.835 → 14.071 | 12.272 → 14.589 | 12.655 → 15.045 | 12.985 → 15.438 | 13.261 → 15.765 | 13.482 → 16.028 | 13.648 → 16.226 |

### column-skew leg: the TX rails at D19's slot during the edge, end_all_rise

| Corner | VDDIO min (V) | VSS max (V) |
|---|---|---|
| `mos_tt/1.080V/-40C` | 1.0217 → 1.0194 | 0.01166 → 0.011659 |
| `mos_tt/1.080V/27C` | 1.0227 → 1.0203 | 0.011785 → 0.011783 |
| `mos_tt/1.080V/125C` | 1.0238 → 1.0213 | 0.011929 → 0.01186 |
| `mos_tt/1.200V/-40C` | 1.1187 → 1.1168 | 0.017413 → 0.017214 |
| `mos_tt/1.200V/27C` | 1.1219 → 1.1198 | 0.017313 → 0.017059 |
| `mos_tt/1.200V/125C` | 1.1259 → 1.1235 | 0.017135 → 0.016859 |
| `mos_tt/1.320V/-40C` | 1.2141 → 1.2128 | 0.024665 → 0.023967 |
| `mos_tt/1.320V/27C` | 1.2194 → 1.2179 | 0.024145 → 0.023498 |
| `mos_tt/1.320V/125C` | 1.2262 → 1.2241 | 0.023383 → 0.02283 |
| `mos_ss/1.080V/-40C` | 1.0316 → 1.0296 | 0.0092386 → 0.0093816 |
| `mos_ss/1.080V/27C` | 1.0325 → 1.0305 | 0.0092433 → 0.0093642 |
| `mos_ss/1.080V/125C` | 1.033 → 1.031 | 0.0092299 → 0.0092884 |
| `mos_ss/1.200V/-40C` | 1.1308 → 1.1287 | 0.014219 → 0.014179 |
| `mos_ss/1.200V/27C` | 1.1339 → 1.1317 | 0.013853 → 0.013817 |
| `mos_ss/1.200V/125C` | 1.1372 → 1.1347 | 0.013569 → 0.013427 |
| `mos_ss/1.320V/-40C` | 1.2271 → 1.2256 | 0.020461 → 0.020012 |
| `mos_ss/1.320V/27C` | 1.2327 → 1.2308 | 0.0197 → 0.019296 |
| `mos_ss/1.320V/125C` | 1.239 → 1.2366 | 0.01895 → 0.018584 |
| `mos_ff/1.080V/-40C` | 1.0092 → 1.007 | 0.014829 → 0.014706 |
| `mos_ff/1.080V/27C` | 1.0106 → 1.0083 | 0.015026 → 0.014877 |
| `mos_ff/1.080V/125C` | 1.0126 → 1.0101 | 0.01527 → 0.015094 |
| `mos_ff/1.200V/-40C` | 1.1042 → 1.1026 | 0.021659 → 0.021102 |
| `mos_ff/1.200V/27C` | 1.1077 → 1.1059 | 0.021532 → 0.021026 |
| `mos_ff/1.200V/125C` | 1.1126 → 1.1103 | 0.021371 → 0.020921 |
| `mos_ff/1.320V/-40C` | 1.1992 → 1.1978 | 0.029842 → 0.028632 |
| `mos_ff/1.320V/27C` | 1.2045 → 1.2029 | 0.029327 → 0.028238 |
| `mos_ff/1.320V/125C` | 1.2117 → 1.2097 | 0.028381 → 0.027672 |
| `mos_sf/1.080V/-40C` | 1.0183 → 1.0158 | 0.011429 → 0.011543 |
| `mos_sf/1.080V/27C` | 1.0192 → 1.0167 | 0.011593 → 0.011638 |
| `mos_sf/1.080V/125C` | 1.0206 → 1.0181 | 0.011783 → 0.011775 |
| `mos_sf/1.200V/-40C` | 1.1149 → 1.1126 | 0.017283 → 0.01713 |
| `mos_sf/1.200V/27C` | 1.1179 → 1.1155 | 0.017215 → 0.017048 |
| `mos_sf/1.200V/125C` | 1.1221 → 1.1195 | 0.01706 → 0.016883 |
| `mos_sf/1.320V/-40C` | 1.2094 → 1.2078 | 0.024654 → 0.024035 |
| `mos_sf/1.320V/27C` | 1.2146 → 1.2128 | 0.02416 → 0.023677 |
| `mos_sf/1.320V/125C` | 1.2219 → 1.2194 | 0.023479 → 0.023034 |
| `mos_fs/1.080V/-40C` | 1.0251 → 1.023 | 0.011926 → 0.011971 |
| `mos_fs/1.080V/27C` | 1.0263 → 1.0242 | 0.011949 → 0.01197 |
| `mos_fs/1.080V/125C` | 1.0273 → 1.0249 | 0.011889 → 0.011821 |
| `mos_fs/1.200V/-40C` | 1.1224 → 1.1209 | 0.01747 → 0.017299 |
| `mos_fs/1.200V/27C` | 1.1259 → 1.1241 | 0.017172 → 0.017015 |
| `mos_fs/1.200V/125C` | 1.1298 → 1.1276 | 0.016909 → 0.016602 |
| `mos_fs/1.320V/-40C` | 1.2185 → 1.2175 | 0.02449 → 0.023759 |
| `mos_fs/1.320V/27C` | 1.2241 → 1.2227 | 0.023662 → 0.023056 |
| `mos_fs/1.320V/125C` | 1.2306 → 1.2288 | 0.022877 → 0.022266 |

### column-skew leg: arrivals, end_all_fall, relative to that side's earliest lane

| Corner | D0 (ps) | D1 (ps) | D2 (ps) | D3 (ps) | D4 (ps) | D5 (ps) | D6 (ps) | D7 (ps) | D8 (ps) | D9 (ps) | D10 (ps) | D11 (ps) | D12 (ps) | D13 (ps) | D14 (ps) | D15 (ps) | D16 (ps) | D17 (ps) | D18 (ps) | D19 (ps) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/1.080V/-40C` | 0 → 0 | 1.517 → 1.717 | 2.984 → 3.385 | 4.378 → 4.994 | 5.726 → 6.55 | 7.026 → 8.049 | 8.269 → 9.488 | 9.453 → 10.864 | 10.583 → 12.175 | 11.656 → 13.422 | 12.669 → 14.604 | 15.337 → 17.701 | 16.101 → 18.586 | 16.794 → 19.39 | 17.415 → 20.109 | 17.961 → 20.742 | 18.431 → 21.286 | 18.825 → 21.742 | 19.141 → 22.108 | 19.379 → 22.383 |
| `mos_tt/1.080V/27C` | 0 → 0 | 1.411 → 1.597 | 2.782 → 3.15 | 4.102 → 4.654 | 5.364 → 6.101 | 6.578 → 7.494 | 7.744 → 8.831 | 8.858 → 10.11 | 9.918 → 11.326 | 10.924 → 12.478 | 11.873 → 13.564 | 14.383 → 16.427 | 15.101 → 17.24 | 15.753 → 17.976 | 16.337 → 18.635 | 16.851 → 19.214 | 17.295 → 19.714 | 17.666 → 20.136 | 17.964 → 20.475 | 18.188 → 20.729 |
| `mos_tt/1.080V/125C` | 0 → 0 | 1.292 → 1.471 | 2.542 → 2.9 | 3.749 → 4.28 | 4.913 → 5.611 | 6.029 → 6.896 | 7.097 → 8.125 | 8.116 → 9.298 | 9.097 → 10.412 | 10.026 → 11.474 | 10.899 → 12.473 | 13.207 → 15.095 | 13.877 → 15.844 | 14.485 → 16.526 | 15.028 → 17.136 | 15.506 → 17.672 | 15.917 → 18.133 | 16.261 → 18.518 | 16.537 → 18.828 | 16.745 → 19.06 |
| `mos_tt/1.200V/-40C` | 0 → 0 | 1.658 → 1.765 | 3.284 → 3.485 | 4.864 → 5.153 | 6.397 → 6.732 | 7.876 → 8.255 | 9.298 → 9.72 | 10.642 → 11.089 | 11.882 → 12.388 | 13.056 → 13.62 | 14.163 → 14.783 | 16.988 → 17.763 | 17.777 → 18.606 | 18.492 → 19.371 | 19.131 → 20.053 | 19.694 → 20.641 | 20.179 → 21.148 | 20.57 → 21.572 | 20.882 → 21.913 | 21.116 → 22.169 |
| `mos_tt/1.200V/27C` | 0 → 0 | 1.5 → 1.59 | 2.961 → 3.117 | 4.374 → 4.595 | 5.731 → 6.024 | 7.013 → 7.379 | 8.24 → 8.674 | 9.41 → 9.912 | 10.515 → 11.089 | 11.53 → 12.19 | 12.484 → 13.225 | 14.994 → 15.939 | 15.7 → 16.703 | 16.331 → 17.392 | 16.894 → 18.009 | 17.39 → 18.55 | 17.817 → 19.017 | 18.174 → 19.407 | 18.461 → 19.72 | 18.676 → 19.955 |
| `mos_tt/1.200V/125C` | 0 → 0 | 1.276 → 1.381 | 2.499 → 2.715 | 3.667 → 4 | 4.788 → 5.237 | 5.859 → 6.426 | 6.881 → 7.562 | 7.85 → 8.643 | 8.768 → 9.669 | 9.633 → 10.64 | 10.445 → 11.556 | 12.584 → 13.957 | 13.196 → 14.638 | 13.749 → 15.253 | 14.243 → 15.808 | 14.677 → 16.296 | 15.05 → 16.716 | 15.362 → 17.067 | 15.612 → 17.349 | 15.8 → 17.56 |
| `mos_tt/1.320V/-40C` | 0 → 0 | 1.217 → 1.533 | 2.4 → 3.104 | 3.546 → 4.632 | 4.722 → 6.136 | 5.941 → 7.671 | 7.109 → 9.151 | 8.225 → 10.574 | 9.298 → 11.968 | 10.433 → 13.302 | 11.501 → 14.565 | 14.344 → 17.881 | 15.218 → 18.822 | 16.01 → 19.676 | 16.718 → 20.442 | 17.341 → 21.104 | 17.877 → 21.66 | 18.326 → 22.126 | 18.687 → 22.499 | 18.958 → 22.781 |
| `mos_tt/1.320V/27C` | 0 → 0 | 1.26 → 1.525 | 2.481 → 3.011 | 3.661 → 4.49 | 4.837 → 5.934 | 6.046 → 7.328 | 7.203 → 8.669 | 8.306 → 9.953 | 9.354 → 11.176 | 10.405 → 12.335 | 11.397 → 13.43 | 14.015 → 16.237 | 14.767 → 17.034 | 15.452 → 17.757 | 16.063 → 18.403 | 16.599 → 18.955 | 17.06 → 19.43 | 17.445 → 19.827 | 17.753 → 20.146 | 17.985 → 20.385 |
| `mos_tt/1.320V/125C` | 0 → 0 | 1.262 → 1.358 | 2.48 → 2.67 | 3.664 → 3.932 | 4.813 → 5.146 | 5.911 → 6.309 | 6.956 → 7.42 | 7.949 → 8.475 | 8.886 → 9.475 | 9.766 → 10.417 | 10.59 → 11.301 | 12.751 → 13.628 | 13.365 → 14.288 | 13.92 → 14.885 | 14.414 → 15.417 | 14.848 → 15.885 | 15.221 → 16.286 | 15.532 → 16.622 | 15.782 → 16.891 | 15.969 → 17.094 |
| `mos_ss/1.080V/-40C` | 0 → 0 | 1.582 → 1.96 | 3.123 → 3.864 | 4.646 → 5.735 | 6.117 → 7.547 | 7.533 → 9.293 | 8.915 → 10.991 | 10.252 → 12.614 | 11.523 → 14.158 | 12.727 → 15.638 | 13.892 → 17.033 | 16.989 → 20.683 | 17.869 → 21.715 | 18.678 → 22.648 | 19.407 → 23.483 | 20.047 → 24.217 | 20.598 → 24.855 | 21.059 → 25.388 | 21.429 → 25.816 | 21.707 → 26.138 |
| `mos_ss/1.080V/27C` | 0 → 0 | 1.479 → 1.798 | 2.931 → 3.544 | 4.34 → 5.257 | 5.701 → 6.909 | 7.015 → 8.499 | 8.297 → 10.039 | 9.52 → 11.51 | 10.684 → 12.908 | 11.787 → 14.239 | 12.855 → 15.497 | 15.671 → 18.779 | 16.471 → 19.707 | 17.203 → 20.547 | 17.863 → 21.297 | 18.444 → 21.956 | 18.944 → 22.524 | 19.361 → 22.998 | 19.697 → 23.379 | 19.949 → 23.668 |
| `mos_ss/1.080V/125C` | 0 → 0 | 1.396 → 1.622 | 2.758 → 3.194 | 4.075 → 4.711 | 5.343 → 6.18 | 6.562 → 7.593 | 7.741 → 8.945 | 8.865 → 10.233 | 9.932 → 11.464 | 10.941 → 12.626 | 11.897 → 13.719 | 14.441 → 16.577 | 15.166 → 17.383 | 15.821 → 18.113 | 16.407 → 18.764 | 16.925 → 19.336 | 17.37 → 19.827 | 17.742 → 20.238 | 18.041 → 20.57 | 18.265 → 20.819 |
| `mos_ss/1.200V/-40C` | 0 → 0 | 1.453 → 1.598 | 2.826 → 3.155 | 4.146 → 4.657 | 5.427 → 6.106 | 6.665 → 7.504 | 7.821 → 8.849 | 8.925 → 10.134 | 9.979 → 11.36 | 10.98 → 12.524 | 11.924 → 13.623 | 14.375 → 16.507 | 15.075 → 17.322 | 15.71 → 18.06 | 16.279 → 18.721 | 16.781 → 19.308 | 17.215 → 19.813 | 17.579 → 20.236 | 17.872 → 20.576 | 18.092 → 20.831 |
| `mos_ss/1.200V/27C` | 0 → 0 | 1.323 → 1.497 | 2.581 → 2.95 | 3.801 → 4.356 | 4.981 → 5.716 | 6.119 → 7.027 | 7.199 → 8.284 | 8.231 → 9.484 | 9.215 → 10.628 | 10.147 → 11.714 | 11.027 → 12.739 | 13.361 → 15.426 | 14.028 → 16.185 | 14.634 → 16.873 | 15.176 → 17.49 | 15.654 → 18.037 | 16.066 → 18.509 | 16.412 → 18.903 | 16.69 → 19.219 | 16.899 → 19.457 |
| `mos_ss/1.200V/125C` | 0 → 0 | 1.216 → 1.403 | 2.394 → 2.764 | 3.534 → 4.08 | 4.633 → 5.35 | 5.697 → 6.576 | 6.72 → 7.751 | 7.697 → 8.873 | 8.627 → 9.94 | 9.507 → 10.955 | 10.341 → 11.916 | 12.553 → 14.435 | 13.186 → 15.148 | 13.759 → 15.798 | 14.272 → 16.381 | 14.723 → 16.894 | 15.114 → 17.336 | 15.441 → 17.705 | 15.704 → 18.001 | 15.902 → 18.223 |
| `mos_ss/1.320V/-40C` | 0 → 0 | 1.563 → 1.681 | 3.107 → 3.275 | 4.612 → 4.82 | 6.07 → 6.32 | 7.462 → 7.735 | 8.781 → 9.079 | 10.045 → 10.366 | 11.251 → 11.596 | 12.361 → 12.733 | 13.37 → 13.799 | 16.032 → 16.599 | 16.79 → 17.377 | 17.437 → 18.077 | 18.012 → 18.704 | 18.518 → 19.255 | 18.955 → 19.731 | 19.32 → 20.129 | 19.613 → 20.448 | 19.834 → 20.689 |
| `mos_ss/1.320V/27C` | 0 → 0 | 1.417 → 1.466 | 2.788 → 2.878 | 4.069 → 4.23 | 5.305 → 5.536 | 6.492 → 6.794 | 7.631 → 7.989 | 8.667 → 9.124 | 9.651 → 10.205 | 10.582 → 11.23 | 11.459 → 12.196 | 13.728 → 14.696 | 14.361 → 15.403 | 14.936 → 16.043 | 15.45 → 16.617 | 15.903 → 17.121 | 16.293 → 17.553 | 16.619 → 17.913 | 16.881 → 18.203 | 17.078 → 18.42 |
| `mos_ss/1.320V/125C` | 0 → 0 | 1.157 → 1.294 | 2.265 → 2.549 | 3.333 → 3.761 | 4.361 → 4.928 | 5.348 → 6.048 | 6.291 → 7.124 | 7.19 → 8.152 | 8.043 → 9.128 | 8.848 → 10.051 | 9.605 → 10.919 | 11.603 → 13.206 | 12.178 → 13.854 | 12.698 → 14.441 | 13.163 → 14.966 | 13.571 → 15.427 | 13.923 → 15.824 | 14.217 → 16.156 | 14.452 → 16.422 | 14.629 → 16.623 |
| `mos_ff/1.080V/-40C` | 0 → 0 | 1.738 → 1.857 | 3.43 → 3.665 | 5.097 → 5.387 | 6.706 → 7.047 | 8.257 → 8.646 | 9.702 → 10.148 | 11.077 → 11.576 | 12.383 → 12.935 | 13.607 → 14.214 | 14.717 → 15.396 | 17.643 → 18.502 | 18.473 → 19.371 | 19.198 → 20.151 | 19.846 → 20.848 | 20.415 → 21.462 | 20.906 → 21.99 | 21.316 → 22.431 | 21.645 → 22.786 | 21.892 → 23.052 |
| `mos_ff/1.080V/27C` | 0 → 0 | 1.566 → 1.679 | 3.109 → 3.306 | 4.605 → 4.878 | 6.045 → 6.376 | 7.418 → 7.815 | 8.715 → 9.192 | 9.949 → 10.493 | 11.117 → 11.719 | 12.209 → 12.879 | 13.212 → 13.969 | 15.85 → 16.801 | 16.601 → 17.601 | 17.272 → 18.326 | 17.865 → 18.973 | 18.386 → 19.541 | 18.835 → 20.027 | 19.209 → 20.432 | 19.51 → 20.758 | 19.735 → 21.002 |
| `mos_ff/1.080V/125C` | 0 → 0 | 1.377 → 1.46 | 2.701 → 2.87 | 3.962 → 4.225 | 5.17 → 5.526 | 6.321 → 6.77 | 7.417 → 7.957 | 8.444 → 9.084 | 9.412 → 10.151 | 10.322 → 11.156 | 11.173 → 12.099 | 13.413 → 14.58 | 14.053 → 15.285 | 14.631 → 15.921 | 15.146 → 16.489 | 15.598 → 16.987 | 15.987 → 17.416 | 16.311 → 17.776 | 16.571 → 18.066 | 16.767 → 18.284 |
| `mos_ff/1.200V/-40C` | 0 → 0 | 1.158 → 1.57 | 2.341 → 3.1 | 3.599 → 4.607 | 4.813 → 6.189 | 5.979 → 7.716 | 7.123 → 9.187 | 8.342 → 10.685 | 9.498 → 12.128 | 10.59 → 13.5 | 11.617 → 14.81 | 14.64 → 18.351 | 15.518 → 19.364 | 16.313 → 20.271 | 17.031 → 21.082 | 17.699 → 21.796 | 18.273 → 22.412 | 18.753 → 22.927 | 19.139 → 23.34 | 19.428 → 23.651 |
| `mos_ff/1.200V/27C` | 0 → 0 | 1.192 → 1.551 | 2.412 → 3.075 | 3.666 → 4.552 | 4.872 → 6.03 | 6.029 → 7.493 | 7.167 → 8.897 | 8.338 → 10.24 | 9.446 → 11.555 | 10.49 → 12.8 | 11.469 → 13.973 | 14.247 → 17.052 | 15.05 → 17.927 | 15.776 → 18.718 | 16.423 → 19.426 | 16.995 → 20.048 | 17.497 → 20.572 | 17.915 → 21.006 | 18.25 → 21.354 | 18.502 → 21.616 |
| `mos_ff/1.200V/125C` | 0 → 0 | 1.298 → 1.458 | 2.604 → 2.891 | 3.858 → 4.27 | 5.057 → 5.595 | 6.224 → 6.864 | 7.367 → 8.074 | 8.448 → 9.224 | 9.468 → 10.312 | 10.427 → 11.337 | 11.327 → 12.29 | 13.688 → 14.784 | 14.359 → 15.491 | 14.963 → 16.129 | 15.501 → 16.697 | 15.971 → 17.193 | 16.372 → 17.62 | 16.707 → 17.976 | 16.975 → 18.261 | 17.176 → 18.475 |
| `mos_ff/1.320V/-40C` | 0 → 0 | 0.901 → 1.102 | 1.819 → 2.178 | 2.772 → 3.286 | 3.697 → 4.425 | 4.593 → 5.524 | 5.46 → 6.582 | 6.294 → 7.595 | 7.172 → 8.672 | 8.026 → 9.711 | 8.831 → 10.692 | 10.983 → 13.368 | 11.626 → 14.213 | 12.282 → 14.979 | 12.868 → 15.664 | 13.383 → 16.268 | 13.826 → 16.788 | 14.196 → 17.224 | 14.493 → 17.574 | 14.716 → 17.849 |
| `mos_ff/1.320V/27C` | 0 → 0 | 0.97 → 1.17 | 1.923 → 2.308 | 2.875 → 3.433 | 3.873 → 4.625 | 4.834 → 5.772 | 5.759 → 6.873 | 6.646 → 7.925 | 7.494 → 9.007 | 8.378 → 10.064 | 9.229 → 11.06 | 11.495 → 13.738 | 12.15 → 14.565 | 12.753 → 15.313 | 13.342 → 15.982 | 13.859 → 16.57 | 14.303 → 17.076 | 14.674 → 17.499 | 14.971 → 17.839 | 15.194 → 18.094 |
| `mos_ff/1.320V/125C` | 0 → 0 | 1.092 → 1.357 | 2.218 → 2.67 | 3.342 → 3.937 | 4.424 → 5.172 | 5.464 → 6.414 | 6.461 → 7.598 | 7.478 → 8.724 | 8.439 → 9.792 | 9.343 → 10.832 | 10.19 → 11.811 | 12.469 → 14.381 | 13.136 → 15.115 | 13.736 → 15.784 | 14.269 → 16.381 | 14.736 → 16.904 | 15.136 → 17.353 | 15.47 → 17.728 | 15.737 → 18.028 | 15.938 → 18.254 |
| `mos_sf/1.080V/-40C` | 0 → 0 | 1.488 → 1.734 | 2.938 → 3.422 | 4.338 → 5.057 | 5.678 → 6.644 | 6.972 → 8.176 | 8.216 → 9.647 | 9.411 → 11.056 | 10.555 → 12.415 | 11.641 → 13.702 | 12.666 → 14.915 | 15.404 → 18.156 | 16.192 → 19.079 | 16.908 → 19.916 | 17.549 → 20.664 | 18.114 → 21.336 | 18.601 → 21.92 | 19.012 → 22.408 | 19.343 → 22.8 | 19.593 → 23.094 |
| `mos_sf/1.080V/27C` | 0 → 0 | 1.407 → 1.617 | 2.774 → 3.19 | 4.1 → 4.716 | 5.377 → 6.189 | 6.604 → 7.61 | 7.781 → 8.977 | 8.907 → 10.283 | 9.983 → 11.527 | 11.011 → 12.71 | 11.98 → 13.834 | 14.55 → 16.782 | 15.293 → 17.625 | 15.968 → 18.399 | 16.573 → 19.091 | 17.106 → 19.7 | 17.566 → 20.224 | 17.95 → 20.662 | 18.259 → 21.014 | 18.492 → 21.278 |
| `mos_sf/1.080V/125C` | 0 → 0 | 1.318 → 1.501 | 2.597 → 2.963 | 3.836 → 4.384 | 5.031 → 5.754 | 6.179 → 7.071 | 7.279 → 8.342 | 8.338 → 9.558 | 9.354 → 10.712 | 10.316 → 11.804 | 11.222 → 12.84 | 13.634 → 15.578 | 14.335 → 16.354 | 14.97 → 17.057 | 15.538 → 17.692 | 16.038 → 18.254 | 16.468 → 18.739 | 16.828 → 19.143 | 17.117 → 19.468 | 17.335 → 19.712 |
| `mos_sf/1.200V/-40C` | 0 → 0 | 1.787 → 1.811 | 3.523 → 3.519 | 5.159 → 5.178 | 6.723 → 6.776 | 8.231 → 8.266 | 9.627 → 9.697 | 10.908 → 11.068 | 12.126 → 12.347 | 13.281 → 13.544 | 14.341 → 14.674 | 17.006 → 17.615 | 17.767 → 18.436 | 18.456 → 19.179 | 19.069 → 19.845 | 19.588 → 20.431 | 20.036 → 20.936 | 20.41 → 21.358 | 20.711 → 21.695 | 20.937 → 21.945 |
| `mos_sf/1.200V/27C` | 0 → 0 | 1.549 → 1.594 | 3.05 → 3.135 | 4.49 → 4.598 | 5.811 → 6.009 | 7.08 → 7.368 | 8.295 → 8.653 | 9.443 → 9.871 | 10.483 → 11.029 | 11.466 → 12.125 | 12.391 → 13.154 | 14.812 → 15.828 | 15.488 → 16.586 | 16.101 → 17.272 | 16.648 → 17.886 | 17.13 → 18.422 | 17.545 → 18.883 | 17.892 → 19.269 | 18.171 → 19.579 | 18.38 → 19.812 |
| `mos_sf/1.200V/125C` | 0 → 0 | 1.266 → 1.387 | 2.481 → 2.726 | 3.631 → 4.016 | 4.735 → 5.256 | 5.792 → 6.445 | 6.8 → 7.586 | 7.761 → 8.674 | 8.674 → 9.705 | 9.535 → 10.68 | 10.344 → 11.595 | 12.479 → 14.018 | 13.097 → 14.704 | 13.656 → 15.326 | 14.155 → 15.881 | 14.594 → 16.369 | 14.972 → 16.79 | 15.288 → 17.145 | 15.541 → 17.43 | 15.731 → 17.644 |
| `mos_sf/1.320V/-40C` | 0 → 0 | 1.354 → 1.694 | 2.667 → 3.439 | 3.996 → 5.169 | 5.403 → 6.848 | 6.752 → 8.519 | 8.041 → 10.141 | 9.351 → 11.697 | 10.647 → 13.169 | 11.871 → 14.563 | 13.022 → 15.881 | 16.206 → 19.244 | 17.125 → 20.181 | 17.956 → 21.032 | 18.696 → 21.794 | 19.335 → 22.443 | 19.884 → 22.981 | 20.343 → 23.431 | 20.711 → 23.793 | 20.987 → 24.064 |
| `mos_sf/1.320V/27C` | 0 → 0 | 1.372 → 1.673 | 2.695 → 3.301 | 4.085 → 4.876 | 5.433 → 6.393 | 6.723 → 7.856 | 7.959 → 9.258 | 9.198 → 10.55 | 10.373 → 11.78 | 11.48 → 12.946 | 12.519 → 14.046 | 15.235 → 16.8 | 16.007 → 17.579 | 16.704 → 18.284 | 17.326 → 18.915 | 17.871 → 19.458 | 18.319 → 19.918 | 18.693 → 20.302 | 18.993 → 20.611 | 19.218 → 20.842 |
| `mos_sf/1.320V/125C` | 0 → 0 | 1.317 → 1.375 | 2.584 → 2.696 | 3.796 → 3.958 | 4.953 → 5.17 | 6.055 → 6.33 | 7.104 → 7.437 | 8.098 → 8.484 | 9.017 → 9.476 | 9.881 → 10.411 | 10.689 → 11.287 | 12.805 → 13.591 | 13.405 → 14.245 | 13.945 → 14.835 | 14.427 → 15.361 | 14.85 → 15.824 | 15.213 → 16.221 | 15.517 → 16.552 | 15.76 → 16.818 | 15.942 → 17.018 |
| `mos_fs/1.080V/-40C` | 0 → 0 | 1.501 → 1.682 | 2.938 → 3.319 | 4.331 → 4.902 | 5.679 → 6.426 | 6.965 → 7.895 | 8.196 → 9.307 | 9.374 → 10.654 | 10.498 → 11.937 | 11.558 → 13.154 | 12.551 → 14.303 | 15.175 → 17.311 | 15.925 → 18.161 | 16.597 → 18.931 | 17.198 → 19.622 | 17.727 → 20.231 | 18.183 → 20.756 | 18.565 → 21.194 | 18.871 → 21.546 | 19.102 → 21.811 |
| `mos_fs/1.080V/27C` | 0 → 0 | 1.394 → 1.564 | 2.731 → 3.084 | 4.024 → 4.556 | 5.273 → 5.975 | 6.473 → 7.338 | 7.62 → 8.647 | 8.717 → 9.899 | 9.76 → 11.089 | 10.75 → 12.216 | 11.68 → 13.279 | 14.13 → 16.067 | 14.83 → 16.856 | 15.465 → 17.57 | 16.034 → 18.209 | 16.531 → 18.771 | 16.959 → 19.255 | 17.317 → 19.66 | 17.605 → 19.985 | 17.821 → 20.23 |
| `mos_fs/1.080V/125C` | 0 → 0 | 1.259 → 1.433 | 2.478 → 2.827 | 3.653 → 4.173 | 4.783 → 5.469 | 5.869 → 6.716 | 6.917 → 7.913 | 7.915 → 9.055 | 8.863 → 10.139 | 9.759 → 11.165 | 10.601 → 12.135 | 12.847 → 14.687 | 13.489 → 15.41 | 14.07 → 16.064 | 14.59 → 16.651 | 15.046 → 17.17 | 15.44 → 17.615 | 15.769 → 17.988 | 16.035 → 18.287 | 16.235 → 18.512 |
| `mos_fs/1.200V/-40C` | 0 → 0 | 1.501 → 1.693 | 2.965 → 3.344 | 4.39 → 4.941 | 5.81 → 6.488 | 7.197 → 7.983 | 8.53 → 9.404 | 9.809 → 10.761 | 11.021 → 12.055 | 12.17 → 13.283 | 13.253 → 14.423 | 16.08 → 17.417 | 16.875 → 18.265 | 17.596 → 19.02 | 18.241 → 19.695 | 18.808 → 20.289 | 19.297 → 20.8 | 19.706 → 21.229 | 20.027 → 21.573 | 20.266 → 21.831 |
| `mos_fs/1.200V/27C` | 0 → 0 | 1.405 → 1.534 | 2.77 → 3.026 | 4.092 → 4.468 | 5.372 → 5.858 | 6.612 → 7.196 | 7.798 → 8.479 | 8.929 → 9.698 | 10.004 → 10.856 | 11.013 → 11.952 | 11.962 → 12.986 | 14.458 → 15.677 | 15.167 → 16.437 | 15.802 → 17.126 | 16.37 → 17.742 | 16.869 → 18.284 | 17.299 → 18.75 | 17.658 → 19.137 | 17.947 → 19.448 | 18.164 → 19.682 |
| `mos_fs/1.200V/125C` | 0 → 0 | 1.241 → 1.355 | 2.44 → 2.666 | 3.595 → 3.936 | 4.702 → 5.157 | 5.762 → 6.327 | 6.773 → 7.446 | 7.738 → 8.518 | 8.651 → 9.534 | 9.512 → 10.493 | 10.319 → 11.393 | 12.443 → 13.766 | 13.049 → 14.441 | 13.596 → 15.052 | 14.085 → 15.597 | 14.514 → 16.075 | 14.883 → 16.487 | 15.191 → 16.831 | 15.438 → 17.107 | 15.624 → 17.315 |
| `mos_fs/1.320V/-40C` | 0 → 0 | 1.035 → 1.42 | 2.111 → 2.807 | 3.221 → 4.183 | 4.295 → 5.603 | 5.331 → 6.977 | 6.326 → 8.303 | 7.38 → 9.621 | 8.414 → 10.912 | 9.394 → 12.142 | 10.319 → 13.306 | 12.909 → 16.45 | 13.692 → 17.35 | 14.402 → 18.169 | 15.039 → 18.902 | 15.599 → 19.542 | 16.082 → 20.094 | 16.486 → 20.557 | 16.826 → 20.928 | 17.084 → 21.207 |
| `mos_fs/1.320V/27C` | 0 → 0 | 1.114 → 1.376 | 2.267 → 2.79 | 3.384 → 4.167 | 4.463 → 5.5 | 5.503 → 6.799 | 6.585 → 8.077 | 7.631 → 9.3 | 8.626 → 10.466 | 9.568 → 11.573 | 10.455 → 12.622 | 12.931 → 15.381 | 13.641 → 16.165 | 14.284 → 16.872 | 14.858 → 17.501 | 15.362 → 18.055 | 15.802 → 18.531 | 16.177 → 18.93 | 16.479 → 19.249 | 16.705 → 19.49 |
| `mos_fs/1.320V/125C` | 0 → 0 | 1.211 → 1.321 | 2.382 → 2.601 | 3.511 → 3.836 | 4.604 → 5.024 | 5.674 → 6.17 | 6.693 → 7.266 | 7.662 → 8.308 | 8.578 → 9.296 | 9.443 → 10.229 | 10.264 → 11.114 | 12.42 → 13.431 | 13.034 → 14.087 | 13.589 → 14.681 | 14.083 → 15.211 | 14.518 → 15.681 | 14.892 → 16.086 | 15.205 → 16.423 | 15.455 → 16.694 | 15.644 → 16.898 |

### column-skew leg: the TX rails at D19's slot during the edge, end_all_fall

| Corner | VDDIO min (V) | VSS max (V) |
|---|---|---|
| `mos_tt/1.080V/-40C` | 1.0663 → 1.0694 | 0.05394 → 0.052285 |
| `mos_tt/1.080V/27C` | 1.0654 → 1.0688 | 0.054512 → 0.052827 |
| `mos_tt/1.080V/125C` | 1.0641 → 1.0677 | 0.053008 → 0.051454 |
| `mos_tt/1.200V/-40C` | 1.178 → 1.1834 | 0.075625 → 0.073152 |
| `mos_tt/1.200V/27C` | 1.1773 → 1.1828 | 0.074148 → 0.071714 |
| `mos_tt/1.200V/125C` | 1.1768 → 1.182 | 0.069723 → 0.067486 |
| `mos_tt/1.320V/-40C` | 1.2877 → 1.2958 | 0.098477 → 0.095575 |
| `mos_tt/1.320V/27C` | 1.2877 → 1.2954 | 0.094867 → 0.091897 |
| `mos_tt/1.320V/125C` | 1.2882 → 1.2951 | 0.087549 → 0.084612 |
| `mos_ss/1.080V/-40C` | 1.0703 → 1.0713 | 0.043823 → 0.043079 |
| `mos_ss/1.080V/27C` | 1.0697 → 1.0714 | 0.044158 → 0.043202 |
| `mos_ss/1.080V/125C` | 1.0688 → 1.0711 | 0.04332 → 0.042128 |
| `mos_ss/1.200V/-40C` | 1.1837 → 1.1875 | 0.062853 → 0.060782 |
| `mos_ss/1.200V/27C` | 1.1834 → 1.1873 | 0.061173 → 0.059293 |
| `mos_ss/1.200V/125C` | 1.1829 → 1.1868 | 0.057772 → 0.056144 |
| `mos_ss/1.320V/-40C` | 1.2952 → 1.3014 | 0.083676 → 0.080877 |
| `mos_ss/1.320V/27C` | 1.2955 → 1.3014 | 0.079646 → 0.077062 |
| `mos_ss/1.320V/125C` | 1.2958 → 1.3012 | 0.073191 → 0.071075 |
| `mos_ff/1.080V/-40C` | 1.0604 → 1.0652 | 0.067103 → 0.065076 |
| `mos_ff/1.080V/27C` | 1.0591 → 1.0642 | 0.067094 → 0.065004 |
| `mos_ff/1.080V/125C` | 1.0579 → 1.0628 | 0.064194 → 0.06216 |
| `mos_ff/1.200V/-40C` | 1.1701 → 1.1775 | 0.09056 → 0.088153 |
| `mos_ff/1.200V/27C` | 1.1691 → 1.1765 | 0.088498 → 0.086048 |
| `mos_ff/1.200V/125C` | 1.1687 → 1.1756 | 0.082658 → 0.080225 |
| `mos_ff/1.320V/-40C` | 1.2775 → 1.2881 | 0.114 → 0.11175 |
| `mos_ff/1.320V/27C` | 1.2777 → 1.2873 | 0.11013 → 0.10765 |
| `mos_ff/1.320V/125C` | 1.2786 → 1.2871 | 0.10174 → 0.099056 |
| `mos_sf/1.080V/-40C` | 1.0659 → 1.0691 | 0.050766 → 0.049267 |
| `mos_sf/1.080V/27C` | 1.0651 → 1.0685 | 0.051096 → 0.049641 |
| `mos_sf/1.080V/125C` | 1.0639 → 1.0675 | 0.049664 → 0.048378 |
| `mos_sf/1.200V/-40C` | 1.1776 → 1.1831 | 0.071767 → 0.069661 |
| `mos_sf/1.200V/27C` | 1.177 → 1.1824 | 0.070125 → 0.068058 |
| `mos_sf/1.200V/125C` | 1.1766 → 1.1817 | 0.065847 → 0.063976 |
| `mos_sf/1.320V/-40C` | 1.2875 → 1.2953 | 0.093696 → 0.091467 |
| `mos_sf/1.320V/27C` | 1.2876 → 1.2951 | 0.089952 → 0.087642 |
| `mos_sf/1.320V/125C` | 1.2882 → 1.2948 | 0.08281 → 0.080582 |
| `mos_fs/1.080V/-40C` | 1.0667 → 1.0696 | 0.057447 → 0.055546 |
| `mos_fs/1.080V/27C` | 1.0658 → 1.0691 | 0.057753 → 0.055766 |
| `mos_fs/1.080V/125C` | 1.0645 → 1.068 | 0.055889 → 0.054008 |
| `mos_fs/1.200V/-40C` | 1.1784 → 1.1838 | 0.079614 → 0.076793 |
| `mos_fs/1.200V/27C` | 1.1777 → 1.1833 | 0.077838 → 0.074996 |
| `mos_fs/1.200V/125C` | 1.1771 → 1.1824 | 0.072923 → 0.070328 |
| `mos_fs/1.320V/-40C` | 1.2881 → 1.2964 | 0.10308 → 0.099574 |
| `mos_fs/1.320V/27C` | 1.2882 → 1.296 | 0.099076 → 0.095533 |
| `mos_fs/1.320V/125C` | 1.2885 → 1.2956 | 0.091147 → 0.087773 |

### column-skew leg: arrivals, end_alternate, relative to that side's earliest lane

| Corner | D0 (ps) | D1 (ps) | D2 (ps) | D3 (ps) | D4 (ps) | D5 (ps) | D6 (ps) | D7 (ps) | D8 (ps) | D9 (ps) | D10 (ps) | D11 (ps) | D12 (ps) | D13 (ps) | D14 (ps) | D15 (ps) | D16 (ps) | D17 (ps) | D18 (ps) | D19 (ps) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/1.080V/-40C` | 0 → 0 | 3.256 → 11.005 | 2.22 → 2.575 | 5.862 → 14.209 | 4.295 → 4.998 | 8.244 → 17.203 | 6.217 → 7.234 | 10.447 → 19.968 | 7.971 → 9.284 | 12.434 → 22.483 | 9.541 → 11.117 | 15.754 → 26.699 | 12.096 → 14.089 | 17.047 → 28.36 | 13.062 → 15.21 | 18.084 → 29.696 | 13.806 → 16.074 | 18.856 → 30.686 | 14.323 → 16.673 | 19.354 → 31.32 |
| `mos_tt/1.080V/27C` | 0 → 0 | 4.133 → 11.802 | 2.068 → 2.381 | 6.511 → 14.74 | 4.002 → 4.602 | 8.719 → 17.475 | 5.786 → 6.666 | 10.736 → 19.997 | 7.409 → 8.544 | 12.565 → 22.285 | 8.868 → 10.225 | 15.611 → 26.102 | 11.229 → 12.957 | 16.798 → 27.596 | 12.118 → 13.985 | 17.748 → 28.791 | 12.803 → 14.775 | 18.456 → 29.678 | 13.284 → 15.327 | 18.913 → 30.251 |
| `mos_tt/1.080V/125C` | 0 → 0 | 3.079 → 9.028 | 1.854 → 2.128 | 5.162 → 11.614 | 3.583 → 4.118 | 7.097 → 14.021 | 5.173 → 5.957 | 8.873 → 16.24 | 6.618 → 7.625 | 10.477 → 18.246 | 7.916 → 9.124 | 13.164 → 21.603 | 10.01 → 11.546 | 14.209 → 22.907 | 10.797 → 12.456 | 15.046 → 23.958 | 11.402 → 13.155 | 15.667 → 24.741 | 11.829 → 13.645 | 16.068 → 25.243 |
| `mos_tt/1.200V/-40C` | 0 → 0 | 2.476 → 10.432 | 2.033 → 2.403 | 5.283 → 13.689 | 4.011 → 4.69 | 7.95 → 16.678 | 5.881 → 6.841 | 10.423 → 19.43 | 7.607 → 8.819 | 12.693 → 21.885 | 9.199 → 10.604 | 16.342 → 25.926 | 11.807 → 13.511 | 17.768 → 27.486 | 12.799 → 14.608 | 18.847 → 28.737 | 13.564 → 15.452 | 19.649 → 29.641 | 14.097 → 16.039 | 20.168 → 30.222 |
| `mos_tt/1.200V/27C` | 0 → 0 | 3.996 → 11.039 | 2 → 2.264 | 6.469 → 13.875 | 3.886 → 4.401 | 8.795 → 16.514 | 5.655 → 6.388 | 10.917 → 18.914 | 7.285 → 8.21 | 12.819 → 21.088 | 8.752 → 9.845 | 15.951 → 24.649 | 11.137 → 12.487 | 17.137 → 26.033 | 12.036 → 13.483 | 18.088 → 27.126 | 12.73 → 14.251 | 18.795 → 27.937 | 13.214 → 14.783 | 19.251 → 28.457 |
| `mos_tt/1.200V/125C` | 0 → 0 | 4.224 → 9.209 | 1.806 → 2.039 | 6.234 → 11.586 | 3.491 → 3.942 | 8.098 → 13.79 | 5.046 → 5.698 | 9.791 → 15.811 | 6.456 → 7.291 | 11.31 → 17.631 | 7.715 → 8.714 | 13.825 → 20.655 | 9.75 → 11.007 | 14.795 → 21.826 | 10.515 → 11.868 | 15.57 → 22.759 | 11.102 → 12.53 | 16.145 → 23.452 | 11.51 → 12.989 | 16.516 → 23.901 |
| `mos_tt/1.320V/-40C` | 0 → 0 | 1.3 → 7.348 | 1.51 → 1.852 | 3.237 → 10.234 | 3.024 → 3.754 | 5.165 → 13.049 | 4.479 → 5.534 | 6.961 → 15.789 | 5.82 → 7.201 | 8.839 → 18.356 | 7.039 → 8.81 | 12.041 → 22.748 | 9.267 → 11.447 | 13.447 → 24.462 | 10.116 → 12.493 | 14.584 → 25.843 | 10.774 → 13.324 | 15.435 → 26.872 | 11.234 → 13.902 | 15.988 → 27.503 |
| `mos_tt/1.320V/27C` | 0 → 0 | 3.596 → 9.459 | 1.638 → 1.94 | 5.557 → 12.172 | 3.184 → 3.892 | 7.515 → 14.799 | 4.626 → 5.712 | 9.332 → 17.239 | 6.08 → 7.411 | 11.112 → 19.459 | 7.396 → 8.996 | 14.166 → 23.144 | 9.544 → 11.582 | 15.393 → 24.558 | 10.421 → 12.586 | 16.397 → 25.691 | 11.109 → 13.367 | 17.146 → 26.533 | 11.588 → 13.909 | 17.631 → 27.067 |
| `mos_tt/1.320V/125C` | 0 → 0 | 5.136 → 9.617 | 1.659 → 1.95 | 7.083 → 11.917 | 3.264 → 3.808 | 8.932 → 14.045 | 4.788 → 5.523 | 10.637 → 15.997 | 6.175 → 7.095 | 12.18 → 17.755 | 7.418 → 8.512 | 14.735 → 20.659 | 9.511 → 10.795 | 15.722 → 21.783 | 10.298 → 11.656 | 16.511 → 22.682 | 10.904 → 12.323 | 17.098 → 23.346 | 11.326 → 12.784 | 17.476 → 23.774 |
| `mos_ss/1.080V/-40C` | 0 → 0 | 9.418 → 21.078 | 2.405 → 2.845 | 12.257 → 24.911 | 4.668 → 5.514 | 14.959 → 28.547 | 6.759 → 7.996 | 17.464 → 31.934 | 8.672 → 10.266 | 19.794 → 35.024 | 10.396 → 12.315 | 23.722 → 40.205 | 13.19 → 15.643 | 25.294 → 42.238 | 14.256 → 16.91 | 26.552 → 43.862 | 15.077 → 17.886 | 27.485 → 45.069 | 15.647 → 18.562 | 28.09 → 45.843 |
| `mos_ss/1.080V/27C` | 0 → 0 | 11.198 → 22.679 | 2.249 → 2.644 | 13.811 → 26.16 | 4.355 → 5.112 | 16.283 → 29.439 | 6.311 → 7.413 | 18.562 → 32.478 | 8.088 → 9.505 | 20.67 → 35.237 | 9.693 → 11.389 | 24.197 → 39.842 | 12.294 → 14.44 | 25.6 → 41.641 | 13.273 → 15.593 | 26.722 → 43.079 | 14.033 → 16.489 | 27.555 → 44.142 | 14.563 → 17.109 | 28.09 → 44.821 |
| `mos_ss/1.080V/125C` | 0 → 0 | 9.893 → 18.906 | 2.029 → 2.372 | 12.248 → 21.903 | 3.941 → 4.592 | 14.454 → 24.699 | 5.696 → 6.638 | 16.482 → 27.27 | 7.296 → 8.498 | 18.334 → 29.6 | 8.735 → 10.167 | 21.414 → 33.458 | 11.053 → 12.85 | 22.624 → 34.959 | 11.925 → 13.867 | 23.594 → 36.156 | 12.602 → 14.649 | 24.314 → 37.04 | 13.072 → 15.191 | 24.778 → 37.606 |
| `mos_ss/1.200V/-40C` | 0 → 0 | 10.671 → 19.309 | 2.23 → 2.524 | 13.205 → 22.385 | 4.309 → 4.892 | 15.523 → 25.253 | 6.242 → 7.089 | 17.661 → 27.904 | 8.003 → 9.088 | 19.558 → 30.315 | 9.568 → 10.883 | 22.726 → 34.341 | 12.112 → 13.775 | 23.947 → 35.917 | 13.066 → 14.867 | 24.926 → 37.184 | 13.798 → 15.707 | 25.653 → 38.126 | 14.307 → 16.289 | 26.122 → 38.729 |
| `mos_ss/1.200V/27C` | 0 → 0 | 11.699 → 20.452 | 2.042 → 2.322 | 13.977 → 23.283 | 3.95 → 4.492 | 16.079 → 25.929 | 5.709 → 6.497 | 18.019 → 28.366 | 7.314 → 8.323 | 19.758 → 30.579 | 8.748 → 9.955 | 22.659 → 34.268 | 11.06 → 12.593 | 23.792 → 35.709 | 11.932 → 13.589 | 24.699 → 36.866 | 12.604 → 14.354 | 25.373 → 37.728 | 13.07 → 14.884 | 25.807 → 38.28 |
| `mos_ss/1.200V/125C` | 0 → 0 | 10.562 → 17.967 | 1.816 → 2.073 | 12.588 → 20.51 | 3.507 → 4.014 | 14.47 → 22.881 | 5.064 → 5.8 | 16.203 → 25.069 | 6.479 → 7.423 | 17.779 → 27.049 | 7.743 → 8.884 | 20.397 → 30.37 | 9.781 → 11.231 | 21.424 → 31.662 | 10.548 → 12.113 | 22.247 → 32.702 | 11.142 → 12.801 | 22.859 → 33.476 | 11.554 → 13.276 | 23.254 → 33.973 |
| `mos_ss/1.320V/-40C` | 0 → 0 | 9.403 → 18.301 | 1.843 → 2.278 | 12.144 → 21.404 | 3.7 → 4.477 | 14.755 → 24.292 | 5.441 → 6.579 | 17.161 → 26.897 | 7.098 → 8.517 | 19.319 → 29.248 | 8.64 → 10.304 | 22.838 → 33.084 | 11.179 → 13.221 | 24.168 → 34.555 | 12.175 → 14.334 | 25.238 → 35.724 | 12.948 → 15.194 | 26.034 → 36.591 | 13.487 → 15.791 | 26.521 → 37.147 |
| `mos_ss/1.320V/27C` | 0 → 0 | 11.693 → 19.42 | 1.929 → 2.217 | 14.112 → 22.111 | 3.751 → 4.309 | 16.298 → 24.607 | 5.483 → 6.268 | 18.304 → 26.879 | 7.093 → 8.073 | 20.093 → 28.928 | 8.546 → 9.694 | 22.97 → 32.302 | 10.926 → 12.323 | 24.092 → 33.608 | 11.83 → 13.317 | 24.966 → 34.652 | 12.529 → 14.083 | 25.602 → 35.424 | 13.015 → 14.614 | 26.012 → 35.916 |
| `mos_ss/1.320V/125C` | 0 → 0 | 11.341 → 17.354 | 1.769 → 1.997 | 13.245 → 19.663 | 3.422 → 3.868 | 15.001 → 21.805 | 4.947 → 5.594 | 16.604 → 23.772 | 6.332 → 7.16 | 18.05 → 25.55 | 7.568 → 8.56 | 20.45 → 28.496 | 9.564 → 10.811 | 21.378 → 29.643 | 10.313 → 11.658 | 22.12 → 30.558 | 10.888 → 12.309 | 22.669 → 31.235 | 11.287 → 12.759 | 23.024 → 31.67 |
| `mos_ff/1.080V/-40C` | 5.403 → 0 | 0 → 0.821 | 7.552 → 2.484 | 2.816 → 4.088 | 9.599 → 4.83 | 5.494 → 7.118 | 11.514 → 7.012 | 7.994 → 9.879 | 13.273 → 9.011 | 10.218 → 12.37 | 14.858 → 10.808 | 13.916 → 16.439 | 17.445 → 13.73 | 15.296 → 18.021 | 18.425 → 14.834 | 16.405 → 19.257 | 19.175 → 15.685 | 17.232 → 20.173 | 19.698 → 16.278 | 17.767 → 20.763 |
| `mos_ff/1.080V/27C` | 4.272 → 0 | 0 → 1.097 | 6.304 → 2.319 | 2.498 → 4 | 8.22 → 4.496 | 4.852 → 6.682 | 10.003 → 6.515 | 7.03 → 9.148 | 11.632 → 8.358 | 8.98 → 11.348 | 13.096 → 10.011 | 12.203 → 14.991 | 15.472 → 12.687 | 13.433 → 16.387 | 16.369 → 13.697 | 14.399 → 17.504 | 17.061 → 14.476 | 15.117 → 18.333 | 17.543 → 15.016 | 15.582 → 18.866 |
| `mos_ff/1.080V/125C` | 3.452 → 0.231 | 0 → 0 | 5.276 → 2.305 | 2.082 → 2.414 | 6.981 → 4.242 | 4.008 → 4.646 | 8.549 → 6.024 | 5.764 → 6.686 | 9.973 → 7.645 | 7.325 → 8.522 | 11.248 → 9.094 | 9.908 → 11.554 | 13.307 → 11.428 | 10.9 → 12.73 | 14.08 → 12.308 | 11.688 → 13.668 | 14.675 → 12.986 | 12.273 → 14.363 | 15.088 → 13.456 | 12.651 → 14.81 |
| `mos_ff/1.200V/-40C` | 5.523 → 1.626 | 0 → 0 | 7.215 → 3.668 | 1.893 → 2.696 | 8.822 → 5.72 | 3.675 → 5.411 | 10.428 → 7.644 | 5.508 → 8.03 | 11.94 → 9.466 | 7.259 → 10.571 | 13.308 → 11.161 | 10.368 → 14.986 | 15.675 → 13.961 | 11.699 → 16.764 | 16.606 → 15.062 | 12.774 → 18.198 | 17.329 → 15.915 | 13.578 → 19.256 | 17.835 → 16.511 | 14.101 → 19.935 |
| `mos_ff/1.200V/27C` | 3.877 → 0.368 | 0 → 0 | 5.569 → 2.465 | 1.809 → 2.663 | 7.206 → 4.446 | 3.705 → 5.183 | 8.817 → 6.352 | 5.459 → 7.645 | 10.295 → 8.12 | 7.099 → 9.894 | 11.63 → 9.716 | 10.1 → 13.752 | 13.964 → 12.381 | 11.271 → 15.258 | 14.851 → 13.395 | 12.255 → 16.453 | 15.539 → 14.178 | 13.017 → 17.342 | 16.02 → 14.724 | 13.513 → 17.915 |
| `mos_ff/1.200V/125C` | 2.611 → 0 | 0 → 0.248 | 4.316 → 1.984 | 1.973 → 2.627 | 5.949 → 3.87 | 3.82 → 4.856 | 7.494 → 5.617 | 5.532 → 6.901 | 8.902 → 7.206 | 7.135 → 8.742 | 10.163 → 8.644 | 9.803 → 11.785 | 12.267 → 10.966 | 10.839 → 12.957 | 13.058 → 11.839 | 11.668 → 13.887 | 13.668 → 12.513 | 12.285 → 14.576 | 14.092 → 12.983 | 12.685 → 15.02 |
| `mos_ff/1.320V/-40C` | 3.578 → 1.903 | 0 → 0 | 4.97 → 3.542 | 1.315 → 1.804 | 6.289 → 5.125 | 2.673 → 3.657 | 7.594 → 6.608 | 3.969 → 5.451 | 8.822 → 8.028 | 5.165 → 7.099 | 9.938 → 9.369 | 7.31 → 10.245 | 11.796 → 11.574 | 8.235 → 11.502 | 12.555 → 12.421 | 8.983 → 12.538 | 13.144 → 13.135 | 9.544 → 13.402 | 13.558 → 13.633 | 9.912 → 13.963 |
| `mos_ff/1.320V/27C` | 2.226 → 0.575 | 0 → 0 | 3.643 → 2.222 | 1.418 → 1.879 | 5.061 → 3.869 | 2.768 → 3.78 | 6.387 → 5.431 | 4.117 → 5.621 | 7.609 → 6.869 | 5.408 → 7.306 | 8.745 → 8.218 | 7.609 → 10.455 | 10.691 → 10.52 | 8.502 → 11.704 | 11.434 → 11.397 | 9.294 → 12.725 | 12.011 → 12.077 | 9.887 → 13.552 | 12.416 → 12.551 | 10.275 → 14.088 |
| `mos_ff/1.320V/125C` | 1.248 → 0 | 0 → 0.376 | 2.777 → 1.796 | 1.563 → 2.501 | 4.24 → 3.484 | 3.164 → 4.503 | 5.598 → 5.095 | 4.651 → 6.453 | 6.853 → 6.608 | 6.008 → 8.223 | 8.033 → 7.967 | 8.418 → 11.251 | 9.959 → 10.217 | 9.371 → 12.441 | 10.689 → 11.088 | 10.137 → 13.395 | 11.254 → 11.76 | 10.709 → 14.104 | 11.649 → 12.227 | 11.083 → 14.565 |
| `mos_sf/1.080V/-40C` | 0.873 → 0 | 0 → 4.933 | 3.037 → 2.542 | 2.509 → 8.119 | 5.068 → 4.922 | 4.856 → 11.123 | 6.944 → 7.129 | 7.018 → 13.91 | 8.652 → 9.135 | 8.994 → 16.483 | 10.195 → 10.941 | 12.328 → 20.827 | 12.695 → 13.861 | 13.635 → 22.553 | 13.635 → 14.966 | 14.699 → 23.936 | 14.365 → 15.819 | 15.491 → 24.987 | 14.874 → 16.412 | 16.004 → 25.668 |
| `mos_sf/1.080V/27C` | 0 → 0 | 0.835 → 6.626 | 2.011 → 2.326 | 3.176 → 9.565 | 3.886 → 4.514 | 5.372 → 12.321 | 5.616 → 6.529 | 7.391 → 14.879 | 7.2 → 8.37 | 9.229 → 17.206 | 8.615 → 10.021 | 12.325 → 21.135 | 10.91 → 12.687 | 13.538 → 22.676 | 11.78 → 13.698 | 14.512 → 23.935 | 12.451 → 14.475 | 15.237 → 24.869 | 12.917 → 15.015 | 15.71 → 25.469 |
| `mos_sf/1.080V/125C` | 0 → 0 | 0.776 → 5.245 | 1.797 → 2.082 | 2.891 → 7.886 | 3.467 → 4.028 | 4.867 → 10.359 | 5.009 → 5.815 | 6.692 → 12.651 | 6.411 → 7.448 | 8.346 → 14.738 | 7.66 → 8.907 | 11.147 → 18.243 | 9.687 → 11.256 | 12.24 → 19.616 | 10.453 → 12.147 | 13.117 → 20.715 | 11.043 → 12.831 | 13.769 → 21.536 | 11.453 → 13.306 | 14.195 → 22.07 |
| `mos_sf/1.200V/-40C` | 0 → 0 | 0.222 → 7.109 | 1.967 → 2.273 | 3.131 → 10.309 | 3.825 → 4.454 | 5.857 → 13.281 | 5.57 → 6.479 | 8.305 → 15.986 | 7.198 → 8.351 | 10.524 → 18.408 | 8.664 → 10.036 | 14.033 → 22.399 | 11.071 → 12.78 | 15.394 → 23.924 | 11.986 → 13.821 | 16.422 → 25.148 | 12.693 → 14.624 | 17.189 → 26.058 | 13.186 → 15.182 | 17.685 → 26.643 |
| `mos_sf/1.200V/27C` | 0 → 0 | 2.313 → 8.218 | 1.862 → 2.155 | 4.811 → 11.044 | 3.623 → 4.17 | 7.131 → 13.66 | 5.276 → 6.057 | 9.214 → 16.047 | 6.786 → 7.781 | 11.059 → 18.197 | 8.142 → 9.325 | 14.102 → 21.751 | 10.356 → 11.84 | 15.248 → 23.129 | 11.189 → 12.788 | 16.169 → 24.233 | 11.832 → 13.519 | 16.853 → 25.048 | 12.28 → 14.026 | 17.296 → 25.569 |
| `mos_sf/1.200V/125C` | 0 → 0 | 2.954 → 6.995 | 1.7 → 1.943 | 4.929 → 9.384 | 3.283 → 3.763 | 6.762 → 11.602 | 4.749 → 5.44 | 8.441 → 13.642 | 6.076 → 6.96 | 9.949 → 15.489 | 7.258 → 8.322 | 12.455 → 18.559 | 9.175 → 10.52 | 13.43 → 19.757 | 9.895 → 11.345 | 14.216 → 20.714 | 10.449 → 11.98 | 14.8 → 21.423 | 10.833 → 12.419 | 15.177 → 21.88 |
| `mos_sf/1.320V/-40C` | 2.263 → 0 | 0 → 3.752 | 3.747 → 1.868 | 2.131 → 6.893 | 5.228 → 3.648 | 4.21 → 9.998 | 6.613 → 5.319 | 6.384 → 12.998 | 7.892 → 6.955 | 8.384 → 15.771 | 9.08 → 8.434 | 12.137 → 20.392 | 11.139 → 10.894 | 13.641 → 22.11 | 11.921 → 11.869 | 14.905 → 23.496 | 12.528 → 12.624 | 15.856 → 24.531 | 12.953 → 13.151 | 16.474 → 25.198 |
| `mos_sf/1.320V/27C` | 0 → 0 | 0.871 → 6.851 | 1.523 → 1.876 | 2.994 → 9.796 | 2.963 → 3.675 | 5.177 → 12.551 | 4.382 → 5.351 | 7.225 → 15.108 | 5.697 → 6.949 | 9.148 → 17.366 | 6.882 → 8.397 | 12.49 → 21.097 | 8.869 → 10.764 | 13.795 → 22.494 | 9.659 → 11.687 | 14.839 → 23.614 | 10.269 → 12.399 | 15.618 → 24.446 | 10.695 → 12.894 | 16.123 → 24.982 |
| `mos_sf/1.320V/125C` | 0 → 0 | 3.793 → 7.956 | 1.553 → 1.833 | 5.82 → 10.28 | 3.062 → 3.564 | 7.698 → 12.424 | 4.454 → 5.158 | 9.418 → 14.384 | 5.721 → 6.623 | 10.974 → 16.154 | 6.872 → 7.942 | 13.511 → 19.078 | 8.77 → 10.064 | 14.489 → 20.21 | 9.482 → 10.863 | 15.272 → 21.115 | 10.03 → 11.485 | 15.853 → 21.788 | 10.411 → 11.917 | 16.229 → 22.22 |
| `mos_fs/1.080V/-40C` | 0 → 0 | 6.539 → 15.945 | 2.27 → 2.621 | 9.148 → 19.147 | 4.388 → 5.081 | 11.56 → 22.119 | 6.347 → 7.365 | 13.767 → 24.86 | 8.137 → 9.449 | 15.753 → 27.341 | 9.741 → 11.327 | 19.048 → 31.47 | 12.342 → 14.359 | 20.323 → 33.08 | 13.333 → 15.511 | 21.345 → 34.369 | 14.099 → 16.398 | 22.104 → 35.329 | 14.631 → 17.011 | 22.592 → 35.944 |
| `mos_fs/1.080V/27C` | 0 → 0 | 6.692 → 15.898 | 2.114 → 2.431 | 9.063 → 18.808 | 4.091 → 4.7 | 11.249 → 21.515 | 5.916 → 6.815 | 13.256 → 24.002 | 7.579 → 8.739 | 15.06 → 26.255 | 9.074 → 10.466 | 18.058 → 29.993 | 11.495 → 13.27 | 19.218 → 31.449 | 12.408 → 14.327 | 20.146 → 32.614 | 13.112 → 15.142 | 20.835 → 33.476 | 13.609 → 15.711 | 21.279 → 34.029 |
| `mos_fs/1.080V/125C` | 0 → 0 | 4.845 → 11.89 | 1.915 → 2.192 | 6.892 → 14.425 | 3.7 → 4.259 | 8.785 → 16.776 | 5.345 → 6.159 | 10.513 → 18.939 | 6.849 → 7.895 | 12.081 → 20.891 | 8.195 → 9.457 | 14.68 → 24.139 | 10.369 → 11.968 | 15.683 → 25.401 | 11.193 → 12.925 | 16.493 → 26.409 | 11.834 → 13.661 | 17.095 → 27.155 | 12.279 → 14.171 | 17.483 → 27.639 |
| `mos_fs/1.200V/-40C` | 0 → 0 | 4.675 → 12.799 | 2.209 → 2.564 | 7.275 → 15.95 | 4.317 → 4.999 | 9.741 → 18.894 | 6.357 → 7.279 | 12.093 → 21.585 | 8.246 → 9.381 | 14.245 → 24.025 | 9.964 → 11.255 | 17.818 → 28.024 | 12.791 → 14.315 | 19.217 → 29.578 | 13.872 → 15.454 | 20.302 → 30.799 | 14.698 → 16.331 | 21.104 → 31.703 | 15.261 → 16.941 | 21.621 → 32.283 |
| `mos_fs/1.200V/27C` | 0 → 0 | 5.337 → 12.804 | 2.146 → 2.385 | 7.702 → 15.591 | 4.178 → 4.632 | 9.913 → 18.178 | 6.075 → 6.709 | 11.961 → 20.551 | 7.816 → 8.608 | 13.817 → 22.684 | 9.386 → 10.313 | 16.877 → 26.206 | 11.9 → 13.037 | 18.055 → 27.564 | 12.846 → 14.07 | 18.997 → 28.649 | 13.578 → 14.867 | 19.695 → 29.451 | 14.087 → 15.411 | 20.146 → 29.967 |
| `mos_fs/1.200V/125C` | 0 → 0 | 4.923 → 10.459 | 1.902 → 2.125 | 6.913 → 12.803 | 3.673 → 4.101 | 8.752 → 14.974 | 5.304 → 5.923 | 10.429 → 16.958 | 6.788 → 7.575 | 11.937 → 18.751 | 8.111 → 9.047 | 14.424 → 21.705 | 10.24 → 11.419 | 15.38 → 22.855 | 11.041 → 12.31 | 16.143 → 23.77 | 11.658 → 12.993 | 16.709 → 24.448 | 12.087 → 13.467 | 17.074 → 24.883 |
| `mos_fs/1.320V/-40C` | 0 → 0 | 4.299 → 10.28 | 1.636 → 1.989 | 6.163 → 12.876 | 3.19 → 3.975 | 7.917 → 15.52 | 4.706 → 5.914 | 9.597 → 17.991 | 6.22 → 7.706 | 11.295 → 20.377 | 7.593 → 9.465 | 14.161 → 24.43 | 9.936 → 12.376 | 15.419 → 26.047 | 10.913 → 13.536 | 16.437 → 27.346 | 11.672 → 14.458 | 17.198 → 28.307 | 12.203 → 15.1 | 17.69 → 28.921 |
| `mos_fs/1.320V/27C` | 0 → 0 | 5.775 → 11.332 | 1.787 → 2.131 | 7.66 → 13.917 | 3.485 → 4.248 | 9.43 → 16.351 | 5.071 → 6.228 | 11.169 → 18.664 | 6.693 → 8.123 | 12.812 → 20.772 | 8.16 → 9.849 | 15.607 → 24.298 | 10.6 → 12.693 | 16.762 → 25.672 | 11.583 → 13.789 | 17.688 → 26.769 | 12.346 → 14.637 | 18.378 → 27.575 | 12.878 → 15.225 | 18.824 → 28.092 |
| `mos_fs/1.320V/125C` | 0 → 0 | 5.988 → 10.374 | 1.793 → 2.109 | 7.874 → 12.62 | 3.581 → 4.084 | 9.661 → 14.702 | 5.236 → 5.919 | 11.303 → 16.616 | 6.748 → 7.598 | 12.806 → 18.34 | 8.142 → 9.101 | 15.312 → 21.196 | 10.406 → 11.528 | 16.281 → 22.301 | 11.261 → 12.443 | 17.056 → 23.182 | 11.92 → 13.145 | 17.63 → 23.834 | 12.377 → 13.632 | 18.001 → 24.253 |

### column-skew leg: the TX rails at D19's slot during the edge, end_alternate

| Corner | VDDIO min (V) | VSS max (V) |
|---|---|---|
| `mos_tt/1.080V/-40C` | 1.0466 → 1.047 | 0.032293 → 0.031158 |
| `mos_tt/1.080V/27C` | 1.047 → 1.0473 | 0.032578 → 0.031437 |
| `mos_tt/1.080V/125C` | 1.0476 → 1.0479 | 0.031948 → 0.030901 |
| `mos_tt/1.200V/-40C` | 1.1539 → 1.1544 | 0.044883 → 0.04334 |
| `mos_tt/1.200V/27C` | 1.1553 → 1.1558 | 0.044136 → 0.042608 |
| `mos_tt/1.200V/125C` | 1.157 → 1.1578 | 0.042077 → 0.040594 |
| `mos_tt/1.320V/-40C` | 1.2606 → 1.2612 | 0.058084 → 0.056326 |
| `mos_tt/1.320V/27C` | 1.2628 → 1.2636 | 0.056202 → 0.054419 |
| `mos_tt/1.320V/125C` | 1.2655 → 1.2667 | 0.052777 → 0.050974 |
| `mos_ss/1.080V/-40C` | 1.0523 → 1.0525 | 0.026029 → 0.025307 |
| `mos_ss/1.080V/27C` | 1.0526 → 1.0529 | 0.026131 → 0.025396 |
| `mos_ss/1.080V/125C` | 1.053 → 1.0533 | 0.025782 → 0.02502 |
| `mos_ss/1.200V/-40C` | 1.1604 → 1.1608 | 0.037219 → 0.035944 |
| `mos_ss/1.200V/27C` | 1.162 → 1.1623 | 0.036275 → 0.035052 |
| `mos_ss/1.200V/125C` | 1.1636 → 1.164 | 0.0345 → 0.03345 |
| `mos_ss/1.320V/-40C` | 1.2675 → 1.268 | 0.049148 → 0.047582 |
| `mos_ss/1.320V/27C` | 1.2702 → 1.2707 | 0.047019 → 0.045539 |
| `mos_ss/1.320V/125C` | 1.273 → 1.2738 | 0.043781 → 0.042426 |
| `mos_ff/1.080V/-40C` | 1.0398 → 1.0403 | 0.04037 → 0.039027 |
| `mos_ff/1.080V/27C` | 1.0403 → 1.0408 | 0.040437 → 0.03906 |
| `mos_ff/1.080V/125C` | 1.0412 → 1.0418 | 0.039268 → 0.037945 |
| `mos_ff/1.200V/-40C` | 1.1461 → 1.147 | 0.054182 → 0.052628 |
| `mos_ff/1.200V/27C` | 1.1476 → 1.1485 | 0.053232 → 0.051614 |
| `mos_ff/1.200V/125C` | 1.1497 → 1.1507 | 0.050684 → 0.04906 |
| `mos_ff/1.320V/-40C` | 1.2525 → 1.2533 | 0.068511 → 0.066688 |
| `mos_ff/1.320V/27C` | 1.2548 → 1.2558 | 0.066594 → 0.064656 |
| `mos_ff/1.320V/125C` | 1.2577 → 1.2591 | 0.062837 → 0.060801 |
| `mos_sf/1.080V/-40C` | 1.0455 → 1.0456 | 0.031331 → 0.030336 |
| `mos_sf/1.080V/27C` | 1.0458 → 1.046 | 0.031442 → 0.030446 |
| `mos_sf/1.080V/125C` | 1.0466 → 1.0467 | 0.030842 → 0.029934 |
| `mos_sf/1.200V/-40C` | 1.152 → 1.1527 | 0.04383 → 0.042446 |
| `mos_sf/1.200V/27C` | 1.1535 → 1.1541 | 0.04289 → 0.041549 |
| `mos_sf/1.200V/125C` | 1.1558 → 1.1563 | 0.040913 → 0.039667 |
| `mos_sf/1.320V/-40C` | 1.258 → 1.259 | 0.056923 → 0.055314 |
| `mos_sf/1.320V/27C` | 1.2605 → 1.2616 | 0.054899 → 0.053325 |
| `mos_sf/1.320V/125C` | 1.2641 → 1.2651 | 0.051587 → 0.050064 |
| `mos_fs/1.080V/-40C` | 1.0483 → 1.0483 | 0.033838 → 0.032587 |
| `mos_fs/1.080V/27C` | 1.0487 → 1.0488 | 0.034015 → 0.032706 |
| `mos_fs/1.080V/125C` | 1.0488 → 1.0493 | 0.033128 → 0.031901 |
| `mos_fs/1.200V/-40C` | 1.1558 → 1.156 | 0.046854 → 0.045105 |
| `mos_fs/1.200V/27C` | 1.1571 → 1.1576 | 0.045912 → 0.04414 |
| `mos_fs/1.200V/125C` | 1.1583 → 1.1593 | 0.043334 → 0.041721 |
| `mos_fs/1.320V/-40C` | 1.2627 → 1.263 | 0.060314 → 0.058331 |
| `mos_fs/1.320V/27C` | 1.2644 → 1.2655 | 0.05821 → 0.05617 |
| `mos_fs/1.320V/125C` | 1.2666 → 1.2682 | 0.054125 → 0.052104 |

### column-skew leg: arrivals, centre_all_rise, relative to that side's earliest lane

| Corner | D0 (ps) | D1 (ps) | D2 (ps) | D3 (ps) | D4 (ps) | D5 (ps) | D6 (ps) | D7 (ps) | D8 (ps) | D9 (ps) | D10 (ps) | D11 (ps) | D12 (ps) | D13 (ps) | D14 (ps) | D15 (ps) | D16 (ps) | D17 (ps) | D18 (ps) | D19 (ps) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/1.080V/-40C` | 3.105 → 3.929 | 3.048 → 3.856 | 2.932 → 3.71 | 2.76 → 3.491 | 2.531 → 3.199 | 2.245 → 2.837 | 1.904 → 2.403 | 1.508 → 1.899 | 1.058 → 1.332 | 0.555 → 0.698 | 0 → 0 | 0 → 0 | 0.555 → 0.698 | 1.058 → 1.332 | 1.508 → 1.899 | 1.904 → 2.403 | 2.245 → 2.837 | 2.531 → 3.199 | 2.76 → 3.491 | 2.932 → 3.71 |
| `mos_tt/1.080V/27C` | 2.924 → 3.656 | 2.87 → 3.588 | 2.761 → 3.453 | 2.599 → 3.25 | 2.383 → 2.981 | 2.114 → 2.645 | 1.793 → 2.244 | 1.42 → 1.777 | 0.996 → 1.247 | 0.522 → 0.654 | 0 → 0 | 0 → 0 | 0.522 → 0.654 | 0.996 → 1.247 | 1.42 → 1.777 | 1.793 → 2.244 | 2.114 → 2.645 | 2.383 → 2.981 | 2.599 → 3.25 | 2.761 → 3.453 |
| `mos_tt/1.080V/125C` | 2.589 → 3.217 | 2.541 → 3.157 | 2.446 → 3.036 | 2.302 → 2.857 | 2.112 → 2.62 | 1.874 → 2.325 | 1.589 → 1.973 | 1.259 → 1.563 | 0.883 → 1.098 | 0.463 → 0.576 | 0 → 0 | 0 → 0 | 0.463 → 0.576 | 0.883 → 1.098 | 1.259 → 1.563 | 1.589 → 1.973 | 1.874 → 2.325 | 2.112 → 2.62 | 2.302 → 2.857 | 2.446 → 3.036 |
| `mos_tt/1.200V/-40C` | 2.964 → 3.782 | 2.907 → 3.71 | 2.797 → 3.567 | 2.631 → 3.352 | 2.412 → 3.071 | 2.138 → 2.722 | 1.812 → 2.307 | 1.434 → 1.825 | 1.005 → 1.279 | 0.527 → 0.67 | 0 → 0 | 0 → 0 | 0.527 → 0.67 | 1.005 → 1.279 | 1.434 → 1.825 | 1.812 → 2.307 | 2.138 → 2.722 | 2.412 → 3.071 | 2.631 → 3.352 | 2.797 → 3.567 |
| `mos_tt/1.200V/27C` | 2.901 → 3.575 | 2.846 → 3.508 | 2.738 → 3.375 | 2.576 → 3.176 | 2.36 → 2.911 | 2.092 → 2.581 | 1.771 → 2.187 | 1.399 → 1.73 | 0.977 → 1.211 | 0.505 → 0.632 | 0 → 0 | 0 → 0 | 0.505 → 0.632 | 0.977 → 1.211 | 1.399 → 1.73 | 1.771 → 2.187 | 2.092 → 2.581 | 2.36 → 2.911 | 2.576 → 3.176 | 2.738 → 3.375 |
| `mos_tt/1.200V/125C` | 2.563 → 3.144 | 2.516 → 3.086 | 2.421 → 2.969 | 2.279 → 2.794 | 2.09 → 2.562 | 1.855 → 2.273 | 1.573 → 1.928 | 1.246 → 1.527 | 0.875 → 1.072 | 0.459 → 0.562 | 0 → 0 | 0 → 0 | 0.459 → 0.562 | 0.875 → 1.072 | 1.246 → 1.527 | 1.573 → 1.928 | 1.855 → 2.273 | 2.09 → 2.562 | 2.279 → 2.794 | 2.421 → 2.969 |
| `mos_tt/1.320V/-40C` | 2.332 → 3.14 | 2.288 → 3.079 | 2.201 → 2.957 | 2.071 → 2.774 | 1.898 → 2.532 | 1.683 → 2.231 | 1.426 → 1.871 | 1.128 → 1.456 | 0.791 → 1.02 | 0.414 → 0.534 | 0 → 0 | 0 → 0 | 0.414 → 0.534 | 0.791 → 1.02 | 1.128 → 1.456 | 1.426 → 1.871 | 1.683 → 2.231 | 1.898 → 2.532 | 2.071 → 2.774 | 2.201 → 2.957 |
| `mos_tt/1.320V/27C` | 2.461 → 3.226 | 2.415 → 3.164 | 2.323 → 3.041 | 2.186 → 2.855 | 2.003 → 2.609 | 1.776 → 2.302 | 1.505 → 1.936 | 1.189 → 1.511 | 0.832 → 1.057 | 0.432 → 0.554 | 0 → 0 | 0 → 0 | 0.432 → 0.554 | 0.832 → 1.057 | 1.189 → 1.511 | 1.505 → 1.936 | 1.776 → 2.302 | 2.003 → 2.609 | 2.186 → 2.855 | 2.323 → 3.041 |
| `mos_tt/1.320V/125C` | 2.413 → 3.059 | 2.366 → 3.002 | 2.273 → 2.887 | 2.133 → 2.716 | 1.946 → 2.488 | 1.714 → 2.203 | 1.453 → 1.864 | 1.151 → 1.47 | 0.808 → 1.024 | 0.424 → 0.537 | 0 → 0 | 0 → 0 | 0.424 → 0.537 | 0.808 → 1.024 | 1.151 → 1.47 | 1.453 → 1.864 | 1.714 → 2.203 | 1.946 → 2.488 | 2.133 → 2.716 | 2.273 → 2.887 |
| `mos_ss/1.080V/-40C` | 3.464 → 4.424 | 3.399 → 4.341 | 3.27 → 4.175 | 3.076 → 3.927 | 2.819 → 3.601 | 2.498 → 3.195 | 2.119 → 2.71 | 1.679 → 2.147 | 1.178 → 1.507 | 0.618 → 0.791 | 0 → 0 | 0 → 0 | 0.618 → 0.791 | 1.178 → 1.507 | 1.679 → 2.147 | 2.119 → 2.71 | 2.498 → 3.195 | 2.819 → 3.601 | 3.076 → 3.927 | 3.27 → 4.175 |
| `mos_ss/1.080V/27C` | 3.256 → 4.149 | 3.195 → 4.073 | 3.073 → 3.919 | 2.893 → 3.689 | 2.654 → 3.384 | 2.356 → 3.003 | 1.999 → 2.548 | 1.584 → 2.019 | 1.112 → 1.417 | 0.583 → 0.744 | 0 → 0 | 0 → 0 | 0.583 → 0.744 | 1.112 → 1.417 | 1.584 → 2.019 | 1.999 → 2.548 | 2.356 → 3.003 | 2.654 → 3.384 | 2.893 → 3.689 | 3.073 → 3.919 |
| `mos_ss/1.080V/125C` | 2.896 → 3.638 | 2.842 → 3.57 | 2.735 → 3.435 | 2.574 → 3.233 | 2.359 → 2.963 | 2.091 → 2.627 | 1.771 → 2.229 | 1.399 → 1.766 | 0.982 → 1.24 | 0.516 → 0.651 | 0 → 0 | 0 → 0 | 0.516 → 0.651 | 0.982 → 1.24 | 1.399 → 1.766 | 1.771 → 2.229 | 2.091 → 2.627 | 2.359 → 2.963 | 2.574 → 3.233 | 2.735 → 3.435 |
| `mos_ss/1.200V/-40C` | 3.278 → 4.041 | 3.217 → 3.966 | 3.096 → 3.815 | 2.915 → 3.59 | 2.674 → 3.291 | 2.373 → 2.919 | 2.015 → 2.474 | 1.595 → 1.959 | 1.118 → 1.373 | 0.586 → 0.72 | 0 → 0 | 0 → 0 | 0.586 → 0.72 | 1.118 → 1.373 | 1.595 → 1.959 | 2.015 → 2.474 | 2.373 → 2.919 | 2.674 → 3.291 | 2.915 → 3.59 | 3.096 → 3.815 |
| `mos_ss/1.200V/27C` | 3.026 → 3.737 | 2.97 → 3.667 | 2.858 → 3.529 | 2.691 → 3.322 | 2.468 → 3.046 | 2.189 → 2.702 | 1.856 → 2.292 | 1.47 → 1.815 | 1.031 → 1.274 | 0.541 → 0.668 | 0 → 0 | 0 → 0 | 0.541 → 0.668 | 1.031 → 1.274 | 1.47 → 1.815 | 1.856 → 2.292 | 2.189 → 2.702 | 2.468 → 3.046 | 2.691 → 3.322 | 2.858 → 3.529 |
| `mos_ss/1.200V/125C` | 2.654 → 3.279 | 2.605 → 3.218 | 2.507 → 3.096 | 2.36 → 2.914 | 2.164 → 2.672 | 1.921 → 2.37 | 1.629 → 2.009 | 1.291 → 1.59 | 0.906 → 1.116 | 0.475 → 0.585 | 0 → 0 | 0 → 0 | 0.475 → 0.585 | 0.906 → 1.116 | 1.291 → 1.59 | 1.629 → 2.009 | 1.921 → 2.37 | 2.164 → 2.672 | 2.36 → 2.914 | 2.507 → 3.096 |
| `mos_ss/1.320V/-40C` | 2.897 → 3.794 | 2.84 → 3.72 | 2.727 → 3.574 | 2.556 → 3.355 | 2.33 → 3.064 | 2.049 → 2.714 | 1.714 → 2.3 | 1.355 → 1.82 | 0.949 → 1.275 | 0.498 → 0.668 | 0 → 0 | 0 → 0 | 0.498 → 0.668 | 0.949 → 1.275 | 1.355 → 1.82 | 1.714 → 2.3 | 2.049 → 2.714 | 2.33 → 3.064 | 2.556 → 3.355 | 2.727 → 3.574 |
| `mos_ss/1.320V/27C` | 2.966 → 3.65 | 2.911 → 3.582 | 2.8 → 3.446 | 2.635 → 3.243 | 2.415 → 2.973 | 2.141 → 2.637 | 1.815 → 2.236 | 1.436 → 1.77 | 1.005 → 1.242 | 0.525 → 0.651 | 0 → 0 | 0 → 0 | 0.525 → 0.651 | 1.005 → 1.242 | 1.436 → 1.77 | 1.815 → 2.236 | 2.141 → 2.637 | 2.415 → 2.973 | 2.635 → 3.243 | 2.8 → 3.446 |
| `mos_ss/1.320V/125C` | 2.631 → 3.214 | 2.582 → 3.154 | 2.485 → 3.034 | 2.339 → 2.855 | 2.145 → 2.616 | 1.904 → 2.319 | 1.615 → 1.966 | 1.279 → 1.557 | 0.898 → 1.093 | 0.471 → 0.573 | 0 → 0 | 0 → 0 | 0.471 → 0.573 | 0.898 → 1.093 | 1.279 → 1.557 | 1.615 → 1.966 | 1.904 → 2.319 | 2.145 → 2.616 | 2.339 → 2.855 | 2.485 → 3.034 |
| `mos_ff/1.080V/-40C` | 2.927 → 3.68 | 2.872 → 3.611 | 2.763 → 3.474 | 2.6 → 3.268 | 2.383 → 2.994 | 2.113 → 2.653 | 1.79 → 2.248 | 1.417 → 1.779 | 0.993 → 1.247 | 0.52 → 0.653 | 0 → 0 | 0 → 0 | 0.52 → 0.653 | 0.993 → 1.247 | 1.417 → 1.779 | 1.79 → 2.248 | 2.113 → 2.653 | 2.383 → 2.994 | 2.6 → 3.268 | 2.763 → 3.474 |
| `mos_ff/1.080V/27C` | 2.781 → 3.451 | 2.729 → 3.386 | 2.626 → 3.258 | 2.471 → 3.066 | 2.265 → 2.81 | 2.009 → 2.493 | 1.703 → 2.113 | 1.349 → 1.673 | 0.946 → 1.173 | 0.496 → 0.615 | 0 → 0 | 0 → 0 | 0.496 → 0.615 | 0.946 → 1.173 | 1.349 → 1.673 | 1.703 → 2.113 | 2.009 → 2.493 | 2.265 → 2.81 | 2.471 → 3.066 | 2.626 → 3.258 |
| `mos_ff/1.080V/125C` | 2.463 → 3.045 | 2.417 → 2.988 | 2.326 → 2.875 | 2.189 → 2.706 | 2.007 → 2.481 | 1.78 → 2.201 | 1.51 → 1.866 | 1.196 → 1.476 | 0.839 → 1.034 | 0.44 → 0.542 | 0 → 0 | 0 → 0 | 0.44 → 0.542 | 0.839 → 1.034 | 1.196 → 1.476 | 1.51 → 1.866 | 1.78 → 2.201 | 2.007 → 2.481 | 2.189 → 2.706 | 2.326 → 2.875 |
| `mos_ff/1.200V/-40C` | 2.397 → 3.194 | 2.353 → 3.132 | 2.263 → 3.009 | 2.129 → 2.824 | 1.952 → 2.58 | 1.73 → 2.275 | 1.466 → 1.912 | 1.16 → 1.497 | 0.813 → 1.049 | 0.426 → 0.549 | 0 → 0 | 0 → 0 | 0.426 → 0.549 | 0.813 → 1.049 | 1.16 → 1.497 | 1.466 → 1.912 | 1.73 → 2.275 | 1.952 → 2.58 | 2.129 → 2.824 | 2.263 → 3.009 |
| `mos_ff/1.200V/27C` | 2.37 → 3.171 | 2.326 → 3.112 | 2.237 → 2.994 | 2.105 → 2.817 | 1.93 → 2.582 | 1.711 → 2.289 | 1.451 → 1.94 | 1.148 → 1.535 | 0.805 → 1.076 | 0.422 → 0.564 | 0 → 0 | 0 → 0 | 0.422 → 0.564 | 0.805 → 1.076 | 1.148 → 1.535 | 1.451 → 1.94 | 1.711 → 2.289 | 1.93 → 2.582 | 2.105 → 2.817 | 2.237 → 2.994 |
| `mos_ff/1.200V/125C` | 2.333 → 2.942 | 2.288 → 2.887 | 2.198 → 2.776 | 2.063 → 2.609 | 1.884 → 2.388 | 1.669 → 2.113 | 1.415 → 1.79 | 1.12 → 1.417 | 0.786 → 0.994 | 0.412 → 0.521 | 0 → 0 | 0 → 0 | 0.412 → 0.521 | 0.786 → 0.994 | 1.12 → 1.417 | 1.415 → 1.79 | 1.669 → 2.113 | 1.884 → 2.388 | 2.063 → 2.609 | 2.198 → 2.776 |
| `mos_ff/1.320V/-40C` | 1.972 → 2.576 | 1.935 → 2.527 | 1.862 → 2.429 | 1.752 → 2.282 | 1.605 → 2.087 | 1.423 → 1.845 | 1.206 → 1.556 | 0.954 → 1.221 | 0.669 → 0.842 | 0.351 → 0.435 | 0 → 0 | 0 → 0 | 0.351 → 0.435 | 0.669 → 0.842 | 0.954 → 1.221 | 1.206 → 1.556 | 1.423 → 1.845 | 1.605 → 2.087 | 1.752 → 2.282 | 1.862 → 2.429 |
| `mos_ff/1.320V/27C` | 2.045 → 2.587 | 2.005 → 2.535 | 1.926 → 2.432 | 1.808 → 2.279 | 1.651 → 2.081 | 1.455 → 1.845 | 1.222 → 1.563 | 0.952 → 1.237 | 0.665 → 0.866 | 0.349 → 0.454 | 0 → 0 | 0 → 0 | 0.349 → 0.454 | 0.665 → 0.866 | 0.952 → 1.237 | 1.222 → 1.563 | 1.455 → 1.845 | 1.651 → 2.081 | 1.808 → 2.279 | 1.926 → 2.432 |
| `mos_ff/1.320V/125C` | 2.138 → 2.676 | 2.097 → 2.626 | 2.017 → 2.526 | 1.898 → 2.377 | 1.739 → 2.179 | 1.54 → 1.933 | 1.304 → 1.639 | 1.029 → 1.297 | 0.718 → 0.91 | 0.37 → 0.477 | 0 → 0 | 0 → 0 | 0.37 → 0.477 | 0.718 → 0.91 | 1.029 → 1.297 | 1.304 → 1.639 | 1.54 → 1.933 | 1.739 → 2.179 | 1.898 → 2.377 | 2.017 → 2.526 |
| `mos_sf/1.080V/-40C` | 2.829 → 3.611 | 2.776 → 3.544 | 2.67 → 3.41 | 2.512 → 3.209 | 2.303 → 2.942 | 2.043 → 2.61 | 1.732 → 2.213 | 1.371 → 1.752 | 0.962 → 1.229 | 0.504 → 0.645 | 0 → 0 | 0 → 0 | 0.504 → 0.645 | 0.962 → 1.229 | 1.371 → 1.752 | 1.732 → 2.213 | 2.043 → 2.61 | 2.303 → 2.942 | 2.512 → 3.209 | 2.67 → 3.41 |
| `mos_sf/1.080V/27C` | 2.683 → 3.377 | 2.634 → 3.314 | 2.534 → 3.188 | 2.385 → 2.999 | 2.188 → 2.748 | 1.941 → 2.436 | 1.646 → 2.062 | 1.304 → 1.633 | 0.915 → 1.146 | 0.48 → 0.601 | 0 → 0 | 0 → 0 | 0.48 → 0.601 | 0.915 → 1.146 | 1.304 → 1.633 | 1.646 → 2.062 | 1.941 → 2.436 | 2.188 → 2.748 | 2.385 → 2.999 | 2.534 → 3.188 |
| `mos_sf/1.080V/125C` | 2.403 → 3.007 | 2.358 → 2.951 | 2.269 → 2.84 | 2.137 → 2.673 | 1.96 → 2.45 | 1.739 → 2.174 | 1.476 → 1.843 | 1.17 → 1.458 | 0.821 → 1.02 | 0.431 → 0.535 | 0 → 0 | 0 → 0 | 0.431 → 0.535 | 0.821 → 1.02 | 1.17 → 1.458 | 1.476 → 1.843 | 1.739 → 2.174 | 1.96 → 2.45 | 2.137 → 2.673 | 2.269 → 2.84 |
| `mos_sf/1.200V/-40C` | 2.648 → 3.379 | 2.597 → 3.315 | 2.497 → 3.188 | 2.347 → 2.997 | 2.148 → 2.743 | 1.9 → 2.427 | 1.604 → 2.05 | 1.261 → 1.613 | 0.877 → 1.131 | 0.459 → 0.592 | 0 → 0 | 0 → 0 | 0.459 → 0.592 | 0.877 → 1.131 | 1.261 → 1.613 | 1.604 → 2.05 | 1.9 → 2.427 | 2.148 → 2.743 | 2.347 → 2.997 | 2.497 → 3.188 |
| `mos_sf/1.200V/27C` | 2.574 → 3.217 | 2.526 → 3.157 | 2.43 → 3.037 | 2.286 → 2.858 | 2.096 → 2.62 | 1.859 → 2.323 | 1.576 → 1.969 | 1.247 → 1.559 | 0.875 → 1.093 | 0.459 → 0.573 | 0 → 0 | 0 → 0 | 0.459 → 0.573 | 0.875 → 1.093 | 1.247 → 1.559 | 1.576 → 1.969 | 1.859 → 2.323 | 2.096 → 2.62 | 2.286 → 2.858 | 2.43 → 3.037 |
| `mos_sf/1.200V/125C` | 2.336 → 2.901 | 2.292 → 2.847 | 2.206 → 2.738 | 2.076 → 2.576 | 1.904 → 2.36 | 1.689 → 2.092 | 1.433 → 1.774 | 1.135 → 1.405 | 0.796 → 0.986 | 0.417 → 0.517 | 0 → 0 | 0 → 0 | 0.417 → 0.517 | 0.796 → 0.986 | 1.135 → 1.405 | 1.433 → 1.774 | 1.689 → 2.092 | 1.904 → 2.36 | 2.076 → 2.576 | 2.206 → 2.738 |
| `mos_sf/1.320V/-40C` | 2.107 → 2.871 | 2.066 → 2.817 | 1.983 → 2.71 | 1.859 → 2.549 | 1.7 → 2.336 | 1.507 → 2.071 | 1.277 → 1.755 | 1.01 → 1.388 | 0.707 → 0.973 | 0.37 → 0.51 | 0 → 0 | 0 → 0 | 0.37 → 0.51 | 0.707 → 0.973 | 1.01 → 1.388 | 1.277 → 1.755 | 1.507 → 2.071 | 1.7 → 2.336 | 1.859 → 2.549 | 1.983 → 2.71 |
| `mos_sf/1.320V/27C` | 2.182 → 2.905 | 2.141 → 2.851 | 2.06 → 2.742 | 1.938 → 2.579 | 1.776 → 2.362 | 1.575 → 2.092 | 1.335 → 1.771 | 1.056 → 1.398 | 0.741 → 0.975 | 0.388 → 0.503 | 0 → 0 | 0 → 0 | 0.388 → 0.503 | 0.741 → 0.975 | 1.056 → 1.398 | 1.335 → 1.771 | 1.575 → 2.092 | 1.776 → 2.362 | 1.938 → 2.579 | 2.06 → 2.742 |
| `mos_sf/1.320V/125C` | 2.21 → 2.784 | 2.168 → 2.732 | 2.085 → 2.628 | 1.96 → 2.472 | 1.795 → 2.265 | 1.588 → 2.007 | 1.342 → 1.7 | 1.056 → 1.343 | 0.73 → 0.937 | 0.382 → 0.486 | 0 → 0 | 0 → 0 | 0.382 → 0.486 | 0.73 → 0.937 | 1.056 → 1.343 | 1.342 → 1.7 | 1.588 → 2.007 | 1.795 → 2.265 | 1.96 → 2.472 | 2.085 → 2.628 |
| `mos_fs/1.080V/-40C` | 3.353 → 4.213 | 3.291 → 4.134 | 3.168 → 3.977 | 2.983 → 3.742 | 2.737 → 3.431 | 2.43 → 3.044 | 2.062 → 2.582 | 1.633 → 2.045 | 1.146 → 1.435 | 0.601 → 0.753 | 0 → 0 | 0 → 0 | 0.601 → 0.753 | 1.146 → 1.435 | 1.633 → 2.045 | 2.062 → 2.582 | 2.43 → 3.044 | 2.737 → 3.431 | 2.983 → 3.742 | 3.168 → 3.977 |
| `mos_fs/1.080V/27C` | 3.126 → 3.907 | 3.068 → 3.835 | 2.953 → 3.69 | 2.78 → 3.474 | 2.55 → 3.186 | 2.263 → 2.828 | 1.919 → 2.399 | 1.52 → 1.901 | 1.067 → 1.335 | 0.56 → 0.701 | 0 → 0 | 0 → 0 | 0.56 → 0.701 | 1.067 → 1.335 | 1.52 → 1.901 | 1.919 → 2.399 | 2.263 → 2.828 | 2.55 → 3.186 | 2.78 → 3.474 | 2.953 → 3.69 |
| `mos_fs/1.080V/125C` | 2.754 → 3.443 | 2.703 → 3.379 | 2.602 → 3.251 | 2.45 → 3.059 | 2.247 → 2.805 | 1.995 → 2.487 | 1.693 → 2.106 | 1.341 → 1.664 | 0.942 → 1.168 | 0.494 → 0.613 | 0 → 0 | 0 → 0 | 0.494 → 0.613 | 0.942 → 1.168 | 1.341 → 1.664 | 1.693 → 2.106 | 1.995 → 2.487 | 2.247 → 2.805 | 2.45 → 3.059 | 2.602 → 3.251 |
| `mos_fs/1.200V/-40C` | 3.391 → 4.232 | 3.327 → 4.153 | 3.201 → 3.995 | 3.012 → 3.758 | 2.76 → 3.444 | 2.448 → 3.054 | 2.074 → 2.588 | 1.642 → 2.048 | 1.151 → 1.435 | 0.603 → 0.752 | 0 → 0 | 0 → 0 | 0.603 → 0.752 | 1.151 → 1.435 | 1.642 → 2.048 | 2.074 → 2.588 | 2.448 → 3.054 | 2.76 → 3.444 | 3.012 → 3.758 | 3.201 → 3.995 |
| `mos_fs/1.200V/27C` | 3.242 → 3.898 | 3.182 → 3.825 | 3.062 → 3.68 | 2.881 → 3.463 | 2.641 → 3.175 | 2.343 → 2.816 | 1.986 → 2.388 | 1.572 → 1.891 | 1.101 → 1.326 | 0.575 → 0.695 | 0 → 0 | 0 → 0 | 0.575 → 0.695 | 1.101 → 1.326 | 1.572 → 1.891 | 1.986 → 2.388 | 2.343 → 2.816 | 2.641 → 3.175 | 2.881 → 3.463 | 3.062 → 3.68 |
| `mos_fs/1.200V/125C` | 2.758 → 3.352 | 2.707 → 3.29 | 2.605 → 3.166 | 2.452 → 2.98 | 2.249 → 2.734 | 1.996 → 2.426 | 1.694 → 2.059 | 1.342 → 1.632 | 0.942 → 1.146 | 0.495 → 0.601 | 0 → 0 | 0 → 0 | 0.495 → 0.601 | 0.942 → 1.146 | 1.342 → 1.632 | 1.694 → 2.059 | 1.996 → 2.426 | 2.249 → 2.734 | 2.452 → 2.98 | 2.605 → 3.166 |
| `mos_fs/1.320V/-40C` | 2.622 → 3.495 | 2.571 → 3.425 | 2.471 → 3.287 | 2.321 → 3.079 | 2.121 → 2.804 | 1.873 → 2.46 | 1.577 → 2.078 | 1.233 → 1.645 | 0.843 → 1.153 | 0.436 → 0.604 | 0 → 0 | 0 → 0 | 0.436 → 0.604 | 0.843 → 1.153 | 1.233 → 1.645 | 1.577 → 2.078 | 1.873 → 2.46 | 2.121 → 2.804 | 2.321 → 3.079 | 2.471 → 3.287 |
| `mos_fs/1.320V/27C` | 2.768 → 3.661 | 2.716 → 3.591 | 2.611 → 3.452 | 2.454 → 3.244 | 2.245 → 2.968 | 1.984 → 2.624 | 1.673 → 2.213 | 1.312 → 1.737 | 0.902 → 1.195 | 0.455 → 0.623 | 0 → 0 | 0 → 0 | 0.455 → 0.623 | 0.902 → 1.195 | 1.312 → 1.737 | 1.673 → 2.213 | 1.984 → 2.624 | 2.245 → 2.968 | 2.454 → 3.244 | 2.611 → 3.452 |
| `mos_fs/1.320V/125C` | 2.724 → 3.345 | 2.672 → 3.283 | 2.569 → 3.159 | 2.414 → 2.974 | 2.209 → 2.727 | 1.952 → 2.42 | 1.646 → 2.052 | 1.29 → 1.626 | 0.891 → 1.141 | 0.468 → 0.598 | 0 → 0 | 0 → 0 | 0.468 → 0.598 | 0.891 → 1.141 | 1.29 → 1.626 | 1.646 → 2.052 | 1.952 → 2.42 | 2.209 → 2.727 | 2.414 → 2.974 | 2.569 → 3.159 |

### column-skew leg: the TX rails at D19's slot during the edge, centre_all_rise

| Corner | VDDIO min (V) | VSS max (V) |
|---|---|---|
| `mos_tt/1.080V/-40C` | 1.0638 → 1.063 | 0.0028645 → 0.0028861 |
| `mos_tt/1.080V/27C` | 1.0642 → 1.0634 | 0.0029312 → 0.0029355 |
| `mos_tt/1.080V/125C` | 1.0647 → 1.0639 | 0.0029098 → 0.0029033 |
| `mos_tt/1.200V/-40C` | 1.1771 → 1.1764 | 0.0043538 → 0.0043343 |
| `mos_tt/1.200V/27C` | 1.1782 → 1.1775 | 0.0043498 → 0.004322 |
| `mos_tt/1.200V/125C` | 1.1796 → 1.1788 | 0.0042285 → 0.0041917 |
| `mos_tt/1.320V/-40C` | 1.2899 → 1.2894 | 0.0062253 → 0.0061456 |
| `mos_tt/1.320V/27C` | 1.2917 → 1.2911 | 0.0061344 → 0.0060316 |
| `mos_tt/1.320V/125C` | 1.294 → 1.2933 | 0.0058778 → 0.0057521 |
| `mos_ss/1.080V/-40C` | 1.0666 → 1.066 | 0.0022983 → 0.002331 |
| `mos_ss/1.080V/27C` | 1.067 → 1.0663 | 0.0022984 → 0.0023336 |
| `mos_ss/1.080V/125C` | 1.0673 → 1.0666 | 0.0022428 → 0.0022649 |
| `mos_ss/1.200V/-40C` | 1.1806 → 1.1799 | 0.0035621 → 0.0035673 |
| `mos_ss/1.200V/27C` | 1.1817 → 1.1809 | 0.0034891 → 0.0034921 |
| `mos_ss/1.200V/125C` | 1.1828 → 1.182 | 0.0033587 → 0.0033344 |
| `mos_ss/1.320V/-40C` | 1.2936 → 1.2931 | 0.0052056 → 0.0051295 |
| `mos_ss/1.320V/27C` | 1.2955 → 1.2949 | 0.0050267 → 0.004948 |
| `mos_ss/1.320V/125C` | 1.2977 → 1.2969 | 0.0047619 → 0.0046652 |
| `mos_ff/1.080V/-40C` | 1.0601 → 1.0593 | 0.0036337 → 0.0036153 |
| `mos_ff/1.080V/27C` | 1.0606 → 1.0599 | 0.0036831 → 0.0036706 |
| `mos_ff/1.080V/125C` | 1.0615 → 1.0607 | 0.0036881 → 0.0036602 |
| `mos_ff/1.200V/-40C` | 1.1727 → 1.1722 | 0.0053895 → 0.0052893 |
| `mos_ff/1.200V/27C` | 1.174 → 1.1733 | 0.0053544 → 0.0052735 |
| `mos_ff/1.200V/125C` | 1.1757 → 1.175 | 0.005244 → 0.0051466 |
| `mos_ff/1.320V/-40C` | 1.2855 → 1.285 | 0.007565 → 0.007313 |
| `mos_ff/1.320V/27C` | 1.2872 → 1.2867 | 0.0074309 → 0.0071697 |
| `mos_ff/1.320V/125C` | 1.2897 → 1.289 | 0.00708 → 0.0068969 |
| `mos_sf/1.080V/-40C` | 1.0629 → 1.0621 | 0.0026669 → 0.0026908 |
| `mos_sf/1.080V/27C` | 1.0633 → 1.0625 | 0.0027191 → 0.0027507 |
| `mos_sf/1.080V/125C` | 1.0639 → 1.0631 | 0.0027356 → 0.0027588 |
| `mos_sf/1.200V/-40C` | 1.1761 → 1.1753 | 0.0041689 → 0.0041331 |
| `mos_sf/1.200V/27C` | 1.1771 → 1.1763 | 0.0041747 → 0.0041381 |
| `mos_sf/1.200V/125C` | 1.1786 → 1.1777 | 0.0040795 → 0.0040577 |
| `mos_sf/1.320V/-40C` | 1.2886 → 1.288 | 0.0060961 → 0.0059511 |
| `mos_sf/1.320V/27C` | 1.2904 → 1.2897 | 0.0060012 → 0.0058806 |
| `mos_sf/1.320V/125C` | 1.2928 → 1.292 | 0.0057291 → 0.0056526 |
| `mos_fs/1.080V/-40C` | 1.0647 → 1.064 | 0.0030757 → 0.003094 |
| `mos_fs/1.080V/27C` | 1.0652 → 1.0645 | 0.003087 → 0.0030944 |
| `mos_fs/1.080V/125C` | 1.0656 → 1.0649 | 0.0030087 → 0.0030055 |
| `mos_fs/1.200V/-40C` | 1.178 → 1.1775 | 0.0045525 → 0.0045203 |
| `mos_fs/1.200V/27C` | 1.1793 → 1.1787 | 0.0045065 → 0.0044534 |
| `mos_fs/1.200V/125C` | 1.1807 → 1.1799 | 0.0043088 → 0.0042591 |
| `mos_fs/1.320V/-40C` | 1.2911 → 1.2907 | 0.0064407 → 0.0062879 |
| `mos_fs/1.320V/27C` | 1.293 → 1.2925 | 0.0062657 → 0.0060957 |
| `mos_fs/1.320V/125C` | 1.2952 → 1.2946 | 0.0059069 → 0.0057607 |

### column-skew leg: arrivals, centre_all_fall, relative to that side's earliest lane

| Corner | D0 (ps) | D1 (ps) | D2 (ps) | D3 (ps) | D4 (ps) | D5 (ps) | D6 (ps) | D7 (ps) | D8 (ps) | D9 (ps) | D10 (ps) | D11 (ps) | D12 (ps) | D13 (ps) | D14 (ps) | D15 (ps) | D16 (ps) | D17 (ps) | D18 (ps) | D19 (ps) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/1.080V/-40C` | 4.066 → 4.582 | 3.992 → 4.497 | 3.844 → 4.328 | 3.622 → 4.074 | 3.326 → 3.737 | 2.95 → 3.317 | 2.501 → 2.815 | 1.98 → 2.23 | 1.389 → 1.564 | 0.728 → 0.82 | 0 → 0 | 0 → 0 | 0.728 → 0.82 | 1.389 → 1.564 | 1.98 → 2.23 | 2.501 → 2.815 | 2.95 → 3.317 | 3.326 → 3.737 | 3.622 → 4.074 | 3.844 → 4.328 |
| `mos_tt/1.080V/27C` | 3.782 → 4.253 | 3.711 → 4.174 | 3.571 → 4.017 | 3.361 → 3.78 | 3.082 → 3.466 | 2.734 → 3.075 | 2.319 → 2.608 | 1.836 → 2.065 | 1.288 → 1.449 | 0.676 → 0.76 | 0 → 0 | 0 → 0 | 0.676 → 0.76 | 1.288 → 1.449 | 1.836 → 2.065 | 2.319 → 2.608 | 2.734 → 3.075 | 3.082 → 3.466 | 3.361 → 3.78 | 3.571 → 4.017 |
| `mos_tt/1.080V/125C` | 3.437 → 3.889 | 3.374 → 3.817 | 3.247 → 3.674 | 3.057 → 3.458 | 2.804 → 3.172 | 2.489 → 2.815 | 2.111 → 2.388 | 1.673 → 1.892 | 1.175 → 1.328 | 0.616 → 0.697 | 0 → 0 | 0 → 0 | 0.616 → 0.697 | 1.175 → 1.328 | 1.673 → 1.892 | 2.111 → 2.388 | 2.489 → 2.815 | 2.804 → 3.172 | 3.057 → 3.458 | 3.247 → 3.674 |
| `mos_tt/1.200V/-40C` | 4.58 → 4.793 | 4.493 → 4.706 | 4.321 → 4.532 | 4.064 → 4.266 | 3.721 → 3.91 | 3.295 → 3.468 | 2.786 → 2.939 | 2.196 → 2.326 | 1.525 → 1.631 | 0.798 → 0.855 | 0 → 0 | 0 → 0 | 0.798 → 0.855 | 1.525 → 1.631 | 2.196 → 2.326 | 2.786 → 2.939 | 3.295 → 3.468 | 3.721 → 3.91 | 4.064 → 4.266 | 4.321 → 4.532 |
| `mos_tt/1.200V/27C` | 4.077 → 4.242 | 4.001 → 4.163 | 3.85 → 4.007 | 3.625 → 3.772 | 3.324 → 3.46 | 2.95 → 3.071 | 2.502 → 2.607 | 1.982 → 2.067 | 1.391 → 1.454 | 0.73 → 0.768 | 0 → 0 | 0 → 0 | 0.73 → 0.768 | 1.391 → 1.454 | 1.982 → 2.067 | 2.502 → 2.607 | 2.95 → 3.071 | 3.324 → 3.46 | 3.625 → 3.772 | 3.85 → 4.007 |
| `mos_tt/1.200V/125C` | 3.382 → 3.66 | 3.32 → 3.593 | 3.196 → 3.458 | 3.01 → 3.256 | 2.762 → 2.987 | 2.453 → 2.652 | 2.083 → 2.251 | 1.653 → 1.784 | 1.162 → 1.253 | 0.612 → 0.658 | 0 → 0 | 0 → 0 | 0.612 → 0.658 | 1.162 → 1.253 | 1.653 → 1.784 | 2.083 → 2.251 | 2.453 → 2.652 | 2.762 → 2.987 | 3.01 → 3.256 | 3.196 → 3.458 |
| `mos_tt/1.320V/-40C` | 3.395 → 4.411 | 3.324 → 4.328 | 3.184 → 4.162 | 2.974 → 3.913 | 2.695 → 3.583 | 2.387 → 3.172 | 2.024 → 2.682 | 1.602 → 2.114 | 1.124 → 1.469 | 0.589 → 0.751 | 0 → 0 | 0 → 0 | 0.589 → 0.751 | 1.124 → 1.469 | 1.602 → 2.114 | 2.024 → 2.682 | 2.387 → 3.172 | 2.695 → 3.583 | 2.974 → 3.913 | 3.184 → 4.162 |
| `mos_tt/1.320V/27C` | 3.484 → 4.209 | 3.416 → 4.129 | 3.28 → 3.968 | 3.077 → 3.728 | 2.806 → 3.409 | 2.468 → 3.021 | 2.064 → 2.561 | 1.611 → 2.027 | 1.131 → 1.422 | 0.594 → 0.745 | 0 → 0 | 0 → 0 | 0.594 → 0.745 | 1.131 → 1.422 | 1.611 → 2.027 | 2.064 → 2.561 | 2.468 → 3.021 | 2.806 → 3.409 | 3.077 → 3.728 | 3.28 → 3.968 |
| `mos_tt/1.320V/125C` | 3.427 → 3.632 | 3.363 → 3.565 | 3.235 → 3.432 | 3.043 → 3.232 | 2.787 → 2.966 | 2.475 → 2.634 | 2.101 → 2.235 | 1.666 → 1.771 | 1.17 → 1.243 | 0.615 → 0.653 | 0 → 0 | 0 → 0 | 0.615 → 0.653 | 1.17 → 1.243 | 1.666 → 1.771 | 2.101 → 2.235 | 2.475 → 2.634 | 2.787 → 2.966 | 3.043 → 3.232 | 3.235 → 3.432 |
| `mos_ss/1.080V/-40C` | 4.259 → 5.187 | 4.179 → 5.089 | 4.021 → 4.894 | 3.784 → 4.607 | 3.47 → 4.225 | 3.078 → 3.748 | 2.61 → 3.179 | 2.066 → 2.518 | 1.449 → 1.767 | 0.76 → 0.927 | 0 → 0 | 0 → 0 | 0.76 → 0.927 | 1.449 → 1.767 | 2.066 → 2.518 | 2.61 → 3.179 | 3.078 → 3.748 | 3.47 → 4.224 | 3.784 → 4.606 | 4.021 → 4.894 |
| `mos_ss/1.080V/27C` | 3.959 → 4.727 | 3.885 → 4.639 | 3.736 → 4.462 | 3.514 → 4.196 | 3.218 → 3.847 | 2.854 → 3.413 | 2.42 → 2.896 | 1.916 → 2.294 | 1.344 → 1.61 | 0.705 → 0.845 | 0 → 0 | 0 → 0 | 0.705 → 0.845 | 1.344 → 1.61 | 1.916 → 2.294 | 2.42 → 2.896 | 2.854 → 3.413 | 3.218 → 3.847 | 3.514 → 4.196 | 3.736 → 4.462 |
| `mos_ss/1.080V/125C` | 3.694 → 4.215 | 3.626 → 4.138 | 3.488 → 3.982 | 3.283 → 3.749 | 3.009 → 3.439 | 2.668 → 3.052 | 2.263 → 2.59 | 1.792 → 2.052 | 1.257 → 1.44 | 0.659 → 0.754 | 0 → 0 | 0 → 0 | 0.659 → 0.754 | 1.257 → 1.44 | 1.792 → 2.052 | 2.263 → 2.59 | 2.668 → 3.052 | 3.009 → 3.439 | 3.283 → 3.749 | 3.488 → 3.982 |
| `mos_ss/1.200V/-40C` | 3.836 → 4.26 | 3.766 → 4.181 | 3.627 → 4.024 | 3.418 → 3.789 | 3.141 → 3.476 | 2.797 → 3.084 | 2.379 → 2.615 | 1.883 → 2.07 | 1.32 → 1.452 | 0.692 → 0.761 | 0 → 0 | 0 → 0 | 0.692 → 0.761 | 1.32 → 1.452 | 1.883 → 2.07 | 2.379 → 2.615 | 2.797 → 3.084 | 3.141 → 3.476 | 3.418 → 3.789 | 3.627 → 4.024 |
| `mos_ss/1.200V/27C` | 3.497 → 3.96 | 3.433 → 3.887 | 3.304 → 3.74 | 3.112 → 3.52 | 2.857 → 3.228 | 2.539 → 2.865 | 2.159 → 2.43 | 1.711 → 1.926 | 1.2 → 1.351 | 0.629 → 0.709 | 0 → 0 | 0 → 0 | 0.629 → 0.709 | 1.2 → 1.351 | 1.711 → 1.926 | 2.159 → 2.43 | 2.539 → 2.865 | 2.857 → 3.228 | 3.112 → 3.52 | 3.304 → 3.74 |
| `mos_ss/1.200V/125C` | 3.225 → 3.684 | 3.165 → 3.616 | 3.046 → 3.479 | 2.867 → 3.275 | 2.629 → 3.004 | 2.333 → 2.666 | 1.979 → 2.261 | 1.568 → 1.792 | 1.1 → 1.257 | 0.577 → 0.66 | 0 → 0 | 0 → 0 | 0.577 → 0.66 | 1.1 → 1.257 | 1.568 → 1.792 | 1.979 → 2.261 | 2.333 → 2.666 | 2.629 → 3.004 | 2.867 → 3.275 | 3.046 → 3.479 |
| `mos_ss/1.320V/-40C` | 4.318 → 4.446 | 4.238 → 4.364 | 4.077 → 4.199 | 3.836 → 3.954 | 3.516 → 3.628 | 3.117 → 3.222 | 2.643 → 2.737 | 2.092 → 2.175 | 1.467 → 1.538 | 0.769 → 0.808 | 0 → 0 | 0 → 0 | 0.769 → 0.808 | 1.467 → 1.538 | 2.092 → 2.175 | 2.643 → 2.737 | 3.117 → 3.222 | 3.516 → 3.628 | 3.836 → 3.954 | 4.077 → 4.2 |
| `mos_ss/1.320V/27C` | 3.776 → 3.87 | 3.706 → 3.799 | 3.567 → 3.657 | 3.357 → 3.444 | 3.079 → 3.161 | 2.732 → 2.809 | 2.317 → 2.388 | 1.836 → 1.9 | 1.288 → 1.332 | 0.676 → 0.699 | 0 → 0 | 0 → 0 | 0.676 → 0.699 | 1.288 → 1.332 | 1.836 → 1.9 | 2.317 → 2.388 | 2.732 → 2.809 | 3.079 → 3.161 | 3.357 → 3.444 | 3.567 → 3.657 |
| `mos_ss/1.320V/125C` | 3.046 → 3.415 | 2.99 → 3.352 | 2.878 → 3.226 | 2.71 → 3.037 | 2.486 → 2.786 | 2.207 → 2.472 | 1.873 → 2.097 | 1.485 → 1.661 | 1.043 → 1.166 | 0.548 → 0.612 | 0 → 0 | 0 → 0 | 0.548 → 0.612 | 1.043 → 1.166 | 1.485 → 1.661 | 1.873 → 2.097 | 2.207 → 2.472 | 2.486 → 2.786 | 2.71 → 3.037 | 2.878 → 3.226 |
| `mos_ff/1.080V/-40C` | 4.857 → 5.032 | 4.767 → 4.94 | 4.587 → 4.756 | 4.317 → 4.48 | 3.958 → 4.113 | 3.511 → 3.656 | 2.977 → 3.105 | 2.357 → 2.458 | 1.653 → 1.724 | 0.867 → 0.904 | 0 → 0 | 0 → 0 | 0.867 → 0.904 | 1.653 → 1.724 | 2.357 → 2.458 | 2.977 → 3.105 | 3.511 → 3.656 | 3.958 → 4.113 | 4.317 → 4.48 | 4.587 → 4.756 |
| `mos_ff/1.080V/27C` | 4.352 → 4.532 | 4.271 → 4.449 | 4.11 → 4.284 | 3.87 → 4.034 | 3.55 → 3.699 | 3.151 → 3.282 | 2.673 → 2.784 | 2.119 → 2.206 | 1.487 → 1.548 | 0.781 → 0.812 | 0 → 0 | 0 → 0 | 0.781 → 0.812 | 1.487 → 1.548 | 2.119 → 2.206 | 2.673 → 2.784 | 3.151 → 3.282 | 3.55 → 3.699 | 3.87 → 4.034 | 4.11 → 4.284 |
| `mos_ff/1.080V/125C` | 3.685 → 3.89 | 3.618 → 3.819 | 3.483 → 3.676 | 3.28 → 3.462 | 3.011 → 3.177 | 2.674 → 2.821 | 2.271 → 2.395 | 1.802 → 1.899 | 1.267 → 1.334 | 0.666 → 0.701 | 0 → 0 | 0 → 0 | 0.666 → 0.701 | 1.267 → 1.334 | 1.802 → 1.899 | 2.271 → 2.395 | 2.674 → 2.821 | 3.011 → 3.177 | 3.28 → 3.462 | 3.483 → 3.676 |
| `mos_ff/1.200V/-40C` | 3.577 → 4.411 | 3.51 → 4.328 | 3.378 → 4.163 | 3.179 → 3.917 | 2.915 → 3.591 | 2.587 → 3.184 | 2.194 → 2.699 | 1.738 → 2.136 | 1.219 → 1.498 | 0.64 → 0.785 | 0 → 0 | 0 → 0 | 0.64 → 0.785 | 1.219 → 1.498 | 1.738 → 2.136 | 2.194 → 2.699 | 2.587 → 3.184 | 2.915 → 3.591 | 3.179 → 3.917 | 3.378 → 4.163 |
| `mos_ff/1.200V/27C` | 3.53 → 4.319 | 3.46 → 4.237 | 3.319 → 4.075 | 3.109 → 3.832 | 2.828 → 3.509 | 2.479 → 3.107 | 2.084 → 2.626 | 1.651 → 2.068 | 1.158 → 1.433 | 0.608 → 0.724 | 0 → 0 | 0 → 0 | 0.608 → 0.724 | 1.158 → 1.433 | 1.651 → 2.068 | 2.084 → 2.626 | 2.479 → 3.107 | 2.828 → 3.509 | 3.109 → 3.832 | 3.319 → 4.075 |
| `mos_ff/1.200V/125C` | 3.665 → 3.98 | 3.598 → 3.906 | 3.462 → 3.759 | 3.259 → 3.538 | 2.988 → 3.244 | 2.649 → 2.877 | 2.244 → 2.441 | 1.771 → 1.935 | 1.232 → 1.359 | 0.626 → 0.714 | 0 → 0 | 0 → 0 | 0.626 → 0.714 | 1.232 → 1.359 | 1.771 → 1.935 | 2.244 → 2.441 | 2.649 → 2.877 | 2.988 → 3.244 | 3.259 → 3.538 | 3.462 → 3.759 |
| `mos_ff/1.320V/-40C` | 2.744 → 3.193 | 2.688 → 3.133 | 2.577 → 3.014 | 2.411 → 2.836 | 2.189 → 2.599 | 1.928 → 2.304 | 1.631 → 1.953 | 1.288 → 1.545 | 0.9 → 1.083 | 0.471 → 0.568 | 0 → 0 | 0 → 0 | 0.471 → 0.568 | 0.9 → 1.083 | 1.288 → 1.545 | 1.631 → 1.953 | 1.928 → 2.304 | 2.189 → 2.599 | 2.411 → 2.836 | 2.577 → 3.014 |
| `mos_ff/1.320V/27C` | 2.835 → 3.306 | 2.782 → 3.237 | 2.675 → 3.107 | 2.516 → 2.924 | 2.305 → 2.681 | 2.042 → 2.378 | 1.729 → 2.016 | 1.367 → 1.596 | 0.957 → 1.119 | 0.501 → 0.587 | 0 → 0 | 0 → 0 | 0.501 → 0.587 | 0.957 → 1.119 | 1.367 → 1.596 | 1.729 → 2.016 | 2.042 → 2.378 | 2.305 → 2.681 | 2.516 → 2.924 | 2.675 → 3.107 |
| `mos_ff/1.320V/125C` | 3.22 → 3.715 | 3.157 → 3.647 | 3.032 → 3.51 | 2.843 → 3.304 | 2.593 → 3.031 | 2.28 → 2.691 | 1.909 → 2.284 | 1.511 → 1.81 | 1.059 → 1.271 | 0.555 → 0.667 | 0 → 0 | 0 → 0 | 0.555 → 0.667 | 1.059 → 1.271 | 1.511 → 1.81 | 1.909 → 2.284 | 2.28 → 2.691 | 2.593 → 3.031 | 2.843 → 3.304 | 3.032 → 3.51 |
| `mos_sf/1.080V/-40C` | 4.02 → 4.643 | 3.945 → 4.557 | 3.795 → 4.385 | 3.571 → 4.127 | 3.274 → 3.784 | 2.903 → 3.357 | 2.461 → 2.847 | 1.948 → 2.254 | 1.366 → 1.581 | 0.716 → 0.829 | 0 → 0 | 0 → 0 | 0.716 → 0.829 | 1.366 → 1.581 | 1.948 → 2.254 | 2.461 → 2.847 | 2.903 → 3.357 | 3.274 → 3.784 | 3.571 → 4.127 | 3.795 → 4.385 |
| `mos_sf/1.080V/27C` | 3.786 → 4.306 | 3.715 → 4.226 | 3.575 → 4.067 | 3.365 → 3.827 | 3.085 → 3.509 | 2.737 → 3.113 | 2.322 → 2.639 | 1.839 → 2.089 | 1.292 → 1.465 | 0.68 → 0.769 | 0 → 0 | 0 → 0 | 0.68 → 0.769 | 1.292 → 1.465 | 1.839 → 2.089 | 2.322 → 2.639 | 2.737 → 3.113 | 3.085 → 3.509 | 3.365 → 3.827 | 3.575 → 4.067 |
| `mos_sf/1.080V/125C` | 3.516 → 3.978 | 3.45 → 3.904 | 3.32 → 3.756 | 3.126 → 3.535 | 2.867 → 3.24 | 2.544 → 2.873 | 2.158 → 2.434 | 1.71 → 1.925 | 1.2 → 1.351 | 0.63 → 0.709 | 0 → 0 | 0 → 0 | 0.63 → 0.709 | 1.2 → 1.351 | 1.71 → 1.925 | 2.158 → 2.434 | 2.544 → 2.873 | 2.867 → 3.24 | 3.126 → 3.535 | 3.32 → 3.756 |
| `mos_sf/1.200V/-40C` | 4.837 → 4.797 | 4.748 → 4.708 | 4.57 → 4.531 | 4.303 → 4.266 | 3.948 → 3.915 | 3.506 → 3.476 | 2.978 → 2.953 | 2.365 → 2.346 | 1.668 → 1.657 | 0.878 → 0.88 | 0 → 0 | 0 → 0 | 0.878 → 0.88 | 1.668 → 1.657 | 2.365 → 2.346 | 2.978 → 2.953 | 3.506 → 3.476 | 3.948 → 3.915 | 4.303 → 4.266 | 4.57 → 4.531 |
| `mos_sf/1.200V/27C` | 4.152 → 4.233 | 4.078 → 4.155 | 3.928 → 4.001 | 3.704 → 3.769 | 3.406 → 3.461 | 3.035 → 3.078 | 2.591 → 2.619 | 2.063 → 2.079 | 1.448 → 1.459 | 0.76 → 0.765 | 0 → 0 | 0 → 0 | 0.76 → 0.765 | 1.448 → 1.459 | 2.063 → 2.079 | 2.591 → 2.619 | 3.035 → 3.078 | 3.406 → 3.461 | 3.704 → 3.769 | 3.928 → 4.001 |
| `mos_sf/1.200V/125C` | 3.321 → 3.665 | 3.26 → 3.597 | 3.138 → 3.462 | 2.955 → 3.26 | 2.712 → 2.991 | 2.408 → 2.656 | 2.045 → 2.255 | 1.621 → 1.788 | 1.139 → 1.257 | 0.599 → 0.66 | 0 → 0 | 0 → 0 | 0.599 → 0.66 | 1.139 → 1.257 | 1.621 → 1.788 | 2.045 → 2.255 | 2.408 → 2.656 | 2.712 → 2.991 | 2.955 → 3.26 | 3.138 → 3.462 |
| `mos_sf/1.320V/-40C` | 3.968 → 4.895 | 3.895 → 4.801 | 3.749 → 4.612 | 3.53 → 4.329 | 3.238 → 3.953 | 2.875 → 3.486 | 2.44 → 2.927 | 1.934 → 2.292 | 1.358 → 1.607 | 0.714 → 0.843 | 0 → 0 | 0 → 0 | 0.714 → 0.843 | 1.358 → 1.607 | 1.934 → 2.292 | 2.44 → 2.927 | 2.875 → 3.486 | 3.238 → 3.953 | 3.53 → 4.329 | 3.749 → 4.612 |
| `mos_sf/1.320V/27C` | 3.865 → 4.559 | 3.788 → 4.474 | 3.636 → 4.305 | 3.425 → 4.052 | 3.143 → 3.715 | 2.791 → 3.296 | 2.37 → 2.795 | 1.88 → 2.213 | 1.322 → 1.553 | 0.695 → 0.814 | 0 → 0 | 0 → 0 | 0.695 → 0.814 | 1.322 → 1.553 | 1.88 → 2.213 | 2.37 → 2.795 | 2.791 → 3.296 | 3.143 → 3.715 | 3.425 → 4.052 | 3.636 → 4.305 |
| `mos_sf/1.320V/125C` | 3.528 → 3.638 | 3.464 → 3.571 | 3.336 → 3.437 | 3.143 → 3.236 | 2.885 → 2.969 | 2.563 → 2.636 | 2.177 → 2.237 | 1.728 → 1.774 | 1.215 → 1.246 | 0.639 → 0.654 | 0 → 0 | 0 → 0 | 0.639 → 0.654 | 1.215 → 1.246 | 1.728 → 1.774 | 2.177 → 2.237 | 2.563 → 2.636 | 2.885 → 2.969 | 3.143 → 3.236 | 3.336 → 3.437 |
| `mos_fs/1.080V/-40C` | 4.024 → 4.497 | 3.95 → 4.414 | 3.802 → 4.246 | 3.581 → 3.996 | 3.287 → 3.664 | 2.92 → 3.249 | 2.483 → 2.755 | 1.974 → 2.181 | 1.384 → 1.53 | 0.726 → 0.802 | 0 → 0 | 0 → 0 | 0.726 → 0.802 | 1.384 → 1.53 | 1.974 → 2.181 | 2.483 → 2.755 | 2.92 → 3.249 | 3.287 → 3.664 | 3.581 → 3.996 | 3.802 → 4.246 |
| `mos_fs/1.080V/27C` | 3.723 → 4.162 | 3.655 → 4.085 | 3.518 → 3.93 | 3.313 → 3.699 | 3.04 → 3.392 | 2.701 → 3.01 | 2.295 → 2.552 | 1.819 → 2.022 | 1.276 → 1.419 | 0.67 → 0.744 | 0 → 0 | 0 → 0 | 0.67 → 0.744 | 1.276 → 1.419 | 1.819 → 2.022 | 2.295 → 2.552 | 2.701 → 3.01 | 3.04 → 3.392 | 3.313 → 3.699 | 3.518 → 3.93 |
| `mos_fs/1.080V/125C` | 3.353 → 3.793 | 3.291 → 3.722 | 3.167 → 3.582 | 2.982 → 3.372 | 2.735 → 3.093 | 2.427 → 2.744 | 2.059 → 2.328 | 1.631 → 1.844 | 1.145 → 1.293 | 0.601 → 0.678 | 0 → 0 | 0 → 0 | 0.601 → 0.678 | 1.145 → 1.293 | 1.631 → 1.844 | 2.059 → 2.328 | 2.427 → 2.744 | 2.735 → 3.093 | 2.982 → 3.372 | 3.167 → 3.582 |
| `mos_fs/1.200V/-40C` | 4.161 → 4.604 | 4.082 → 4.519 | 3.926 → 4.348 | 3.692 → 4.092 | 3.38 → 3.752 | 2.993 → 3.329 | 2.531 → 2.824 | 1.995 → 2.235 | 1.388 → 1.566 | 0.71 → 0.82 | 0 → 0 | 0 → 0 | 0.71 → 0.82 | 1.388 → 1.566 | 1.995 → 2.235 | 2.531 → 2.824 | 2.993 → 3.329 | 3.38 → 3.752 | 3.692 → 4.092 | 3.926 → 4.348 |
| `mos_fs/1.200V/27C` | 3.822 → 4.134 | 3.75 → 4.058 | 3.607 → 3.905 | 3.393 → 3.676 | 3.108 → 3.372 | 2.754 → 2.992 | 2.33 → 2.537 | 1.838 → 2.009 | 1.278 → 1.409 | 0.666 → 0.739 | 0 → 0 | 0 → 0 | 0.666 → 0.739 | 1.278 → 1.409 | 1.838 → 2.009 | 2.33 → 2.537 | 2.754 → 2.992 | 3.108 → 3.372 | 3.393 → 3.676 | 3.607 → 3.905 |
| `mos_fs/1.200V/125C` | 3.331 → 3.609 | 3.27 → 3.542 | 3.148 → 3.409 | 2.964 → 3.209 | 2.72 → 2.943 | 2.415 → 2.611 | 2.05 → 2.214 | 1.626 → 1.754 | 1.142 → 1.232 | 0.6 → 0.647 | 0 → 0 | 0 → 0 | 0.6 → 0.647 | 1.142 → 1.232 | 1.626 → 1.754 | 2.05 → 2.214 | 2.415 → 2.611 | 2.72 → 2.943 | 2.964 → 3.209 | 3.148 → 3.409 |
| `mos_fs/1.320V/-40C` | 3.105 → 3.972 | 3.043 → 3.892 | 2.919 → 3.733 | 2.733 → 3.495 | 2.487 → 3.2 | 2.179 → 2.837 | 1.812 → 2.403 | 1.425 → 1.901 | 0.999 → 1.332 | 0.524 → 0.698 | 0 → 0 | 0 → 0 | 0.524 → 0.698 | 0.999 → 1.332 | 1.425 → 1.901 | 1.812 → 2.403 | 2.179 → 2.837 | 2.487 → 3.2 | 2.733 → 3.495 | 2.919 → 3.733 |
| `mos_fs/1.320V/27C` | 3.227 → 3.923 | 3.165 → 3.849 | 3.042 → 3.7 | 2.858 → 3.479 | 2.612 → 3.184 | 2.307 → 2.817 | 1.942 → 2.379 | 1.518 → 1.87 | 1.037 → 1.293 | 0.535 → 0.671 | 0 → 0 | 0 → 0 | 0.535 → 0.671 | 1.037 → 1.293 | 1.518 → 1.87 | 1.942 → 2.379 | 2.307 → 2.817 | 2.612 → 3.184 | 2.858 → 3.479 | 3.042 → 3.7 |
| `mos_fs/1.320V/125C` | 3.302 → 3.551 | 3.24 → 3.486 | 3.118 → 3.355 | 2.934 → 3.158 | 2.689 → 2.897 | 2.383 → 2.572 | 2.017 → 2.182 | 1.592 → 1.729 | 1.107 → 1.213 | 0.573 → 0.635 | 0 → 0 | 0 → 0 | 0.573 → 0.635 | 1.107 → 1.213 | 1.592 → 1.729 | 2.017 → 2.182 | 2.383 → 2.572 | 2.689 → 2.897 | 2.934 → 3.158 | 3.118 → 3.355 |

### column-skew leg: the TX rails at D19's slot during the edge, centre_all_fall

| Corner | VDDIO min (V) | VSS max (V) |
|---|---|---|
| `mos_tt/1.080V/-40C` | 1.0764 → 1.0774 | 0.015395 → 0.014763 |
| `mos_tt/1.080V/27C` | 1.0762 → 1.0773 | 0.015405 → 0.014766 |
| `mos_tt/1.080V/125C` | 1.0758 → 1.077 | 0.014757 → 0.014175 |
| `mos_tt/1.200V/-40C` | 1.194 → 1.1958 | 0.021847 → 0.020926 |
| `mos_tt/1.200V/27C` | 1.1939 → 1.1957 | 0.021181 → 0.020271 |
| `mos_tt/1.200V/125C` | 1.1937 → 1.1955 | 0.019588 → 0.018766 |
| `mos_tt/1.320V/-40C` | 1.3111 → 1.3138 | 0.028638 → 0.027527 |
| `mos_tt/1.320V/27C` | 1.3111 → 1.3137 | 0.027271 → 0.026142 |
| `mos_tt/1.320V/125C` | 1.3113 → 1.3136 | 0.02474 → 0.023685 |
| `mos_ss/1.080V/-40C` | 1.0775 → 1.0776 | 0.012285 → 0.011972 |
| `mos_ss/1.080V/27C` | 1.0774 → 1.0777 | 0.012255 → 0.0119 |
| `mos_ss/1.080V/125C` | 1.0772 → 1.0778 | 0.011864 → 0.011456 |
| `mos_ss/1.200V/-40C` | 1.1957 → 1.197 | 0.017867 → 0.017121 |
| `mos_ss/1.200V/27C` | 1.1957 → 1.197 | 0.017192 → 0.016494 |
| `mos_ss/1.200V/125C` | 1.1956 → 1.1968 | 0.015959 → 0.015376 |
| `mos_ss/1.320V/-40C` | 1.3134 → 1.3154 | 0.023999 → 0.022979 |
| `mos_ss/1.320V/27C` | 1.3135 → 1.3154 | 0.022537 → 0.021595 |
| `mos_ss/1.320V/125C` | 1.3136 → 1.3153 | 0.020383 → 0.019592 |
| `mos_ff/1.080V/-40C` | 1.0746 → 1.0762 | 0.019431 → 0.018663 |
| `mos_ff/1.080V/27C` | 1.0743 → 1.0759 | 0.019247 → 0.018449 |
| `mos_ff/1.080V/125C` | 1.0739 → 1.0755 | 0.018114 → 0.017363 |
| `mos_ff/1.200V/-40C` | 1.1915 → 1.194 | 0.026441 → 0.025517 |
| `mos_ff/1.200V/27C` | 1.1913 → 1.1938 | 0.025556 → 0.024612 |
| `mos_ff/1.200V/125C` | 1.1913 → 1.1935 | 0.023512 → 0.022587 |
| `mos_ff/1.320V/-40C` | 1.3077 → 1.3113 | 0.033329 → 0.032389 |
| `mos_ff/1.320V/27C` | 1.3077 → 1.3112 | 0.031874 → 0.030864 |
| `mos_ff/1.320V/125C` | 1.3082 → 1.3111 | 0.029011 → 0.028017 |
| `mos_sf/1.080V/-40C` | 1.0762 → 1.0772 | 0.014433 → 0.013877 |
| `mos_sf/1.080V/27C` | 1.076 → 1.0771 | 0.014398 → 0.013846 |
| `mos_sf/1.080V/125C` | 1.0757 → 1.0768 | 0.013783 → 0.013293 |
| `mos_sf/1.200V/-40C` | 1.1937 → 1.1956 | 0.020653 → 0.019867 |
| `mos_sf/1.200V/27C` | 1.1937 → 1.1954 | 0.019948 → 0.019185 |
| `mos_sf/1.200V/125C` | 1.1936 → 1.1952 | 0.018432 → 0.017742 |
| `mos_sf/1.320V/-40C` | 1.3107 → 1.3134 | 0.027163 → 0.026278 |
| `mos_sf/1.320V/27C` | 1.3109 → 1.3134 | 0.025741 → 0.02485 |
| `mos_sf/1.320V/125C` | 1.3112 → 1.3133 | 0.023339 → 0.022484 |
| `mos_fs/1.080V/-40C` | 1.0766 → 1.0775 | 0.0164 → 0.01569 |
| `mos_fs/1.080V/27C` | 1.0764 → 1.0775 | 0.016317 → 0.015593 |
| `mos_fs/1.080V/125C` | 1.076 → 1.0771 | 0.015551 → 0.014879 |
| `mos_fs/1.200V/-40C` | 1.1943 → 1.1961 | 0.023038 → 0.021971 |
| `mos_fs/1.200V/27C` | 1.1941 → 1.196 | 0.022238 → 0.021189 |
| `mos_fs/1.200V/125C` | 1.194 → 1.1957 | 0.020506 → 0.019554 |
| `mos_fs/1.320V/-40C` | 1.3113 → 1.3141 | 0.02996 → 0.028674 |
| `mos_fs/1.320V/27C` | 1.3114 → 1.314 | 0.028425 → 0.027153 |
| `mos_fs/1.320V/125C` | 1.3115 → 1.3139 | 0.025767 → 0.024571 |

### column-skew leg: arrivals, centre_alternate, relative to that side's earliest lane

| Corner | D0 (ps) | D1 (ps) | D2 (ps) | D3 (ps) | D4 (ps) | D5 (ps) | D6 (ps) | D7 (ps) | D8 (ps) | D9 (ps) | D10 (ps) | D11 (ps) | D12 (ps) | D13 (ps) | D14 (ps) | D15 (ps) | D16 (ps) | D17 (ps) | D18 (ps) | D19 (ps) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/1.080V/-40C` | 3.003 → 3.524 | 5.454 → 13.767 | 2.835 → 3.322 | 5.126 → 13.358 | 2.447 → 2.862 | 4.533 → 12.624 | 1.842 → 2.148 | 3.683 → 11.57 | 1.024 → 1.192 | 2.583 → 10.204 | 0 → 0 | 1.964 → 9.416 | 0.531 → 0.599 | 3.201 → 10.936 | 1.448 → 1.658 | 4.194 → 12.153 | 2.156 → 2.478 | 4.934 → 13.052 | 2.65 → 3.049 | 5.412 → 13.629 |
| `mos_tt/1.080V/27C` | 2.787 → 3.236 | 6.097 → 14.294 | 2.63 → 3.05 | 5.803 → 13.922 | 2.269 → 2.63 | 5.268 → 13.253 | 1.708 → 1.978 | 4.499 → 12.295 | 0.949 → 1.1 | 3.502 → 11.055 | 0 → 0 | 2.943 → 10.342 | 0.489 → 0.549 | 4.069 → 11.725 | 1.338 → 1.522 | 4.971 → 12.833 | 1.993 → 2.271 | 5.642 → 13.655 | 2.449 → 2.791 | 6.075 → 14.184 |
| `mos_tt/1.080V/125C` | 2.472 → 2.86 | 4.746 → 11.159 | 2.334 → 2.697 | 4.495 → 10.839 | 2.015 → 2.326 | 4.036 → 10.261 | 1.516 → 1.75 | 3.372 → 9.429 | 0.843 → 0.973 | 2.508 → 8.349 | 0 → 0 | 2.029 → 7.736 | 0.435 → 0.487 | 3.012 → 8.948 | 1.188 → 1.349 | 3.798 → 9.918 | 1.77 → 2.012 | 4.382 → 10.637 | 2.175 → 2.472 | 4.759 → 11.099 |
| `mos_tt/1.200V/-40C` | 2.815 → 3.339 | 4.912 → 13.311 | 2.655 → 3.146 | 4.555 → 12.89 | 2.287 → 2.709 | 3.91 → 12.134 | 1.717 → 2.034 | 2.984 → 11.052 | 0.951 → 1.127 | 1.827 → 9.659 | 0 → 0 | 1.189 → 8.862 | 0.487 → 0.561 | 2.493 → 10.414 | 1.341 → 1.562 | 3.565 → 11.662 | 2.004 → 2.337 | 4.377 → 12.591 | 2.468 → 2.876 | 4.904 → 13.189 |
| `mos_tt/1.200V/27C` | 2.731 → 3.128 | 6.08 → 13.479 | 2.575 → 2.947 | 5.773 → 13.118 | 2.218 → 2.538 | 5.213 → 12.469 | 1.664 → 1.905 | 4.406 → 11.537 | 0.917 → 1.054 | 3.363 → 10.328 | 0 → 0 | 2.787 → 9.628 | 0.464 → 0.518 | 3.967 → 10.991 | 1.295 → 1.459 | 4.916 → 12.071 | 1.94 → 2.184 | 5.624 → 12.873 | 2.39 → 2.687 | 6.082 → 13.389 |
| `mos_tt/1.200V/125C` | 2.429 → 2.767 | 5.851 → 11.175 | 2.293 → 2.608 | 5.608 → 10.88 | 1.979 → 2.249 | 5.163 → 10.346 | 1.49 → 1.692 | 4.519 → 9.577 | 0.829 → 0.941 | 3.674 → 8.577 | 0 → 0 | 3.206 → 8.01 | 0.426 → 0.469 | 4.174 → 9.137 | 1.167 → 1.301 | 4.938 → 10.036 | 1.737 → 1.941 | 5.506 → 10.702 | 2.133 → 2.384 | 5.873 → 11.131 |
| `mos_tt/1.320V/-40C` | 2.158 → 2.691 | 2.948 → 9.963 | 2.035 → 2.527 | 2.714 → 9.587 | 1.753 → 2.156 | 2.287 → 8.913 | 1.316 → 1.585 | 1.671 → 7.948 | 0.729 → 0.878 | 0.875 → 6.708 | 0 → 0 | 0.444 → 6.057 | 0.371 → 0.432 | 1.352 → 7.393 | 1.023 → 1.21 | 2.085 → 8.511 | 1.529 → 1.829 | 2.633 → 9.346 | 1.882 → 2.284 | 2.99 → 9.885 |
| `mos_tt/1.320V/27C` | 2.279 → 2.773 | 5.23 → 11.844 | 2.149 → 2.605 | 4.979 → 11.49 | 1.851 → 2.228 | 4.55 → 10.865 | 1.39 → 1.646 | 3.931 → 9.971 | 0.769 → 0.91 | 3.13 → 8.817 | 0 → 0 | 2.696 → 8.165 | 0.388 → 0.448 | 3.61 → 9.458 | 1.079 → 1.254 | 4.346 → 10.498 | 1.614 → 1.897 | 4.896 → 11.273 | 1.986 → 2.359 | 5.275 → 11.779 |
| `mos_tt/1.320V/125C` | 2.253 → 2.69 | 6.727 → 11.538 | 2.121 → 2.534 | 6.491 → 11.253 | 1.83 → 2.18 | 6.058 → 10.733 | 1.376 → 1.632 | 5.431 → 9.984 | 0.764 → 0.9 | 4.616 → 9.013 | 0 → 0 | 4.174 → 8.466 | 0.392 → 0.449 | 5.107 → 9.563 | 1.075 → 1.247 | 5.854 → 10.44 | 1.603 → 1.877 | 6.412 → 11.092 | 1.971 → 2.314 | 6.773 → 11.51 |
| `mos_ss/1.080V/-40C` | 3.243 → 3.865 | 11.794 → 24.39 | 3.059 → 3.642 | 11.438 → 23.895 | 2.636 → 3.14 | 10.797 → 23.019 | 1.983 → 2.361 | 9.875 → 21.766 | 1.103 → 1.312 | 8.681 → 20.147 | 0 → 0 | 8.001 → 19.201 | 0.564 → 0.651 | 9.339 → 20.995 | 1.548 → 1.811 | 10.41 → 22.43 | 2.306 → 2.704 | 11.206 → 23.492 | 2.836 → 3.322 | 11.718 → 24.174 |
| `mos_ss/1.080V/27C` | 3.011 → 3.582 | 13.348 → 25.644 | 2.841 → 3.375 | 13.022 → 25.198 | 2.452 → 2.91 | 12.437 → 24.407 | 1.845 → 2.188 | 11.596 → 23.279 | 1.026 → 1.216 | 10.507 → 21.818 | 0 → 0 | 9.889 → 20.966 | 0.522 → 0.6 | 11.112 → 22.587 | 1.436 → 1.672 | 12.092 → 23.882 | 2.14 → 2.497 | 12.819 → 24.839 | 2.628 → 3.068 | 13.29 → 25.459 |
| `mos_ss/1.080V/125C` | 2.703 → 3.176 | 11.781 → 21.386 | 2.549 → 2.993 | 11.493 → 21.013 | 2.197 → 2.579 | 10.974 → 20.343 | 1.649 → 1.94 | 10.227 → 19.381 | 0.916 → 1.079 | 9.257 → 18.132 | 0 → 0 | 8.713 → 17.414 | 0.468 → 0.536 | 9.81 → 18.804 | 1.284 → 1.488 | 10.687 → 19.916 | 1.919 → 2.22 | 11.339 → 20.738 | 2.362 → 2.727 | 11.762 → 21.265 |
| `mos_ss/1.200V/-40C` | 3.037 → 3.48 | 12.818 → 21.974 | 2.866 → 3.278 | 12.505 → 21.579 | 2.473 → 2.824 | 11.937 → 20.871 | 1.862 → 2.121 | 11.093 → 19.851 | 1.033 → 1.178 | 10.005 → 18.536 | 0 → 0 | 9.386 → 17.772 | 0.525 → 0.58 | 10.604 → 19.229 | 1.447 → 1.62 | 11.583 → 20.397 | 2.16 → 2.421 | 12.3 → 21.263 | 2.652 → 2.977 | 12.75 → 21.813 |
| `mos_ss/1.200V/27C` | 2.77 → 3.178 | 13.587 → 22.863 | 2.613 → 2.993 | 13.306 → 22.502 | 2.252 → 2.579 | 12.798 → 21.855 | 1.693 → 1.939 | 12.053 → 20.929 | 0.94 → 1.077 | 11.086 → 19.727 | 0 → 0 | 10.538 → 19.031 | 0.476 → 0.527 | 11.625 → 20.366 | 1.313 → 1.475 | 12.496 → 21.433 | 1.959 → 2.205 | 13.133 → 22.222 | 2.409 → 2.71 | 13.541 → 22.728 |
| `mos_ss/1.200V/125C` | 2.431 → 2.807 | 12.192 → 20.077 | 2.293 → 2.644 | 11.945 → 19.76 | 1.979 → 2.278 | 11.496 → 19.188 | 1.489 → 1.711 | 10.848 → 18.368 | 0.828 → 0.951 | 10.007 → 17.304 | 0 → 0 | 9.535 → 16.694 | 0.42 → 0.467 | 10.488 → 17.883 | 1.156 → 1.305 | 11.25 → 18.834 | 1.723 → 1.95 | 11.815 → 19.538 | 2.116 → 2.398 | 12.18 → 19.99 |
| `mos_ss/1.320V/-40C` | 2.589 → 3.19 | 11.811 → 21.053 | 2.431 → 3.002 | 11.46 → 20.65 | 2.072 → 2.583 | 10.827 → 19.929 | 1.535 → 1.937 | 9.922 → 18.9 | 0.851 → 1.073 | 8.758 → 17.553 | 0 → 0 | 8.108 → 16.761 | 0.427 → 0.523 | 9.413 → 18.278 | 1.184 → 1.47 | 10.468 → 19.461 | 1.773 → 2.203 | 11.256 → 20.34 | 2.219 → 2.713 | 11.766 → 20.905 |
| `mos_ss/1.320V/27C` | 2.661 → 3.077 | 13.74 → 21.732 | 2.507 → 2.897 | 13.438 → 21.391 | 2.159 → 2.495 | 12.892 → 20.777 | 1.62 → 1.874 | 12.107 → 19.896 | 0.895 → 1.039 | 11.092 → 18.734 | 0 → 0 | 10.523 → 18.063 | 0.445 → 0.506 | 11.664 → 19.357 | 1.247 → 1.421 | 12.581 → 20.384 | 1.868 → 2.127 | 13.263 → 21.136 | 2.3 → 2.616 | 13.704 → 21.618 |
| `mos_ss/1.320V/125C` | 2.389 → 2.721 | 12.879 → 19.265 | 2.253 → 2.562 | 12.646 → 18.977 | 1.943 → 2.207 | 12.223 → 18.457 | 1.462 → 1.659 | 11.613 → 17.708 | 0.813 → 0.922 | 10.819 → 16.737 | 0 → 0 | 10.375 → 16.182 | 0.411 → 0.452 | 11.274 → 17.269 | 1.133 → 1.263 | 11.993 → 18.139 | 1.689 → 1.886 | 12.526 → 18.783 | 2.075 → 2.317 | 12.869 → 19.196 |
| `mos_ff/1.080V/-40C` | 9.695 → 4.189 | 3.75 → 4.437 | 9.53 → 3.993 | 3.398 → 4.025 | 9.148 → 3.546 | 2.757 → 3.278 | 8.553 → 2.854 | 1.835 → 2.192 | 7.751 → 1.923 | 0.645 → 0.791 | 6.752 → 0.764 | 0 → 0 | 7.277 → 1.355 | 1.349 → 1.569 | 8.179 → 2.391 | 2.44 → 2.832 | 8.879 → 3.194 | 3.257 → 3.767 | 9.369 → 3.754 | 3.789 → 4.361 |
| `mos_ff/1.080V/27C` | 8.26 → 3.503 | 3.308 → 3.902 | 8.106 → 3.322 | 3.001 → 3.536 | 7.748 → 2.91 | 2.438 → 2.875 | 7.19 → 2.269 | 1.625 → 1.925 | 6.437 → 1.406 | 0.572 → 0.694 | 5.496 → 0.328 | 0 → 0 | 5.988 → 0.875 | 1.201 → 1.385 | 6.835 → 1.836 | 2.167 → 2.495 | 7.491 → 2.577 | 2.887 → 3.32 | 7.949 → 3.093 | 3.355 → 3.852 |
| `mos_ff/1.080V/125C` | 6.937 → 4.248 | 2.709 → 3.192 | 6.802 → 4.089 | 2.461 → 2.896 | 6.486 → 3.726 | 2.003 → 2.358 | 5.993 → 3.16 | 1.339 → 1.579 | 5.328 → 2.396 | 0.47 → 0.566 | 4.493 → 1.443 | 0 → 0 | 4.93 → 1.928 | 0.998 → 1.148 | 5.68 → 2.777 | 1.795 → 2.065 | 6.259 → 3.433 | 2.386 → 2.745 | 6.663 → 3.889 | 2.769 → 3.183 |
| `mos_ff/1.200V/-40C` | 8.788 → 5.839 | 2.482 → 3.662 | 8.656 → 5.665 | 2.246 → 3.317 | 8.348 → 5.27 | 1.812 → 2.692 | 7.869 → 4.656 | 1.184 → 1.796 | 7.226 → 3.877 | 0.375 → 0.641 | 6.425 → 2.915 | 0 → 0 | 6.842 → 3.401 | 0.873 → 1.3 | 7.564 → 4.261 | 1.629 → 2.349 | 8.124 → 4.95 | 2.195 → 3.133 | 8.517 → 5.445 | 2.564 → 3.641 |
| `mos_ff/1.200V/27C` | 7.104 → 4.497 | 2.372 → 3.515 | 6.973 → 4.33 | 2.153 → 3.179 | 6.67 → 3.951 | 1.748 → 2.569 | 6.199 → 3.363 | 1.163 → 1.692 | 5.564 → 2.572 | 0.403 → 0.581 | 4.774 → 1.589 | 0 → 0 | 5.185 → 2.086 | 0.875 → 1.209 | 5.897 → 2.964 | 1.581 → 2.24 | 6.449 → 3.643 | 2.108 → 3.008 | 6.835 → 4.117 | 2.453 → 3.505 |
| `mos_ff/1.200V/125C` | 5.838 → 3.648 | 2.512 → 3.151 | 5.71 → 3.491 | 2.276 → 2.858 | 5.412 → 3.133 | 1.838 → 2.324 | 4.946 → 2.585 | 1.202 → 1.554 | 4.318 → 1.849 | 0.407 → 0.553 | 3.533 → 0.929 | 0 → 0 | 3.944 → 1.398 | 0.892 → 1.138 | 4.651 → 2.218 | 1.661 → 2.049 | 5.197 → 2.851 | 2.234 → 2.726 | 5.579 → 3.297 | 2.606 → 3.165 |
| `mos_ff/1.320V/-40C` | 6.183 → 5.141 | 1.736 → 2.48 | 6.074 → 5.005 | 1.575 → 2.248 | 5.822 → 4.694 | 1.276 → 1.825 | 5.43 → 4.212 | 0.844 → 1.216 | 4.902 → 3.566 | 0.288 → 0.43 | 4.245 → 2.813 | 0 → 0 | 4.588 → 3.192 | 0.644 → 0.893 | 5.179 → 3.883 | 1.167 → 1.612 | 5.639 → 4.438 | 1.563 → 2.151 | 5.96 → 4.825 | 1.823 → 2.501 |
| `mos_ff/1.320V/27C` | 4.939 → 3.852 | 1.862 → 2.535 | 4.823 → 3.71 | 1.69 → 2.298 | 4.553 → 3.386 | 1.371 → 1.866 | 4.133 → 2.916 | 0.909 → 1.244 | 3.587 → 2.288 | 0.31 → 0.439 | 2.934 → 1.508 | 0 → 0 | 3.274 → 1.901 | 0.694 → 0.915 | 3.864 → 2.597 | 1.256 → 1.652 | 4.356 → 3.136 | 1.679 → 2.203 | 4.699 → 3.523 | 1.957 → 2.561 |
| `mos_ff/1.320V/125C` | 4.127 → 3.147 | 2.022 → 2.819 | 4.009 → 3.006 | 1.836 → 2.558 | 3.735 → 2.685 | 1.49 → 2.079 | 3.306 → 2.185 | 0.989 → 1.387 | 2.728 → 1.513 | 0.338 → 0.49 | 2.019 → 0.673 | 0 → 0 | 2.383 → 1.1 | 0.757 → 1.026 | 3.033 → 1.849 | 1.368 → 1.849 | 3.536 → 2.427 | 1.827 → 2.462 | 3.887 → 2.83 | 2.128 → 2.86 |
| `mos_sf/1.080V/-40C` | 5.015 → 3.439 | 3.344 → 7.679 | 4.854 → 3.246 | 3.03 → 7.272 | 4.479 → 2.801 | 2.461 → 6.542 | 3.894 → 2.108 | 1.644 → 5.496 | 3.103 → 1.172 | 0.589 → 4.145 | 2.112 → 0 | 0 → 3.372 | 2.638 → 0.605 | 1.189 → 4.877 | 3.533 → 1.653 | 2.146 → 6.085 | 4.224 → 2.462 | 2.86 → 6.983 | 4.708 → 3.024 | 3.322 → 7.56 |
| `mos_sf/1.080V/27C` | 3.017 → 3.145 | 3.103 → 9.126 | 2.868 → 2.967 | 2.813 → 8.754 | 2.522 → 2.557 | 2.288 → 8.086 | 1.981 → 1.921 | 1.532 → 7.127 | 1.248 → 1.068 | 0.553 → 5.891 | 0.329 → 0 | 0 → 5.184 | 0.812 → 0.546 | 1.114 → 6.564 | 1.639 → 1.499 | 2.003 → 7.673 | 2.277 → 2.234 | 2.665 → 8.497 | 2.721 → 2.749 | 3.093 → 9.027 |
| `mos_sf/1.080V/125C` | 2.653 → 2.788 | 2.753 → 7.436 | 2.521 → 2.63 | 2.498 → 7.108 | 2.215 → 2.269 | 2.031 → 6.515 | 1.736 → 1.706 | 1.358 → 5.665 | 1.087 → 0.946 | 0.483 → 4.571 | 0.273 → 0 | 0 → 3.95 | 0.699 → 0.482 | 0.996 → 5.179 | 1.431 → 1.327 | 1.793 → 6.165 | 1.994 → 1.981 | 2.387 → 6.902 | 2.387 → 2.435 | 2.771 → 7.377 |
| `mos_sf/1.200V/-40C` | 3.828 → 3.151 | 3.899 → 9.947 | 3.678 → 2.97 | 3.536 → 9.534 | 3.328 → 2.556 | 2.876 → 8.792 | 2.781 → 1.911 | 1.929 → 7.732 | 2.044 → 1.058 | 0.683 → 6.354 | 1.156 → 0 | 0 → 5.547 | 1.623 → 0.541 | 1.408 → 7.111 | 2.439 → 1.486 | 2.533 → 8.336 | 3.082 → 2.23 | 3.365 → 9.249 | 3.532 → 2.751 | 3.906 → 9.837 |
| `mos_sf/1.200V/27C` | 2.538 → 2.942 | 4.458 → 10.66 | 2.396 → 2.775 | 4.156 → 10.305 | 2.068 → 2.393 | 3.584 → 9.666 | 1.555 → 1.8 | 2.754 → 8.735 | 0.864 → 1 | 1.682 → 7.521 | 0 → 0 | 1.093 → 6.83 | 0.451 → 0.507 | 2.306 → 8.187 | 1.229 → 1.397 | 3.284 → 9.276 | 1.83 → 2.083 | 4.014 → 10.067 | 2.249 → 2.56 | 4.466 → 10.576 |
| `mos_sf/1.200V/125C` | 2.273 → 2.626 | 4.556 → 8.986 | 2.147 → 2.476 | 4.317 → 8.69 | 1.854 → 2.134 | 3.88 → 8.153 | 1.396 → 1.606 | 3.248 → 7.381 | 0.777 → 0.894 | 2.415 → 6.375 | 0 → 0 | 1.952 → 5.806 | 0.405 → 0.452 | 2.911 → 6.938 | 1.101 → 1.245 | 3.66 → 7.841 | 1.637 → 1.855 | 4.217 → 8.51 | 2.011 → 2.279 | 4.578 → 8.94 |
| `mos_sf/1.320V/-40C` | 5.346 → 2.626 | 2.848 → 6.616 | 5.224 → 2.476 | 2.58 → 6.195 | 4.953 → 2.133 | 2.087 → 5.436 | 4.535 → 1.602 | 1.377 → 4.397 | 3.975 → 0.888 | 0.459 → 3.103 | 3.279 → 0 | 0 → 2.379 | 3.641 → 0.449 | 1.021 → 3.826 | 4.269 → 1.242 | 1.871 → 4.998 | 4.757 → 1.855 | 2.507 → 5.938 | 5.1 → 2.283 | 2.922 → 6.547 |
| `mos_sf/1.320V/27C` | 2.249 → 2.622 | 2.849 → 9.472 | 2.13 → 2.47 | 2.584 → 9.096 | 1.856 → 2.126 | 2.098 → 8.417 | 1.431 → 1.592 | 1.397 → 7.445 | 0.858 → 0.874 | 0.488 → 6.195 | 0.143 → 0 | 0 → 5.491 | 0.513 → 0.43 | 1.04 → 6.893 | 1.155 → 1.227 | 1.877 → 8.022 | 1.652 → 1.842 | 2.502 → 8.865 | 2 → 2.271 | 2.909 → 9.409 |
| `mos_sf/1.320V/125C` | 2.124 → 2.511 | 5.466 → 9.916 | 2.002 → 2.367 | 5.221 → 9.626 | 1.72 → 2.039 | 4.771 → 9.102 | 1.281 → 1.531 | 4.12 → 8.347 | 0.711 → 0.844 | 3.274 → 7.367 | 0 → 0 | 2.815 → 6.816 | 0.369 → 0.423 | 3.784 → 7.92 | 1.008 → 1.181 | 4.56 → 8.804 | 1.51 → 1.769 | 5.138 → 9.46 | 1.869 → 2.177 | 5.513 → 9.883 |
| `mos_fs/1.080V/-40C` | 3.096 → 3.611 | 8.738 → 18.704 | 2.921 → 3.401 | 8.413 → 18.293 | 2.521 → 2.93 | 7.825 → 17.555 | 1.896 → 2.202 | 6.972 → 16.5 | 1.052 → 1.223 | 5.852 → 15.137 | 0 → 0 | 5.218 → 14.346 | 0.534 → 0.6 | 6.475 → 15.86 | 1.472 → 1.678 | 7.48 → 17.073 | 2.198 → 2.509 | 8.211 → 17.972 | 2.7 → 3.085 | 8.682 → 18.549 |
| `mos_fs/1.080V/27C` | 2.871 → 3.327 | 8.648 → 18.36 | 2.708 → 3.134 | 8.356 → 17.99 | 2.335 → 2.701 | 7.827 → 17.327 | 1.756 → 2.03 | 7.055 → 16.375 | 0.975 → 1.128 | 6.051 → 15.144 | 0 → 0 | 5.485 → 14.431 | 0.494 → 0.552 | 6.617 → 15.805 | 1.362 → 1.545 | 7.522 → 16.903 | 2.033 → 2.309 | 8.188 → 17.716 | 2.499 → 2.838 | 8.615 → 18.238 |
| `mos_fs/1.080V/125C` | 2.565 → 2.977 | 6.471 → 13.967 | 2.42 → 2.804 | 6.224 → 13.653 | 2.088 → 2.414 | 5.772 → 13.086 | 1.572 → 1.81 | 5.119 → 12.269 | 0.874 → 1.006 | 4.269 → 11.21 | 0 → 0 | 3.796 → 10.607 | 0.445 → 0.496 | 4.763 → 11.795 | 1.224 → 1.384 | 5.535 → 12.746 | 1.824 → 2.069 | 6.108 → 13.451 | 2.241 → 2.548 | 6.478 → 13.903 |
| `mos_fs/1.200V/-40C` | 3.077 → 3.595 | 6.903 → 15.556 | 2.899 → 3.384 | 6.572 → 15.15 | 2.495 → 2.911 | 5.974 → 14.42 | 1.871 → 2.183 | 5.115 → 13.371 | 1.036 → 1.209 | 4.016 → 12.014 | 0 → 0 | 3.434 → 11.233 | 0.519 → 0.589 | 4.636 → 12.744 | 1.444 → 1.656 | 5.641 → 13.956 | 2.162 → 2.483 | 6.39 → 14.852 | 2.664 → 3.059 | 6.875 → 15.427 |
| `mos_fs/1.200V/27C` | 2.955 → 3.308 | 7.307 → 15.181 | 2.785 → 3.115 | 7.011 → 14.828 | 2.399 → 2.682 | 6.474 → 14.188 | 1.8 → 2.014 | 5.699 → 13.27 | 0.995 → 1.117 | 4.717 → 12.079 | 0 → 0 | 4.176 → 11.396 | 0.498 → 0.545 | 5.272 → 12.727 | 1.391 → 1.529 | 6.18 → 13.792 | 2.082 → 2.289 | 6.857 → 14.581 | 2.563 → 2.817 | 7.295 → 15.086 |
| `mos_fs/1.200V/125C` | 2.566 → 2.892 | 6.519 → 12.38 | 2.421 → 2.726 | 6.278 → 12.089 | 2.088 → 2.35 | 5.836 → 11.562 | 1.571 → 1.768 | 5.197 → 10.804 | 0.873 → 0.983 | 4.363 → 9.819 | 0 → 0 | 3.902 → 9.259 | 0.445 → 0.484 | 4.852 → 10.369 | 1.223 → 1.352 | 5.61 → 11.255 | 1.824 → 2.017 | 6.173 → 11.913 | 2.241 → 2.478 | 6.536 → 12.336 |
| `mos_fs/1.320V/-40C` | 2.307 → 2.847 | 5.829 → 12.601 | 2.169 → 2.664 | 5.612 → 12.258 | 1.855 → 2.282 | 5.215 → 11.649 | 1.37 → 1.711 | 4.645 → 10.779 | 0.733 → 0.947 | 3.908 → 9.659 | 0 → 0 | 3.503 → 9.02 | 0.364 → 0.456 | 4.34 → 10.27 | 1.031 → 1.289 | 5.014 → 11.276 | 1.588 → 1.935 | 5.518 → 12.026 | 1.976 → 2.383 | 5.845 → 12.509 |
| `mos_fs/1.320V/27C` | 2.447 → 3.053 | 7.301 → 13.579 | 2.299 → 2.869 | 7.059 → 13.246 | 1.964 → 2.457 | 6.619 → 12.646 | 1.446 → 1.822 | 5.99 → 11.785 | 0.779 → 0.989 | 5.248 → 10.701 | 0 → 0 | 4.841 → 10.101 | 0.389 → 0.479 | 5.685 → 11.284 | 1.086 → 1.357 | 6.398 → 12.286 | 1.683 → 2.077 | 6.959 → 13.03 | 2.098 → 2.578 | 7.323 → 13.509 |
| `mos_fs/1.320V/125C` | 2.497 → 2.897 | 7.511 → 12.221 | 2.35 → 2.73 | 7.278 → 11.942 | 2.013 → 2.353 | 6.849 → 11.435 | 1.49 → 1.769 | 6.241 → 10.704 | 0.827 → 0.983 | 5.47 → 9.753 | 0 → 0 | 5.05 → 9.222 | 0.42 → 0.485 | 5.931 → 10.291 | 1.158 → 1.352 | 6.644 → 11.149 | 1.743 → 2.02 | 7.194 → 11.784 | 2.165 → 2.483 | 7.551 → 12.194 |

### column-skew leg: the TX rails at D19's slot during the edge, centre_alternate

| Corner | VDDIO min (V) | VSS max (V) |
|---|---|---|
| `mos_tt/1.080V/-40C` | 1.0713 → 1.0715 | 0.0090748 → 0.0087365 |
| `mos_tt/1.080V/27C` | 1.0715 → 1.0716 | 0.0090691 → 0.0087266 |
| `mos_tt/1.080V/125C` | 1.0717 → 1.0719 | 0.0087471 → 0.00844 |
| `mos_tt/1.200V/-40C` | 1.1879 → 1.1881 | 0.01277 → 0.012309 |
| `mos_tt/1.200V/27C` | 1.1884 → 1.1886 | 0.012393 → 0.011939 |
| `mos_tt/1.200V/125C` | 1.189 → 1.1892 | 0.011602 → 0.011172 |
| `mos_tt/1.320V/-40C` | 1.3044 → 1.3046 | 0.016608 → 0.016074 |
| `mos_tt/1.320V/27C` | 1.3051 → 1.3054 | 0.015853 → 0.01532 |
| `mos_tt/1.320V/125C` | 1.306 → 1.3063 | 0.014605 → 0.014088 |
| `mos_ss/1.080V/-40C` | 1.0728 → 1.073 | 0.0072248 → 0.0070125 |
| `mos_ss/1.080V/27C` | 1.073 → 1.0731 | 0.0071818 → 0.0069622 |
| `mos_ss/1.080V/125C` | 1.0732 → 1.0733 | 0.0069852 → 0.0067647 |
| `mos_ss/1.200V/-40C` | 1.1897 → 1.1898 | 0.010464 → 0.010087 |
| `mos_ss/1.200V/27C` | 1.1902 → 1.1903 | 0.010074 → 0.0097087 |
| `mos_ss/1.200V/125C` | 1.1907 → 1.1909 | 0.0094258 → 0.0091142 |
| `mos_ss/1.320V/-40C` | 1.3063 → 1.3065 | 0.013932 → 0.013453 |
| `mos_ss/1.320V/27C` | 1.3071 → 1.3073 | 0.013141 → 0.01269 |
| `mos_ss/1.320V/125C` | 1.308 → 1.3082 | 0.012015 → 0.011622 |
| `mos_ff/1.080V/-40C` | 1.0695 → 1.0696 | 0.011459 → 0.011052 |
| `mos_ff/1.080V/27C` | 1.0697 → 1.0699 | 0.011352 → 0.01094 |
| `mos_ff/1.080V/125C` | 1.07 → 1.0702 | 0.010815 → 0.010429 |
| `mos_ff/1.200V/-40C` | 1.1859 → 1.1861 | 0.015488 → 0.015021 |
| `mos_ff/1.200V/27C` | 1.1863 → 1.1866 | 0.015024 → 0.014547 |
| `mos_ff/1.200V/125C` | 1.187 → 1.1873 | 0.014026 → 0.013564 |
| `mos_ff/1.320V/-40C` | 1.3024 → 1.3025 | 0.019568 → 0.019038 |
| `mos_ff/1.320V/27C` | 1.303 → 1.3033 | 0.018789 → 0.018233 |
| `mos_ff/1.320V/125C` | 1.3039 → 1.3043 | 0.017423 → 0.016852 |
| `mos_sf/1.080V/-40C` | 1.0711 → 1.0712 | 0.0087087 → 0.0084233 |
| `mos_sf/1.080V/27C` | 1.0712 → 1.0713 | 0.0086744 → 0.0083926 |
| `mos_sf/1.080V/125C` | 1.0715 → 1.0716 | 0.0083816 → 0.0081239 |
| `mos_sf/1.200V/-40C` | 1.1875 → 1.1877 | 0.012354 → 0.011955 |
| `mos_sf/1.200V/27C` | 1.188 → 1.1882 | 0.011955 → 0.011566 |
| `mos_sf/1.200V/125C` | 1.1887 → 1.1889 | 0.0112 → 0.010842 |
| `mos_sf/1.320V/-40C` | 1.3038 → 1.3041 | 0.016148 → 0.015699 |
| `mos_sf/1.320V/27C` | 1.3046 → 1.3049 | 0.015369 → 0.014931 |
| `mos_sf/1.320V/125C` | 1.3057 → 1.306 | 0.014165 → 0.01375 |
| `mos_fs/1.080V/-40C` | 1.0717 → 1.0718 | 0.0095252 → 0.0091364 |
| `mos_fs/1.080V/27C` | 1.0719 → 1.072 | 0.0094685 → 0.0090657 |
| `mos_fs/1.080V/125C` | 1.072 → 1.0722 | 0.0090756 → 0.0087067 |
| `mos_fs/1.200V/-40C` | 1.1884 → 1.1885 | 0.01332 → 0.012783 |
| `mos_fs/1.200V/27C` | 1.1888 → 1.189 | 0.012877 → 0.012341 |
| `mos_fs/1.200V/125C` | 1.1893 → 1.1896 | 0.01196 → 0.011474 |
| `mos_fs/1.320V/-40C` | 1.3049 → 1.3051 | 0.017182 → 0.01659 |
| `mos_fs/1.320V/27C` | 1.3054 → 1.3058 | 0.016369 → 0.015758 |
| `mos_fs/1.320V/125C` | 1.3061 → 1.3067 | 0.014991 → 0.014392 |

### column-skew leg: arrivals, both_all_rise, relative to that side's earliest lane

| Corner | D0 (ps) | D1 (ps) | D2 (ps) | D3 (ps) | D4 (ps) | D5 (ps) | D6 (ps) | D7 (ps) | D8 (ps) | D9 (ps) | D10 (ps) | D11 (ps) | D12 (ps) | D13 (ps) | D14 (ps) | D15 (ps) | D16 (ps) | D17 (ps) | D18 (ps) | D19 (ps) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/1.080V/-40C` | 0 → 0 | 0.604 → 0.755 | 1.157 → 1.446 | 1.658 → 2.072 | 2.107 → 2.632 | 2.501 → 3.127 | 2.84 → 3.553 | 3.123 → 3.908 | 3.35 → 4.191 | 3.521 → 4.402 | 3.634 → 4.54 | 3.634 → 4.54 | 3.521 → 4.402 | 3.35 → 4.191 | 3.123 → 3.908 | 2.84 → 3.553 | 2.501 → 3.127 | 2.107 → 2.632 | 1.658 → 2.072 | 1.157 → 1.446 |
| `mos_tt/1.080V/27C` | 0 → 0 | 0.568 → 0.706 | 1.089 → 1.353 | 1.56 → 1.938 | 1.981 → 2.46 | 2.352 → 2.918 | 2.67 → 3.311 | 2.936 → 3.638 | 3.149 → 3.899 | 3.309 → 4.093 | 3.415 → 4.22 | 3.415 → 4.22 | 3.309 → 4.093 | 3.149 → 3.899 | 2.936 → 3.638 | 2.67 → 3.311 | 2.352 → 2.918 | 1.981 → 2.46 | 1.56 → 1.938 | 1.089 → 1.353 |
| `mos_tt/1.080V/125C` | 0 → 0 | 0.505 → 0.623 | 0.966 → 1.192 | 1.384 → 1.706 | 1.757 → 2.165 | 2.086 → 2.568 | 2.368 → 2.913 | 2.603 → 3.201 | 2.791 → 3.43 | 2.932 → 3.603 | 3.026 → 3.716 | 3.026 → 3.716 | 2.932 → 3.603 | 2.791 → 3.43 | 2.603 → 3.201 | 2.368 → 2.913 | 2.086 → 2.568 | 1.757 → 2.165 | 1.384 → 1.706 | 0.966 → 1.192 |
| `mos_tt/1.200V/-40C` | 0 → 0 | 0.57 → 0.722 | 1.094 → 1.384 | 1.569 → 1.985 | 1.995 → 2.523 | 2.37 → 2.996 | 2.694 → 3.402 | 2.964 → 3.742 | 3.181 → 4.014 | 3.344 → 4.22 | 3.451 → 4.354 | 3.451 → 4.354 | 3.344 → 4.22 | 3.181 → 4.014 | 2.964 → 3.742 | 2.694 → 3.402 | 2.37 → 2.996 | 1.995 → 2.523 | 1.569 → 1.985 | 1.094 → 1.384 |
| `mos_tt/1.200V/27C` | 0 → 0 | 0.548 → 0.676 | 1.051 → 1.3 | 1.52 → 1.871 | 1.939 → 2.381 | 2.307 → 2.83 | 2.625 → 3.215 | 2.89 → 3.536 | 3.102 → 3.792 | 3.261 → 3.982 | 3.366 → 4.106 | 3.366 → 4.106 | 3.261 → 3.982 | 3.102 → 3.792 | 2.89 → 3.536 | 2.625 → 3.215 | 2.307 → 2.83 | 1.939 → 2.381 | 1.52 → 1.871 | 1.051 → 1.3 |
| `mos_tt/1.200V/125C` | 0 → 0 | 0.499 → 0.607 | 0.956 → 1.163 | 1.369 → 1.665 | 1.738 → 2.113 | 2.062 → 2.507 | 2.341 → 2.844 | 2.574 → 3.126 | 2.76 → 3.35 | 2.9 → 3.517 | 2.992 → 3.626 | 2.992 → 3.626 | 2.9 → 3.517 | 2.76 → 3.35 | 2.574 → 3.126 | 2.341 → 2.844 | 2.062 → 2.507 | 1.738 → 2.113 | 1.369 → 1.665 | 0.956 → 1.163 |
| `mos_tt/1.320V/-40C` | 0 → 0 | 0.449 → 0.574 | 0.86 → 1.102 | 1.234 → 1.58 | 1.569 → 2.007 | 1.864 → 2.412 | 2.118 → 2.763 | 2.33 → 3.056 | 2.5 → 3.29 | 2.627 → 3.463 | 2.711 → 3.577 | 2.711 → 3.577 | 2.627 → 3.463 | 2.5 → 3.29 | 2.33 → 3.056 | 2.118 → 2.763 | 1.864 → 2.412 | 1.569 → 2.007 | 1.234 → 1.58 | 0.86 → 1.102 |
| `mos_tt/1.320V/27C` | 0 → 0 | 0.442 → 0.595 | 0.847 → 1.142 | 1.234 → 1.637 | 1.592 → 2.081 | 1.907 → 2.497 | 2.177 → 2.854 | 2.403 → 3.152 | 2.584 → 3.39 | 2.719 → 3.566 | 2.808 → 3.681 | 2.808 → 3.681 | 2.719 → 3.566 | 2.584 → 3.39 | 2.403 → 3.152 | 2.177 → 2.854 | 1.907 → 2.497 | 1.592 → 2.081 | 1.234 → 1.637 | 0.847 → 1.142 |
| `mos_tt/1.320V/125C` | 0 → 0 | 0.46 → 0.579 | 0.881 → 1.11 | 1.263 → 1.59 | 1.604 → 2.028 | 1.904 → 2.415 | 2.162 → 2.747 | 2.387 → 3.024 | 2.571 → 3.245 | 2.708 → 3.409 | 2.799 → 3.516 | 2.799 → 3.516 | 2.708 → 3.409 | 2.571 → 3.245 | 2.387 → 3.024 | 2.162 → 2.747 | 1.904 → 2.415 | 1.604 → 2.028 | 1.263 → 1.59 | 0.881 → 1.11 |
| `mos_ss/1.080V/-40C` | 0 → 0 | 0.671 → 0.853 | 1.285 → 1.632 | 1.841 → 2.338 | 2.338 → 2.967 | 2.774 → 3.52 | 3.149 → 3.994 | 3.465 → 4.389 | 3.718 → 4.703 | 3.907 → 4.94 | 4.032 → 5.094 | 4.032 → 5.094 | 3.907 → 4.94 | 3.718 → 4.703 | 3.465 → 4.389 | 3.149 → 3.994 | 2.774 → 3.52 | 2.338 → 2.967 | 1.841 → 2.338 | 1.285 → 1.632 |
| `mos_ss/1.080V/27C` | 0 → 0 | 0.634 → 0.793 | 1.213 → 1.526 | 1.737 → 2.188 | 2.204 → 2.778 | 2.614 → 3.296 | 2.966 → 3.74 | 3.26 → 4.11 | 3.494 → 4.404 | 3.669 → 4.622 | 3.785 → 4.764 | 3.785 → 4.764 | 3.669 → 4.622 | 3.494 → 4.404 | 3.26 → 4.11 | 2.966 → 3.74 | 2.614 → 3.296 | 2.204 → 2.778 | 1.737 → 2.188 | 1.213 → 1.526 |
| `mos_ss/1.080V/125C` | 0 → 0 | 0.561 → 0.703 | 1.073 → 1.345 | 1.536 → 1.926 | 1.949 → 2.443 | 2.317 → 2.896 | 2.634 → 3.285 | 2.897 → 3.612 | 3.108 → 3.872 | 3.265 → 4.066 | 3.369 → 4.191 | 3.369 → 4.191 | 3.265 → 4.066 | 3.108 → 3.872 | 2.897 → 3.612 | 2.634 → 3.285 | 2.317 → 2.896 | 1.949 → 2.443 | 1.536 → 1.926 | 1.073 → 1.345 |
| `mos_ss/1.200V/-40C` | 0 → 0 | 0.634 → 0.774 | 1.215 → 1.484 | 1.743 → 2.127 | 2.215 → 2.701 | 2.63 → 3.206 | 2.984 → 3.639 | 3.279 → 4 | 3.515 → 4.288 | 3.692 → 4.501 | 3.808 → 4.641 | 3.808 → 4.641 | 3.692 → 4.501 | 3.515 → 4.288 | 3.279 → 4 | 2.984 → 3.639 | 2.63 → 3.206 | 2.215 → 2.701 | 1.743 → 2.127 | 1.215 → 1.484 |
| `mos_ss/1.200V/27C` | 0 → 0 | 0.585 → 0.718 | 1.121 → 1.376 | 1.606 → 1.97 | 2.04 → 2.501 | 2.421 → 2.967 | 2.749 → 3.366 | 3.023 → 3.698 | 3.241 → 3.963 | 3.403 → 4.159 | 3.51 → 4.286 | 3.51 → 4.286 | 3.403 → 4.159 | 3.241 → 3.963 | 3.023 → 3.698 | 2.749 → 3.366 | 2.421 → 2.967 | 2.04 → 2.501 | 1.606 → 1.97 | 1.121 → 1.376 |
| `mos_ss/1.200V/125C` | 0 → 0 | 0.514 → 0.631 | 0.985 → 1.208 | 1.412 → 1.729 | 1.792 → 2.194 | 2.126 → 2.604 | 2.413 → 2.956 | 2.652 → 3.248 | 2.843 → 3.481 | 2.986 → 3.653 | 3.079 → 3.765 | 3.079 → 3.765 | 2.986 → 3.653 | 2.843 → 3.481 | 2.652 → 3.248 | 2.413 → 2.956 | 2.126 → 2.604 | 1.792 → 2.194 | 1.412 → 1.729 | 0.985 → 1.208 |
| `mos_ss/1.320V/-40C` | 0 → 0 | 0.536 → 0.716 | 1.029 → 1.373 | 1.475 → 1.969 | 1.875 → 2.503 | 2.227 → 2.972 | 2.557 → 3.375 | 2.832 → 3.711 | 3.052 → 3.99 | 3.216 → 4.197 | 3.324 → 4.331 | 3.324 → 4.331 | 3.216 → 4.197 | 3.052 → 3.99 | 2.832 → 3.711 | 2.557 → 3.375 | 2.227 → 2.972 | 1.875 → 2.503 | 1.475 → 1.969 | 1.029 → 1.373 |
| `mos_ss/1.320V/27C` | 0 → 0 | 0.543 → 0.686 | 1.062 → 1.326 | 1.537 → 1.905 | 1.962 → 2.423 | 2.335 → 2.877 | 2.655 → 3.267 | 2.923 → 3.592 | 3.137 → 3.85 | 3.296 → 4.042 | 3.401 → 4.166 | 3.401 → 4.166 | 3.296 → 4.042 | 3.137 → 3.85 | 2.923 → 3.592 | 2.655 → 3.267 | 2.335 → 2.877 | 1.962 → 2.423 | 1.537 → 1.905 | 1.062 → 1.326 |
| `mos_ss/1.320V/125C` | 0 → 0 | 0.51 → 0.616 | 0.976 → 1.181 | 1.398 → 1.691 | 1.775 → 2.146 | 2.106 → 2.545 | 2.39 → 2.888 | 2.627 → 3.175 | 2.816 → 3.404 | 2.957 → 3.573 | 3.049 → 3.683 | 3.049 → 3.683 | 2.957 → 3.573 | 2.816 → 3.404 | 2.627 → 3.175 | 2.39 → 2.888 | 2.106 → 2.545 | 1.775 → 2.146 | 1.398 → 1.691 | 0.976 → 1.181 |
| `mos_ff/1.080V/-40C` | 0 → 0 | 0.567 → 0.707 | 1.088 → 1.355 | 1.561 → 1.944 | 1.985 → 2.471 | 2.359 → 2.936 | 2.682 → 3.336 | 2.952 → 3.671 | 3.17 → 3.94 | 3.334 → 4.141 | 3.443 → 4.274 | 3.443 → 4.274 | 3.334 → 4.141 | 3.17 → 3.94 | 2.952 → 3.671 | 2.682 → 3.336 | 2.359 → 2.936 | 1.985 → 2.471 | 1.561 → 1.944 | 1.088 → 1.355 |
| `mos_ff/1.080V/27C` | 0 → 0 | 0.541 → 0.665 | 1.036 → 1.275 | 1.486 → 1.828 | 1.889 → 2.322 | 2.243 → 2.757 | 2.549 → 3.131 | 2.805 → 3.444 | 3.01 → 3.693 | 3.165 → 3.88 | 3.268 → 4.003 | 3.268 → 4.003 | 3.165 → 3.88 | 3.01 → 3.693 | 2.805 → 3.444 | 2.549 → 3.131 | 2.243 → 2.757 | 1.889 → 2.322 | 1.486 → 1.828 | 1.036 → 1.275 |
| `mos_ff/1.080V/125C` | 0 → 0 | 0.48 → 0.589 | 0.92 → 1.127 | 1.319 → 1.614 | 1.675 → 2.052 | 1.989 → 2.437 | 2.259 → 2.767 | 2.486 → 3.043 | 2.667 → 3.263 | 2.804 → 3.427 | 2.895 → 3.535 | 2.895 → 3.535 | 2.804 → 3.427 | 2.667 → 3.263 | 2.486 → 3.043 | 2.259 → 2.767 | 1.989 → 2.437 | 1.675 → 2.052 | 1.319 → 1.614 | 0.92 → 1.127 |
| `mos_ff/1.200V/-40C` | 0 → 0 | 0.467 → 0.593 | 0.895 → 1.138 | 1.284 → 1.633 | 1.633 → 2.076 | 1.941 → 2.486 | 2.206 → 2.844 | 2.428 → 3.143 | 2.607 → 3.383 | 2.741 → 3.562 | 2.831 → 3.68 | 2.831 → 3.68 | 2.741 → 3.562 | 2.607 → 3.383 | 2.428 → 3.143 | 2.206 → 2.844 | 1.941 → 2.486 | 1.633 → 2.076 | 1.284 → 1.633 | 0.895 → 1.138 |
| `mos_ff/1.200V/27C` | 0 → 0 | 0.458 → 0.609 | 0.878 → 1.168 | 1.26 → 1.676 | 1.602 → 2.13 | 1.903 → 2.529 | 2.163 → 2.873 | 2.381 → 3.161 | 2.555 → 3.391 | 2.687 → 3.563 | 2.774 → 3.676 | 2.774 → 3.676 | 2.687 → 3.563 | 2.555 → 3.391 | 2.381 → 3.161 | 2.163 → 2.873 | 1.903 → 2.529 | 1.602 → 2.13 | 1.26 → 1.676 | 0.878 → 1.168 |
| `mos_ff/1.200V/125C` | 0 → 0 | 0.45 → 0.565 | 0.862 → 1.082 | 1.236 → 1.551 | 1.571 → 1.97 | 1.865 → 2.339 | 2.119 → 2.657 | 2.332 → 2.928 | 2.51 → 3.145 | 2.645 → 3.306 | 2.734 → 3.413 | 2.734 → 3.413 | 2.645 → 3.306 | 2.51 → 3.145 | 2.332 → 2.928 | 2.119 → 2.657 | 1.865 → 2.339 | 1.571 → 1.97 | 1.236 → 1.551 | 0.862 → 1.082 |
| `mos_ff/1.320V/-40C` | 0 → 0 | 0.385 → 0.469 | 0.739 → 0.901 | 1.06 → 1.303 | 1.348 → 1.677 | 1.602 → 2.008 | 1.822 → 2.292 | 2.005 → 2.529 | 2.153 → 2.719 | 2.264 → 2.861 | 2.338 → 2.955 | 2.338 → 2.955 | 2.264 → 2.861 | 2.153 → 2.719 | 2.005 → 2.529 | 1.822 → 2.292 | 1.602 → 2.008 | 1.348 → 1.677 | 1.06 → 1.303 | 0.739 → 0.901 |
| `mos_ff/1.320V/27C` | 0 → 0 | 0.381 → 0.487 | 0.73 → 0.935 | 1.047 → 1.341 | 1.331 → 1.705 | 1.594 → 2.026 | 1.827 → 2.302 | 2.022 → 2.55 | 2.179 → 2.748 | 2.297 → 2.896 | 2.375 → 2.993 | 2.375 → 2.993 | 2.297 → 2.896 | 2.179 → 2.748 | 2.022 → 2.55 | 1.827 → 2.302 | 1.594 → 2.026 | 1.331 → 1.705 | 1.047 → 1.341 | 0.73 → 0.935 |
| `mos_ff/1.320V/125C` | 0 → 0 | 0.387 → 0.516 | 0.759 → 0.989 | 1.106 → 1.418 | 1.417 → 1.802 | 1.691 → 2.139 | 1.927 → 2.43 | 2.125 → 2.672 | 2.283 → 2.866 | 2.403 → 3.011 | 2.482 → 3.107 | 2.482 → 3.107 | 2.403 → 3.011 | 2.283 → 2.866 | 2.125 → 2.672 | 1.927 → 2.43 | 1.691 → 2.139 | 1.417 → 1.802 | 1.106 → 1.418 | 0.759 → 0.989 |
| `mos_sf/1.080V/-40C` | 0 → 0 | 0.552 → 0.7 | 1.058 → 1.341 | 1.517 → 1.923 | 1.928 → 2.442 | 2.29 → 2.9 | 2.602 → 3.293 | 2.864 → 3.622 | 3.074 → 3.885 | 3.234 → 4.083 | 3.341 → 4.214 | 3.341 → 4.214 | 3.234 → 4.083 | 3.074 → 3.885 | 2.864 → 3.622 | 2.602 → 3.293 | 2.29 → 2.9 | 1.928 → 2.442 | 1.517 → 1.923 | 1.058 → 1.341 |
| `mos_sf/1.080V/27C` | 0 → 0 | 0.522 → 0.651 | 1.002 → 1.248 | 1.437 → 1.788 | 1.827 → 2.271 | 2.169 → 2.696 | 2.464 → 3.065 | 2.711 → 3.372 | 2.909 → 3.619 | 3.057 → 3.803 | 3.157 → 3.924 | 3.157 → 3.924 | 3.057 → 3.803 | 2.909 → 3.619 | 2.711 → 3.372 | 2.464 → 3.065 | 2.169 → 2.696 | 1.827 → 2.271 | 1.437 → 1.788 | 1.002 → 1.248 |
| `mos_sf/1.080V/125C` | 0 → 0 | 0.47 → 0.581 | 0.901 → 1.112 | 1.29 → 1.593 | 1.638 → 2.027 | 1.944 → 2.407 | 2.207 → 2.734 | 2.427 → 3.006 | 2.604 → 3.224 | 2.736 → 3.386 | 2.825 → 3.494 | 2.825 → 3.494 | 2.736 → 3.386 | 2.604 → 3.224 | 2.427 → 3.006 | 2.207 → 2.734 | 1.944 → 2.407 | 1.638 → 2.027 | 1.29 → 1.593 | 0.901 → 1.112 |
| `mos_sf/1.200V/-40C` | 0 → 0 | 0.501 → 0.641 | 0.961 → 1.229 | 1.379 → 1.764 | 1.765 → 2.243 | 2.108 → 2.674 | 2.404 → 3.047 | 2.653 → 3.358 | 2.853 → 3.608 | 3.003 → 3.794 | 3.104 → 3.917 | 3.104 → 3.917 | 3.003 → 3.794 | 2.853 → 3.608 | 2.653 → 3.358 | 2.404 → 3.047 | 2.108 → 2.674 | 1.765 → 2.243 | 1.379 → 1.764 | 0.961 → 1.229 |
| `mos_sf/1.200V/27C` | 0 → 0 | 0.499 → 0.62 | 0.957 → 1.188 | 1.372 → 1.703 | 1.744 → 2.164 | 2.072 → 2.569 | 2.354 → 2.917 | 2.591 → 3.208 | 2.781 → 3.441 | 2.923 → 3.614 | 3.019 → 3.729 | 3.019 → 3.729 | 2.923 → 3.614 | 2.781 → 3.441 | 2.591 → 3.208 | 2.354 → 2.917 | 2.072 → 2.569 | 1.744 → 2.164 | 1.372 → 1.703 | 0.957 → 1.188 |
| `mos_sf/1.200V/125C` | 0 → 0 | 0.455 → 0.56 | 0.872 → 1.072 | 1.25 → 1.535 | 1.587 → 1.949 | 1.884 → 2.313 | 2.14 → 2.625 | 2.353 → 2.888 | 2.524 → 3.098 | 2.653 → 3.255 | 2.738 → 3.358 | 2.738 → 3.358 | 2.653 → 3.255 | 2.524 → 3.098 | 2.353 → 2.888 | 2.14 → 2.625 | 1.884 → 2.313 | 1.587 → 1.949 | 1.25 → 1.535 | 0.872 → 1.072 |
| `mos_sf/1.320V/-40C` | 0 → 0 | 0.399 → 0.521 | 0.767 → 1.027 | 1.101 → 1.485 | 1.413 → 1.896 | 1.691 → 2.258 | 1.931 → 2.569 | 2.131 → 2.829 | 2.293 → 3.038 | 2.414 → 3.193 | 2.495 → 3.296 | 2.495 → 3.296 | 2.414 → 3.193 | 2.293 → 3.038 | 2.131 → 2.829 | 1.931 → 2.569 | 1.691 → 2.258 | 1.413 → 1.896 | 1.101 → 1.485 | 0.767 → 1.027 |
| `mos_sf/1.320V/27C` | 0 → 0 | 0.42 → 0.53 | 0.806 → 1.028 | 1.156 → 1.495 | 1.469 → 1.912 | 1.746 → 2.28 | 1.984 → 2.596 | 2.183 → 2.86 | 2.343 → 3.071 | 2.463 → 3.229 | 2.543 → 3.332 | 2.543 → 3.332 | 2.463 → 3.229 | 2.343 → 3.071 | 2.183 → 2.86 | 1.984 → 2.596 | 1.746 → 2.28 | 1.469 → 1.912 | 1.156 → 1.495 | 0.806 → 1.028 |
| `mos_sf/1.320V/125C` | 0 → 0 | 0.417 → 0.525 | 0.799 → 1.006 | 1.145 → 1.452 | 1.463 → 1.853 | 1.748 → 2.204 | 1.994 → 2.507 | 2.199 → 2.759 | 2.364 → 2.96 | 2.487 → 3.11 | 2.569 → 3.209 | 2.569 → 3.209 | 2.487 → 3.11 | 2.364 → 2.96 | 2.199 → 2.759 | 1.994 → 2.507 | 1.748 → 2.204 | 1.463 → 1.853 | 1.145 → 1.452 | 0.799 → 1.006 |
| `mos_fs/1.080V/-40C` | 0 → 0 | 0.65 → 0.811 | 1.246 → 1.552 | 1.786 → 2.223 | 2.268 → 2.821 | 2.692 → 3.346 | 3.055 → 3.797 | 3.357 → 4.172 | 3.597 → 4.47 | 3.777 → 4.693 | 3.896 → 4.838 | 3.896 → 4.838 | 3.777 → 4.693 | 3.597 → 4.47 | 3.357 → 4.172 | 3.055 → 3.797 | 2.692 → 3.346 | 2.268 → 2.821 | 1.786 → 2.223 | 1.246 → 1.552 |
| `mos_fs/1.080V/27C` | 0 → 0 | 0.607 → 0.753 | 1.162 → 1.442 | 1.664 → 2.065 | 2.113 → 2.62 | 2.506 → 3.107 | 2.845 → 3.524 | 3.127 → 3.871 | 3.352 → 4.147 | 3.52 → 4.351 | 3.63 → 4.484 | 3.63 → 4.484 | 3.52 → 4.351 | 3.352 → 4.147 | 3.127 → 3.871 | 2.845 → 3.524 | 2.506 → 3.107 | 2.113 → 2.62 | 1.664 → 2.065 | 1.162 → 1.442 |
| `mos_fs/1.080V/125C` | 0 → 0 | 0.536 → 0.662 | 1.027 → 1.266 | 1.471 → 1.812 | 1.867 → 2.299 | 2.214 → 2.732 | 2.513 → 3.103 | 2.761 → 3.412 | 2.96 → 3.657 | 3.108 → 3.84 | 3.206 → 3.958 | 3.206 → 3.958 | 3.108 → 3.84 | 2.96 → 3.657 | 2.761 → 3.412 | 2.513 → 3.103 | 2.214 → 2.732 | 1.867 → 2.299 | 1.471 → 1.812 | 1.027 → 1.266 |
| `mos_fs/1.200V/-40C` | 0 → 0 | 0.651 → 0.807 | 1.248 → 1.547 | 1.79 → 2.219 | 2.275 → 2.819 | 2.701 → 3.346 | 3.068 → 3.8 | 3.375 → 4.178 | 3.62 → 4.479 | 3.803 → 4.703 | 3.924 → 4.848 | 3.924 → 4.848 | 3.803 → 4.703 | 3.62 → 4.479 | 3.375 → 4.178 | 3.068 → 3.8 | 2.701 → 3.346 | 2.275 → 2.819 | 1.79 → 2.219 | 1.248 → 1.547 |
| `mos_fs/1.200V/27C` | 0 → 0 | 0.614 → 0.746 | 1.184 → 1.43 | 1.704 → 2.049 | 2.169 → 2.602 | 2.578 → 3.088 | 2.929 → 3.505 | 3.222 → 3.852 | 3.457 → 4.128 | 3.631 → 4.333 | 3.746 → 4.466 | 3.746 → 4.466 | 3.631 → 4.333 | 3.457 → 4.128 | 3.222 → 3.852 | 2.929 → 3.505 | 2.578 → 3.088 | 2.169 → 2.602 | 1.704 → 2.049 | 1.184 → 1.43 |
| `mos_fs/1.200V/125C` | 0 → 0 | 0.537 → 0.647 | 1.027 → 1.24 | 1.471 → 1.776 | 1.867 → 2.253 | 2.215 → 2.671 | 2.514 → 3.029 | 2.763 → 3.328 | 2.963 → 3.565 | 3.112 → 3.741 | 3.21 → 3.856 | 3.21 → 3.856 | 3.112 → 3.741 | 2.963 → 3.565 | 2.763 → 3.328 | 2.514 → 3.029 | 2.215 → 2.671 | 1.867 → 2.253 | 1.471 → 1.776 | 1.027 → 1.24 |
| `mos_fs/1.320V/-40C` | 0 → 0 | 0.468 → 0.647 | 0.899 → 1.24 | 1.295 → 1.778 | 1.679 → 2.259 | 2.018 → 2.681 | 2.309 → 3.047 | 2.552 → 3.377 | 2.745 → 3.64 | 2.89 → 3.835 | 2.984 → 3.961 | 2.984 → 3.961 | 2.89 → 3.835 | 2.745 → 3.64 | 2.552 → 3.377 | 2.309 → 3.047 | 2.018 → 2.681 | 1.679 → 2.259 | 1.295 → 1.778 | 0.899 → 1.24 |
| `mos_fs/1.320V/27C` | 0 → 0 | 0.491 → 0.668 | 0.942 → 1.279 | 1.377 → 1.84 | 1.782 → 2.369 | 2.138 → 2.834 | 2.444 → 3.234 | 2.699 → 3.566 | 2.903 → 3.83 | 3.054 → 4.026 | 3.154 → 4.153 | 3.154 → 4.153 | 3.054 → 4.026 | 2.903 → 3.83 | 2.699 → 3.566 | 2.444 → 3.234 | 2.138 → 2.834 | 1.782 → 2.369 | 1.377 → 1.84 | 0.942 → 1.279 |
| `mos_fs/1.320V/125C` | 0 → 0 | 0.507 → 0.64 | 0.972 → 1.23 | 1.392 → 1.764 | 1.783 → 2.24 | 2.135 → 2.658 | 2.437 → 3.016 | 2.69 → 3.315 | 2.891 → 3.552 | 3.042 → 3.729 | 3.141 → 3.844 | 3.141 → 3.844 | 3.042 → 3.729 | 2.891 → 3.552 | 2.69 → 3.315 | 2.437 → 3.016 | 2.135 → 2.658 | 1.783 → 2.24 | 1.392 → 1.764 | 0.972 → 1.23 |

### column-skew leg: the TX rails at D19's slot during the edge, both_all_rise

| Corner | VDDIO min (V) | VSS max (V) |
|---|---|---|
| `mos_tt/1.080V/-40C` | 1.0738 → 1.0735 | 0.0011895 → 0.0011823 |
| `mos_tt/1.080V/27C` | 1.074 → 1.0737 | 0.0012001 → 0.0011906 |
| `mos_tt/1.080V/125C` | 1.0742 → 1.0739 | 0.0012215 → 0.0012055 |
| `mos_tt/1.200V/-40C` | 1.1913 → 1.191 | 0.0018183 → 0.0017713 |
| `mos_tt/1.200V/27C` | 1.1917 → 1.1914 | 0.0018072 → 0.0017624 |
| `mos_tt/1.200V/125C` | 1.1922 → 1.1919 | 0.0017974 → 0.0017422 |
| `mos_tt/1.320V/-40C` | 1.3085 → 1.3084 | 0.002625 → 0.0025208 |
| `mos_tt/1.320V/27C` | 1.3092 → 1.309 | 0.0025767 → 0.0024699 |
| `mos_tt/1.320V/125C` | 1.3101 → 1.3098 | 0.0024851 → 0.0024021 |
| `mos_ss/1.080V/-40C` | 1.0749 → 1.0747 | 0.00094067 → 0.00094753 |
| `mos_ss/1.080V/27C` | 1.075 → 1.0748 | 0.00093623 → 0.000942 |
| `mos_ss/1.080V/125C` | 1.0752 → 1.0749 | 0.00093437 → 0.00093326 |
| `mos_ss/1.200V/-40C` | 1.1926 → 1.1923 | 0.0014596 → 0.0014451 |
| `mos_ss/1.200V/27C` | 1.193 → 1.1927 | 0.0014285 → 0.0014025 |
| `mos_ss/1.200V/125C` | 1.1935 → 1.1932 | 0.0013949 → 0.0013703 |
| `mos_ss/1.320V/-40C` | 1.31 → 1.3098 | 0.0021423 → 0.0020724 |
| `mos_ss/1.320V/27C` | 1.3107 → 1.3105 | 0.0020649 → 0.0020091 |
| `mos_ss/1.320V/125C` | 1.3115 → 1.3112 | 0.0019931 → 0.001932 |
| `mos_ff/1.080V/-40C` | 1.0724 → 1.0721 | 0.0015292 → 0.0015047 |
| `mos_ff/1.080V/27C` | 1.0726 → 1.0724 | 0.0015673 → 0.0015267 |
| `mos_ff/1.080V/125C` | 1.0729 → 1.0727 | 0.0016007 → 0.0015621 |
| `mos_ff/1.200V/-40C` | 1.1896 → 1.1894 | 0.0023016 → 0.0022113 |
| `mos_ff/1.200V/27C` | 1.1901 → 1.1899 | 0.0022993 → 0.0022075 |
| `mos_ff/1.200V/125C` | 1.1907 → 1.1905 | 0.00227 → 0.0022009 |
| `mos_ff/1.320V/-40C` | 1.3068 → 1.3067 | 0.0032348 → 0.0030658 |
| `mos_ff/1.320V/27C` | 1.3075 → 1.3073 | 0.0031698 → 0.0030379 |
| `mos_ff/1.320V/125C` | 1.3084 → 1.3082 | 0.0030853 → 0.0029583 |
| `mos_sf/1.080V/-40C` | 1.0735 → 1.0732 | 0.0011746 → 0.0011848 |
| `mos_sf/1.080V/27C` | 1.0736 → 1.0733 | 0.0011903 → 0.0011852 |
| `mos_sf/1.080V/125C` | 1.0739 → 1.0736 | 0.0012128 → 0.0011986 |
| `mos_sf/1.200V/-40C` | 1.1909 → 1.1906 | 0.0017977 → 0.0017648 |
| `mos_sf/1.200V/27C` | 1.1913 → 1.191 | 0.001801 → 0.0017619 |
| `mos_sf/1.200V/125C` | 1.1918 → 1.1915 | 0.0017826 → 0.0017493 |
| `mos_sf/1.320V/-40C` | 1.308 → 1.3078 | 0.0026083 → 0.0025373 |
| `mos_sf/1.320V/27C` | 1.3087 → 1.3085 | 0.002579 → 0.0024964 |
| `mos_sf/1.320V/125C` | 1.3096 → 1.3094 | 0.0024963 → 0.0024287 |
| `mos_fs/1.080V/-40C` | 1.0742 → 1.0739 | 0.0012131 → 0.0012033 |
| `mos_fs/1.080V/27C` | 1.0743 → 1.0741 | 0.0012133 → 0.001208 |
| `mos_fs/1.080V/125C` | 1.0745 → 1.0743 | 0.0012174 → 0.001197 |
| `mos_fs/1.200V/-40C` | 1.1916 → 1.1914 | 0.001822 → 0.0017834 |
| `mos_fs/1.200V/27C` | 1.1921 → 1.1919 | 0.0017949 → 0.0017548 |
| `mos_fs/1.200V/125C` | 1.1926 → 1.1924 | 0.001761 → 0.0017129 |
| `mos_fs/1.320V/-40C` | 1.309 → 1.3088 | 0.0026101 → 0.0024927 |
| `mos_fs/1.320V/27C` | 1.3097 → 1.3095 | 0.0025345 → 0.00243 |
| `mos_fs/1.320V/125C` | 1.3105 → 1.3103 | 0.0024506 → 0.0023435 |

### column-skew leg: arrivals, both_all_fall, relative to that side's earliest lane

| Corner | D0 (ps) | D1 (ps) | D2 (ps) | D3 (ps) | D4 (ps) | D5 (ps) | D6 (ps) | D7 (ps) | D8 (ps) | D9 (ps) | D10 (ps) | D11 (ps) | D12 (ps) | D13 (ps) | D14 (ps) | D15 (ps) | D16 (ps) | D17 (ps) | D18 (ps) | D19 (ps) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/1.080V/-40C` | 0 → 0 | 0.785 → 0.892 | 1.504 → 1.71 | 2.157 → 2.452 | 2.74 → 3.116 | 3.252 → 3.698 | 3.693 → 4.198 | 4.061 → 4.616 | 4.35 → 4.951 | 4.563 → 5.202 | 4.703 → 5.369 | 4.703 → 5.369 | 4.563 → 5.202 | 4.35 → 4.951 | 4.061 → 4.616 | 3.693 → 4.198 | 3.252 → 3.698 | 2.74 → 3.116 | 2.157 → 2.452 | 1.504 → 1.71 |
| `mos_tt/1.080V/27C` | 0 → 0 | 0.732 → 0.826 | 1.399 → 1.582 | 2.003 → 2.268 | 2.542 → 2.881 | 3.015 → 3.42 | 3.421 → 3.884 | 3.76 → 4.271 | 4.03 → 4.582 | 4.231 → 4.815 | 4.362 → 4.969 | 4.362 → 4.969 | 4.231 → 4.815 | 4.03 → 4.582 | 3.76 → 4.271 | 3.421 → 3.884 | 3.015 → 3.42 | 2.542 → 2.881 | 2.003 → 2.268 | 1.399 → 1.582 |
| `mos_tt/1.080V/125C` | 0 → 0 | 0.663 → 0.751 | 1.269 → 1.442 | 1.817 → 2.067 | 2.305 → 2.625 | 2.733 → 3.114 | 3.099 → 3.535 | 3.403 → 3.885 | 3.646 → 4.165 | 3.825 → 4.374 | 3.941 → 4.512 | 3.941 → 4.512 | 3.825 → 4.374 | 3.646 → 4.165 | 3.403 → 3.885 | 3.099 → 3.535 | 2.733 → 3.114 | 2.305 → 2.625 | 1.817 → 2.067 | 1.269 → 1.442 |
| `mos_tt/1.200V/-40C` | 0 → 0 | 0.859 → 0.933 | 1.646 → 1.784 | 2.36 → 2.556 | 3.018 → 3.247 | 3.596 → 3.856 | 4.093 → 4.38 | 4.507 → 4.819 | 4.837 → 5.171 | 5.082 → 5.433 | 5.242 → 5.603 | 5.242 → 5.603 | 5.082 → 5.433 | 4.837 → 5.171 | 4.507 → 4.819 | 4.093 → 4.38 | 3.596 → 3.856 | 3.018 → 3.247 | 2.36 → 2.556 | 1.646 → 1.784 |
| `mos_tt/1.200V/27C` | 0 → 0 | 0.785 → 0.832 | 1.503 → 1.595 | 2.153 → 2.276 | 2.733 → 2.884 | 3.242 → 3.418 | 3.678 → 3.878 | 4.041 → 4.262 | 4.33 → 4.569 | 4.544 → 4.799 | 4.683 → 4.95 | 4.683 → 4.95 | 4.544 → 4.799 | 4.33 → 4.569 | 4.041 → 4.262 | 3.678 → 3.878 | 3.242 → 3.418 | 2.733 → 2.884 | 2.153 → 2.276 | 1.503 → 1.595 |
| `mos_tt/1.200V/125C` | 0 → 0 | 0.664 → 0.713 | 1.266 → 1.364 | 1.805 → 1.953 | 2.285 → 2.477 | 2.704 → 2.936 | 3.063 → 3.331 | 3.361 → 3.659 | 3.597 → 3.921 | 3.772 → 4.116 | 3.885 → 4.244 | 3.885 → 4.244 | 3.772 → 4.116 | 3.597 → 3.921 | 3.361 → 3.659 | 3.063 → 3.331 | 2.704 → 2.936 | 2.285 → 2.477 | 1.805 → 1.953 | 1.266 → 1.364 |
| `mos_tt/1.320V/-40C` | 0 → 0 | 0.631 → 0.783 | 1.209 → 1.528 | 1.732 → 2.24 | 2.198 → 2.878 | 2.608 → 3.439 | 2.959 → 3.923 | 3.251 → 4.327 | 3.506 → 4.651 | 3.702 → 4.893 | 3.828 → 5.053 | 3.828 → 5.053 | 3.702 → 4.893 | 3.506 → 4.651 | 3.251 → 4.327 | 2.959 → 3.923 | 2.608 → 3.439 | 2.198 → 2.878 | 1.732 → 2.24 | 1.209 → 1.528 |
| `mos_tt/1.320V/27C` | 0 → 0 | 0.637 → 0.806 | 1.218 → 1.544 | 1.744 → 2.214 | 2.213 → 2.812 | 2.642 → 3.339 | 3.033 → 3.792 | 3.358 → 4.172 | 3.616 → 4.485 | 3.806 → 4.718 | 3.929 → 4.871 | 3.929 → 4.871 | 3.806 → 4.718 | 3.616 → 4.485 | 3.358 → 4.172 | 3.033 → 3.792 | 2.642 → 3.339 | 2.213 → 2.812 | 1.744 → 2.214 | 1.218 → 1.544 |
| `mos_tt/1.320V/125C` | 0 → 0 | 0.661 → 0.706 | 1.264 → 1.351 | 1.807 → 1.934 | 2.29 → 2.454 | 2.713 → 2.909 | 3.074 → 3.3 | 3.374 → 3.624 | 3.612 → 3.883 | 3.791 → 4.075 | 3.906 → 4.2 | 3.906 → 4.2 | 3.791 → 4.075 | 3.612 → 3.883 | 3.374 → 3.624 | 3.074 → 3.3 | 2.713 → 2.909 | 2.29 → 2.454 | 1.807 → 1.934 | 1.264 → 1.351 |
| `mos_ss/1.080V/-40C` | 0 → 0 | 0.817 → 0.997 | 1.571 → 1.926 | 2.254 → 2.768 | 2.865 → 3.521 | 3.402 → 4.183 | 3.864 → 4.754 | 4.249 → 5.232 | 4.558 → 5.616 | 4.788 → 5.906 | 4.94 → 6.103 | 4.94 → 6.103 | 4.788 → 5.906 | 4.558 → 5.616 | 4.249 → 5.232 | 3.864 → 4.754 | 3.402 → 4.183 | 2.865 → 3.521 | 2.254 → 2.768 | 1.571 → 1.926 |
| `mos_ss/1.080V/27C` | 0 → 0 | 0.762 → 0.924 | 1.46 → 1.77 | 2.093 → 2.536 | 2.659 → 3.221 | 3.156 → 3.823 | 3.583 → 4.342 | 3.94 → 4.776 | 4.228 → 5.127 | 4.444 → 5.393 | 4.585 → 5.571 | 4.585 → 5.571 | 4.444 → 5.393 | 4.228 → 5.127 | 3.94 → 4.776 | 3.583 → 4.342 | 3.156 → 3.823 | 2.659 → 3.221 | 2.093 → 2.536 | 1.46 → 1.77 |
| `mos_ss/1.080V/125C` | 0 → 0 | 0.712 → 0.817 | 1.363 → 1.569 | 1.952 → 2.252 | 2.478 → 2.861 | 2.939 → 3.397 | 3.335 → 3.857 | 3.667 → 4.241 | 3.932 → 4.548 | 4.128 → 4.778 | 4.257 → 4.931 | 4.257 → 4.931 | 4.128 → 4.778 | 3.932 → 4.548 | 3.667 → 4.241 | 3.335 → 3.857 | 2.939 → 3.397 | 2.478 → 2.861 | 1.952 → 2.252 | 1.363 → 1.569 |
| `mos_ss/1.200V/-40C` | 0 → 0 | 0.747 → 0.83 | 1.434 → 1.592 | 2.056 → 2.283 | 2.613 → 2.902 | 3.104 → 3.447 | 3.517 → 3.917 | 3.856 → 4.309 | 4.127 → 4.622 | 4.33 → 4.858 | 4.464 → 5.016 | 4.464 → 5.016 | 4.33 → 4.858 | 4.127 → 4.622 | 3.856 → 4.309 | 3.517 → 3.917 | 3.104 → 3.447 | 2.613 → 2.902 | 2.056 → 2.283 | 1.434 → 1.592 |
| `mos_ss/1.200V/27C` | 0 → 0 | 0.679 → 0.772 | 1.302 → 1.479 | 1.867 → 2.121 | 2.372 → 2.696 | 2.814 → 3.199 | 3.188 → 3.632 | 3.499 → 3.995 | 3.748 → 4.286 | 3.934 → 4.505 | 4.056 → 4.651 | 4.056 → 4.651 | 3.934 → 4.505 | 3.748 → 4.286 | 3.499 → 3.995 | 3.188 → 3.632 | 2.814 → 3.199 | 2.372 → 2.696 | 1.867 → 2.121 | 1.302 → 1.479 |
| `mos_ss/1.200V/125C` | 0 → 0 | 0.623 → 0.716 | 1.192 → 1.372 | 1.707 → 1.966 | 2.166 → 2.496 | 2.569 → 2.962 | 2.915 → 3.363 | 3.202 → 3.698 | 3.432 → 3.965 | 3.602 → 4.166 | 3.713 → 4.298 | 3.713 → 4.298 | 3.602 → 4.166 | 3.432 → 3.965 | 3.202 → 3.698 | 2.915 → 3.363 | 2.569 → 2.962 | 2.166 → 2.496 | 1.707 → 1.966 | 1.192 → 1.372 |
| `mos_ss/1.320V/-40C` | 0 → 0 | 0.83 → 0.879 | 1.591 → 1.687 | 2.28 → 2.415 | 2.897 → 3.051 | 3.439 → 3.612 | 3.905 → 4.096 | 4.295 → 4.501 | 4.606 → 4.826 | 4.839 → 5.071 | 4.991 → 5.234 | 4.991 → 5.234 | 4.839 → 5.071 | 4.606 → 4.826 | 4.295 → 4.501 | 3.905 → 4.096 | 3.439 → 3.612 | 2.897 → 3.051 | 2.28 → 2.415 | 1.591 → 1.687 |
| `mos_ss/1.320V/27C` | 0 → 0 | 0.729 → 0.76 | 1.397 → 1.457 | 2.001 → 2.089 | 2.541 → 2.654 | 3.014 → 3.14 | 3.421 → 3.559 | 3.76 → 3.91 | 4.031 → 4.19 | 4.233 → 4.401 | 4.365 → 4.541 | 4.365 → 4.541 | 4.233 → 4.401 | 4.031 → 4.19 | 3.76 → 3.91 | 3.421 → 3.559 | 3.014 → 3.14 | 2.541 → 2.654 | 2.001 → 2.089 | 1.397 → 1.457 |
| `mos_ss/1.320V/125C` | 0 → 0 | 0.591 → 0.665 | 1.131 → 1.273 | 1.618 → 1.822 | 2.052 → 2.314 | 2.432 → 2.745 | 2.758 → 3.116 | 3.029 → 3.425 | 3.245 → 3.672 | 3.405 → 3.856 | 3.51 → 3.978 | 3.51 → 3.978 | 3.405 → 3.856 | 3.245 → 3.672 | 3.029 → 3.425 | 2.758 → 3.116 | 2.432 → 2.745 | 2.052 → 2.314 | 1.618 → 1.822 | 1.131 → 1.273 |
| `mos_ff/1.080V/-40C` | 0 → 0 | 0.9 → 0.978 | 1.751 → 1.874 | 2.521 → 2.686 | 3.209 → 3.412 | 3.812 → 4.05 | 4.33 → 4.594 | 4.761 → 5.043 | 5.104 → 5.402 | 5.358 → 5.67 | 5.521 → 5.846 | 5.521 → 5.846 | 5.358 → 5.67 | 5.104 → 5.402 | 4.761 → 5.043 | 4.33 → 4.594 | 3.812 → 4.05 | 3.209 → 3.412 | 2.521 → 2.686 | 1.751 → 1.874 |
| `mos_ff/1.080V/27C` | 0 → 0 | 0.831 → 0.879 | 1.597 → 1.682 | 2.288 → 2.409 | 2.904 → 3.058 | 3.443 → 3.628 | 3.905 → 4.117 | 4.288 → 4.525 | 4.593 → 4.85 | 4.818 → 5.093 | 4.963 → 5.249 | 4.963 → 5.249 | 4.818 → 5.093 | 4.593 → 4.85 | 4.288 → 4.525 | 3.905 → 4.117 | 3.443 → 3.628 | 2.904 → 3.058 | 2.288 → 2.409 | 1.597 → 1.682 |
| `mos_ff/1.080V/125C` | 0 → 0 | 0.715 → 0.757 | 1.366 → 1.448 | 1.952 → 2.071 | 2.472 → 2.625 | 2.927 → 3.111 | 3.315 → 3.527 | 3.637 → 3.872 | 3.891 → 4.147 | 4.079 → 4.351 | 4.199 → 4.484 | 4.199 → 4.484 | 4.079 → 4.351 | 3.891 → 4.147 | 3.637 → 3.872 | 3.315 → 3.527 | 2.927 → 3.111 | 2.472 → 2.625 | 1.952 → 2.071 | 1.366 → 1.448 |
| `mos_ff/1.200V/-40C` | 0 → 0 | 0.606 → 0.822 | 1.232 → 1.597 | 1.797 → 2.299 | 2.301 → 2.927 | 2.743 → 3.479 | 3.12 → 3.954 | 3.434 → 4.35 | 3.683 → 4.666 | 3.865 → 4.901 | 3.982 → 5.055 | 3.982 → 5.055 | 3.865 → 4.901 | 3.683 → 4.666 | 3.434 → 4.35 | 3.12 → 3.954 | 2.743 → 3.479 | 2.301 → 2.927 | 1.797 → 2.299 | 1.232 → 1.597 |
| `mos_ff/1.200V/27C` | 0 → 0 | 0.648 → 0.775 | 1.241 → 1.489 | 1.776 → 2.187 | 2.254 → 2.81 | 2.672 → 3.357 | 3.039 → 3.826 | 3.371 → 4.217 | 3.634 → 4.529 | 3.827 → 4.761 | 3.95 → 4.912 | 3.95 → 4.912 | 3.827 → 4.761 | 3.634 → 4.529 | 3.371 → 4.217 | 3.039 → 3.826 | 2.672 → 3.357 | 2.254 → 2.81 | 1.776 → 2.187 | 1.241 → 1.489 |
| `mos_ff/1.200V/125C` | 0 → 0 | 0.67 → 0.769 | 1.281 → 1.471 | 1.845 → 2.104 | 2.37 → 2.668 | 2.828 → 3.162 | 3.218 → 3.585 | 3.541 → 3.94 | 3.796 → 4.222 | 3.983 → 4.43 | 4.102 → 4.566 | 4.102 → 4.566 | 3.983 → 4.43 | 3.796 → 4.222 | 3.541 → 3.94 | 3.218 → 3.585 | 2.828 → 3.162 | 2.37 → 2.668 | 1.845 → 2.104 | 1.281 → 1.471 |
| `mos_ff/1.320V/-40C` | 0 → 0 | 0.497 → 0.609 | 0.954 → 1.166 | 1.371 → 1.671 | 1.744 → 2.123 | 2.073 → 2.52 | 2.356 → 2.861 | 2.592 → 3.145 | 2.792 → 3.371 | 2.943 → 3.539 | 3.038 → 3.647 | 3.038 → 3.647 | 2.943 → 3.539 | 2.792 → 3.371 | 2.592 → 3.145 | 2.356 → 2.861 | 2.073 → 2.52 | 1.744 → 2.123 | 1.371 → 1.671 | 0.954 → 1.166 |
| `mos_ff/1.320V/27C` | 0 → 0 | 0.535 → 0.629 | 1.024 → 1.205 | 1.469 → 1.727 | 1.866 → 2.192 | 2.214 → 2.601 | 2.513 → 2.952 | 2.762 → 3.244 | 2.959 → 3.476 | 3.103 → 3.648 | 3.194 → 3.759 | 3.194 → 3.759 | 3.103 → 3.648 | 2.959 → 3.476 | 2.762 → 3.244 | 2.513 → 2.952 | 2.214 → 2.601 | 1.866 → 2.192 | 1.469 → 1.727 | 1.024 → 1.205 |
| `mos_ff/1.320V/125C` | 0 → 0 | 0.59 → 0.701 | 1.129 → 1.355 | 1.617 → 1.946 | 2.052 → 2.471 | 2.433 → 2.932 | 2.779 → 3.326 | 3.073 → 3.653 | 3.306 → 3.912 | 3.476 → 4.104 | 3.583 → 4.228 | 3.583 → 4.228 | 3.476 → 4.104 | 3.306 → 3.912 | 3.073 → 3.653 | 2.779 → 3.326 | 2.433 → 2.932 | 2.052 → 2.471 | 1.617 → 1.946 | 1.129 → 1.355 |
| `mos_sf/1.080V/-40C` | 0 → 0 | 0.778 → 0.899 | 1.485 → 1.723 | 2.125 → 2.472 | 2.698 → 3.141 | 3.201 → 3.729 | 3.634 → 4.235 | 3.994 → 4.659 | 4.282 → 4.998 | 4.496 → 5.251 | 4.636 → 5.42 | 4.636 → 5.42 | 4.496 → 5.251 | 4.282 → 4.998 | 3.994 → 4.659 | 3.634 → 4.235 | 3.201 → 3.729 | 2.698 → 3.141 | 2.125 → 2.472 | 1.485 → 1.723 |
| `mos_sf/1.080V/27C` | 0 → 0 | 0.737 → 0.834 | 1.407 → 1.598 | 2.009 → 2.291 | 2.547 → 2.91 | 3.019 → 3.455 | 3.425 → 3.925 | 3.763 → 4.316 | 4.032 → 4.63 | 4.232 → 4.865 | 4.362 → 5.02 | 4.362 → 5.02 | 4.232 → 4.865 | 4.032 → 4.63 | 3.763 → 4.316 | 3.425 → 3.925 | 3.019 → 3.455 | 2.547 → 2.91 | 2.009 → 2.291 | 1.407 → 1.598 |
| `mos_sf/1.080V/125C` | 0 → 0 | 0.676 → 0.768 | 1.295 → 1.471 | 1.854 → 2.106 | 2.352 → 2.673 | 2.789 → 3.176 | 3.163 → 3.608 | 3.475 → 3.968 | 3.722 → 4.256 | 3.906 → 4.47 | 4.024 → 4.611 | 4.024 → 4.611 | 3.906 → 4.47 | 3.722 → 4.256 | 3.475 → 3.968 | 3.163 → 3.608 | 2.789 → 3.176 | 2.352 → 2.673 | 1.854 → 2.106 | 1.295 → 1.471 |
| `mos_sf/1.200V/-40C` | 0 → 0 | 0.943 → 0.954 | 1.806 → 1.829 | 2.584 → 2.6 | 3.266 → 3.284 | 3.865 → 3.886 | 4.38 → 4.405 | 4.808 → 4.838 | 5.149 → 5.185 | 5.403 → 5.445 | 5.567 → 5.617 | 5.567 → 5.617 | 5.403 → 5.445 | 5.149 → 5.185 | 4.808 → 4.838 | 4.38 → 4.405 | 3.865 → 3.886 | 3.266 → 3.284 | 2.584 → 2.6 | 1.806 → 1.829 |
| `mos_sf/1.200V/27C` | 0 → 0 | 0.817 → 0.829 | 1.564 → 1.588 | 2.24 → 2.276 | 2.842 → 2.891 | 3.362 → 3.426 | 3.794 → 3.88 | 4.154 → 4.258 | 4.44 → 4.561 | 4.652 → 4.787 | 4.79 → 4.936 | 4.79 → 4.936 | 4.652 → 4.787 | 4.44 → 4.561 | 4.154 → 4.258 | 3.794 → 3.88 | 3.362 → 3.426 | 2.842 → 2.891 | 2.24 → 2.276 | 1.564 → 1.588 |
| `mos_sf/1.200V/125C` | 0 → 0 | 0.66 → 0.715 | 1.254 → 1.367 | 1.783 → 1.957 | 2.253 → 2.482 | 2.665 → 2.942 | 3.018 → 3.336 | 3.31 → 3.665 | 3.543 → 3.927 | 3.714 → 4.122 | 3.825 → 4.251 | 3.825 → 4.251 | 3.714 → 4.122 | 3.543 → 3.927 | 3.31 → 3.665 | 3.018 → 3.336 | 2.665 → 2.942 | 2.253 → 2.482 | 1.783 → 1.957 | 1.254 → 1.367 |
| `mos_sf/1.320V/-40C` | 0 → 0 | 0.656 → 0.909 | 1.353 → 1.743 | 1.981 → 2.499 | 2.541 → 3.176 | 3.031 → 3.801 | 3.449 → 4.351 | 3.797 → 4.81 | 4.072 → 5.177 | 4.275 → 5.451 | 4.405 → 5.632 | 4.405 → 5.632 | 4.275 → 5.451 | 4.072 → 5.177 | 3.797 → 4.81 | 3.449 → 4.351 | 3.031 → 3.801 | 2.541 → 3.176 | 1.981 → 2.499 | 1.353 → 1.743 |
| `mos_sf/1.320V/27C` | 0 → 0 | 0.746 → 0.864 | 1.425 → 1.669 | 2.037 → 2.4 | 2.58 → 3.052 | 3.056 → 3.626 | 3.462 → 4.119 | 3.799 → 4.531 | 4.066 → 4.86 | 4.262 → 5.106 | 4.388 → 5.267 | 4.388 → 5.267 | 4.262 → 5.106 | 4.066 → 4.86 | 3.799 → 4.531 | 3.462 → 4.119 | 3.056 → 3.626 | 2.58 → 3.052 | 2.037 → 2.4 | 1.425 → 1.669 |
| `mos_sf/1.320V/125C` | 0 → 0 | 0.687 → 0.709 | 1.312 → 1.356 | 1.874 → 1.94 | 2.374 → 2.46 | 2.81 → 2.916 | 3.183 → 3.307 | 3.492 → 3.633 | 3.737 → 3.892 | 3.917 → 4.085 | 4.033 → 4.212 | 4.033 → 4.212 | 3.917 → 4.085 | 3.737 → 3.892 | 3.492 → 3.633 | 3.183 → 3.307 | 2.81 → 2.916 | 2.374 → 2.46 | 1.874 → 1.94 | 1.312 → 1.356 |
| `mos_fs/1.080V/-40C` | 0 → 0 | 0.784 → 0.879 | 1.503 → 1.68 | 2.154 → 2.407 | 2.737 → 3.058 | 3.239 → 3.631 | 3.67 → 4.125 | 4.029 → 4.539 | 4.316 → 4.87 | 4.53 → 5.12 | 4.671 → 5.286 | 4.671 → 5.286 | 4.53 → 5.12 | 4.316 → 4.87 | 4.029 → 4.539 | 3.67 → 4.125 | 3.239 → 3.631 | 2.737 → 3.058 | 2.154 → 2.407 | 1.503 → 1.68 |
| `mos_fs/1.080V/27C` | 0 → 0 | 0.723 → 0.813 | 1.384 → 1.555 | 1.983 → 2.227 | 2.518 → 2.828 | 2.986 → 3.356 | 3.384 → 3.811 | 3.715 → 4.191 | 3.98 → 4.496 | 4.176 → 4.725 | 4.305 → 4.877 | 4.305 → 4.877 | 4.176 → 4.725 | 3.98 → 4.496 | 3.715 → 4.191 | 3.384 → 3.811 | 2.986 → 3.356 | 2.518 → 2.828 | 1.983 → 2.227 | 1.384 → 1.555 |
| `mos_fs/1.080V/125C` | 0 → 0 | 0.648 → 0.735 | 1.24 → 1.408 | 1.774 → 2.017 | 2.25 → 2.562 | 2.668 → 3.04 | 3.025 → 3.45 | 3.323 → 3.793 | 3.56 → 4.066 | 3.735 → 4.27 | 3.849 → 4.405 | 3.849 → 4.405 | 3.735 → 4.27 | 3.56 → 4.066 | 3.323 → 3.793 | 3.025 → 3.45 | 2.668 → 3.04 | 2.25 → 2.562 | 1.774 → 2.017 | 1.24 → 1.408 |
| `mos_fs/1.200V/-40C` | 0 → 0 | 0.754 → 0.891 | 1.455 → 1.709 | 2.124 → 2.451 | 2.722 → 3.117 | 3.248 → 3.703 | 3.7 → 4.205 | 4.077 → 4.626 | 4.379 → 4.962 | 4.603 → 5.215 | 4.75 → 5.383 | 4.75 → 5.383 | 4.603 → 5.215 | 4.379 → 4.962 | 4.077 → 4.626 | 3.7 → 4.205 | 3.248 → 3.703 | 2.722 → 3.117 | 2.124 → 2.451 | 1.455 → 1.709 |
| `mos_fs/1.200V/27C` | 0 → 0 | 0.716 → 0.803 | 1.372 → 1.538 | 1.975 → 2.204 | 2.525 → 2.799 | 3.007 → 3.323 | 3.421 → 3.773 | 3.766 → 4.149 | 4.04 → 4.449 | 4.244 → 4.673 | 4.377 → 4.822 | 4.377 → 4.822 | 4.244 → 4.673 | 4.04 → 4.449 | 3.766 → 4.149 | 3.421 → 3.773 | 3.007 → 3.323 | 2.525 → 2.799 | 1.975 → 2.204 | 1.372 → 1.538 |
| `mos_fs/1.200V/125C` | 0 → 0 | 0.647 → 0.701 | 1.236 → 1.341 | 1.768 → 1.919 | 2.241 → 2.435 | 2.655 → 2.888 | 3.009 → 3.278 | 3.303 → 3.603 | 3.537 → 3.862 | 3.709 → 4.055 | 3.821 → 4.182 | 3.821 → 4.182 | 3.709 → 4.055 | 3.537 → 3.862 | 3.303 → 3.603 | 3.009 → 3.278 | 2.655 → 2.888 | 2.241 → 2.435 | 1.768 → 1.919 | 1.236 → 1.341 |
| `mos_fs/1.320V/-40C` | 0 → 0 | 0.562 → 0.755 | 1.078 → 1.449 | 1.545 → 2.079 | 1.963 → 2.644 | 2.33 → 3.141 | 2.68 → 3.57 | 2.977 → 3.929 | 3.214 → 4.219 | 3.389 → 4.452 | 3.502 → 4.606 | 3.502 → 4.606 | 3.389 → 4.452 | 3.214 → 4.219 | 2.977 → 3.929 | 2.68 → 3.57 | 2.33 → 3.141 | 1.963 → 2.644 | 1.545 → 2.079 | 1.078 → 1.449 |
| `mos_fs/1.320V/27C` | 0 → 0 | 0.576 → 0.725 | 1.103 → 1.391 | 1.581 → 2.008 | 2.048 → 2.579 | 2.463 → 3.082 | 2.818 → 3.514 | 3.113 → 3.875 | 3.348 → 4.164 | 3.522 → 4.38 | 3.635 → 4.522 | 3.635 → 4.522 | 3.522 → 4.38 | 3.348 → 4.164 | 3.113 → 3.875 | 2.818 → 3.514 | 2.463 → 3.082 | 2.048 → 2.579 | 1.581 → 2.008 | 1.103 → 1.391 |
| `mos_fs/1.320V/125C` | 0 → 0 | 0.614 → 0.683 | 1.175 → 1.31 | 1.694 → 1.88 | 2.166 → 2.388 | 2.58 → 2.834 | 2.934 → 3.215 | 3.227 → 3.533 | 3.46 → 3.786 | 3.631 → 3.975 | 3.742 → 4.098 | 3.742 → 4.098 | 3.631 → 3.975 | 3.46 → 3.786 | 3.227 → 3.533 | 2.934 → 3.215 | 2.58 → 2.834 | 2.166 → 2.388 | 1.694 → 1.88 | 1.175 → 1.31 |

### column-skew leg: the TX rails at D19's slot during the edge, both_all_fall

| Corner | VDDIO min (V) | VSS max (V) |
|---|---|---|
| `mos_tt/1.080V/-40C` | 1.0785 → 1.0789 | 0.005868 → 0.0056241 |
| `mos_tt/1.080V/27C` | 1.0784 → 1.0788 | 0.0058684 → 0.0056223 |
| `mos_tt/1.080V/125C` | 1.0783 → 1.0787 | 0.0056189 → 0.0053952 |
| `mos_tt/1.200V/-40C` | 1.1975 → 1.1982 | 0.0083291 → 0.0079752 |
| `mos_tt/1.200V/27C` | 1.1975 → 1.1982 | 0.0080713 → 0.0077209 |
| `mos_tt/1.200V/125C` | 1.1974 → 1.1981 | 0.0074641 → 0.0071468 |
| `mos_tt/1.320V/-40C` | 1.3163 → 1.3173 | 0.010914 → 0.010488 |
| `mos_tt/1.320V/27C` | 1.3163 → 1.3173 | 0.010389 → 0.009958 |
| `mos_tt/1.320V/125C` | 1.3164 → 1.3173 | 0.0094235 → 0.0090235 |
| `mos_ss/1.080V/-40C` | 1.079 → 1.0791 | 0.0046762 → 0.0045531 |
| `mos_ss/1.080V/27C` | 1.0789 → 1.0791 | 0.0046623 → 0.0045238 |
| `mos_ss/1.080V/125C` | 1.0788 → 1.0791 | 0.0045114 → 0.0043549 |
| `mos_ss/1.200V/-40C` | 1.1982 → 1.1987 | 0.0068061 → 0.006519 |
| `mos_ss/1.200V/27C` | 1.1982 → 1.1987 | 0.0065442 → 0.0062764 |
| `mos_ss/1.200V/125C` | 1.1982 → 1.1986 | 0.0060734 → 0.0058477 |
| `mos_ss/1.320V/-40C` | 1.3173 → 1.318 | 0.0091409 → 0.00875 |
| `mos_ss/1.320V/27C` | 1.3173 → 1.318 | 0.0085811 → 0.0082189 |
| `mos_ss/1.320V/125C` | 1.3174 → 1.318 | 0.007758 → 0.0074557 |
| `mos_ff/1.080V/-40C` | 1.0778 → 1.0784 | 0.0074134 → 0.0071176 |
| `mos_ff/1.080V/27C` | 1.0777 → 1.0783 | 0.0073406 → 0.0070317 |
| `mos_ff/1.080V/125C` | 1.0776 → 1.0782 | 0.0069063 → 0.0066181 |
| `mos_ff/1.200V/-40C` | 1.1966 → 1.1975 | 0.01009 → 0.009732 |
| `mos_ff/1.200V/27C` | 1.1965 → 1.1974 | 0.0097463 → 0.0093828 |
| `mos_ff/1.200V/125C` | 1.1965 → 1.1973 | 0.0089678 → 0.0086138 |
| `mos_ff/1.320V/-40C` | 1.315 → 1.3164 | 0.012719 → 0.012356 |
| `mos_ff/1.320V/27C` | 1.315 → 1.3163 | 0.01216 → 0.011769 |
| `mos_ff/1.320V/125C` | 1.3152 → 1.3163 | 0.011065 → 0.010688 |
| `mos_sf/1.080V/-40C` | 1.0785 → 1.0789 | 0.0055083 → 0.0052945 |
| `mos_sf/1.080V/27C` | 1.0784 → 1.0788 | 0.0054914 → 0.0052794 |
| `mos_sf/1.080V/125C` | 1.0783 → 1.0787 | 0.0052546 → 0.0050672 |
| `mos_sf/1.200V/-40C` | 1.1975 → 1.1982 | 0.0078848 → 0.0075809 |
| `mos_sf/1.200V/27C` | 1.1974 → 1.1981 | 0.007612 → 0.007316 |
| `mos_sf/1.200V/125C` | 1.1974 → 1.198 | 0.0070328 → 0.0067659 |
| `mos_sf/1.320V/-40C` | 1.3163 → 1.3173 | 0.010369 → 0.010026 |
| `mos_sf/1.320V/27C` | 1.3163 → 1.3173 | 0.0098218 → 0.0094765 |
| `mos_sf/1.320V/125C` | 1.3164 → 1.3173 | 0.0089058 → 0.0085761 |
| `mos_fs/1.080V/-40C` | 1.0786 → 1.0789 | 0.0062455 → 0.0059714 |
| `mos_fs/1.080V/27C` | 1.0785 → 1.0788 | 0.0062104 → 0.0059311 |
| `mos_fs/1.080V/125C` | 1.0783 → 1.0787 | 0.0059156 → 0.0056579 |
| `mos_fs/1.200V/-40C` | 1.1976 → 1.1983 | 0.0087771 → 0.0083676 |
| `mos_fs/1.200V/27C` | 1.1975 → 1.1982 | 0.0084683 → 0.0080649 |
| `mos_fs/1.200V/125C` | 1.1975 → 1.1981 | 0.0078058 → 0.0074403 |
| `mos_fs/1.320V/-40C` | 1.3164 → 1.3174 | 0.011413 → 0.01092 |
| `mos_fs/1.320V/27C` | 1.3164 → 1.3174 | 0.010826 → 0.010338 |
| `mos_fs/1.320V/125C` | 1.3165 → 1.3173 | 0.0098099 → 0.0093517 |

### column-skew leg: arrivals, both_alternate, relative to that side's earliest lane

| Corner | D0 (ps) | D1 (ps) | D2 (ps) | D3 (ps) | D4 (ps) | D5 (ps) | D6 (ps) | D7 (ps) | D8 (ps) | D9 (ps) | D10 (ps) | D11 (ps) | D12 (ps) | D13 (ps) | D14 (ps) | D15 (ps) | D16 (ps) | D17 (ps) | D18 (ps) | D19 (ps) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mos_tt/1.080V/-40C` | 0 → 0 | 2.543 → 10.106 | 1.122 → 1.301 | 3.771 → 11.623 | 2.041 → 2.369 | 4.755 → 12.838 | 2.752 → 3.198 | 5.486 → 13.734 | 3.247 → 3.778 | 5.954 → 14.308 | 3.524 → 4.102 | 6.095 → 14.475 | 3.411 → 3.966 | 5.759 → 14.063 | 3.025 → 3.515 | 5.157 → 13.327 | 2.422 → 2.81 | 4.297 → 12.27 | 1.607 → 1.863 | 3.188 → 10.901 |
| `mos_tt/1.080V/27C` | 0 → 0 | 3.479 → 10.976 | 1.04 → 1.199 | 4.595 → 12.356 | 1.892 → 2.181 | 5.488 → 13.46 | 2.55 → 2.94 | 6.149 → 14.278 | 3.01 → 3.468 | 6.572 → 14.802 | 3.266 → 3.764 | 6.701 → 14.956 | 3.161 → 3.639 | 6.397 → 14.58 | 2.803 → 3.228 | 5.853 → 13.907 | 2.245 → 2.585 | 5.074 → 12.944 | 1.489 → 1.715 | 4.067 → 11.7 |
| `mos_tt/1.080V/125C` | 0 → 0 | 2.502 → 8.295 | 0.925 → 1.064 | 3.474 → 9.501 | 1.681 → 1.934 | 4.248 → 10.463 | 2.265 → 2.604 | 4.82 → 11.175 | 2.672 → 3.071 | 5.186 → 11.63 | 2.9 → 3.332 | 5.3 → 11.766 | 2.807 → 3.222 | 5.036 → 11.44 | 2.49 → 2.859 | 4.566 → 10.854 | 1.994 → 2.291 | 3.89 → 10.015 | 1.323 → 1.521 | 3.015 → 8.929 |
| `mos_tt/1.200V/-40C` | 0 → 0 | 1.718 → 9.511 | 1.037 → 1.226 | 3.009 → 11.058 | 1.895 → 2.236 | 4.067 → 12.301 | 2.561 → 3.02 | 4.865 → 13.225 | 3.028 → 3.569 | 5.378 → 13.819 | 3.29 → 3.876 | 5.537 → 13.993 | 3.183 → 3.746 | 5.167 → 13.567 | 2.818 → 3.319 | 4.508 → 12.806 | 2.251 → 2.653 | 3.569 → 11.72 | 1.488 → 1.756 | 2.397 → 10.322 |
| `mos_tt/1.200V/27C` | 0 → 0 | 3.294 → 10.229 | 0.99 → 1.138 | 4.462 → 11.586 | 1.825 → 2.088 | 5.398 → 12.661 | 2.474 → 2.823 | 6.094 → 13.458 | 2.927 → 3.336 | 6.538 → 13.968 | 3.181 → 3.623 | 6.676 → 14.119 | 3.076 → 3.501 | 6.356 → 13.753 | 2.723 → 3.102 | 5.783 → 13.098 | 2.172 → 2.479 | 4.964 → 12.16 | 1.429 → 1.637 | 3.909 → 10.946 |
| `mos_tt/1.200V/125C` | 0 → 0 | 3.669 → 8.548 | 0.908 → 1.027 | 4.626 → 9.668 | 1.652 → 1.867 | 5.378 → 10.559 | 2.225 → 2.515 | 5.933 → 11.218 | 2.624 → 2.967 | 6.288 → 11.639 | 2.847 → 3.219 | 6.399 → 11.765 | 2.756 → 3.112 | 6.144 → 11.463 | 2.445 → 2.761 | 5.687 → 10.922 | 1.958 → 2.212 | 5.031 → 10.145 | 1.3 → 1.469 | 4.174 → 9.138 |
| `mos_tt/1.320V/-40C` | 0 → 0 | 0.846 → 6.559 | 0.795 → 0.952 | 1.742 → 7.889 | 1.451 → 1.738 | 2.462 → 9 | 1.961 → 2.371 | 2.997 → 9.827 | 2.318 → 2.835 | 3.34 → 10.359 | 2.518 → 3.095 | 3.449 → 10.518 | 2.436 → 2.984 | 3.202 → 10.135 | 2.157 → 2.623 | 2.76 → 9.453 | 1.723 → 2.062 | 2.129 → 8.481 | 1.14 → 1.364 | 1.318 → 7.234 |
| `mos_tt/1.320V/27C` | 0 → 0 | 3.09 → 8.687 | 0.802 → 0.989 | 3.992 → 9.972 | 1.498 → 1.804 | 4.715 → 11.004 | 2.037 → 2.459 | 5.252 → 11.771 | 2.414 → 2.931 | 5.606 → 12.269 | 2.625 → 3.195 | 5.728 → 12.421 | 2.538 → 3.082 | 5.457 → 12.057 | 2.244 → 2.715 | 5.014 → 11.425 | 1.786 → 2.142 | 4.381 → 10.523 | 1.168 → 1.416 | 3.566 → 9.362 |
| `mos_tt/1.320V/125C` | 0 → 0 | 4.599 → 8.977 | 0.837 → 0.981 | 5.517 → 10.065 | 1.524 → 1.787 | 6.251 → 10.934 | 2.055 → 2.425 | 6.794 → 11.576 | 2.426 → 2.87 | 7.141 → 11.986 | 2.634 → 3.118 | 7.252 → 12.11 | 2.548 → 3.013 | 7.001 → 11.816 | 2.259 → 2.667 | 6.554 → 11.288 | 1.808 → 2.127 | 5.913 → 10.531 | 1.199 → 1.403 | 5.084 → 9.55 |
| `mos_ss/1.080V/-40C` | 0 → 0 | 8.632 → 19.969 | 1.207 → 1.43 | 9.962 → 21.765 | 2.196 → 2.602 | 11.027 → 23.201 | 2.959 → 3.507 | 11.816 → 24.265 | 3.494 → 4.137 | 12.321 → 24.95 | 3.794 → 4.49 | 12.471 → 25.147 | 3.67 → 4.34 | 12.109 → 24.653 | 3.252 → 3.85 | 11.46 → 23.78 | 2.604 → 3.083 | 10.531 → 22.528 | 1.728 → 2.046 | 9.331 → 20.91 |
| `mos_ss/1.080V/27C` | 0 → 0 | 10.476 → 21.668 | 1.124 → 1.316 | 11.692 → 23.29 | 2.043 → 2.401 | 12.664 → 24.585 | 2.752 → 3.238 | 13.384 → 25.543 | 3.246 → 3.821 | 13.847 → 26.164 | 3.522 → 4.147 | 13.987 → 26.342 | 3.407 → 4.008 | 13.652 → 25.897 | 3.023 → 3.554 | 13.06 → 25.106 | 2.422 → 2.845 | 12.212 → 23.979 | 1.608 → 1.886 | 11.115 → 22.519 |
| `mos_ss/1.080V/125C` | 0 → 0 | 9.232 → 18.04 | 1.004 → 1.178 | 10.319 → 19.428 | 1.824 → 2.14 | 11.187 → 20.537 | 2.463 → 2.882 | 11.829 → 21.356 | 2.91 → 3.4 | 12.242 → 21.88 | 3.16 → 3.691 | 12.368 → 22.033 | 3.057 → 3.567 | 12.07 → 21.657 | 2.709 → 3.163 | 11.541 → 20.985 | 2.164 → 2.535 | 10.784 → 20.019 | 1.436 → 1.684 | 9.805 → 18.768 |
| `mos_ss/1.200V/-40C` | 0 → 0 | 9.974 → 18.456 | 1.126 → 1.28 | 11.186 → 19.913 | 2.054 → 2.332 | 12.158 → 21.082 | 2.771 → 3.146 | 12.869 → 21.948 | 3.268 → 3.714 | 13.314 → 22.499 | 3.546 → 4.032 | 13.446 → 22.657 | 3.431 → 3.896 | 13.127 → 22.262 | 3.044 → 3.454 | 12.555 → 21.554 | 2.438 → 2.764 | 11.705 → 20.534 | 1.614 → 1.832 | 10.61 → 19.22 |
| `mos_ss/1.200V/27C` | 0 → 0 | 11.073 → 19.657 | 1.026 → 1.171 | 12.153 → 20.991 | 1.869 → 2.131 | 13.017 → 22.057 | 2.521 → 2.873 | 13.647 → 22.845 | 2.976 → 3.39 | 14.048 → 23.35 | 3.231 → 3.68 | 14.168 → 23.496 | 3.125 → 3.555 | 13.88 → 23.134 | 2.77 → 3.153 | 13.365 → 22.486 | 2.217 → 2.525 | 12.615 → 21.559 | 1.469 → 1.675 | 11.641 → 20.357 |
| `mos_ss/1.200V/125C` | 0 → 0 | 10.002 → 17.244 | 0.904 → 1.036 | 10.946 → 18.429 | 1.645 → 1.884 | 11.699 → 19.376 | 2.217 → 2.539 | 12.256 → 20.076 | 2.615 → 2.998 | 12.611 → 20.524 | 2.837 → 3.254 | 12.72 → 20.656 | 2.745 → 3.144 | 12.465 → 20.334 | 2.435 → 2.788 | 12.007 → 19.759 | 1.951 → 2.231 | 11.35 → 18.934 | 1.294 → 1.481 | 10.5 → 17.867 |
| `mos_ss/1.320V/-40C` | 0 → 0 | 8.589 → 17.384 | 0.925 → 1.163 | 9.885 → 18.9 | 1.689 → 2.122 | 10.93 → 20.081 | 2.286 → 2.868 | 11.708 → 20.959 | 2.739 → 3.391 | 12.209 → 21.523 | 2.992 → 3.684 | 12.361 → 21.685 | 2.886 → 3.557 | 12.001 → 21.281 | 2.533 → 3.151 | 11.358 → 20.559 | 2.005 → 2.517 | 10.443 → 19.528 | 1.326 → 1.665 | 9.269 → 18.18 |
| `mos_ss/1.320V/27C` | 0 → 0 | 11.009 → 18.651 | 0.949 → 1.114 | 12.141 → 19.943 | 1.758 → 2.042 | 13.049 → 20.968 | 2.386 → 2.76 | 13.723 → 21.717 | 2.825 → 3.262 | 14.155 → 22.197 | 3.071 → 3.543 | 14.286 → 22.336 | 2.967 → 3.421 | 13.975 → 21.992 | 2.625 → 3.031 | 13.42 → 21.377 | 2.092 → 2.422 | 12.627 → 20.493 | 1.374 → 1.6 | 11.604 → 19.329 |
| `mos_ss/1.320V/125C` | 0 → 0 | 10.834 → 16.713 | 0.888 → 1.004 | 11.724 → 17.796 | 1.615 → 1.825 | 12.434 → 18.661 | 2.176 → 2.459 | 12.959 → 19.299 | 2.567 → 2.901 | 13.294 → 19.708 | 2.786 → 3.15 | 13.397 → 19.829 | 2.694 → 3.042 | 13.156 → 19.536 | 2.39 → 2.698 | 12.724 → 19.011 | 1.914 → 2.161 | 12.105 → 18.258 | 1.27 → 1.435 | 11.303 → 17.282 |
| `mos_ff/1.080V/-40C` | 6.2 → 0.104 | 0 → 0 | 7.294 → 1.37 | 1.33 → 1.56 | 8.196 → 2.412 | 2.404 → 2.814 | 8.896 → 3.22 | 3.202 → 3.74 | 9.386 → 3.786 | 3.716 → 4.325 | 9.66 → 4.103 | 3.878 → 4.501 | 9.551 → 3.972 | 3.507 → 4.08 | 9.168 → 3.53 | 2.848 → 3.325 | 8.572 → 2.844 | 1.907 → 2.23 | 7.77 → 1.918 | 0.699 → 0.819 |
| `mos_ff/1.080V/27C` | 4.977 → 0 | 0 → 0.284 | 6.008 → 1.177 | 1.185 → 1.659 | 6.856 → 2.144 | 2.133 → 2.76 | 7.512 → 2.891 | 2.836 → 3.575 | 7.97 → 3.413 | 3.287 → 4.097 | 8.226 → 3.705 | 3.43 → 4.254 | 8.123 → 3.584 | 3.105 → 3.879 | 7.766 → 3.177 | 2.525 → 3.208 | 7.208 → 2.543 | 1.695 → 2.248 | 6.455 → 1.686 | 0.625 → 1.007 |
| `mos_ff/1.080V/125C` | 4.033 → 0.905 | 0 → 0 | 4.949 → 1.948 | 0.982 → 1.138 | 5.7 → 2.802 | 1.763 → 2.044 | 6.279 → 3.464 | 2.337 → 2.712 | 6.683 → 3.925 | 2.704 → 3.139 | 6.909 → 4.182 | 2.822 → 3.27 | 6.819 → 4.075 | 2.558 → 2.964 | 6.503 → 3.717 | 2.084 → 2.414 | 6.011 → 3.156 | 1.404 → 1.624 | 5.346 → 2.397 | 0.519 → 0.6 |
| `mos_ff/1.200V/-40C` | 5.984 → 2.375 | 0 → 0 | 6.86 → 3.421 | 0.85 → 1.289 | 7.583 → 4.286 | 1.589 → 2.326 | 8.145 → 4.983 | 2.137 → 3.098 | 8.538 → 5.484 | 2.488 → 3.594 | 8.759 → 5.764 | 2.603 → 3.746 | 8.67 → 5.647 | 2.349 → 3.389 | 8.363 → 5.257 | 1.896 → 2.752 | 7.884 → 4.649 | 1.249 → 1.844 | 7.241 → 3.875 | 0.421 → 0.677 |
| `mos_ff/1.200V/27C` | 4.342 → 1.035 | 0 → 0 | 5.207 → 2.108 | 0.858 → 1.197 | 5.92 → 2.991 | 1.546 → 2.215 | 6.473 → 3.676 | 2.057 → 2.97 | 6.86 → 4.156 | 2.384 → 3.455 | 7.076 → 4.424 | 2.491 → 3.604 | 6.989 → 4.313 | 2.255 → 3.255 | 6.687 → 3.939 | 1.833 → 2.632 | 6.216 → 3.357 | 1.23 → 1.742 | 5.582 → 2.572 | 0.454 → 0.615 |
| `mos_ff/1.200V/125C` | 3.104 → 0.413 | 0 → 0 | 3.965 → 1.419 | 0.872 → 1.125 | 4.673 → 2.244 | 1.621 → 2.022 | 5.22 → 2.882 | 2.175 → 2.686 | 5.602 → 3.333 | 2.528 → 3.112 | 5.815 → 3.586 | 2.645 → 3.245 | 5.73 → 3.481 | 2.39 → 2.938 | 5.432 → 3.128 | 1.933 → 2.391 | 4.967 → 2.585 | 1.278 → 1.607 | 4.339 → 1.853 | 0.461 → 0.593 |
| `mos_ff/1.320V/-40C` | 3.887 → 2.395 | 0 → 0 | 4.606 → 3.213 | 0.629 → 0.881 | 5.199 → 3.911 | 1.138 → 1.59 | 5.66 → 4.471 | 1.517 → 2.117 | 5.983 → 4.863 | 1.762 → 2.455 | 6.163 → 5.083 | 1.845 → 2.561 | 6.091 → 4.991 | 1.667 → 2.317 | 5.839 → 4.685 | 1.352 → 1.882 | 5.446 → 4.209 | 0.904 → 1.262 | 4.919 → 3.568 | 0.332 → 0.464 |
| `mos_ff/1.320V/27C` | 2.581 → 1.074 | 0 → 0 | 3.296 → 1.923 | 0.678 → 0.904 | 3.888 → 2.624 | 1.224 → 1.628 | 4.38 → 3.169 | 1.63 → 2.167 | 4.724 → 3.564 | 1.89 → 2.512 | 4.917 → 3.793 | 1.979 → 2.622 | 4.839 → 3.697 | 1.789 → 2.372 | 4.571 → 3.378 | 1.453 → 1.928 | 4.152 → 2.914 | 0.974 → 1.293 | 3.606 → 2.291 | 0.359 → 0.476 |
| `mos_ff/1.320V/125C` | 1.656 → 0.206 | 0 → 0 | 2.406 → 1.123 | 0.739 → 1.011 | 3.057 → 1.876 | 1.331 → 1.819 | 3.56 → 2.459 | 1.772 → 2.417 | 3.911 → 2.866 | 2.054 → 2.8 | 4.108 → 3.094 | 2.15 → 2.922 | 4.029 → 3 | 1.945 → 2.646 | 3.755 → 2.682 | 1.58 → 2.152 | 3.327 → 2.187 | 1.06 → 1.446 | 2.749 → 1.519 | 0.391 → 0.533 |
| `mos_sf/1.080V/-40C` | 1.556 → 0 | 0 → 4.045 | 2.646 → 1.285 | 1.179 → 5.545 | 3.539 → 2.337 | 2.126 → 6.749 | 4.229 → 3.149 | 2.829 → 7.643 | 4.71 → 3.715 | 3.28 → 8.216 | 4.981 → 4.031 | 3.418 → 8.384 | 4.874 → 3.902 | 3.093 → 7.973 | 4.497 → 3.461 | 2.514 → 7.238 | 3.91 → 2.772 | 1.686 → 6.187 | 3.118 → 1.839 | 0.62 → 4.832 |
| `mos_sf/1.080V/27C` | 0 → 0 | 0.185 → 5.796 | 1.008 → 1.169 | 1.288 → 7.172 | 1.834 → 2.126 | 2.166 → 8.276 | 2.472 → 2.866 | 2.817 → 9.095 | 2.916 → 3.386 | 3.234 → 9.62 | 3.164 → 3.677 | 3.363 → 9.774 | 3.065 → 3.557 | 3.062 → 9.398 | 2.719 → 3.152 | 2.526 → 8.724 | 2.177 → 2.521 | 1.759 → 7.76 | 1.444 → 1.673 | 0.769 → 6.519 |
| `mos_sf/1.080V/125C` | 0 → 0 | 0.183 → 4.49 | 0.896 → 1.035 | 1.167 → 5.712 | 1.628 → 1.885 | 1.953 → 6.69 | 2.192 → 2.543 | 2.534 → 7.421 | 2.585 → 3.001 | 2.906 → 7.888 | 2.803 → 3.257 | 3.022 → 8.028 | 2.716 → 3.151 | 2.754 → 7.692 | 2.41 → 2.795 | 2.275 → 7.092 | 1.931 → 2.237 | 1.589 → 6.234 | 1.283 → 1.481 | 0.702 → 5.133 |
| `mos_sf/1.200V/-40C` | 0.664 → 0 | 0 → 6.153 | 1.636 → 1.155 | 1.391 → 7.711 | 2.451 → 2.105 | 2.503 → 8.931 | 3.094 → 2.854 | 3.319 → 9.838 | 3.544 → 3.38 | 3.845 → 10.422 | 3.795 → 3.674 | 4.008 → 10.593 | 3.695 → 3.553 | 3.63 → 10.175 | 3.344 → 3.143 | 2.955 → 9.427 | 2.797 → 2.503 | 1.994 → 8.361 | 2.059 → 1.655 | 0.731 → 6.979 |
| `mos_sf/1.200V/27C` | 0 → 0 | 1.575 → 7.403 | 0.947 → 1.093 | 2.774 → 8.754 | 1.725 → 1.988 | 3.739 → 9.838 | 2.327 → 2.68 | 4.455 → 10.623 | 2.748 → 3.163 | 4.897 → 11.126 | 2.982 → 3.433 | 5.033 → 11.274 | 2.888 → 3.321 | 4.718 → 10.914 | 2.56 → 2.945 | 4.136 → 10.269 | 2.049 → 2.358 | 3.292 → 9.332 | 1.358 → 1.564 | 2.206 → 8.113 |
| `mos_sf/1.200V/125C` | 0 → 0 | 2.385 → 6.316 | 0.853 → 0.977 | 3.332 → 7.441 | 1.551 → 1.776 | 4.071 → 8.336 | 2.089 → 2.392 | 4.616 → 8.998 | 2.463 → 2.822 | 4.964 → 9.421 | 2.672 → 3.064 | 5.073 → 9.548 | 2.588 → 2.963 | 4.823 → 9.244 | 2.296 → 2.627 | 4.374 → 8.7 | 1.84 → 2.105 | 3.73 → 7.921 | 1.222 → 1.398 | 2.884 → 6.908 |
| `mos_sf/1.320V/-40C` | 2.899 → 0 | 0 → 2.854 | 3.659 → 0.938 | 1.001 → 4.292 | 4.288 → 1.736 | 1.832 → 5.454 | 4.777 → 2.355 | 2.45 → 6.385 | 5.12 → 2.788 | 2.846 → 6.984 | 5.319 → 3.031 | 2.975 → 7.164 | 5.237 → 2.93 | 2.689 → 6.733 | 4.967 → 2.592 | 2.178 → 5.965 | 4.55 → 2.066 | 1.449 → 4.912 | 3.99 → 1.357 | 0.512 → 3.609 |
| `mos_sf/1.320V/27C` | 0 → 0 | 0.248 → 5.974 | 0.781 → 0.927 | 1.271 → 7.367 | 1.424 → 1.73 | 2.091 → 8.487 | 1.923 → 2.351 | 2.7 → 9.321 | 2.272 → 2.786 | 3.09 → 9.858 | 2.467 → 3.029 | 3.215 → 10.019 | 2.388 → 2.927 | 2.934 → 9.633 | 2.115 → 2.589 | 2.431 → 8.946 | 1.691 → 2.061 | 1.713 → 7.965 | 1.119 → 1.349 | 0.788 → 6.705 |
| `mos_sf/1.320V/125C` | 0 → 0 | 3.207 → 7.292 | 0.779 → 0.915 | 4.161 → 8.389 | 1.419 → 1.68 | 4.923 → 9.264 | 1.924 → 2.274 | 5.486 → 9.912 | 2.284 → 2.687 | 5.847 → 10.326 | 2.485 → 2.918 | 5.962 → 10.452 | 2.403 → 2.822 | 5.702 → 10.154 | 2.123 → 2.5 | 5.237 → 9.621 | 1.685 → 1.997 | 4.572 → 8.857 | 1.117 → 1.316 | 3.711 → 7.869 |
| `mos_fs/1.080V/-40C` | 0 → 0 | 5.818 → 15.057 | 1.149 → 1.33 | 7.067 → 16.57 | 2.093 → 2.421 | 8.065 → 17.782 | 2.824 → 3.265 | 8.788 → 18.68 | 3.332 → 3.854 | 9.251 → 19.256 | 3.615 → 4.183 | 9.39 → 19.422 | 3.498 → 4.042 | 9.057 → 19.01 | 3.103 → 3.584 | 8.462 → 18.271 | 2.483 → 2.869 | 7.602 → 17.215 | 1.645 → 1.902 | 6.475 → 15.851 |
| `mos_fs/1.080V/27C` | 0 → 0 | 6.038 → 15.085 | 1.065 → 1.226 | 7.161 → 16.456 | 1.939 → 2.232 | 8.058 → 17.551 | 2.615 → 3.009 | 8.715 → 18.362 | 3.087 → 3.551 | 9.133 → 18.881 | 3.35 → 3.853 | 9.26 → 19.032 | 3.241 → 3.723 | 8.96 → 18.66 | 2.873 → 3.302 | 8.422 → 17.994 | 2.3 → 2.644 | 7.641 → 17.04 | 1.525 → 1.754 | 6.629 → 15.805 |
| `mos_fs/1.080V/125C` | 0 → 0 | 4.287 → 11.186 | 0.955 → 1.097 | 5.243 → 12.367 | 1.739 → 1.994 | 6.004 → 13.312 | 2.343 → 2.691 | 6.566 → 14.01 | 2.764 → 3.18 | 6.925 → 14.456 | 2.999 → 3.453 | 7.037 → 14.589 | 2.902 → 3.336 | 6.779 → 14.269 | 2.574 → 2.956 | 6.316 → 13.696 | 2.062 → 2.362 | 5.652 → 12.872 | 1.368 → 1.568 | 4.792 → 11.807 |
| `mos_fs/1.200V/-40C` | 0 → 0 | 4.017 → 11.93 | 1.125 → 1.309 | 5.209 → 13.437 | 2.056 → 2.391 | 6.202 → 14.646 | 2.782 → 3.232 | 6.941 → 15.538 | 3.291 → 3.822 | 7.415 → 16.11 | 3.577 → 4.152 | 7.56 → 16.276 | 3.457 → 4.009 | 7.219 → 15.867 | 3.06 → 3.55 | 6.61 → 15.134 | 2.443 → 2.836 | 5.741 → 14.081 | 1.614 → 1.875 | 4.628 → 12.721 |
| `mos_fs/1.200V/27C` | 0 → 0 | 4.729 → 12.038 | 1.074 → 1.211 | 5.815 → 13.364 | 1.973 → 2.208 | 6.712 → 14.424 | 2.67 → 2.981 | 7.378 → 15.209 | 3.158 → 3.522 | 7.805 → 15.709 | 3.432 → 3.824 | 7.936 → 15.856 | 3.318 → 3.694 | 7.629 → 15.497 | 2.937 → 3.273 | 7.08 → 14.854 | 2.345 → 2.618 | 6.295 → 13.93 | 1.546 → 1.734 | 5.301 → 12.735 |
| `mos_fs/1.200V/125C` | 0 → 0 | 4.392 → 9.822 | 0.955 → 1.07 | 5.33 → 10.924 | 1.738 → 1.948 | 6.077 → 11.803 | 2.342 → 2.623 | 6.628 → 12.453 | 2.764 → 3.094 | 6.979 → 12.869 | 3 → 3.357 | 7.089 → 12.994 | 2.902 → 3.244 | 6.836 → 12.695 | 2.574 → 2.879 | 6.383 → 12.16 | 2.061 → 2.307 | 5.732 → 11.395 | 1.367 → 1.531 | 4.887 → 10.402 |
| `mos_fs/1.320V/-40C` | 0 → 0 | 3.911 → 9.566 | 0.795 → 1.024 | 4.739 → 10.811 | 1.467 → 1.871 | 5.403 → 11.812 | 2.031 → 2.529 | 5.897 → 12.557 | 2.426 → 2.99 | 6.213 → 13.035 | 2.647 → 3.266 | 6.313 → 13.184 | 2.554 → 3.142 | 6.084 → 12.833 | 2.246 → 2.777 | 5.677 → 12.219 | 1.767 → 2.218 | 5.095 → 11.344 | 1.141 → 1.467 | 4.347 → 10.219 |
| `mos_fs/1.320V/27C` | 0 → 0 | 5.277 → 10.667 | 0.847 → 1.071 | 6.11 → 11.845 | 1.55 → 1.964 | 6.806 → 12.84 | 2.153 → 2.697 | 7.355 → 13.577 | 2.576 → 3.211 | 7.707 → 14.05 | 2.812 → 3.499 | 7.817 → 14.19 | 2.713 → 3.374 | 7.564 → 13.851 | 2.384 → 2.974 | 7.111 → 13.244 | 1.871 → 2.352 | 6.469 → 12.376 | 1.215 → 1.533 | 5.716 → 11.285 |
| `mos_fs/1.320V/125C` | 0 → 0 | 5.511 → 9.776 | 0.904 → 1.064 | 6.379 → 10.836 | 1.647 → 1.941 | 7.078 → 11.685 | 2.237 → 2.618 | 7.614 → 12.312 | 2.664 → 3.091 | 7.957 → 12.712 | 2.903 → 3.356 | 8.066 → 12.834 | 2.804 → 3.243 | 7.819 → 12.546 | 2.471 → 2.875 | 7.377 → 12.031 | 1.953 → 2.301 | 6.753 → 11.291 | 1.295 → 1.524 | 5.969 → 10.332 |

### column-skew leg: the TX rails at D19's slot during the edge, both_alternate

| Corner | VDDIO min (V) | VSS max (V) |
|---|---|---|
| `mos_tt/1.080V/-40C` | 1.0764 → 1.0764 | 0.0034226 → 0.0032977 |
| `mos_tt/1.080V/27C` | 1.0764 → 1.0765 | 0.0034181 → 0.0032911 |
| `mos_tt/1.080V/125C` | 1.0766 → 1.0766 | 0.0032976 → 0.0031836 |
| `mos_tt/1.200V/-40C` | 1.195 → 1.195 | 0.004814 → 0.0046441 |
| `mos_tt/1.200V/27C` | 1.1952 → 1.1952 | 0.00467 → 0.0045023 |
| `mos_tt/1.200V/125C` | 1.1954 → 1.1955 | 0.0043735 → 0.0042155 |
| `mos_tt/1.320V/-40C` | 1.3135 → 1.3135 | 0.0062553 → 0.0060604 |
| `mos_tt/1.320V/27C` | 1.3138 → 1.3139 | 0.0059701 → 0.0057736 |
| `mos_tt/1.320V/125C` | 1.3141 → 1.3143 | 0.0055088 → 0.0053176 |
| `mos_ss/1.080V/-40C` | 1.077 → 1.077 | 0.0027231 → 0.0026426 |
| `mos_ss/1.080V/27C` | 1.0771 → 1.0771 | 0.0027046 → 0.0026212 |
| `mos_ss/1.080V/125C` | 1.0771 → 1.0772 | 0.0026308 → 0.0025481 |
| `mos_ss/1.200V/-40C` | 1.1957 → 1.1957 | 0.0039437 → 0.0038045 |
| `mos_ss/1.200V/27C` | 1.1959 → 1.1959 | 0.003794 → 0.00366 |
| `mos_ss/1.200V/125C` | 1.1961 → 1.1962 | 0.0035509 → 0.003436 |
| `mos_ss/1.320V/-40C` | 1.3143 → 1.3143 | 0.005246 → 0.0050712 |
| `mos_ss/1.320V/27C` | 1.3146 → 1.3147 | 0.0049477 → 0.0047832 |
| `mos_ss/1.320V/125C` | 1.315 → 1.3151 | 0.0045274 → 0.0043824 |
| `mos_ff/1.080V/-40C` | 1.0756 → 1.0756 | 0.0043236 → 0.0041726 |
| `mos_ff/1.080V/27C` | 1.0757 → 1.0757 | 0.0042807 → 0.0041294 |
| `mos_ff/1.080V/125C` | 1.0758 → 1.0759 | 0.004083 → 0.0039392 |
| `mos_ff/1.200V/-40C` | 1.1941 → 1.1941 | 0.0058436 → 0.0056702 |
| `mos_ff/1.200V/27C` | 1.1943 → 1.1944 | 0.0056653 → 0.0054897 |
| `mos_ff/1.200V/125C` | 1.1946 → 1.1947 | 0.0052963 → 0.0051258 |
| `mos_ff/1.320V/-40C` | 1.3126 → 1.3126 | 0.0073871 → 0.0071885 |
| `mos_ff/1.320V/27C` | 1.3129 → 1.313 | 0.0070944 → 0.0068842 |
| `mos_ff/1.320V/125C` | 1.3133 → 1.3134 | 0.0065865 → 0.0063712 |
| `mos_sf/1.080V/-40C` | 1.0763 → 1.0763 | 0.003294 → 0.0031891 |
| `mos_sf/1.080V/27C` | 1.0763 → 1.0763 | 0.0032792 → 0.0031751 |
| `mos_sf/1.080V/125C` | 1.0765 → 1.0765 | 0.0031698 → 0.003075 |
| `mos_sf/1.200V/-40C` | 1.1947 → 1.1948 | 0.004672 → 0.0045249 |
| `mos_sf/1.200V/27C` | 1.195 → 1.195 | 0.0045195 → 0.0043768 |
| `mos_sf/1.200V/125C` | 1.1953 → 1.1953 | 0.0042357 → 0.0041058 |
| `mos_sf/1.320V/-40C` | 1.3132 → 1.3133 | 0.0061069 → 0.0059387 |
| `mos_sf/1.320V/27C` | 1.3135 → 1.3136 | 0.0058117 → 0.0056493 |
| `mos_sf/1.320V/125C` | 1.314 → 1.3141 | 0.0053652 → 0.0052086 |
| `mos_fs/1.080V/-40C` | 1.0765 → 1.0766 | 0.0035855 → 0.0034407 |
| `mos_fs/1.080V/27C` | 1.0766 → 1.0766 | 0.0035617 → 0.0034116 |
| `mos_fs/1.080V/125C` | 1.0767 → 1.0767 | 0.0034145 → 0.003277 |
| `mos_fs/1.200V/-40C` | 1.1951 → 1.1952 | 0.0050128 → 0.004815 |
| `mos_fs/1.200V/27C` | 1.1953 → 1.1954 | 0.0048443 → 0.0046469 |
| `mos_fs/1.200V/125C` | 1.1955 → 1.1956 | 0.0044997 → 0.004321 |
| `mos_fs/1.320V/-40C` | 1.3137 → 1.3137 | 0.006459 → 0.0062437 |
| `mos_fs/1.320V/27C` | 1.3139 → 1.3141 | 0.0061526 → 0.0059307 |
| `mos_fs/1.320V/125C` | 1.3143 → 1.3144 | 0.0056385 → 0.0054199 |

Each cell is `schematic → extracted` and **bold** marks a side that misses its own limit. The spreads are the nine T-15 measurements of the leg, latest minus earliest arrival over the 20 data lanes in ps for each feed and switching pattern, graded at the channel-eye family's pair limit. The arrivals are each lane's crossing in ps relative to that side's earliest lane, so a column reads as the skew from its first lane; the rails are the TX VDDIO minimum and VSS maximum at D19's slot during the edge. The corner id names the leg's one supply (`vsup`).
<!-- /delta-tables -->

**Every column spread is inside the ±60 ps limit at all 45 corners, extracted and schematic.** The nine spreads
read 2.58 to 45.84 ps extracted against 1.97 to 28.09 ps schematic, so the parasitics move a spread by −5.26 to
+17.75 ps, under a third of the limit. The worst is 45.84 ps (`end_alternate`,
`mos_ss/1.080V/-40C`, 14.16 ps inside the limit) against 28.09 ps schematic there: the one-end feed with the lanes
alternating at that slow corner also has the largest extracted-minus-schematic difference, +17.75 ps. The campaign
does not isolate its cause: the extracted side adds the drawn parasitics, and the pad loading differs too (the
curated deck omits the two ESD diodes per unit; `model_mismatch` lists `diodevdd_2kv` in the reference only). The same corner is the
binding one for seven of the nine; the two `*_alternate` steps from the centre and from both ends bind at
`mos_ss/1.080V/27C` (25.64 and 26.34 ps). Per process the worst reading is 45.84 ps at `mos_ss`, 35.94 ps at
`mos_fs`, 31.32 ps at `mos_tt`, 26.64 ps at `mos_sf` and 23.65 ps at `mos_ff` (`end_all_fall`,
`mos_ff/1.200V/-40C`).

What holds at every corner: all 20 lanes falling spreads wider than all 20 rising, at each of the three feeds;
the one-end feed gives the largest of the three spreads, for every pattern; and the centre feed the smallest for
all-rise and all-fall. The alternating pattern spreads widest of the three at every corner outside `mos_ff`, at
each feed. At the nine `mos_ff` corners all-fall is the widest at all nine from one end, while alternating is the
widest at five of them from the centre and three from both ends. The centre and both-ends feeds read within 0.76 ps of each other
(both ends is the lower at seven `mos_ff` corners, by less than 0.08 ps). The lanes arrive as the probe's did:
D0 first and D19 last from one end, D10 and D11 (tied) first and D0 last from the centre, D0 first and D10 and D11
(tied) last from both ends, at every corner; with the lanes alternating the first lane is D1 instead of D0 at 5 corners from one end
and 8 from both ends, D11 instead of D10 at 9 from the centre, and the last lane is D1 at 38 corners from the
centre and D11 at 38 from both ends, D0 and D10 at the other 7. At `mos_tt/1.200V/27C` all 207 extracted
readings are the single-corner probe's exactly ([`records/20261224T160755Z`](records/20261224T160755Z/record.json)),
and at `mos_ss/1.080V/125C` the one-end alternate spread is 37.61 ps against the 37.65 ps the standalone probe read
there. The rail droop at D19's slot follows the feed first: with all lanes rising, the minimum TX `VDDIO` is
1.0070 to 1.2366 V from one end, 1.0593 to 1.2969 V from the centre and 1.0721 to 1.3112 V from both ends over
the three supplies, 49 to 122 mV, 13 to 35 mV and 5 to 13 mV under the supply, and the extracted minimum
1.1 to 2.6 mV, 0.4 to 0.8 mV and 0.15 to 0.30 mV under the schematic side's, at every corner.

The campaign is the probe at PVT-FULL, with the probe's three qualifications unchanged and a fourth added. The
feed is the bench's input (one end, the centre or both ends), and `layout/` draws none of them, so the rail feed
stays undefined (DR-0038). The rails are the composed strip-and-strap ladder, because no extraction of the
assembled column yields a usable rail. Lateral coupling is unmodelled on this deck. And the curated deck omits the
two ESD diodes per unit (`model_mismatch` carries `diodevdd_2kv` on the schematic side only). The T-15 gap under
item 6 (`signoff/block-manifest.json`) therefore stays declared for the first three and no longer for a missing
PVT result; the campaign is cited under item 7 for T-15 beside the link campaign's `channel_eye` report.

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

**T-01 failed extracted at one corner** on this stream (diagnosed in DR-0041, answered by
DR-0042). At
`mos_ss/1.080V/-40C` no sampling phase of the twenty reads all 127 period bits of both lanes:
the best phase misreads 32, where the
schematic side has 6 phases open, and the DOUT edge count falls from 57 to 31. At `mos_ss/1.080V/27C`
the open phases fall from 10 to 4 and the row still passes. Every other corner passes. The
pre-layout row passes at all 45. Which cell and which parasitics do it is "The T-01 failure" below.

**T-17 passes extracted at all 45 corners** with DCD −0.234 % … +0.784 % on clk and clkb against ± 3 %,
from −0.414 % … +0.309 % on the schematic side, the largest extracted value at
`mos_ss/1.080V/27C`. The clock-path report's own status is nevertheless `error`: its four
report-only T-02 measurements, which are not item 7 rows (DR-0026) and carry no bound, find no 6th
DOUT crossing of the data lane on the extracted side at `mos_ss/1.080V/-40C` and produce a value at
the other 44 corners. The grader reads that as `check_failed` for the whole citation, so
`clock_path.pex.report.json` was cited `unmet` / `check_failed` for a row that passes; T-01's
failure at the same corner in the channel-eye leg ("The T-01 failure", DR-0041) is the same
phenomenon. The measurements were kept as the family defines them: dropping them after seeing
the result would be selecting the evidence. The report-only clock-path latency (`t04_latency_s`) is 213–490 ps extracted against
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

### The T-01 failure: which cell's parasitics close the eye

This section is history. It diagnoses the failure on the pre-DR-0040 stream `d44ff0ab…` and the
receiver without the DR-0042 PMOS pair. DR-0042 answered it, and the extracted bit-error test passes
at all 45 corners on the shipped stream (`records/20261227T232055Z/`). That test takes the fewest
errors over 20 absolute sampling phases. T-01 also requires T-14's data-to-forwarded-clock skew
limit, whose pooled statistical gate still fails.

`layout/pex/t01_localization_probe.py` runs the link campaign's failing corner
(`mos_ss/1.080V/-40C`) in local ngspice. It reads the request, bench, schematic DUT
and tool versions (klt 0.10.0 and KLayout 0.30.14) from `records/20261213T064802Z/`.
The four single-top SPICE decks in `replay/20261213T064802Z/` reproduce the campaign
netlists byte for byte. The probe reads the pre-DR-0040 GDS from Git at campaign commit
`0be25a769457e1f81ac77f64a2233303d1a38652` and verifies its SHA-256 and all four deck
hashes against `record.json` before staging any case. Use a checkout with that commit
available. To regenerate the decks using the archived GDS and extraction arguments,
add `--reextract` to the same command.

To replay the receiver-only case and the single-capacitor removal from the repository
root, use ngspice-47, uvx and the SG13G2 v0.3.0 PDK and OSDI models built with the
[simulation setup](../../sim/README.md#reproduce).

```bash
source sim/harness/env.sh
python3 -I layout/pex/t01_localization_probe.py \
  --case aib_io_rx --case 'receiver, no C_8' --json /tmp/t01-replay.json
```

Before reporting bit errors, the probe requires a
passing `t01_samples_compared` of 2,540 and 127 measured samples at each of the 20 phases.
The `--json` output pairs `t01_bit_err_ph` and `t01_samples_ph` by phase index (00–19).
The probe is a diagnostic; signoff grades come from 45-corner campaigns.

| Case | `t01_bit_errors` | `t01_open_phases` | DOUT edges, lanes A / B |
|---|---:|---:|---|
| **Swaps.** The link bench with these drawn cells extracted | | | |
| none: the schematic side | 0 | 6 | 57 / 57 |
| all four: the record's configuration | **32** | **0** | 31 / 31 |
| `aib_io_rx` | **32** | **0** | 31 / 31 |
| `aib_io_tx` | 0 | 6 | 57 / 57 |
| `aib_io_rx_clk` | 0 | 6 | 57 / 57 |
| `aib_io_tx_clk` | 0 | 6 | 57 / 57 |
| **Receiver.** `aib_io_rx` extracted alone, one class of its parasitic cards removed | | | |
| as extracted | **32** | **0** | 31 / 31 |
| every capacitor | 0 | 5 | 57 / 57 |
| every star resistor, set to 1 mΩ | **32** | **0** | 31 / 31 |
| `C_7` only | **32** | **0** | 31 / 31 |
| `C_8` only | 0 | 4 | 57 / 57 |
| `C_7` and `C_8` together | 0 | 4 | 57 / 57 |
| `CPAD` only (92.68 fF) | **32** | **0** | 31 / 31 |
| `C_4` (PADI) only | **40** | **0** | 31 / 31 |
| `C_6` (`vrn`) only | **32** | **0** | 31 / 31 |
| `CDOUT` only | **32** | **0** | 31 / 31 |
| `CVDDIO` and `CVSS` | **32** | **0** | 31 / 31 |
| the antenna diodes replaced by the DR-0031 `diodevdd_2kv` | **32** | **0** | 31 / 31 |
| **Schematic.** The schematic receiver with what the extraction adds | | | |
| `C_7` and `C_8` as lumped capacitors to ground | 0 | 1 | 57 / 57 |
| the PMOS mirror load widened 2x | 0 | 1 | 57 / 57 |
| both | **64** | **0** | 31 / 31 |

The receiver alone reproduces the complete extraction's 32 errors and 31 edges per lane. Its
best phase is 10, one step earlier than phase 11 in the campaign. The TX-only window shifts
from the schematic's phases 03–08 to 04–09. Each forwarded-clock cell alone retains 03–08.

The PMOS mirror nodes carry `C_7` (2.288725 fF at `d2`, the diode-connected node) and `C_8`
(2.706568 fF at `d1`, the output inverter's input). Removing `C_8` alone reopens phases
05–08 with `C_7` present. Removing both gives the same result, while removing only `C_7`
leaves 32 errors and zero open phases. Removing every explicit capacitor reopens five phases,
one short of the schematic's six. The star resistances and extracted devices both remain
in that control. Removing only the
PADI capacitor (`C_4`) raises the minimum error count from 32 to 40 while both lanes still
give 31 edges and no phase passes.

With only `C_8` removed, the probe compared both lanes at 2,540 sampling instants.
Each entry below applies to every phase in its range.

| Phase index | UIs compared per phase | Bit errors per phase, lanes A + B |
|---|---:|---:|
| 00–04 | 127 | 64 |
| 05–08 | 127 | 0 |
| 09 | 127 | 32 |
| 10–19 | 127 | 64 |

In the schematic, adding both capacitors to ground leaves one of the original six phases
open. Doubling the mirror width in this loaded schematic closes the last phase. In the
extraction the capacitors return to `vsubs` with a 1 TΩ DC tie to ground. The hard-tied
substrate trial failed to converge, so its effect remains open.

DR-0041 records this diagnosis. DR-0042 (#591) made the receiver change, and the 45-corner
extracted-link campaign on the redrawn stream reads `t01_bit_errors` = 0 at every corner
("The link campaign on the shipped stream").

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
its 45-corner campaign is `records/20261228T134223Z/` ("Results"; "The 45-corner campaign"
below), and the nine TT cases on the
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
named is the earliest and the latest lane (D10/D11: the two share that arrival).

| Feed | All 20 lanes rise | All 20 lanes fall | 10 rise, 10 fall | Min TX VDDIO at D19, all rise (V) | Max TX VSS at D19, all fall (V) |
|---|---:|---:|---:|---:|---:|
| `mos_tt/1.200V/27C` one end | 17.48 ps (D0, D19) | 19.96 ps (D0, D19) | 28.46 ps (D0, D19) | 1.1198 | 0.0717 |
| `mos_tt/1.200V/27C` centre | 3.58 ps (D10/D11, D0) | 4.24 ps (D10/D11, D0) | 13.48 ps (D10, D1) | 1.1775 | 0.0203 |
| `mos_tt/1.200V/27C` both ends | 4.11 ps (D0, D10/D11) | 4.95 ps (D0, D10/D11) | 14.12 ps (D0, D11) | 1.1914 | 0.0077 |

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
PVT-FULL, batch fleet) completed on 2026-12-28 as `records/20261228T134223Z/`, on its ninth
submission; "Results" above carries its tables and what they do and do not say. The eight
submissions before it were refused or lost, none of them a reading of the design. On 2026-12-15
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
launch, against the 58 min the request's 15 parallel shards a side took on the fleet as it
ran. #541 tracks that bench; the T-15 gap text in `signoff/block-manifest.json` now cites
the campaign and keeps the feed and the lateral-coupling model declared.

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
pin leg resumes. A third paced submission left at 13:07Z from the same worker and was not
heard from in this record; the fourth, at 13:42Z from another worker (`loom-crew-12`,
`batch-runner-submit` profile) with the same command and a kept `PEX_WORK`, landed as
`records/20261228T134223Z/`: the 15 schematic shards launched six at a time from 13:43Z and
were collected by 13:52Z (1.4 to 2.2 min each), the 15 extracted shards launched after them
six at a time, the last three by 14:25Z, and the last was collected at 14:40Z, with no
`batch_no_capacity`, no Spot interruption, and every job `runner_compatibility: match`,
`state: done`, exit 0. The wall clock was 58 min 0 s for the leg. At the open
`klt sim --list-jobs` read 432 of the fleet's 1024 vCPU in use. On the fleet's nodes
(8 physical cores) a three-corner extracted shard ran 12.4 to 15.7 min and was collected
13 to 16 min after launch (35 min on this worker's timing), well inside the 3600 s whole-job
ceiling.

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
| `t01_localization_probe.py` | local one-corner diagnostic behind "The T-01 failure": the link record's failing corner with one drawn cell at a time replaced by its verified extraction, the receiver's extraction with one class of parasitic cards removed at a time, and the schematic receiver with what the extraction adds. Needs the PDK; not a record. `--selftest` checks the DUT builder and the ablations without it |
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
| `20261224T160755Z` | `probe` | the column-skew leg, one corner (`mos_tt`, 1.200 V, 27 C), local, klt 0.10.0, on the shipped stream `f9d84ab6…`: nine steps, 207 `delta[]` rows, 0 errors, every `t15_column_*` within ±60 ps on both sides, and the four cells' netlists the current extraction record's (`20261224T110047Z`). Cited under T-15 in `measurements/row-evidence.json`; the campaign below reproduces its 207 readings exactly |
| `20261228T134223Z` | `delta` | the column-skew campaign on the shipped stream `f9d84ab6…`: the composed 24-slot column, PVT-FULL, batch fleet (9th submission; 30 shards, none lost, 58 min), klt 0.10.0, every drawn cell extracted in one multi-top run. 9315 `delta[]` rows, 0 fail, 0 error; all nine T-15 column spreads within ±60 ps at 45 of 45 corners on both sides, 45.84 ps at the worst (`end_alternate`, `mos_ss/1.080V/-40C`). Cited under 7.analog for T-15 and under T-15 in `measurements/row-evidence.json` |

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
python3 -I layout/pex/delta_tables.py layout/pex/records/20261228T134223Z --check  # README tables, the shipped stream's column-skew leg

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
runs anything. CI runs the five offline commands above (`scripts/ci/check_local.sh evidence`).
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
