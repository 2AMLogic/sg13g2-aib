# DR-0041: T-01 post-layout — the receiver's mirror-load wiring closes the DOUT eye at mos_ss/1.080V/-40C; the row stays failing until the receiver is changed and the link campaign is re-run

**Status**: proposed, for ratification by the merge of the pull request that carries it
(DR-0001; the disposition of issue #577). The builder does not ratify it.
**Numbering**: DR-0041. Checked against `origin/main` @ `8719d61` (latest record `0039`, merged)
and the open pull requests: #590 holds `0040` and #527 edits `0031`, so `0040` is taken and
`0041` is free. Evidence written under this number keeps it if the record is renumbered
(DR-0031's rule).
**Rows**: T-01 (`SIM`, item 5; its post-layout leg under item 7). **Amends**: nothing. No Target,
Fallback or Stretch cell moves, no limit is relaxed and no recorded result changes:
`7.analog` stays `unmet` / `check_failed` on `layout/pex/records/20261213T064802Z/`, and the
32 bit errors that record shows stand. **Relates to**: DR-0031 (the committed GDS is not the
DR-0031 cell), DR-0033 (T-01's grade), #398 (the supply-referenced receiver), #577 (the failure),
#591 (the receiver change this record routes).

## Context

The link-leg campaign extracted every drawn cell in one run and graded T-01 at 45 corners
(`layout/pex/README.md`, "The link legs"). One row fails: at `mos_ss/1.080V/-40C` no sampling
phase of the twenty reads all 127 period bits of both lanes. The best phase misreads 32, where
the schematic side has 6 phases open, and the DOUT edge count falls from 57 to 31. Every other
corner passes, and the pre-layout row passes at all 45. The record did not say which cell or
which parasitics do it.

The diagnostic is `layout/pex/t01_localization_probe.py`: the committed link request
(`benches/request_link_channel_eye.json`) narrowed to that one corner and the local backend, run
case by case on a staged bench whose one `.include` points at a DUT the probe composes. Before
anything runs it extracts the four drawn cells single-top with `benches/extraction.json`'s own
arguments and refuses unless each hashes to the netlist the campaign simulated
(`record.json`, `tops[].netlist_sha256`: `7179e1d4…`, `0637114f…`, `0ad0023c…`, `005f4fa2…`) and
`layout/aib_io_column.gds` hashes to the campaign's `layout_sha256` (`d44ff0ab…`). It is a
diagnostic, not a record: one corner, local ngspice, klt 0.10.0.

## Diagnosis

`t01_bit_errors` / `t01_open_phases` / DOUT edges (lanes A and B) at `mos_ss/1.080V/-40C`, the
committed request's own measurements. Every case below ran on 2026-12-14 on that stream.

| Case | Bit errors | Open phases | DOUT edges |
|---|---:|---:|---|
| **Swaps** — the link bench with these drawn cells extracted | | | |
| none (the schematic side) | 0 | 6 | 57 / 57 |
| all four (the record's configuration) | **32** | **0** | 31 / 31 |
| `aib_io_rx` | **32** | **0** | 31 / 31 |
| `aib_io_tx` | 0 | 6 | 57 / 57 |
| `aib_io_rx_clk` | 0 | 6 | 57 / 57 |
| `aib_io_tx_clk` | 0 | 6 | 57 / 57 |
| **Receiver** — `aib_io_rx` extracted alone, with one class of its parasitic cards removed | | | |
| as extracted | **32** | **0** | 31 / 31 |
| every capacitor | 0 | 5 | 57 / 57 |
| every star resistor (set to 1 mΩ) | **32** | **0** | 31 / 31 |
| `C_7` and `C_8` only | 0 | 4 | 57 / 57 |
| `CPAD` only | **32** | **0** | 31 / 31 |
| `C_4` (PADI) only | **40** | **0** | 31 / 31 |
| `C_6` (`vrn`) only | **32** | **0** | 31 / 31 |
| `CDOUT` only | **32** | **0** | 31 / 31 |
| `CVDDIO` and `CVSS` | **32** | **0** | 31 / 31 |
| antenna diodes replaced by the DR-0031 `diodevdd_2kv` | **32** | **0** | 31 / 31 |
| **Schematic** — the schematic receiver with what the extraction adds | | | |
| `C_7` and `C_8` as lumped capacitors to ground | 0 | 1 | 57 / 57 |
| PMOS mirror load widened 2x | 0 | 1 | 57 / 57 |
| both | **64** | **0** | 31 / 31 |

1. **The cell is the receiver.** Its extraction alone reproduces the record's failure to the
   phase; each of the other three drawn cells, extracted alone, leaves the eye exactly where the
   schematic has it (6 phases, phases 03 to 08). The forwarded-clock cells are not involved.
2. **The parasitics are two wire capacitors on the mirror load's nodes.** `C_7` (2.348 fF on `d2`,
   the diode-connected gate of `XMlp`/`XMln`) and `C_8` (2.738 fF on `d1`, the diff pair's output
   and the output inverter's input) are the only cards whose removal reopens the eye. The
   pad's 92.68 fF, the supply and output capacitors, the PADI and `vrn` capacitors, every star
   resistor and the diode model the GDS still draws change nothing at this corner.
3. **The margin was already the mirror's.** At `mos_ss/1.080V/-40C` the receiver's stack is
   starved on both sides of the extraction: the divider reference `vrn` sits at 0.540 V and the
   tail node `s1` at 13 mV, so the pull-up at `d1` when the input falls is the mirror's few
   microamperes and the DOUT falling edge is the slow direction. The same 5.1 fF added to the
   schematic as lumped capacitors takes 6 open phases to 1: the pre-layout margin at this corner
   (0.30 UI) is smaller than what the mirror nodes' own wiring costs.
4. **The rest is representation.** With every capacitor gone the extraction still reads 4 open
   phases against the schematic's 6: the per-finger device cards with their layout-derived
   junction areas (`layout/pex/README.md`, `instance_params_not_carried`), not a parasitic.

## Decision

1. **T-01's post-layout failure is located and named:** the receiver cell, its PMOS mirror
   load's two nodes, 5.1 fF of wiring. The row is not closed as passing. `7.analog` keeps
   `unmet` / `check_failed` on the link record and its citation; no manifest entry moves.
2. **The design change is routed, not made here, and #591 carries it.** Three reasons:
   - The committed GDS is not the DR-0031 cell (`model_mismatch` on every report,
     DR-0031): a receiver changed in the schematic today has no layout to extract, and the
     45-corner campaign would run on a stream that is to be redrawn.
   - The obvious sizing goes the wrong way. Widening the mirror load 2x leaves 1 open phase
     without the capacitors and closes the eye with them (the table's last two rows); the
     change is a study of the output stage (less capacitance or more current at `d1` and
     `d2`), not a one-line edit.
   - A design change brings the item 5 re-runs and a new link campaign; both belong with the
     redraw's own re-run, once.
3. **What closes the row:** a receiver change shown to hold `t01_bit_errors = 0` at all 45
   PVT-FULL corners with the diagnosed 5.1 fF on `d1`/`d2` pre-layout, then a live
   `layout/pex/run_pex.sh delta links` record on the redrawn GDS that reads 0 at all 45 corners
   with both ends extracted, committed, cited in `signoff/block-manifest.json` and re-graded
   with the pinned grader. The acceptance list is #591's.
4. **Nothing here is a relaxation.** The bound (≤ 0) and the grade (DR-0033) are unchanged, the
   failure stays visible in signoff, and the corner's extracted value of record stays 32.

## Alternatives rejected

- **Relax the bound or accept the corner.** A limit moves only by a record that names the
  evidence; the evidence here names a fixable node, not a limit.
- **Widen the mirror load now.** Measured worse (above).
- **Read the failure as an extraction artifact.** The two capacitors are wiring the deck
  extracts from drawn metal, and the schematic with them added nearly closes too; the only
  artifact is the 2-phase representation margin of finding 4, which is disclosed, not a pass.
- **Tie the substrate in the bench.** Not tried to a result: the probe's tie case did not
  converge (`timestep too small` at the transient operating point) and is not in its case list.
  The two capacitors act on the mirror nodes whether `vsubs` is tied or not, which the lumped
  schematic cases show.

## Evidence

`layout/pex/t01_localization_probe.py` and its table in `layout/pex/README.md` ("The T-01
failure: which cell's parasitics close the eye"); the link record
`layout/pex/records/20261213T064802Z/`; the item 5 CH record
`sim/channel-eye/records/20261212T210051Z-ch/`.
