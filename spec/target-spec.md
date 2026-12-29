# Target specification

Ratified by the merge of the pull request that closes issue #2 (see
[`README.md`](README.md) and [DR-0001](decisions/0001-spec-structure-and-ratification.md)).
Scope tags, verification codes and reference pins are defined in
[`README.md`](README.md). **No conformance claim is made.** "AIB 1.2" below is the
public AIB Gen1 revision pinned in `README.md`; a citation names the section a
number or requirement was read from. Where a row says *not defined by AIB 1.2*,
the value is this repo's own choice and the reason is given.

**1 UI** is the minimum interval between data changes on a wire (AIB 1.2 §4.1,
bullet list under Table 17). For DDR it is half a clock period: 1 Gb/s per wire
is a 500 MHz forwarded clock and a 1000 ps UI. Rows given in UI scale with the
rate; absolute values are in the "at 1 Gb/s" column.

## PVT-FULL: the corner set every recorded analog result carries

| Axis | Values | Source |
|---|---|---|
| MOS process | `mos_tt`, `mos_ss`, `mos_ff`, `mos_sf`, `mos_fs` | the corner names in PDK `libs.tech/ngspice/models/cornerMOSlv.lib` (PSP103, thin-oxide devices) |
| I/O supply (VDDIO) | 1.08 V, 1.20 V, 1.32 V (nominal 1.2 V ±10 %) | PDK-io liberty corner files `sg13g2_io_{slow_1p08V,typ_1p2V,fast_1p32V}_*`; see DR-0012 for what is and is not stated in the PDK docs |
| Temperature | −40 °C, 27 °C, 125 °C | the issue proposes −40 … +125 °C; PDK-io liberty corners are at −40, 25 and 125 °C |

**Worst-case pairs** for timing rows: slow = `mos_ss` / 1.08 V / 125 °C; fast =
`mos_ff` / 1.32 V / −40 °C. Skew-class rows also need `mos_sf` and `mos_fs`
(unmatched N/P speed moves the duty cycle and the driver edge asymmetry). A full
grid is 5 × 3 × 3 = 45 corners and goes to `klt sim` as one multi-corner
request (batch fleet; never a hand-run loop).

Rows marked **STAT** are statistical: they need `SIM-MC` (mismatch and process
Monte Carlo) because #3 item 6 depends on whether the tail meets the row. They
are reported as mean, sigma and the tail used, not as a single corner value.

## Table 1: rate, channel, signalling

| ID | Parameter | Target | Fallback | Stretch | Verification | PVT | AIB 1.2 basis | Scope |
|---|---|---|---|---|---|---|---|---|
| T-01 | Rate per wire (DDR) | **1 Gb/s per wire** (500 MHz forwarded clock; UI 1000 ps) | 500 Mb/s (250 MHz; UI 2000 ps) | **2 Gb/s per wire** (1 GHz; UI 500 ps): a stretch goal, not a recorded result | `SIM`: eye at far-end RX over the channel model meets T-14 at the rate; `MEAS` (TC) later | PVT-FULL | §1.3.1.2, Table 2: AIB 1.2 sets a *minimum* operating data rate of no more than 2 Gb/s for the DDR configuration and no maximum; it does not define 1 Gb/s as a rate. The target and fallback are this repo's choice (DR-0002) | CH + TC (BOTH) |
| T-02 | Data exchange format | DDR (data on both clock edges); SDR path present as a test mode | DDR only | — | `RTL` for the format; no `SIM` leg. The DDR timing is graded by T-16, T-19 and T-20, which carry the numbers, and the clock-path `t02_*` edge-separation measurements are reported inputs to those rows (DR-0022, DR-0026) | PVT-FULL | §2.1.3.1–2.1.3.2, Figures 16–17 | BOTH |
| T-03 | Data wires per direction (N) | 20 TX + 20 RX (one balanced channel) | 8 + 8 (below the AIB 1.2 channel minimum; a test-vehicle size only) | 40 + 40 | `LAYOUT`, `RTL` | n/a (structural) | §1.3.4.1 Table 4: balanced channels at ≤ 55 µm bump pitch carry 20–80 data signals per direction in steps of 20 | CH (the channel) ; TC covers whatever subset the shuttle seat holds (DR-0003) |
| T-04 | Forwarded clock | one forwarded clock per direction, **quasi-differential** (clk + clkb pair, both driven and received) | single-ended clock + on-die complement at the RX | — | `NETLIST` for the arrangement (both wires driven and received, converted to single-ended at the RX; connectivity of the clock-path netlists, `sim/clock-path/check_clk_pair.py`, DR-0027); no `SIM` leg. The clk/clkb crossing-level measurements over PVT-FULL are **reported evidence only**: AIB 1.2 states no crossing requirement, and every consequence of a displaced crossing is graded by T-17, T-16, T-06, T-09 and T-18 (DR-0022, DR-0026) | PVT-FULL | §2.1.6.3, Figures 20–21 | BOTH |
| T-05 | Spare wires and redundancy | 2 spare wires per direction (4 per 20 TX + 20 RX channel); shift redundancy: both spares at one end of each direction's 20 wires; a faulty wire reroutes two positions toward them in both chiplets; one fault per direction repairable (DR-0016) | none (no spares) | — | `RTL` (mux function, all single-fault positions, 20 cases per direction, 40 total, DR-0016). **The remap sits ahead of the TX input register** (DR-0024): `tx_remap` on each of the `d0` and `d1` buses, feeding the slice inputs in the half-rate domain, *not* a gate on the serialized wire. The input register re-times it, so the remap's **in-lane added delay at the TX output is zero by construction**, for the common term and for the select-dependent one alike: this row contributes no data-to-clock offset to T-20 and no repair-state skew to T-13. The remap's delay becomes setup time on the datapath path into that register, at 500 MHz, where synthesis and P&R grade it (item 7 / digital). There is **no `SIM` leg** (DR-0028). The PVT-FULL measurements of the *rejected* in-lane placement — `sim/redundancy-mux/` — are DR-0024's evidence and are reported, never graded (DR-0023, DR-0024): one minimum-strength in-lane stage costs up to 0.184 UI of common added delay at 1 Gb/s and a sized stage does not bring that near the 7.5 ps the timing budget has spare, while the select-dependent term is 0.289 ps worst case. No bound of T-13, T-19 or T-20 changes on this row's account | PVT-FULL for the delay; n/a for the function | §3.3.1, Figures 43–44; §3.3.1.1 neighbor-cell capability. **Deviates**: §3.3.1 gives two spares per channel shared by both directions; this repo carries two per direction, four per channel, to keep each direction's column self-contained (DR-0016) | CH for the repair claim; **TC covers the mux function only** (no assembly exists to produce an open or short; DR-0003) |
| T-06 | Signal levels | full-rail CMOS at VDDIO: VOH ≥ VDDIO − 0.1 V at DC, VOL ≤ 0.1 V (thin-oxide devices only; no 3.3 V devices in the data path) | — | reduced swing below VDDIO | `SIM` | PVT-FULL | **Deviates**: §4.1 Table 17 specifies a 0.7–0.9 V output swing; this repo signals at the full VDDIO swing (1.2 V nominal) because the reduced-swing baseline was rejected for the 1 Gb/s target (DR-0004) | BOTH |
| T-07 | Termination | none (unterminated, point-to-point) | — | — | `SIM` | PVT-FULL | §1.3.4 context; the AIB 1.2 signalling is unterminated (no termination parameter exists in Table 17) | BOTH |
| T-08 | Driver output impedance | 40 Ω to 80 Ω at VOH/VOL operating points, all PVT-FULL | 30 Ω to 120 Ω | 40–60 Ω | `SIM` (DC I–V of driver at both rails) | PVT-FULL | Project source-matching target for the modeled 50 Ω channel (−20 % to +60 % relative to Z0). AIB 1.2 leaves driver resistance unspecified. See DR-0004 and channel-model.md §Derived quantities. | BOTH |
| T-09 | Overshoot / undershoot at the receiver pin | ≤ 0.25 × VOS peak (0.3 V at VOS = 1.2 V) and ≤ 0.4 ns above that level, both polarities | ≤ 0.35 × VOS | — | `SIM` over the channel model (CH); `SIM` over the loopbacks (TC) | PVT-FULL | §4.2 Table 18: VOA = 0.25·VOS, TOD ≤ 0.4 ns (same for under-shoot). Applied with this repo's own VOS (T-06), not AIB 1.2's | CH and TC, each in its own setup. **TC is expected to fail the CH limit** with a wire-bond loopback; that is a documented property of that configuration, not a spec relaxation (test-configuration.md) |
| T-10 | Receiver threshold | VDDIO/2 within ±60 mV (±5 % of VDDIO at 1.2 V; arithmetic) at all PVT-FULL corners **including 3σ mismatch** | ±80 mV | — | `SIM-MC` | PVT-FULL | not defined by AIB 1.2. The AIB 1.2 eye-height mask is ±90 mV around the midpoint (§4.1 Table 17, VEH); the 3σ threshold offset must lie inside the ±90 mV eye with margin (±60 mV target leaves 30 mV; ±80 mV fallback leaves 10 mV) | BOTH. **STAT** |
| T-11 | Receiver hysteresis | none by design; if added, ≤ 60 mV (below the ±90 mV VEH) | ≤ 90 mV | — | `SIM` | PVT-FULL | not defined by AIB 1.2; bound derived from VEH (§4.1 Table 17) | BOTH |

**T-01, recorded simulation context (CH).** The target is **1 Gb/s per wire** and
**2 Gb/s per wire** is a stretch goal, not a recorded result. At 1 Gb/s per wire, over the
modeled channel only, the corrected channel-eye spread record
`sim/channel-eye/records/20261205T111232Z-ch-spread/` counts **57 DOUT transitions on each
lane at all 180 corners** (PVT-FULL at each of the four `kr` / `kc` pairs of the ±20 % R/C
spread of CH-3MM-RC, T-12; declared 100 fF far-end load), 360 of 360 counts passing. That
result is **simulated and pre-layout**: an edge count at the rate, not a BER, not the test
configuration (TC) and not silicon.

## Table 2: channel, timing, I/O cell

| ID | Parameter | Target | Fallback | Stretch | Verification | PVT | AIB 1.2 basis | Scope |
|---|---|---|---|---|---|---|---|---|
| T-12 | Channel model | **CH-3MM-RC**: 3 mm line, R = 5.5 Ω/mm, C = 0.20 pF/mm, L = 0.5 nH/mm, far-end load 0.1 pF, defined in [`channel-model.md`](channel-model.md) and `channel/channel_rc.cir` | **CH-1MM**: 1 mm (same per-mm values) | **CH-5MM**: 5 mm | `SIM` | PVT-FULL, plus channel R/C ±20 % (DR-0005) | not defined by AIB 1.2 (its Table 17 has a "Trace" column of eye width only; §1.3.2 gives no trace model) | **CH only.** No test uses it as silicon |
| T-13 | Data-to-data skew, TX output (UI at near-side output) | ≤ 0.04 UI (40 ps at 1 Gb/s) | ≤ 0.08 UI | ≤ 0.04 UI (20 ps at 2 Gb/s) | `SIM-MC` over PVT-FULL; `PEX` after layout | PVT-FULL incl. `mos_sf`, `mos_fs` | §2.1.3.3 Table 7 (tDS 0.04 UI near-side output) | BOTH. **STAT** ([DR-0019](decisions/0019-skew-definition-for-14-sigma-peak-to-peak.md)) |
| T-14 | Data-to-clock skew, TX output | ≤ 0.02 UI (20 ps at 1 Gb/s) | ≤ 0.04 UI | ≤ 0.02 UI (10 ps at 2 Gb/s) | `SIM-MC`; `PEX` | PVT-FULL incl. `mos_sf`, `mos_fs` | §2.1.3.3 Table 7 (tDCS 0.02 UI) | BOTH. **STAT** ([DR-0019](decisions/0019-skew-definition-for-14-sigma-peak-to-peak.md)) |
| T-15 | Data-to-data skew, RX input (after the channel) | ≤ 0.06 UI (60 ps at 1 Gb/s) | ≤ 0.12 UI | ≤ 0.06 UI | `SIM` over the channel model; `SIM-MC` for the array | PVT-FULL | AIB 1.2 §2.1.3.3 Table 7 and AIB 2.0 Table 9, Gen1 (tDS 0.06 UI far-side input). Standards benchmark only. No named-part measurement is cited. | CH (the channel adds skew); the TC value is reported separately and is not the channel's. **STAT** ([DR-0019](decisions/0019-skew-definition-for-14-sigma-peak-to-peak.md)) |
| T-16 | Data-to-clock skew, RX input | ≤ 0.03 UI (30 ps at 1 Gb/s) | ≤ 0.06 UI | ≤ 0.03 UI | `SIM` over the channel model; `SIM-MC` | PVT-FULL | AIB 1.2 §2.1.3.3 Table 7 and AIB 2.0 Table 9, Gen1 (tDCS 0.03 UI far-side input). Standards benchmark only. No named-part measurement is cited. | CH. **STAT** ([DR-0019](decisions/0019-skew-definition-for-14-sigma-peak-to-peak.md)) |
| T-17 | Forwarded-clock duty-cycle distortion at TX output | ±3 % (DDR) | ±5 % | ±3 % | `SIM` | PVT-FULL incl. `mos_sf`, `mos_fs` | §2.1.6.5 Table 8 (tFDCD: DDR ±3 %, SDR ±10 %) | BOTH |
| T-18 | Eye at the far-end RX input (width) | ≥ 0.40 UI valid window, ≥ ±90 mV eye height around VDDIO/2 | ≥ 0.30 UI | ≥ 0.40 UI | `SIM` (eye over PRBS-7 at the rate, channel model) | PVT-FULL | §4.1 Table 17 (tEW far end 0.40 UI; VEH ±90 mV). The AIB 1.2 near-end width (0.56 UI) and trace consumption (0.1 UI) are reported alongside | CH |
| T-19 | Receiver capture window (setup + hold aperture) **referred to the RX pin**, including mismatch | ≤ 0.15 UI (150 ps at 1 Gb/s) | ≤ 0.25 UI | ≤ 0.15 UI (75 ps at 2 Gb/s) | `SIM-MC` of the capture flop/latch with the data and clock input paths including pad protection, **driven and reported at the external RX pins** for both data polarities on both clock edges (DR-0021) | PVT-FULL | AIB 1.2 defines the eye at the pin. DR-0006 allocates the capture aperture in §Timing budget. No public AIB-part aperture is cited. **Reference node**: the RX pin (`rxa`, `rxc`/`rxcb`), the node T-16 and T-18 are graded at, so the input stage is inside the aperture and no node between the last pin-referred row and the capture flop is uncharged — DR-0021 | BOTH. **STAT** |
| T-20 | Sampling-margin budget (full symmetric DDR window about one placed phase) | ≥ 0.10 UI (100 ps at 1 Gb/s) at every PVT-FULL corner | ≥ 0.05 UI | ≥ 0.10 UI | `ANALYSIS` of RX-pin data and clock crossings with T-19 and T-21 timing (see §Timing budget). `SIM` end-to-end confirms | PVT-FULL | not defined by AIB 1.2 (derived; §Timing budget) | CH for the claim; TC value reported separately |
| T-21 | Forwarded-clock alignment (RX sampling-clock placement) | step ≤ 1/8 UI (125 ps at 1 Gb/s, i.e. 16 steps per clock period); worst-case placement error (half a step plus phase-spacing error) ≤ 0.0625 UI; range ≥ one forwarded-clock period (2 ns at 1 Gb/s); lock ≤ 10 µs; DLL-added jitter ≤ 0.03 UI peak-to-peak | step ≤ 1/4 UI (8 steps per period); placement error ≤ 0.125 UI; jitter ≤ 0.05 UI p-p | step ≤ 1/16 UI | `SIM` of the interface contract (dll-interface.md); compared against the sibling | PVT-FULL | §2.1.6.7 (optional DLL phase selection), §3.2.3 (calibration, which an absent DLL shall still perform as if present); step, range, lock and jitter values are *not defined by AIB 1.2* (DR-0011) | BOTH |
| T-22 | I/O cell pitch | 55 µm | 80 µm | 40 µm | `LAYOUT` (`klt` bounding box of the unit cell and its abutment) | n/a (geometric) | §1.3.4.1 Table 4 and §4.1 note: ≤ 55 µm bump pitch is the low-density class AIB 1.2 sizes its timing against. Floor from PDK-lay Pad.aR + Pad.bR = 38.4 µm; the PDK's own I/O cells are 80 µm wide (PDK-io LEF) | BOTH (the same cell is in both) |
| T-23 | Area per wire (**simulated / pre-layout estimate**; replaced by the extracted-layout figure when layout exists) | ≤ 5500 µm² per data wire, I/O cell only (55 µm × 100 µm) | ≤ 14400 µm² (80 µm × 180 µm, the PDK I/O cell footprint) | ≤ 3200 µm² (40 µm × 80 µm) | `ANALYSIS` now; `LAYOUT` (`klt stats`) when the cell exists | n/a (geometric) | not defined by AIB 1.2. Depth chosen so a 20-wire column is 20 × 55 µm = 1.1 mm long | BOTH |
| T-24 | Pad plus ESD capacitance seen by the pin (total at the receiver pin, excluding the channel) | ≤ 100 fF | ≤ 200 fF | ≤ 50 fF | `SIM` (extracted-capacitance estimate now; `PEX` after layout) | PVT-FULL (capacitance is bias dependent) | AIB 1.2 §4.1 states a 0.5 fF near-end microbump load for its own timing, which excludes the ESD device; no PDK bond-pad model exists (PDK-esd `bondpad` is an empty placeholder subcircuit); DR-0008 | BOTH (CH uses the value inside the far-end load, T-12) |
| T-25 | ESD protection target | **Proposed target equals AIB 1.2 Table 19 at 55 µm pitch: CDM ≥ 70 V and 0.5 A discharge current**; a *human-body-model class* is not specified (AIB 1.2 does not define one) | the PDK's own `sg13g2_io` pad cells at 80 µm pitch (T-22 fallback), protection level as the PDK's ESD documents state; those documents are not in PDK `v0.3.0` `libs.doc` (DR-0008) | CDM ≥ 70 V at ≤ 40 µm pitch | `LAYOUT` (clamp + diode area and current-path width by `klt`), `SIM` (diode/clamp transient at the 0.5 A pulse), `MEAS` (none planned; no ESD tester access is in scope) | n/a | §4.3 Table 19 | BOTH for the cell. Which pads of the shuttle part face the package, and so need more than this level, is decided in DR-0008 |
| T-26 | Energy per bit, TX + RX (**simulated**) | ≤ 1 pJ/bit | ≤ 2 pJ/bit | ≤ 0.5 pJ/bit (not reachable at full swing on `CH-3MM-RC`: DR-0004) | `SIM`: integrated supply energy of the full channel (TX, channel model, RX, clock share) over PRBS-7 at the rate, divided by bits delivered | PVT-FULL; reported at tt/1.2 V/27 °C as the headline and at the worst-case supply corner | not defined by AIB 1.2 | CH (the channel capacitance sets it). The TC figure with bond-pad loads is a different, larger number and is reported separately; it is not a channel claim. **Simulated; no measurement exists** |
| T-27 | Latency, sequential part (TX input register to RX output register) | TX ≤ 1.5 clock cycles (3 UI) and RX ≤ 1.5 clock cycles (3 UI), sequential delay only | — | — | `RTL` (cycle accounting) | n/a | §2.1.7 Table 9: the DDR-capable (Plus) configuration allows 1.5 clock cycles (3 UI) each way, the base SDR configuration 1 cycle (1 UI); analog delays are excluded | BOTH |
| T-28 | Tristate and weak pulls on every pin | tristate on all outputs; selectable weak pull-up / pull-down / none, 10–20 kΩ equivalent | tristate only | — | `SIM` (leakage, pull strength), `RTL` (control) | PVT-FULL | §§2.1.4, 2.1.5. A released pad with both pulls off needs an external driver or bias for a defined receiver level ([DR-0032](decisions/0032-per-group-output-enable.md)). Otherwise select one pull when a defined idle level is required: one `pull_sel` per wire group, weak pull-down at power-up and through reset, reaching every TX pin of the drawn column and no RX pin ([DR-0036](decisions/0036-weak-pull-selection.md)). | BOTH |
| T-29 | Test and loopback modes | on-die loopback L1 and wire-bond loopback L2 as defined in test-configuration.md; both selectable per wire group | L1 only | — | `RTL`, `SIM` | PVT-FULL | not defined by AIB 1.2 (it has JTAG-style test provisions in §5 that this repo does not adopt; the issue's scope is loopback). On the drawn column, releasing a group's data drivers also releases its forwarded CLK and CLKB ([DR-0032](decisions/0032-per-group-output-enable.md)). | TC |
| T-30 | Signoff | DRC + LVS clean with the I/O column included, post-layout re-verified | — | — | `LAYOUT` (`klt drc`, `klt lvs`, `klt signoff`), `PEX` | n/a | not defined by AIB 1.2 | BOTH |

## Timing budget (the basis of T-20)

Everything in UI of the 1 Gb/s target (1 UI = 1000 ps). T-18 requires a 0.40 UI
far-end voltage-mask window (AIB 1.2 §4.1 Table 17, tEW far end). Under
proposed DR-0021, T-20 grades twice the smaller clearance from the
placed sampling phase to either edge of the common jitter-adjusted interval
(zero if the phase falls outside). The following planning case uses T-18's
width as an allocation and assumes the receiver interval centres coincide
before pin skew.

| Contribution to symmetric window at 1 Gb/s | UI | ps | Source |
|---|---:|---:|---|
| Far-end pin-eye allocation | 0.400 | 400 | T-18 |
| − RX-pin capture aperture | 0.150 | 150 | T-19 |
| − additional pin skew (opposite ±0.030 UI offsets) | 0.060 | 60 | T-16 |
| − forwarded-clock and DLL jitter, peak-to-peak | 0.050 | 50 | T-21 and clock path |
| Common width before placement | 0.140 | 140 | 0.070 UI clearance per side at midpoint |
| − width consumed by signed placement error | 0.125 | 125 | 2 × 0.0625 UI, half a step plus phase-spacing error per side |
| **Symmetric width about the placed phase** | **0.015** | **15** | **T-20 requires ≥ 0.10 UI** |

At the placement limit the nearer edge is 0.0075 UI away. Even at zero
additional pin skew the symmetric width is only 0.075 UI. At these
allocations the allowable skew cost for closure would be ≤ −0.025 UI.
Recovering 0.025 UI elsewhere is necessary even with zero skew, and
recovering 0.085 UI is necessary with the full 0.060 UI skew charge.
DR-0006's original 0.1075 UI figure charged 0.030 UI skew and one
0.0625 UI placement term.

For T-20, one DLL delay applies to both received clock edges. For each
lane and received bit, use the opening and closing data crossings at half
the local RX VDDIO as `O_i` and `Q_i`. Take the associated observed,
unshifted RX differential clock crossing `t_i` from the same waveform and
bit context. From the resolved T-19 brackets referred to those mid-rail
crossings, take the signed setup and hold upper bounds at the characterized
tap. Add the tap's common delay `p0` to setup and subtract it from hold
to obtain `s_i` and `h_i` in the unshifted clock coordinate. Intersect the allowed
delays `[O_i + s_i − t_i, Q_i − h_i − t_i]` at the
same corner. If the data endpoints are already relative to that clock
crossing, apply setup and hold directly. This counts T-16 skew and clock
duty distortion once. Equivalently, retain the tap-referred requirements
and compare the selected delay relative to that tap (`p − p0`).

Grade the T-18 voltage mask separately. Its folded window minima lack
per-bit crossing times. If using mask crossings from the waveform for
T-20, first refer setup and hold to those crossings using DR-0021.

A receiver delay common to both data polarities of **one lane** shifts both
its endpoints while preserving its T-19 aperture and T-16 pin skew. Only a
shift common to **all lanes and edges** can be absorbed by moving one phase.
The scalar row limits alone do not establish a positive common window.
[DR-0021, decision 6](decisions/0021-t19-reference-node.md#6-timing-allocations-and-verification)

At the fallback rate 1 UI is 2000 ps. Evaluate the common window with the
fallback row limits and compare it to the 0.05 UI requirement. The 2 Gb/s
stretch halves the absolute values and is not shown to close on these allocations
(a 75 ps aperture and a 31 ps step are both demanding on this node); that is why
the stretch must not drive the architecture (CLAUDE.md, DR-0002).

The jitter allocation is peak-to-peak at 14 σ (≈ 1e-12 tail); 0.03 UI of it is
the DLL's (dll-interface.md), i.e. about 2.1 ps rms at 1 Gb/s.

T-18's eye, T-16's skew and T-19's capture aperture share the **RX pins** as
their reference. For T-19, refer the flop's setup and hold back through the
data and clock paths. One T-21 phase must satisfy both data polarities on both
clock edges, so the pin aperture is the largest setup requirement plus the
largest hold requirement across the four pairings. DR-0021 gives the bounds
using separate rising and falling delays for each path.
Grade capture by the deadline of the next rising output-register transfer
(nominally two UI after the rising sample and one UI after the falling
sample). Use the observed transfer clock and its setup/hold requirements,
the valid logic levels and the stable interval in DR-0021 decision 5.
[DR-0021, decision 2](decisions/0021-t19-reference-node.md#2-one-sampling-phase-must-satisfy-both-data-polarities-and-both-clock-edges)

**The November 23 D-pin record retains its archived fail verdict.** On the
pre-DR-0042 receiver (#398, `4b73f7c`), 405 of 900 draws across 24 corners
captured at the first hold offset (−400 ps). Every reported value above
150 ps (151 draws, maximum 541.2365 ps) and every draw in the eight
above-limit corner means lacked a preceding failing hold offset. The
remaining 495 draws had a maximum of 32.8338 ps. A physical violation
requires a bracketed sweep. The bench drove the flop clock directly.
[DR-0042](decisions/0042-t01-receiver-change.md) subsequently added a PMOS
pair to the data receiver. The December 28 re-run (#591) on that cell
recorded a D-pin pass, 66.11 ps worst, 0/900 over 150 ps, pooled σ-to-spec
10.63. Item 8 retains both records as supporting evidence and grades
current T-19 **not-yet-measured**. The re-run uses the same ideal clock and
stimulus nodes downstream of pad protection. #190 studies sizing. #670 carries
the full pin-referred campaign, including falling-edge capture and TC, with
declared data and clock slew, swing and common mode and a bracketed sweep
through the pad networks.
[Adopted T-19 record](../sim/mc/records/20261123T094302Z-t19/record.json)

The earlier inverter record reports **68.60 ps** worst at the flop D pin.
The bench drives the data cell directly and clocks one posedge flop. DR-0021
adds `2·|Δ_rx|`, twice the absolute rise/fall delay difference, to each draw.
This assumes equal data and clock delays and identical setup and hold across
pairings. The resulting **99.52 ps** worst at `sf`/1.08 V/125 °C is a
**receiver-cell-input estimate** at 100 ps slew. It omits PAD-to-PADI delays
and independent clock mismatch. The pooled cell-input σ-to-spec of **5.78**
(mean 42.5 ps, σ 18.6 ps) is descriptive.

DR-0021 proposes a per-corner **STAT** gate on the mean plus seven times
the one-sided 95 % upper bound on σ. Bound both the mean and spread over
the sweep brackets. Apply that gate to local mismatch at each of the 45
PVT-FULL corners and to independent shared-process draws at each of the nine
voltage/temperature points, separately for each claimed stimulus condition.
Refine the same draws if the margin can change the verdict, and keep
unresolved tail or variation coverage open. A supported current RX-pin failure
fails T-19 even with an open process gap. With incomplete coverage and no
such failure, the row is
**not-yet-measured**.
[DR-0021, decision 3](decisions/0021-t19-reference-node.md#3-t-19-evidence-for-the-adopted-receiver-and-the-earlier-inverter)

The historical cell-input midpoint margins are conditional on normality.
All 45 point margins are positive and three
bounded margins are negative (worst −22.51 ps at `sf`/1.08 V/−40 °C).
The adjusted Anderson–Darling test rejects 35 of 45 corners, all with
positive bounded margins. A rejected corner remains an item 6 gap pending
a supported tail model. T-20 also remains **not-yet-measured**.
[Historical T-19 record](../sim/mc/records/20261112T082047Z-t19/record.json) ·
[Characterization report](../measurements/characterization-report.md)

## What this spec does not cover

- The interposer or package, and anything above the physical wires (README
  scope).
- A DLL or duty-cycle corrector design (scope discipline; dll-interface.md).
- Any claim that the block meets the AIB specification. None is made.
