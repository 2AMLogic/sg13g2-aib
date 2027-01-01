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
15 of 22 T1 signoff rows read `met`. The redrawn column matches all 879 devices,
including its 96 pad diodes, on the PDK runset. Analog LVS (`4.analog`) and
power delivery (`11.analog`) both meet their criteria. Six rows read `unmet`.
`9.analog` has stale evidence pending the 45-corner batch replay of the updated DC bench.
`5.analog` reads `partial_coverage`: no cited row fails, and ten simulation
records cover twelve of the 18 declared rows (DR-0034). T-25's 0.5 A transient passes its
receiver-isolation screen with the conducting secondary clamp. T-16 passes both
CH spread fixtures, with 23.42 ps of margin on the physical receiver and 23.00 ps
on the declared 100 fF load. Item 5 cites the declared-load spread for T-16.
The schematic T-24 sweep passes at all 45 corners. The data RX pin peaks at
87.54 fF and each clock RX pin at 83.96 fF against 100 fF. Both data pads fail
the extracted screen below. The clock RX pins still need extraction.
For `6.analog`, T-10 and T-19 pass (T-19 since the DR-0042 re-run,
`sim/mc/records/20261228T041846Z-t19/`) and T-13 and T-14 fail. On December 5, the T-15 and T-16
controls on both pads missed 500 fF at the receiver input `rxi`, behind `XResd`. The 10:32Z replacement
controls on DR-0034 added 1.5 pF at the timed pad `rxp`. All 900 degraded
draws fell outside the limit for each row (DR-0035). T-15 passes the per-corner pair gate, also with
poly-resistor mismatch beside the MOS mismatch (#524; `sim/mc/records/20261224T014451Z-t15-rmm/`), with gaps for
diode mismatch (no per-instance model in the pinned PDK, #524), extracted column skew (#541; on the
shipped stream the strapped column is inside the limit at all 45 corners, 45.84 ps at the worst of nine feed
and switching cases against 929 ps before #609, `layout/pex/records/20261228T134223Z/`; the rail feed and
lateral coupling stay unmodelled) and
off-typical process statistics (DR-0038 and DR-0039, #558). With 1,000 draws
per corner, T-16 misses the DR-0037 one-sided 95% bound on σ at two of 45
corners, by 2.22 ps at SS/1.08 V/125 °C and 1.67 ps at SS/1.08 V/27 °C, and by
2.61 ps and 1.54 ps at the same corners with poly-resistor mismatch beside the
MOS (#524; `sim/mc/records/20261224T060329Z-t16-rmm/`).
T-13 and T-14 are measured on the current pad (2026-12-10, #447, unloaded TX pair, TX on PAD) and fail the pooled 7σ gate (lower bounds 5.97 and 5.30 against 7). Per corner T-13's 7σ window holds at all 45 corners and T-14's misses at 3 (11 at a one-sided 95 % bound on σ); both controls detect.
`7.analog` reads `unmet` / `check_failed` because T-24 fails on the extracted data pads. The
shipped stream's 45-corner link campaign passes
(`layout/pex/records/20261227T232055Z/`, #591): both ends of each link extracted, T-01 with zero
bit errors at all 45 corners on the DR-0042 receiver, and T-09, T-15 to T-18 and T-26 passing with
it; T-15 is cited there as well on the shipped stream's 45-corner column campaign
(`layout/pex/records/20261228T134223Z/`). The pin legs' delta campaign has run on the same stream
(`layout/pex/records/20261228T045443Z/`): T-06, T-07, T-08, T-11 and T-28 pass extracted, and
T-24 fails, 217.5-224.1 fF on the data TX pad and 127.3-129.5 fF on the data RX pad against
100 fF (#687). Item 7 cites those reports; the data RX and data TX citations grade
`check_failed` and the clock TX citation (no T-24 reading) grades `met`. Item 8 cites only the
schematic reading for T-24 and still counts it as unmeasured. This extraction omits the two pad
diodes per unit. A separate data RX estimate includes the diodes and a field-solved landing
and gives 128.4–156.4 fF across PVT (DR-0043, #687).
[Data RX evidence](layout/pex/records/20261229T091612Z/README.md)

T-22 and T-23 meet their geometric limits. The item 8 characterization
report counts 19 passing rows, four failing rows (T-09 in L2, T-13, T-14
and T-16), and seven unmeasured rows; T-02, T-03 and T-04 pass from RTL,
layout and netlist structure records (#660), and T-15 left the failing rows
for the unmeasured ones when its column spread came inside the limit and its
item 6 gap stayed declared. DRC clean carries the deck's own disclosure:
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
Post-layout, with both link ends extracted from the shipped stream on the DR-0042 receiver,
the [45-corner link campaign](layout/pex/records/20261227T232055Z/record.json) reads zero bit
errors at every corner (`t01_open_phases` 6 to 14), where the preceding streams read 32 at
`mos_ss/1.080V/-40C`.

Maturity ladder: spec ratified → I/O cell simulated across PVT → channel
simulated end to end over the channel model → I/O column DRC-clean →
assembled and LVS-clean → post-layout re-verification → shuttle seat →
measured silicon. **Current position: spec ratified; digital data-path
verification, PDK/synthesis smoke, analog I/O cells and a structurally checked
I/O column stream — graded in the signoff record above. Column DRC passes within the deck's coverage.
Analog and digital LVS and power delivery pass. Six T1 rows remain unmet.
They cover analog simulation, statistical verification, post-layout verification, the analog
testbench attestation and the two characterization aggregates. The four redrawn PEX extractions omit
the ESD diodes. The 45-corner DR-0040 results apply to the preceding stream.**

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
