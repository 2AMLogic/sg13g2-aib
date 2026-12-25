# channel-eye `ch-spread` — CH-3MM-RC at the declared ±20 % channel R/C spread, T-01 window re-run (#494)

**Scope: CH (the modeled die-to-die channel CH-3MM-RC), not the test configuration.** This is
the T-12 sensitivity run (#193), re-run because T-01's count window changed (#494). It is
**simulated** evidence against a **declared** channel model (`spec/channel/channel_rc.cir`,
`spec/channel-model.md`): there is no die-to-die assembly to measure, so the ±20 % corners
bound the sensitivity to a declared input, they do not measure a channel.

- Request `request.json` (= `sim/channel-eye/request_ch_spread_1g.json`), bench
  `tb_ch_spread.cir`, stimulus `prbs7_stim.inc`, body `tb_body.inc`.
- **180 units, 180/180 with a status, all `pass`**: PVT-FULL (45 corners) at each of the
  four (kr, kc) pairs in {0.8, 1.2}. `klt` exit code 0 (every limit met). 23 batch jobs,
  fleet runner klt 0.9.0, PDK v0.3.0.
- Cell: `design/aib_pad_esd.spice` at `415582ef…` in `report.json.gz` →
  `environment.netlist_closure`, the DR-0034 cell (PR #492) and the cell of
  `20261205T075053Z-t16-xdp2-grid/`. That record runs in the physical receiver connection
  (`ch_device_load` 1); this one in the deck's default, the declared 100 fF far-end load
  (`ch_device_load` 0), as the #193 spread record `20261113T223804Z-ch-spread` was.
- Same measurements, limits, stimulus and analysis as the nominal CH request
  `20261205T112338Z-ch` — both come from the one generator builder, so they cannot drift.
- **Nothing here is a bound change, a model change, a spec change or a design change.**
  No `spec/` row and no limit was edited; earlier records are untouched (append-only).

## Why the record exists: T-01 read 65

The #435 re-run of this request on the same cell (`20261205T101615Z-ch-spread`, not in this
tree) read `t01_dout_edges_a` = **65.0** against 63.5-64.5 at `mos_ss`, 1.08 V, 27 °C,
`kr` = 0.8 with `kc` = 0.8 and with `kc` = 1.2. No edge was gained or lost. T-01 counted
the DOUT mid-rail crossings inside one PRBS period aligned to the *launched* edges,
[14, 141) ns, and the receiver output lags a launched edge by a corner- and
polarity-dependent delay. At that corner the lag of a fall is 1.00 ns, so the fall launched
at bit 13 crosses at 14.000 ns, the window's first sample, and the same pattern phase, the
fall launched at bit 140, at 141.000 ns, its last: one phase is seen at both ends.

The lag was measured on this deck (unrecorded probes, klt 0.9.0; see "Probes" below):

| corner | rise lag | fall lag |
|---|---|---|
| `mos_ss` / 1.08 V / 27 °C, `kr` = `kc` = 0.8 | 0.47 ns | 1.00 ns |
| `mos_ss` / 1.08 V / −40 °C, `kr` = `kc` = 0.8 | 0.44 ns | 1.15 ns |
| `mos_ss` / 1.08 V / 125 °C, `kr` = `kc` = 0.8 | 0.52 ns | 0.88 ns |

So the same netlist reads 63, 64 or 65 by corner and by solver sample placement. The other
five rows are unaffected: they measure against the RX pin or integrate over the period.

## What changed: a window no crossing can reach

`gen_channel_eye.py` → `edge_lag_window()` now places both T-01 boundaries on bit edges that
no crossing can reach for any launch-to-crossing lag in [0.05, 1.5] ns, and reads the
expected count off the pattern for that window:

- window **[16, 135) ns**, 119 UI; expected **57** edges (those launched at bits 21-133);
  limit 56.5-57.5, the same ±0.5 shape.
- The start sits after the 7-bit run of ones (bits 14-20): the edge launched at bit 14
  crosses by 14 + lag, the next is launched at bit 21.
- The end sits in the 2-bit run of zeros (bits 133-134), the last gap before the one-UI
  alternation of bits 135-140: an edge launched at bit 133 crosses by 133 + lag, the next is
  launched at bit 135.
- Both ends move. A guard at the start alone, [15, 141) ns, reads **63 on lane A and 64 on
  lane B at 27 °C** and **62 on lane A at −40 °C**: lane B carries the complement, so its
  fall launched at bit 14 sits on the 15 ns boundary, and the fall launched at bit 140 on
  lane A sits on the 141 ns boundary, which is also the end of the simulation.
- The window is lag-invariant for any lag under 2 UI, against a measured worst of 1.17 ns;
  `test_channel_eye.py` sweeps both lanes over the lag range and seven sample grids.

**The measured quantity is redefined, not relaxed.** T-01 is still "every launched edge
reaches DOUT", but 57 of the 64 pattern edges are counted, not all 64. The seven not
counted are the edge that opens the 7-bit run (bit 14, a rise after a one-bit low) and the
six edges of bits 135-140 (a rise after a two-bit low, then five one-bit pulses). Both
situations also occur inside the window, at bits 39-42, 64-68, 98-101, 116-118 and
120-122. The limit was not widened: `CLAUDE.md` forbids relaxing the spec to make a result
pass, and a 63.5-65.5 band would have accepted the mis-count. T-01 carries no spec limit of
its own — `spec/target-spec.md` defines its `SIM` leg through T-14.

## Result per row, per spread corner

Every row passes at every one of the four spread corners. The figure is the row's
**binding** (smallest-margin) measurement, the same one `record.json` → `param_groups`
names. Spread corners are ordered `kr` / `kc`.

| row | binding measurement | limit | kr .8 / kc .8 | kr .8 / kc 1.2 | kr 1.2 / kc .8 | kr 1.2 / kc 1.2 | verdict |
|---|---|---|---|---|---|---|---|
| T-01 | `t01_dout_edges_a` | 56.5–57.5 counts | 57.0 | 57.0 | 57.0 | 57.0 | pass ×4 |
| T-09 | `t09_dwell_over_a` | ≤ 0.4 ns | 0.0 ns | 0.0 ns | 0.0 ns | 0.0 ns | pass ×4 |
| T-15 | `t15_af_br_long` | ±60 ps | −11.00 ps | **−12.34 ps** | −10.80 ps | −11.48 ps | pass ×4 |
| T-16 | `t16_df_cf_long` | 470–530 ps | 506.11 ps | **493.00 ps** | 505.98 ps | 493.69 ps | pass ×4 |
| T-18 | `t18_eye_height_ok_v` | ≥ 90 mV | 538.9 mV | 538.6 mV | 538.9 mV | **538.4 mV** | pass ×4 |
| T-26 | `t26_energy_per_bit_simulated_j` | ≤ 1 pJ | 0.646 pJ | 0.768 pJ | 0.646 pJ | **0.769 pJ** | pass ×4 |

**T-01 reads 57.0 on both lanes at all 180 units**, including the two that read 65 in the
#435 run: `mos_ss` / 1.08 V / 27 °C at `kr` 0.8 / `kc` 0.8 and at `kr` 0.8 / `kc` 1.2
(`report.json.gz`, measurements `t01_dout_edges_a` and `t01_dout_edges_b`). The row's
binding corner is arbitrary: every measurement has the same 0.5 margin.

Bold marks each row's worst spread corner. The binding corners: T-15 and T-16 bind at
`mos_ff` / −40 °C for `kc` 0.8 and at `mos_ss` (27 °C, and 125 °C for T-15's last pair) for
`kc` 1.2; T-18 at `mos_ss` / 125 °C and T-26 at `mos_ff` / 125 °C at every pair. Per-row
measurement counts in each 45-corner group:
T-01 90, T-09 720, T-15 180, T-16 360, T-18 1845, T-26 180 — all `pass`, zero `fail`, zero
`error`. T-26 is **simulated** energy per bit; no measurement exists (`record.json` says so
in `energy_label`).

The five rows other than T-01 are read from an unchanged deck: only the T-01 expression
differs from the request the #435 run used, and those five rows passed there too (#494).

## Probes behind the window (unrecorded)

Both on this commit's deck and cell, klt 0.9.0 through `uvx`, `tran 2p 141n 0 5p`. Neither
is a record: they exist to size the window and are quoted here so the numbers have a source.

- **Local, one unit** (`--backend local`): `mos_ss` / 1.08 V / 27 °C, `kr` = `kc` = 0.8.
  RX-pin and DOUT-A mid-rail crossings, first sample after each: pin fall 13.2875 ns →
  DOUT fall 14.0000 ns (bit 13); pin rise 14.2875 → DOUT rise 14.4725 (bit 14); pin fall
  21.2925 → DOUT fall 22.0025 (bit 21). T-01 by window, lanes A / B: [14, 141) 65 / 64,
  [15, 141) 63 / 64, [15, 140) 62 / 63, [16, 135) 57 / 57. At `mos_ss` / 1.08 V / −40 °C,
  same pair (second local unit): [14, 141) 64 / 64, [15, 141) 62 / 64, [16, 135) 57 / 57;
  DOUT-A fall launched at bit 13 crosses at 14.1525 ns.
- **Fleet, 24 units** (3 batch jobs of 8: `mos_ss` and `mos_ff`, 1.08 and 1.32 V,
  −40/27/125 °C, `kr` = `kc` 0.8 and 1.2). Launch-to-crossing lag spans **0.26 ns** (rise,
  `mos_ff` / 1.32 V / −40 °C, `kr` = `kc` 0.8) to **1.17 ns** (fall, `mos_ss` / 1.08 V /
  −40 °C, `kr` = `kc` 1.2); the RX-pin lag alone spans 0.17-0.32 ns. With the old window
  the count is 65 on lane A only at the 27 °C, `kr` = `kc` = 0.8 unit and 64 on every other
  unit and lane; with [16, 135) it is 57 on both lanes at all 24.

Not established: the lag at the `mos_tt`, `mos_sf` and `mos_fs` corners (the 180 units of
this record all count 57 there, which is the invariance the row needs, but their lags were
not read), and the lag in the L2 wire-bond loopback beyond its 45 counts of 57
(`20261205T113137Z-tc`).

## What this record does not change

- **T-12 is not cited as a covered row.** The channel model is an input definition, not a
  block measurable; citing it as evidence of itself is circular, and the pinned grader
  (0.9.0) reads no T-12 `spec_row` in any measurement. The reasoning is that of
  `20261113T223804Z-ch-spread/README.md` ("Why T-12 is still a declared gap").
- **No row is re-cited here.** Citing these records under item 5 is #435's step; this
  record and its nominal and L2 companions are left for it.
- **The receiver's slow fall is not addressed.** It is the mechanism behind the failing
  T-19 record at the same corner (#190), which is tracked separately and outside #494.
- **T-01 no longer counts seven of the 64 edges** (above). Recovering all 64 needs a longer
  stimulus so the window can end inside the next period's 7-bit run; that is a bench
  change beyond this fix.

## No decompressed `report.json` copy

As for `20261113T223804Z-ch-spread`, this record carries only `report.json.gz`: it is not
cited as evidence, so nothing reads it through the grader. The nominal companion
`20261205T112338Z-ch` carries the plain `report.json` the cited channel-eye records have.
Verify this report with:

```bash
gzip -dc sim/channel-eye/records/20261205T111232Z-ch-spread/report.json.gz | python3 -c 'import json,sys; r=json.load(sys.stdin); t=[m["value"] for c in r["corners"] for m in c["measurements"] if m["name"].startswith("t01_")]; print(len(r["corners"]), r["status"], set(t))'
# 180 pass {57.0}
```

## Reproduce

```bash
sim/channel-eye/run_channel_eye.sh ch-spread    # writes a NEW records/<UTC>-ch-spread/
```

Needs `PDK_ROOT` and `uvx`; goes to the batch fleet (no local loop, no fallback). This
record's own run is append-only evidence and is never overwritten.
