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
- **The controls are per-instance.** `aib_datapath #(N)` takes one `sdr` and one `l1` for
  all N slices (`rtl/aib_datapath.v` lines 14-15, the `generate` loop lines 23-31). One
  instance is one direction's wire set: N = 20 data wires per forwarded clock (T-03,
  and `N_WIRES = 20` in `sim/channel-eye/gen_channel_eye.py`), N = 8 the fallback.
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

**A wire group is one direction's wire set sharing one forwarded clock**: 20 data wires
(T-03 target; 8 in the fallback) plus that direction's 2 spares (T-05), driven by one
`aib_datapath` instance. The repo already uses that granularity everywhere — the
forwarded clock per direction (T-04), the energy share over `N_WIRES = 20` (T-26), the
per-direction spares (DR-0016).

**Selection is at the wire group, and it is a configuration choice, not a cell mode.**
For a group:

| | L1 (on-die) | L2 (wire bond) |
|---|---|---|
| Physical path | TopMetal2 route from the group's TX pins to its RX pins, sized to `CH-3MM-RC` R and C within ±20 % | the group's TX bond pads out through bond wire, package trace and a second bond wire to its RX bond pads |
| How a group is put in it | the route is built for that group in layout; the group's TX is enabled (`OE` = 1) and its RX pins are read | the group's pads are bonded in a loop; the group's TX is enabled and its RX pins are read |
| How a group is taken out of it | the group's TX is tristated (`OE` = 0, T-28), so nothing on the group is driven from this die | as L1 |
| RTL control state | `l1 = 0` — the RX slices must sample `rx_wire`, i.e. the **real RX cell output**, for the analog path to be in the measurement | `l1 = 0`, for the same reason |
| `sdr` | either; `sdr = 1` is the slower test mode of T-02, independent of the loopback | either |

Two consequences, stated plainly because they are easy to get wrong:

1. **`l1 = 1` is not L1.** It is a *digital-only* loopback of the datapath: each RX slice
   samples its own `tx_wire` inside the module, so no I/O cell, pad, ESD structure or
   route is in the path. It is legitimate evidence — of the select function and of the
   serializer/deserializer round trip — and it is what the `RTL` half of T-29 covers. It
   is **not** evidence of the L1 electrical path and is never cited as such. The port
   name is misleading; renaming it is RTL work outside this record (see "Effects on other
   work").
2. **L1 and L2 are not two runtime states of one group (interpretation narrowing of T-29).**
   Which loopback a group offers is fixed when the die is routed and the part is bonded. Per
   group, "selectable" resolves to whether that group is in loopback at all (its `OE`, and
   which group you drive and read), at the granularity of one `aib_datapath` instance. The
   reason is the pin node. A group can offer both paths on **one** pin only through an analog
   select at that node, which is the in-cell mux rejected below. Both paths can instead be
   built on **separate** pins, with duplicated pads and cells per path, so the strict reading
   ("every group can choose L1 or L2") is buildable; it is declined here on cost (pad count,
   T-22/T-23 area, and the ~92–111 fF of composite TX+RX+ESD pad load per extra pin measured in
   `sim/dc-static/records/20261123T211634Z/report.json` if a pad pair shares one driver), not
   on impossibility. Declining a buildable reading on cost **narrows** the ratified phrase
   "both selectable per wire group" rather than merely restating it. `test-configuration.md`'s
   T-03 row (L1 "the subset the seat holds", L2 "the pads the package allows") bounds each
   setup's wire count by a different constraint and is consistent with this narrowed reading,
   but does not by itself force the sets to be disjoint. Adopting this narrowed interpretation
   therefore requires human ratification of this decision record (DR-0001). The table cells of
   `spec/target-spec.md` are left unedited; if ratification rejects the narrowing, the
   alternatives are building separate L1 and L2 pad sets or invoking T-29's ratified "L1 only"
   fallback through a separate spec-change decision record.

   L1 and L2 are test-chip bring-up features, not catalog features of the channel. In any
   comparison with another part's loopback, state where the signal turns around: L1 turns
   around at the RX pin of the same die after an on-die route, L2 after bond wires and a
   package trace, and the digital `l1 = 1` path turns around inside the datapath.

## Decision

1. **No loopback mux is added to any cell in `design/`, and no cell revision is made.**
   The analog loopbacks are configurations of the existing cells, exactly as DR-0009 and
   `test-configuration.md` define them.
2. **Narrowed interpretation of "both selectable per wire group"**: resolves as tabulated
   above — a per-group enable and observation at the granularity of one `aib_datapath`
   instance (one forwarded clock's worth of wires), with the loopback a group offers fixed
   by its route and bond. This narrows the strict reading (per-group runtime choice between
   L1 and L2, which is buildable with duplicated pads/cells and declined on cost) and takes
   effect only upon human ratification of this record (DR-0001).
3. **The two halves of T-29 are cited separately and never substituted for each other.**
   - `RTL` leg: the digital select function, `verification/test_datapath.py`
     (`l1_round_trip_ddr`, `l1_round_trip_sdr`, `l1_ignores_rx_wire`), recorded in
     `signoff/attest/item5-digital/fv_datapath_n20.json`. This is the `l1 = 1` digital
     path; it contains no I/O cell.
   - `SIM` leg, L1: `sim/channel-eye/tb_l1.cir` and its 135-corner record `sim/channel-eye/records/20261130T195241Z-l1/` (**historical, supporting only**: run on the superseded 4.5 µm `dpantenna` pad cell (`aib_pad_esd.spice` `4de31ffa`) and the `tb_body.inc` that connected `Xtx` to `txi` behind `XResd` (`def72463`), before `DR-0031` (`2be70f1`), `DR-0034` (`69334dd`) and `2707563`; current-cell reruns are open in #446 / #435; it supersedes `20261113T105218Z-l1`) — PVT-FULL ×
     the route's −20 %, nominal and +20 % R/C points, through the real
     `aib_tx_data` / `aib_pad_esd` / `aib_rx_data` cells.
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
     `20261110T083756Z-tc` record is superseded for T-29 (still retained as a historical
     entry under T-09 until #435 re-cites T-09): its `0.0058 × VOS` (`0` fails)
     was an artifact of pre-`2707563` `tb_body.inc` wiring `Xtx` behind `XResd` and
     overdamping the loop.
   The L1 and L2 records' T-01 edge counts are not cited: a complemented PRBS keeps every
   edge, so an edge count cannot show that bits were received correctly, and neither loopback
   request grades it (`d7bb6b3`). The CH requests (`request_ch_1g.json`,
   `request_ch_spread_1g.json`, and the DR-0034 T-16 requests) still grade `t01_dout_edges_{a,b}`
   on `main` (updated to the lag-safe 57-edge window in #494); dropping or replacing CH's
   edge-count T-01 grading so #435 does not cite a pass on that metric is filed as **#499**
   rather than changed in this T-29 record. All T-29 entries are supporting results at **TC**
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
  committed cells — L2 already was, and L1 is by this record's testbench.
- **A per-group runtime switch between L1 and L2.** Two ways to build it. (a) Both paths
  on one pin with an analog select: that select lands on the pin node, which is the mux
  above. (b) Duplicate pads and I/O cells per path, each path on its own pin: buildable,
  so the strict reading is not impossible. Rejected on cost: roughly double the pad count
  and I/O-cell area (T-22/T-23), and if the two pads share a driver, ~92–111 fF of extra
  composite TX+RX+ESD pad load (`sim/dc-static/records/20261123T211634Z/report.json`).
  Declining this buildable reading narrows T-29's "both selectable per wire group" as stated
  in Decision 2. If ratification rejects that narrowing, the alternatives are building the
  duplicated pad sets or invoking T-29's ratified **"L1 only" fallback** through a separate
  spec-change decision record.
- **Leaving it to #54.** #54 is the clock-path family; it recorded that the mux is absent
  and that T-29 was not claimable from that family, and decided nothing.

## What is not shown

- **The L1 route is not in layout.** `layout/gen_io_column.py` has no TopMetal2 loopback
  route, so the ±20 % R and C band the testbench sweeps is a *declared* emulation
  tolerance, not an extracted one. `test-configuration.md` requires the band to be
  confirmed by `klt extract` / `klt pex` on the real route, with an added explicit
  capacitor if the route alone is short of the model's C. That check is owed and is filed as **#182**,
  not done here.
- **The route's inductance is not reproduced** (DR-0009 "Limits"): `tb_l1.cir` sets
  `l_mm = 0`. A real TopMetal2 line has inductance; this bench does not model it. With
  `l_mm = 0` the link is a pure RC ladder, which cannot overshoot. At the channel model's
  L, Z0 = sqrt(L/C) is about 50 ohm against 16.5 ohm of series R, and the 30 ps time of
  flight is much longer than the 5 ps RC, so L sets the ringing. **The L1 T-09 pass
  therefore bounds no ringing mechanism**; it bounds the RC-only excursion. The T-09
  entry carries this caveat in `row-evidence.json`.
- **The far-end term in the archived run is the model's.** The run's `tb_l1.cir` keeps the channel model's default
  `cfar = 0.1 pF`, on top of the real cells' own pin capacitance, as the archived
  `20261130T195241Z-l1` run did, so that run over-counts the pin load by that term.
  The live `tb_l1.cir` now sets `cfar=0`, as `sim/harness/channel_link.inc` does when
  `tb_ch.cir` connects the real cells, so a #446 rerun does not double-count it.
- **No RTL control drives the per-group enable.** Decision 2 resolves "selectable" onto
  `OE`, but `grep -i '\boe\b' rtl/` returns nothing, while T-28's verification leg
  includes `RTL` (control). This record flags the missing L2 control and, equally, this
  one. It is filed as #484; #446 is the test and #181 the `l1` rename.
- **Per-group enable and observation remain unverified.** The L1 and L2 runs held
  all TX enables high. L1 counted edges and checked pin excursions. L2 (`20261205T113137Z-tc`)
  uses the current DR-0034 cells and direct-drive `tb_body.inc` and confirmed L2's expected
  T-09 overshoot failure, while the L1 record (`20261130T195241Z-l1`) is historical
  (pre-DR-0031, pre-DR-0034 and pre-`2707563`). Even under the narrowed interpretation
  proposed here, T-29 needs a current-cell test that enables two groups in turn, compares
  the received bits on each active path to the transmitted sequence, and verifies the other
  group stays disabled (#446).
- **No silicon.** T-29 is TC-scoped: it is what a part *could* show. Every number cited
  for it today is simulated or an RTL functional result.
- **Clock-lane loopback** remains outside the evidence. The L1 bench's clock
  lanes use `aib_rx_inv` (the receiver `aib_rx_clk` instantiates) and `aib_tx_data`, not
  the `aib_tx_clk` / `aib_rx_clk` cells themselves.

## Effects on other work

- `rtl/aib_datapath.v`'s port named `l1` denotes the digital select, not the spec's L1,
  and the module has no L2 control. Renaming the port and documenting the absence of an
  L2 control is RTL work and is **filed as #181, not done here** (this record does not change
  `rtl/`). `scripts/ci/gen_item6_digital.py`'s T-29 reason text, which claimed both modes
  are selected by RTL control inputs, is corrected by the pull request carrying this
  record because it is a generated signoff input, not design.
- The TopMetal2 L1 route in `layout/` and its `klt extract` / `klt pex` R/C check are
  owed by this record and filed as **#182**.
- `sim/channel-eye/gen_channel_eye.py`'s CH requests (`request_ch_1g.json`,
  `request_ch_spread_1g.json`, and the DR-0034 T-16 requests) still grade `T-01` using
  `t01_dout_edges_{a,b}` even though this record declares an edge count non-probative of
  correct bit reception; resolving CH's T-01 grading before or alongside #435 is filed as
  **#499**.
- If a later decision adopts an in-cell mux after all, T-24 (DR-0017, DR-0018, DR-0031, DR-0034), T-22/T-23
  and the LVS references move with it, and the L1 record here would be superseded rather
  than amended.

## Tool friction

None new. The `corners.params` axis of `klt sim` carried the route's ±20 % R/C band
directly (`alterparam` + `reset`), and `klt sim` rejects a `corners.params` name that no
top-level `.param` declares, so a silently-ignored sweep is not a risk here.
