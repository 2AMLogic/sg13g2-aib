# verification

cocotb + Icarus benches. Needs `iverilog` and the pinned `klt` with the
functional-verification extra (which brings cocotb 2.x); no PDK.

Each bench is defined **once**, by its `klt functional-verification` request under
`klt/` (the first five are the files the item 5 digital envelopes cite) and is run by
the same pinned klt (`signoff/KLT_VERSION`) that graded that evidence. There is no
second reader of the request schema.

    K="uvx --from klayout-tools[functional-verification]==$(cat signoff/KLT_VERSION) klt"
    env -u PDK_ROOT $K functional-verification verification/klt/shift_redundancy.json -o <dir>   # exit 0
    env -u PDK_ROOT $K functional-verification verification/klt/datapath_n20.json -o <dir>       # also _n8; exit 0
    env -u PDK_ROOT $K functional-verification verification/klt/neg_shift_edge.json -o <dir>     # exit 3
    env -u PDK_ROOT $K functional-verification verification/klt/neg_extra_stage.json -o <dir>    # exit 3
    env -u PDK_ROOT $K functional-verification verification/klt/channel_dir.json -o <dir>        # exit 0
    env -u PDK_ROOT $K functional-verification verification/klt/neg_channel_dir_shift_edge.json -o <dir>  # exit 3
    env -u PDK_ROOT $K functional-verification verification/klt/wire_group.json -o <dir>                # exit 0
    env -u PDK_ROOT $K functional-verification verification/klt/neg_wire_group_tied_oe.json -o <dir>     # exit 3
    env -u PDK_ROOT $K functional-verification verification/klt/neg_wire_group_no_release.json -o <dir>  # exit 3

Exit codes: 0 all tests passed, 3 the suite ran and a test failed, 1 the bench did
not build. A negative control must require exactly 3: a request that does not
build exits 1, so it can never satisfy a control without the bench running.
`scripts/ci/check_local.sh rtl` runs all ten this way (`KLT=klt` to use a klt on
PATH instead of fetching the pin); the CI `rtl` job installs the pinned klt with the extra.

- `test_shift_redundancy.py`: T-05 `RTL` row, all 40 single-fault cases (20 positions x 2 channel directions) plus no-fault, with a TX bit-to-wire bijection check per position.
- `tb_top.v`: bench top with fault injection (X, stuck-0, stuck-1) on the wires.
- `test_datapath.py`: T-02, T-27, T-29 `RTL` rows. PRBS-7 round trips in DDR, SDR and L1
  (L1 with a decoy on `rx_wire`), mode switch, and the TX/RX cycle-accounting tests.
- `tb_datapath.v`: bench top; zero-delay wire, `rx_clk` = `clk` delayed a quarter cycle.
- `test_channel_dir.py`: T-05 through the 22-wire datapath (DR-0024 points 1 and 4). The
  no-fault round trips in DDR, SDR and L1; every repair position 0..19 x the three fault
  modes in DDR; the same repair selected on both sides in L1; the unrepaired-fault
  control (the same fault with `en` = 0 corrupts the round trip); and the T-27 latency
  tests. It imports `test_datapath.py`'s PRBS-7 round-trip and latency helpers rather
  than copying them, so the data buses are 20 bits and the latency definitions are the
  same; 94 tests.
- `tb_channel_dir.v`: bench top for `aib_channel_dir`; `tb_datapath.v`'s zero-delay wire
  and quarter-cycle `rx_clk`, plus `tb_top.v`'s per-wire fault injection (`fmask`,
  `fmode`) between `tx_wire` and `rx_wire`. This is the mux function in the test
  configuration (zero-delay wire, ideal `rx_clk`), not repair on a real channel.
- `test_wire_group.py`: T-28's data-driver release, partial `RTL` (control) coverage (DR-0031). Two `aib_wire_group` instances
  alternate their per-group `oe`; the released group's pins read `z` at every sample and on
  every change while its data inputs keep toggling, and the enabled group's PRBS-7 round trip
  crosses its own pins bit-exactly (`dig_loop` = 0). Both buses are also read while reset is asserted with both enables low, and `rx_follows_pins` feeds each group's RX pins a known pattern different from its TX data and checks the recovered words follow it. The pins stand in for the `aib_tx_data` output
  stage's enable: the control only, not the cell's leakage or pull strength.
- `tb_wire_group.v`: bench top for two `aib_wire_group` instances; per group a zero-delay wire
  from `tx_pin` back to `rx_pin` and the quarter-cycle `rx_clk`; one `oe` per group.

## `klt functional-verification` requests (`klt/`)

The same benches through the pinned `klt` (T1 item 5, digital): `shift_redundancy.json`
(T-05, 41 tests), `datapath_n20.json` and `datapath_n8.json` (T-02, T-03, T-27, T-29),
and the negative controls `neg_shift_edge.json` and `neg_extra_stage.json`, which must
exit 3. `klt/run_evidence.py` runs all of them plus the STA and writes the envelopes
to `signoff/attest/item5-digital/` (see `signoff/README.md`). The klt verdict comes
from `results.xml`, and the CI `rtl` job runs all five through the same klt.

Two more are run by `scripts/ci/check_local.sh rtl` only: `channel_dir.json` (T-05
through the datapath, 94 tests) and its negative control
`neg_channel_dir_shift_edge.json` (`INJECT_BUG_SHIFT_EDGE`; must exit 3, failing the
position-19 repair tests through the datapath and nowhere else). They have no item 5
envelope and `klt/run_evidence.py` does not list them, because the wrapper is not in
the committed netlist: `design/` is re-synthesized in #247, which is where their
envelopes belong.

Three more, also `check_local.sh rtl` only: `wire_group.json` (T-28's data-driver release,
3 tests) and its two negative controls, `neg_wire_group_tied_oe.json` (`INJECT_TIED_OE`:
group b's enable tied to group a's) and `neg_wire_group_no_release.json`
(`INJECT_NO_RELEASE`: the pins ignore `oe`), each of which must exit 3. They have no
item 5 envelope: `aib_wire_group` is not in the committed netlist (DR-0031).
