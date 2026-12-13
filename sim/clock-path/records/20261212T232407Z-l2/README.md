# clock-path TC L2 wire-bond loopback record 20261212T232407Z-l2 (T-17 / T-04 / T-02 SIM half)

**Simulated (pre-layout).** 45 corners = PVT-FULL (5 MOS `mos_tt`/`mos_ss`/`mos_ff`/`mos_sf`/`mos_fs` × VDDIO 1.08/1.20/1.32 V × −40/27/125 °C). One `klt sim` request on the AWS Spot batch fleet, split into 3 shards of 15 units (`resumed: false` on all 3 shards; job ids `klt-sim-a71f7d25a758`, `klt-sim-75b0401bf097`, `klt-sim-02f6224d6cbd` in `record.json` → `batch_job_ids`). `klt sim` exited 0: 45/45 corners passed, 0 failed, 0 errored.

- **Tools & PDK**: client and runner `klayout-tools==0.10.0` (`klayout 0.30.14`), `ngspice-47` (KLU), IHP SG13G2 Open PDK `v0.3.0` (`cornerMOSlv.lib` + `cornerRES.lib` + `cornerDIO.lib`, OSDI preload `psp103`, `psp103_nqs`, `r3_cmc`, `mosvar`).
- **Cells under test**: current `design/aib_tx_clk.spice` (`aib_tx_clk`), `design/aib_rx_clk.spice` (`aib_rx_clk`, embedding `aib_rx_inv`), `design/aib_rx_data.spice` (`aib_rx_data`), and DR-0034 pad `design/aib_pad_esd.spice` (`diodevdd_2kv` at `XDp1` and `XDp2`, sha256 `415582ef`), with both clock legs (`txpc`/`txpcb`) and the data lane (`txpd`) loaded symmetrically through `link`.
- **Reproduce**: `sim/clock-path/run_clock_path.sh l2` (deck `tb_clock_path_l2.cir`, request `request_l2.json`, stimulus `clock_stim.inc`).

**Claim scope: TC (L2 wire-bond loopback, declared package assumptions). Reported separately from CH and L1 per [`spec/test-configuration.md`](../../../../spec/test-configuration.md); never quoted as a channel claim.**

## Load model and declared package assumptions

- **Declared L2 wire-bond loopback (`tb_clock_path_l2.cir`)**: matches [`sim/channel-eye/tb_tc.cir`](../../../channel-eye/tb_tc.cir) and [`spec/test-configuration.md`](../../../../spec/test-configuration.md) § "L2: wire-bond loopback" ([DR-0009](../../../../spec/decisions/0009-test-configuration-and-loopbacks.md)):
  - **Bond wires**: two 2 nH bond wires in series per loop (`Lw1 = 2n`, `Lw2 = 2n`; 4 nH total series inductance per leg).
  - **Per-pin capacitance**: 0.5 pF pad + package + board stub per pin at both the TX and RX ends (`Cpin1 = 0.5p`, `Cpin2 = 0.5p`).
  - **PDK bond pad**: `sg13g2_bondpad` is an empty placeholder subcircuit in PDK `v0.3.0`, so nothing else is modelled.
  - **Assumption status**: these values are declared placeholders until shuttle packaging data is known.
- **Stimulus & measurement convention**: ideal complementary 50 % 500 MHz forwarded clock (`clock_stim.inc`, 1 Gb/s DDR, period 2000 ps, 100 ps rise/fall ramps). DCD is measured at TX output pad nodes `txpc` (CLK) and `txpcb` (CLKB) relative to `0.5 * v(vdd_tx)` at settled crossing `N = 6` (> 10 ns) as `t17_hi / t17_per - 0.5`, graded against ±0.03 (±3 percentage points).

## T-17 — forwarded-clock duty-cycle distortion at TX pad under L2 load: PASS at 45/45 (0 limit exceedances)

90/90 graded measurements (`t17_dcd_c` and `t17_dcd_cb` across 45 PVT-FULL corners) pass the ±3 % (±3 percentage points) DDR limit with **0 limit exceedances**; the other 180 T-17 readings (`t17_hi_*`, `t17_per_*`) are report-only (`t17_per_c` and `t17_per_cb` equal `2000.000 ps` at every corner, confirming single clean mid-rail crossings despite LC loop loading).

| Quantity | Value | Signed margin vs ±3 pp | Corner / leg |
|---|---|---|---|
| **Overall worst \|DCD\|** | **+2.1566 %** (`+0.0215656`) | **+0.8434 pp** (`+0.0084344`) | `mos_sf` / 1.200 V / 125 °C, **`t17_dcd_c` (CLK)** |
| Matching CLKB at binding corner | +2.1565 % (`+0.0215653`) | +0.8435 pp (`+0.0084347`) | same corner, `t17_dcd_cb` (CLKB) |
| Most negative signed DCD | −0.2891 % (`-0.00289065`) | +2.7109 pp (`+0.02710935`) | `mos_fs` / 1.200 V / 27 °C, `t17_dcd_c` (`-0.00289054` on `t17_dcd_cb`) |
| Max \|CLK − CLKB\| across 45 corners | 4.00e-7 (0.000040 pp) | — | symmetric `aib_tx_clk` legs |
| Binding high time / period | 1043.130 ps / 2000.000 ps | — | `mos_sf` / 1.200 V / 125 °C |

Compared with CH (`−0.414 %`, +2.586 pp margin in `20261205T101615Z`) and L1 (`−0.526 %`, +2.474 pp margin in `20261212T232548Z-l1`), the heavier 0.5 pF-per-pin + 4 nH wire-bond loop shifts the TX-pad DCD strongly positive at `mos_sf` (fast PMOS, slow NMOS) up to **+2.157 %**, consuming 71.9 % of the ±3 % DDR budget while still staying within the limit across all 45 corners under the declared placeholder package values.

### All 45 PVT-FULL corners (CLK and CLKB at TX pad)

| MOS | VDDIO | Temp | `t17_hi_c` (ps) | `t17_per_c` (ps) | `t17_dcd_c` (CLK) | `t17_dcd_cb` (CLKB) | Signed margin vs ±3 pp |
|---|---|---|---|---|---|---|---|
| `mos_tt` | 1.080V | -40C | 1014.930 | 2000.000 | +0.7463% | +0.7463% | +2.2537 pp |
| `mos_tt` | 1.080V | 27C | 1012.600 | 2000.000 | +0.6300% | +0.6300% | +2.3700 pp |
| `mos_tt` | 1.080V | 125C | 1014.750 | 2000.000 | +0.7375% | +0.7375% | +2.2625 pp |
| `mos_tt` | 1.200V | -40C | 1012.150 | 2000.000 | +0.6075% | +0.6075% | +2.3925 pp |
| `mos_tt` | 1.200V | 27C | 1016.590 | 2000.000 | +0.8293% | +0.8293% | +2.1707 pp |
| `mos_tt` | 1.200V | 125C | 1025.940 | 2000.000 | +1.2969% | +1.2969% | +1.7031 pp |
| `mos_tt` | 1.320V | -40C | 1002.290 | 2000.000 | +0.1147% | +0.1147% | +2.8853 pp |
| `mos_tt` | 1.320V | 27C | 1005.380 | 2000.000 | +0.2692% | +0.2692% | +2.7308 pp |
| `mos_tt` | 1.320V | 125C | 1017.600 | 2000.000 | +0.8800% | +0.8800% | +2.1200 pp |
| `mos_ss` | 1.080V | -40C | 1010.540 | 2000.000 | +0.5269% | +0.5269% | +2.4731 pp |
| `mos_ss` | 1.080V | 27C | 1010.830 | 2000.000 | +0.5414% | +0.5414% | +2.4586 pp |
| `mos_ss` | 1.080V | 125C | 1012.650 | 2000.000 | +0.6327% | +0.6327% | +2.3673 pp |
| `mos_ss` | 1.200V | -40C | 1025.350 | 2000.000 | +1.2677% | +1.2677% | +1.7323 pp |
| `mos_ss` | 1.200V | 27C | 1019.680 | 2000.000 | +0.9838% | +0.9838% | +2.0162 pp |
| `mos_ss` | 1.200V | 125C | 1019.830 | 2000.000 | +0.9917% | +0.9917% | +2.0083 pp |
| `mos_ss` | 1.320V | -40C | 1020.510 | 2000.000 | +1.0255% | +1.0255% | +1.9745 pp |
| `mos_ss` | 1.320V | 27C | 1030.270 | 2000.000 | +1.5136% | +1.5137% | +1.4863 pp |
| `mos_ss` | 1.320V | 125C | 1033.410 | 2000.000 | +1.6704% | +1.6704% | +1.3296 pp |
| `mos_ff` | 1.080V | -40C | 1009.090 | 2000.000 | +0.4543% | +0.4543% | +2.5457 pp |
| `mos_ff` | 1.080V | 27C | 1012.400 | 2000.000 | +0.6198% | +0.6198% | +2.3802 pp |
| `mos_ff` | 1.080V | 125C | 1025.100 | 2000.000 | +1.2549% | +1.2549% | +1.7451 pp |
| `mos_ff` | 1.200V | -40C | 995.468 | 2000.000 | -0.2266% | -0.2266% | +2.7734 pp |
| `mos_ff` | 1.200V | 27C | 997.947 | 2000.000 | -0.1026% | -0.1026% | +2.8974 pp |
| `mos_ff` | 1.200V | 125C | 1009.260 | 2000.000 | +0.4630% | +0.4630% | +2.5370 pp |
| `mos_ff` | 1.320V | -40C | 995.025 | 2000.000 | -0.2488% | -0.2488% | +2.7512 pp |
| `mos_ff` | 1.320V | 27C | 997.149 | 2000.000 | -0.1426% | -0.1426% | +2.8574 pp |
| `mos_ff` | 1.320V | 125C | 1002.710 | 2000.000 | +0.1357% | +0.1357% | +2.8643 pp |
| `mos_sf` | 1.080V | -40C | 1029.480 | 2000.000 | +1.4738% | +1.4738% | +1.5262 pp |
| `mos_sf` | 1.080V | 27C | 1027.910 | 2000.000 | +1.3956% | +1.3956% | +1.6044 pp |
| `mos_sf` | 1.080V | 125C | 1027.250 | 2000.000 | +1.3625% | +1.3625% | +1.6375 pp |
| `mos_sf` | 1.200V | -40C | 1032.340 | 2000.000 | +1.6170% | +1.6170% | +1.3830 pp |
| `mos_sf` | 1.200V | 27C | 1038.370 | 2000.000 | +1.9183% | +1.9183% | +1.0817 pp |
| `mos_sf` | 1.200V | 125C | 1043.130 | 2000.000 | +2.1566% | +2.1565% | +0.8434 pp |
| `mos_sf` | 1.320V | -40C | 1004.960 | 2000.000 | +0.2479% | +0.2479% | +2.7521 pp |
| `mos_sf` | 1.320V | 27C | 1012.410 | 2000.000 | +0.6207% | +0.6207% | +2.3793 pp |
| `mos_sf` | 1.320V | 125C | 1036.500 | 2000.000 | +1.8252% | +1.8252% | +1.1748 pp |
| `mos_fs` | 1.080V | -40C | 998.728 | 2000.000 | -0.0636% | -0.0636% | +2.9364 pp |
| `mos_fs` | 1.080V | 27C | 997.732 | 2000.000 | -0.1134% | -0.1134% | +2.8866 pp |
| `mos_fs` | 1.080V | 125C | 1003.200 | 2000.000 | +0.1601% | +0.1601% | +2.8399 pp |
| `mos_fs` | 1.200V | -40C | 998.014 | 2000.000 | -0.0993% | -0.0993% | +2.9007 pp |
| `mos_fs` | 1.200V | 27C | 994.219 | 2000.000 | -0.2891% | -0.2891% | +2.7109 pp |
| `mos_fs` | 1.200V | 125C | 1003.770 | 2000.000 | +0.1885% | +0.1885% | +2.8115 pp |
| `mos_fs` | 1.320V | -40C | 1000.230 | 2000.000 | +0.0114% | +0.0114% | +2.9886 pp |
| `mos_fs` | 1.320V | 27C | 1000.570 | 2000.000 | +0.0283% | +0.0283% | +2.9717 pp |
| `mos_fs` | 1.320V | 125C | 1005.040 | 2000.000 | +0.2520% | +0.2520% | +2.7480 pp |

## T-04 and T-02 (report-only ranges across 45 corners)

- **T-04 (report-only, 225 measurements)**: RX-pin crossing offset −48.24 mV (`mos_ff`/1.320 V/−40 °C) to +27.29 mV (`mos_ss`/1.320 V/125 °C); RX-output crossing offset −391.57 mV (`mos_ff`/1.320 V/−40 °C) to +105.98 mV (`mos_ss`/1.080 V/−40 °C); TX-input to RX-output latency 211.36 ps to 459.13 ps.
- **T-02 (report-only, 180 measurements)**: `t02_dr_cr` 391.83..520.70 ps, `t02_df_cf` −175.14..369.75 ps, `t02_cr_df` 618.43..1184.78 ps, `t02_cf_dr` 469.66..613.65 ps.

## Files

| File | What it is |
|---|---|
| `report.json.gz` | verbatim `klt sim` report (45 corners, klt 0.10.0, ngspice-47, PDK v0.3.0) |
| `rows.json` | per-spec-row roll-up (`sim/harness/row_summary.py`) |
| `record.json` | record fact sheet: verdicts, binding corner, `report_only_ranges`, 3 batch job ids |
| `request.json`, `tb_clock_path_l2.cir`, `clock_stim.inc` | exact inputs run on the batch fleet |
| `klt.stderr` | fleet progress log (S3 bucket name redacted) |
