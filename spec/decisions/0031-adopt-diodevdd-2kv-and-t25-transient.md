# DR-0031: adopt `diodevdd_2kv` as the primary pad diode; T-25 SIM leg at the 0.5 A pulse

**Status**: proposed; ratified by the merge of the pull request that carries it
(DR-0001, issue #196). The device choice itself is the operator ruling of 2026-11-18
(`/fleet:decide` round 20261118-r16, q210, option (a)) recorded at the top of issue #196;
this record states what was adopted and what the transient must show.
**Numbering**: written as DR-0029, renumbered DR-0030 when `main` took DR-0029 for the T-12
conformance leg, and renumbered DR-0031 when `main` took DR-0030 for the record host-path
disposition (`0030-record-host-path-disposition.md`). Evidence written under an earlier number
is immutable and keeps it: `sim/esd-transient/records/20261119T085126Z/` says DR-0029, and
`sim/esd-transient/records/20261123T211728Z/` says DR-0030. Both refer to this decision.
The corrected data RX records use DR-0031. **Review**: the EE-key review of 2026-11-22 requested
changes; "Review round 1" below records what changed.
**Rows**: T-16, T-22, T-23, T-24, T-25. **Amends**: nothing. No spec row or limit changes.
T-24 binds at **100 fF total at the RX pin**. The 200 fF fallback authorized by q210
remains available for a separately justified decision.

The [December 12 evidence review](#evidence-review-2026-12-12--promoted-pad-channel-clock-and-skew)
records the channel and mismatch measurements that were outstanding when this decision was made.

## Context

DR-0017 closed T-24 at 96.4 fF by shrinking the primary diode to a 4.5 µm × 4.5 µm
`dpantenna`, and stated the cost: that device is an antenna diode with about 8.5 kΩ of
series resistance at 4.5 µm × 4.5 µm (20 µm²), so it cannot carry the T-25 discharge
credibly. (The secondary `XDp2` is the 2 µm × 2 µm `dpantenna`: from `diodes.lib`
`DEV_A=4, DEV_P=8, DEV_C=4` its series resistance is about 27 kΩ, more than 3× higher.) DR-0018
measured the PDK pad diodes (`sg13g2_esd.lib`) on the earlier receiver. With
`diodevdd_2kv` as `XDp1`, that assembly reached 108.9 fF against the 100 fF
target and 200 fF fallback. DR-0018 named the two fallbacks,
each needing its own decision: the PDK `sg13g2_io` cells at 80 µm pitch, or a lower T-25
target. The #337 study (PR merged 2026-11-19, `sim/io-cell-study/records/20261118T213945Z/`)
measured the PDK cells. **Correction (EE-key, 2026-11-30):** T-24 alone does not rule the
80 µm cells out. The 16 mA cell is inside the 200 fF fallback (162.8 fF at VDDIO, 195.4 fF
at pad = iovdd, a 4.6 fF margin); only the 30 mA cell (265 fF) is over it, and the study
leaves T-16 over the channel with that cell **unmeasured**. What the study does show
against them: the cell needs its own `iovdd` (about 3.0-3.6 V) and does not drive at
`iovdd = VDDIO`, so it breaks T-06 (thin-oxide, VDDIO-only data path, no fallback column);
and the 16 mA cell's T-08 (46-107 Ω) is inside the fallback column only. DR-0008 §2
specified the 80 µm PDK-cell fallback; **this record departs from that fallback by
operator ruling**, not because T-24 fails it. The numbers went back to the operator beside
option (a). The November ruling adopted `diodevdd_2kv` at 55 µm and allowed the
T-24 fallback. Decision 2 records the active column for the implemented receiver.

The historical #251 sizing study compared K02 (`diodevdd_2kv`) with S07
(`dpantenna`). At +20 % channel R and C, K02 had 22.07 ps of T-16 margin and
S07 had 21.70 ps over the screen corners (SS/FS, 1.08 V, −40/125 °C).
K02 drove the protected side of `XResd` and used the same receiver for data
and clock. Its report pins `aib_rx_data.spice` at `43f326de`. The implemented
TX drives PAD directly, the data RX hashes to `7863828c`, and the clock lane
uses its own receiver. The promoted assembly's T-16 margin is unverified.
[Archived sizing results](../../sim/channel-eye/records/20261118T220000Z-t16-sizing/README.md)
and [screen circuit](../../sim/channel-eye/records/20261118T212634Z-t16sz-screen-2kv/tb_body.inc).

## Decision

1. **Adopt `diodevdd_2kv` as `XDp1`** (anode PAD, cathode VDDIO, the PDK `sg13g2_esd.lib`
   subcircuit instantiated at its shipped `DEV_A=35`), in the committed
   `design/aib_pad_esd.sch` / `.spice`. Nothing else changes: `XResd` stays `w=2u l=1u`
   (#251). The older `l=2u` variant in `design/aib_pad_esd_2kv.spice` remains
   the evidence netlist for DR-0018.
2. **Columns held.**
   - **T-22 at 55 µm (target column), as a design intent, not a measured reading for the
     promoted cell.** `layout/stats/t22-t23.json` measures 55.0 µm against the 55.0 µm target
     (zero margin; T-23 likewise 5500 µm² against 5500 µm²) on `layout/aib_io_column.gds`,
     which still carries the 4.5 µm antenna diode and is **not regenerated** here; the adopted
     device's well footprint (`sub_A = 224.96 µm²`) is far larger than the active it replaces,
     so any growth moves T-22 to its 80 µm fallback and T-23 toward its ≤ 14400 µm² fallback.
     The December 21 redraw below supplies the promoted cell’s T-22/T-23 readings. The cell is
     intended to stay in the 55 µm class. The 80 µm fallback falls outside the
     55 µm AIB microbump pitch class. Cell abutment and bump pitch will need separate
     dimensions on the redraw. The Context section records the T-06 and T-08
     findings behind the decision to keep the custom cell.
   - **T-24 binds at the 100 fF target for this cell; the 200 fF fallback is not activated
     here (EE-key F1, 2026-12-03).** The operator-selected fallback column is not exercised:
     the implemented data RX pad measures 41.91, 46.43 and **55.80 fF** (45-corner maxima at
     0, VDDIO/2 and VDDIO; `ff/1.080V/125C` at full bias binds) in
     `sim/dc-static/records/20261203T200536Z/`. The 44.20 fF difference is the budget for loads omitted from the data RX schematic.
     Each clock RX pin drives a different input and needs its own bias and PVT sweep.
     For scale, the preceding stream had a 43.0 × 43.2 µm landing (about 22.3 fF by
     area, the figure behind the first-order sum below). The redrawn landing measures
     32.7 × 33.2 µm (M4/M5 1085.64 µm² on stream `bb8237d6…`).
     The nominal M3 area coefficient in the v0.3.0 PDK's
     `ihp-sg13g2-extract.tech` is 11.994 aF/µm². Over bare substrate the
     redrawn bottom plate alone contributes about 13.0 fF by area
     (the preceding landing: 22.3 fF). With q314's estimated
     26–34 fF secondary-clamp increment, the redrawn first-order sum is about
     95–103 fF (about 99.6 fF at the 108.9 fF point; the preceding landing gave
     104–112 fF) before fringe, routing and package contributions. It is not a
     measurement: the first-order sum sits at the 100 fF limit, so it neither
     passes nor fails T-24. The old-landing sum does not apply to the redraw.
     The redrawn cell needs extraction at the receiver pin. The 110.89 fF in
     `20261123T211634Z` included a tristated TX at the same pad; DR-0018's 108.92 fF
     predates the #398 receiver. T-12 defines 100 fF as the **total** far-end load (RX, pad
     and ESD). A 200 fF allowance would need an independent timing justification and a
     new channel run; none exists. Package and layout parasitics are unmeasured.
   - **Channel loading and TX connection.** The nominal, R/C-spread and clock-path
     decks drive the channel from PAD. They terminate the line in the declared
     100 fF total on each data and clock wire. A unity-gain voltage source copies
     the far-pin voltage to the explicit RX/ESD so its current does not add a
     second load. This exercises T-12's linear termination across PVT. To measure
     the device-dependent loading, `ch_device_load=1` connects the receiver
     directly with zero added capacitance. The skew mismatch decks use that mode.
     Both the declared-load timing and skew with the physical receivers belong
     in the promoted assembly's #435 requalification. Historical timing records
     used the earlier connection and cannot establish that margin.
   - **T-25's `SIM` leg** is answered by the transient below; its verdict is recorded in
     the Result section and the T-22/T-24 columns above are unaffected by it. T-25's
     CDM-voltage half stays unmeasurable (no ESD tester access; `MEAS` is not planned)
     and no CDM level is claimed from a transient.
   - **T-16 remains unverified on the promoted assembly.** The 180-corner
     #251 validation used S07. Issue #435 tracks PVT-FULL × channel R/C spread
     and mismatch runs using the implemented TX, data RX and clock RX.
3. **Model check, with its stated test.** The transient below credits two conduction
   models and no others:
   - `diodevdd_2kv` (`sg13g2_esd.lib`): a ngspice level-1 diode with `rs = 289.6/35 ≈
     8.3 Ω` series resistance and **a reverse-breakdown representation stated in the
     card** (`bv = 11.81`, `ibv = 4.744e-016`) — this traces the question DR-0018 left
     open. The forward conduction at 0.5 A is the credited path; the breakdown is not
     exercised (the pad never goes 11.8 V below VDDIO in this bench).
   - `sg13_lv_nmos` (PSP103, `XMn1`/`XMclamp`, grounded gate): PSP103 represents the
     forward drain-body junction conduction natively, and the **gate-grounded snapback
     path is not credited and is not verified** — whether this PSP103 build would
     represent avalanche sustain is not traced. The VSS-side and rail-clamp paths are
     therefore credited only through their junction diodes.
   - The stated test: the `mc_dio_fwd`, `mc_dio_fwd_novdd` and `mc_xmn1_neg` steps of
     the bench measure the first sweep voltage at which each credited path carries 0.5 A,
     on the same PDK model cards at the sizes the committed netlist uses. Expectations
     from the model cards: the diode at 0.5 A sits near a junction knee (≈ 1.1 V) plus
     `I × rs` (≈ 4.1 V), i.e. ≈ 5.2 V above its cathode rail, consistent with DR-0008's
     "3-4 V by ohmic loss alone"; `XMn1`'s junction is a power-junction-scale device with
     a ≈ 1.7 V drop at 0.5 A. Values in this range confirm the models conduct credibly at
     0.5 A; a divergence, a convergence failure or a non-physical I-V would be stated in
     the record and the transient verdict would go back to the operator with both numbers.
     The current record also samples series ammeters on the stressed data RX pad
     at each crest. The model sweeps and the transient split are independent readouts.
4. **The pulse, fixed before the run.** A triangular current pulse forced into PAD:
   0.5 A peak (T-25's discharge current, AIB 1.2 §4.3 Table 19 at 55 µm), 200 ps rise,
   1 ps plateau, 400 ps fall, 301 ps at half amplitude, one event per polarity, the other polarity
   50 ns away so both fit one transient per supply state. **Source**: T-25 names the CDM
   class (DR-0008); a field-induced CDM pulse is sub-nanosecond (JEDEC JESD22-C101
   class), and the exact tester waveform is not reproducible in SPICE — the class shape
   is used, with the peak matched to the row's 0.5 A. Both polarities run with VDDIO
   powered (1.20 V) and unpowered (held at 0 V by the bench source — a stiff discharged
   rail; a floating-rail CDM with package capacitance is not modeled).
5. **The pass bounds, fixed before the run.** At the nominal corner (mos_tt, 1.20 V,
   27 °C; T-25's grid column is `n/a`, so this is a single-configuration bench):
   - **Positive pulse: peak `|V(PAD)|` ≤ 7.0 V.** DR-0008's first-order arithmetic puts
     the ohmic drop across the pad diode at 0.5 A at 3-4 V; DR-0018's measured forward
     resistance (8.4-8.6 Ω at 0.12-0.13 A overdrive, about 12 Ω chord at 3 V) plus the
     ≈ 1.1 V junction knee at 0.5 A gives a predicted peak near `VDDIO` + knee +
     `I × rs` ≈ 6.2 V. 7.0 V is that prediction plus about 1 V; failing high means the
     declared path is not carrying the discharge. *Review round 2: this bound and the
     3.0 V negative-pulse bound both check consistency with the conduction models
     used to predict each peak (see Review round 2).*
   - **Negative pulse: peak `|V(PAD)|` ≤ 3.0 V.** The declared path is `XMn1`'s
     drain-body junction. The expected drop at 0.5 A is ≈ 1.7 V, corroborated
     by `mc_xmn1_neg`. The 3.0 V screen allows 1.3 V above that estimate.
   - **Peak `|V(PADI)|` ≤ 3.5 V, either polarity.** The secondary stage (`XDp2`,
     `XMn2`) behind `XResd` must absorb the isolation; 3.5 V is the primary drop's
     magnitude at this pulse plus headroom above the receiver rail. *Review round 2: this
     is an engineering screen, **not** a device limit. The receiver gate oxide
     (`V_GS` ≤ 1.65 V at 125 °C) is the actual limit and is far tighter, so passing 3.5 V
     would not have shown the receiver safe; the composite pad exceeded the screen at 5.1 V and the data RX pad at 6.35 V.*
   - **Protected branch: peak `|I(PADI)|` ≤ 0.05 A (10 % of the pulse), either
     polarity.** Source: circuit arithmetic, **corrected in review round 1**: `XResd`
     (`w=2u l=1u`) is 0.5 square (130 Ω at 260 Ω/sq) plus two contacts (35 Ω·µm / 2 µm
     each, 35 Ω) ≈ 165 Ω. At the powered positive crest the 0 V ammeter takes
     current `I` through `XResd`, leaving approximately `0.5 A − I` in the
     primary diode. The rail plus junction knee gives about 2.25 V, and the
     diode’s 8.3 Ω series resistance adds a drop of `(0.5 A − I) × 8.3 Ω`.
     Equating the pad voltage to `I × 165 Ω` gives
     `I ≈ (2.25 V + 0.5 A × 8.3 Ω) / (165 Ω + 8.3 Ω) = 36.9 mA`
     (7.4 % of the pulse), consistent with the recorded 36.885 mA.
   - **Recovery: `|V(PAD)|` 1 ns after its crest ≤ 40 % of its own peak, either
     polarity.** The node must discharge through the clamp path, not sit at its peak:
     the 0.40 ratio is an engineering screen with **no valid time-constant derivation**.
     *Review round 2: the earlier text claimed `τ = R_path · C_node ≈ 0.5 ns`; with
     `R_path` ≈ 8.5 Ω / 4.3 Ω and `C_node` ≈ 110 fF the product is **0.935 ps and
     0.473 ps**, three orders smaller, so that arithmetic cannot support the 1 ns window or
     a 25 % expectation. During this sub-nanosecond pulse the node follows the forced current, and
     the recovery is set by the pulse's own fall and by the nonlinear diode knee against
     the rail reference, not by an RC. The composite-pad ratio passed at ≤ 0.290; it is reported as a
     shape check on that pulse, and no recovery claim rests on it.*
   These bounds are stated here before the run and are not edited after it. If the
   transient fails any bound, the record is committed as it ran and the measurement goes
   back to the operator via `loom-daemon operator-decision apply`; T-25 is not relaxed
   and no bound is changed to fit.
6. **The record.** `sim/esd-transient/` (bench, request, one immutable record directory,
   labelled simulated) holds the run. `MEAS` is not planned (no ESD tester access is in
   scope), so the simulated result is the only evidence this row's `SIM` leg can carry.

## Result

**The data RX pad fails T-25 receiver isolation.** In
`sim/esd-transient/records/20261203T175539Z/`, peak PADI on the positive pulse
is **6.346 V powered / 5.146 V unpowered** against the 3.5 V screen. ESD and
the receiver gate make up the `aib_io_rx` assembly. The signed negative PADI
minima are −1.009 / −1.010 V. Positive PAD peaks are +6.384 / +5.185 V and
negative PAD minima are −1.722 / −1.722 V. The original RX record
(`20261203T172624Z`) included residual positive charge in its powered negative
peak of 1.774 V. Using the signed pulse extrema, the powered / unpowered
recovery ratios are 0.2975 / 0.1357 (positive) and 0.1722 / 0.1758 (negative)
against 0.40. The separate DUT with PADI held at 0 V reaches 36.885 mA against
the 50 mA bound. On the stressed receiver itself, the largest XResd current
magnitudes are 1.978 / 1.000 mA (positive pulse) and 4.335 / 4.337 mA
(negative pulse). The pad-side bounds are model consistency checks.
The run completed all four cases with zero simulator diagnostics.

At the +0.5 A crest `XDp1` takes 499.53 / 499.52 mA powered / unpowered.
At the −0.5 A crest the `XMn1` drain takes −495.52 / −495.37 mA. The rail-clamp
drain current is 8.98 nA powered and zero unpowered at both crests, with VDDIO
held by an ideal source. The signed four-case table, including the current into
`XResd` to close the pad-node sum, is in [the transient results](../../sim/esd-transient/README.md#current-at-the-pulse-crest).

The first record (`20261119T085126Z`) measured the ESD cell alone and gave
6.359 / 5.161 V peak positive PADI. The second (`20261123T211728Z`) added
both RX and a tristated TX, giving 5.131 / 3.910 V. The driver junctions provided
an extra discharge path absent from the implemented receiver. Both historical
records describe the 301 ps FWHM pulse as approximately 400 ps. Their decks
contain the same 200 ps rise, 1 ps plateau and 400 ps fall as the corrected run.

Operator ruling q314 assigns the conducting secondary clamp and the subsequent
T-24 and T-16 rechecks to the next increment. Its data RX schematic capacitance baseline is
55.80 fF before layout and package parasitics. T-25 remains failed and the
70 V CDM rating remains unverified.

## Review round 1 (EE-key, 2026-11-22): what changed and what did not

- **Provenance / DUT**: the November 23 transient bench carried the tristated driver and the
  receiver; that record has no home-directory path in `environment.ngspice_binary`, and
  `run_esd_transient.sh` scrubs it for later runs. *Fixed.*
- **Derivations corrected in this record**: binding T-24 corner (`fs/1.320V/125C`, not
  `fs/1.080V/125C`), `XDp2` series resistance (≈ 27 kΩ), `XResd` (≈ 165 Ω) and the
  `I(PADI)` expectation (≈ 37 mA, 7.4 %). *Fixed.*
- **Circular pad-side bounds**: the 7.0 V / 3.0 V pass bounds were derived from the
  simulated pad-diode and NMOS junction models, respectively. The pad node sits directly on `XMn1`
  (`sg13_lv_nmos`, `BVDSSN013` 2.0 V min / 2.7 V target in `SG13G2_os_process_spec.pdf`
  Rev. 1.2 §2.1) and on the driver's thin-oxide devices; the PSP103 OSDI build represents
  weak avalanche (impact ionization, `swimpact = 1.0`, the `iavl` branch) but not
  parasitic-bipolar snapback, and whether that branch is calibrated at ESD-level current is not
  traced, so ngspice carries 5 V across them without a verified breakdown path. The
  bounds are **not edited** (they were fixed before the run), but their "pass" verdicts are
  **model self-consistency only**, report-only in the `gf180-io-ring` DR-0006 sense; this
  record does **not** claim the pad survives 0.5 A. The 3.5 V PADI bound is the only one
  tied to a device limit (receiver gate oxide, `V_GS` ≤ 1.65 V at 125 °C). *Disputed as to
  editing a bound after a run; the verdict wording is corrected.*
- **T-24 in the November review.** The November 23 composite-pad record exceeded
  100 fF and the review cited q210's fallback. Decision 2 uses the later
  implemented data RX record and retains the 100 fF target.
- **T-22 pitch, layout and LVS.** The drawn stream still contains the antenna diode.
  The promoted references use two ngspice-model placeholder cards for `diodevdd_2kv`.
  All four per-cell requests mismatch, and the column reports 7776 mismatches
  (4540 drawn / 4588 reference devices). The four archived per-cell matches predate
  the promotion. Independently, klt 0.9.0 extracts zero devices from the PDK
  diode's own layout. The PDK LVS rule identifies one three-terminal device.
  Item `4.analog` grades `unmet` / `check_failed`. The redraw, extraction support
  and a pitch measurement on the promoted cell remain open in #435.
- **T-16 and the other historical pad results.** The earlier channel-eye,
  clock-path and skew Monte Carlo records pin the antenna-diode pad at
  `4de31ffa`. Items 5 and 6 declare gaps for their rows. Item 8 retains the
  values and sources for comparison. The promoted pad (`3cb704eb`) awaits the
  channel, clock and mismatch measurements in #435.
- **Item 9 at the November review.** The inventory then covered only the PDK smoke
  bench. The December revision below adds the two DR-0031 benches.

## What is not shown

- **No `MEAS`.** No CDM voltage level is claimed: a 0.5 A transient is not a CDM
  classification, and the "2kv" library naming is not equated with CDM (DR-0008).
- **No `LAYOUT` current-path check.** The `klt` half of T-25 (clamp + diode area and
  current-path width) is not run here.
- **No ESD rules in the DRC deck** (`2AMLogic/klayout-tools#3854`): a passing transient
  does not sign off the ESD structure; it answers the 0.5 A discharge question only.
- **The snapback path is neither credited nor verified** (§3): the PSP103 build's
  avalanche/snapback behaviour is not traced, so the VSS-side and rail-clamp conduction
  the record reports is junction conduction only.
- **Ideal rails.** VDDIO is a stiff bench source at 1.20 V or 0 V: no bond-wire or
  package inductance, no floating-rail charge sharing; the L·di/dt overshoot a real CDM
  event adds at the pad is not modeled (no PDK bond-pad model exists, DR-0008).
  At the positive crest the ideal rail accepts about 499 mA through `XDp1`
  while the powered `XMclamp` carries only 8.98 nA. This fixture does not
  exercise the PAD–VDDIO–VSS return loop or establish its clamping voltage.
- **Single nominal corner.** T-25's grid column is `n/a`; the run is one configuration
  (mos_tt, 1.20 V, 27 °C). Corner spread on the transient is not measured.
- **The receiver input is assumed high-impedance.** The floating-PADI configuration
  models the `aib_rx_data` gate; a real gate leak or a receiver-side ESD path of its own
  would change the `V(PADI)` excursion the record reports.
- **T-16 on the promoted assembly.** The December 12 review below records the
  spread and mismatch runs that followed this decision.

## Effects on other work

- For #523, the shipped PDK `diodevdd_2kv` passes the positive control on the PDK
  runset with PAD, VDDIO and VSS paired by name (see "Item `4.analog`, LVS leg"
  below). The redraw and the four per-cell and signoff column reruns remain open.
  The current device counts and reproduction commands are in the
  [LVS record](../../layout/lvs/README.md#dr-0031-per-cell-comparisons).
- The #435 channel-eye, clock-path and RX skew mismatch records are listed below.
- `design/aib_pad_esd_2kv.spice` stays as committed (evidence for DR-0018); its stale
  `l=2u` is documented here and in `design/README.md`.
- The nominal dc-static run includes `design/aib_pad_esd.spice`. The original
  antenna-diode and composite-pad records preserve the inputs used in those runs.

## Review round 2 (EE-key, 2026-11-30): derivations restated, bounds and results unchanged

The EE key found the three dispositions sound (device adoption, the then-proposed T-24 fallback,
T-25's recorded SIM failure) and asked that the pre-stated bounds' derivations be stated
honestly. No bound, record or result is edited; the wording is.

- **7.0 V / 3.0 V pad bounds**: model self-consistency screens. The positive bound
  allows about 1 V above the pad-diode estimate. The negative bound allows 1.3 V
  above the 1.7 V `XMn1` junction estimate. The PSP103 build represents weak
  avalanche (`swimpact = 1.0`). Snapback and calibration at ESD-level current
  remain unverified, so device survival remains open.
- **3.5 V PADI bound**: an engineering screen. The device limit (gate oxide, `V_GS` ≤
  1.65 V) is tighter; the November 23 composite-pad result of 5.1 V / 3.9 V exceeded the screen.
- **0.40 recovery ratio**: the RC derivation was wrong by three orders (0.935 ps / 0.473 ps,
  not 0.5 ns); it is a shape check only. Any re-spin must derive its recovery criterion from
  the nonlinear current path, the pulse timing and the rail reference.
- **Acceptance for the re-spin**: the bounds above are not acceptance criteria for a
  conducting secondary clamp. They are to be re-derived from device limits (gate oxide,
  `BVDSS`, `IMRPPD`) before use, in a new decision record. Exercise the full
  PAD–VDDIO–VSS discharge loop with a finite rail/return impedance in both
  supply states. Record clamp current, rail bounce and peak receiver stress
  against those pre-stated limits.
- **80 µm fallback**: Context and §2 corrected; the departure from DR-0008 §2 is stated.

## Forward pointer (review round 3, 2026-11-30)

The hand-back in the Result ("returned to the operator") has since been ruled on: issue #196
carries a newer operator ruling (2026-11-23, round `20261121-r19`, q314), option (a) — size
`XDp2` to conduct, then re-close T-24 and T-16. That sizing is the next increment and a new
decision record; it is not part of this one. Round 3 changed wording only (the PSP103
avalanche statement, the LVS re-run statement, T-22/T-23 stated as design intent): no bound,
record or result was edited.

## Review round 2 (EE-key, 2026-12-03, head 5851de156)

- **F1 (T-24 binding)**: *Fixed.* T-24 binds at 100 fF; the 200 fF fallback is not
  activated (Decision 2, T-24 bullet).
- **F2 (channel loading).** The initial spread-deck change exposed the explicit
  RX alone. The current declared-load and device-load fixtures are described
  in Decision 2. Full promoted-pad timing remains open in #435.
- **F3 (bench registration).** The item 9 analog envelope covers the PDK smoke
  test, the 45-corner T-24 DC request and the T-25 transient. Item 9 records
  whether the benches ran. Item 5 records the T-25 failure.

## Item `4.analog`, LVS leg (#523, 2026-12-08)

The leg this record's "Effects on other work" names was measured on `main` at
`6967112` with klt 0.9.0. No bound, record or result above is edited.

- **The mechanism is not a reference/extractor disagreement about PAD, VDDIO and
  VSS.** klt's curated `sg13g2` deck recognises no ESD device by design
  (klayout-tools#3858; operator ruling klayout-tools#2864 routes ESD layouts to
  the PDK's own runset, `klt lvs` engine `klayout-runset`), so `device_count: 0`
  on the PDK's own cell is a coverage limit the deck warns about itself. That
  engine also refuses the aligned card (`'D' element must have two nodes`, exit
  1). There is nothing to align on it.
- **Positive control, passing on the PDK runset.** `layout/lvs/pdk_diodevdd_2kv`
  is one instance of the shipped `diodevdd_2kv` cell against the design's own
  `XDp1` card in the PDK's LVS dialect (`DDp1 VDDIO PAD VSS diodevdd_2kv m=1`,
  one three-terminal device, B E C). The runset extracts one device and pairs
  PAD, VDDIO and VSS each with its own name
  (`pdk_diodevdd_2kv.report.json`: `match`, 1 / 1 / 3 / 3 devices, nets, pins).
  The reports record counts and net correspondence only: `extracted_netlist`
  and `device_parameter_coverage` are `null`, so the device's terminal order
  is not recorded, and `null` there means the JSON omits the coverage detail. The runset
  does check `m`: the EE key changed only the card's `m=1` to `m=2` and klt 0.9.0 went from
  `match` to `mismatch` on the committed GDS (reviewer reproduction, not committed). The
  card's `m` is the design multiplier, equal to the extracted area only at the shipped cell's
  `m=1`.
  **klt 0.9.0 treats all three pin names as hints in this isolated `klayout-runset` compare.**
  The control has one device and no other connectivity, so klt reports `match` for any
  assignment of PAD, VDDIO and VSS to B, E and C. The B/E swap (`PAD VDDIO VSS`), the B/C swap
  (`VSS PAD VDDIO`) and pairwise datatype-25 text exchanges returned `match` with crossed pairs
  in `net_correspondence` (Judge reproduction at `7827c4e`, v0.3.0 deck, KLayout 0.30.12).
  The native PDK deck in default strict-port mode reported both port mismatches on a PAD/VSS
  label exchange (uncommitted EE-key reproduction). The committed seeded PAD/VSS exchange in
  the card returns `match` in klt 0.9.0. The control passes only when all three expected pairs
  appear in the correspondence, which `layout/lvs/check_pdk_control.py` asserts in CI on both
  reports. The positive
  wiring, read from the positive run's KLayout LVS database with `device.net_for_terminal`, is
  C=VSS, B=VDDIO, E=PAD on layout and reference; that says nothing about the electrical
  interchangeability of the junctions. The seeded defect is reference-side; the compare is
  symmetric in which side carries the exchange; the layout-label exchanges above were run by
  reviewers but none is committed, so only the reference-side swap has a committed report
  (the December 21 redraw below adds a committed layout-side control). The report records KLayout 0.30.14 (`provenance.klayout_version`, the Python
  module) and 0.30.12 (`environment.klayout_binary` `/usr/bin/klayout`, `engine_version`,
  `provenance.runset.klayout_application_version`): the extraction ran on the 0.30.12 binary.
- **Grade, re-read from these reports.** `4.analog` stays `unmet` / `check_failed`.
  Its citation is unchanged (`aib_io_column.report.json`, `mismatch`), and the
  four per-cell compares still mismatch on the committed GDS, which draws both
  pad diodes as `dpantenna` (52 / 54, 138 / 140, 84 / 88, 276 / 280 devices,
  drawn / reference). The criterion is not relaxed.
- **Open, on #523.** (1) The redraw replaces `Dp1` on `PAD` (4.5 × 4.5 µm) and
  `Dp2` on `PADI` (2 × 2 µm) with one 13.06 × 37.05 µm `diodevdd_2kv` at
  each site, following DR-0034. The unit needs a new floorplan, and T-22,
  T-23 and T-24 are read on the redrawn cell (Decision 2). (2) The
  four cell requests and the column move to the PDK runset, their references to
  the PDK dialect and the stream's pin labels to datatype 25, which is what that
  runset reads; one stream change, with DRC, ERC, `stats/`, the item 2
  attestation and the `klt pex` records re-run with it. (3) `4.analog` is
  re-graded on the redrawn stream's column report.

## Evidence review (2026-12-12) — promoted-pad channel, clock and skew

The report closures identify the two revisions of `design/aib_pad_esd.spice` by
SHA-256 prefix. DR-0031 (`3cb704eb`) promoted the primary diode. DR-0034
(`415582ef`) also replaced the secondary clamp. These are pre-layout simulations
on CH-3MM-RC. Each link opens the row summary or yield report for that pad.

| Bench and row | DR-0031 pad | DR-0034 pad |
|---|---|---|
| Channel-eye, nominal R/C, 45 corners | [Rows](../../sim/channel-eye/records/20261205T091425Z-ch/rows.json). T-16 binds at 505.570 ps. | [Rows](../../sim/channel-eye/records/20261205T112338Z-ch/rows.json). T-16 binds at 494.631 ps. |
| Channel-eye, four R/C pairs × 45 corners | [Rows](../../sim/channel-eye/records/20261205T092241Z-ch-spread/rows.json). T-16 passes with 23.383 ps to the 470 ps floor. | [Rows](../../sim/channel-eye/records/20261205T111232Z-ch-spread/rows.json). T-16 passes with 23.000 ps to the floor. |
| Forwarded clock, 45 corners | [T-17](../../sim/clock-path/records/20261205T092241Z/rows.json) passes. Worst `t17_dcd_c` is −0.457%. | [T-17](../../sim/clock-path/records/20261205T101615Z/rows.json) passes. Worst `t17_dcd_c` is −0.414%. |
| T-15 mismatch, 500 fF negative control | [Yield](../../sim/mc/records/20261205T092659Z-t15/yield.json). 0/900 degraded draws outside ±60 ps. | [Yield](../../sim/mc/records/20261205T101615Z-t15/yield.json). 0/900 outside ±60 ps. |
| T-16 mismatch, 500 fF negative control | [Yield](../../sim/mc/records/20261205T092659Z-t16/yield.json). 4/900 degraded draws outside ±30 ps. | [Yield](../../sim/mc/records/20261205T101615Z-t16/yield.json). 2/900 outside ±30 ps. |

The channel-eye and clock rows use the declared 100 fF load. T-09, T-15, T-16,
T-18 and T-26 pass the archived nominal and spread channel-eye requests in the
table. On DR-0034 the original [nominal run](../../sim/channel-eye/records/20261205T101615Z-ch/rows.json)
passed the T-01 edge-count check. The [spread run](../../sim/channel-eye/records/20261205T101615Z-ch-spread/rows.json)
counted 65 transitions on lane A and failed it. The corrected window counted 57
on both lanes at nominal R/C and across the spread. Item 5 cites the December 12
sampled-bit runs on DR-0034 for T-01. All 45 [nominal](../../sim/channel-eye/records/20261212T210051Z-ch/rows.json) and
180 [spread](../../sim/channel-eye/records/20261212T211433Z-ch-spread/rows.json) corners passed.

The four mismatch runs in the table connect the physical receivers. The nominal
pooled sigma-to-spec gates passed. The 09:26Z and 10:16Z controls on December 5
both added 500 fF at the receiver input `rxi`, behind `XResd`. All four yield
reports returned `not_detected`. The T-15 pooled samples also failed the normality test.

[DR-0035](0035-t15-t16-negative-control-seeds-the-receiver-pad-node.md) specifies a different
control, 1.5 pF at the timed pad `rxp`. In the [TT/1.20 V/27 °C sizing sweep](../../sim/mc/records/20261205T103000Z-ctl-sizing/record.json),
the original and replacement loads shifted T-15 by +18.8 ps and +124.2 ps,
respectively, against ±60 ps. In the December 5 10:32Z replacement runs on
DR-0034, all 900 degraded draws fell outside ±60 ps for
[T-15](../../sim/mc/records/20261205T103200Z-t15/yield.json) and all 900 fell
outside ±30 ps for [T-16](../../sim/mc/records/20261205T103200Z-t16/yield.json).

With the replacement control, the December 8
[T-15 pair](../../sim/mc/records/20261208T151641Z-t15/record.json) passes the
[DR-0037 per-corner gate](0037-per-corner-sigma-gate-binds-on-the-one-sided-bound.md) and [T-16](../../sim/mc/records/20261208T151641Z-t16/record.json)
misses it at two of 45 corners at 1,000 draws per corner. At SS/1.08 V, the
binding one-sided 95% upper bound on σ gives margins of −2.22 ps at 125 °C
and −1.67 ps at 27 °C. The respective point-estimate margins are −1.18 ps and
−0.68 ps. Both item 6 gaps remain open. #524 tracks resistor
and diode mismatch for both rows. T-15 also lacks extracted column skew (#541)
and off-typical process statistics (declared under #542 and tracked in #558).
[DR-0038](0038-t15-item6-coverage-disposition.md) sets out the coverage of the
four-lane and typical-mean runs. [DR-0039](0039-t15-item6-statistical-questions-routed-to-operator.md)
records the limits of the pinned PDK statistics.

## Layout evidence after the redraw (2026-12-21, #523)

The drawn TX and RX units each contain two PDK `diodevdd_2kv` cells with
the native three-terminal wiring. The opening measures 30 × 30 µm. The
unit measures 55 × 100 µm and the abutted clock pair spans 110 µm. T-22
meets 55 µm and T-23 meets 5500 µm², both at the target limit. These readings
bind stream `bb8237d6…`. The 48 wire-bond openings are offset in their
mirrored cells. Their center spacings alternate between 64 and 46 µm
(24 and 23 intervals respectively). The minimum edge clearance is 16 µm. [Measured dimensions](../../layout/stats/t22-t23.json)

All four per-cell LVS comparisons match. In the 48-unit column the PDK runset
matches 879 devices (including all 96 pad diodes), 455 nets and 101 named
pins. The clamp-gate and PAD/VSS label-swap controls both mismatch. The
0.10.9 LVS producer independently counts all 96 native diode cards in the
reference source. Re-grading with the pinned klt 0.10.0 gives **4.analog met**
and **11.analog met**.
### Pad opening departures (EE-key F2, F3)

- **TopMetal1 enclosure of the opening.** TopMetal1 (6,54)–(40,88) encloses the
  passivation opening (8,56)–(38,86) by exactly 2.00 µm on each side. No rule in
  the curated deck checks this: it carries no `Pad.*` rule and none on layer 9/0. The only
  sourced SG13G2 figure in the sibling family is `sg13g2-io-ring` CELL.4, which cites
  `Pas.c` ≥ 2.10 µm enclosure of Passiv. This redraw is **0.10 µm under that figure**, and
  this record cites no rule that makes 2.00 µm legal for a TopMetal1 pad. The enclosure is
  an unverified design choice. Resolving it means either citing the governing PDK rule
  or growing TopMetal1, which regenerates the stream and every binding report. It is
  left open rather than patched here.
- **Opening size and pad stack.** The opening drops from 40 × 40 to 30 × 30 µm to seat the
  two promoted diodes. That is below `sg13g2-io-ring`'s fallback (50 × 50 µm, target
  60 × 60 µm) on the same PDK, and the pad sits on TopMetal1 rather than the PDK's
  TopMetal2 pad stack. DR-0007's 30 µm is the PDK's recommended minimum, not a target.
  This is a recorded departure. No bond process is validated for a 30 µm opening here, and
  DR-0009, which owns shuttle pad geometry, is not updated by this PR. Reconciling the
  opening with DR-0009 and the shuttle's bonding requirements is open.

The T-24 limit is 100 fF. The curated
PEX deck omits the physical ESD devices, so the redraw has no total-pin
capacitance reading. [LVS results](../../layout/lvs/README.md) ·
[Signoff record](../../signoff/block-manifest.signoff.json) ·
[PEX evidence](../../layout/pex/README.md)
