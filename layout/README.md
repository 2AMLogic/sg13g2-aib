# layout

I/O cell and I/O column stream for T1 item 2 (layout, analog partition). Rows: T-22
(55 um pitch), T-23 (area per wire), DR-0007 (pitch, pad), DR-0010 (column and skew
matching).

The optional DR-0043 data RX is assembled in [aib_io_column_dr0043.gds](aib_io_column_dr0043.gds).
Generate it with `python layout/gen_io_column.py --data-rx dr0043` in the KLayout Python
environment. Select the same revision with `check_io_column.py --data-rx dr0043 layout/aib_io_column_dr0043.gds`.
It uses the standard bond opening, TX and clock cells. The corrected pin model
exceeds 100 fF, and the column supply-feed disposition is open.
[Physical record](pex/records/20261230T023046Z/README.md) · [Corrected electrical evidence](pex/records/20261230T075017Z/README.md)

The four analog cells and the 48-unit column match the PDK runset on the
promoted layout. A fixed TopMetal2 route joins every TX pad of the column to its
paired RX pad (the L1 on-die loopback, #182); with one compensation capacitor per
lane its extracted R is in the CH-3MM-RC band at typical sheet resistance and so is
its line C, and its lanes couple to their neighbours, a crosstalk term the channel
model does not have and that no line verdict reads
([below](#l1-loopback-route-182-2026-12-24)). The 96 physical pad diodes occupy a 55 × 100 µm footprint per
wire. Curated DRC reports zero violations, and so do the four mandatory
maximum-deck rules the curated deck omits (M1.c1, pSD.i, M2.d, LU.a; #614);
336 `Pad.d1R` markers remain (DR-0009). Analog LVS and power delivery
both grade `met` on the redrawn column. A 20 µm TopMetal1 strap over each rail, joined
by one via stack per cell (#609), brought the lane skew of the pre-resize 20-lane column at TT from
929 ps to 28.49 ps at the worst of nine feed and switching cases, inside the 60 ps T-15
pair limit.
PEX extraction and the earlier stream's 45-corner measurements are recorded
separately. [LVS results](lvs/README.md) · [PEX results](pex/README.md)

The digital partition's routed stream (`klt place-and-route` of the synthesized data path) is
in [`pnr/`](pnr/README.md).

## Resized TX column (#713)

The regenerated column has SHA-256 `0d9b0cd1d82d5d5e86d38c3ee44e27ec6e727d64c3286af2f015bbbdfa00da79`.
The layout generator compares the total width and terminals against the production netlist
before drawing any fingers. Each device below has a 0.13 µm channel length.

| Devices | Total width (µm) | Fingers | Drawn width per finger (µm) |
|---|---:|---:|---:|
| Mnd1p, Mnd2p | 2.68 | 1 | 2.68 |
| Mnr1p, Mnr2p | 12 | 6 | 2 |
| Mnr1n, Mnr2n | 1.6 | 2 | 0.8 |

The PMOS chain starts at x = 5.1 µm. Closing the three gaps between its devices
to 1 µm keeps the last well tap clear of `Mn`. The structural checks pass on the
regenerated stream. T-22 measures 55 µm pitch and T-23 measures 5,500 µm² per wire.
Each reaches its limit. The 24-slot half-column is 1,320 µm long.
[Bounding boxes](stats/t22-t23.json) · [LVS comparisons](lvs/README.md)

The curated DRC deck reports zero violations. The foundry maximum deck reports zero
M1.c1, pSD.i, M2.d and LU.a markers. Its 336 remaining markers are Pad.d1R.
The pad-stack tables with a test ring report zero. ERC reports zero findings with
one connected island per supply. [DRC and pad records](records/20261231T183612Z/) ·
[Analog ERC](erc/io_cells.erc-report.json)

All 24 fixed L1 lanes measure 16.52 Ω at typical sheet resistance and 0.6000 pF
including compensation. Minimum and maximum sheet resistance give 11.26 and 21.78 Ω,
outside the 13.2–19.8 Ω band. The lateral pass measures 283.58–531.63 fF per adjacent
pair over 23 pairs. The line budget and the lateral coupling are separate quantities.
[L1 resistance and capacitance](records/20261231T183612Z/l1_route_extraction.json) ·
[L1 coupling](records/20261231T185103Z/l1_coupling.json)

## Files

| File | What |
|---|---|
| `gen_io_column.py` | draws the stream from the design netlists and the PDK control primitive |
| `aib_io_column.gds` | committed stream, written by the generator (no timestamps, byte-reproducible) |
| `check_io_column.py` | structural checks: unit cell 55 x 100 um, column length, mirror symmetry about the column centre, gap-free abutment, no device shape under the pad opening; `--record` also writes `stats/io_column_slots.json`, the T-03 slot record (data, clock and spare slot counts per column, bound to the stream by sha256); `--check-record` is its PDK-free half |
| `check_pad_drc.py` | runs the foundry maximum deck on the column and the pad-stack tables with a test seal ring |
| `check_max_drc.py` | runs the foundry maximum deck for the four mandatory rules the curated deck omits (M1.c1, pSD.i, M2.d, LU.a) and fails on any count above its ceiling in `max_drc_ceilings.json`; `--check-record` is its PDK-free half |
| `max_drc_ceilings.json` | the per-rule ceilings and the deck hash, KLayout version, top and run mode the counts were verified with |
| `test_check_max_drc.py` | self-test of that checker on fixtures: the pass case, and each refusal (one increased count, a missing rule category, mismatched provenance, an incomplete run) |
| `l1_route_pex.py` | runs the pinned `klt extract --parasitics` on the 24 L1 lanes, once on the stream and once on a scratch copy without its MIM layers, and writes the R/C record with the compensation capacitors under `records/<utc-stamp>/`; `--check-record` is its PDK-free half, re-deriving every verdict, and each lane's capacitor, from the two raw reports |
| `l1_coupling_pex.py` | runs the same extraction with the lateral coupling pass, on a klt version given as an argument, and writes the lane-to-lane coupling record beside the R/C record it supplements; `--check-record` is its PDK-free half |
| `test_l1_route_pex.py` | self-test of the R/C record checker on the committed record and in-memory copies of it: the record verifies with one non-zero capacitor per lane, and each edit that would zero, mis-value or double-count a capacitor, or sever a verdict from its numbers, is refused |
| `test_l1_coupling_pex.py` | self-test of the coupling record checker: the committed record, and each refusal (lateral pass not run, a pair missing or unlike, a value off the report, another stream, a moved report or supplemented record) |
| `test_gen_io_column.py` | self-test of the generator's `--check` lane-spacing guard (`check_l1_plan`): synthetic lanes 1 nm apart across a 20 µm grid line in x, in y and at a corner are rejected, a pair at the spacing is accepted, a seeded plan is held to an all-pairs comparison, and the real 24-lane plan passes |
| `record_stats.py` | writes `stats/t22-t23.json`: the T-22 / T-23 summary from the `klt stats` bounding boxes of the unit cells and the abutted pair |
| `attest_item2.py` | runs the regenerate-and-check work, then writes `../signoff/attest/item2-analog.json` (and `item2-digital.json`) with `klt signoff --attest 2` |

The generator draws the logic and routing, and copies the PDK primitive from the committed control GDS. Device
type, W, L, ng and the net on each terminal are repeated from `design/*.spice` in the
generator, and the run aborts if they disagree with those netlists.

## Regenerate

From the repo root, with the pinned grader (`signoff/KLT_VERSION`):

```bash
K="uvx --from klayout-tools==$(cat signoff/KLT_VERSION)"
$K python -I layout/gen_io_column.py -o layout/aib_io_column.gds
$K klt diff layout/aib_io_column.gds <(git show HEAD:layout/aib_io_column.gds)   # equal after a clean regenerate
$K python -I layout/check_io_column.py layout/aib_io_column.gds
$K python -I layout/check_io_column.py layout/aib_io_column.gds \
    --record layout/stats/io_column_slots.json     # T-03 slot record, rewritten in place
python3 -I layout/check_io_column.py --check-record layout/stats/io_column_slots.json   # what CI runs
python3 -I layout/record_stats.py
$K python -I layout/attest_item2.py analog     # rewrites signoff/attest/item2-analog.json
$K python -I layout/l1_route_pex.py -o layout/records/<utc-stamp>   # L1 route R/C, append-only
python3 -I layout/l1_route_pex.py --check-record layout/records/<utc-stamp>
python3 -I layout/l1_coupling_pex.py --klt-version 0.10.9 --supplements layout/records/<utc-stamp> -o layout/records/<utc-stamp>   # L1 lane coupling, on a klt that computes it
python3 -I layout/l1_coupling_pex.py --check-record layout/records/<utc-stamp>
python3 -I layout/test_l1_route_pex.py layout/records/<utc-stamp>
```

CI has no klayout stack wired for this, so the generator run is not CI-checked; CI re-grades
the manifest, which re-hashes the committed stream against the citation. The generator
uses `klayout`, the repo's `design/` netlists and the committed control GDS.

## What is drawn

Cells: `aib_io_tx` and `aib_io_rx` (unit cells, 55 x 100 um, each with its own pad, the
`aib_pad_esd` structure and the `aib_tx_data` driver or `aib_rx_data` receiver),
`aib_io_tx_clk` / `aib_io_rx_clk` (the clk and clkb cells: two unit cells abutted),
`aib_io_column_tx` / `aib_io_column_rx` (24 slots each) and the top `aib_io_column` (the
TX column then the RX column).

- **Assembly choice.** The bond pad is the `PAD` of `aib_pad_esd`. The driver output is on
  `PAD`; the receiver input is on `PADI`, behind the series resistor. The TX cell leaves
  `PADI` on the secondary diodes only. The assembled I/O-cell reference
  netlists for LVS are generated by [`lvs/gen_reference.py`](lvs/README.md).
- **Column (DR-0010, DR-0016).** Slots 0..23: 11 data wires, clk, clkb, 9 data wires,
  **both spares**. Wires 0..21 run monotonically along the column -- data bits 0..19 on wires
  0..19, the two spares as wires 20 and 21 -- so repairing a fault at bit `pos` is a two-cell
  move of bits `pos..19` toward the spares, which is what DR-0016 decides ("Spares sit at one
  end of the I/O column, not at both ends"). The clk/clkb pair sits at the centre of the 22
  I/O cells, the matched span of the clock tree under the DR-0010 Amendment of 2026-11-01
  ("symmetric about the centre of the 22, not of the 20 data cells"); slots 11 and 12 of 24 are
  that centre. Odd slots are mirrored about their own vertical centre line, so neighbours abut
  mirror-to-mirror and the column **geometry** is mirror-symmetric about its centre (slot k and
  slot 23-k); `check_io_column.py` verifies that layer by layer. Only the slot *assignment* is
  asymmetric, and it may be: every non-clock slot holds the same unit cell at the same parity,
  so which wire a slot carries is carried by its `TM1lbl` label, not by its geometry -- which is
  why `check_io_column.py` also reads the slot labels and fails unless there are 20 data + 2
  spare + CLK + CLKB of them, the two spares are adjacent at one end, CLK/CLKB hold the two
  centre slots, and the wires run monotonically. The mirror order (spares at the slot-0 end) is
  equally compliant; the high-slot end was chosen only because it makes the wire numbering
  ascend with x.
  The shared `OE`/`PUN`/`PD` controls and the `VDDIO`/`VSS` rails run across each cell edge to
  edge on Metal3 and join by abutment. Over each rail a 20 µm TopMetal1 power strap runs
  edge to edge as well, joined to the rail by one Via3/Via4/TopVia1 stack per cell
  ([below](#power-straps-over-the-rails-609-2026-12-24)). The cells carry no clock input in the analog
  partition (the DDR registers are in the digital data path), so the "balanced clock tree"
  here is only the central placement of the clk/clkb cells; their `DIN` stubs are mirror
  images of each other. Any clock tree to the data path belongs to the digital flow.
- **Length (DR-0007).** 20 data wires span 20 x 55 = 1100 um. The column is 24 slots =
  1320 um because it adds the two AIB spare wires (DR-0003) and the clk/clkb pair.
- **Pad (DR-0007).** The 30 × 30 µm passivation opening exposes TopMetal2.
  Four perimeter rows of TopVia2 connect it to the TopMetal1 PAD plate over
  the M3–M5 landing. The dfpad marker covers the TopMetal2 plate.
  Its center lies at x = 23 µm in an upright cell. The 48 wire-bond openings
  have alternating center spacings of 64 and 46 µm, giving 16 µm minimum
  edge clearance. T-22 measures the 55 µm cell abutment.
  Dp1 is rotated above the opening with its M2 anode connected by a Via2 array to
  the M3 landing. Dp2 sits upright beside the opening and reaches PADI behind Resd.
  Both M2 well pins strap to VDDIO and both M1 substrate rings connect to VSS.
  The structural check probes the placed PDK pins and checks the opening for device shapes.
- **Routing.** Devices are placed by hand-chosen rows in the generator; nets are routed
  by a deterministic maze router on a 0.8 um grid (Metal2 vertical, Metal3 horizontal).
  The unit cells route to completion (no unrouted terminal), and a connectivity trace over
  the metal stack finds no short between the labelled nets `PAD`, `VDDIO`, `VSS`, `OE`,
  `PUN`, `PD` and `DIN`/`DOUT`. That trace is not LVS: opens and wrong connections are not
  excluded.

## Measured, and what is not

`stats/t22-t23.json` (from `klt stats` of the drawn cells, labelled layout-measured and
pre-extraction): unit-cell pitch 55.0 um, abutted pair 110.0 um (55.0 um each), area per
wire 5500 um2 (55 x 100 um bounding box, pad included). T-22 and T-23 sit exactly at
their limits; they are met, with no margin, and the 80 um fallback is not invoked. The
bounding box of a cell that is defined to be 55 x 100 um (the `prBoundary`) says the
cell was drawn to that box; the contents are what must fit, and they do (every drawn
shape is inside it). The verdict of record for both rows is the item 8 aggregate
(`measurements/characterization-report.md`), which cites this record through
`measurements/row-evidence.json`; the numbers here are its input, not a second grading.

`stats/io_column_slots.json` (from `check_io_column.py --record`, #660) is the T-03 record.
For each column it lists the wire each of the 24 slots carries, read from the stream's
TM1lbl labels: 20 data, CLK, CLKB and the 2 spares, bound to the stream by its sha256.
It is rewritten in place when the stream is regenerated. `--check-record` (PDK-free, what
CI runs) fails when the record does not name the shipped stream's sha256, or when a count
or verdict in it does not follow from the labels it lists. The T-03 grade is the item 8
aggregate's, on the record's `data` counts; this record is its input.

### DR-0017 regeneration (#140)

The generator's device table follows the merged DR-0017 netlists: `Mp` 54 fingers and `Mn` 22
fingers (w = 1 um each) with drains on the internal nets `DP` / `DN`, two series `rppd` legs
(`Rsp`, `Rsn`, 10 um x 0.5 um, `DP` / `DN` to `PAD`), and `Dp1` 4.5 x 4.5 um. `Mn` moved to the
row above `Mp` and the two legs sit right of it, because 54 + 22 fingers do not fit in one 55 um row.

T-22, `LAYOUT` evidence (layout-measured, pre-extraction): the regenerated `aib_io_tx` and
`aib_io_rx` still fit the 55 um pitch. Over the device layers (`Activ`, `GatPoly`, `NWell`, `pSD`,
`M1`, `PolyRes`) the x extent of `aib_io_tx` is 2.63 .. 53.77 um, so the cell is 1.2 um clear on the
right and 2.6 um on the left; the highest device shape is at y = 48.4 um, below the pad plate
(y >= 54.2 um). No shortfall, so the 80 um fallback (DR-0008) is not invoked and no spec was changed.
Whole-cell DRC is clean (`records/20261110T082915Z`) and column LVS matches (see `lvs/README.md`).

T-25, `LAYOUT` half only: the drawn `Dp1` is 4.5 x 4.5 um (20.25 um2, was 100 um2), the two
series legs are 10 um wide each, and `Mn1` and the clamp are unchanged. This is drawn area and
width, not an ESD level; no discharge-path metal sizing was done here.

Not established by this stream, each its own issue: ERC (#41),
extracted parasitics and skew (#42, #44), the ESD level T-25 (diode and clamp drawn at
the schematic sizes, but supply and discharge-path metal widths are not sized for 0.5 A,
and the deck has no pad or ESD coverage, 2AMLogic/klayout-tools#3854), T-24 pad
capacitance. The DRC result is in [DRC records](#drc-records); it comes from a partial
curated deck and says nothing about pad, ESD or latch-up rules.

### Predriver pull-up regeneration (#187, 2026-11-13)

PR #164 widened the TX predriver NOR pull-ups `Mnr1p` and `Mnr2p` to `w=8u ng=4` in
`design/aib_tx_data.spice` / `design/aib_tx_clk.spice` but did not touch the layout, so the
generator's self-check failed (`AssertionError: Mnr1p`) and the stream could not be regenerated at
all. The device table now carries both at four 2 um fingers.

Placement: the two pull-ups are 1.14 um wider each, and with the 2.0 um device gap row 33 used,
`Mnr2p`'s n-well bulk tap landed on top of `Mn` at x = 28.0 - a 0.01 um metal1 overlap between
`Mn`'s drain stripe and the tap that tied `DN` to `VDDIO`. `check_io_column.py` caught it as
`each resistor's two ends are on separate metal clusters, neither on a rail (50.50,34.40)` (the
`Rsn` leg, whose `DN` end was then on the `VDDIO` cluster). The fix is placement only: `Mnd1p`
keeps its x and the three gaps behind it close from 2.0 um to 1.2 um, which ends the row-33 pmos
chain at 26.81 um, clear of `Mn`. The schematic and specification are unchanged. The structural checker verifies both
`Mp` well-tap plates reach VDDIO through metal and vias.

T-22 / T-23, `LAYOUT` evidence (layout-measured, pre-extraction): unchanged. Over the device
layers (`Activ`, `GatPoly`, `NWell`, `pSD`, `M1`, `PolyRes`) the x extent of `aib_io_tx` is still
2.63 .. 53.77 um (2.63 um clear on the left, 1.23 um on the right) and the highest device shape is
still at y = 48.43 um, below the pad plate at y >= 54.2 um; the widened devices grow into the row,
not past its ends. The cell contents fit the 55 x 100 um box, so the 80 um fallback (DR-0008) is
not invoked and no spec row was touched. `stats/t22-t23.json` re-measures 55.0 um pitch and
5500 um2 per wire, both still met with no margin.

Downstream, all re-run on the new stream: structural checks clean
(`check_io_column.py` exit 0), whole-cell DRC clean (`records/20261113T112710Z`), the five LVS
compares `match` and the negative control `mismatch` (`lvs/README.md`), ERC `erc_status: clean`
with 0 findings, `stats/` and `signoff/attest/item2-analog.json` regenerated, and
`signoff/block-manifest.signoff.json` re-graded: `2.analog`, `3.analog`, `4.analog` and
`11.analog` all read `met`, on the same 18 / 22 T1 total as before.

### Spare placement (#248, 2026-11-13)

DR-0016 ("both spares at one end") is ratified, but `build_column` labelled the slots
`SP0, D0..D9, CLK, CLKB, D10..D19, SP1` -- one spare at **each** end. The cell count, pitch,
length and symmetry were already right (22 I/O cells per direction plus the clk/clkb pair,
slots 24, length 1320 um); what was wrong was which slot carried which wire, and no check read
the slot order, so it passed. The order is now
`D0..D10, CLK, CLKB, D11..D19, SP0, SP1` and `check_io_column.py` has four new checks that read
the `TM1lbl` slot labels (count by class, spares adjacent at one end, CLK/CLKB on the two centre
slots, wires 0..21 monotonic). Run against the pre-fix stream those four fail (two per column,
exit 1) while every pre-existing check still passes; against the regenerated stream all 38 pass.

Seeded check (run locally with the pinned klt; not in CI, which installs no klayout). Rewriting
only the 24 label strings in a scratch copy of the column and re-running the checker: the
committed order passes (so the rewrite harness itself perturbs nothing), and each of five seeded
wrong orders is caught -- spares at both ends, clk/clkb off centre by one slot, two data wires
swapped with the spares still at one end, a data wire duplicated and one missing, and the two
spares adjacent but in the middle of the run. The mirror order
(`SP1, SP0, D19..D11, CLKB, CLK, D10..D0`) passes, as the Column bullet above says it should.

Nothing moved. Only the 24 label *strings* per column cell changed: the non-text geometry of
every cell is bit-identical to the pre-fix stream (independently digested over all layers with
text excluded) and all 54 label positions are unchanged. The `klt signoff` geometry digest does
cover text (`_canonical_shape_token` renders a text shape as `text <Text.to_s()>`, which carries
the string), so the stream hash, the geometry digest and
`signoff/attest/item2-analog.json` all change and were regenerated.

Downstream, all re-run on the new stream: structural checks clean (`check_io_column.py` exit 0,
38/38), whole-cell DRC clean (`records/20261113T231304Z`), the five LVS compares `match` and the
negative control `mismatch` (`lvs/README.md`), ERC `erc_status: clean` with 0 findings, and
`signoff/attest/item2-analog.json` plus `signoff/block-manifest.signoff.json` regenerated:
`2.analog`, `3.analog`, `4.analog` and `11.analog` all still `met`, 16 / 22 T1 `met` as before.
Every one of those re-runs is byte-identical to its predecessor apart from the stream hash, which
is the evidence that a label rename is what it looks like. `stats/t22-t23.json` and the item 8
report re-derive unchanged (`klt stats` measures bounding boxes; a label at the cell centre moves
nothing), so they are not re-committed. No spec row, bound or decision record was touched.

**Re-run separately (#253):** `pex/records/20261113T130842Z/` (the four `klt extract` reports
under item 7.analog) bound the pre-fix stream hash, and re-running needs `PDK_ROOT`
(ihp-sg13g2 0.3.0), which the host this ran on does not have. It was re-run on a host that does
as `pex/records/20261114T025329Z/`, which binds the committed stream
`175eb50e…`; `signoff/block-manifest.json` now cites that record under 7.analog and the
re-grade is unchanged (`unmet` / `check_failed`). The four extracted cells are the **unit**
cells (`aib_io_tx`, `aib_io_rx`, `aib_io_tx_clk`, `aib_io_rx_clk`), whose contents this change
does not touch at all, and the re-run confirms it measurably: every one of the four
`extraction.netlist_sha256` values is unchanged, as are the device counts (42/84/138/276) and
net counts (6/10/17/29), so the two records differ in exactly one field each —
`provenance.input.content_hash`. `20261113T130842Z/` is append-only history and was not edited.
The `lvs/*.diag.*` reports are untouched history and already did not reproduce (they bind a
stream older than either of these).

### Resd resize (#387, 2026-11-20)

PR #332 shortened `XResd` to `w=2u l=1u` in `design/aib_pad_esd.spice` but the generator
table still drew `Resd` 2 um x 2 um, and nothing ran the generator's own table check between
regenerations, so the committed stream (and with it items 2, 3, 4 and 11 / analog) sat on a
series resistor twice the schematic's length. `ESD_RES` is now the netlist size (2 um wide,
1 um long), and the comparison that would have caught the drift -- `check_against_netlists`,
which already existed -- runs in the CI evidence job on every push as
`python3 -I layout/gen_io_column.py --check` (the generator's new check-only entry point;
klayout is imported only on the geometry path, so the check is stdlib-only). Demonstrated
both ways: the check passes on this table and fails at `AssertionError: Resd` with the old
2 um length restored in a scratch copy.

The resistor body on PolyRes measures 24.85-25.85 um x 16.60-18.60 um in both `aib_io_tx`
and `aib_io_rx` (1 um along the current path, 2 um wide), against 24.85-26.85 um before. Everything
else in the unit cells is unchanged. Downstream, all re-run on the new stream
(`54b42956…`): structural checks clean (`check_io_column.py` exit 0, 38/38), whole-cell DRC
clean (`records/20261120T202314Z`), the five LVS compares `match` and the negative control
`mismatch` with the same counts as before (`lvs/README.md` "Issue #387"), the analog ERC
report re-binds the stream (`erc_status: clean`), `stats/` per-layer numbers re-measure the
smaller body, `signoff/attest/item2-analog.json` regenerated, and the four `klt pex`
extractions re-run as `pex/records/20261120T202530Z/` with unchanged device/net counts
(42/84/138/276 devices, 6/10/17/29 nets). The manifest re-cites the new records and the
re-grade keeps `2.analog`, `3.analog`, `4.analog` and `11.analog` `met` (16 / 22 T1 as
before); `7.analog` stayed `unmet` / `check_failed` on the extraction-only record. The #226
delta campaign ran on the next stream, `d44ff0ab…` (#398), as `pex/records/20261210T210852Z/`.

### Mandatory-rule corrections (#614, 2026-12-21)

The foundry maximum deck reported 11,450 markers under four mandatory rules that the
curated deck does not check ([below](#mandatory-rules-the-curated-deck-omits-614)), all of
them drawing style in `mos()` and `Router.emit()`: Metal1 stripes and tap plates with no
endcap beyond their contacts, a pSD halo of 0.18 µm where pSD.i asks 0.30, 0.09 µm² Metal2
via landings, and one n-well tie for the 31 µm `Mp`. Each is corrected at its source and
all four rules now report zero. The schematic and specification are unchanged. The structural checker verifies both
`Mp` well-tap plates reach VDDIO through metal and vias.

Nothing moved. The cell is still 55 × 100 µm: `stats/t22-t23.json` re-measures a 55.0 µm
pitch and 5500 µm² per wire, both still met with no margin, and over the device layers
(`Activ`, `GatPoly`, `NWell`, `pSD`, `M1`, `PolyRes`) the x extent of `aib_io_tx` is
unchanged at 2.63 .. 53.77 µm. The corrections grow shapes inside their rows, so the 80 µm
fallback (DR-0008) is not invoked and no spec row was touched.

Downstream, all re-run on stream `b5fe8a73…`: structural checks clean
(`check_io_column.py` exit 0, 95/95), whole-cell DRC clean
(`records/20261221T211900Z`), the four cells and the column `match` on the PDK runset with
the same counts as before (15 / 24 / 19 / 47 devices per cell; 879 / 455 / 101 in the
column) and the seeded column defect still `mismatch` (`lvs/README.md`), the analog ERC
report re-binds the stream (`erc_status: clean`, 0 findings; its spec gained the 24 new
`Mp` tie boxes), the pad-stack record is unchanged (336 Pad.d1R, zero elsewhere),
`signoff/attest/item2-analog.json` and `signoff/block-manifest.signoff.json` were
regenerated with all 22 verdicts unchanged (16 / 22 T1 `met`), and the four `klt pex`
extractions were re-run as `pex/records/20261221T211917Z/` with unchanged device and net
counts (50 / 80 / 136 / 272 devices, 9 / 10 / 17 / 29 nets). The standalone column-skew
probe on this stream gives 852.38 ps for end feed, all-rise (852.86 ps on `9014c385…`
and 851.78 ps on `bcaa6882…`), so
T-15 stays open (#609).

### Power straps over the rails (#609, 2026-12-24)

With all 24 wires switching together, the lanes of the preceding streams arrived up to
929 ps apart against the 60 ps T-15 pair limit (`bb8237d6…`; 852.38 ps for the one-end,
all-rise case on `b5fe8a73…`), and a lane's arrival followed its distance from the feed
(`pex/README.md`, "The T-15 column-skew bench"). The cause is the rail's
resistance, measured before anything was redrawn: on the composed bench, scaling both
rails' ohms per slot down moved the one-end, all-rise spread 852.38 → 90.63 → 27.36 →
9.19 → 0.00 ps at 2.561 → 0.256 → 0.0768 → 0.0256 → 0 Ω per slot, linear at about
355 ps per Ω per slot, and with ideal rails the 20 lanes arrive together. Every cell's
switching current crossed the 1.6 µm Metal3 rail alone, 2.561 Ω per slot and 61.5 Ω end
to end at the deck's 0.088 Ω/□.

`power_strap` now draws a 20 µm TopMetal1 band over each rail, edge to edge across the
cell (VSS y 0–20 µm, VDDIO y 31.6–51.6 µm), joined to the rail by one stack of nine
Via3/Via4/TopVia1 cuts per cell at x 28.4–38.0 µm, between the Via2s every unit lands on
its rails. TopMetal1 was unused below the pad: the bands stop 1.8 µm under the pad's
TopMetal1 (TM1.b, 1.64 µm). The VDDIO stack is staggered, its TopVia1 row inside the band
and its Via3 row on the rail, with the Metal4 landing bridging both and 0.8 µm clear of
the pad's Metal4 plate; the VSS stack is straight. The bands carry the rail's name on
`TM1lbl` beside the rail's own `M3lbl`, so LVS, extraction and `column_rail_probe.py`
read each band as its rail. At the deck's 0.018 Ω/□ a band is 0.0495 Ω per slot; in
parallel with the strip the rail is 0.0486 Ω per slot, 1.17 Ω end to end, 52.7× less.
A 10 µm band (0.095 Ω per slot) was drawn and measured first: 45.59 ps worst of the nine
TT cases, but 57.54 ps at `ss/1.080V/125C` for the worst case, 4 % under the limit, so the
bands were widened to 20 µm before the campaign in #541 grades them: 28.49 ps worst of the
nine TT cases, 37.65 ps at that corner in the same standalone probe. The campaign itself
(`layout/pex/records/20261228T134223Z/`) passes at all 45 corners, 45.84 ps at the worst
(`end_alternate`, `ss/1.080V/-40C`), 37.61 ps at `ss/1.080V/125C`.

Nothing else moved: no device, net, well or schematic changed, and the cell is still
55 × 100 µm (`stats/t22-t23.json`: 55.0 µm pitch, 5500 µm² per wire, both met). The rail
feed is still undefined (DR-0038): the bands carry the current between cells, and where
the supply reaches them is for the assembly to say.

Downstream, all re-run on stream `c98eb155…`: structural checks clean
(`check_io_column.py` exit 0, 95/95), whole-cell DRC clean (`records/20261224T033710Z`),
the foundry maximum deck with the same count in each of its 272 categories as on
`b5fe8a73…` (336 Pad.d1R, the four gated rules at zero), the pad tables at zero, the
four cells and the column `match` on the PDK runset with the same counts as before
(15 / 24 / 19 / 47 devices per cell; 879 / 455 / 101 in the column) and the seeded
column defect still `mismatch` (`lvs/README.md`), the analog ERC report re-bound to the
stream (`erc_status: clean`, 0 findings, each supply still one island), `stats/` and
`signoff/attest/item2-analog.json` regenerated, and the four `klt pex` extractions re-run
as `pex/records/20261224T034051Z/` with unchanged device and net counts (50 / 80 / 136 /
272 devices, 9 / 10 / 17 / 29 nets). The column bench reads both conductors off the
stream (`benches/column_plan.json`), and the nine-case measurement on this stream is in
`pex/README.md` ("The T-15 column-skew bench").
### L1 loopback route (#182, 2026-12-24)

The spec's L1 test configuration (`spec/test-configuration.md`, "L1: on-die loopback") is a TX pad
driving an RX pad of the same die through a TopMetal2 line that emulates `CH-3MM-RC`. Until now
that line was a declared ±20 % R/C band in the simulation record and nothing was drawn. The
operator ruling of 2026-12-12 assigns the fixed route to one outbound group: all 22 wires and the
clock pair, 24 lanes, TX pad k to RX pad k for every column slot k. L2 stays a separate bonded
group. The route is a fixture: it cannot select L1 or L2 per wire, which the ratified T-29 target
requires (DR-0033), so it supports T-29 and does not grade it.

**What is drawn.** One TopMetal2 path per lane in the top cell, no via, 3.492 µm wide
(`TM2.a` is 2.0; below the 5.0 µm at which the recommended `TM2.bR` asks 5.0 µm space), 2.0 µm
from every other lane (`TM2.b`). Each lane leaves its TX pad upward, runs right along its own
band above the pads, turns down outside the right end of the RX column, comes back left below the
cells and enters its RX pad from below. The 24 bands nest, lane 0 highest and outermost, which is
what keeps 24 such paths from crossing on one layer; it also makes each lane longer than the one
inside it. Every lane is therefore brought to the same drawn length, 5239.234 µm or 1500.35
squares, by a series meander on its band: the band stops at the first tooth and resumes after the
last, each gap is bridged by one link alternately at a tooth top and at the band level, and the
current climbs every tooth. At the RSTM2 typical 11 mΩ/sq that is 16.50 Ω, the model's value. The
plan is solved in integer nm in `l1_plan()` (`gen_io_column.py`), so the lengths are exactly
equal after rounding and the width is solved to 1 nm; `python3 -I layout/gen_io_column.py --check`
re-derives it with no klayout and fails if the lanes ever differ or come closer than `TM2.b`
anywhere, including across the 20 µm grid lines its pairing buckets the rectangles on (#634;
`test_gen_io_column.py`). The unit and pair cells are unchanged: the route lives in
`aib_io_column`, the stream outside them grows from 2640 × 100 µm to about 2772 × 553 µm, and the
column cells stay mirror-symmetric (DR-0010).

**Structural check.** `check_io_column.py` reads the route from the stream: the width from the
stripe above TX pad 0, then per lane that its TX pad's TopMetal1 and TopMetal2 plates and its RX
pad's are one conductor through TopVia2, that the 24 lanes are 24 distinct conductors, that each
touches only its own two plates, that all 24 have exactly equal drawn length (route area outside
the plates over the width), that nothing is wider than the width or narrower than `TM2.a`, and
that no route shape lies over a bond opening. The two earlier TopMetal2 checks became "every bond
plate carries TopMetal2" (Pad.i) and these, because a lane is one conductor with two plates, not
one plate per pad. Against the pre-route stream the route checks fail as expected; against
scratch copies with one seeded defect each (run locally with the pinned klt; CI has no klayout) a
missing join, a join landed on the neighbouring RX pad, one tooth removed, and a bridge between
two lanes each fail one to four of the 101 checks that all pass on the clean stream.

**LVS.** A lane is one net with one port, `PAD k`: the RX pad of a joined lane is an internal
node and carries no port of its own, so the column has 77 ports instead of 101, and
`lvs/gen_reference.py` builds RX slot i on the TX pad's net. The runset's parallel-device
combination then merges each lane's two VDDIO–pad–VSS `diodevdd_2kv`, so the column compares
831 devices (72 of them diodes) where it compared 879 (96); see `lvs/README.md`.

**Extraction, route alone** (first record,
[records/20261224T044801Z](records/20261224T044801Z/l1_route_extraction.json), stream `b47a2b92…`,
pinned klt 0.10.0, `klt extract --parasitics --parasitics-top-cell-only`). All 24 lanes read alike
because they are drawn alike. Per lane, against `CH-3MM-RC`:

| Quantity | Extracted | Band | Result |
|---|---:|---:|---|
| R, RSTM2 typ 11 mΩ/sq | 16.504 Ω | 13.2 to 19.8 Ω | in band, 24 of 24 lanes |
| R at RSTM2 min 7.5 mΩ/sq | 11.253 Ω | 13.2 to 19.8 Ω | below band (reported apart) |
| R at RSTM2 max 14.5 mΩ/sq | 21.755 Ω | 13.2 to 19.8 Ω | above band (reported apart) |
| line C, route plus compensation capacitor (none drawn) | 0.386 pF | 0.48 to 0.72 pF | **out of band, 24 of 24 lanes** |
| cells' own C (two bond pads, ESD, driver or receiver) | 0.169 pF | not part of the line | reported apart |
| inductance | none modelled | not graded | the extractor is quasi-static RC |

The record's status is `fail`, on C. The route's own capacitance is short of the model's line by
0.09 pF at the band edge and 0.21 pF at its centre; `spec/test-configuration.md` allows an
explicit capacitor to close that, which is what the [next section](#l1-compensation-capacitors-182-2026-12-24) draws. The RSTM2
process spread (−32 % / +32 %) is wider than the ±20 % band, so the comparison is made at the
typical sheet resistance and the min and max are shown beside it. The model is the pinned
extractor's first-order lumped RC from the curated deck's table at its `nominal` corner; the
route's inductance, which DR-0009 records as not reproduced, is neither modelled nor measured.
The earlier extraction attempt, with the meander bridged by a continuous band under it, showed
why the comb is a series path: the current took the band and the extracted R fell to 13.0 to
16.2 Ω across the lanes, and the extractor's fragment fit could not see the enclosed notches.

**Lane coupling** ([record](records/20261224T082946Z/l1_coupling.json), klt 0.10.9; #635). The
pinned extractor does not see the lanes' sidewall coupling: at 0.10.0 the curated sg13g2 deck has
no sidewall coefficients (`2AMLogic/klayout-tools#9653`), so the report above carries
`lateral_coupling: null` and `cc_count: 0`, and, asked for the term, it answers `unmodelled`. klt
0.10.9 computes it, so the same extraction with `--critical-net-pattern 'PAD*'` was run there on
the same stream `b47a2b92…`. The repo pin is not moved for this (`l1_route_pex.py --check-record`
requires the pin), so this is a second, supplementary record beside the first, as the LVS reports
already use 0.10.9. On 0.10.9 every lane's route R and ground C read what they read on 0.10.0
(16.5039 Ω and 0.386 pF), and `l1_coupling_pex.py --check-record` holds the two records to that,
to the stream, to the report and to every value below.

Within that model each lane couples to the lanes beside it and to no other net, all on TopMetal2.
Per adjacent pair, in fF and as a multiple of the route's own 0.386 pF to ground:

| Pair | fF | × ground C | Pair | fF | × ground C |
|---|---:|---:|---|---:|---:|
| D0–D1 | 464.7 | 1.20 | CLKB–D11 | 529.3 | 1.37 |
| D1–D2 | 470.2 | 1.22 | D11–D12 | 531.6 | 1.38 |
| D2–D3 | 476.6 | 1.23 | D12–D13 | 530.5 | 1.37 |
| D3–D4 | 479.3 | 1.24 | D13–D14 | 497.5 | 1.29 |
| D4–D5 | 488.3 | 1.26 | D14–D15 | 465.0 | 1.20 |
| D5–D6 | 490.6 | 1.27 | D15–D16 | 438.4 | 1.14 |
| D6–D7 | 497.0 | 1.29 | D16–D17 | 405.5 | 1.05 |
| D7–D8 | 499.8 | 1.29 | D17–D18 | 378.5 | 0.98 |
| D8–D9 | 508.8 | 1.32 | D18–D19 | 345.1 | 0.89 |
| D9–D10 | 511.1 | 1.32 | D19–SP0 | 317.6 | 0.82 |
| D10–CLK | 517.5 | 1.34 | SP0–SP1 | 283.6 | 0.73 |
| CLK–CLKB | 520.3 | 1.35 | | | |

The 23 pairs sum to 10.65 pF. D0 and SP1, the outer lanes, have one neighbour; the other 22
lanes have two, and see 0.60 to 1.06 pF of coupling in total. The pairs around the clock are the
strongest: CLK and CLKB are adjacent lanes, 0.520 pF apart, and each also couples to its data
neighbour, D10 at 0.518 pF and D11 at 0.529 pF.

What this changes. Not the table above. Coupling to a neighbouring signal lane is a crosstalk
term, not a loading term: the CH-3MM-RC line C is line-to-ground, the coupling is not added to
it, the ground-C verdict (`fail`, 0.386 pF against 0.48 to 0.72 pF) and the ±20 % band stand as
they were, and no band grades the coupling. What changes is what the fixture is known to be: 24
coupled lanes, not 24 independent RC lines. `CH-3MM-RC` has no crosstalk term
(`spec/channel-model.md`, DR-0005: "not modeled in this version"), and the committed L1 bench
(`sim/channel-eye/tb_l1.cir`) gives one lane its own ladder with no neighbour. A T-29 run through
this fixture with neighbouring lanes switching will therefore see crosstalk, of the same order as
each lane's own capacitance to ground, that neither the channel model nor those records contain.
So an L1 result is evidence about this fixture, the I/O array at 2.0 µm lane pitch, and not a
reading of the channel model's behaviour; the per-lane line claims are unchanged. The received-bit
check that #446 opens should carry this coupling between adjacent lanes, the per-pair values
above, or state that it does not.

Two limits on reading the numbers. The channel model's 0.20 pF/mm is declared "(to ground,
includes neighbor coupling)" and its crosstalk row says that value "is meant to include neighbor
coupling to a quiet neighbor" (DR-0005), whereas the extracted 0.386 pF is the route's own ground
term alone; the extractor adds the lateral term without deducting it from that fringe term, so
the two cannot be summed into a quiet-neighbour line C without counting one field twice. The
[compensation capacitor](#l1-compensation-capacitors-182-2026-12-24) is sized against the first
reading, the route's own ground term alone; no coupling is credited to the line. And the figures are a first-order model at the deck's `nominal` corner: facing-edge length
within TopMetal2's own minimum-spacing lookback, for the whole lane nets, route and pad plates
alike, with no fringe shielding and nothing measured to calibrate it against. They are to be
quoted as uncalibrated.

**Downstream, all re-run on stream `b47a2b92…`** (the #609 power straps under this route, after both landed): structural checks clean (101 of 101),
whole-cell DRC clean (`records/20261224T044801Z`), the pad-stack record unchanged (336 `Pad.d1R`,
zero elsewhere, after every pad stub was made to run 7.5 µm before it turns so `Pad.fR` holds),
the four mandatory maximum-deck rules at zero, the NWell census unchanged (334 regions, 72 pairs
at 1.0 µm), the four cells and the column `match` on the PDK runset with the seeded column
defect and the two join controls `mismatch` (`lvs/README.md`), the analog ERC report re-bound
(`erc_status: clean`, 0 findings), `stats/` and `signoff/attest/item2-analog.json` regenerated,
the four `klt pex` extractions re-run as `pex/records/20261224T045053Z/`, and the manifest
re-graded with all 22 verdicts unchanged. T-29 cites the extraction as supporting TC evidence
(`measurements/row-evidence.json`); the item 8 aggregate reads 15 pass, 5 fail and
10 not-yet-measured, as it does without the route.

### L1 compensation capacitors (#182, 2026-12-24)

`spec/test-configuration.md` ("L1: on-die loopback") asks for an added explicit capacitor when
the route alone is short of `CH-3MM-RC`'s 0.60 pF line, and the route alone reads 0.386 pF. Each
lane now carries one `cap_cmim` from the lane net to VSS, 46.58 × 3.0 µm of MIM over a Metal5
plate, 0.2136 pF by the PDK's model, all 24 alike including CLK/CLKB. Line C is 0.600 pF, in the
0.48 to 0.72 pF band on all 24 lanes ([record](records/20261224T081721Z/l1_route_extraction.json),
status `pass`).

**Where the tap is.** Every capacitor is tapped at the same path distance from the TX plate edge:
2621.977 µm, 50.05 % of the 5239.234 µm lane. That is the lane's midpoint to within 2.4 µm. The
lanes are nested and each straight run of one lane lies at another lane's path distance (the TX
stub is 7.5 to 329.5 µm long, the right stub 101.6 to 549.9 µm, the lower band 30 to 1431 µm), so
no straight segment is common to all 24 lanes except the last 50 µm before the RX pad, and the
midpoint is the only segment-free choice: on lanes 0 to 8 it lands on the straight band after the
last tooth, on the others in the meander comb, on a tooth, a band-level link or a tooth-top link.
At the exact midpoint lane 9's TopVia2 would stand 0.26 µm short of its link, so the tap is the
nearest path distance (in 10 nm steps) at which every lane's TopVia2 is enclosed by its own band
and no two lanes' capacitors conflict, lane by lane and plate by plate (`l1_cap_tap`,
`cap_plan_ok` in `gen_io_column.py`). The search is stdlib-only and `gen_io_column.py --check`
re-derives it.

**What is drawn.** The plates follow the PDK's own `cap_cmim` PyCell: MIM 46.58 × 3.0 µm, Metal5
around it by `Mim.c` (0.60 µm), a TopMetal1 island of two Vmim cut rows by two columns
(`TV1.a` 0.42 µm cuts at the PyCell's 0.84 µm spacing, inset `Mim.d`, enclosed `TV1.d`), 2.52 µm
square, so that it fits within a tooth or a link. `MIM.e` keeps TopMetal1 outside a plate 0.60 µm
from it, so the island is reached only from above: one `TV2.a` TopVia2 from the lane's own band,
which runs straight over it, enclosed 0.50 µm (`TV2.c`, `TV2.d`) by band and island. The plate is
3.0 µm tall, so on every lane it lies in that lane's own band region, under no other lane's
TopMetal2: the extractor charges no overlap between two lanes. The bottom plate drops through four
Via4 / Via3 cuts (0.19 µm, `Vn.a`) in a 1.4 µm Metal4 landing (`Mn.e`) to a 2 µm Metal3 track under
the lane's own band, which joins a Metal3 trunk outside the column at x = 2656 µm, which meets the
VSS rail's right end at y = 2.4 µm. The lane net gains the island alone: the route, its 5239.234 µm
and its 1500.35 squares are unchanged, and the stream is byte-reproducible.

**Structural check.** `check_io_column.py` reads the capacitors against the generator's plan
(`l1_cap_plan`; the plan's single path distance is `gen_io_column.py --check`'s to hold, as no
walk of the stream could re-derive a path distance through the meanders): 24 MIM plates of one
drawn size; each centred on its lane's planned tap; exactly one TopVia2 per lane off the bond
plates, at its planned tap; each island inside its plate (`MIM.e`) and enclosing its Vmim cuts
(`TV1.d`); each top plate the lane's own conductor through Vmim, the island and the tap, one per
lane; every bottom plate on VSS and on no lane. The `Pad.gR` check is now scoped to the pad
stack's own cuts, because the 24 taps are TopVia2 off the bond plates by design. 107 of 107
checks pass. On scratch copies with one seeded defect each (run locally with the pinned klt) a
capacitor removed fails five checks (count, tap, cut, top plate, lane 5's bottom), one resized by
1 µm fails two (one drawn size, tap) and one moved 20 µm along its lane fails two (tap, cut).

**LVS.** The PDK runset extracts the 24 `cap_cmim` devices from MIM over Metal5 with Vmim to the
island; none share both terminals, so none combine. The reference builds one `C` card per lane
(`Cl<k> PAD$k VSS cap_cmim w=46.58U l=3U m=1`, `lvs/gen_reference.py`), the column compares 855
devices (831 and the 24 capacitors) on 431 nets and 77 pins, and `check_runset_reports.py` counts
24 on both sides. A new control leaves lane 0's capacitor out of the reference and mismatches on
the layout-only device and on lane 0's pad net and VSS (`lvs/README.md`).

**Extraction** ([record](records/20261224T081721Z/l1_route_extraction.json), pinned klt 0.10.0).
Per lane, against `CH-3MM-RC`:

| Quantity | Extracted | Band | Result |
|---|---:|---:|---|
| R, RSTM2 typ 11 mΩ/sq | 16.522 Ω | 13.2 to 19.8 Ω | in band, 24 of 24 lanes |
| R at RSTM2 min 7.5 mΩ/sq | 11.265 Ω | 13.2 to 19.8 Ω | below band (reported apart) |
| R at RSTM2 max 14.5 mΩ/sq | 21.779 Ω | 13.2 to 19.8 Ω | above band (reported apart) |
| route C | 0.386 pF | 0.48 to 0.72 pF | below band on its own |
| compensation capacitor, `cap_cmim` `c_f` | 0.214 pF | | one per lane |
| line C, route plus capacitor | 0.600 pF | 0.48 to 0.72 pF | **in band, 24 of 24 lanes** |
| line C at `cap_carea` 0.9× / 1.1× | 0.579 / 0.621 pF | 0.48 to 0.72 pF | in band (reported apart) |
| cells' own C (two bond pads, ESD, driver or receiver) | 0.169 pF | not part of the line | reported apart |
| inductance | none modelled | not graded | the extractor is quasi-static RC |

The record's status is `pass`. The capacitor's value is the extraction's own `c_f`: the curated
deck recognises `cap_cmim` and computes 1.5 fF/µm² of area plus 0.04 fF/µm of perimeter (`cmim_core`,
`cap_carea` at the nominal corner of `cornerCAP.lib`), which equals the generator's figure for the
drawn plate. The plates are counted exactly once, and that is verified rather than assumed: the
deck lists MIM (36/0) and Vmim (129/0) as device-recognition-only layers, and a second extraction of
a scratch copy of the stream with those two layers deleted reads the same route R and C on every
lane (`l1_lanes.no_mim.extract.report.json` in the record). The route reads 0.4 fF more C and
0.018 Ω more R than on the route alone, which is the tap island joining each lane net; the drawn
route is unchanged. `l1_route_pex.py --check-record` recomputes the record from the two raw reports
and refuses one whose capacitor is zeroed, mis-valued, counted twice or severed from its verdict
(`test_l1_route_pex.py`).

**Lane coupling on this stream** ([record](records/20261224T091619Z/l1_coupling.json), klt
0.10.9; #635). The supplementary coupling extraction was re-run beside the new R/C record, and
`l1_coupling_pex.py --check-record` holds the two to one stream and to the same route R and
ground C on every lane (16.5219 Ω, 0.386 pF). The 23 adjacent pairs read 283.6 to 531.6 fF, within
0.5 fF of the table above on every pair but D13–D14, 497.9 fF: those two lanes' capacitors face
each other, so that pair couples on TopMetal1 (the tap islands) as well as on TopMetal2, as the
pair's `lateral_levels` `[5, 6]` records. No lane couples to any net but its neighbours, the
islands add no overlap between two lanes, and the sum is 10.65 pF.

**Downstream, all re-run on stream `1695064d…`:** structural checks clean (107 of 107),
byte-reproducible; whole-cell DRC clean and the pad-stack record unchanged (336 `Pad.d1R`, zero
elsewhere) in `records/20261224T081721Z`; the four mandatory maximum-deck rules at zero and no
other marker; the NWell census unchanged (334 regions, 72 pairs at 1.0 µm); the four cells and the
column `match` on the PDK runset with the clamp, missing-join, swapped-join and missing-capacitor
controls `mismatch` (`lvs/README.md`); the analog ERC report re-bound (`erc_status: clean`);
`stats/` and `signoff/attest/item2-analog.json` regenerated; the four `klt pex` extractions re-run
as `pex/records/20261224T083828Z/` with unchanged device and net counts; the lane coupling record
re-run beside the new R/C record as `records/20261224T091619Z/`; the manifest re-graded with all
22 row verdicts unchanged. T-29's supporting TC entries cite the new record
(`measurements/row-evidence.json`); the L1 bench itself was not re-simulated at the extracted point.

### Balanced PMOS pair in the data receiver (DR-0042, #591, 2026-12-24)

The extracted data receiver failed T-01 at `mos_ss/1.080V/-40C` (32 bit errors, no open
sampling phase) where the schematic cell kept 6 of 20 open, and DR-0041 localized it to two
wire capacitors of the extraction, 2.35 fF on `d2` and 2.74 fF on `d1`: at that corner the
pull-up at `d1` is the mirror's few microamperes, and the DOUT fall waited on it
([`pex/README.md`](pex/README.md)). The decided repair
([DR-0042](../spec/decisions/0042-t01-receiver-change.md)) is a balanced PMOS pair from VDDIO
beside the NMOS input pair: `Mpp` (drain `d1`, gate `PADI`) and `Mpn` (drain `d2`, gate `vrn`),
`sg13_lv_pmos w=0.75u l=0.25u ng=1` each. With the pad low `Mpp` is a full-overdrive pull-up on
`d1`; at the trip point both gates sit at `vrn` and the pair is balanced, so the threshold
stays at the divider's VDDIO/2.

**What is drawn.** Two rows in `RX_DATA_DEVICES` and the pair appended to the mirror row's
placement in `build_rx_data` (`for nm in ("Mlp", "Mln", "Mi2p", "Mpp", "Mpn")`), which puts
them east of the restore PMOS from about x = 27 µm. The maze router left no terminal unrouted.
Nothing else moved: no other device, net, well or cell, and the cell is still 55 × 100 µm
(`stats/t22-t23.json`: 55.0 µm pitch, 5500 µm² per wire, both met). The L1 route, its 24
compensation capacitors, the straps and every pad are the #182 stream's.

**Downstream, all re-run on stream `f9d84ab6…`:** structural checks clean (107 of 107),
byte-reproducible; whole-cell DRC clean (`records/20261224T110207Z`), the pad-stack record
unchanged (336 `Pad.d1R`, zero elsewhere), the four mandatory maximum-deck rules at zero, the
NWell census at 378 regions with the same 72 pairs at 1.0 µm and none under 0.62 µm (the pair's
44 wells add no pair), the four cells and the column `match` on the PDK runset with the seeded
column defect and the three join and capacitor controls `mismatch` (`lvs/README.md`;
`aib_io_rx` 17 devices where it had 15, the column 899 where it had 855), the analog ERC
report re-bound (`erc_status: clean`, 0 findings, the spec regenerated for the two new
gates), `stats/` and `signoff/attest/item2-analog.json` regenerated, the item 1 envelope
regenerated (`klt netlist --check` on every design netlist), and the four `klt pex`
extractions re-run as `pex/records/20261224T110047Z/` (data RX 52 devices where it had 50;
9 / 10 / 17 / 29 nets unchanged; the other three cells unchanged at 80 / 136 / 272 devices).
The L1 route extraction (`records/20261224T110207Z`) and the lane coupling record beside it
(`records/20261224T111109Z`, klt 0.10.9) read as they do on `1695064d…` to the last digit;
the route did not move. The simulation records that cite `design/aib_rx_data.spice` and the
item 7 delta legs are re-run in the same landing (DR-0042, "Landing order"); see
[`pex/README.md`](pex/README.md) for their standing.

## DRC records

`records/<utc-stamp>/` holds the verbatim `klt drc --deck sg13g2 --format json` reports (pinned
grader, `signoff/KLT_VERSION`), one per partition, append-only: add a new stamped directory on
a re-run, never edit an old one. Each is cited under `3.analog` / `3.digital` in
`signoff/block-manifest.json`, with the coverage disclosure in `claims."3"`.

| Stamp | Report | Input | Status |
|---|---|---|---|
| `20261027T063033Z` | `drc_analog.json` | `aib_io_column.gds` as of #39 (superseded stream) | clean, 0 violations |
| `20261027T072103Z` | `drc_analog.json` | `aib_io_column.gds` (analog, all top cells; regenerated by #70) | clean, 0 violations |
| `20261102T164758Z` | `drc_analog.json` | `aib_io_column.gds` (analog; `Mn1` replaces the `Dn1` diode, #94) | clean, 0 violations |
| `20261110T082915Z` | `drc_analog.json` | `aib_io_column.gds` (analog; regenerated for the DR-0017 driver and ESD sizing, #140) | clean, 0 violations |
| `20261113T112710Z` | `drc_analog.json` | `aib_io_column.gds` (analog; regenerated for the `ng = 4` predriver pull-ups, #187) | clean, 0 violations |
| `20261113T231304Z` | `drc_analog.json` | `aib_io_column.gds` (analog; regenerated for the DR-0016 spare placement, #248) | clean, 0 violations |
| `20261120T202314Z` | `drc_analog.json` | `aib_io_column.gds` (analog; regenerated for the `Resd` `l = 1 um` resize, #387) | clean, 0 violations |
| `20261123T092956Z` | `drc_analog.json` | `aib_io_column.gds` (analog; regenerated for the #398 receive split: `aib_io_rx` draws the adopted supply-referenced receiver, new `aib_io_rx_inv` unit for the clock pair) | clean, 0 violations |
| `20261213T155248Z` | `drc_analog.json` | `aib_io_column.gds` (analog; regenerated for DR-0040 / #552 TX output-path metalization: widened M1 drain bars, multi-via `Rsp`/`Rsn` head straps, wide M2/M3 `DP`/`DN`/`PAD` buses in `aib_io_tx`) | clean, 0 violations |
| `20261221T034641Z` | `drc_analog.json` | promoted primary and secondary PDK diodes, stream `bb8237d6…` | clean, 0 violations |
| `20261221T152947Z` | `drc_analog.json` | connected TopMetal2 pad stack, stream `f7d8fda0…` | clean, 0 violations |
| `20261221T155624Z` | `drc_analog.json` | recognized bond pads with perimeter TopVia2, stream `bcaa6882…` | clean, 0 curated violations |
| `20261221T202610Z` | `drc_analog.json` | initial #614 corrections, stream `9014c385…` (superseded; original Mp tie not routed) | clean, 0 curated violations |
| `20261221T211900Z` | `drc_analog.json` | #614 review fix connecting both Mp ties, stream `b5fe8a73…` | clean, 0 curated violations |
| `20261224T033710Z` | `drc_analog.json` | #609 TopMetal1 power straps over the rails, stream `c98eb155…` | clean, 0 violations |
| `20261224T044801Z` | `drc_analog.json` | the fixed L1 TopMetal2 loopback route on all 24 lanes (#182), stream `b47a2b92…` | clean, 0 curated violations |
| `20261224T081721Z` | `drc_analog.json` | the 24 L1 compensation capacitors on that route (#182), stream `1695064d…` | clean, 0 curated violations |
| `20261224T110207Z` | `drc_analog.json` | DR-0042 / #591 balanced PMOS pair in `aib_io_rx`, stream `f9d84ab6…` | clean, 0 curated violations |
| `20261231T183612Z` | `drc_analog.json` | adopted TX predriver, stream `0d9b0cd1…` (#713) | clean, 0 curated violations |
| `20261027T063033Z` | `drc_digital.json` | `pnr/.klt/place-and-route/aib_datapath.gds` (digital; the pre-remap `aib_datapath` top, superseded by #247) | clean, 0 violations |
| `20261201T014547Z` | `drc_digital.json` | `pnr/.klt/place-and-route/aib_channel_dir.gds` (digital; the DR-0024 wrapper with the T-05 remap, re-placed-and-routed for #247) | clean, 0 violations |
| `20261212T011500Z` | `drc_digital.json` | `pnr/.klt/place-and-route/aib_channel_dir.gds` after the `dig_loop` port rename (#181) | clean, 0 violations |

The curated deck covers the generic base-layer rules. Pad (`Pad.*`), latch-up
(`LU.*`), and ESD rules are outside its coverage, and so are the mandatory rules
M1.c1, pSD.i, M2.d and LU.a; the four are gated by
[`check_max_drc.py`](#mandatory-rules-the-curated-deck-omits-614). Check a curated
report with `klt drc --check <report>`.

### Foundry pad stack check

The SG13G2 v0.3.0 maximum deck ran in flat mode on the shipped column.
The previous stream (`f7d8fda0…`) produced 48 Slt.c.TM2 markers. Marking
only the old plates as dfpad cleared the width markers but exposed 6,912
Pad.kR and 2,688 Pad.gR markers. On `bcaa6882…`, on `b5fe8a73…` and on `c98eb155…`
all three counts are zero.
The 35.2 µm square upper plates enclose Passiv by 2.60 µm. Each opening has
12 TopVia2 cuts along each side, outside the bond footprint.

The maximum run on `b5fe8a73…` and on `c98eb155…` reports 336 Pad.d1R markers and 336
markers in total; `bcaa6882…` carried 11,760 before #614. The modular Passiv, TopVia2, TopMetal2 and Pad tables reported zero
markers on a scratch copy with a test EdgeSeal (39/0) 30–40 µm outside the
column. This ring activates Pas.c. The structural check also measures PAD-net
exit widths, verifies dfpad coverage and tests individual pad connectivity.
DR-0009 records the remaining spacing, exit-width and packaging limits.
[Foundry marker counts](records/20261231T183612Z/pad_stack_pdk_drc.json) ·
[Shuttle bonding geometry](../spec/decisions/0009-test-configuration-and-loopbacks.md#shuttle-bonding-geometry)

### Mandatory rules the curated deck omits (#614)

M1.c1, pSD.i, M2.d and LU.a are mandatory rules of the SG13G2 v0.3.0 maximum deck
(`sg13g2_maximal.drc`, sha256 `95166123…`) that the curated deck never evaluates, so its
`clean` said nothing about them. All four are cleared on `b5fe8a73…` and stay cleared on
`c98eb155…` by generator
corrections that leave the cell 55 × 100 µm
([above](#mandatory-rule-corrections-614-2026-12-21)). The deck ran in flat mode on top
`aib_io_column` with KLayout 0.30.12: one marker per `<item>` of the `.lyrdb`, counted by
category, and the deck's own stdout total and per-rule lines must equal the report. The deck
reports 272 rule categories. Each category, including rules with zero markers, must have
a matching stdout count. Duplicate stdout lines are summed per rule. The record preserves
both full count maps and the pinned category count.

| Rule | On main (`40c21f25…`) | On `bcaa6882…` | On `b5fe8a73…` | Rule text |
|---|---:|---:|---:|---|
| M1.c1 | 7,466 | 7,466 | 0 | Min. Metal1 endcap enclosure of Cont, 0.05 µm |
| pSD.i | 3,676 | 3,676 | 0 | Min. pSD enclosure of PFET gate not inside ThickGateOx, 0.30 µm |
| M2.d | 284 | 258 | 0 | Min. Metal2 area, 0.144 µm² |
| LU.a | 24 | 24 | 0 | Max. space from P+Activ inside NWell to an nSD-NWell tie, 20 µm |
| Pad.d1R | 0 (no dfpad) | 336 | 336 | Min. recommended Pad to Activ space, 11.20 µm (DR-0009, #611) |
| Other | 288 (96 Cnt.b1, 192 Slt.c) | 0 | 0 | cleared by the #523 redraw |
| Total | 11,738 | 11,760 | 336 | |

[Current record](records/20261231T183612Z/maximal_drc.json) ·
[Record on `b5fe8a73…`](records/20261221T211900Z/maximal_drc.json) ·
[Baseline on the #523 head](records/20261221T211900Z/maximal_drc.before_pr608_head.json) ·
[Baseline on main](records/20261221T211900Z/maximal_drc.before_main_270dd12.json)

Every marker was mapped to its unit cell and the generator geometry at that site. All four
are real violations of the rule as the deck implements it; none is a misreading, so none is
disposed as a false positive, and none remains.

- **M1.c1 (7,466).** Every marker is one 0.16 µm contact in `mos()`. The source and drain
  Metal1 stripes were as wide as their contacts, 0 on the left and right, which the deck
  allows as two opposite sides, and ended flush with the end contact, a third short side:
  148 per TX unit, 57 per RX unit and 46 per clock RX unit. Each bulk tap drew a 0.50 µm
  Metal1 plate around four contacts at ±0.17 µm, so every tap contact had 0 on two adjacent
  sides: 68, 40 and 28. That is 216, 97 and 74 per unit, and 24 × 216 + 22 × 97 + 2 × 74 is
  7,466. No contact in the stream has exactly one short side. The stripes now run 0.06 µm
  past their end contact and the tap plate is 0.62 µm, 0.06 µm of enclosure against the
  0.05 µm rule.
- **pSD.i (3,676).** Two edge pairs per PFET finger, 1,838 fingers, all in `mos()`. `PGate`
  is the gate over p-active; its top and bottom edges coincide with the active edges, where
  the drawn pSD ended 0.18 µm out (the `pSD.c` value) against the 0.30 µm this rule asks.
  The pSD halo is now 0.31 µm.
- **M2.d (258).** Each marker is the 0.30 × 0.30 µm (0.09 µm²) Metal2 landing under an
  isolated via in `Router.emit()`: 6 per TX unit, 5 per RX unit, 2 per clock RX unit. An
  isolated landing is now 0.40 µm square (0.16 µm²). The Metal3 landing at a Via2 keeps the
  wire width: none is isolated (the deck reports no M3.d), and widening the one at grid
  node (48, 66) put it 0.20 µm from the pad plate, a `metal3.space.1` violation the curated
  deck caught on an intermediate stream, after which that landing was reverted.
- **LU.a (24).** One strip per TX unit, 12.61 µm long. `Mp` is 54 fingers wide (31.08 µm of
  active) with a single n-well tie at x = 38.0 µm; the strip is its P+ active from x = 5.0
  to 17.61 µm, exactly 20 µm from the tie's edge. A PFET whose far end lies more than 18 µm
  from its tie now gets a second tie on its gate-landing column, with the well extended to
  enclose it; only `Mp` qualifies. The two tap centres are (3.6, 22.4) and (38.0, 22.4) µm.
  They are separate required VDDIO routing terminals. `check_io_column.py` probes both
  Metal1 plates in the extracted metal/via network against the VDDIO label. The check
  rejects the superseded `9014c385…` stream because its right-hand tie is floating.

**Regression.** `check_max_drc.py` runs the same deck on the stream and fails when any of
the four counts exceeds its ceiling in `max_drc_ceilings.json`, when the deck reports no
category for one of them, or when the run is incomplete (a nonzero deck exit, missing or
contradictory stdout rule counts, fewer than the pinned 272 categories, or a per-rule sum
that is not the total). The record must also match the pinned deck hash, KLayout version,
top, run mode, shipped stream hash and the PDK release in `sim/pdk.json`. The ceilings are
the verified counts, all 0: lower them when a defect is
fixed, never raise one to pass. In CI, `scripts/ci/check_local.sh` runs
`test_check_max_drc.py`, which invokes the PDK-free `--check-record` on the committed
record and shipped stream. The suite also exercises refusal cases on fixtures. One marker
added to M2.d fails with the rule and its ceiling. A missing `LU.a` category, a change to
any pinned field or an incomplete run also fails. Both pre-fix baselines fail the same check on
their own streams with `M1.c1 has 7466 markers, ceiling 0`. The two pre-fix baseline records in
the earlier directory are preserved. The new replays include complete rule coverage. Pad.d1R is outside this
regression: `check_pad_drc.py` gates it at 336.

```bash
source sim/harness/env.sh                      # PDK_ROOT, pinned by sim/pdk.json
python3 -I layout/check_max_drc.py -o layout/records/<utc-stamp>/maximal_drc.json
python3 -I layout/check_max_drc.py --check-record layout/records/20261231T183612Z/maximal_drc.json
python3 -I layout/test_check_max_drc.py
```

**NW.b1 has no net-aware run (EE-key F3).** Neither deck implements the
1.80 µm different-net well rule. `check_nwell_spacing.py` counts 334 merged
NWell regions with 72 pairs 1.00 µm apart and none under the 0.62 µm same-net
limit, unchanged on `b5fe8a73…` (the second `Mp` tie extends that well toward its gate
landing and moves no pair) and on `c98eb155…` (the straps draw no well). On `f9d84ab6…`
the DR-0042 pair's 44 wells bring the census to 378 regions; the 72 pairs at 1.00 µm and
the count under 0.62 µm (none) are unchanged. On the resized stream (`0d9b0cd1…`), the 378 merged
regions have 72 pairs at 0.80 µm and none below 0.62 µm. This net-blind census leaves
the 1.80 µm different-net rule open.
[NWell census](records/20261231T183612Z/nwell_spacing.json)

Replay from the repository root with the PDK pinned in `sim/pdk.json`
and the KLayout 0.30.12 application:

```bash
source sim/harness/env.sh
tool=(uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" --with klayout==0.30.14)
"${tool[@]}" python -I layout/check_io_column.py
"${tool[@]}" python -I layout/check_pad_drc.py
klayout -b -r layout/check_nwell_spacing.py
```

### Earlier layout checks

Before DR-0031, all four analog cells and the column matched the
antenna-diode references. The first analog run mismatched (the extracted `PADI` net was the `VSS` net, and
twelve `ng = 2` devices were drawn at the netlist total `w` per finger); #70 fixed the generator and
re-ran. DRC was re-run on the regenerated stream: [`records/20261027T072103Z`](#drc-records).

Tool gaps met: `klt signoff --attest 2` (2AMLogic/klayout-tools#4188, #4221) shipped in
klt 0.9.0 and `attest_item2.py` now uses it; the PDK PCell library cannot be loaded from the release tarball, so devices are drawn
from base layers (#4236); no symmetry or abutment check exists (#4237). `klt gen-compose`
was not tried for the column.
