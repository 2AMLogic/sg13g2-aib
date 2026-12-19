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
    env -u PDK_ROOT $K functional-verification verification/klt/wire_group_n8.json -o <dir>             # exit 0
    env -u PDK_ROOT $K functional-verification verification/klt/wire_group_n22.json -o <dir>            # exit 0
    env -u PDK_ROOT $K functional-verification verification/klt/neg_wire_group_tied_oe.json -o <dir>     # exit 3
    env -u PDK_ROOT $K functional-verification verification/klt/neg_wire_group_no_release.json -o <dir>  # exit 3
    env -u PDK_ROOT $K functional-verification verification/klt/neg_wire_group_tied_pull.json -o <dir>   # exit 3
    env -u PDK_ROOT $K functional-verification verification/klt/neg_wire_group_pull_ignores_oe.json -o <dir>  # exit 3
    env -u PDK_ROOT $K functional-verification verification/klt/neg_wire_group_both_pulls.json -o <dir>  # exit 3
    env -u PDK_ROOT $K functional-verification verification/klt/neg_wire_group_skewed_pulls.json -o <dir>  # exit 3

Exit codes: 0 all tests passed, 3 the suite ran and a test failed, 1 the bench did
not build. A negative control must require exactly 3: a request that does not
build exits 1, so it can never satisfy a control without the bench running.
`scripts/ci/check_local.sh rtl` runs all sixteen this way (`KLT=klt` to use a klt on
PATH instead of fetching the pin); the CI `rtl` job installs the pinned klt with the extra.

- `test_shift_redundancy.py`: T-05 `RTL` row, all 40 single-fault cases (20 positions x 2 channel directions, both vacated wires faulted) plus no-fault, with a TX bit-to-wire bijection check per position.
- `tb_top.v`: bench top with fault injection (X, stuck-0, stuck-1) on the wires.
- `test_datapath.py` checks T-02 modes and T-27 cycle counts. Its PRBS-7 round trips
  and decoy on `rx_wire` provide supporting evidence for the internal digital bypass.
  Both electrical paths use `dig_loop = 0` to sample the RX cell. The T-29 RTL check for
  independent group OE is open in #484. Issue #446 checks released pads and received
  bits on both electrical paths. The T-29 target requires both paths to be selectable
per group (DR-0033).
- `tb_datapath.v`: bench top; zero-delay wire, `rx_clk` = `clk` delayed a quarter cycle.
- `test_channel_dir.py` checks T-05 through the 22-wire datapath (DR-0024 points 1 and 4).
  It exercises no-fault DDR and SDR round trips over the wire and a DDR round trip
  through the internal digital loopback. In DDR it tests all three wire fault modes at
  each repair position (0..19), then tests each repair through the digital loopback with
  the same position selected on both sides. The unrepaired-fault control checks that
  the fault corrupts the round trip with `en` = 0. The suite also checks T-27 latency.
  It imports `test_datapath.py`'s PRBS-7 round-trip and latency helpers rather
  than copying them, so the data buses are 20 bits and the latency definitions are the
  same; 94 tests.
- `tb_channel_dir.v`: bench top for `aib_channel_dir`; `tb_datapath.v`'s zero-delay wire
  and quarter-cycle `rx_clk`, plus `tb_top.v`'s per-wire fault injection (`fmask`,
  `fmode`) between `tx_wire` and `rx_wire`. This is the mux function in the test
  configuration (zero-delay wire, ideal `rx_clk`), not repair on a real channel.
- `test_wire_group.py` (DR-0032, DR-0036) alternates the enables on two behavioral models of
  the TX data drivers. The released group's modeled pins read `z` while its datapath
  serializer keeps running. The enabled group's PRBS-7 stream returns bit-exactly.
  During reset the bench supplies both enables low and both pull selections at the reset
  setting, and samples both modeled buses and both decoded pull pairs. In
  `rx_follows_pins`, the datapath receivers recover distinct external patterns
  with `dig_loop = 0` and both enables low. Three tests read the cell-facing `pun` and `pd`
  of each group: every `pull_sel` code gives its pull with `oe` low, `oe` high turns both
  pulls off, no change between two settings shows both pulls on, and the weak pull-down
  reads back through reset. Only the strong data drivers' tristate behavior and the
  selection of the weak pulls are modeled for T-28; the pull strength is not. The
  integrated OE and pull-control source still requires verification.
- `tb_wire_group.v`: bench top for two `aib_wire_group` instances; per group a zero-delay wire
  from `tx_pin` back to `rx_pin` and the quarter-cycle `rx_clk`; one `oe` and one `pull_sel` per
  group, and the `pun` and `pd` each decodes to.

## `klt functional-verification` requests (`klt/`)

The same benches through the pinned `klt` (T1 item 5, digital): `shift_redundancy.json`
(T-05, 41 tests), `datapath_n20.json` and `datapath_n8.json` (T-02, T-03, T-27 and supporting T-29 bypass evidence),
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

The three `wire_group` requests run the same six tests at N = 20, 8 and 22.
N = 22 exercises the pin model at the width of the data and spare wires. The
`channel_dir` bench covers the remaps. The six N = 20 negative controls are
`neg_wire_group_tied_oe.json` (`INJECT_TIED_OE`: group b's enable tied to group a's),
`neg_wire_group_no_release.json` (`INJECT_NO_RELEASE`: the pins ignore `oe`),
`neg_wire_group_tied_pull.json` (`INJECT_TIED_PULL`: group b's pull selection tied to
group a's), `neg_wire_group_pull_ignores_oe.json` (`INJECT_PULL_IGNORES_OE`: the selected
pull stays on while `oe` is high), `neg_wire_group_both_pulls.json` (`INJECT_BOTH_PULLS`:
the pull-up request turns on both pulls) and `neg_wire_group_skewed_pulls.json`
(`INJECT_SKEWED_PULLS`: `pd` lags `pun` by 1 ns). Each must exit 3 and fails only the
tests that watch its defect (DR-0036). These nine CI requests have no
item 5 envelope: `aib_wire_group` is not in the committed netlist (DR-0032).
