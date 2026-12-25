# L1 on-die loopback, ONE nominal corner on the committed bench (1 corner)

Supporting evidence for **T-29** (issue #176, [DR-0033](../../../../spec/decisions/0033-t29-loopback-selection.md)),
added in response to the PR #188 review: a trace that the *committed* `sim/channel-eye/tb_l1.cir`
(`0360240f`) runs and returns every reading. It is **not** a PVT-FULL result and grades nothing.
Append-only; do not edit.

**Scope: TC (test configuration). Nothing here is a CH claim.** One corner establishes
that the bench runs and what it reads there; it does not establish T-09 or T-29 across
PVT, on a physical route, or at independent R/C settings.

## How it was run

`klt sim` 0.9.0 (`signoff/KLT_VERSION`), `--backend local` (a single corner, so it stays
on this host), ngspice 47, IHP SG13G2 PDK `v0.3.0`. `request.json` is
`sim/channel-eye/request_l1_1g.json` (with the #501 `t09_longest_*` measurements and
`analysis.linearize`) reduced to one corner, with `backend` set to `local` and `remote`
removed: process `mos_tt`, every supply 1.20 V, 27 °C, `kr_l1 = kc_l1 = 1`.
This record was assembled by hand with `sim/channel-eye/channel_eye_post.py` and
`sim/harness/write_record.py`, not by `run_channel_eye.sh`, which is batch-only.

Netlist pins (sha256, first 8 hex): `tb_l1.cir` `0360240f`, `tb_body.inc` `00f413a5`,
`prbs7_stim.inc` `16b26320`, `design/aib_pad_esd.spice` `415582ef`,
`design/aib_tx_data.spice` `667c5313`, `design/aib_rx_data.spice` `7863828c`,
`design/aib_rx_inv.spice` `8cd42264`, `spec/channel/channel_rc.cir` `260eaf46`.
`tb_l1.cir`, `tb_body.inc` and `prbs7_stim.inc` are copied here.

## Result (1/1 corner, `klt sim` exit 0, 22/22 readings returned, no limits graded)

| Reading | Value |
|---|---|
| Largest pin excursion, `t09_under_a` / `t09_under_b` | 0.008856029 x VOS |
| Other peaks (x VOS) | over a 0.007182072, b 0.006964634, c 0.006894126, cb 0.007193088; under c 0.008827024, cb 0.008827024 |
| Longest single excursion outside threshold (`t09_longest_*`, all 8) | 0 s |
| `t01_dout_edges_a`, `_b` | 57.0 (not cited: an edge count does not show bits were received correctly, `d7bb6b3`) |
| `t26_energy_per_bit_simulated_j` | 0.508 pJ/bit, **simulated** |

## Not shown

- The route is the RC ladder with `l_mm = 0`, so it cannot ring; a physical-route T-09 grade
  needs its parasitics (#182).
- One R/C pair and one PVT point only; the mixed R/C settings and the other 44 PVT points
  are untested here. The 135-corner rerun on current cells remains open in #446.
- Sampled-bit correctness is not graded; the live L1 request has no grading limits.
