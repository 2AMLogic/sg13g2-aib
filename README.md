# sg13g2-aib

A die-to-die parallel I/O channel in the class of the open Advanced
Interface Bus (AIB) Gen1 specification, published through CHIPS Alliance —
many short, unterminated, low-swing wires with a forwarded clock — on
[IHP SG13G2](https://github.com/IHP-GmbH/IHP-Open-PDK), a 130 nm SiGe
BiCMOS open PDK, designed by AI agents driving
[klayout-tools](https://github.com/2AMLogic/klayout-tools), xschem + ngspice
on the analog side and Yosys/OpenROAD on the digital side.

**Status: specification ratified; RTL, analog I/O cells and a first graded
T1 signoff record in place.**
The spec ([`spec/target-spec.md`](spec/target-spec.md), ratified by #2) is the
reference. The data-path RTL and its cocotb benches exist, as do the analog I/O
cells (`design/`) and a structurally checked I/O column stream (`layout/`).
Per the committed T1 signoff record
([`signoff/block-manifest.signoff.json`](signoff/block-manifest.signoff.json)),
14 of 22 T1 signoff rows read `met` — item 3 (DRC) clean with the I/O column
included, item 4 digital LVS, and digital corner and post-route verification
(`5.digital`, `7.digital`). Seven rows read `unmet`, each for the reason its
record gives: `4.analog` `check_failed` and `11.analog` `lvs_did_not_pass` — the
whole-column LVS rerun against the current reference reads `mismatch` (4,540 drawn
devices against 4,636 reference devices). The GDS retains the antenna diode. The reference
uses two simulation-model cards for `diodevdd_2kv`. Issue #523 covers the
physical diode reference, redraw and LVS replay.
`5.analog` reads `partial_coverage`: no cited row fails, and ten simulation
records cover twelve of the 18 declared rows (DR-0034). T-25's 0.5 A transient passes its
receiver-isolation screen with the conducting secondary clamp. T-16 passes both
CH spread fixtures, with 23.42 ps of margin on the physical receiver and 23.00 ps
on the declared 100 fF load. Item 5 cites the declared-load spread for T-16.
The data RX schematic passes its 100 fF screen at 86.57 fF. Its post-layout
leg is recorded under item 7, and T-24 awaits the clock-pin sweep.
For `6.analog`, T-10 passes and T-19 fails. On December 5, the T-15 and T-16
controls on both pads missed 500 fF at the receiver input `rxi`, behind `XResd`. The 10:32Z replacement
controls on DR-0034 added 1.5 pF at the timed pad `rxp`. All 900 degraded
draws fell outside the limit for each row (DR-0035). T-15 passes the per-corner pair gate, also with
poly-resistor mismatch beside the MOS mismatch (#524; `sim/mc/records/20261224T014451Z-t15-rmm/`), with gaps for
diode mismatch (no per-instance model in the pinned PDK, #524), extracted column skew (#541) and
off-typical process statistics (DR-0038 and DR-0039, #558). With 1,000 draws
per corner, T-16 misses the DR-0037 one-sided 95% bound on σ at two of 45
corners, by 2.22 ps at SS/1.08 V/125 °C and 1.67 ps at SS/1.08 V/27 °C.
T-13 and T-14 are measured on the current pad (2026-12-10, #447, unloaded TX pair, TX on PAD) and fail the pooled 7σ gate (lower bounds 5.97 and 5.30 against 7). Per corner T-13's 7σ window holds at all 45 corners and T-14's misses at 3 (11 at a one-sided 95 % bound on σ); both controls detect.
`7.analog` `check_failed` — the five cited `klt pex` delta reports measure thirteen I/O rows
post-layout: T-08 now passes across PVT-FULL on the data TX, CLK and CLKB pins (45.21–77.45 Ω pull-up,
47.43–75.81 Ω pull-down against 40–80 Ω, DR-0040), while T-24 (receiver-pin capacitance,
101.4–116.2 fF against ≤ 100 fF) and T-01 (sampled-bit transfer at `mos_ss/1.080V/-40C`, where no
DOUT sampling phase is open post-layout) miss their bounds on the extracted side. T-24's extracted
value is not yet a property of the pin: it depends on how the bench references the substrate
(`layout/pex/README.md`). `8.analog` and `8.digital` `check_failed` —
the item-8 aggregate envelopes read `fail` (13 pass, 5 fail, 12
not-yet-measured, of 30 spec rows). The item-8 failing rows are T-09 in the L2
wire-bond setup, T-13, T-14, T-16 and T-19. The thirteen post-layout rows are layout-extracted estimates on the layout as drawn, which is not the DR-0031 cell; every number here is simulated. DRC clean carries the deck's own disclosure:
no violation of the rules the curated sg13g2 deck evaluates, not full sg13g2
DRC signoff — the latch-up and pad rules are not transcribed, the deck has no
ESD rules at all, and the pad/ESD structure is covered only by the generic
rules on its base layers.

**Built agent-native.** Every specification, decision record, testbench, and
line of documentation here is produced by AI agents working from a ratified
spec and an append-only evidence trail — not human-authored work that agents
merely assisted with. Verification is the product: every claim traces to a
recorded result under PVT corners. Where the agents hit friction with the
open-source tooling — most often
[klayout-tools](https://github.com/2AMLogic/klayout-tools) — that friction is
filed as a public issue against the tool itself, so the fix benefits everyone
using SG13G2, not just this repo.

## Why this block, on this node

Die-to-die links are the opposite of a SerDes. Instead of one fast lane over
a lossy channel, they use many slow wires over a channel of a few
millimetres: no termination, no equalization, no clock recovery — a
forwarded clock, simple CMOS drivers and receivers at reduced swing, and
tight skew between wires. The difficulty moves from the signal to the
array: per-wire area and capacitance, ESD at a level suited to an assembly
that never leaves the package, clock-to-data skew across a whole column of
I/O cells, and redundancy for wires that fail.

The open AIB specification gives the class a public definition to design
against. This repo pairs with `sg13g2-serdes` on the same PDK — die-to-die
and long-reach as the two ends of chip I/O — and it uses SG13G2's CMOS only;
no HBTs are needed for a channel this short.

## Scope

- **In scope**: the I/O cell (driver, receiver, ESD, pad) at a pitch the
  spec ratifies; a channel of N data wires plus forwarded clock; TX/RX
  data path and DDR capture; per-wire redundancy muxing; loopback and test
  modes; the column/array layout.
- **From a sibling**: forwarded-clock alignment and duty-cycle correction
  (a DLL). This repo has no `consumes:` edge yet; it specifies the DLL
  interface and does not design one. The SG13G2 DLL canary opened alongside
  this repo is the candidate.
- **Not in scope**: the AIB adapter layer and any protocol above the
  physical wires; the interposer or package.
- **Not claimed**: conformance with the AIB specification. "AIB Gen1-class"
  names the architecture this block follows.

## Target specification (ratified: [`spec/target-spec.md`](spec/target-spec.md), #2)

Headline rows only; the spec has the full set (T-01 to T-30), each with its
verification code, PVT scope and the AIB section it was read from. Results hold
for the modeled channel (CH) or for the test configuration (TC), never blurred:
see [`spec/test-configuration.md`](spec/test-configuration.md).

| Parameter (row) | Target | Fallback | Stretch |
|---|---|---|---|
| Rate per wire, DDR (T-01) | 1 Gb/s per wire (500 MHz forwarded clock) | 500 Mb/s | 2 Gb/s per wire (stretch goal) |
| Data wires per direction (T-03) | 20 TX + 20 RX + forwarded clock | 8 + 8 | 40 + 40 |
| Spare wires (T-05) | 2 per channel, shift redundancy | none | — |
| Signalling (T-06) | unterminated, full-rail CMOS at VDDIO (1.2 V) | — | reduced swing |
| Channel model (T-12) | CH-3MM-RC, 3 mm RLC line ([`spec/channel-model.md`](spec/channel-model.md)) | CH-1MM | CH-5MM |
| Data-to-data skew at TX (T-13) | ≤ 0.04 UI | ≤ 0.08 UI | ≤ 0.04 UI |
| Data-to-clock skew at TX (T-14) | ≤ 0.02 UI | ≤ 0.04 UI | ≤ 0.02 UI |
| I/O cell pitch (T-22) | 55 µm | 80 µm | 40 µm |
| Energy per bit, TX + RX (T-26, simulated) | ≤ 1 pJ/bit | ≤ 2 pJ/bit | ≤ 0.5 pJ/bit |
| Signoff (T-30) | DRC + LVS clean, I/O column included | — | — |

**Rate per wire (T-01).** The DDR target is **1 Gb/s per wire**; **2 Gb/s per wire** is a
stretch goal, not a recorded result. The 1 Gb/s point is simulated, pre-layout, over the
modeled die-to-die channel (CH): the corrected channel-eye spread record
([`20261205T111232Z-ch-spread`](sim/channel-eye/records/20261205T111232Z-ch-spread/README.md))
counts 57 DOUT transitions on each lane at all 180 corners — PVT-FULL at each of the four
R/C pairs of CH-3MM-RC's ±20 % spread, with the declared 100 fF far-end load — 360 of 360
passing. This historical check counted edges. The December 12 sampled-bit runs
found a sampling phase with zero bit errors at every [nominal corner](sim/channel-eye/records/20261212T210051Z-ch/rows.json)
and every [spread corner](sim/channel-eye/records/20261212T211433Z-ch-spread/rows.json).

Maturity ladder: spec ratified → I/O cell simulated across PVT → channel
simulated end to end over the channel model → I/O column DRC-clean →
assembled and LVS-clean → post-layout re-verification → shuttle seat →
measured silicon. **Current position: spec ratified; digital data-path
verification, PDK/synthesis smoke, analog I/O cells and a structurally checked
I/O column stream — graded in the signoff record above. Column DRC passes within the deck's coverage.
Analog column LVS reports a mismatch. The redraw and diode extraction are tracked in #523. Seven T1 rows read
`unmet`. These include `4.analog` and `11.analog` on the LVS result,
`5.analog` on its six declared gaps, none a failing row (twelve of 18 rows covered,
DR-0034), `6.analog` on the failed T-19
capture-window measurement for T-19 (T-10 passes, T-15 passes its pair gate with a coverage gap open,
T-13, T-14 and T-16 do not meet the 7σ gate), `7.analog` on T-24 and T-01 failing in the
cited `klt pex` delta reports (T-08 passes post-layout on both data and clock TX pins since DR-0040), `8.analog`/`8.digital` aggregate envelopes
reading `fail`. Thirteen analog I/O rows carry post-layout measurements — layout-extracted
estimates on the layout as drawn, not silicon; every number is simulated.**

## Reproducing results

Every committed result comes from a command below, run from the repo root.
CI (`.github/workflows/ci.yml`) runs the PDK-free ones; the rest need the PDK,
ngspice or Yosys and run on a worker.

```bash
# RTL: cocotb + Icarus through the pinned klt (iverilog on PATH; the
# extra pulls cocotb). The bench is defined once, by the klt request the
# item 5 evidence cites. The negative controls must exit exactly 3.
K="uvx --from klayout-tools[functional-verification]==$(cat signoff/KLT_VERSION) klt"
env -u PDK_ROOT $K functional-verification verification/klt/shift_redundancy.json -o /tmp/fv
env -u PDK_ROOT $K functional-verification verification/klt/datapath_n20.json -o /tmp/fv
env -u PDK_ROOT $K functional-verification verification/klt/datapath_n8.json -o /tmp/fv
scripts/ci/check_local.sh rtl                                      # all five, as CI runs them

# Evidence format and harness self-tests (no tools needed)
python3 -I scripts/ci/test_checkers.py
python3 -I scripts/ci/check_evidence_format.py

# Signoff record: pinned grader, byte-for-byte reproduction
uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" klt signoff \
  --manifest signoff/block-manifest.json --format json | cmp - signoff/block-manifest.signoff.json
```

PDK fetch, OSDI models, the ngspice smoke and the Yosys synthesis smoke are in
[`sim/README.md`](sim/README.md); how the signoff record and the item 9 and 10
attestations are made and checked is in [`signoff/README.md`](signoff/README.md).
Simulated numbers (including energy per bit) are labelled as simulated.

## Repo layout

```
spec/          ratified spec + decision records
rtl/           channel data path, redundancy muxing, test modes
verification/  cocotb testbenches
design/        analog schematics (driver, receiver, ESD)
sim/           testbenches + PVT corner results (ngspice), channel studies
layout/        GDS + DRC/LVS reports, including the I/O column
signoff/       pinned-grader attestations + block manifest
scripts/       CI checkers (evidence format, append-only, check list)
measurements/  silicon characterization (empty until tape-out)
```

## License

Apache License 2.0 — see [LICENSE](LICENSE).
