# DR-0033: what "selectable per wire group" means for T-29, and no loopback mux in the I/O cell

**Status**: proposed; ratified by the merge of the pull request that carries it
(DR-0001, issue #2).
**Rows**: T-29. **Amends**: narrows the interpretation of T-29's "both selectable per wire group"
(Decision 2). **Scope of change**: no table cell in `spec/target-spec.md` or
`spec/test-configuration.md` is edited (L1 and L2 both remain targets, "L1 only" remains
the fallback, `RTL`/`SIM` remain the verification legs, `PVT-FULL` remains the grid, and
`TC` remains the scope), and no numeric limit in any other row changes; however, Decision 2
explicitly narrows "both selectable per wire group" from runtime switching between L1 and
L2 on the same wire group to per-group enable of a build-time-fixed path, declining the
buildable dual-pad implementation on cost. That narrowing takes effect only upon human
ratification of this record (DR-0001).
The report also introduces `supporting_only` for observations that help explain another
row. A limit-bearing check cited this way must also appear with its limit and scope under
the row it grades. On the current cells, the nominal CH run (`20261205T112338Z-ch`, 45 corners)
and spread run (`20261205T111232Z-ch-spread`, 180 corners) measured maximum pin excursions
of 0.01895548 and 0.02096615 × VOS respectively, both below 0.25. The maximum cumulative
time beyond threshold was 0 s in each run. Formal CH citation belongs to #435. Physical
TC L1 coverage is open. TC L2 exceeds the peak limit at 0.2692231 × VOS, while its longest
single excursion passes the 400 ps limit (28-30 ps; `20261206T080342Z-tc`, #501).
T-29 cites that run as context and still requires a received-bit comparison (#446).
Issue #176. Builds on [DR-0009](0009-test-configuration-and-loopbacks.md), which defines
L1 and L2 and is not changed here.

## The question

T-29 asks for "on-die loopback L1 and wire-bond loopback L2 as defined in
`test-configuration.md`; both selectable per wire group", verified `RTL` and `SIM`, scope
TC. Issue #176 observed that none of the five cells in `design/` has a mode input and
concluded that the `SIM` half of T-29 is unverifiable: "there is nothing to select".

Two things therefore need deciding:

1. Does the analog I/O cell gain a loopback mux?
2. What does "selectable per wire group" resolve to electrically, for each loopback, and
   which RTL control state corresponds to each?

## Evidence

The original checks used `main` at `70b7d23` on 2026-11-13. The T-24 comparison and current-cell
L2 evidence below also use the 2026-11-23, 2026-12-03 and 2026-12-05 characterizations
(DR-0031 adopted `diodevdd_2kv` at `XDp1`, DR-0034 adopted `diodevdd_2kv` at `XDp2`, and
`2707563` fixed `tb_body.inc` so `Xtx` drives `txp` directly).

- **The cell port lists in #176 are correct.** `git grep -n "^.subckt" -- design/*.spice`:
  `aib_tx_data DIN OE PUN PD PAD VDDIO VSS`, `aib_rx_data PAD DOUT VDDIO VSS`,
  `aib_tx_clk CLK_D CLKB_D OE PUN PD CLK_PAD CLKB_PAD VDDIO VSS`,
  `aib_rx_clk CLK_PAD CLKB_PAD CLK_O CLKB_O VDDIO VSS`,
  `aib_pad_esd PAD PADI VDDIO VSS`. No cell has a mode input, and no cell carries a path
  from a TX input to an RX output other than through the pad.
- **The ratified spec does not ask for one.** `test-configuration.md` "L1: on-die
  loopback" defines L1 as a TX pin driving an RX pin *of the same die* through a
  TopMetal2 route sized to emulate `CH-3MM-RC`, with "the real I/O cells at both ends,
  with their real pad (if any) and ESD structures, so the capacitance at the pin is the
  one T-24 specifies". DR-0009 says the same and adds, under "Limits", that the route
  reproduces the model's R and C by extraction check and *not* its inductance.
  `test-configuration.md` further states that L2 "exists to get the loopback off the die"
  and that a property of a configuration "is not ... a reason to relax T-09 **or to
  change the cell** to pass L2". So the loopbacks are defined as *configurations of the
  existing cells*, not as a cell mode.
- **An L2 `SIM` exists and matches `test-configuration.md`'s overshoot physics.** `sim/channel-eye/tb_tc.cir`
  is the declared L2 loop (2 nH per bond wire, two wires, 0.5 pF per pin) between the existing
  `aib_tx_data` / `aib_pad_esd` / `aib_rx_data` (and `aib_rx_inv` on clock lanes) cells.
  On the current DR-0034 cells (`design/aib_pad_esd.spice` `415582ef`) and the direct-drive
  `tb_body.inc` (`00f413a5`, where `Xtx` connects to `txp` directly), the 45-corner record
  `sim/channel-eye/records/20261205T113137Z-tc/` (`klt` exit 3) **fails T-09 at
  `mos_ff`/1.32 V/−40 °C** on all four pins (`8` of `720` T-09 checks fail: four peak overshoot
  failures — `0.2692 × VOS` on `c`, `0.2678 × VOS` on `cb`, `0.2676 × VOS` on `a`/`b` against
  `0.25 × VOS`, with undershoot reaching `0.2346 × VOS` on `a` — and four cumulative-time checks
  integrating a threshold indicator across the 127 ns window `[14, 141) ns`, totaling `0.96 ns`
  on `a`/`b` and `1.89–1.92 ns` on `c`/`cb` against the `0.4 ns` check limit; the longest single
  excursion defined by AIB 1.2 Table 18 / Figure 46 is unmeasured in this record). The four peak
  failures independently establish the overshoot failure and confirm `test-configuration.md`'s
  prediction (`Q ≈ 2`, tens-of-percent overshoot, expected to violate T-09). Earlier archived
  L2 records reported only `0.0077 × VOS` (`20261108T221445Z-tc`, exact `0.007697`) and
  `0.0058 × VOS` (`20261110T083756Z-tc`, exact `0.005812`; both `0` fails)
  because their pre-`2707563` `tb_body.inc` (`468ad582`) wired `Xtx` to `txi`
  *behind* `XResd` (the ESD isolation resistor in `aib_pad_esd.spice`), putting series
  resistance ahead of the bond wire and overdamping the 4 nH / 0.5 pF LC loop well below
  `Q = 1`. Neither record was previously referenced by T-29.
- **The RTL input named `l1` is not the spec's L1 electrical path.** `rtl/aib_datapath.v`
  line 29: `.wire_i(l1 ? tx_wire[i] : rx_wire[i])`. That path is inside the datapath and
  contains neither I/O cell, no pad and no route. `verification/test_datapath.py`
  exercises it (`l1_round_trip_ddr`, `l1_round_trip_sdr`, and `l1_ignores_rx_wire`, which
  confirms the select is real by showing a decoy `rx_wire` corrupts the round trip at
  `l1 = 0` and not at `l1 = 1`). The module's only control inputs are `sdr` and `l1`;
  **there is no L2 control input.**
- **One datapath serves both directions.** In `rtl/aib_channel_dir.v`, 20 payload bits
  pass through the T-05 remaps into `aib_datapath #(.N(22))`. Its 22 TX slices drive
  `tx_wire[21:0]` on `clk`. Its 22 RX slices sample `rx_wire[21:0]` on `rx_clk`.
  The single `sdr` input controls the TX slices and the single `l1` input controls the
  RX slices' digital source. The wrapper's `tx_en` and `rx_en` select spare-wire remaps.
- **The L1 route does not exist in layout.**
  `grep -n -i "topmetal2\|TM2\|loopback" layout/gen_io_column.py` returns nothing.
- **The current T-24 margin depends on pad bias and is tight under DR-0034.**
  [DR-0031](0031-adopt-diodevdd-2kv-and-t25-transient.md) adopted `diodevdd_2kv` at `XDp1`
  and [DR-0034](0034-secondary-diode-xdp2.md) adopted `diodevdd_2kv` at `XDp2`. On the
  current DR-0034 data receiver schematic the pin capacitance is **62.23 / 69.95 / 86.57 fF**
  at 0 / VDDIO/2 / VDDIO, worst of 45 pre-layout corners, leaving **37.77 / 30.05 / 13.43 fF**
  to the 100 fF limit before the pad landing (~22.3 fF bottom plate alone, ~108.9 fF sum),
  routing and clock pins (DR-0034). On the preceding DR-0031 schematic (antenna-diode `XDp2`),
  the same sweep measured 41.91 / 46.43 / 55.80 fF (margins 58.09 / 53.57 / 44.20 fF). The
  composite tristated TX plus RX pin measured earlier on `diodevdd_2kv` reached 91.84 /
  97.57 / 110.89 fF (a −10.89 fF margin at VDDIO).
  [December 5 DR-0034 dc-static record](../../sim/dc-static/records/20261205T073331Z/report.json) ·
  [December 3 DR-0031 dc-static record](../../sim/dc-static/records/20261203T200536Z/report.json) ·
  [November 23 composite-pin record](../../sim/dc-static/records/20261123T211634Z/report.json)
- **The pre-DR-0031 T-24 numbers are historical.** The 2026-11-23 record
  `sim/dc-static/records/20261123T091724Z` used the 4.5 µm × 4.5 µm `dpantenna` primary diode: worst pin capacitance 92.42 fF at
  VDDIO (7.58 fF margin), 84.44 fF at VDDIO/2 (15.56 fF) and 80.91 fF at 0 V (19.09 fF).
  [November 23 dc-static record](../../sim/dc-static/records/20261123T091724Z/report.json)
- **The historical diode comparison used VDDIO/2.** The November 8 cell with a
  4.5 µm × 4.5 µm `dpantenna` at `XDp1` reached 96.42 fF at that bias, leaving
  3.6 fF of margin. Replacing that diode with `diodevdd_2kv` raised the worst-case
  pin capacitance by 12.5 fF to 108.9 fF, exceeding T-24 by 8.9 fF on that variant.
  [DR-0017](0017-driver-series-resistor-and-esd-diode-area.md) ·
  [DR-0018 diode substitution](0018-dedicated-esd-diode-capacitance-vs-t24.md)

## What "wire group" is, and what "selectable" resolves to

**A wire group is the set of physical data and spare wires in one direction that share
one forwarded clock.** The T-03/T-05 target is 22 wires per group (20 data and two
spares), plus the T-04 clock pair. The T-03 eight-data-wire and T-05 no-spares
fallbacks together give eight wires per direction. At one chiplet, `tx_wire[21:0]`
is the outbound group and `rx_wire[21:0]` is the inbound group. An electrical loop
connects TX cells of the outbound group to RX cells of the inbound group on the same
die. The proposed group `OE` controls the outbound drivers. The receiver observes the
returned sequence on the inbound wires.

| | L1 (on-die) | L2 (wire bond) |
|---|---|---|
| Physical path | TopMetal2 from TX pins to the paired RX pins, sized to `CH-3MM-RC` R and C within ±20 % | TX bond pads through bond wires and package trace to the paired RX bond pads |
| Enable and observe | Assert the source group's `OE` and read the routed RX pins | Assert the source group's `OE` and read the bonded RX pins |
| Disable | Set `OE = 0`, `PUN = 1`, `PD = 0` to release its TX pads (T-28) | Same three pin levels as L1 |
| RTL control state | `l1 = 0` — the RX slices must sample `rx_wire`, i.e. the **real RX cell output**, for the analog path to be in the measurement | `l1 = 0`, for the same reason |
| `sdr` | either; `sdr = 1` is the slower test mode of T-02, independent of the loopback | either |

Two consequences, stated plainly because they are easy to get wrong:

1. **`l1 = 1` is not L1.** It is a *digital-only* loopback of the datapath: each RX slice
   samples its own `tx_wire` inside the module, so no I/O cell, pad, ESD structure or
   route is in the path. The round-trip and decoy tests support the digital bypass only.
   Both electrical paths use `l1 = 0`. A group OE tied high would pass every bypass test.
   The proposed T-29 RTL check must exercise the outbound group OE (#484) and the
   electrical bench must observe its effect at the pads and paired receivers (#446).
2. **L1 and L2 are not two runtime states of one group (interpretation narrowing of T-29).**
   Which loopback a group offers is fixed when the die is routed and the part is bonded. Per
   source group, the tester enables its TX drivers and observes the paired RX group.
   A group can offer both paths on **one** pin only through an analog
   select at that node, which is the in-cell mux rejected below. Both paths can instead be
   built on **separate** pins, with duplicated pads and cells per path, so the strict reading
   ("every group can choose L1 or L2") is buildable. The historical drawn data cell used the
   full target pitch (55 µm) and area (5,500 µm²); those dimensions come from the
   antenna-diode layout and **are not a current measurement**: the `diodevdd_2kv` redraw
   and its fresh measurement are open (#435), and the generated T-22 and T-23 rows read
   `not-yet-measured`. *If* the current cell keeps the old dimensions, two such cells side by
   side would consume 110 µm of column and 11,000 µm² per duplicated wire, which would exceed
   the 5,500 µm² T-23 target and fit the 14,400 µm² fallback, and twenty duplicated data
   wires would occupy 2.2 mm of column before spares and clocks. Those figures are
   **estimates conditional on the old dimensions**; whether the duplication fits on the
   current layout is **unverified** until #435 measures it. The proposal declines the
   footprint and the extra pads on cost, with that cost unestablished.
   [Historical layout measurements](../../layout/stats/t22-t23.json)

   Declining that cost narrows the ratified phrase "both selectable per wire group". `test-configuration.md`'s
   T-03 row (L1 "the subset the seat holds", L2 "the pads the package allows") bounds each
   setup's wire count by a different constraint and is consistent with this narrowed reading,
   but does not by itself force the sets to be disjoint. Adopting this narrowed interpretation
   therefore requires human ratification of this decision record (DR-0001). The table cells of
   `spec/target-spec.md` are left unedited; if ratification rejects the narrowing, the
   alternatives are building separate L1 and L2 pad sets or invoking T-29's ratified "L1 only"
   fallback through a separate spec-change decision record.

   **A whole-channel build gives one electrical turnaround; a split assignment gives both
   on different wires.** If every outbound pin of a build is routed L1, or every one is
   bonded L2, the tester has one electrical mode on that part. After an L2 failure it cannot
   repeat L1 on the same pins to separate a package fault from an I/O-cell fault.

   **Split assignment (priced here, chosen by the operator under #182).** Decision 2 already
   keeps the L1-routed and L2-bonded pins disjoint, and `test-configuration.md` T-03 bounds
   each setup's wire count separately ("the subset the seat holds", "the pads the package
   allows"). A single build can therefore route some existing TX/RX pairs on die (L1) and
   bond the others through the package (L2) with **no extra pad and no extra cell for data** (clock coverage is the exception, below):
   each pair is one TX and one RX cell either way, and only the route or bond differs.
   - *Coverage.* Wires routed L1 are not bonded, so each mode covers fewer wires than
     a whole-channel build: L1 covers the routed subset and L2 the bonded subset, and the
     two sum to the 22 outbound / 22 inbound wires. The split of the 20 data wires and
     the clock pair between modes is not designed here (#182).
   - *Clock coverage.* T-04 supplies one CLK/CLKB pair per direction, and the column
     generator places that pair once, among 20 data and two spare slots. With disjoint
     fixed routes the pair takes one path only: routed through L1, L2 data has no clock
     returned through the bonds; bonded for L2, L1 data has no clock returned through the
     on-die route. A shared sampling clock can still test the data on both paths, but
     forwarded-clock behavior is covered only on the path the clock actually takes.
     Covering it on both paths needs a second pair, which the existing pinout does not
     provide: that is extra or reassigned pins (the coverage that costs is for #182 to
     account), not something the split gives for free. Clock-lane loopback
     also remains outside the evidence regardless (the L1 bench's clock lanes use
     `aib_rx_inv` and `aib_tx_data`, not the clock cells).
   - *OE.* The outbound group is the unit that shares an OE. Enabling the subsets
     independently needs one OE per subset (at least two, plus the clock pair if it is
     split), where the whole-channel build needs one per group. The RTL does not yet
     expose group OE at all (#484), so the added cost is extra enable bits and routing at
     the wrapper, not a cell change. Tying the subset OEs together would drive the
     bonded pins whenever the on-die ones drive, and is the case #446 must fail.
   - *What it gives.* Both electrical paths are exercised on one die, on different wires,
     so a die-wide fault (supply, array skew, a cell defect common to the column) shows in
     both and a package-only fault shows in L2 alone.
   - *What it gives up.* Same-wire fault isolation: an L2 failure on a bonded wire cannot
     be re-tested through L1 on that wire, and a wire's I/O cell is only compared with
     other wires' cells. It also shrinks each mode's wire coverage.
   - *Not ruled out by a design constraint found here.* No constraint in the cells,
     pad ring or RTL excludes it; it is open for the operator and #182. This record
     therefore does not read "one build, one electrical turnaround" as a limit of
     the design, only of a whole-channel assignment.
   The strict reading, with both paths on **the same wire**, remains the
   duplicated-pad option above, with its unestablished cost.

   OCP BoW describes intra-slice loopback using the TX tristate switches at the bumps.
   That provides a precedent for keeping the bump load low. AMD's serial JESD204 PHY
   exposes four selectable PCS/PMA turnarounds. Synopsys advertises die-to-die and loopback
   tests for its UCIe MTR IP without specifying per-wire-group selection. These features
   show the coverage a tester can select on those interfaces. Whether the fixed AIB
   route provides adequate fault isolation remains a ratification decision.
   [OCP BoW 2.0, §17.2](https://www.opencompute.org/documents/bow-specification-v2-0d-final-pdf/) ·
   [AMD PG198, transceiver control](https://docs.amd.com/r/en-US/pg198-jesd204-phy/Transceiver-Control) ·
   [Synopsys UCIe MTR IP](https://www.synopsys.com/solutions/silicon-lifecycle-management/structural-monitors/slm-ucie-mtr-ip.html)

## Decision

1. **No loopback mux is added to any cell in `design/`, and no cell revision is made.**
   The analog loopbacks are configurations of the existing cells, exactly as DR-0009 and
   `test-configuration.md` define them.
2. **Narrowed interpretation of "both selectable per wire group"**: resolves as tabulated
   above. Enable the outbound 22-wire group's TX drivers and compare the bits received
   on the paired inbound group. Keep the L1-routed pins and L2-bonded pins disjoint.
   A permanent on-die route across an L2 pair would shunt the package loop. Replacing runtime
   L1/L2 selection with this fixed path requires human ratification (DR-0001).
3. **T-29 electrical selection still needs RTL and SIM evidence.**
   - The RTL tests `l1_round_trip_ddr`, `l1_round_trip_sdr` and `l1_ignores_rx_wire`
     in `verification/test_datapath.py` exercise the internal RX source mux and
     serializer/deserializer. Their results in `signoff/attest/item5-digital/fv_datapath_n20.json`
     support the bypass only. The RTL check for independent control of each source
     group's OE is open (#484). Issue #446 covers pad release and received bits.
   - **Current L1 `SIM` leg is missing (#446).** The 135-corner
     `sim/channel-eye/records/20261130T195241Z-l1/` run used pad `4de31ffa`,
     `tb_body.inc` `def72463` (TX behind `XResd`) and `cfar=0.1 pF`. The committed
     L1 bench uses the DR-0034 pad `415582ef`, direct TX drive (`00f413a5`) and
     `cfar=0`. The archived sweep supplies historical context for the three R/C
     settings and supersedes `20261113T105218Z-l1`.
   - `SIM` leg, L2: the current-cell, direct-drive record `sim/channel-eye/records/20261205T113137Z-tc/`
     (**supporting only, scope TC**: DR-0034 pad `415582ef`, `tb_body.inc` `00f413a5` with
     `Xtx` driving `txp` directly, 45 corners, `klt` exit 3). T-09 **fails at
     `mos_ff`/1.32 V/−40 °C** on all four pins (`8` of `720` T-09 checks fail: four peak
     overshoot failures — `0.2692 × VOS` on `c`, `0.2678` on `cb`, `0.2676` on `a`/`b` against
     `0.25 × VOS` — and four cumulative-time checks integrating the 127 ns window, totaling
     `0.96 ns` on `a`/`b` and `1.89–1.92 ns` on `c`/`cb`; the longest single excursion is
     unmeasured in this record), matching `test-configuration.md`'s prediction ("Q ≈ 2, tens of
     percent, expected to fail; reported"). As `test-configuration.md` states, that overshoot is a property of the
     wire-bond configuration, not a reason to relax T-09 or change the cell. The earlier
     `20261110T083756Z-tc` record is historical for both T-09 and T-29. Its
     `0.0058 × VOS` (zero failures) came from the overdamped pre-`2707563` wiring.
   The L1 and L2 records' T-01 edge counts are not cited: a complemented PRBS keeps every
   edge, so an edge count cannot show that bits were received correctly, and neither loopback
   request grades it (`d7bb6b3`). The live CH requests grade sampled DOUT against the launched bits (#499).
   All T-29 entries are supporting results at **TC**
   scope, and T-29 remains `not-yet-measured` (#446).
4. **No table cell in `spec/target-spec.md` is edited**, and no numeric limit in any other
   row changes. T-29 retains both L1 and L2 in its Target cell, `L1 only` as its Fallback,
   `RTL`/`SIM` verification, `PVT-FULL`, and `TC` scope; the only requirement change is
   Decision 2's narrowed interpretation of "both selectable per wire group", which is gated
   on human ratification of this record.

## Alternatives rejected

- **A loopback mux inside the I/O cell** (a mode input on `aib_tx_data` / `aib_rx_data`,
  or a new cell revision). DR-0009 and `test-configuration.md` define L1 by its
  on-die route and L2 by its wire bonds. Both paths use the existing I/O cells.
  A pin-side mux would add transistor and routing capacitance at the node T-24 limits.
  The historical `dpantenna` cells left only 7.58 fF there at VDDIO; the DR-0031 `diodevdd_2kv`
  data receiver left 44.20 fF, the current DR-0034 data receiver (`XDp2 = diodevdd_2kv`)
  leaves only 13.43 fF (86.57 fF schematic, ~108.9 fF with pad landing), and the composite
  TX+RX pin (110.89 fF) already exceeds the 100 fF limit (DR-0031, DR-0034). Determining whether a
  particular mux fits would require characterizing its load at each pad bias. It would
  also take area in the 55 µm-pitch cell and require new PVT-FULL, LVS and DRC checks.
- **Declaring the `SIM` half of T-29 a permanent gap.** Rejected: that would read as a
  relaxation of a ratified row when both loopbacks are simulable as configurations of the
  committed cells — L2 already was, and L1 is simulable by the committed `tb_l1.cir`
  (`0360240f`), which `records/20261206T110413Z-l1-nominal/` shows running at one nominal
  corner (supporting only; the PVT-FULL L1 rerun on current cells is open in #446).
- **A per-group runtime switch between L1 and L2.** Two ways to build it. (a) Both paths
  on one pin with an analog select: that select lands on the pin node, which is the mux
  above. (b) Duplicate pads and I/O cells per path, each path on its own pin: buildable,
  with the two-cell footprint estimated above (conditional on the old cell dimensions, #435). The historical composite-pin capacitance
  applies to a shared driver and cannot estimate the load of two independent drivers.
  A **split assignment** (some pairs L1-routed, the others L2-bonded, disjoint, no extra
  pad or cell) is a third, cheaper option that gives both paths on different wires and
  gives up same-wire isolation and, because the one clock pair takes one path, forwarded-clock
  coverage on the other path (and, under a disjoint split, data width per mode); it is priced in "Split assignment" above and left to
  the operator and #182, not declined. Declining the same-wire reading narrows T-29's "both selectable per wire group" as stated
  in Decision 2. If ratification rejects that narrowing, the alternatives are building the
  duplicated pad sets or invoking T-29's ratified **"L1 only" fallback** through a separate
  spec-change decision record.
- **Leaving it to #54.** #54 is the clock-path family; it recorded that the mux is absent
  and that T-29 was not claimable from that family, and decided nothing.

## What is not shown

- **The L1 route is not in layout.** `layout/gen_io_column.py` has no TopMetal2 loopback
  route. The bench samples three paired R/C settings (0.8/0.8, 1/1, 1.2/1.2).
  Resistance and capacitance each have their own ±20 % emulation tolerance, so mixed
  settings such as 0.8/1.2 remain untested. `test-configuration.md` requires the band to be
  confirmed by `klt extract` / `klt pex` on the real route, with an added explicit
  capacitor if the route alone is short of the model's C. That check is owed and is filed as **#182**,
  not done here.
- **The route's inductance is not reproduced** (DR-0009 "Limits"): `tb_l1.cir` sets
  `l_mm = 0`. A real TopMetal2 line has inductance; this bench does not model it. With
  `l_mm = 0` the link is a pure RC ladder, which cannot overshoot. At the channel model's
  L, Z0 = sqrt(L/C) is about 50 ohm. Damping also depends on the 16.5 ohm route
  resistance and driver impedance (T-08 target 40–80 ohm). A claim about ringing on
  a fabricated route needs its parasitic inductance and those terminations. The historical L1 readings describe excursions on the RC bench.
  The live L1 request reports the peaks and the longest single excursion (#501) for each pin and polarity.
  A physical-route T-09 grade requires the route parasitics and a per-excursion duration.
- **The far-end term in the archived run is the model's.** The run's `tb_l1.cir` keeps the channel model's default
  `cfar = 0.1 pF`, on top of the real cells' own pin capacitance, as the archived
  `20261130T195241Z-l1` run did, so that run over-counts the pin load by that term.
  The live `tb_l1.cir` now sets `cfar=0`, as `sim/harness/channel_link.inc` does when
  `tb_ch.cir` connects the real cells, so a #446 rerun does not double-count it.
- **The outbound group still needs RTL output-enable control (#484).** The TX cell has
  an `OE` pin. The wrapper exposes repair controls and the datapath exposes `sdr` and
  `l1`. Issue #484 must verify that each outbound group's OE follows its own control.
- **The #446 test needs two separate single-channel fixtures under Decision 2, or one
  split-assignment fixture if the operator chooses it (#182).**
  Instantiate one source group A with its own TX and RX cells and the fixed L1 RC route.
  Instantiate a second source group B with separate TX and RX cells and the L2 bond
  network. These two simulated channel instances supply the two independent OEs.
  Use current cells, set `l1 = 0` when sampling through RTL, and drive distinct known
  sequences. Enable A while B is disabled, then swap. At the active receiver compare
  sampled DOUT bits with that source's sequence. At the inactive source set **OE low,
  PUN high, PD low**, keep toggling DIN, and verify that an external weak bias holds
  PAD. Those levels turn off the driver and both independent weak pulls
  (`design/aib_tx_data.spice`, `sim/dc-static/tb_pin.cir`). Tying the OEs together
  must fail isolation. Complementing the expected bits must fail the sequence check.
  This verifies independent fixture controls and each fixed path. It cannot demonstrate
  switching paths or isolating package faults on the *same wire*. A split-assignment
  build exercises both paths on one die on different wires, with the same checks applied
  per subset; it too gives up same-wire isolation, and its one clock pair is covered on one path only (see "Split assignment").

  Both archived benches held the TX enables high. The November 30 L1 run used
  superseded cells. The December 5 L2 run measured pin excursions on current cells.
  T-29 stays `not-yet-measured` pending ratification and the RTL and electrical checks.
- **No silicon.** T-29 is TC-scoped: it is what a part *could* show. Every number cited
  for it today is simulated or an RTL functional result.
- **Clock-lane loopback** remains outside the evidence. The L1 bench's clock
  lanes use `aib_rx_inv` (the receiver `aib_rx_clk` instantiates) and `aib_tx_data`, not
  the `aib_tx_clk` / `aib_rx_clk` cells themselves. A claim about the forwarded
  clock in #446 needs the actual clock driver and receiver on each fixture.

## Effects on other work

- #501 (merged as #503) grades the longest individual T-09 excursion. The archived
  cumulative-time checks cited above predate it and cannot determine the per-excursion
  duration; `records/20261206T080342Z-tc/` measures it for L2 (28-30 ps at the failing
  corner), and the L1 request now emits `t09_longest_*`.

- `rtl/aib_datapath.v`'s port named `l1` denotes the digital select, not the spec's L1,
  and the module has no L2 control. Renaming the port and documenting the absence of an
  L2 control is RTL work and is **filed as #181, not done here** (this record does not change
  `rtl/`). `scripts/ci/gen_item6_digital.py`'s T-29 reason text, which claimed both modes
  are selected by RTL control inputs, is corrected by the pull request carrying this
  record because it is a generated signoff input, not design.
- The TopMetal2 L1 route in `layout/` and its `klt extract` / `klt pex` R/C check are
  owed by this record and filed as **#182**.
- #499 implemented the sampled-bit T-01 grade in the CH requests. Both loopbacks
  report the edge count. #446 covers received-bit correctness in the L1 and L2 fixtures.
- If a later decision adopts an in-cell mux after all, T-24 (DR-0017, DR-0018, DR-0031, DR-0034), T-22/T-23
  and the LVS references move with it, and the L1 record here would be superseded rather
  than amended.

## Tool friction

The archived T-09 bench integrates time above threshold across the measurement
window. Issue #501 tracks measuring the longest contiguous excursion per pin.
The `corners.params` axis of `klt sim` carried the three paired R/C settings
directly (`alterparam` + `reset`), and `klt sim` rejects a `corners.params` name that no
top-level `.param` declares, so a silently-ignored sweep is not a risk here.
