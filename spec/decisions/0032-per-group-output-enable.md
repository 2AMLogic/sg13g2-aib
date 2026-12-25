# DR-0032: the per-group output enable is an input at the wire group's pins, not a register

**Status**: proposed; ratified by the merge of the pull request that carries it (DR-0001).
**Rows**: T-28. The bench models data-pin release for the “tristate only” fallback.
On the design RTL it shows that the serializer keeps running with `oe = 0` and that
`rx_follows_pins` recovers external data with `dig_loop = 0`. Verification of the
integrated output-enable and pull controls remains open. T-29 supplies the per-group
granularity. This record adds integration notes to the T-28 and T-29 rows.
Filed from #484, the finding F4 of the EE ratification key on #188.
**Amended by [DR-0036](0036-weak-pull-selection.md)** (#487): the bench has six tests since the
pull selection was added, and the two controls below now fail 1 of 6 and 6 of 6, the same tests.
The per-test results in this record are unchanged.

## Context

T-28 ("Tristate and weak pulls on every pin") lists `RTL` (control) among its verification
legs, and T-29 asks for loopback selection "per wire group". DR-0033 (proposed in #188, open)
would map that selection onto the group's `OE`: a group is put in loopback by enabling its
TX and taken out by tristating it. That mapping is #188's, not this record's. No RTL
carried such a control.
`git grep -niE '\boe\b|output.?enable|tristate' -- rtl` returns nothing on `main` @
`b748ba5`, and `rtl/aib_datapath.v`'s only controls are `sdr` and `l1` (lines 14-15).

What exists on `main` @ `b748ba5` (2026-12-04):

- **The cell has the enable.** `design/aib_tx_data.spice` line 2:
  `.subckt aib_tx_data DIN OE PUN PD PAD VDDIO VSS`. `OE` gates the predriver (the `OEB`
  inverter, the `GP` NAND and the `GN` NOR), so with `OE` = 0 both output devices are off
  and `PAD` is left to the weak pulls `PUN` and `PD`. `DIN` is an input either way.
- **The drawn column already has one `OE` per direction.** The assembled LVS reference
  (`layout/lvs/gen_reference.py`, `build()`, top `aib_io_column`) ties its 24 TX units to
  one shared `OE`, the clk/clkb pair included.
- **The electrical benches hold it high.** The data lane's `Xtx` ties `OE` to
  the supply rail. At the reviewed revision (`a5e074fb`), the instance in
  `sim/channel-eye/tb_body.inc` reads `Xtx din vtx vtx 0 txp vtx 0 aib_tx_data`.
  #446 is the test that would release a group.
- **T-28's `SIM` legs are recorded; the control is not.** `measurements/row-evidence.json`
  cites the pull-strength and leakage legs and notes "T-28's tristate and pull *control*
  is the RTL leg, not this record".
- **The five RTL files are pinned into the netlist chain.** `scripts/ci/check_design_sources.py`
  hashes `aib_tx_slice.v`, `aib_rx_slice.v`, `aib_datapath.v`, `shift_redundancy.v` and
  `aib_channel_dir.v` together against the synthesis report's provenance and fails CI on
  any difference ("re-synthesize"). The routed netlist and SDF below that report are
  themselves pinned by sha256 (`verification/klt/run_evidence.py`, `PNR_SHA256`), and the
  datapath benches' test counts are fixed in `scripts/ci/check_local.sh`.

## Decision

1. **The per-group output enable is an input port, `oe`, one per wire group, not a
   register.** A wire group is one `aib_datapath` instance: the N wires that share one
   forwarded clock (N = 20, 8 in the T-03 fallback, 22 with the T-05 spares in
   `aib_channel_dir`). `oe` = 1, the group's TX pins
   follow the serializer; `oe` = 0, they are released. The basis is T-29's own
   "selectable per wire group" in [Table 2](../target-spec.md#table-2-channel-timing-io-cell)
   and the drawn column's shared `OE` for its 24 TX units. This choice does not depend on
   #188. The proposed mapping of L1/L2 selection onto `OE` is DR-0033's, attributed to
   #188 (open); if #188 changes, this placement stands.
2. **`aib_wire_group` models the port at a group's pins.** It instantiates
   `aib_datapath #(N)` directly. At integration the enclosing top must route a separate
   `oe` input to the TX column alongside the 22 wires from `aib_channel_dir`.
   That synthesized block contains the T-05 remaps. Instantiating the demonstration
   wrapper in its place would omit them.
3. **The release is modelled where the hardware has it.** `tx_pin = oe ? tx_wire : z`.
   The serializer output `tx_wire` is the cells' `DIN` and stays two-state, as it does in
   the cell. By inspection of `aib_datapath.v`, the `dig_loop = 1` digital loopback
   samples `tx_wire` ahead of the pins, independently of `oe`. All wire-group tests
   exercise `dig_loop = 0`. The wrapper exposes the select as `dig_loop` (#181's
   name for it) and maps it to the datapath's
   unchanged `l1` port, so the five hash-pinned sources stay intact.
4. **The integration connects each group's `oe` to its column's shared `OE`.** A low
   level releases all 24 TX drivers together, including the 20 data drivers, the two spares
   and both forwarded-clock drivers (CLK and CLKB). The integration must supply a known low
   at power-up and throughout reset, as required by the
   [wire-group integration requirements](../test-configuration.md#wire-group-integration-requirements).
   No committed netlist joins these blocks yet.
5. **The caller controls release during reset, and the column's OE source must enforce it.**
   `rst_n` resets the datapath. The wrapper uses `oe` directly, so asserting reset with
   `oe = 1` still enables the drivers: in a one-lane Icarus probe with `rst_n` low,
   changing only `oe` gave `oe = 0, tx_pin = z`, then `oe = 1, tx_pin = 0`. The bench
   supplies `oe = 0` to both groups and checks each data bus three times during reset in
   `start()`. The `both_released` test keeps both enables low after reset.
   A gate such as `oe & rst_n` depends on a valid reset signal and cannot establish
   the physical `OE` voltage before the core powers up. One implementation uses
   an on-die pull-down on the column's `OE` with the core driver isolated until
   it can take over at a known low. The chip integrator owns the T-28 supply-ramp
   simulation and reset/enable RTL check in the
   [wire-group integration requirements](../test-configuration.md#wire-group-integration-requirements).
   Both await an integrated OE source. #487 owns the separate weak-pull controls.
6. **Select at most one weak pull, and only while the strong driver is released.**
   With `OE = 0`, the legal cell inputs `(PUN, PD)` are `(0, 0)` for pull-up,
   `(1, 1)` for pull-down and `(1, 0)` for neither. "Neither" is T-28's selectable
   no-pull mode, kept for externally driven or biased nets. With `OE = 1`, use `(1, 0)`.
   Forbid `(0, 1)` in all states. In `design/aib_tx_data.spice` that combination
   connects VDDIO to VSS through both pull resistors. On an otherwise undriven pad
   they form a divider near the RX reference, nominally VDDIO/2.
   The SG13G2 cell gates each pull directly from its input, so the integration must
   enforce this rule. It follows [sky130-io-ring GF.3](https://github.com/2AMLogic/sky130-io-ring/blob/053b0e9/spec/io-ring.md).
   The DC bench measures each pull separately. #487 owns the selection logic, its
   reset setting, and RTL checks of these rules at the column's shared pull inputs.
   **A released pad with both pulls off has no guaranteed level.** With `OE = 0` and
   `(PUN, PD) = (1, 0)` all four paths are off (`design/aib_tx_data.spice`, lines 4-21),
   and the data receiver has a supply-referenced threshold and no enable
   (`design/aib_rx_data.spice`, lines 3-9). On a loopback connection to the active
   receiver with no external drive or bias, the receiver input is then floating and the
   result is undefined. The DC record measures receiver thresholds, not this node. So:
   `(1, 0)` with `OE = 0` is permitted while an external driver or bias guarantees the
   level the receiver needs, including an externally driven receiver whose pad is set
   above or below the threshold. The integration must select a pull when the pad would
   otherwise float and the receiver needs a defined idle level. The standby pull-down
   rule below is unchanged. Sibling [sky130-io-ring GF.2](https://github.com/2AMLogic/sky130-io-ring/blob/053b0e9/spec/io-ring.md)
   specifies an input enable that holds the core-side input at a defined level; the SG13G2
   receiver is always enabled and has no such gate, so the integration, not the cell, owns
   the defined-idle-level obligation. GF.3 is the precedent for pull mutual exclusion
   only. The floating-input case is not verified here; it is assigned to #487's selection
   logic and its checks, and to the electrical test (#446).
   For the released standby option in AIB 1.2 §3.1.1, the pad also needs the weak
   pull-down. Within an enabled group, an unused data lane can instead drive low
   by sending zero on both serializer phases (§§2.1.9, 3.1.1).

## Evidence

The bench `verification/test_wire_group.py` through `verification/klt/wire_group.json`
(pinned klt 0.9.0, Icarus) exercises two
`aib_wire_group #(20)` instances with one `oe` each, `dig_loop = 0`, and a zero-delay wire from
each group's `tx_pin` back to its own `rx_pin`. A third test, `rx_follows_pins`, feeds each
group's `rx_pin` a known PRBS-7 pattern, phased differently from the group's own TX data,
and requires the recovered words to follow it at a single lag, so a receive path that does
not come from `rx_pin` fails. The `z` observations below are outputs of the unsynthesized
wrapper's conditional assignment at N = 20. The same tests run at N = 8 and N = 22
via `wire_group_n8.json` and `wire_group_n22.json`. The bench supplies both enables.
The integrated OE driver and the physical pad voltage require separate verification.

| Window | Enabled group | Released group |
|---|---|---|
| 1 | `a`: PRBS-7, 381 words, bit-exact through the pins at one lag (2 cycles) | `b`: every pin `z` at all 396 readings, while its serializer output took 128 values |
| 2 | `b`: the same, lag 2 cycles | `a`: every pin `z` at all 396 readings, 127 values |
| during reset | neither | `a` and `b`: every pin `z` at three reads each while `rst_n` is low (`start()`) |
| after reset | neither | `a` and `b`: every pin `z` at all 396 readings each, 128 values each |
| `rx_follows_pins` | neither (`rx_pin` fed from outside, `dig_loop = 0`) | both groups' recovered words follow the pin pattern, not their own TX data |

After the enables settle for 1 ns, the bench also records each pin change during
the traffic windows. All three tests
pass with independent enables (exit 0). Both negative controls exit 3.

- With `INJECT_TIED_OE`, group b follows group a's enable and drives on all 1,181
  readings in the first window of `groups_alternate`. Only that test fails (2/3 pass).
- With `INJECT_NO_RELEASE`, all three tests fail at the first pin read in `start()`
  (0/3 pass). Group a drives during reset with `oe = 0`, before any traffic window.

## Alternatives rejected

- **A register.** Nothing writes it: this design has no control-register path, and T-29's
  basis says the JTAG-style test provisions of AIB 1.2 §5 are not adopted. Every existing
  control (`sdr`, `dig_loop`, and `aib_channel_dir`'s `tx_en`/`tx_pos`/`rx_en`/`rx_pos`) is a
  per-instance input. A register would need a write interface, an address, a clock-domain
  statement and synthesized state inside a netlist whose inputs are hash-pinned, for no row
  that asks for it. With an input port, the integration supplies the defined low level
  through reset and keeps it low until the group should drive. The ratified
  [sky130-io-ring GF.1 output-enable row](https://github.com/2AMLogic/sky130-io-ring/blob/053b0e919fa300aa904db5960826b32de2842f8f/spec/io-ring.md#L64)
  likewise specifies a core-side OE input that releases the pad when inactive.
- **`oe` on `aib_datapath`, with the release inside `aib_tx_slice`.** Rejected on where the
  hardware puts it. The tristate buffer is the `aib_tx_data` output stage; the serializer
  output is `DIN`, which the cell keeps reading while released. A `z` on `tx_wire` would
  also cut the `dig_loop = 1` loopback, whose tap is ahead of the cells, and put a three-state
  net into a standard-cell netlist. It also edits the synthesized RTL: re-synthesis,
  re-place-and-route and the item 5 and item 7 re-citations (the #247 re-synthesis was
  PR #465, and #466's clean-up was PR #468), which this issue does not carry.
- **`oe` on `aib_datapath` as a pass-through to a `tx_oe` output.** The same netlist
  cascade, and the RTL would hold no function to test: the bench could only check that a
  wire connects, which says nothing about the pins.
- **A per-wire enable.** T-29 selects per wire group, a group is one
  `aib_datapath` instance, and the drawn column shares one `OE`. No row asks for per-wire
  tristate.

## What this does not show

- **Not the cell.** `tx_pin`'s `z` stands for a released `aib_tx_data` output stage. The
  cell's leakage and pull strength are T-28's `SIM` leg
  (`sim/dc-static/records/20261205T073331Z/`). The pin model omits both weak pulls.
- **Not the clock lane.** The drawn column exposes one `OE`, shared by all 24 TX inverter
  connections (`rg -c '^Mt[0-9]+tx_Mi1p_f0 \S+ OE ' layout/lvs/aib_io_column.ref.spice`),
  and both `aib_tx_clk` drivers use that same `OE` (`design/aib_tx_clk.spice` lines 4 and 5).
  This constrains T-29 loopback on the drawn column. Releasing a group's data drivers
  also stops it driving CLK and CLKB. Independent clock drive would require a separate
  clock enable net in the column. The RTL bench models only the strong data drivers.
  Clock release and weak-pull selection remain untested here.
- **Not an integration.** No netlist joins `aib_channel_dir` to the I/O cells.
  `aib_wire_group` is not synthesized, and `scripts/ci/check_design_sources.py` does not
  list it. The drawn TX column holds one group. Demonstrating the bench's
  two-group independence in hardware requires two separately wired column enables.
- **Not the electrical test.** #446 enables two groups through the real cells and compares
  received bits. This record gives that test its control and its name and cites nothing
  electrical.
- **Not T-29.** The granularity comes from T-29's "selectable per wire group" and the
  drawn column's single shared `OE`. The mapping of L1/L2 selection onto `OE` is
  DR-0033's proposal (#188, open when this was written) and is not decided here;
  T-29's own evidence is unchanged.
- **Signoff.** T-28's full control leg still needs evidence for the integrated
  enables and for pull selection (#487). Neither `signoff/block-manifest.json`
  nor `measurements/row-evidence.json` cites this behavioral model as that evidence.
  The counts above are reproducible CI results. There is no committed item 5
  digital verification envelope for these requests.

## Consequences

- New: `rtl/aib_wire_group.v`, `verification/tb_wire_group.v`,
  `verification/test_wire_group.py`, and the three width requests and two negative
  controls in `verification/klt/`.
- `scripts/ci/check_local.sh rtl` runs the bench (3 tests at each width) and both negative
  controls (exit 3 each); `scripts/ci/test_ci_guards.py` exempts the bench module as it
  does the other three.
- The signoff manifest identifies the synthesized datapath and the external column
  controls. The item 6 digital spec hash and generated signoff record reflect the
  annotated spec and corrected boundary.
- `aib_wire_group` already exposes `dig_loop` (#181's name), so that rename reaches only the
  datapath's internal `l1` port.
- The integration must connect the digital block to the I/O cells and verify that it
  drives the shared `OE` low from power-up through reset (points 4–5).
