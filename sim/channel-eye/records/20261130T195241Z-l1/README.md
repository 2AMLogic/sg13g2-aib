# L1 on-die loopback, PVT-FULL x the route's +-20 % R/C (135 corners)

The `SIM` leg of **T-29** for loopback **L1**. It supersedes `20261113T105218Z-l1`, whose
`tb_l1.cir` lacked the `aib_rx_inv` include the committed bench has and which was run before
`e47bb80` (pad resistor) and `4b73f7c` (data receiver); that record is kept, append-only, and
no longer cited. This one was run on the bench archived here; the live `sim/channel-eye/tb_l1.cir` has since
moved on (`cfar=0`) and is no longer byte-identical. **The record is historical,
supporting evidence only**: it ran on the 4.5 µm `dpantenna` `design/aib_pad_esd.spice`
(`4de31ffa`; `main` adopted `diodevdd_2kv` at `XDp1` in DR-0031 / `2be70f1` and at `XDp2` in
DR-0034 / `69334dd`, now `415582ef`) and a
`tb_body.inc` with `Xtx` on `txi` behind `XResd` (`def72463`; `main` now drives `txp`,
`00f413a5`, `2707563`). The rerun on the current cells is open in #446 / #435. Decision record: [DR-0033](../../../../spec/decisions/0033-t29-loopback-selection.md).
Issue #176. Written by `sim/channel-eye/run_channel_eye.sh l1`; append-only, do not edit.

**Scope: TC (test configuration). Nothing here is a CH claim.** `record.json`'s
`claim_scope` says so, and `measurements/row-evidence.json` scopes every entry citing
this record `TC`.

## What was simulated

`tb_l1.cir`: the four-lane `tb_body.inc` bench (data A, its complement B, and the
clk/clkb forwarded-clock pair), each lane `aib_tx_data` -> `aib_pad_esd` -> link ->
`aib_pad_esd` -> `aib_rx_data`, `.include`d from `design/`, never copied. The link is the
L1 **on-die route**: the channel model's RC ladder (`spec/channel/channel_rc.cir`,
`chan_rlc`, `len_mm = 3`) with its inductance removed (`l_mm = 0`) per DR-0009 "Limits",
and with the route's R and C scaled by `kr_l1` / `kc_l1`.

Grid: 135 corners = PVT-FULL (5 `mos_*` x 1.08/1.20/1.32 V x -40/27/125 C) x **three R/C
points**, `kr_l1 = kc_l1 =` 0.8, 1.0, 1.2 — the ±20 % band `spec/test-configuration.md`
allows the route to land in. R and C are zipped (they move together), so the band is three
corners per PVT point, never folded into nominal. `klt sim --backend batch`, 20 jobs of 7
units; `klt.stderr` carries the job ids.

## Results (135/135 corners, `klt sim` exit 0, every corner `pass`)

| Row | Graded | Verdict | Worst observed | Limit |
|---|---|---|---|---|
| T-01 | yes | **pass** (270/270) | `dout` edge count 64.0 on both data lanes at every corner | 63.5-64.5 per PRBS-7 period |
| T-09 | yes | **pass** (2160/2160) | over/undershoot 0.0074 x VOS (`t09_under_a`, `mos_ss`/1.08 V/-40 C/0.8 R-C); dwell above the level 0.0 s everywhere | <= 0.25 x VOS, <= 0.4 ns dwell |
| T-26 | no (report-only) | reported (540 measurements) | 0.346 pJ/bit (`mos_ss`/-40 C/0.8) to 0.800 pJ/bit (`mos_ff`/125 C/1.2) | — |

T-01 and T-09 are the rows `test-configuration.md` marks `yes` for L1 among those this
bench measures, so they are the ones graded. **T-26 is report-only here** because the
matrix says energy per bit is "not measured by this repo's plan" in L1; the figure is
**simulated** and is not a T-26 claim. Energy rises monotonically with the route's C
(0.346-0.677 / 0.387-0.739 / 0.426-0.800 pJ/bit at 0.8 / 1.0 / 1.2), which is the expected
behaviour and a cross-check that the R/C axis really took effect.

T-15, T-16 and T-18 are **not requested**: `test-configuration.md` gives L1 "no direct
observation" of RX-input skew and "no (error count, not eye)" for the far-end eye.

## Declared gaps — read before citing this record

- **The route does not exist in layout.** `layout/gen_io_column.py` has no TopMetal2
  loopback route, so the ±20 % band swept here is the *declared* emulation tolerance, not
  an extracted one. `test-configuration.md` requires the band to be confirmed by
  `klt extract` / `klt pex` on the real route (with an added explicit capacitor if the
  route's own C is short of the model's). That check is owed and filed as **#182**. This
  record shows the L1 configuration behaves across the admissible band; it does **not**
  show that a route as drawn lands inside it.
- **The route's inductance is not reproduced** (`l_mm = 0`, DR-0009 "Limits"). A real
  TopMetal2 line has inductance; this bench does not model it.
- **The far-end term is the model's.** This run's `tb_l1.cir` keeps `chan_rlc`'s default
  `cfar = 0.1 pF` on top of the real cells' own pin capacitance, so it over-counts the
  receiver-side load by that term. Today's `tb_ch.cir` does not do this
  (`sim/harness/channel_link.inc`), and the live `tb_l1.cir` now sets `cfar=0`.
- **`l1 = 1` in the RTL is not this.** `rtl/aib_datapath.v`'s `l1` input is a digital
  select with no I/O cell in the path. Exercising the configuration recorded here needs
  `l1 = 0` (DR-0033); the port name is filed as **#181**.
- **No silicon.** T-29 is TC-scoped: what a part could show. Every number here is
  simulated.
- **Not the clock cells.** As in every bench in this family, the clk/clkb lanes are two
  `aib_tx_data` / `aib_rx_inv` instances, not `aib_tx_clk` / `aib_rx_clk`
  (`tb_body.inc` and `tb_l1.cir` explain why).

## Drift since the run (added after the run; the results above are unchanged)

The cells and bench moved on `main` after this run: `design/aib_pad_esd.spice` adopted
`diodevdd_2kv` at `XDp1` (DR-0031, `2be70f1`) and `XDp2` (DR-0034, `69334dd`),
`sim/channel-eye/tb_body.inc` connects `Xtx` to
`txp` directly (`2707563`), and `tb_l1.cir` sets `cfar=0`. Nothing here is a current-cell
result, and the T-09 / T-26 numbers are not carried to the present cells.

### Request drift

This record's `request.json` carries T-01 limits (63.5-64.5 edges over the full period
`[14, 141) ns`), which
is why T-01 is "Graded: yes / pass" above. The committed `request_l1_1g.json` no longer grades
T-01 (`d7bb6b3`: an edge count cannot show correct reception) and counts in the lag-safe
window `[16, 135) ns` (#494), so re-running it **reports** T-01
and does not grade it; `sim/README.md` says the same. The T-01 pass here is therefore not
reproduced by the committed request and is not cited (DR-0033). The committed request also
now declares `remote.hosts = 20` (one job per 7-unit shard, as `run_channel_eye.sh l1`
submitted this run) where this `request.json` does not.

## Files

| File | What |
|---|---|
| `record.json` | the summary `run_channel_eye.sh` wrote: corner count, per-row verdicts, binding corners, PDK pin |
| `rows.json` | `channel_eye_post.py`'s per-row roll-up of `report.json.gz` |
| `report.json.gz` | the full `klt sim` report, 135 corners x 22 measurements |
| `request.json` | the request as submitted. **Not** a copy of today's `request_l1_1g.json`: see "Request drift" above |
| `tb_l1.cir`, `tb_body.inc`, `prbs7_stim.inc` | the netlist and includes as run |
| `klt.stderr` | the run's stderr, with the fleet bucket redacted; the batch job ids are here |
