# channel-eye `t16-landing` — the T-16 binding corner at the estimated pin-plus-landing load (#522)

**Scope: CH (the modeled die-to-die channel CH-3MM-RC), simulated.** Supporting evidence for
the far-end-load statement in `spec/channel-model.md` (#522); **cited as no row** — T-16's
`SIM` leg stays cited from the 180-unit grid `20261205T075053Z-t16-xdp2-grid/`, whose cells,
bench body, stimulus and measurements this record shares. Append-only; do not edit.

## Why the record exists

T-12 declares CH-3MM-RC with a **0.1 pF far-end load**, T-24 a **≤ 100 fF** total at the
receiver pin, and T-24's scope note says the channel uses that value. DR-0031's first-order
sum puts the real pin near **108.9 fF**: the data RX pad's 86.57 fF T-24 maximum
(`dc-static/records/20261205T073331Z/`) plus about 22.3 fF for the landing's bottom plate
alone. Neither committed T-16 fixture carries that load. The declared-load spread
`20261205T111232Z-ch-spread/` terminates the line in a **linear 100 fF** with the receiver
sensing a copy of the pin; the physical grid attaches the **cells alone** (`cfar=0`). At this
record's corner the cell reads 58.819 / 65.633 / 78.954 fF at 0 / VDDIO/2 / VDDIO bias (the
same dc-static record, `cap_{0,5,10}.t24_cpin_ff` at `ss/1.320V/27C`), so the grid's far pin
carries no landing at all.

## How it was run

- **One PVT corner, three units.** The grid's T-16 binding unit — `mos_ss`, every supply
  1.32 V, 27 °C, `kr` 0.8, `kc` 1.2 — at three values of one new parameter,
  `ch_landing_c`: the receiver pad landing's capacitance as a linear capacitor at the far
  pin of every lane. `tb_ch_landing.cir` is `Cland rxp gnd {ch_landing_c}` beside the `Xch`
  card of `sim/harness/channel_link.inc`'s `ch_device_load=1` branch, verbatim. Zipped by
  index: **0**, **22.3 fF** and **29.946 fF**.
  - **0** is the grid's own deck: the control.
  - **22.3 fF** is the landing's bottom plate by area (DR-0031: 43.0 × 43.2 µm² at
    11.994 aF/µm² is 22.28 fF). With the cell as it reads here that is 101.25 fF by the
    T-24 metric; the DR's 108.9 fF is this landing added to the cell's PVT maximum.
  - **29.946 fF** brings the T-24 total to DR-0034's **108.9 fF on this corner**
    (108.9 − 78.954 fF): the conservative reading of "about 109 fF", stacking the
    PVT-maximum cell's total onto the timing-binding corner.
- `klt sim` 0.9.0 (`signoff/KLT_VERSION`), ngspice 47, IHP SG13G2 PDK `v0.3.0`, **local
  backend**. `request.json` is `sim/channel-eye/request_t16_landing.json` verbatim; the
  `--backend local` flag overrode its `backend` field (`report.json.gz` →
  `environment.backend`: resolved `local`, source `flag`), so `batch_job_ids` and
  `runner_klt_version` are empty.
- **Why local.** The fleet path, `sim/channel-eye/run_channel_eye.sh t16-landing`, was
  submitted first and refused before any simulation ran: batch job `klt-sim-bfebb74dec16`,
  `batch_runner_version_mismatch` (fleet runner klt 0.10.0 against this repo's pinned client
  0.9.0), open as #525. One corner at three parameter values is the single-corner case #522
  allows to run locally. The harness is batch-only, so this record was assembled by hand
  with `channel_eye_post.py` and `write_record.py`, as `20261206T110413Z-l1-nominal/` was;
  once #525 resolves, `run_channel_eye.sh t16-landing` is the fleet path to the same record.
- **3/3 units `pass`, `klt` exit 0**: 98 readings per unit, every limit met at every unit
  (T-01, T-09, T-15, T-16, T-18, T-26). Runtime 47 / 36 / 34 s a unit, about 600 MB peak.
- Netlist pins (sha256, first 8 hex; `report.json.gz` → `environment.netlist_closure`):
  `tb_ch_landing.cir` `853a5070`, `tb_body.inc` `00f413a5`, `prbs7_stim.inc` `16b26320`,
  `design/aib_pad_esd.spice` `415582ef`, `design/aib_tx_data.spice` `667c5313`,
  `design/aib_rx_data.spice` `7863828c`, `design/aib_rx_inv.spice` `8cd42264`,
  `spec/channel/channel_rc.cir` `260eaf46`. Every pin but the deck's own is the grid's and
  the spread's: the same cells on the same bench.
- Measurements, limits, stimulus and analysis come from the same `request("ch")` builder as
  every CH request (`gen_channel_eye.py`, `landing_request()`). The grid and the spread
  predate #494 and #501: their T-01 is the edge count and their T-09 carries `t09_dwell_*`.

**T-16 margin** here is 30 ps less the edge's distance from the 500 ps nominal, at the worst
of the eight edges; the row's limit is 470-530 ps.

## Result (3/3 units, `klt` exit 0)

The eight T-16 edges in ps. The first two columns are the committed fleet records at this
PVT point and `(kr, kc)`; the last three are this record.

| T-16 edge | declared load | physical grid | landing 0 | landing 22.3 fF | landing 29.946 fF |
|---|---:|---:|---:|---:|---:|
| `t16_df_cf_long` | 493.000 | 493.422 | 493.422 | 493.076 | 492.978 |
| `t16_df_cf_short` | 493.519 | 493.956 | 493.958 | 493.588 | 493.494 |
| `t16_df_cr_long` | 493.139 | 493.566 | 493.566 | 493.213 | 493.117 |
| `t16_df_cr_short` | 493.519 | 493.956 | 493.958 | 493.588 | 493.494 |
| `t16_dr_cf_long` | 505.335 | 505.121 | 505.121 | 505.338 | 505.413 |
| `t16_dr_cf_short` | 505.335 | 505.121 | 505.120 | 505.337 | 505.413 |
| `t16_dr_cr_long` | 505.335 | 505.121 | 505.121 | 505.338 | 505.413 |
| `t16_dr_cr_short` | 505.335 | 505.121 | 505.120 | 505.337 | 505.413 |

| Unit | Binding edge | T-16 margin against 30 ps | against the grid (23.422 ps) | against the declared load (23.000 ps) |
|---|---|---:|---:|---:|
| landing 0 (the grid's deck) | `t16_df_cf_long` 493.422 ps | **23.422 ps** | 0 | +0.422 ps |
| landing 22.3 fF | `t16_df_cf_long` 493.076 ps | **23.076 ps** | **−0.346 ps** | +0.076 ps |
| landing 29.946 fF | `t16_df_cf_long` 492.978 ps | **22.978 ps** | **−0.444 ps** | **−0.022 ps** |

- **T-16 passes at the estimated load.** The binding edge keeps 22.98 ps of its 30 ps target
  at the 108.9 fF total and 23.08 ps at the 22.3 fF landing (52.98 and 53.08 ps against the
  60 ps fallback edge). No verdict moves.
- **The landing's cost is real and small: 0.35-0.44 ps at the binding edge.** Every
  falling-data edge arrives earlier, by 0.346-0.368 ps at 22.3 fF and 0.444-0.462 ps at
  29.946 fF, and every rising-data edge later, by 0.22 and 0.29 ps. The physical grid is the
  record T-16 is cited from, so that citation is optimistic by this amount.
- **The declared 0.1 pF load bounds the estimate to within 0.022 ps, and is not strictly
  conservative at the 108.9 fF total.** The 22.3 fF landing sits between the two fixtures
  (23.000 < 23.076 < 23.422 ps). The 108.9 fF total reads 0.022 ps beyond the declared
  fixture, 0.07 % of the 30 ps bound, in the expected direction: 108.9 fF is a heavier load
  than either fixture's, 78.954 fF of cells here or a linear 100 fF.
- The other rows move as a heavier far pin should and stay inside their limits: T-15's
  `t15_af_br_long` −11.70 → −12.26 → −12.44 ps (limit ±60 ps), T-26 0.668 → 0.680 → 0.684
  pJ/bit (**simulated**), T-18's best eye height 0.6595 → 0.6594 → 0.6593 V (limit 0.09 V)
  with 12 windows open, T-01 `t01_bit_errors` 0 over 2540 samples at all three, T-09's
  longest excursion 0 on all four pins.

## Probes (local single units, klt 0.9.0, unrecorded)

- **The landing deck at 0 is the grid's deck.** The grid's own deck (`tb_ch_spread.cir`,
  `ch_device_load` 1) run on this host at this corner is **bit-identical to the landing-0
  unit on all 67 measurements the two requests share**: the zero-valued `Cland` is inert.
- **The 0.022 ps is resolved on one host.** The declared-load deck (`ch_device_load` 0) run
  on this host reads `t16_df_cf_long` 493.000 ps, the spread record's digit, and the grid
  deck 493.422 ps, the grid record's. The two probes differ from their fleet records by at
  most 0.001 and 0.002 ps on any T-16 edge (the `short` ones).
- **Host against fleet.** This host's ngspice 47 build and the fleet's agree on the four
  `long` T-16 edges to the digit and differ by at most 0.003 ps on any T-15/T-16 crossing,
  0.13 % on the smallest T-18 windows and 0.065 % on a T-09 peak. The committed records'
  values are the citable ones.

## What is not shown

- **The load is the DR-0031 estimate, not an extraction.** The landing, routing and package
  capacitance are unmeasured and the clock-pin sweep has not been run (T-24's standing gap;
  #435). The 29.946 fF unit is a stress reading of "about 109 fF" on this corner, not a
  prediction of it.
- **The T-24 readings are small-signal, at fixed bias.** The pin swings rail to rail in the
  transient, so "108.9 fF total" names the T-24 metric, not an effective transient
  capacitance.
- **The landing is at the far pins only**, all four lanes (each receiver pad has one). The
  TX pads have landings too; the near-end load is not this question and is not modelled.
- **One unit of the 180-unit grid.** The grid's other three `(kr, kc)` pairs keep 23.74 to
  24.32 ps without a landing (`record.json` → `param_groups`); they were not run with one.
- **The `SIM` leg, single instance, CH only.** No mismatch run, no TC value, no `MEAS`.
  T-26 is **simulated**; no measurement exists.
