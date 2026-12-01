# layout/pnr: routed `aib_channel_dir` (T1 item 2, digital)

`klt place-and-route` of the item 1 gate-level netlist (`design/synth/`, run
`run-4c90d21abb4143bc856df7a1a81452f3`, top `aib_channel_dir`: two `tx_remap` ahead of
`aib_datapath #(.N(22))` and two `rx_remap` behind it, DR-0024) onto `sg13g2_stdcell`,
floorplan through detailed route, with a `power` block. **P&R-tool output. It is not DRC, LVS or
signoff timing evidence**: DRC of this stream is in [`../records/`](../README.md#drc-records) (`klt drc`, not
this tool's own route DRC), LVS belongs to #40, STA corners to #43 and the post-route
`tx_d0`/`tx_d1` input path to #247 (`../signoff/README.md`, "Item 5 / digital evidence").

| File | What |
|---|---|
| `request.json` | the `klt place-and-route` request (the committed flow; `seed` 1) |
| `request.report.json` | the `--format json` report, verbatim |
| `.klt/place-and-route/aib_channel_dir.gds` | routed GDS (DEF merged with the stdcell GDS views) |
| `.klt/place-and-route/aib_channel_dir.v` | as-built routed gate-level verilog (CTS buffers, antenna repair included) |
| `.klt/place-and-route/aib_channel_dir.def` | routed DEF; sha256-pinned in `signoff/block-manifest.json` `derived_inputs."pnr.digital"` |
| `.klt/place-and-route/aib_channel_dir_route.spef`, `.sdf` | extracted parasitics and the SDF written from them; the SPEF is pinned with the DEF (`derived_inputs."pnr.digital"`), the SDF under `7.digital`. After a P&R re-run, re-cite the pins deliberately; `python3 -I scripts/ci/check_pnr_pins.py` fails on drift |
| `.klt/place-and-route/pnr_*.tcl` | the generated OpenROAD stage scripts |

The OpenROAD checkpoints (`*.odb`), the 9 MB parasitics deck, per-corner metrics and logs are
not committed. The report still names them; they regenerate. The report's `*_path` fields hold
the absolute path of the worktree that produced it; the files sit at the repo paths above.

## Measured (report `status: ok`, `stage_reached: route`, `openroad 26Q3-1510-g6cb3f2b704`, klt 0.9.0)

Request corner `slow_1p08V_125C`, clock `clk` at 2.0 ns (T-01, 500 MHz; `rx_clk` is not
constrained, `klt place-and-route` takes one clock).

| Quantity | Value |
|---|---|
| die / core area | 39489.6 / 35206.6 um^2 (52.1 % utilization) |
| routed wirelength | 34130 um |
| `route_drc_violation_count` / `antenna_violation_count` | 0 / 0 (OpenROAD's own route DRC, not `klt drc`) |
| `setup_violation_count` / `hold_violation_count` | 0 / 0 |
| worst setup / hold slack over the 6 shipped liberty corners | 0.522 ns (`slow_1p08V_125C`) / 0.141 ns (`fast_1p65V_m40C`) |
| `power.pdn` / `power.global_connect` | true / true |
| `power.tapcell_master` / `endcap_master` | null / null (the library ships neither) |
| `power.tapless` | true (klt 0.9.0 states it for `sg13g2_stdcell`) |

Slacks are the tool's estimates from global-route parasitics, and they are register-to-register:
the in-flow STA constrains `clk` only, so **the `tx_d0`/`tx_d1` -> `tx_remap` -> input-register
path is not in them** (no input delay is applied). That path is timed by the standalone post-route
`klt sta` request `design/synth/aib_channel_dir.sta_clk_input.json` on this run's DEF and SPEF;
its result and the budget it leaves to the upstream driver are recorded under
`signoff/README.md`, "The `tx_d0`/`tx_d1` input path (DR-0024 point 3)". The post-route SPEF
pass (`spef_sta`) annotated 670 of 868 design nets (`annotation_complete: false`), so its slack
(0.524 ns) is a cross-check only, and the SPEF/SDF are not timing signoff.

**Item 11 (digital)** reads `met` from this run under klt 0.9.0: the library ships no
tapcell master, and the grader accepts `power.tapless: true` in its place
(`2AMLogic/klayout-tools#4199`). Under klt 0.8.0 it read `no_pdn`. The request is unchanged
apart from the netlist and top it names.

## Reproduce and check

```bash
export PDK_ROOT=<path containing ihp-sg13g2>
K="uvx --from klayout-tools==$(cat signoff/KLT_VERSION)"
$K klt place-and-route layout/pnr/request.json --pdk ihp-sg13g2 --format json > layout/pnr/request.report.json
$K klt place-and-route --check layout/pnr/request.report.json layout/pnr/request.json --pdk ihp-sg13g2          # cheap: exit 0
$K klt place-and-route --check layout/pnr/request.report.json layout/pnr/request.json --pdk ihp-sg13g2 --rerun  # full
$K python -I layout/attest_item2.py digital     # rewrites signoff/attest/item2-digital.json
```

Recorded results (2026-12-01, the #247 re-run on the remap-in netlist): the cheap `--check`
exits 0 (`status: match`: input and deck hashes match). The full `--rerun` was **not** run on
this stream; the previous `aib_datapath` stream's `--rerun` (2026-10-27, about 3.5 min) is
history. After altering the netlist the cheap `--check` exits 3
(`provenance.input.content_hash` drifted). The run itself took about 10 minutes on the shared
host, the larger design (682 instances against 262).

The wrapper `~/.local/bin/openroad` runs a container and mounts only a `$PDK_ROOT`, so export
it as above or the first stage fails with "cannot read file".
