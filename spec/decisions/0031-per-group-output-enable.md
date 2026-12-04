# DR-0031: the per-group output enable is an input at the wire group's pins, not a register

**Status**: proposed; ratified by the merge of the pull request that carries it (DR-0001).
**Rows**: T-28, partial `RTL` (control) coverage: data-driver release only. T-29 is the row whose "per wire group" resolves
onto this control. **Amends**: nothing. **No spec row, target, fallback, verification or
scope cell changes.**
Filed from #484, the finding F4 of the EE ratification key on #188.

## Context

T-28 ("Tristate and weak pulls on every pin") lists `RTL` (control) among its verification
legs, and T-29 asks for loopback selection "per wire group". DR-0019 (proposed in #188)
resolves that selection onto the group's `OE`: a group is put in loopback by enabling its
TX and taken out by tristating it. No RTL carried such a control.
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
- **The electrical benches hold it high.** `sim/channel-eye/tb_body.inc` line 20:
  `Xtx din vtx vtx 0 txi vtx 0 aib_tx_data`, with `OE` on the supply rail. #446 is the
  test that would release a group.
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
   follow the serializer; `oe` = 0, they are released. This is the granularity DR-0019
   resolves T-29 onto and the granularity the drawn column has.
2. **It lives on `aib_wire_group` (`rtl/aib_wire_group.v`), the module for one wire group
   at its pins**: the `aib_datapath #(N)` instance plus the enable of the group's TX
   cells. The five synthesized RTL files are byte-identical; `aib_channel_dir` stays the
   netlist top and the committed netlist stays fresh.
3. **The release is modelled where the hardware has it.** `tx_pin = oe ? tx_wire : z`.
   The serializer output `tx_wire` is the cells' `DIN` and stays two-state, as it does in
   the cell. The `dig_loop = 1` digital loopback samples `tx_wire` ahead of the pins and so does
   not depend on `oe`; the pins are in the path only with `dig_loop = 0`. The wrapper
   exposes the select as `dig_loop` (#181's name for it) and maps it to the datapath's
   unchanged `l1` port, so the five hash-pinned sources stay intact.
4. **The integration connects each group's `oe` to its column's shared `OE`.** A low
   level releases all 24 TX drivers together, including the 20 data drivers, the two spares
   and both forwarded-clock drivers (CLK and CLKB). The integration must supply a known low
   at power-up and throughout reset. No committed netlist joins these blocks yet.
5. **The caller controls release during reset.** `rst_n` resets the datapath. The wrapper
   uses `oe` directly, so asserting reset with `oe = 1` still enables the drivers. The
   bench supplies `oe = 0` to both groups and checks each data bus three times during
   reset in `start()`. The `both_released` test keeps both enables low after reset.
6. **Tristate enable only.** Standby with a weak pull-down would also require `PUN = 1`
   (pull-up off) and `PD = 1` (pull-down on) at the TX cell. The bench models strong-driver
   release only. The pull settings at reset still need an integration-level check.

## Evidence

The bench `verification/test_wire_group.py` through `verification/klt/wire_group.json`
(pinned klt 0.9.0, Icarus; an RTL functional result, not a simulation of the cell): two
`aib_wire_group #(20)` instances with one `oe` each, `dig_loop = 0`, and a zero-delay wire from
each group's `tx_pin` back to its own `rx_pin`. A third test, `rx_follows_pins`, feeds each
group's `rx_pin` a known PRBS-7 pattern, phased differently from the group's own TX data,
and requires the recovered words to follow it at a single lag, so a receive path that does
not come from `rx_pin` fails.

| Window | Enabled group | Released group |
|---|---|---|
| 1 | `a`: PRBS-7, 381 words, bit-exact through the pins at one lag (2 cycles) | `b`: every pin `z` at all 396 readings, while its serializer output took 128 values |
| 2 | `b`: the same, lag 2 cycles | `a`: every pin `z` at all 396 readings, 127 values |
| during reset | neither | `a` and `b`: every pin `z` at three reads each while `rst_n` is low (`start()`) |
| after reset | neither | `a` and `b`: every pin `z` at all 396 readings each, 128 values each |
| `rx_follows_pins` | neither (`rx_pin` fed from outside, `dig_loop = 0`) | both groups' recovered words follow the pin pattern, not their own TX data |

During the traffic windows the bench also records every pin change. All three tests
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
  through reset and keeps it low until the group should drive.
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
- **A per-wire enable.** T-29 selects per wire group, DR-0019 resolves it at one
  `aib_datapath` instance, and the drawn column shares one `OE`. No row asks for per-wire
  tristate.

## What this does not show

- **Not the cell.** `tx_pin`'s `z` stands for a released `aib_tx_data` output stage. The
  cell's leakage and pull strength are T-28's `SIM` leg
  (`sim/dc-static/records/20261123T091724Z/`), and the weak pulls' control is undecided.
- **Not the clock lane.** The drawn column exposes one `OE`, shared by all 24 TX inverter
  connections (`rg -c '^Mt[0-9]+tx_Mi1p_f0 \S+ OE ' layout/lvs/aib_io_column.ref.spice`),
  and both `aib_tx_clk` drivers use that same `OE` (`design/aib_tx_clk.spice` lines 4 and 5).
  This constrains T-29 loopback on the drawn column. Releasing a group's data drivers
  also stops it driving CLK and CLKB. Independent clock drive would require a separate
  clock enable net in the column. The RTL bench verifies data-driver release only.
  Clock release and weak-pull selection remain untested here.
- **Not an integration.** No netlist joins `aib_channel_dir` to the I/O cells.
  `aib_wire_group` is not synthesized, and `scripts/ci/check_design_sources.py` does not
  list it.
- **Not the electrical test.** #446 enables two groups through the real cells and compares
  received bits. This record gives that test its control and its name and cites nothing
  electrical.
- **Not T-29.** That "selectable per wire group" means a per-group enable is DR-0019's
  proposal (#188, open when this was written). This record takes the granularity from it
  and depends on nothing else in it; T-29's own evidence is unchanged.
- **Not cited.** `signoff/block-manifest.json` and `measurements/row-evidence.json` do not
  cite this bench for T-28. That is item 8 bookkeeping with its own hash re-citations.

## Consequences

- New: `rtl/aib_wire_group.v`, `verification/tb_wire_group.v`,
  `verification/test_wire_group.py`, and the requests `verification/klt/wire_group.json`,
  `neg_wire_group_tied_oe.json` and `neg_wire_group_no_release.json`.
- `scripts/ci/check_local.sh rtl` runs the bench (3 tests, all passing) and both negative
  controls (exit 3 each); `scripts/ci/test_ci_guards.py` exempts the bench module as it
  does the other three.
- No file of the committed netlist changes, and no envelope, manifest pin or record is
  re-cited.
- `aib_wire_group` already exposes `dig_loop` (#181's name), so that rename reaches only the
  datapath's internal `l1` port.
- The integration must connect the digital block to the I/O cells and verify that it
  drives the shared `OE` low from power-up through reset (points 4–5). The RTL control
  for `PUN`/`PD` is tracked in #487. The item 8 citation of this bench for T-28 also
  remains open.
