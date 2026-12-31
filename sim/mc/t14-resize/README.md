# T-14 predriver resize: graded candidate and adoption decision (#708)

**Recommendation: adopt.** The resize passes the pooled 7σ gate on T-14 and on T-13, and
both controls are detected. **Nothing shipped changes here.** `design/`, `layout/`,
`signoff/` and `measurements/` are as before, and **T-14 stays recorded as failing** until
the integration change lands. Everything below is simulated and pre-layout, on unloaded
TX pads.

## Candidate

Commit [`19a43e3c`](https://github.com/2AMLogic/sg13g2-aib/commit/19a43e3ccc17c636db64a59ef952f92f37c145d5).
Its netlists are archived in both records.

| Devices | Shipped width / fingers | Candidate width / fingers |
|---|---|---|
| `XMnd1p`, `XMnd2p` | 4 µm / 2 | 2.68 µm / 1 |
| `XMnr1p`, `XMnr2p` | 8 µm / 4 | 12 µm / 6 |
| `XMnr1n`, `XMnr2n` | 2 µm / 2 | 1.6 µm / 2 |

## Graded results

Records `../records/20261231T160019Z-t13-resize/` and `../records/20261231T160019Z-t14-resize/`.
Requests and decks are the committed T-13 / T-14 ones, unchanged: 45 corners x 20 draws per
leg, `target_sigma` 7. All 900 nominal and 900 control draws per row are measured, none
errored. Grader: `klt yield` 0.10.0, pooled.

| Row | Geometry | Mean / sigma (ps) | Sigma-to-spec | 95 % lower bound | Verdict | Normality | Control |
|---|---|---:|---:|---:|---|---|---|
| T-13 (±40 ps) | shipped (December) | +1.15 / 6.20 | 6.27 | 5.97 | fail | rejected | detected |
| T-13 | **candidate** | +0.18 / 4.47 | 8.90 | **8.48** | **pass** | rejected | detected, 0 of 900 in limit |
| T-14 (±20 ps) | shipped (December) | +0.45 / 3.51 | 5.57 | 5.30 | fail | rejected | detected |
| T-14 | **candidate** | +0.02 / 2.39 | 8.35 | **7.96** | **pass** | consistent | detected, 0 of 900 in limit |

T-13 moves from a lower bound of 5.97σ to 8.48σ. No nominal draw is outside its limit
(T-13 -16.8..+11.9 ps, T-14 -10.5..+7.4 ps). T-13's distribution is not normal, so read its
parametric figure as indicative.

**Per-corner margins** ([per_corner.md](per_corner.md), same grader as `../per_corner.md`):

| Row | Geometry | Corners missing the 7σ window, point | at the 95 % bound on sigma | Smallest margin, point / bound (ps) |
|---|---|---:|---:|---|
| T-13 | shipped | 0 of 45 | 0 of 45 | +8.71 / +2.98 |
| T-13 | candidate | 0 of 45 | 0 of 45 | +9.66 / +2.87 |
| T-14 | shipped | 3 of 45 | 11 of 45 | -6.50 / -12.91 |
| T-14 | candidate | **2 of 45** | **10 of 45** | -1.83 / -8.04 |

The pooled gate is the one these rows are recorded on. DR-0019 leaves pooled against
per-corner closure provisional. **Under a per-corner reading T-14 still misses with the
resize**, although by much less. At 20 draws per corner the bound factor is 1.37, so these
corner figures are coarse.

## T-16 comparison (#609)

This is not graded. It replays the archived screen
([../t14-diag/](../t14-diag/README.md), `c2` is this candidate): 15 corners at 1.08 V,
100 draws each, one seed, no control.

| | Shipped (`m0`) | Candidate (`c2`) |
|---|---:|---:|
| Corners missing the bounded 7σ window | 4 of 15 | 3 of 15 |
| Worst bounded margin | -1.80 ps (`ss/27 °C`) | -2.48 ps (`ss/125 °C`) |
| `sf/-40 °C` bounded margin | +0.31 ps | -0.98 ps |

#609's candidates move `XMnd1p`/`XMnd2p` the other way, to 6 µm (`nand_p1.5x`) and 8 µm
(`nand_p2x`), where this resize goes to 2.68 µm. They cannot both be applied to that pair.
[Its fleet screen](../t16-diag/README.md) collected three corners (draws 100 to 199):

| Corner | `m0` | `nand_p1.5x` | `nand_p2x` |
|---|---:|---:|---:|
| `ss/125 °C` bounded margin (ps) | -3.25 | -1.82 | -6.53 |
| `sf/27 °C` | +7.58 | -3.72 | -5.89 |
| `sf/125 °C` | -0.18 | -0.94 | -2.73 |

The two screens use different draws, so compare each candidate only with its own `m0`.

**Unmeasured:** T-16 on this candidate at the graded 45 corners x 1,000 draws (the screen
has no 1.20 V or 1.32 V corner), its control, and resistor mismatch; nine of #609's twelve
shards; and any combination of this resize with an output-pair change. Graded T-16 stays
with #609. The resize neither closes T-16 nor clearly worsens it.

## Why adopt, and what it does not show

- T-14 clears 7σ with 0.96σ to spare on the lower bound, and T-13 improves and clears too.
- Open: the T-14 per-corner misses above; T-16's worst screened margin is 0.68 ps lower;
  layout, extraction and every other row on the TX cell are unmeasured on the candidate.
- The candidate was picked on a screen of the same cell, then graded here on the recorded
  T-13 / T-14 seeds.
- The December records ran on a 0.10.0 fleet runner, these on 0.10.9 with a later
  ngspice-47 build. Seeds and model-file hashes match. The shipped geometry was not re-run
  on the newer runner.

The integration change (design, layout, LVS, extraction, evidence) is a separate issue,
linked from #708, #711 and #712.

## Replay

The record decks `.include ../../design/...`, which in this tree is the shipped design.
`replay.py` stages the archived candidate netlists beside them, checking hashes:

```bash
python3 -I sim/mc/t14-resize/replay.py t14 <empty dir>
cd <dir>/sim/mc && uvx --from "klayout-tools[yield]==0.10.0" klt sim request_t14.json \
  --backend batch --wait-for-capacity 600 --max-units-per-job 348 -o <work> --report-out report.json.gz
# same for request_t14_ctl.json (exit 3: every control draw misses); join and grade as in ../README.md "Method"
python3 -I sim/mc/t14-resize/gen_report.py --check
```
