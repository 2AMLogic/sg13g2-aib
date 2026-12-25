# rtl

## shift_redundancy.v: T-05 shift-redundancy remap (one 20 + 2 channel direction)

`tx_remap` / `rx_remap` implement the mux **function** only (test configuration;
repair on a real channel is CH and is not shown here, DR-0003). They follow DR-0016
(two-signal shift, both spares at one end). Wires 0..21: wires 0..19 = data bits 0..19
with no fault, wires 20 and 21 = the two spares. Inputs `en` (0 = no fault) and `pos`
(0..19, the wire that is faulty). A fault at `pos` moves bits `pos..19` up two wires
(bit k to wire k + 2); bits below `pos` stay put; the faulty wire `pos` and wire
`pos + 1` are vacated: the TX remap outputs 0 on them and the RX remap ignores them.
There is no direction input.

### Case-count definition (T-05 "20 x 2 cases per direction")

Read as 20 fault positions x 2 channel directions (TX->RX and RX->TX) = 40, plus the
no-fault case = 41 tests. Faults on a spare wire and double faults are outside the 40
(DR-0003, DR-0016). In every fault case the bench forces X, stuck-0 and stuck-1, in
turn, on both vacated wires, `pos` and `pos + 1`, so the RX side is shown to ignore
each one for any value it carries, not only for the 0 the TX remap outputs there. The
bench also checks, per position, from the TX wires, that the bit-to-wire map is
injective, stays inside wires 0..21 and avoids wires `pos` and `pos + 1`.

### Relation to AIB 1.2 section 3.3.1

Read against AIB 1.2 at pin `096a970` (`spec/README.md`): section 3.3.1 reroutes a
faulty signal two signals away toward the spares, and DR-0016 adopts that two-signal
shift with both spares at one end of the channel. This module implements DR-0016. No
conformance is claimed.

**Declared deviation, spare count (DR-0016).** AIB 1.2 section 3.3.1 provides two
spares per channel, shared by both directions. This layout has two spares per channel
*direction*, four per channel: 44 bumps per 40 signals instead of 42, and repair is per
direction. Section 3.3.1.1 (neighbour cells can take a rerouted signal; spares
configurable as input or output) is cell-level behaviour and is not exercised by this
mux.

### Requirement on LAYOUT: vacated wires

A vacated wire is not left floating at the receiver (DR-0016): the cell disables the
RX input on a vacated wire or holds it at a defined level, and puts the TX output in
standby (section 3.3.1.1), so no CMOS input sits at mid-rail. This is a cell-level
requirement, and LAYOUT carries it together with the two spare cells and their
neighbour-cell capability at the spares' end of the column (DR-0016, Consequences).
The mux models only the TX side's output of 0 on a vacated wire; it does not model the
RX input-disable or the TX standby, and the T-05 `RTL` evidence says nothing about
them.

**Scope of the evidence.** This is the `RTL` leg of T-05 only, in the test
configuration: it shows the mux function, not repair on a real channel, and not the
added load and delay of the mux (no SIM leg). The synthesized netlist under `design/`
contains the mux since #247 (through `aib_channel_dir`, below); the delay it adds in
front of the TX input register is timed there, post-route.

`INJECT_BUG_SHIFT_EDGE` (negative control): TX skips the shift at
position 19 (bit 19 stays on the faulty wire).

## aib_datapath.v: T-02 DDR/SDR serializer, deserializer, digital bypass, T-27 latency

`aib_datapath #(N)` instantiates N `aib_tx_slice` + `aib_rx_slice` pairs, one per
wire (N = 20 default, 8 fallback, T-03). The design follows AIB 1.2 sections
2.1.3.1-2.1.3.2 (DDR data exchange) and 2.1.7 Table 9 (latency); no text is copied
and no conformance is claimed. The T-05 remaps in `shift_redundancy.v` add two spares per direction.
The wrapper instantiates this datapath at N = 22 to carry all 22 physical lanes.

| Port | Meaning |
|---|---|
| `clk` | TX forwarded clock; every TX register is on its edges |
| `rx_clk` | RX forwarded clock, already centred in the data eye (the DLL's job; the bench uses `clk` delayed a quarter cycle) |
| `rst_n` | asynchronous active-low reset of every register |
| `sdr` | 0 = DDR, 1 = SDR test mode (TX side): `tx_d0` is held for the whole cycle and `tx_d1` is ignored |
| `dig_loop` | 1 = **digital** loopback: each RX slice samples its own `tx_wire` instead of `rx_wire`. The select function only — this path contains no I/O cell, pad or route, so it is **not** the L1 electrical path of `spec/test-configuration.md` (DR-0033). Renamed from `l1` (and tests `l1_round_trip_ddr`, `l1_round_trip_sdr`, `l1_ignores_rx_wire` renamed to `dig_loop_*`) |
| `tx_d0`, `tx_d1` | the two bits per wire per cycle; `d0` goes out first |
| `tx_wire`, `rx_wire` | the N wires out and in |
| `rx_q0`, `rx_q1` | the received word, `q0` the first bit; in SDR `q1` repeats `q0` and carries no data |

**T-29 supporting evidence (DR-0033).** `dig_loop_round_trip_ddr`, `dig_loop_round_trip_sdr`
and `dig_loop_ignores_rx_wire` exercise the RX source mux and the serializer/deserializer.
At `dig_loop = 1` the RX samples its own `tx_wire`. Both electrical fixtures use
`dig_loop = 0` to sample the real RX cell on `rx_wire`. Tying the group OE high
would leave these digital bypass tests green.

The `aib_channel_dir` wrapper has 22 outbound wires on `clk` and 22 inbound wires
on `rx_clk` (20 data plus two spares per direction). DR-0033 describes fixed-path test fixtures
where a paired inbound group receives bits from the enabled outbound group. The RTL
check for independent group OE is open in #484. Issue #446 checks pad release and
received bits on both electrical paths. The T-29 target still calls for both paths to
be selectable per group.

### Cycle accounting (T-27)

1 UI = one clock edge = half a forwarded-clock cycle; the budget of 1.5 cycles each
way is 3 UI. Counted on clock edges, E0 being the first edge:

- **TX**, from the posedge that loads the TX input register (E0) to the UI where the
  bit starts on the wire: `d0` starts at E2 (2 UI), `d1` at E3 (**3 UI**, equal to the
  budget). Registers: input (posedge), `o_n` (negedge, E1), `o_p` (posedge, E2), then
  a clock-selected mux. SDR starts at 2 UI.
- **RX**, from the `rx_clk` edge that samples the first bit (E0, posedge) to the edge
  that loads the RX output register (E2, posedge): **2 UI**. The second bit is
  sampled on the negedge E1.

The bench (`verification/test_datapath.py`) measures both and prints
`LATENCY mode=... tx_ui=... rx_ui=... budget_ui=3`. Defining `INJECT_EXTRA_STAGE`
adds one posedge stage to the TX input path and one to the RX output (TX 5 UI, RX 4 UI)
and the latency tests fail; the PRBS round trips still pass, so only the cycle
accounting catches it. These results hold for the test configuration (zero-delay
wire, ideal eye-centred `rx_clk`); they are not channel results.

Synthesis: `design/synth/` (`klt synthesize`); place-and-route: `layout/pnr/`. An early
dated Yosys smoke is kept as history under `sim/rtl-synth/records/`.

## aib_channel_dir.v: one 20 + 2 channel direction with the T-05 remap in place (DR-0024)

`aib_channel_dir` is the DR-0024 placement built as a wrapper, so
`shift_redundancy.v`, `aib_datapath.v` and the two slice files stay byte-identical and
the committed netlist stays fresh against them: two `tx_remap`
(on the `tx_d0` and the `tx_d1` bus, one shared `{tx_en, tx_pos}`) ahead of
`aib_datapath #(.N(22))`, and two `rx_remap` behind its `rx_q0` / `rx_q1` (one shared
`{rx_en, rx_pos}`). The remap is combinational logic in front of each slice's posedge
input register (`a0`/`a1`, DR-0024 point 1) and behind the RX output register (`p0`/`p1`,
point 4), in the half-rate clock domain; the serialized path inside the slices is
unchanged. TX and RX selections are separate ports because a chiplet's TX and RX belong
to different channel directions. The data ports are 20 bits, the wire ports 22.

| Port | Meaning |
|---|---|
| `tx_en`, `tx_pos` | the TX remap's selection: `tx_en` = 0 no fault; else the faulty wire, 0..19 |
| `rx_en`, `rx_pos` | the RX remap's selection, same encoding, for the RX end of the channel |
| `tx_d0`, `tx_d1`, `rx_q0`, `rx_q1` | the 20 data bits per wire per cycle, as in `aib_datapath` |
| `tx_wire`, `rx_wire` | the 22 wires out and in: 0..19 data, 20 and 21 the spares |

**Scope of the evidence.** The bench (`verification/test_channel_dir.py`, request
`verification/klt/channel_dir.json`) shows the mux **function** in the test
configuration: the channel is a zero-delay wire and `rx_clk` is `clk` delayed a quarter
cycle. It is not repair on a real channel, and it makes no timing claim: DR-0024 point 3
(the setup path to the input register) is answered by STA, not here. **The committed
netlist under `design/` is this wrapper** since #247: `aib_channel_dir` is the synthesis
top (`design/synth/`), the placed-and-routed top (`layout/pnr/`) and the top of the item 7
post-route run; the `tx_d0`/`tx_d1` -> `tx_remap` -> input-register path is timed post-route
at zero input delay in `signoff/README.md`, "The `tx_d0`/`tx_d1` input path (DR-0024 point 3)".
No RTL file changed for that re-synthesis.

## aib_wire_group.v: one wire group at its pins, with the per-group output enable and weak-pull selection (T-28, DR-0032, DR-0036)

`aib_wire_group #(N)` is one wire group — the granularity T-29's "per wire group" selects
at, which is one `aib_datapath` instance — together with the enable of the group's TX
cells and the selection of their weak pull. It instantiates `aib_datapath #(.N(N))`
unchanged and adds two controls, `oe` and `pull_sel`. The five files of the committed
netlist are byte-identical: this wrapper is not synthesized, and `aib_channel_dir` stays
the netlist top (`design/synth/`).

| Port | Meaning |
|---|---|
| `clk`, `rx_clk`, `rst_n`, `sdr`, `tx_d0`, `tx_d1`, `rx_q0`, `rx_q1` | passed to the `aib_datapath` instance unchanged |
| `dig_loop` | the digital loopback select, passed to the datapath's `dig_loop` (formerly `l1`, same meaning as the row above) |
| `oe` | per-group output enable (T-28). At 1 the TX pins follow the serializer. At 0 the drivers release. The caller must supply a known 0 at power-up and throughout reset. |
| `pull_sel[1:0]` | which weak pull the released pins get (T-28), for the whole column: `00` weak pull-down, `01` weak pull-up, `10` no pull, `11` unused and as `00`. The caller must supply `00` at power-up and throughout reset (DR-0036). |
| `pun`, `pd` | the cell-facing pull inputs the selection decodes to, as `aib_tx_data` takes them (pull-up on at `pun` = 0, pull-down on at `pd` = 1): `(1, 1)` pull-down, `(0, 0)` pull-up, `(1, 0)` none, and always `(1, 0)` while `oe` = 1 |
| `tx_pin` | the group's TX pins: `tx_wire` when `oe` = 1, `z` when `oe` = 0 |
| `rx_pin` | the group's RX pins, what the RX cells deliver; the datapath's `rx_wire` |

The release is the `aib_tx_data` cell's output stage, gated by its `OE` pin
(`design/aib_tx_data.spice`). `tx_pin` stands in for that stage's **enable** and for
nothing else about the cell: it is not the cell, and it carries no leakage or
pull-strength claim (T-28's `SIM` leg, `sim/dc-static/`), so it stays `z` when released
whatever `pull_sel` selects; the pull appears on `pun` and `pd` only. The serializer
output `tx_wire` is the cells' `DIN` and stays two-state, so the `dig_loop = 1` digital
loopback, which samples `tx_wire` ahead of the pins, does not pass through the pins and
does not depend on `oe`. The integration top routes `oe` directly to the column's single
`OE` net alongside the 22 data and spare wires of `aib_channel_dir`, which provides the
T-05 remaps. Driving it low releases the 20 data drivers, both spares and both
forwarded-clock drivers (CLK and CLKB) together. No committed netlist joins the digital
block to the I/O cells yet.

The pull selection (DR-0036) has the same granularity, for the same reason: the drawn
column has one `PUN` and one `PD` net, shared by its 24 TX units, the clock pair
included, so one `pull_sel` sets the pull on every TX pin of the group at once and on
no RX pin (the receiver cells have no pull). `{pun, pd}` is one function of
`{oe, pull_sel}` and never `(0, 1)`, which in the cell ties VDDIO to VSS through both
pull resistors: with `oe` = 1 both pulls are off, and with `oe` = 0 at most one is on.

**Scope of the evidence.** The bench (`verification/test_wire_group.py`, request
`verification/klt/wire_group.json`) shows that the datapath serializer keeps running
with `oe = 0` and that its receiver recovers external data with `dig_loop = 0`.
When two groups alternate `oe`, the observed `z` comes from the wrapper's model of
strong data-driver release (T-28's “tristate only” fallback). Its three pull tests read
the decoded `pun` and `pd`: each code on each group, both pulls off under `oe` = 1, no
`(0, 1)` at any settled point or on any change between two, and the weak pull-down
through reset. That is T-28's `RTL` control leg for the TX pins of the column. The
integrated OE and pull-control source, the physical skew between the `PUN` and `PD`
nets, and the clock drivers still need control evidence.

`INJECT_NO_RELEASE` (negative control): `tx_pin` follows `tx_wire` regardless of `oe`.
With `INJECT_TIED_OE` the bench ties group b's enable to group a's. `INJECT_TIED_PULL`
ties its pull selection to group a's; `INJECT_PULL_IGNORES_OE` keeps the selected pull
on under `oe` = 1; `INJECT_BOTH_PULLS` turns both pulls on for the pull-up request;
`INJECT_SKEWED_PULLS` delays `pd` by 1 ns behind `pun`. Each must exit 3.
