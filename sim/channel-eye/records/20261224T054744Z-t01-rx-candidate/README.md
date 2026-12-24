# T-01 receiver candidate record (issue #591, DR-0042)

Kind: **simulated**, pre-layout, CH-3MM-RC. Append-only. A diagnostic study of one candidate
`aib_rx_data`, not a harness record: no `record.json`, cited as no row. The grade of record for
T-01 stays the channel-eye family's (`run_channel_eye.sh ch`, `ch-spread`). The committed cell is
unchanged in `design/`; the candidate exists only in this directory.

Decision record: [DR-0042](../../../../spec/decisions/0042-t01-receiver-change.md).

## What was run

Three `klt sim` runs through `sim/channel-eye/t01_rx_margin_probe.py` on 2026-12-24: klt 0.10.0
(`9152898a`), ngspice 47, PDK v0.3.0. Each stages the committed CH-3MM-RC bench with a candidate
`aib_rx_data` in place of `design/aib_rx_data.spice`. The committed channel-eye request's 98
measurements and T-01's 20-phase sampling grid are unchanged; the probe adds one sample counter
per phase so a short phase cannot read as an open one.

The candidate is the committed cell plus two PMOS devices from VDDIO, beside the NMOS input pair:

```spice
XMpp d1 PAD VDDIO VDDIO sg13_lv_pmos w=0.75u l=0.25u ng=1 m=1
XMpn d2 vrn VDDIO VDDIO sg13_lv_pmos w=0.75u l=0.25u ng=1 m=1
```

The fixture is the capacitance DR-0041 localized in the extracted receiver, rounded up to at
least the #591 acceptance values and DR-0041's proposal on each node: **2.35 fF from `d2` to
ground and 2.76 fF from `d1` to ground**, drawn inside the subckt as `Cfix_d2 d2 0 2.35e-15` and
`Cfix_d1 d1 0 2.76e-15`.

| Directory | Receiver | Corners | Backend | Job | Submitted → launched → terminal (UTC) | Status |
|---|---|---|---|---|---|---|
| `fixture/` | candidate + fixture | 45 (PVT-FULL) | batch | `klt-sim-13194bc917d9`, `i-0af4890c9f1d1ddf6` (m6i.4xlarge, spot, us-east-1c) | 05:47:44 → 05:50:04 → 05:54:23 | `pass`, 45 / 45 |
| `bare/` | candidate, no fixture | 45 (PVT-FULL) | batch | `klt-sim-dcebb7bc6e08`, `i-02dd074161c89f623` (m6i.4xlarge, spot, us-east-1c) | 06:06:55 → 06:14:57 → 06:19:06 | `pass`, 45 / 45 |
| `bare-local/` | candidate, no fixture | 1: `ff/1.32V/-40C` | local | none (one unit, local ngspice) | 05:49 → about 06:00 (644 s on the loaded host) | `pass`, 1 / 1 |

Per corner, 35.1 to 38.6 s of ngspice on the fleet. Two corners in each fleet run carry one `info`
diagnostic, `dc_homotopy_recovery` (the operating point recovered through dynamic gmin stepping);
none is a warning or an error.

Each directory holds what ran and what came back:

- `aib_rx_data.spice`: the receiver exactly as staged, the file whose sha256 the report's
  `environment.netlist_closure` records under `design/aib_rx_data.spice` (`fixture/`:
  `19165b1c…`; `bare/` and `bare-local/`: `b73d51e4…`).
- `request.json`: the staged request. Against the committed `request_ch_1g.json` it differs in
  the backend, `options.timeout_s` (2400 → 400 s, the fleet's per-unit budget) and added
  report-only measurements: 20 `t01_samples_ph*` counters, and in `fixture/` and `bare-local/`
  7 `diag_*` operating-point rows of lane A's receiver. Nothing else differs.
- `report.json.gz`: klt's own report, host paths scrubbed (`sim/harness/write_record.py
  --scrub-only`). Its closure covers nine netlists; the eight that are not the receiver hash to
  the committed files byte for byte.
- `probe.json`: the probe's summary (T-01 counts per corner, the request's sha256, the staged
  receiver's sha256, the fixture values).

## Result

`t01_bit_errors` is 0 and DOUT edges are 57 / 57 at every corner of all three runs, and every
other CH row is inside its limit at every corner of both 45-corner runs (report status `pass`).
Open sampling phases of 20, committed cell without any fixture
(`sim/channel-eye/records/20261212T210051Z-ch/`) / candidate without fixture / candidate with
fixture:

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

- **With the fixture**, the candidate passes T-01 at 45 of 45 corners with 6 to 12 open phases. It
  has the committed cell's bare count at 21 corners and more at 24; fewer at none. Its narrowest
  eye is 6 phases (0.30 ns) at `tt/1.32V/-40C`, `sf/1.32V/-40C`, `fs/1.32V/-40C`, `ff/1.32V/-40C`,
  `ff/1.32V/27C` and `ff/1.20V/-40C`. At `ss/1.08V/-40C`, where the extracted receiver fails with
  32 errors, it keeps 10; the committed cell keeps 1 under PR #629's 2.35 / 2.74 fF fixture.
- **Without the fixture**, it passes at 45 of 45 corners with 5 to 11 open phases: the committed
  count at 43 corners, more at `ss/1.08V/-40C` (6 → 10) and `sf/1.08V/27C` (8 → 9), fewer at none.
  `ff/1.32V/-40C`, the committed record's narrowest corner, reads 5 phases on the fleet and 5 on
  the local ngspice.
- **The rows beside T-01.** T-09, T-15, T-16 and T-18 are read at the pins and equal the committed
  record to the last digit (T-16 binding `t16_df_cf_long` 494.6 ps at `ss/1.32V/125C`, window
  470–530 ps; T-18 eye height 0.539 V at `ss/1.08V/125C`). T-26 energy per bit (**simulated**) is
  0.699 pJ/bit bare and 0.700 pJ/bit with the fixture at `ff/1.32V/125C`, against 0.707 committed;
  the bound is 1 pJ/bit.
- **Operating point** (`diag_*`, lane A, window averages and extrema). With the fixture `vrn` is
  0.540 to 0.660 V and the tail node `s1` 12.0 to 62.5 mV over the grid; at `ss/1.08V/-40C` `vrn`
  is 0.540 V and `s1` 12.0 mV, the starved point DR-0041 describes, and the RX supply current
  averages 38.1 µA there and at most 105.9 µA, at `ff/1.32V/-40C`.

## Fleet

Three submissions were refused `batch_no_capacity` after the full `--wait-for-capacity 600` budget
(each: other launches in flight held the fleet's 224 vCPU budget): both 45-corner runs at 05:34Z
(`klt-sim-f4011f3397d9`, `klt-sim-1ee9fa250292`) and the bare run's first retry at 05:54Z
(`klt-sim-d064fc8a634f`). The fixture run launched on its next submission and the bare run on
the one after that; no corner of either 45-corner run was simulated on this host.

## Layout trial (not committed)

The record holds no layout. To size the redraw before anything in `design/` changed, a scratch
copy of `layout/gen_io_column.py` with the pair added to `RX_DATA_DEVICES` and to the mirror row
of `build_rx_data` was run over a scratch design tree holding `bare/aib_rx_data.spice` (DR-0042,
landing order, step 2). On the trial stream (`sha256 cba5ee26…`; regenerated in about a second,
nothing kept here): the maze router left no terminal unrouted, `check_io_column.py` passed 95 / 95,
the curated `sg13g2` deck reported 0 violations on the whole stream (klt 0.10.0), the foundry
maximum deck reported M1.c1, pSD.i, M2.d and LU.a at 0 (`check_max_drc.py`), and `klt lvs` (klt
0.10.9) matched `aib_io_rx` (17 devices against the committed cell's 15) and `aib_io_column` (923
devices, 455 nets, 101 pins; the committed column's 879 devices plus 2 in each of the 22 data
slots). ERC, `stats/`, the attestation and extraction were not trialed.

## What this does not show

- Nothing here is extracted: the fixture is two lumped capacitors on the schematic cell. The
  redrawn cell adds the pair's own junction, gate and wire capacitance, and acceptance is the
  `layout/pex/run_pex.sh delta links` record on that stream.
- The channel-eye spread (`ch-spread`, the ±20 % R/C axis), the clock-path, dc-static, ESD and
  Monte Carlo families that include `design/aib_rx_data.spice` were not run on the candidate.
- No silicon measurement exists, and the 500 Mb/s fallback was not simulated.

## Reproduce

```bash
source sim/harness/env.sh
CORNERS="--corner ss:1.08:-40 --corner ss:1.2:27 --corner ss:1.32:125 --corner sf:1.08:-40 --corner sf:1.2:27 --corner sf:1.32:125 \
  --corner fs:1.08:-40 --corner fs:1.2:27 --corner fs:1.32:125 --corner tt:1.08:-40 --corner tt:1.2:27 --corner tt:1.32:125 \
  --corner ff:1.08:-40 --corner ff:1.2:27 --corner ff:1.32:125"    # the 45 PVT-FULL corners, crossed
python3 -I sim/channel-eye/t01_rx_margin_probe.py --rx <candidate without the Cfix cards> \
  --caps d2=2.35f,d1=2.76f --diagnose --backend batch $CORNERS      # fixture/
python3 -I sim/channel-eye/t01_rx_margin_probe.py --rx <candidate without the Cfix cards> \
  --backend batch $CORNERS                                           # bare/
python3 -I sim/channel-eye/t01_rx_margin_probe.py --rx <candidate without the Cfix cards> \
  --corner ff:1.32:-40 --diagnose                                    # bare-local/
```

`<candidate without the Cfix cards>` is `bare/aib_rx_data.spice`; the probe adds the two cards
for the fixture run itself.
