# layout/lvs: LVS for T1 item 4 (both partitions)

The analog comparisons use the SG13G2 v0.3.0 PDK runset with klt 0.10.9 and
KLayout 0.30.12. The digital comparison continues to use the curated SG13G2 deck.

## Resized TX on the promoted pad (#713)

The five strict comparisons below bind stream `0d9b0cd1…` and the regenerated
schematic references. The clock TX contains two copies of the resized data driver.
The runset pairs all 899 devices, 431 nets and 77 named ports on the column. Its four
negative controls each report `mismatch` for the seeded defect (clamp finger,
missing join, swapped join, or missing capacitor). Run
`python3 -I layout/lvs/check_runset_reports.py` to verify the reference and stream
hashes, positive matches and the individual mismatch markers.
[Column comparison](aib_io_column.runset.report.json) · [Control reports](neg/)

Device counts are after the runset's parallel-device
combination. Every external port pairs with its own name.
The straps carry `VDDIO` and `VSS` texts on `126/25` beside the rails' own on `30/25`; the
runset reads both as the same net, and no pin count moved.

| Top | Matched devices | Physical diodevdd_2kv | Matched pins |
|---|---:|---:|---:|
| aib_io_rx | 17 (15 before #591) | 2 | 4 |
| aib_io_tx | 24 | 2 | 7 |
| aib_io_rx_clk | 19 | 4 | 6 |
| aib_io_tx_clk | 47 | 4 | 9 |
| aib_io_column | 899 (855 before #591) | 72 | 77 |

The pair and column use the runset's deep mode. It extracts the poly resistors in
their unit's orientation before composing mirrored instances. Each pair and the
column expose their own datatype-25 port names. Column pads follow physical slots
0–47, and DIN and DOUT each follow slots 0–23 of their respective half. The runset pairs
`sg13_lv_nmos`, `sg13_lv_pmos`, `rppd`, `diodevdd_2kv` and, in the column only,
`cap_cmim`. Moving one clamp finger's gate to VDDIO produces a mismatch and
identifies that reference finger.

**The L1 pad joins (#182).** The column now carries a fixed TopMetal2 route from TX pad k
to RX pad k for all 24 slots (`layout/README.md`). A lane is one net with two bond plates,
so the reference builds RX slot i on the TX pad's net and the column names 77 ports, not
101: `PAD k` for k = 0..23, and none for the RX pad of a joined lane, which is an internal
node of its lane. The layout side matches that: `gen_io_column.py` writes no port text on
those 24 RX pads. The runset's parallel-device combination then merges each lane's two
VDDIO–pad–VSS `diodevdd_2kv`, so the column has 72 devices of that class where it had 96,
and 831 devices and 431 nets where it had 879 and 455.

**The L1 compensation capacitors (#182).** Each lane also carries one `cap_cmim` from the lane
net to VSS (`layout/README.md`). The runset extracts all 24 from MIM over Metal5 with Vmim to a
TopMetal1 island; none share both terminals, so none combine, and the column compared 855 devices,
24 of them capacitors, on the same 431 nets and 77 ports (899 since #591 added the receiver pair
to the 22 data receive slots): the reference builds one `C` card per
lane, `Cl<k> PAD$k VSS cap_cmim w=46.58U l=3U m=1`, at the size the generator draws.
`check_runset_reports.py` checks the 77 pin pairs by name, the 72 diodes, the 24 capacitors on
both sides, and the port list itself: `PAD`, `PAD$1` … `PAD$23` and no `PAD$24` … `PAD$47`.

Three column negative controls are derived beside the clamp one, two differing from the
column reference in RX slot 0's pad net only and one in lane 0's capacitor:

| Control | Seeded change | Result on `0d9b0cd1…` |
|---|---|---|
| `neg/aib_io_column.missing_join.ref.spice` | RX slot 0 on a pad net of its own again, `PAD$24` a port | `mismatch`: `PAD$24` present only on the reference side, `R0ESD_DP1` and `R0ESD_MN1_F0` without a counterpart, `R0ESD_RESD` paired with different terminals |
| `neg/aib_io_column.swapped_join.ref.spice` | RX slot 0 on lane 1's pad | `mismatch`: `R0ESD_RESD` paired with different terminals; nets `PAD` and `PAD$1` paired with different connectivity |
| `neg/aib_io_column.missing_cap.ref.spice` | lane 0's `Cl0` capacitor left out, 23 cards | `mismatch`: one layout `cap_cmim` without a counterpart; nets `PAD` and `VSS` paired with different connectivity |

`check_runset_reports.py` requires each status and those markers.

**The DR-0042 receiver pair (#591).** `aib_io_rx` draws two more devices, `Mpp` and `Mpn`
(`sg13_lv_pmos` 0.75 / 0.25 µm, drains `d1` and `d2`, gates `PADI` and `vrn`, sources VDDIO),
and the reference built from `design/aib_rx_data.spice` names them `Mpp` / `Mpn`: the cell
compares 17 / 17 devices, 9 / 9 nets and 4 / 4 pins where it compared 15; no net is added,
`d1`, `d2`, `PADI`, `vrn` and `VDDIO` all existing. The column compares 899 / 899 devices, the
44 new PMOS being the pair in each of the 22 data receive slots (D0–D19 and the two spares);
the clock receive cells draw no pair, and the 431 nets and 77 pins are unchanged. The clamp
control and the three join and capacitor controls still read `mismatch` with the markers above,
their reference side carrying the pair too. The December 24 reports bound stream `f9d84ab6…` (klt 0.10.9,
KLayout 0.30.12).

On a fresh #713 replay, all 431 reference nets and 77 port pairs matched.
The column report differed in 48 anonymous internal layout-net names. All four
negative controls reproduced their defect signatures.

Full report replay can differ across runs. On the earlier stream
(`bb8237d6…`), three consecutive
`klt lvs --check aib_io_column.runset.report.json --rerun` runs returned 0, 3
and 0. All three fresh comparisons returned `match`. The exit-3 run differed
in 48 anonymous layout-net identifiers in non-port correspondence entries.
All 455 reference nets and all 101 named port pairs agreed. The reviewer also
observed exit 3 twice on this stream. [Review results](https://github.com/2AMLogic/sg13g2-aib/pull/608#issuecomment-7901570274)

`4.analog` and `11.analog` both grade **met** with the repository's pinned
klt 0.10.0 grader. Its own LVS producer returned a null source census for
the native three-terminal diode cards. The 0.10.9 LVS producer independently
reports 72 combined diode devices in the column source and on each runset side.
The 24 L1 pad joins account for the difference from the 96 physical instances.
The isolated positive control still matches one diode on three named pins.
The digital report still matches. [Positive control](pdk_diodevdd_2kv.runset.report.json) ·
[Column report](aib_io_column.runset.report.json) ·
[Negative control](neg/aib_io_column.neg.runset.report.json) ·
[Source-census issue](https://github.com/2AMLogic/klayout-tools/issues/9814)

## Archived comparisons before the redraw

The preceding GDS contained the 4.5 µm antenna diode (and DR-0034's 2 µm secondary one). Each pad in
the promoted schematic carries `diodevdd_2kv` twice (`XDp1`, `XDp2`), and the cell references
model each as two placeholder cards. The #523 per-cell runs used klt 0.9.0 and KLayout 0.30.14 with
the DR-0034 references on the earlier stream (`d44ff0ab…`). Replaying the four requests on the
reviewed `layout/aib_io_column.gds` (`40c21f25…`) gave the same device counts and mismatches.

| Cell | Drawn devices | Reference devices | Matched | Result |
|---|---:|---:|---:|---|
| `aib_io_rx` | 52 | 54 | 50 | mismatch |
| `aib_io_tx` | 138 | 140 | 136 | mismatch |
| `aib_io_rx_clk` | 84 | 88 | 80 | mismatch |
| `aib_io_tx_clk` | 276 | 280 | 268 | mismatch |

In every cell the drawn `dpantenna` pair with the `diodevdd_mod` cards only across classes
(`device.class`, two per pad) and the `dsub_2kv_mod` cards have no counterpart
(`device.unmatched`); `aib_io_tx_clk` also leaves its secondary stage unpaired (two drawn
`dpantenna`, two drawn `rppd`, the `DP2` / `RESD` / `MN2` reference devices, and
`net.merged` / `net.split`). Diagnostic only; the mechanism is the same in all four.

### The mechanism, measured for #523 (2026-12-08)

The suspected cause was a reference and an extractor disagreeing about the primitive's PAD, VDDIO
and VSS connections. It is not that. `device_count: 0` from the PDK's own cell is a coverage
limit of klt's curated `sg13g2` deck, by design: the deck recognises no ESD device
(klayout-tools#3858 declined native recognition because `esd_extraction.lvs` builds them as
`bjt3` devices with synthesized terminals; operator ruling klayout-tools#2864 routes ESD layouts
to the PDK's own runset through `klt lvs` engine `klayout-runset`). `klt extract` says so
itself on that cell: `layer 99/30 carries 1 shape(s) with no native device recognition: Recog.esd
(99/30) marks ESD structures (... diodevdd_*/diodevss_* protection diodes); this deck has no
native recognition for them, so they extract as no device. Use klt lvs with the
'klayout-runset' backend`. That engine cannot carry the aligned reference either: a
three-terminal `D … diodevdd_2kv m=1` card in a `klayout`-engine reference is refused
(`'D' element must have two nodes`, exit 1). So there is nothing to align on that engine; the
compares move to the runset, and the card becomes the PDK's.

### Positive control: the shipped PDK cell on the PDK runset

`pdk_diodevdd_2kv.ctl.gds` is one instance of the PDK's `diodevdd_2kv` cell (v0.3.0
`sg13g2_pr.gds`, 13.06 × 37.05 µm) and nothing else, written by `gen_pdk_control.py`. The PDK
names its pins with texts on 63/0 (`VDD` over the n+ ring's Metal2 pin, `PAD` over the p+ strip's
Metal2 pin, `VSS` over the p+ substrate ring's Metal1 pin); its runset names nets only from metal
texts at datatype 25, so the generator promotes each of the three texts to one datatype-25 label
on the pin it lies in, under the design's net for that pin (`XDp1 VDDIO PAD VSS diodevdd_2kv`).
`pdk_diodevdd_2kv.ref.spice` is that `XDp1` alone in the PDK's own LVS dialect,
`DDp1 VDDIO PAD VSS diodevdd_2kv m=1`: `custom_reader.lvs` reads a `diodev*` card as a
three-terminal device with terminals B E C, and
[esd_extraction.lvs](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/v0.3.0/ihp-sg13g2/libs.tech/klayout/tech/lvs/rule_decks/esd_extraction.lvs#L30-L37)
extracts B from the n+ ring, E from the p+ strip and C from the p+ substrate ring. One device
carries both ngspice branches (E–B is the PAD-to-VDDIO diode, C–B the VSS-to-VDDIO well diode).
The runset extracts one `diodevdd_2kv` where the curated deck extracts none. The reports
record the device count, the nets and the net correspondence, not the device's terminal order
or its `m`: both carry `environment.extracted_netlist: null`, and `device_parameter_coverage:
null` means the JSON omits the coverage detail, not that no parameter is checked. The runset
does check `m`: the EE key changed only the reference card's `m=1` to `m=2` and klt 0.9.0
went from `match` to `mismatch` on the committed GDS (a reviewer reproduction, not a committed
artifact), and the PDK enables `m` in `Esd3Term`. (A console read of the extracted netlist during the run was
`D$1 VSS VDDIO PAD diodevdd_2kv m=1`, terminals C B E; it is not a committed artifact and is not
evidence here.) The `m` in the reference card is the design instance's multiplier, emitted
unchanged by `gen_reference.py`; the runset compares it against the extracted area, and the two
coincide only at the shipped cell's `m=1`, so a redraw with `m` other than 1 must map it:

| Report | Result | Devices | Nets | Pins | Net pairs, layout / reference |
|---|---|---:|---:|---:|---|
| `pdk_diodevdd_2kv.report.json` (klt 0.9.0, klayout 0.30.12) | `match`, exit 0 | 1 / 1 | 3 / 3 | 3 / 3 | PAD / PAD, VDDIO / VDDIO, VSS / VSS |
| `neg/pdk_diodevdd_2kv.neg.report.json`: E and C exchanged in the card | `match`, exit 0 | 1 / 1 | 3 / 3 | 3 / 3 | VSS / PAD, VDDIO / VDDIO, PAD / VSS |

**klt 0.9.0 treats all three pin names as hints in this isolated `klayout-runset` compare.**
The control has one device on three nets with no other connectivity, so any assignment of the
three nets to B, E and C gives klt an isomorphic graph and it reports `match`. Reading the
positive run's KLayout LVS database with `device.net_for_terminal` gave C=VSS, B=VDDIO, E=PAD on
both layout and reference (a Judge reproduction at `7827c4e`; not a committed artifact). That
read says nothing about the electrical interchangeability of the junctions. Reference-card
node orders PAD VDDIO VSS (B/E swap) and VSS PAD VDDIO (B/C swap), and exchanges of the
datatype-25 text strings in the stream against the original card, all return `match`, exit 0,
each with the crossed pair in `net_correspondence` (Judge reproduction, **klt 0.9.0 engine
`klayout-runset`** only, v0.3.0 deck, KLayout 0.30.12; not committed). That is the klt result.
The native PDK deck run directly in its default strict-port mode is a different check: the EE
key's PAD/VSS label exchange reported both port mismatches there (reviewer reproduction, not
committed), so port strictness is not shown by klt's `match`. So `status` does not say which net is which; the report's
`net_correspondence` does, and that is the control's evidence. The committed negative exchanges
PAD (E) and VSS (C) only; a VDDIO (B) exchange is not a mismatch here and is **not** caught by
`status`. A control passes only when all three expected net pairs appear.
`check_pdk_control.py` (listed in `scripts/ci/check_local.sh`) reads both reports and fails
unless the positive one binds the committed stream and card by sha256 and pairs each of the
three pins (PAD, VDDIO, VSS) with its own name and the negative one shows the swap. An I/O cell
has other connectivity (PAD reaches many devices), which the isolated control lacks; the cell
compares will still read their pin names from the correspondence.

The layout-side control exchanges only the PAD and VSS datatype-25 labels in
the wrapper. With the original reference card, klt 0.10.9 reports `mismatch`
and names both incorrect ports. The 0.9.0 reference-side control above remains
available to reproduce its earlier behavior.
[Layout-side negative control](neg/pdk_diodevdd_2kv.swapped.report.json)

**One run, two KLayout versions.** The positive report records `provenance.klayout_version`
0.30.14 (the Python module) and, from the runset subprocess, `environment.klayout_binary`
`/usr/bin/klayout`, `engine_version` 0.30.12 and `provenance.runset.klayout_application_version`
0.30.12. klt's `lvs_runset.py` passes that binary to the runset and records it, so the extraction
ran on the 0.30.12 binary; this README's table cites 0.30.12. The module/binary split is filed on
the tool tracker.

## Files

| File | What |
|---|---|
| `gen_reference.py` | writes the assembled reference netlists from `design/*.spice`, the `diodevdd_2kv` positive-control reference and the `neg/` negative controls (one anchored substitution each); `--check` compares to the committed files |
| `<cell>.ref.spice` | reference for `aib_io_tx`, `aib_io_rx`, `aib_io_tx_clk`, `aib_io_rx_clk`; each header carries the sha256 of every `design/*.spice` it was built from |
| `<cell>.request.json`, `<cell>.report.json` | current per-cell request and archived pre-DR-0031 report. Each archive pins its earlier reference in `environment.reference_sha256` |
| `aib_io_column.ref.spice`, `aib_io_column.request.json`, `aib_io_column.report.json` | the whole analog stream against one generated reference. The unsuffixed report archives the previous mismatch; `4.analog` cites `aib_io_column.runset.report.json` |
| `gen_pdk_control.py`, `pdk_diodevdd_2kv.ctl.gds` | the DR-0031 positive control's layout: one instance of the PDK's own `diodevdd_2kv` cell with its three pin texts promoted to datatype-25 labels; `--check` rebuilds the stream and compares bytes (klt environment and PDK needed) |
| `pdk_diodevdd_2kv.ref.spice`, `pdk_diodevdd_2kv.request.json`, `pdk_diodevdd_2kv.report.json` | the control's card (`XDp1` in the PDK's LVS dialect), its `klayout-runset` request and the passing report; `check_pdk_control.py` reads it in CI |
| `<cell>.runset.report.json` | Strict PDK-runset evidence for the redrawn stream. `check_runset_reports.py` validates the input hashes, diode counts and named pin correspondence, including the seeded column defect. |
| `<cell>.diag.*` | the same against a diagnostic reference. **Superseded** by the layout fix (below): the generator path that wrote it is removed, the files are kept as recorded results and do not reproduce. **Not a result reference.** |
| `aib_channel_dir.gate.spice`, `aib_channel_dir.extract.report.json` | layout side of the digital compare: `klt extract --abstract-cells 'sg13g2_*' --def-net-names` of the routed GDS |
| `digital.request.json`, `digital.report.json` | digital request and report, verbatim |
| `neg/` | negative controls: digital (the as-built netlist with one gate input rewired), analog column (`aib_io_column.rewired.ref.spice`: one clamp finger gate moved from `VSS` to `VDDIO`) and the PDK primitive (`pdk_diodevdd_2kv.rewired.ref.spice`: E and C exchanged), each with its report. The analog and primitive ones are written by `gen_reference.py`, not by hand (below) |

### Negative controls are generated too (#202)

Each `neg/` file is a copy of a source with exactly one seeded defect, and it only isolates that defect
while it differs from its source in that line and nothing else. Both were hand-copied until #202, and
the column one was rebuilt by hand on every regeneration of its source (#94, #140, #187), so a source
that moved left the copy behind. `gen_reference.py` now derives them, each by one substitution whose
anchor must match its source exactly once:

| Output | Source | Seeded change | A source edit that moves the anchor |
|---|---|---|---|
| `neg/aib_io_column.rewired.ref.spice` | the `aib_io_column` reference as just built, not the committed file | gate of `Mt0esd_Mclamp_f0`: `VSS` -> `VDDIO` | the generator exits non-zero naming the anchor |
| `neg/aib_io_column.missing_join.ref.spice` | the `aib_io_column` reference as just built | RX slot 0's pad net: `PAD` -> `PAD$24`, a port again | same (the slot is built by `column()`, not substituted) |
| `neg/aib_io_column.swapped_join.ref.spice` | the `aib_io_column` reference as just built | RX slot 0's pad net: `PAD` -> `PAD$1` | same |
| `neg/aib_io_column.missing_cap.ref.spice` | the `aib_io_column` reference as just built | lane 0's compensation capacitor `Cl0` not written (the lane keeps its pad join) | same |
| `neg/pdk_diodevdd_2kv.rewired.ref.spice` | the `pdk_diodevdd_2kv` reference as just built | `DDp1 VDDIO PAD VSS` -> `DDp1 VDDIO VSS PAD`: the anode strip and the substrate ring exchanged | same |
| `neg/aib_channel_dir.rewired.v` | `../pnr/.klt/place-and-route/aib_channel_dir.v` | `.A1(tx_wire[0])` -> `.A1(rx_wire[0])` | same |

The anchors are scoped to the defect: the column one stops at the device class, so a clamp *resize*
flows through into the control untouched, while a *rewiring* of the clamp's other terminals halts the
generator. The archived analog negative-control report pins the earlier antenna-diode reference. Its one-gate failure was isolated against a matching column
at the time. On the redrawn column the positive reference matches and the gate change produces a mismatch.

`gen_reference.py --check` runs in CI: it is a line in `scripts/ci/check_local.sh` (the `evidence`
part), which both jobs in `.github/workflows/ci.yml` call, so a source change that is not carried into
the committed reference or into a `neg/` control fails the build rather than waiting for someone to run
the check by hand (#236). The T-10 control bench is the neighbouring case — `sim/mc/gen_mc.py` writes it
and the same list runs `gen_mc.py --check` (`sim/mc/README.md`).

Provenance: the reference netlists are generated, not hand-written; `design/*.spice` is read only, so the
item 1 hashes are unchanged. Assembly follows `layout/README.md` ("Assembly choice"): the pad is the
`PAD` of `aib_pad_esd`; TX leaves `PADI` on the secondary diodes and `Mn2` only; RX takes its input on
`PADI`, behind the series resistor.

## Reproduce

Start from the repo root. The redrawn analog comparisons use klt 0.10.9.
The archived isolated diode comparisons use 0.9.0. The digital reports and
signoff grader use the repository pin. Install the PDK and run LVS in the
request's directory for relative paths to resolve.

```bash
analog=(uvx --from klayout-tools==0.10.9 --with klayout==0.30.14)
control=(uvx --from klayout-tools==0.9.0 --with klayout==0.30.14)
digital=(uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" --with klayout==0.30.14)
python3 -I layout/lvs/gen_reference.py --check
source sim/harness/env.sh   # PDK_ROOT for the primitive and digital checks
cd layout/lvs
# Write replays to scratch and preserve the archived comparisons.
out=$(mktemp -d)
for top in pdk_diodevdd_2kv aib_io_rx aib_io_tx aib_io_rx_clk aib_io_tx_clk aib_io_column; do
  "${analog[@]}" klt lvs "$top.request.json" --format json > "$out/$top.json" || exit 1
  jq -e '.status == "match"' "$out/$top.json" || exit 1
done
# The column's negative control, the two join controls and the missing-capacitor control (#182)
# must each mismatch.
for neg in neg missing_join swapped_join missing_cap; do
  (cd neg && "${analog[@]}" klt lvs "aib_io_column.$neg.request.json" --format json > "$out/$neg.json")
  jq -e '.status == "mismatch"' "$out/$neg.json" || exit 1
done
python3 -I check_runset_reports.py
"${digital[@]}" klt lvs digital.request.json --format json > "$out/digital.json"   # exit 0, match
"${digital[@]}" klt lvs --check digital.report.json
"${analog[@]}" klt extract "$PDK_ROOT/ihp-sg13g2/libs.ref/sg13g2_pr/gds/sg13g2_pr.gds" \
  --top diodevdd_2kv --deck sg13g2 --no-netlist --format json | jq .device_count  # 0: the curated deck recognises no ESD device
# The DR-0031 positive control and its seeded swap, on the PDK's own runset. The request names the
# runset under the repo-local PDK (sim/harness/common/fetch-pdk.sh puts it at sim/build/pdk); each
# --check runs from the directory its report's paths are relative to.
"${control[@]}" klt lvs pdk_diodevdd_2kv.request.json --format json > "$out/pdk_diodevdd_2kv.json"   # exit 0, match, 1 device
"${control[@]}" klt lvs --check pdk_diodevdd_2kv.report.json
(cd neg && "${control[@]}" klt lvs pdk_diodevdd_2kv.neg.request.json --format json > "$out/pdk_diodevdd_2kv.neg.json"
 "${control[@]}" klt lvs --check pdk_diodevdd_2kv.neg.report.json)   # also match: read net_correspondence, not status
python3 -I check_pdk_control.py        # the committed reports bind their files and pair the pins by name
"${control[@]}" python -I gen_pdk_control.py --check   # PDK and pinned klt needed: the stream is the PDK's own diodevdd_2kv cell (not run in CI)
"${analog[@]}" python -I gen_pdk_control.py --swap-pad-vss --check
(cd neg && "${analog[@]}" klt lvs --check pdk_diodevdd_2kv.swapped.report.json)
```

The digital layout netlist is regenerated with:

```bash
"${digital[@]}" klt extract ../pnr/.klt/place-and-route/aib_channel_dir.gds --deck sg13g2 --top aib_channel_dir \
  --abstract-cells 'sg13g2_*' --def-net-names --pdk ihp-sg13g2 -o aib_channel_dir.gate.spice --format json \
  > aib_channel_dir.extract.report.json
```

Recorded results (2026-10-27): cheap `--check` exits 0 on all 5 result reports and on the 4 diagnostic
reports. Full `--check --rerun` exits 0 on the four analog result reports. For the digital report it
exits 1, because `--rerun` re-reads the reference as plain-element SPICE and cannot replay
`gate-level-verilog` (2AMLogic/klayout-tools#4353). The digital rerun was instead done by hand: the
request was run again and `status`, `mismatch_count`, `category_counts`, `counts`, `power_connectivity`
and `mismatches` are identical to the committed report, with equal layout and reference hashes.

## Digital

Reference `aib_channel_dir.v` (the as-built netlist, with CTS buffers and antenna repair), not the pre-P&R
`aib_channel_dir_synth.v`, because those cells exist only in the former. The layout side is abstracted to
standard-cell black boxes (33 cell classes), so the compare covers signal connectivity between cells,
not transistors. Results:

- `status: match`; `power_connectivity.status: match` with `expected_nets` `{VDD: VDD, VSS: VSS}`,
  `finding_count: 0`, `unchecked_expected_pins: []`.
- Residual warnings, listed with the claim: `topology.power_only_pruned` (the filler cells
  `SG13G2_FILL_1`, `SG13G2_FILL_2` were removed from the layout side before comparing) and
  `topology.top_level_pins_anchored` (141 top-level pin names declared on both sides were anchored by
  name). The layout side exposes 868 pins (every net with a DEF name); the Verilog reference declares 141
  ports, so only those are anchored.
- Reach: `power_connectivity` checks per-instance pin-to-net, not rail continuity. The library ships no
  tap cells, so item 11 still does not read `met` (`layout/pnr/README.md`, 2AMLogic/klayout-tools#4199).
- Negative control (`neg/`): rewiring one mux input in a copy of the as-built netlist gives
  `status: mismatch` (klt exit 3). The committed report also fails `--check` (exit 3, `reference_sha256`
  drifted) when its reference is swapped for the rewired file.

## Archived analog extraction for #40

The original #40 TX extraction recognized one `dantenna`, two `dpantenna`,
three `rppd` and the clamp fingers among 45 `nfet` devices. Issue #94 later
replaced the PAD-to-VSS `dantenna` with a grounded-gate `nfet`.
These counts describe the earlier drawing. The DR-0031 primitive check above
covers the promoted primary pad diode. That stream used datatype 1 for labels. The earlier requests supplied
`layout.label_layers` to extract named pins
(TX: `DIN OE PAD PD PUN VDDIO VSS`).

The compare on the stream drawn for #40 reported `mismatch` on all four cells (that run is in git history, commit `1226ed8`). Two differences between the drawn layout and the item 1
schematic explain it; each was isolated by a *diagnostic* reference (written by a `--diagnostic` mode of `gen_reference.py`,
since removed; see commit `1226ed8` for the localisation) that changes only that difference, and with both applied all four cells report `match` (`*.diag.report.json`,
`device` counts equal on both sides: 89, 33, 178, 66). The diagnostic is a localisation, not a result:
nothing is claimed against it.

1. **`PADI` is the `VSS` net in the extracted layout.** In both cell types the extracted second terminal
   of the series resistor, the anode of the `PADI` diode, the drain of the grounded-gate NMOS, and (RX)
   the gates of the receiver input stage are on `VSS`. In the schematic `PADI` is a separate net; in RX it
   is the receiver input. In the layout as extracted, the receiver input is tied to `VSS`. The cause is not
   localised here (a short, or the deck reading a connection that the generator's own connectivity trace,
   which covers only the labelled nets, does not examine).
2. **Finger width convention.** The item 1 netlists carry total `w` with `ng` fingers (the IHP
   model derives a finger as `w/ng`). The generator draws `w` per finger for every device with `ng > 1`
   except `Mp`, `Mn` and `Mclamp`: the eight TX logic devices (`Mnd1p`, `Mnd2p`, `Mnd1n`, `Mnd2n`, `Mnr1p`,
   `Mnr2p`, `Mnr1n`, `Mnr2n`) and the four RX devices (`Mi1p`, `Mi1n`, `Mi2p`, `Mi2n`), which were `ng = 2`
   throughout on the stream this diagnosis was made against. Those are drawn twice as wide as simulated.
   (Finger counts have moved since: PR #164 took `Mnr1p` and `Mnr2p` to `ng = 4`, and the generator
   followed in #187. The convention and the self-check that enforces it are unchanged - the check
   compares `w * ng` with the netlist total for every device, whatever `ng` is.)

Both were fixed in `layout/gen_io_column.py` (issue #70); the reference netlists were not touched:

1. Cause: the clamp's bulk tap and the secondary diode `Dp2` were placed on the same router node, so
   the tap's `VSS` Metal1 overlapped the `Dp2` plate (`PADI`). `Dp2` and `Mn2` moved right, clear of the
   tap. `layout/check_io_column.py` now fails on this merge in the old stream (resistor end on a rail,
   found from the wire connectivity of unlabelled shapes too).
2. The generator table carries the finger width for every device and the self-check compares
   `w * ng` with the netlist `w` for all of them (it was three devices).

The `*.diag.*` files are the localisation recorded against the old stream. They are kept as the
record of that diagnosis and no longer reproduce (`--check` reports drift on the layout hash); they
are not evidence about the current stream.

## Issue #248: DR-0016 spare placement (2026-11-13)

`gen_io_column.py` now labels the column slots `D0..D10, CLK, CLKB, D11..D19, SP0, SP1` instead of
`SP0, D0..D9, CLK, CLKB, D10..D19, SP1`, so both spares sit at one end as DR-0016 decides (see
`layout/README.md`, "Spare placement"). Nothing in `design/`, the references or this directory's
generator changed: the edit renames 24 `TM1lbl` texts per column cell and moves no shape, and the
non-text geometry of the regenerated stream is bit-identical to the pre-fix one. The five compares
were re-run only because the stream's content hash changed, which `klt lvs --check` reports as
`DRIFTED environment.layout_sha256` (exit 3) on every report that binds it:

| Report | Result | Devices | Nets | Pins |
|---|---|---|---|---|
| `aib_io_column.report.json` (the `4.analog` citation) | `match` | 4320 / 4320 | 389 / 389 | 101 / 101 |
| `aib_io_tx.report.json` | `match` | 138 / 138 | 17 / 17 | 7 / 7 |
| `aib_io_rx.report.json` | `match` | 42 / 42 | 6 / 6 | 4 / 4 |
| `aib_io_tx_clk.report.json` | `match` | 276 / 276 | 29 / 29 | 9 / 9 |
| `aib_io_rx_clk.report.json` | `match` | 84 / 84 | 10 / 10 | 6 / 6 |

Each re-run report is **byte-identical to the one it replaces apart from
`environment.layout_sha256` and `provenance.input.content_hash`** — same verdict, same counts, same
warning categories (including the column's 45 `topology` entries and its 47 reported net-name
mismatches). The negative control re-runs to `status: mismatch`, one `device.unmatched`, klt exit 3,
4319 / 4320 devices and 387 / 389 nets, also byte-identical apart from those two hashes. `--check`
exits 0 on all five result reports and on the negative control again.

That the slot labels cannot reach LVS is also structural, not just empirical: the requests read
label purposes `[126, 1]` for `metal5`/`metal6`, but a slot label is drawn at the cell centre
(y = 50 um) while the only TopMetal1 in a unit cell is the pad stack (y = 54 .. 98 um), so a slot
label probes no conductor and names no net. The column's repeated pins stay klt's own `DIN`,
`DIN$1`, ... numbering ("Limit of the column compare", below), which was never slot order.

The `*.diag.*` files are untouched history and do not reproduce; they bind a stream older than
either of the two here.

## Issue #387: Resd resize regeneration (2026-11-20)

PR #332 shortened `XResd` to `w=2u l=1u` in the item 1 netlists; `gen_io_column.py` kept
drawing `Resd` 2 um x 2 um and nothing re-ran the generator, so the committed stream's
series resistor was twice the schematic's length (#387). The table is now the netlist size
and the stream was regenerated; the references did not change (they derive from
`design/*.spice`, which this issue does not touch, and `gen_reference.py --check` is clean),
and the five compares plus the negative control were re-run with klt 0.9.0 on the new stream
(`54b42956…`):

| Report | Result | Devices | Nets | Pins |
|---|---|---|---|---|
| `aib_io_column.report.json` (the `4.analog` citation) | `match` | 4320 / 4320 | 389 / 389 | 101 / 101 |
| `aib_io_tx.report.json` | `match` | 138 / 138 | 17 / 17 | 7 / 7 |
| `aib_io_rx.report.json` | `match` | 42 / 42 | 6 / 6 | 4 / 4 |
| `aib_io_tx_clk.report.json` | `match` | 276 / 276 | 29 / 29 | 9 / 9 |
| `aib_io_rx_clk.report.json` | `match` | 84 / 84 | 10 / 10 | 6 / 6 |

Verdicts, counts and warning categories are identical to the previous stream (including the
column's 45 `topology` entries). Two payload differences beyond the hashes are the change
itself becoming visible: the `rppd` `layout_values` entry for `Resd` moves with the halved
length, and klt's extraction-order numbering of the column's internal nets (`\$148`, ...)
shifts by one in places -- the bookkeeping the "Limit of the column compare" note below
already covers. `--check` exits 0 on all five result reports. The negative control re-runs
to `status: mismatch`, klt exit 3, 48 mismatches with the same category counts as before
(one `device.unmatched`, 45 `topology`, one `device.geometry_not_compared`, one
`device.placeholder_value`).

The `*.diag.*` files are untouched history and do not reproduce.

## Issue #187: predriver pull-up regeneration (2026-11-13)

PR #164 widened the TX predriver NOR pull-ups (`Mnr1p`, `Mnr2p`) to `w=8u ng=4` in the item 1
netlists but left the layout and these references alone, so `4.analog` read `met` against a
reference that no longer described the item 1 circuit. `gen_io_column.py` now draws both at four
2 um fingers and the row-33 predriver pmos gaps closed from 2.0 um to 1.2 um to make room (see
`layout/README.md`); `gen_reference.py` regenerated all five references (`--check` clean) and the
five compares were re-run with klt 0.9.0:

| Report | Result | Devices | Nets | Pins |
|---|---|---|---|---|
| `aib_io_column.report.json` (the `4.analog` citation) | `match` | 4320 / 4320 | 389 / 389 | 101 / 101 |
| `aib_io_tx.report.json` | `match` | 138 / 138 | 17 / 17 | 7 / 7 |
| `aib_io_rx.report.json` | `match` | 42 / 42 | 6 / 6 | 4 / 4 |
| `aib_io_tx_clk.report.json` | `match` | 276 / 276 | 29 / 29 | 9 / 9 |
| `aib_io_rx_clk.report.json` | `match` | 84 / 84 | 10 / 10 | 6 / 6 |

Warning categories are the same as before (`device.geometry_not_compared`,
`device.placeholder_value`, and on the column 45 `topology`). `--check` exits 0 on all five and
`--check --rerun` exits 0 on all five. The device totals rise by 4 per TX unit (two devices x two
extra fingers): 134 -> 138, 268 -> 276, 4224 -> 4320. Net and pin counts are unchanged, as expected
for a change that only adds fingers in parallel.

The negative control was rebuilt by hand on the new column reference with the same single change
(`Mt0esd_Mclamp_f0` gate `VSS` -> `VDDIO`; `neg/aib_io_column.rewired.ref.spice` differs from
`aib_io_column.ref.spice` on that one line and no other): `status: mismatch`, one
`device.unmatched`, klt exit 3, 4319 / 4320 devices and 387 / 389 nets matched. That hand rebuild was
the last one: #202 made `gen_reference.py` write and check the file (above), reproducing this same
copy byte for byte, so the report quoted here is unchanged.

The `*.diag.*` files are untouched history and do not reproduce. The sums in the Issue #140 and
Issue #94 sections above describe earlier streams and are history.

Column compare (issue #40, the `4.analog` citation): `aib_io_column.request.json` extracts the top
cell (the TX column then the RX column; spares and the clk/clkb pair are ordinary units) and compares
it to a reference of 24 TX and 24 RX units on shared `OE`/`PUN`/`PD`/`VDDIO`/`VSS`, built by the same
`gen_reference.py` from the same item 1 netlists. Result: `status: match`, devices 3360/3360, nets
341/341, pins 101/101; warnings `device.geometry_not_compared`, `device.placeholder_value` (the
`rppd` value is not compared, as in the cell reports) and 45 `topology` entries (listed in the report).
`--check` exits 0 and `--check --rerun` exits 0. The negative control (`neg/`) reports `mismatch`
(exit 3, one `device.unmatched`) when one clamp finger gate is moved in the reference.

Limit of the column compare: klt names the repeated pins `DIN`, `DIN$1`, ... and `PAD`, `PAD$1`, ... in
its own extraction order, not slot order, and which `DIN$i` shares a unit with which `PAD$k` was read
once from the extracted column netlist and fixed in `gen_reference.py` (`PAD_OF_DIN`, `PAD_OF_DOUT`).
That is bookkeeping between identical units, not an electrical claim, and it is klt's numbering, not a
stable contract (`klt extract --help`); if a later `klt` renumbers, the column compare mismatches and
the table is re-read. Slot position, mirroring and which pad belongs to which wire are not tested by
this compare, because the units are interchangeable to LVS. The cell-level reports test each unit's wiring.

Not covered, and so not claimed:

- The resistor value and `L`/`W` are not compared: the `rppd` card in a `subckt-call` reference carries
  a placeholder `R`, and a resistor's `L`/`W` are secondary parameters (`device.placeholder_value`,
  `device.geometry_not_compared` warnings in every analog report).
- A second engine (`netgen`) was not run.
- `klt signoff` item 4 accepts one report per partition (2AMLogic/klayout-tools#4354), so the four
  per-cell reports cannot be cited together; the column report is cited instead.

## Issue #94: `Mn1` replaces the `Dn1` diode

`design/aib_pad_esd.spice` now has `XMn1` (grounded-gate `sg13_lv_nmos`, `w=20u l=0.13u ng=10`, drain `PAD`)
in place of the `dantenna` `XDn1`, because the 141 ns four-lane channel-eye bench aborted on `XDn1`
(`sim/README.md`, issue #94). `gen_io_column.py` draws it as ten 2 um fingers, the references were
regenerated (`gen_reference.py`, `--check` clean), and the five compares were re-run with klt 0.8.0:
column `match` (3360/3360 devices, 341/341 nets, 101/101 pins), the four cells `match`;
`--check --rerun` exits 0 on all five. The negative control was rebuilt on the new reference (one
`device.unmatched`, exit 3). The `*.diag.*` files are untouched history and do not reproduce.
For `aib_io_tx_clk` and `aib_io_rx_clk` the numbering klt gives the repeated `DIN`/`DOUT` labels
changed with the layout, so which label shares a unit with `PAD` is now set by `CLK_DIN` / `CLK_DOUT`
in `gen_reference.py` (read by trying both pairings; the wrong one reports `device.unmatched` on
the receiver output stage and nothing else). Bookkeeping between identical units, not an electrical claim.

## Issue #140: DR-0017 regeneration

`gen_io_column.py` now draws the DR-0017 driver (`Mp` 54 fingers, `Mn` 22, drains on `DP` / `DN`, series
`rppd` legs `Rsp` / `Rsn`) and the 4.5 um `Dp1`. `gen_reference.py` regenerated all five references
(`--check` clean). The five compares were re-run with klt 0.9.0: column `match` (4224/4224 devices,
389/389 nets, 101/101 pins), `aib_io_tx` (134 devices), `aib_io_rx` (42), `aib_io_tx_clk` (268) and
`aib_io_rx_clk` (84) `match`; `--check --rerun` exits 0 on the column and `aib_io_tx` reports (the other
three were not re-run). The negative control was rebuilt on the new reference (one clamp finger gate
`VSS` -> `VDDIO`): `mismatch`, one `device.unmatched`, exit 3. The sums above 3360 / 341 in the Issue #94
section describe the earlier stream and are history.

## Issue #398: receive split regeneration (2026-11-23)

The #398 adoption split the receive path: `design/aib_rx_data.spice` became the
supply-referenced stage from the #386 study (NMOS pair + matched `rppd` VDDIO/2 divider +
PMOS mirror + tail, restore inverter at half the committed width), and both clock legs
keep the committed inverter as a cell of its own, `design/aib_rx_inv.spice`.
`gen_io_column.py` now draws two RX units -- `aib_io_rx` (the adopted cell, its divider
running the full cell width below the ESD band) for the data slots and spares, and the
new `aib_io_rx_inv` for the clock pair -- with a second checked device table
(`RX_DATA_DEVICES` / `RX_DATA_RES` against `aib_rx_data.spice`, `RX_INV_DEVICES` against
`aib_rx_inv.spice`). `gen_reference.py` composes the split the same way (`aib_rx_inv` is
a new source; the pair and the column's two clock units reference it), and
`check_io_column.py` covers the new unit and the divider's rail-tied legs (the one place
a resistor may end on a rail, checked as a VDDIO--vrn--VSS chain). The stream was
regenerated and everything re-ran on it (`d44ff0ab...`):

| Report | Result | Devices | Nets | Pins |
|---|---|---|---|---|
| `aib_io_column.report.json` (the `4.analog` citation) | `match` | 4540 / 4540 | 455 / 455 | 101 / 101 |
| `aib_io_tx.report.json` | `match` | unchanged from #387 | | |
| `aib_io_rx.report.json` | `match` (the adopted cell, first compare) | 52 / 52 | 9 / 9 | 4 / 4 |
| `aib_io_tx_clk.report.json` | `match` | unchanged from #387 | | |
| `aib_io_rx_clk.report.json` | `match` (two `aib_rx_inv` legs) | 84 / 84 | 10 / 10 | 6 / 6 |

Warning categories are unchanged (the column keeps its 45 `topology` entries and the two
known `rppd` warnings; the divider is a connectivity match -- its geometry, like every
`rppd`, is `device.geometry_not_compared`). `--check` exits 0 on all five result reports,
and the negative control re-runs to `status: mismatch` (klt exit 3, 48 mismatches, same
category counts as #387). The `PAD_OF_DOUT` bookkeeping held: klt's extraction numbering
still assigns the pair's two units to `DOUT$22`/`DOUT$23`. Whole-column DRC
(`records/20261123T092956Z`), the ERC report, `stats/`, the item 2 attestation and the
four `klt pex` extractions (`pex/records/20261123T093102Z/`) all re-ran on this stream.

## Issue #247: the digital compare on the remap-in stream (2026-12-01)

The digital top changed from `aib_datapath` (N = 20, no remap) to `aib_channel_dir`
(the DR-0024 wrapper: two `tx_remap` ahead of `aib_datapath #(.N(22))`, two `rx_remap`
behind it), and the stream was re-placed-and-routed on it (`layout/pnr/README.md`), so
the digital compare was re-run with klt 0.9.0 on the new GDS (`78f06fec…`). Nothing in
`design/`, the analog references or `gen_reference.py`'s analog half changed: the five
analog references and their reports are untouched (`gen_reference.py --check` is clean),
and only the digital files moved:

| Report | Result | Nets (layout / reference) | Pins (layout / reference ports) |
|---|---|---|---|
| `digital.report.json` (the `4.digital` citation) | `match`, `power_connectivity: match`, 0 findings | 881 / 878 | 868 / 141 |
| `neg/digital.neg.report.json` (the negative control) | `mismatch`, klt exit 3, 5 mismatches | 881 / 878 | 868 / 141 |

The digital negative control is derived from the new as-built netlist as before
(`gen_reference.py` seeds the same one line, `.A1(tx_wire[0])` -> `.A1(rx_wire[0])`, on
`aib_channel_dir.v`'s L1 mux), and still isolates that one defect. Warning categories are
the same two as before (`topology.power_only_pruned` for the filler cells,
`topology.top_level_pins_anchored`, now for 141 ports). `klt lvs --check digital.report.json`
exits 0 (`environment.layout_sha256` and `reference_sha256` match). The layout side is
`klt extract` of the routed GDS abstracted to 33 standard-cell classes (`aib_channel_dir.gate.spice`,
881 nets, 868 pins). **Engine note:** the resolved klayout engine was 0.30.14, where the
previous reports record 0.30.12 (the version this klt build was tested against); klt warns
that report *counts* may differ from a 0.30.12 run while the verdict is unaffected. The
counts above are the 0.30.14 run's.
