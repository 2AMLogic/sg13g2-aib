# DR-0040: TX output-path metalization for post-layout T-08 (issue #552)

**Status**: proposed; ratified by the merge of the pull request that carries it (DR-0001, issue #552).
**Rows**: T-08 (and T-06 loaded). T-08 stays 40–80 Ω at VOH/VOL across PVT-FULL. The source-matching rationale in [DR-0004](0004-signalling.md), the target table, and the channel model now gives the correct offsets from 50 Ω (−20 % and +60 %).

## Context

The first 45-corner `klt pex` pin-leg campaign (`layout/pex/records/20261210T210852Z/`, klt 0.10.0, stream `d44ff0ab…`) failed T-08 on the extracted TX driver (`aib_io_tx`) at 3 of 90 (rail, corner) pairs:

| Corner | Pull-up (`t08_rout_up_ohm`): schematic → extracted | Pull-down (`t08_rout_dn_ohm`): schematic → extracted |
|---|---|---|
| `ss/1.080V/125C` | 75.10 → **83.50 Ω** (+8.40 Ω) | 72.75 → **83.41 Ω** (+10.66 Ω) |
| `ss/1.080V/27C` | 72.00 → **80.39 Ω** (+8.39 Ω) | 65.07 → 75.73 Ω (+10.66 Ω) |
| `ff/1.320V/-40C` | 42.86 → 51.26 Ω (+8.40 Ω) | 44.38 → 55.03 Ω (+10.66 Ω) |

No schematic-side value failed. At `ss/1.080V/125C`, the schematic margin below 80 Ω was 4.90 Ω pull-up and 7.25 Ω pull-down; the extracted interconnect consumed it.

The extracted netlist (`extraction.netlist_sha256` `7179e1d4…`) identifies high-resistance output-path metalization in `layout/gen_io_column.py`:

1. **`Mp` (54 fingers), `Mn` (22 fingers), and `Mn1` (10 fingers) M1 drain buses** were drawn at minimum width (0.30 µm), forming high-aspect-ratio comb polygons (`$6` M1 = 42.44 Ω, `$9` M1 = 18.58 Ω, `PAD` M1 on `Mn1` = 9.93 Ω).
2. **`Rsp` and `Rsn` (10 µm wide `rppd` series legs)** had a single `Via1` at the centre of each 9.8 µm tall M1 head, charging each head along its long axis (~2.4 Ω × 4 heads).
3. **`DP`, `DN`, and `PAD` routes** ran on minimum-width 0.30 µm M2/M3 maze-router wires (`DP` M2+M3 = 10.12 Ω, `DN` M2+M3 = 5.66 Ω, `PAD` M2+M3 = 32.24 Ω).

The two lumped-star resistors on each series leg account for most of the measured increase at `ss/1.080V/125C`. On pull-up, `R_6_t0` and `RPAD_t3` sum to 8.37 Ω of the 8.40 Ω increase. On pull-down, `R_9_t0` and `RPAD_t4` sum to 10.59 Ω of the 10.66 Ω increase. The PEX report also flags a model mismatch. The schematic uses `diodevdd_2kv` for `Dp1` and `Dp2`, and the extracted deck uses `dpantenna`. [Pre-redraw data TX PEX report](../../layout/pex/records/20261210T210852Z/aib_io_tx.pex.report.json)

## Decision

1. **Fix the TX output-path metalization in `layout/gen_io_column.py` (`aib_io_tx`, inherited by `aib_io_tx_clk`), leaving `design/*.spice` and both RX cells (`aib_io_rx`, `aib_io_rx_inv`) unchanged:**
   - Widen the M1 horizontal drain bus on `Mp`, `Mn`, and TX `Mn1` from 0.30 µm to 2.30 µm (`drain_extra=2.0` µm into the open routing channel above each device).
   - Add full-height 13-via `Via1` columns (`rows 35..47`) along both M1 heads of `Rsp` and `Rsn`, landed onto vertical M2 straps so current enters across the short axis of each head.
   - Pre-route solid wide M2/M3 buses with multi-via arrays for `DP` (1.9 µm M3 bus from `Mp.D` to `Rsp.L`), `DN` (1.9 µm M3 bus from `Mn.D` to `Rsn.L`), and `PAD` (1.9 µm M2 trunk from the ESD band through `Rsp.R`/`Rsn.R` to `PAD_PLATE`, 1.9 µm M3 horizontal straps joining `Rsp.R`–`Rsn.R` and `Mn1.D`–`Dp1`–`Resd.L`).
2. **Cover the forwarded-clock TX pins (`aib_io_tx_clk`) directly in `layout/pex/`:**
   - Add `aib_io_tx_clk` to `layout/pex/gen_pex_benches.py` and `layout/pex/run_pex.sh` (`PIN_LEGS`) exercising both `CLK` (`PAD`) and `CLKB` (`PAD$1`) on both rails in complementary differential drive (`drv_nl`/`drv_ld` and `drv_nl_b`/`drv_ld_b`).
3. **Regenerate all stream-bound evidence on the new GDS (`sha256:40c21f25…`):**
   - Structural checks (`layout/check_io_column.py`: 49/49 pass), `layout/stats/` (T-22 = 55.0 µm, T-23 = 5500 µm² unchanged), item 2 attestation (`signoff/attest/item2-analog.json`), append-only DRC (`layout/records/20261213T155248Z/drc_analog.json`: clean, 0 violations), ERC (`layout/erc/io_cells.erc-report.json`: clean, 0 findings), column LVS (`layout/lvs/aib_io_column.report.json`: unchanged DR-0031 diode mismatch, 4540 drawn devices), and both 45-corner PVT-FULL batch PEX campaigns (`layout/pex/records/20261213T160125Z/` for pins and `layout/pex/records/20261213T161444Z/` for links).

## Measured results (layout-extracted estimate, klt 0.10.0, stream `40c21f25…`)

On `aib_io_tx` (`extraction.netlist_sha256` `322a8bd2…`), the extracted star resistors on the series legs drop to `R_6_t0` = 0.74 Ω + `RPAD_t2` = 1.59 Ω (+2.33 Ω pull-up) and `R_11_t0` = 1.17 Ω + `RPAD_t5` = 1.84 Ω (+3.01 Ω pull-down). `aib_io_tx_clk` (`b13a338f…`) extracts the same values on both halves (`PAD` and `PAD$1`). `aib_io_rx` (`0637114f…`) is byte-identical to the pre-DR-0040 extraction.

At `ss/1.080V/125C`, the extracted data TX pull-down improved from 83.41 Ω to 75.80 Ω and the pull-up from 83.50 Ω to 77.45 Ω. [Current data TX PEX report](../../layout/pex/records/20261213T160125Z/aib_io_tx.pex.report.json)

| Leg | Measurement | Limit | Pass / Total | Extracted min … max | Binding corner (extracted) |
|---|---|---|---|---|---|
| `aib_io_tx` | `drv_ld.t08_rout_up_ohm` | 40–80 Ω | 45 / 45 | 45.21 … 77.45 Ω | `ss/1.080V/125C` (77.45 Ω; +2.55 Ω margin) |
| `aib_io_tx` | `drv_ld.t08_rout_dn_ohm` | 40–80 Ω | 45 / 45 | 47.43 … 75.80 Ω | `ss/1.080V/125C` (75.80 Ω; +4.20 Ω margin) |
| `aib_io_tx_clk` | `drv_ld.t08_rout_up_ohm` (CLK) | 40–80 Ω | 45 / 45 | 45.21 … 77.45 Ω | `ss/1.080V/125C` (77.45 Ω; +2.55 Ω margin) |
| `aib_io_tx_clk` | `drv_ld.t08_rout_dn_ohm` (CLKB) | 40–80 Ω | 45 / 45 | 47.44 … 75.81 Ω | `ss/1.080V/125C` (75.81 Ω; +4.19 Ω margin) |
| `aib_io_tx_clk` | `drv_ld_b.t08_rout_up_ohm` (CLKB) | 40–80 Ω | 45 / 45 | 45.21 … 77.45 Ω | `ss/1.080V/125C` (77.45 Ω; +2.55 Ω margin) |
| `aib_io_tx_clk` | `drv_ld_b.t08_rout_dn_ohm` (CLK) | 40–80 Ω | 45 / 45 | 47.44 … 75.81 Ω | `ss/1.080V/125C` (75.81 Ω; +4.19 Ω margin) |

All 270 loaded T-08 extracted measurements (90 on `aib_io_tx` and 180 on `aib_io_tx_clk`) and all 270 loaded T-06 measurements pass the project limits across PVT-FULL. T-08 is the project's driver-impedance target for its modeled 50 Ω channel. The loaded T-06 pass is for full-rail CMOS at VDDIO (1.2 V nominal), which requires a receiver compatible with that swing. AIB 1.2 specifies 0.7–0.9 V output swing. [Pin campaign](../../layout/pex/records/20261213T160125Z/) · [DR-0004](0004-signalling.md)

The deterministic link replay passes T-09, T-15, T-16, T-17, T-18, and T-26 at 45/45 corners. The replay omits lateral pad coupling. Statistical skew coverage is tracked in item 6, and layout-dependent column skew is tracked in #541. T-01 keeps its single-corner failure at `mos_ss/1.080V/-40C` (#577). [Link campaign](../../layout/pex/records/20261213T161444Z/) · [Item 6 coverage](../../signoff/README.md#item-6-monte-carlo)

## Alternatives rejected

- **Lowering `XRsp` / `XRsn` in `design/aib_tx_data.spice`.** At `ff/1.320V/-40C`, the schematic pull-up and pull-down are 42.86 Ω and 44.38 Ω, leaving only 2.86 Ω and 4.38 Ω above the 40 Ω minimum. Reducing `XRsp` by the 3.50 Ω needed at the extracted slow/hot corner would already exhaust the schematic pull-up margin. Widening `XMp` or `XMn` lowers on-resistance further and consumes more of that margin. Repairing the routing removes the dominant extracted series resistance while preserving the schematic operating points.
- **Relaxing T-08 above 80 Ω or invoking the 30–120 Ω fallback.** Rejected; spec bounds are not relaxed when a straightforward layout fix meets the ratified target with margin.
- **Switching the extraction model (`--resistance-graph` / `--resistance-network`) without changing the layout.** The curated deck's resistance-graph pass falls back to the legacy model on `DP`, `DN`, and `PAD` (`graph_too_large` / `via_resistance_unknown`), and routing a high-current I/O driver on 0.30 µm minimum-width wires with single vias is a genuine layout defect regardless of extractor model.

## Caveats and effects on other work

- **No item 5 or item 6 re-runs are required.** `design/*.spice` is unchanged, so every item 5 and item 6 netlist closure remains exact (`scripts/ci/check_netlist_closure.py` passes with an empty allowlist).
- **DR-0031 pad redraw (#523).** Both extracted campaigns use the drawn `dpantenna` devices for `Dp1` and `Dp2`. The T-08 improvement is measured on that diode layout. The `diodevdd_2kv` redraw tracked in #523 must preserve the wide TX output-path buses and recheck T-08 on the resulting stream.
- **Supplementary TX capacitance.** After the `PAD` bus redraw, the TX bench with a shared floating substrate reads about 9.9 fF higher (188.0–200.3 fF → 198.0–210.2 fF). The T-24 limit applies to the receiver pin (`aib_io_rx`). Its extraction is bit-identical and the receiver result is tracked in #551.
- **Simulated / extracted estimate, not silicon.** All numbers here are layout-extracted ngspice simulations under klt 0.10.0's lumped-star RC model; no silicon measurement exists.
