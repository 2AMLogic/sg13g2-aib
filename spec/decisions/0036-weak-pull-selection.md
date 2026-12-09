# DR-0036: the weak-pull selection is a per-group input decoded to the column's shared `PUN` and `PD`, weak pull-down at power-up and through reset

**Status**: proposed; ratified by the merge of the pull request that carries it (DR-0001).
**Numbering**: DR-0036. Checked at build time against `origin/main` @ `9764ef1` and the open pull
requests (#527, #496, #201, #168, #107): `0019` is held by #168, `0021` by #201, and none carries a
`0036` file.
**Rows**: T-28, its `RTL` (control) leg. The Target, `tristate only` Fallback, `SIM` legs, PVT-FULL
grid and BOTH scope are unchanged. Implements and checks point 6 of
[DR-0032](0032-per-group-output-enable.md), which assigned "the selection logic, its reset setting,
and RTL checks of these rules at the column's shared pull inputs" to #487.
Filed from #487, the market review of PR #485.

## Context

T-28 asks for "selectable weak pull-up / pull-down / none" on every pin, verified `SIM` (leakage,
pull strength) and `RTL` (control). As of `main` @ `9764ef1` (2026-12-08):

- **The cell gates each pull directly from its input.** `design/aib_tx_data.spice` line 2:
  `.subckt aib_tx_data DIN OE PUN PD PAD VDDIO VSS`. Lines 16–19: `XMpu`, a `sg13_lv_pmos` with
  gate `PUN`, in series with `XRpu` from VDDIO to `PAD`; `XMpd`, a `sg13_lv_nmos` with gate `PD`,
  in series with `XRpd` from `PAD` to VSS. The pull-up is on at `PUN` = 0, the pull-down at
  `PD` = 1. At `(PUN, PD)` = `(0, 1)` both are on and the pad sits on a VDDIO–VSS divider
  through the two resistors (DR-0032 point 6).
- **The DC bench holds each pull on alone.** `sim/dc-static/gen_dc_static.py`: the `lk_*` steps
  hold `Vpunf` = 1 and `Vpdf` = 0 (line 86), `pu_on` 0 and 0 (lines 89–90), `pd_on` 1 and 1
  (lines 91–92). These are the three pairs DR-0032 point 6 allows with `OE` = 0.
- **The wrapper exposed only the output enable.** PR #485 gave `rtl/aib_wire_group.v` its `oe`
  port (DR-0032). Its `tx_pin` reads `z` whenever `oe` = 0, whatever the pull: "the pin model omits
  both weak pulls" (DR-0032, "What this does not show"), and the bench's docstring said "Weak pulls
  are outside the model". Its high-impedance check could not tell the three settings apart.
- **The drawn column has two pull nets.** `layout/lvs/gen_reference.py` `build()` instantiates all
  24 TX units with `OE="OE", PUN="PUN", PD="PD"` (lines 182–183 and 212–214), and its top
  `aib_io_column` exposes one `OE`, one `PD` and one `PUN` (lines 222–223). In the committed
  reference `grep -c -E '^M\S+_Mpu_f0 \S+ PUN ' layout/lvs/aib_io_column.ref.spice` returns 24, as
  does the same count for `_Mpd_f0` and `PD`; the only other line naming either net is the
  `.SUBCKT` pin list. The forwarded-clock driver is two `aib_tx_data` behind the same four controls
  (`design/aib_tx_clk.spice` lines 2 and 4–5).
- **No RX cell has a pull.** `aib_rx_data PAD DOUT VDDIO VSS` and `aib_rx_inv PAD DOUT VDDIO VSS`
  carry no pull device and no control port. T-28's recorded `SIM` legs are TX-only for that reason
  (`layout/pex/README.md`: "T-28 is TX-only: the receiver cell has no weak pulls").
- **No netlist joins the pull controls to a source.** DR-0032 point 4: "No committed netlist joins
  these blocks yet."

## Decision

1. **The selection is an input port, `pull_sel[1:0]`, one per wire group, not a register.** For the
   reasons of DR-0032 point 1: every control of this block is a per-instance input, there is no
   register path to write, and no row asks for one. `aib_wire_group` decodes it to the cell-facing
   `pun` and `pd`. The integration routes `pull_sel` beside `oe` to the column's `PUN` and `PD`.
   `aib_wire_group` is not synthesized (DR-0032 point 2).

2. **The granularity is the column, which is the wire group: one selection for every TX pin
   together.** The drawn column has one `PUN` and one `PD`, shared by its 24 TX units exactly as
   `OE` is (DR-0032 point 4): the 20 data drivers, the two spares and the two forwarded-clock
   drivers. No pin of a group can take a pull apart from the others, and a selection meant for a
   data lane reaches the clock pins too. Neither T-28 nor T-29 names a granularity finer than the
   wire group, and per-pin selection would need separate pull nets in the column and a wider top.

3. **The decode.** `{pun, pd}` is one function of `{oe, pull_sel}`:

   | `oe` | `pull_sel` | `(pun, pd)` | The cells |
   |---|---|---|---|
   | 1 | any | `(1, 0)` | both pulls off, the strong driver on |
   | 0 | `00` | `(1, 1)` | weak pull-down |
   | 0 | `01` | `(0, 0)` | weak pull-up |
   | 0 | `10` | `(1, 0)` | no pull |
   | 0 | `11` | `(1, 1)` | unused code, decodes as `00` |

   `(0, 1)` is not in the range: no code and no `oe` value can tie VDDIO to VSS through the
   pulls. With `oe` = 1 both pulls are off whatever is selected, so a weak pull is on only while
   the strong driver is released (DR-0032 point 6). The three pairs at `oe` = 0 are the DC bench's
   `pd_on`, `pu_on` and `lk_*` steps, so the control leg and the strength leg name the same cell
   inputs.

4. **The power-up and reset setting: weak pull-down, `pull_sel` = `00`, `(PUN, PD)` = `(1, 1)`.**
   The caller supplies it as it supplies `oe` = 0 (DR-0032 point 5). The wrapper decodes `pull_sel`
   directly and gates nothing on `rst_n`, because a gate on a reset signal cannot establish the
   physical `PUN` and `PD` levels before the core is powered; the
   [wire-group integration requirements](../test-configuration.md#wire-group-integration-requirements)
   carry that obligation.
   - *Why a pull.* A released pad with both pulls off has no guaranteed level, and the data
     receiver has a supply-referenced threshold and no enable (DR-0032 point 6). At power-up every
     group is released, so its pins need one.
   - *Why the pull-down.* DR-0032 point 6 reads AIB 1.2 §3.1.1 as requiring the weak pull-down for
     the released standby option. It is also the level a parked lane gives when it drives zero
     instead (the same point), so an idle link reads low whether a lane is released or driving zero.
   - *Why the all-zero code.* A select line held low before its driver takes over, by the
     integration's pull-down on `pull_sel` as on `OE`, then reads the standby setting. The one
     unused code, `11`, is folded into `00` and not into the pull-up or no pull, so the setting
     that gives a defined level is what an undriven select gives.

5. **What the RTL bench checks, and what it leaves to the integration.** The bench reads `pun` and
   `pd` at the wrapper's pins for every code at both `oe` values, through reset, and on every
   change between codes and under `oe` rising and falling (Evidence). The model carries no delay
   between `pun` and `pd`: the pair changes as one value. So it shows that no state of the decode
   is `(0, 1)`, and that a 1 ns lag on one net is caught (`INJECT_SKEWED_PULLS`). It does not show
   the physical pair through a mode change. In silicon `PUN` and `PD` are two nets and both change
   between the pull-down and the pull-up, so the integration's driver must not let `PD` change
   before `PUN` in either direction: `PD` falling after `PUN` has fallen is `(0, 1)`, and so is
   `PD` rising while `PUN` is still low.

6. **T-28's "every pin", on this column.** The selection reaches the 24 TX pins of the column,
   spares and clock pair included, and no RX pin. The pins of this block are unidirectional, and
   the row's own target reads "tristate on all outputs": the pins with a driver to release are the
   TX pins, and they are the pins with a pull to select. An RX pin takes its idle level from the
   far-side TX cells that drive it, which carry this same selection. A weak pull on the receiver
   cells would be a cell change and a new reading of the row, not a selection change; this record
   does not make it, and the row's wording is unchanged.

## Evidence

`verification/test_wire_group.py` through `verification/klt/wire_group.json` (pinned klt 0.9.0,
Icarus 13.0, cocotb 2.1.0), N = 20; the same bench runs at N = 8 and N = 22 through
`wire_group_n8.json` and `wire_group_n22.json`. Two `aib_wire_group` instances share the clock and
take one `oe` and one `pull_sel` each. The three tests of DR-0032 run first, unchanged: their
results are those of DR-0032's table (396 pin readings per window, lag 2 cycles) and their end
times are those of the bench before this change (7933.5, 3983.5 and 3993.5 ns).

| Check | Group `a` | Group `b` |
|---|---|---|
| `start()`, before every test | pins `z` and `(pun, pd)` = `(1, 1)` at three reads while `rst_n` is low, with `pull_sel` = `00` | the same |
| `pull_modes` | each of the four codes gives its pair with `oe` low, 8 reads | asks for a different code at every read and gives that code's pair, 8 reads |
| `pulls_off_while_driving` | each code: with `oe` high the pins follow the serializer and `(pun, pd)` = `(1, 0)`; released again, the code's pair | the same |
| `pull_changes_stay_legal` | 24 code steps, every ordered pair of codes visited in turn, then `oe` rising and falling under each code (8 steps): legal at all 33 settled points and on all 24 changes | walks the codes in the opposite order: 33 settled points, 26 changes |

Legal means `(1, 0)` while `oe` = 1 and one of the three pairs of the table while `oe` = 0. A
change record is taken 1 ps after every change of `pun` or `pd`. All six tests pass 6/6 at each
width, exit 0. Every control exits 3 and fails only the tests that watch the seeded defect:

| Control | Seeds | Passes | Fails, first message |
|---|---|---|---|
| `INJECT_TIED_PULL` | group b's select tied to group a's | 5/6 | `pull_modes`: b reads `(1, 1)` for `pull_sel` `01` |
| `INJECT_PULL_IGNORES_OE` | the decode ignores `oe` | 4/6 | `pulls_off_while_driving`: `(1, 1)` with `oe` high; `pull_changes_stay_legal` |
| `INJECT_BOTH_PULLS` | the pull-up request gives `(0, 1)` | 3/6 | the three pull tests, each at `(0, 1)` |
| `INJECT_SKEWED_PULLS` | `pd` lags `pun` by 1 ns | 5/6 | `pull_changes_stay_legal` alone: `(0, 1)` on change 1 of 32 for group `a`, every settled point legal |
| `INJECT_TIED_OE` (DR-0032) | group b's enable tied to group a's | 5/6 | `groups_alternate` alone: b drives on all 1,181 readings of the first window |
| `INJECT_NO_RELEASE` (DR-0032) | the pins ignore `oe` | 0/6 | every test, at the first pin read in `start()` |

`scripts/ci/check_local.sh rtl` runs the nine requests: 6/6 and exit 0 for the three benches,
exit 3 for each control. Before this bench grew, the two controls of DR-0032 failed 1 of 3 and
3 of 3.

## Alternatives rejected

- **A register.** DR-0032 point 1: no write path exists, every control is a per-instance input,
  and a register would add state inside a netlist whose inputs are hash-pinned, for no row.
- **Two request bits, one per pull.** The cell gates its pulls directly, so two request lines make
  `(0, 1)` a request a caller can form and move the mutual exclusion to every caller. One
  enumerated select makes the forbidden pair unreachable for every code, and the unused code falls
  to the setting that gives a defined level.
- **A reset gate on `pull_sel`** (`rst_n` low forces the pull-down). DR-0032 point 5's argument
  applies: the gate cannot establish the physical levels before the core is powered. It would also
  hide an integration that drives the wrong code through reset, which the bench reads at the pins.
- **Weak levels on `tx_pin`.** `tx_pin` stands for the strong stage's enable and nothing else about
  the cell (DR-0032 point 3); a weak `0` or `1` on it would model the pull's strength, which is
  T-28's `SIM` leg. Reading the cell inputs checks the control where the integration delivers it.
- **Per-pin selection.** The column has two pull nets (Context), and no row names a finer
  granularity than the wire group.

## What this does not show

- **Not the cell.** The pull's strength and leakage are T-28's `SIM` leg
  (`sim/dc-static/records/20261205T073331Z/`); this is its `RTL` leg for the TX pins.
- **Not the physical power-up levels.** `PUN` and `PD` before the core is powered are the
  integration's, as `OE` is (DR-0032 point 5). The bench reads what its own `pull_sel` decodes to.
- **Not the skew between two nets.** The model has none. A 1 ns lag is caught; the physical
  ordering of `PUN` and `PD` at a mode change is not modelled (Decision 5).
- **Not the clock pins' behaviour.** The selection reaches the forwarded-clock drivers with the
  data drivers; the bench models data pins only (DR-0032, "Not the clock lane").
- **Not the RX pins.** No RX cell has a pull (Decision 6).
- **Not the floating-input case.** DR-0032 point 6 permits no pull on a released pad only while
  an external driver or bias gives the receiver its level, and assigns that case to #487 and to
  the electrical test (#446). The selection logic answers it the way a decode can: the power-up
  and reset setting is a pull, and no pull exists only as an explicit selection. The wrapper
  cannot see whether a pad has an external bias, so `pull_sel` = `10` with `oe` = 0 decodes to
  `(1, 0)` like any other code, and selecting none on a pad that would float is a caller's error
  this bench cannot catch. The receiver's behaviour on a floating pad stays with #446.
- **Not an integration, and not signoff.** No netlist joins `aib_channel_dir` to the I/O cells,
  and no item 5 or item 7 envelope cites these requests (DR-0032, "Signoff"). T-28's control leg
  at the physical column input stays open, with the two integration checks of
  `test-configuration.md`.
