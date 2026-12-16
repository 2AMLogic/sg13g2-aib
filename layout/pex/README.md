# layout/pex: `klt pex` for T1 item 7 (post-layout verification, analog)

Item 7's analog leg asks for the spec suite re-run against the netlist **extracted from the
layout**, reported as a per-corner, per-spec-row schematic-vs-extracted delta. `klt signoff`
accepts only one evidence kind for it — a `klt pex` JSON report — and rejects a passing
citation of any other kind, because a clean DRC or a pre-layout schematic sim says nothing
about post-layout behaviour.

## Status: `7.analog` is `unmet` / `check_failed`. The delta campaigns ran under klt 0.10.0; T-24, T-08 and T-01 are recorded failing extracted

The 45-corner `delta` campaign ran on 2026-12-10, on the batch fleet under the pinned klt 0.10.0,
after the one-corner replay of the 0.9.0 reproduction showed both defects below fixed
(`records/20261210T210105Z/`). Record `records/20261210T210852Z/` is the committed TX and RX
requests run as committed: 1080 `delta[]` rows over 2 legs x 45 corners, 0 error rows,
`body_bias: "biased"` on both reports, and the input hash equal to the committed stream. Issue #81
closed with `7.analog` `unmet` because no `delta[]` row could exist. The rows exist now, and two
spec rows miss their bound on the extracted side. The link campaign of 2026-12-13
(`records/20261213T064802Z/`, "The link legs") adds the seven link rows with both ends of each link
extracted in one run; a third row, T-01, misses its bound at one corner.

| Row | Leg | Extracted value, PVT-FULL (bound) | Verdict |
|---|---|---|---|
| T-06 | `dc-static`, TX | VOH droop 51.3–83.5 mV, VOL 55.0–83.4 mV at 1 mA (≤ 0.1 V) | pass, 90 / 90 |
| T-07 | `dc-static`, TX and RX | ≤ 0.842 µA (TX), ≤ 0.171 µA (RX), three pad biases each (≤ 1 µA) | pass, 270 / 270 |
| T-08 | `dc-static`, TX | 51.3–83.5 Ω pull-up, 55.0–83.4 Ω pull-down (40–80 Ω) | **fail** at `ss/1.080V/125C` (83.50 Ω pull-up, 83.41 Ω pull-down) and, pull-up only, `ss/1.080V/27C` (80.39 Ω); 87 / 90 pass |
| T-11 | `dc-static`, RX | ≤ 0.0032 mV (≤ 60 mV) | pass, 45 / 45 |
| T-24 | `dc-static`, RX pin (the row's measurement point); TX pin, supplementary | 101.4–116.2 fF (RX), 188.0–200.3 fF (TX), pad at 0, VDDIO/2 and VDDIO (≤ 100 fF) | **fail as recorded**, 270 / 270. The extracted value depends on the bench, not only on the pin: "What the campaign measured", point 2 |
| T-28 | `dc-static`, TX | 11.70–15.32 kΩ pull-up, 11.59–14.95 kΩ pull-down (10–20 kΩ) | pass, 90 / 90 |
| T-01 | `channel-eye` link | 0 bit errors at 44 corners; **32** at `mos_ss/1.080V/-40C`, where no sampling phase is open (≤ 0) | **fail** at that one corner, 1124 / 1125. The receiver alone reproduces the failure. Removing `C_8` on its mirror output reopens four phases. See "The T-01 failure", DR-0041 |
| T-09 | `channel-eye` link | peak ≤ 0.01717 × VOS at four pins, every single excursion 0 s (≤ 0.25 × VOS, ≤ 0.4 ns) | pass, 720 / 720 |
| T-15 | `channel-eye` link | −14.91 … +14.81 ps, four edge pairs (± 60 ps) | pass, 180 / 180 |
| T-16 | `channel-eye` link | 491.4–506.4 ps, eight edges (470–530 ps) | pass, 360 / 360 |
| T-18 | `channel-eye` link | 0.5363–0.6590 V (≥ 90 mV) | pass, 1845 / 1845 |
| T-26 | `channel-eye` link | 0.4435–0.7801 pJ per bit, simulated (≤ 1 pJ) | pass, 180 / 180 |
| T-17 | `clock-path` link | −0.265 % … +0.714 % DCD on clk and clkb (± 3 %) | pass, 270 / 270; the report's own status is `error`, on four report-only T-02 rows ("The link legs") |

**Nothing in `spec/` is relaxed and no cell is changed.** T-24 and T-08 are recorded failing and
tracked in #551 and #552, and T-01 in #591 (diagnosed, DR-0041). Every value here is a layout-extracted estimate, not silicon,
and it is taken on the layout as drawn, which is not the DR-0031 cell: read "What the campaign
measured" before quoting one.

Of item 7's 18 rows, thirteen carry a measured delta here (T-24, T-08 and T-01 failing extracted)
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
   benches (local, one corner; a diagnostic, not a record). Its first row is the record's own
   extracted value at that corner, which is what says it runs the netlist the fleet ran:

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

   The same extracted RX netlist reads 71.04 fF, which passes, or 133.30 fF, which fails by a
   third, depending on what holds `vsubs`. klt's guidance for a capacitance measurement on an
   extracted netlist is an explicit tie in the testbench (`Vvsubs vsubs 0 DC 0`); adding one is
   a new request and a re-run, which #551 owns and a campaign that submits the committed
   requests could not make. Until then the recorded T-24 leg is a failure of the record, not a
   measured property of the pin. The DC rows (T-06, T-07, T-08, T-11, T-28) read no capacitor
   and are not affected.
3. **What a tied substrate counts, and what the pad is.** With `vsubs` at 0 V AC the pad's own
   capacitor counts in full: `CPAD`, 92.68 fF in the RX netlist and 98.44 fF in the TX one.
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
   puts a resistor on each of that leg's terminals: pull-up `R_6_t0` 3.19 Ω plus `RPAD_t3` 5.17 Ω
   is 8.37 Ω, pull-down `R_9_t0` 4.61 Ω plus `RPAD_t4` 5.99 Ω is 10.59 Ω. The measured change at
   `ss/1.080V/125C` is +8.40 Ω pull-up and +10.66 Ω pull-down. The pre-layout margin there was
   4.9 Ω and 7.3 Ω; the extracted interconnect in the output path uses it.

One further disclosure rides on both reports and changes no verdict:
`instance_params_not_carried` names `m`, `ng` and `b`. The extraction writes one card per finger
(`XMclamp … ng=20` becomes twenty `W=2U` cards) and carries the resistor bulk as a third node, so
those are representation, not missing devices. The reports also carry
`provenance.klayout_version_mismatch: true`: `run_pex.sh` resolves the newest klayout wheel
(0.30.14) and klt 0.10.0 was tested against 0.30.13. Checked for this stream: under
`--with klayout==0.30.13` both extractions are byte-identical to the ones the fleet simulated and
the flag reads `false`, so the parasitic R/C do not depend on the drift here. A replay of the
records as committed adds `--with klayout==0.30.14`, as `layout/lvs/README.md` does.

The two netlists are not kept in the record (the work tree is tens of MB), but each reproduces in
one local extraction and is identified in its report by `extraction.netlist_sha256`: `7179e1d4…`
(TX) and `0637114f…` (RX). The cards quoted above are read from those files:

```bash
K="uvx --from klayout-tools==$(cat signoff/KLT_VERSION) --with klayout==0.30.14"
L="--deck sg13g2 --pdk ihp-sg13g2 --tie-declared-pins --rename-declared-pins \
   --label-layer=metal0=8/1 --label-layer=metal1=10/1 --label-layer=metal2=30/1 \
   --label-layer=metal5=126/1 --label-layer=metal6=126/1"   # benches/extraction.json, spelled out
$K klt pex layout/aib_io_column.gds --top aib_io_rx --pins DOUT,PAD,VDDIO,VSS $L \
  --extract-only -o /tmp/aib_io_rx.spice                  # exit 4: extraction only, nothing graded
$K klt pex layout/aib_io_column.gds --top aib_io_tx --pins DIN,OE,PAD,PD,PUN,VDDIO,VSS $L \
  --extract-only -o /tmp/aib_io_tx.spice
sha256sum /tmp/aib_io_rx.spice /tmp/aib_io_tx.spice       # 0637114f… and 7179e1d4…
grep -n '^CPAD \|^RPAD_t[34] \|^R_6_t0 \|^R_9_t0 ' /tmp/aib_io_*.spice
```

The schematic side is the circuit item 5 measured, which is what makes the deltas readable. At all
45 corners it reproduces item 5's cited record `sim/dc-static/records/20261205T073331Z`: of the 945
values the two share (everything but the TX pin's T-24, which item 5 does not measure), 883 are
identical to the last digit and the other 62 differ only in the last digit of a threshold or by
at most 0.00043 mV of a hysteresis that stays below 0.004 mV everywhere.

## Results

The tables in this section are generated from the record by `layout/pex/delta_tables.py` and
checked in CI against it; the prose around them is hand-written.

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

**T-08.** 40–80 Ω, all PVT-FULL. Extracted, the driver misses it at the slow corner: 83.50 Ω
pull-up and 83.41 Ω pull-down at `ss/1.080V/125C`, 80.39 Ω pull-up at `ss/1.080V/27C`. T-06 at the
same corner keeps 16.5 mV of its 100 mV bound, because the same 8.4 Ω drops 8.4 mV at 1 mA.

**T-06, T-07, T-11 and T-28** pass extracted at every corner on the legs that carry them. T-28
moves by 0.1–0.2 %, the receiver threshold by −0.006 %, and T-07's largest extracted value is
0.842 µA on the TX pin and 0.171 µA on the RX pin against the 1 µA screen.

### The link legs: both ends extracted in one run

Record `records/20261213T064802Z/` is the link campaign, run on 2026-12-13 as the pin-leg campaign
was (batch fleet, pinned klt 0.10.0, `--wait-for-capacity 600`, the committed stream `d44ff0ab…`).
`--top` is repeatable since 0.10.0, so each family's bench ran once with every drawn cell extracted:
`aib_io_tx`, `aib_io_rx` and the two clock pair cells, each on its own, concatenated into the one
netlist the bench's DUT `.include` was re-pointed at. In that netlist the two unit cells are the
pin legs' extractions byte for byte (`tops[].extraction.netlist_sha256` is `7179e1d4…` and
`0637114f…`, which `test_pex_benches.py` checks against the record above), so the link legs extract
the cells the pin legs measured. Each cell is extracted independently of the others: no parasitic is
modelled between cells, so the inter-cell routing and the shared rails of the column are in neither
campaign. The link request was handed to `klt pex` in place, so its report names
`benches/request_link_<family>.json` as a repo-scoped input.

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

**T-01 fails extracted at one corner** and is tracked in #591, diagnosed in DR-0041. At
`mos_ss/1.080V/-40C` no sampling
phase of the twenty reads all 127 period bits of both lanes: the best phase misreads 32, where the
schematic side has 6 phases open, and the DOUT edge count falls from 57 to 31. At `mos_ss/1.080V/27C`
the open phases fall from 10 to 4 and the row still passes. Every other corner passes. The
pre-layout row passes at all 45. Which cell and which parasitics do it is "The T-01 failure" below.

**T-17 passes extracted at all 45 corners:** DCD −0.265 % … +0.714 % on clk and clkb against ± 3 %,
from −0.414 % … +0.309 % on the schematic side, the largest extracted value at
`mos_ss/1.080V/27C`. The clock-path report's own status is nevertheless `error`: its four
report-only T-02 measurements, which are not item 7 rows (DR-0026) and carry no bound, find no 6th
DOUT crossing of the data lane on the extracted side at `mos_ss/1.080V/-40C` and produce a value at
the other 44 corners. The grader reads that as `check_failed` for the whole citation, so
`clock_path.pex.report.json` is cited `unmet` / `check_failed` for a row that passes; T-01's
failure at the same corner in the channel-eye leg ("The T-01 failure", DR-0041) is the same phenomenon. The measurements
were kept as the family defines them: dropping them after seeing the result would be selecting the
evidence. The report-only clock-path latency (`t04_latency_s`) is 216–492 ps extracted against
179–403 ps.

**T-09, T-15, T-16, T-18 and T-26 pass extracted at every corner.** The pin peaks are at most
0.01717 × VOS extracted (0.01545 × VOS schematic) against 0.25, with every single excursion 0 s
against 0.4 ns; note that with `ch_device_load = 0` the pins are copies of the channel's far end, so
these peaks carry the TX cells' extraction and the channel, not the RX cells'. Pair skew (T-15)
grows from −9.70 … +9.65 ps to −14.91 … +14.81 ps against ± 60 ps. The data-to-clock offsets (T-16)
run 491.4–506.4 ps extracted (494.6–505.3 ps schematic) against 470–530 ps, 21.4 ps from the nearer
bound. The eye height (T-18) is 0.5363–0.6590 V against 90 mV, and the
number of open eye windows (report-only) is 11 or 12 at every corner on both sides. Energy per bit
(T-26) is 0.4435–0.7801 pJ simulated and labelled so (0.3896–0.7071 pJ schematic) against 1 pJ; the
largest value is at `mos_ff/1.320V/125C`.

### The T-01 failure: which cell's parasitics close the eye

`layout/pex/t01_localization_probe.py` runs the link campaign's failing corner
(`mos_ss/1.080V/-40C`) in local ngspice. It reads the request, bench, schematic DUT
and tool versions (klt 0.10.0 and KLayout 0.30.14) from `records/20261213T064802Z/`.
The four single-top SPICE decks in `replay/20261213T064802Z/` reproduce the campaign
netlists byte for byte. The probe verifies all four SHA-256 hashes and the GDS hash
against `record.json` before staging any case. To regenerate the decks from the GDS
using the archived extraction arguments, add `--reextract` to the same command.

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
The 45-corner campaign supplies the T-01 signoff grade.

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

DR-0041 keeps T-01 failing in signoff. Issue #591 tracks the receiver change and the
45-corner extracted-link rerun on the DR-0031 redraw.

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
capacitance read on an extracted netlist depends on what else shares that net ("What the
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
its 45-corner campaign has not completed yet ("The 45-corner campaign"). Every reading was
taken under the pin, klt 0.10.0, on the committed stream `d44ff0ab…`.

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
drawn cells, extracted with the pin-leg campaign's own arguments; the two unit cells must
extract to the netlists that campaign simulated (`extraction.netlist_sha256`, checked) and
they do. Between adjacent slots' rail pins it puts the drawn Metal3 strip: its width as
drawn, area over length, 1.8896 µm (the generator's 1.6 µm rectangle plus the router's
anchors; the bare rectangle would read 3.025 Ω), the 55 µm pitch, and the deck's own 0.088
Ω/□, read from the pinned deck at run time: **2.561 Ω per slot, 61.47 Ω end to end**. The
CLK and CLKB share a cell that attaches at the column centre. All 24 wires cross the
declared channel (`ch_device_load = 1`, as in `sim/mc/tb_t15_arr.cir`) to their receiver
pads, with 5 fF on each receiver output. Every wire switches at 2 ns with a 100 ps
ramp between ground and the selected supply voltage. CLK and SP0 follow D0. CLKB
switches opposite to CLK, and SP1 follows D1. OE stays high. The ideal supply feeds
the rail at one end, the centre, or both ends. The TX and RX columns use the same
feed position on separate dies. The rails carry the capacitance of the extracted
cell pins, and the substrate is at AC ground. A data lane's arrival is measured when
its RX pad crosses its own receiver's mid-rail.

**The two-corner probe.** The probe used the pinned klt 0.10.0 environment with KLayout 0.30.14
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

**What the probe is.** A diagnostic, not a record: two corners, local, no Monte Carlo, and
nothing in it grades T-15.

**The `klt pex` leg.** `gen_pex_benches.py` writes the leg as `column_skew`
(`benches/tb_link_column_skew.cir`, `benches/request_link_column_skew.json`), and
`run_pex.sh probe|delta column` runs it. The four drawn cells extract in one multi-top run
behind the link legs' `--pins` set, as for the two families; every slot is its own instance,
and the rails between the slots are the probe's ladder. The generator is klayout-free, so
the plan it builds from -- slot order, pitch, the strip's width, the deck's sheet
resistance -- is measured on the stream by `column_rail_probe.py --write-plan` into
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
PVT-FULL, batch fleet) was submitted on 2026-12-15. Two of its shards were spot-interrupted
and it had not completed when this was written, so no campaign record is committed here
yet, the T-15 gap text in `signoff/block-manifest.json` still quotes the probe, and both
stay open on #541's checklist. A record is committed only complete: `unfinished: []`, every
corner measured.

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
| `benches/column_plan.json` | what the `column_skew` leg is built from, measured on the stream by `column_rail_probe.py --write-plan`: the slot order and pitch, the rail strip's width, the deck's sheet resistance and the stream's sha256. `gen_pex_benches.py --check` fails the moment the hash is no longer the stream's |
| `benches/tb_link_column_skew.cir` | the T-15 column bench body: the single `.include` of the link DUT, the declared channel inlined, the 24 slots of the column as instances of the four drawn cells, the composed VDDIO/VSS rails between them, and the feed taps as resistors the request's steps set |
| `benches/request_link_column_skew.json` | the column leg's request: PVT-FULL on the one supply `vsup`, nine analysis steps (three feeds × three switching patterns), each step's twenty lane crossings and the TX rails at D19's slot, and nine T-15 spreads graded at the channel-eye family's own limits |
| `benches/extraction.json` | layout, deck, PDK, `--label-layer` roles and the per-top `--pins` list, in one machine-readable place the script, both local probes and the record read |
| `extraction_args.py` | the manifest's single-top `klt pex` arguments, translated once: `run_pex.sh` reads them off its command line (`layout`, `options <top>`), and both local probes import it. The multi-top link arguments stay in `run_pex.sh` |
| `run_pex.sh` | `extract` / `probe` / `delta`; `probe` and `delta` take `pins` (default), `links`, `column` or `all`; `delta` hands `klt pex` each committed request in place, `probe` a staged one-corner copy; writes one append-only record per run |
| `records/<UTC>/` | append-only reports, `record.json`, and the log that names each outcome: the ngspice log for a local `probe`, `klt`'s stderr for a fleet `delta` |
| `delta_tables.py` | derives the "Results" tables from a delta record; `--check` fails when the README block differs. For a column-skew record: the nine spreads, each step's lane arrivals relative to the earliest lane, and the rails |
| `t24_reference_probe.py` | the local one-corner diagnostic behind "What the campaign measured", points 2 and 3: the recorded netlists in four benches. Needs the PDK; not a record |
| `column_rail_probe.py` | local diagnostic for the 24 drawn slots on the Metal3 rails with three feed positions; reads its geometry and extracts its cells from the stream `benches/extraction.json` names. `--write-plan` measures the same into `benches/column_plan.json` for the generator, and a run refuses a plan that is not what the stream measures. Needs the PDK and the pinned deck. `--selftest` checks the generated deck without either dependency |
| `t01_localization_probe.py` | local one-corner diagnostic behind "The T-01 failure": the link record's failing corner with one drawn cell at a time replaced by its verified extraction, the receiver's extraction with one class of parasitic cards removed at a time, and the schematic receiver with what the extraction adds. Needs the PDK; not a record. `--selftest` checks the DUT builder and the ablations without it |
| `test_pex_benches.py` | offline self-test of the invariants `klt pex` needs (one `.include`, DUT pins == LVS pins, each DUT cell flattened is its LVS reference's circuit, node counts, row split, 45 corners, capacity wait), of the column-skew leg (the plan is the shipped stream's, the bench is the probe's column, every step sets the feed and the switching in full, T-15's limits are the family's), of the two delta records the README cites and of their tables, and of the one translation of the manifest into single-top arguments: the runner's command line and both local probes carry it, the manifest's stream included |
| `test_run_pex.sh` | offline self-test of the runner's abort contract, of `extract`'s and every delta leg's command line (`delta` in place, `probe` staged), of the record's request pins and of the single-top arguments every `extract` call and pin leg carries, against a stubbed `klt pex` |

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
| `20261123T093102Z` | `extract` | the same extraction after #398 regenerated the stream for the adopted supply-referenced receiver: input hash = the committed stream `d44ff0ab…`, `aib_io_rx` 52 devices / 9 nets. Still the only extraction of the two clk tops |
| `20261210T210105Z` | `probe` | the 0.9.0 reproduction replayed under the pin, klt 0.10.0: both defects gone, 0 of 48 `delta[]` rows error |
| `20261210T210852Z` | `delta` | **the pin-leg campaign**: the committed TX and RX requests, PVT-FULL, batch fleet, klt 0.10.0. 1080 `delta[]` rows, 0 errors; T-24 and T-08 fail extracted. Cited under 7.analog |
| `20261213T064320Z` | `probe` | the two link legs, one corner (`mos_tt`, 1.200 V, 27 C), local, klt 0.10.0, before the link submit: both load and simulate, 113 `delta[]` rows, 0 errors, and the unit cells extract to the pin-leg record's netlists |
| `20261213T064802Z` | `delta` | **the link-leg campaign**: the committed `channel-eye` and `clock-path` link requests, PVT-FULL, batch fleet, klt 0.10.0, every drawn cell extracted in one run per family. 5085 `delta[]` rows, 4 error rows (report-only T-02, one corner); T-01 fails extracted at one corner. Cited under 7.analog |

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
`layout/lvs/README.md` records for the whole column. On the committed stream (#398) the counts
are 138 / 52 / 276 / 84, the "Drawn devices" column of that README's DR-0031 table.

The pin-leg `delta` campaign was submitted once, on 2026-12-10, and is `records/20261210T210852Z`. It
had not been submitted before: both defects were failures to *load* a netlist, so 45 corners x
2 legs x 2 sides of guaranteed load failure would have said what the one-corner probe says, at
180 times the cost. `run_pex.sh delta` sent each side of each leg as 15 batch jobs of at most 3
corners (`--backend batch --wait-for-capacity 600 --max-units-per-job 3`), 60 jobs in all, and
both legs waited out `batch_no_capacity` refusals without losing a shard (`unfinished: []`,
`runner_compatibility: match`, runner klt 0.10.0). A shard's job reads `failed` with exit code 3
when one of its corners misses a limit — klt's own exit 3, a result, which is why 45 of the 60
read that way and the RX schematic side's 15 read `done`. There is no local loop and no
fallback. The wall clock was 15 min 8 s for the two legs, fleet queue included.

The link-leg campaign (`run_pex.sh delta links`) was submitted once, on 2026-12-13, and is
`records/20261213T064802Z`: the same 15 batch jobs of at most 3 corners per side per leg, 60 jobs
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
python3 -I layout/pex/delta_tables.py layout/pex/records/20261210T210852Z --check  # README tables, pin legs
python3 -I layout/pex/delta_tables.py layout/pex/records/20261213T064802Z --check  # README tables, link legs

source sim/harness/env.sh
layout/pex/run_pex.sh extract                      # four extractions, local, ~4 s
layout/pex/run_pex.sh probe                        # the two defects' reproduction, one corner, local
layout/pex/run_pex.sh delta                        # the pin-leg campaign: PVT-FULL on the batch fleet, ~15 min
layout/pex/run_pex.sh probe links                  # both link legs, one corner, local, ~5 min
layout/pex/run_pex.sh delta links                  # the link-leg campaign: PVT-FULL on the batch fleet
layout/pex/run_pex.sh probe column                  # the T-15 column-skew leg, one corner, local
layout/pex/run_pex.sh delta column                  # the column-skew campaign: PVT-FULL on the batch fleet
python3 -I layout/pex/t24_reference_probe.py       # the substrate-reference table, local, ~2 min
uvx --from klayout-tools==$(cat signoff/KLT_VERSION) python -I layout/pex/column_rail_probe.py   # T-15 column skew at tt/1.200V/27C
uvx --from klayout-tools==$(cat signoff/KLT_VERSION) python -I layout/pex/column_rail_probe.py --process ss --supply-v 1.08 --temperature 125
python3 -I layout/pex/delta_tables.py layout/pex/records/<new UTC>   # tables for a new delta record
uvx --from klayout-tools==$(cat signoff/KLT_VERSION) python -I layout/pex/column_rail_probe.py --write-plan   # after the stream moves: measure the plan again, then gen_pex_benches.py
```

`run_pex.sh` refuses to overwrite a record directory and `--check`s the generator before it
runs anything. The first four commands are what CI runs (`scripts/ci/check_local.sh evidence`);
the rest need a PDK and are not CI-checked, the same arrangement as `layout/README.md`'s
generator. A new delta record needs its own marker pair in this README before the last command
will write into it.
