# clock-path TC L1 on-die RC loopback record 20261212T232548Z-l1 (T-17 / T-04 / T-02 SIM half)

**Simulated (pre-layout).** 225 corners = PVT-FULL (5 MOS `mos_tt`/`mos_ss`/`mos_ff`/`mos_sf`/`mos_fs` × VDDIO 1.08/1.20/1.32 V × −40/27/125 °C) × 5 `(kr_l1, kc_l1)` on-die RC settings: nominal `(1.0, 1.0)` plus all four independent ±20 % build-tolerance box corners `(0.8, 0.8)`, `(0.8, 1.2)`, `(1.2, 0.8)`, and `(1.2, 1.2)`. One `klt sim` request on the AWS Spot batch fleet, split into 15 shards of 15 units (`resumed: false` on all 15 shards; every job id is in `record.json` → `batch_job_ids`). `klt sim` exited 0: 225/225 corners passed, 0 failed, 0 errored.

- **Tools & PDK**: client and runner `klayout-tools==0.10.0` (`klayout 0.30.14`), `ngspice-47` (KLU), IHP SG13G2 Open PDK `v0.3.0` (`cornerMOSlv.lib` + `cornerRES.lib` + `cornerDIO.lib`, OSDI preload `psp103`, `psp103_nqs`, `r3_cmc`, `mosvar`).
- **Cells under test**: current `design/aib_tx_clk.spice` (`aib_tx_clk`), `design/aib_rx_clk.spice` (`aib_rx_clk`, embedding `aib_rx_inv`), `design/aib_rx_data.spice` (`aib_rx_data`), and DR-0034 pad `design/aib_pad_esd.spice` (`diodevdd_2kv` at `XDp1` and `XDp2`, sha256 `415582ef`), with both clock legs (`txpc`/`txpcb`) and the data lane (`txpd`) loaded symmetrically through `link`.
- **Reproduce**: `sim/clock-path/run_clock_path.sh l1` (deck `tb_clock_path_l1.cir`, request `request_l1.json`, stimulus `clock_stim.inc`).

**Claim scope: TC (L1 on-die RC loopback model). Nothing here is a CH claim.** L2 wire-bond loopback is reported separately in [`20261212T232407Z-l2/`](../20261212T232407Z-l2/).

## Load model, assumptions, and relation to silicon L1 observation

- **Declared L1 RC model (`tb_clock_path_l1.cir`)**: `spec/channel/channel_rc.cir` (`chan_rlc`, `len_mm=3`, 5.5 Ω/mm, 0.20 pF/mm) with **inductance removed (`l_mm=0`)** per [DR-0009](../../../../spec/decisions/0009-test-configuration-and-loopbacks.md) "Limits" (L1 reproduces R and C by extraction check and does not reproduce interposer inductance) and **`cfar=0`** so the real far-end `aib_pad_esd` + `aib_rx_clk` cells carry the receiver-pin capacitance without double-counting the channel model's default 0.1 pF. `kr_l1` and `kc_l1` sweep nominal plus all four corners of the independent ±20 % R/C build tolerance (`spec/test-configuration.md` § "L1: on-die loopback").
- **Stimulus & measurement convention**: ideal complementary 50 % 500 MHz forwarded clock (`clock_stim.inc`, 1 Gb/s DDR, period 2000 ps, 100 ps rise/fall ramps), so measured TX-pad DCD is solely what the TX clock path adds under L1 loading. DCD is measured at the TX output pad nodes `txpc` (CLK) and `txpcb` (CLKB) relative to `0.5 * v(vdd_tx)` at settled crossing `N = 6` (> 10 ns) using the existing convention `t17_hi / t17_per - 0.5`, graded against ±0.03 (±3 percentage points).
- **How this TX-pad simulation relates to planned indirect L1 silicon observation**: Per [`spec/test-configuration.md`](../../../../spec/test-configuration.md), nothing in L1 leaves the die and no on-die analog probe exists; on silicon, L1 observes an on-die PRBS error count versus sampling-clock phase, supply, and temperature (a shmoo), so **T-17 is planned to be observed indirectly through DDR shmoo asymmetry** (even-UI vs odd-UI capture window asymmetry). This simulation directly probes `txpc`/`txpcb` and bounds only the TX-output contribution (at most −0.5255 % = −10.51 ps of a 2000 ps period, or 0.0105 UI of half-period asymmetry). By contrast, the end-to-end RX-output DDR separations (`t02_*`, below) show much larger half-period off-centring downstream (driven by `aib_rx_data` rise/fall asymmetry, e.g. `t02_cr_df` up to 1210.8 ps and `t02_df_cf` down to −227.9 ps), so a silicon shmoo asymmetry measurement conflates TX-pad clock DCD with receiver/datapath asymmetry unless separated.
- **Remaining unverified coverage (kept visible in item 5 and item 8 signoff)**:
  1. **Physical L1 route not drawn or extracted (#182)**: `layout/` has no TopMetal2 loopback route yet; real extracted R, C (plus any explicit added capacitor), and TopMetal2 inductance (`l_mm=0` here) are unverified.
  2. **Indirect shmoo-asymmetry observation unverified**: no end-to-end L1 shmoo-asymmetry testbench or silicon shmoo measurement exists yet; this run verifies TX-pad DCD under the declared RC load, not the indirect observability path.
  3. **Pre-layout schematic only**: post-layout extracted link simulation (item 7) remains open.

## T-17 — forwarded-clock duty-cycle distortion at TX pad under L1 load: PASS at 225/225

450/450 graded measurements (`t17_dcd_c` and `t17_dcd_cb` across 225 corners) pass the ±3 % (±3 percentage points) DDR limit of `spec/target-spec.md` T-17; the other 900 T-17 readings (`t17_hi_*`, `t17_per_*`) are report-only (`t17_per_c` and `t17_per_cb` equal `2000.000 ps` at all 225 corners).

| Quantity | Value | Signed margin vs ±3 pp | Corner / leg |
|---|---|---|---|
| **Overall worst \|DCD\|** | **−0.5255 %** (`-0.00525505`) | **+2.4745 pp** (`+0.02474495`) | `mos_sf` / 1.080 V / −40 °C, `kr_l1=1.2, kc_l1=0.8`, **`t17_dcd_c` (CLK)** |
| Matching CLKB at binding corner | −0.5255 % (`-0.00525503`) | +2.4745 pp (`+0.02474497`) | same corner, `t17_dcd_cb` (CLKB) |
| Most positive signed DCD | +0.4350 % (`+0.00434999`) | +2.5650 pp (`+0.02565001`) | `mos_ss` / 1.320 V / 125 °C, `kr_l1=0.8, kc_l1=1.2`, `t17_dcd_c` / `t17_dcd_cb` |
| Max \|CLK − CLKB\| across 225 corners | 4.79e-7 (0.000048 pp) | — | symmetric `aib_tx_clk` legs |
| Binding high time / period | 989.490 ps / 2000.000 ps | — | `mos_sf` / 1.080 V / −40 °C, `kr_l1=1.2, kc_l1=0.8` |

Both extremes land on the **off-diagonal** mixed R/C corners (`kr_l1=1.2, kc_l1=0.8` and `kr_l1=0.8, kc_l1=1.2`), confirming why sweeping all four independent ±20 % box corners matters.

### Per `(kr_l1, kc_l1)` parameter group summary (45 PVT-FULL corners each)

| `kr_l1` | `kc_l1` | Verdict | Binding leg | Binding signed DCD | Signed margin vs ±3 pp | Binding PVT corner |
|---|---|---|---|---|---|---|
| 0.8 | 0.8 | pass (90/90) | `t17_dcd_c` | −0.5205 % (`-0.00520544`) | +2.4795 pp | `mos_sf` / 1.080 V / −40 °C |
| 1.2 | 0.8 | pass (90/90) | `t17_dcd_c` | **−0.5255 %** (`-0.00525505`) | **+2.4745 pp** | `mos_sf` / 1.080 V / −40 °C |
| 1.0 | 1.0 | pass (90/90) | `t17_dcd_c` | −0.4155 % (`-0.00415536`) | +2.5845 pp | `mos_ff` / 1.080 V / −40 °C |
| 0.8 | 1.2 | pass (90/90) | `t17_dcd_c` | +0.4350 % (`+0.00434999`) | +2.5650 pp | `mos_ss` / 1.320 V / 125 °C |
| 1.2 | 1.2 | pass (90/90) | `t17_dcd_c` | +0.4331 % (`+0.00433072`) | +2.5669 pp | `mos_ss` / 1.320 V / 125 °C |

### All 45 PVT-FULL corners across all 5 L1 `(kr_l1, kc_l1)` settings (`CLK / CLKB` signed DCD)

| MOS | VDDIO | Temp | `(0.8, 0.8)` | `(0.8, 1.2)` | `(1.0, 1.0)` | `(1.2, 0.8)` | `(1.2, 1.2)` | Min signed margin |
|---|---|---|---|---|---|---|---|---|
| `mos_tt` | 1.080V | -40C | -0.2391% / -0.2391% | -0.0596% / -0.0596% | -0.1541% / -0.1541% | -0.2419% / -0.2419% | -0.0644% / -0.0644% | +2.7581 pp |
| `mos_tt` | 1.080V | 27C | -0.1354% / -0.1354% | +0.0066% / +0.0066% | -0.0687% / -0.0687% | -0.1360% / -0.1360% | +0.0038% / +0.0038% | +2.8640 pp |
| `mos_tt` | 1.080V | 125C | -0.1090% / -0.1090% | +0.0518% / +0.0518% | -0.0347% / -0.0347% | -0.1076% / -0.1076% | +0.0519% / +0.0519% | +2.8910 pp |
| `mos_tt` | 1.200V | -40C | -0.1338% / -0.1338% | -0.0226% / -0.0226% | -0.0823% / -0.0823% | -0.1351% / -0.1351% | -0.0257% / -0.0257% | +2.8649 pp |
| `mos_tt` | 1.200V | 27C | -0.0506% / -0.0506% | +0.0395% / +0.0395% | -0.0097% / -0.0097% | -0.0497% / -0.0497% | +0.0387% / +0.0387% | +2.9494 pp |
| `mos_tt` | 1.200V | 125C | -0.0142% / -0.0142% | +0.0957% / +0.0957% | +0.0353% / +0.0353% | -0.0118% / -0.0118% | +0.0970% / +0.0970% | +2.9030 pp |
| `mos_tt` | 1.320V | -40C | -0.0853% / -0.0853% | -0.0165% / -0.0165% | -0.0546% / -0.0546% | -0.0850% / -0.0850% | -0.0177% / -0.0177% | +2.9147 pp |
| `mos_tt` | 1.320V | 27C | -0.0079% / -0.0079% | +0.0494% / +0.0494% | +0.0169% / +0.0169% | -0.0061% / -0.0061% | +0.0500% / +0.0500% | +2.9500 pp |
| `mos_tt` | 1.320V | 125C | +0.0411% / +0.0411% | +0.1195% / +0.1195% | +0.0753% / +0.0753% | +0.0440% / +0.0440% | +0.1207% / +0.1207% | +2.8793 pp |
| `mos_ss` | 1.080V | -40C | +0.0236% / +0.0236% | +0.2807% / +0.2807% | +0.1477% / +0.1477% | +0.0186% / +0.0186% | +0.2733% / +0.2733% | +2.7193 pp |
| `mos_ss` | 1.080V | 27C | +0.1297% / +0.1297% | +0.3512% / +0.3512% | +0.2366% / +0.2365% | +0.1263% / +0.1263% | +0.3459% / +0.3459% | +2.6488 pp |
| `mos_ss` | 1.080V | 125C | +0.1206% / +0.1206% | +0.3770% / +0.3770% | +0.2426% / +0.2426% | +0.1189% / +0.1189% | +0.3733% / +0.3733% | +2.6230 pp |
| `mos_ss` | 1.200V | -40C | +0.1086% / +0.1086% | +0.2917% / +0.2917% | +0.1962% / +0.1962% | +0.1054% / +0.1054% | +0.2853% / +0.2853% | +2.7083 pp |
| `mos_ss` | 1.200V | 27C | +0.1998% / +0.1998% | +0.3673% / +0.3673% | +0.2799% / +0.2799% | +0.1982% / +0.1982% | +0.3625% / +0.3625% | +2.6327 pp |
| `mos_ss` | 1.200V | 125C | +0.2227% / +0.2227% | +0.4214% / +0.4214% | +0.3165% / +0.3165% | +0.2223% / +0.2223% | +0.4187% / +0.4187% | +2.5786 pp |
| `mos_ss` | 1.320V | -40C | +0.1330% / +0.1330% | +0.2727% / +0.2727% | +0.1995% / +0.1995% | +0.1314% / +0.1314% | +0.2682% / +0.2682% | +2.7273 pp |
| `mos_ss` | 1.320V | 27C | +0.2227% / +0.2227% | +0.3557% / +0.3557% | +0.2857% / +0.2857% | +0.2217% / +0.2217% | +0.3524% / +0.3524% | +2.6443 pp |
| `mos_ss` | 1.320V | 125C | +0.2746% / +0.2746% | +0.4350% / +0.4350% | +0.3490% / +0.3490% | +0.2744% / +0.2744% | +0.4331% / +0.4331% | +2.5650 pp |
| `mos_ff` | 1.080V | -40C | -0.4721% / -0.4721% | -0.3503% / -0.3503% | -0.4155% / -0.4155% | -0.4726% / -0.4726% | -0.3527% / -0.3527% | +2.5274 pp |
| `mos_ff` | 1.080V | 27C | -0.3918% / -0.3918% | -0.2937% / -0.2937% | -0.3477% / -0.3477% | -0.3901% / -0.3901% | -0.2938% / -0.2938% | +2.6082 pp |
| `mos_ff` | 1.080V | 125C | -0.3512% / -0.3512% | -0.2293% / -0.2293% | -0.2965% / -0.2965% | -0.3483% / -0.3483% | -0.2266% / -0.2266% | +2.6488 pp |
| `mos_ff` | 1.200V | -40C | -0.3676% / -0.3676% | -0.2970% / -0.2970% | -0.3354% / -0.3354% | -0.3667% / -0.3667% | -0.2959% / -0.2959% | +2.6324 pp |
| `mos_ff` | 1.200V | 27C | -0.3021% / -0.3021% | -0.2442% / -0.2442% | -0.2780% / -0.2780% | -0.2994% / -0.2994% | -0.2422% / -0.2422% | +2.6979 pp |
| `mos_ff` | 1.200V | 125C | -0.2623% / -0.2623% | -0.1791% / -0.1791% | -0.2251% / -0.2251% | -0.2578% / -0.2578% | -0.1746% / -0.1746% | +2.7377 pp |
| `mos_ff` | 1.320V | -40C | -0.3037% / -0.3037% | -0.2661% / -0.2661% | -0.2880% / -0.2880% | -0.3006% / -0.3006% | -0.2633% / -0.2633% | +2.6963 pp |
| `mos_ff` | 1.320V | 27C | -0.2444% / -0.2444% | -0.2117% / -0.2117% | -0.2314% / -0.2314% | -0.2399% / -0.2399% | -0.2078% / -0.2078% | +2.7556 pp |
| `mos_ff` | 1.320V | 125C | -0.2009% / -0.2009% | -0.1402% / -0.1402% | -0.1746% / -0.1746% | -0.1952% / -0.1952% | -0.1348% / -0.1348% | +2.7991 pp |
| `mos_sf` | 1.080V | -40C | -0.5205% / -0.5205% | -0.1599% / -0.1599% | -0.3480% / -0.3480% | -0.5255% / -0.5255% | -0.1682% / -0.1682% | +2.4745 pp |
| `mos_sf` | 1.080V | 27C | -0.3801% / -0.3801% | -0.0492% / -0.0492% | -0.2225% / -0.2225% | -0.3834% / -0.3834% | -0.0547% / -0.0547% | +2.6166 pp |
| `mos_sf` | 1.080V | 125C | -0.2981% / -0.2981% | +0.0525% / +0.0525% | -0.1322% / -0.1322% | -0.2990% / -0.2990% | +0.0498% / +0.0497% | +2.7010 pp |
| `mos_sf` | 1.200V | -40C | -0.3299% / -0.3299% | -0.0891% / -0.0891% | -0.2162% / -0.2162% | -0.3319% / -0.3319% | -0.0950% / -0.0950% | +2.6681 pp |
| `mos_sf` | 1.200V | 27C | -0.2258% / -0.2258% | +0.0058% / +0.0058% | -0.1160% / -0.1160% | -0.2270% / -0.2270% | +0.0021% / +0.0021% | +2.7730 pp |
| `mos_sf` | 1.200V | 125C | -0.1573% / -0.1573% | +0.1025% / +0.1025% | -0.0347% / -0.0347% | -0.1567% / -0.1567% | +0.1013% / +0.1013% | +2.8427 pp |
| `mos_sf` | 1.320V | -40C | -0.2326% / -0.2326% | -0.0613% / -0.0613% | -0.1525% / -0.1525% | -0.2333% / -0.2333% | -0.0652% / -0.0652% | +2.7667 pp |
| `mos_sf` | 1.320V | 27C | -0.1422% / -0.1422% | +0.0301% / +0.0301% | -0.0611% / -0.0611% | -0.1428% / -0.1428% | +0.0281% / +0.0281% | +2.8572 pp |
| `mos_sf` | 1.320V | 125C | -0.0727% / -0.0727% | +0.1307% / +0.1307% | +0.0215% / +0.0215% | -0.0713% / -0.0713% | +0.1296% / +0.1296% | +2.8693 pp |
| `mos_fs` | 1.080V | -40C | +0.0231% / +0.0231% | +0.0286% / +0.0286% | +0.0242% / +0.0242% | +0.0218% / +0.0218% | +0.0263% / +0.0263% | +2.9714 pp |
| `mos_fs` | 1.080V | 27C | +0.0786% / +0.0786% | +0.0468% / +0.0468% | +0.0611% / +0.0611% | +0.0791% / +0.0791% | +0.0467% / +0.0467% | +2.9209 pp |
| `mos_fs` | 1.080V | 125C | +0.0491% / +0.0491% | +0.0421% / +0.0421% | +0.0420% / +0.0420% | +0.0519% / +0.0519% | +0.0443% / +0.0443% | +2.9481 pp |
| `mos_fs` | 1.200V | -40C | +0.0368% / +0.0368% | +0.0321% / +0.0321% | +0.0334% / +0.0334% | +0.0376% / +0.0376% | +0.0316% / +0.0316% | +2.9624 pp |
| `mos_fs` | 1.200V | 27C | +0.0937% / +0.0937% | +0.0613% / +0.0613% | +0.0747% / +0.0747% | +0.0952% / +0.0952% | +0.0628% / +0.0628% | +2.9048 pp |
| `mos_fs` | 1.200V | 125C | +0.0987% / +0.0987% | +0.0841% / +0.0841% | +0.0881% / +0.0881% | +0.1024% / +0.1024% | +0.0868% / +0.0868% | +2.8976 pp |
| `mos_fs` | 1.320V | -40C | +0.0354% / +0.0354% | +0.0203% / +0.0203% | +0.0266% / +0.0266% | +0.0374% / +0.0374% | +0.0212% / +0.0212% | +2.9626 pp |
| `mos_fs` | 1.320V | 27C | +0.0965% / +0.0965% | +0.0614% / +0.0614% | +0.0776% / +0.0776% | +0.1001% / +0.1001% | +0.0640% / +0.0640% | +2.8999 pp |
| `mos_fs` | 1.320V | 125C | +0.1277% / +0.1277% | +0.1068% / +0.1068% | +0.1133% / +0.1133% | +0.1318% / +0.1318% | +0.1110% / +0.1110% | +2.8682 pp |

## T-04 and T-02 (report-only ranges across 225 corners)

- **T-04 (report-only, 1125 measurements)**: RX-pin crossing offset −42.15 mV (`mos_ff`/1.320 V/−40 °C, `kr=0.8/kc=0.8`) to +31.19 mV (`mos_ss`/1.320 V/125 °C, `kr=0.8/kc=1.2`); RX-output crossing offset −459.14 mV to −75.87 mV; TX-input to RX-output latency 171.05 ps to 423.20 ps.
- **T-02 (report-only, 900 measurements)**: `t02_dr_cr` 397.47..507.11 ps, `t02_df_cf` −227.95..377.75 ps, `t02_cr_df` 607.75..1210.82 ps, `t02_cf_dr` 506.79..610.14 ps.

## Files

| File | What it is |
|---|---|
| `report.json.gz` | verbatim `klt sim` report (225 corners, klt 0.10.0, ngspice-47, PDK v0.3.0) |
| `rows.json` | per-spec-row roll-up (`sim/harness/row_summary.py`) including per-`param_groups` summaries |
| `record.json` | record fact sheet: verdicts, binding corners, `param_groups`, `report_only_ranges`, 15 batch job ids |
| `request.json`, `tb_clock_path_l1.cir`, `clock_stim.inc` | exact inputs run on the batch fleet |
| `klt.stderr` | fleet progress log (S3 bucket name redacted) |
