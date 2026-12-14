# Roadmap

An AIB Gen1-class die-to-die parallel I/O channel on IHP SG13G2, built to a
ratified spec with every claim traced to a recorded result.

Planning snapshot of 2026-12-05. Signoff evidence below reviewed on
2026-12-12 against `main` at `fbfe06f`.

The verdict of record is [`signoff/block-manifest.signoff.json`](signoff/block-manifest.signoff.json)
(grader pinned in `signoff/KLT_VERSION`); the per-row table is
[`measurements/characterization-report.md`](measurements/characterization-report.md).
[`WORK_PLAN.md`](WORK_PLAN.md) is a generated snapshot of tracker labels; this
file is the reasoned sequence. The checklist in tracking issue #3 predates
the signoff record.

## Where it stands

**T1 signoff record: 14 of 22 rows `met`, 1 `not_applicable`, 7 `unmet`.**

Items 1 to 3 (design sources, layout, DRC), `4.digital`, and 9 to 11 (testbenches,
hygiene, power delivery; `11.analog` excepted) read `met`, as do `5.digital` and
`7.digital`; `6.digital` is `not_applicable`. `4.analog` and `11.analog` read
`unmet`: the column LVS against the DR-0031 pad-diode reference is a `mismatch`
(48 additional reference cards). Issue #523 covers the layout redraw and physical
extraction of the promoted diode. The other unmet rows are `5.analog`,
`6.analog`, `7.analog`, `8.analog` and `8.digital` (detail in
`signoff/README.md`):

- **Item 5 / analog.** Twelve of 18 rows are covered. The six declared gaps
  are T-09, T-17, T-20, T-21, T-24 and T-29. DR-0034 gave the pad a conducting secondary clamp:
  T-25's 0.5 A transient passes its receiver-isolation screen, and T-16's
  physical-receiver and declared 100 fF spread fixtures both pass. Item 5 cites
  the declared-load spread for T-16 and the nominal and spread sampled-bit
  records for T-01 (#564). T-09 and T-17 retain test-configuration gaps.
  T-24 has passing data RX schematic readings (86.57 fF worst case) and awaits the clock-pin sweep. T-20, T-21
  and T-29 remain open in #194, #195 and #446. T-12 verifies the channel
  netlist against its declared table (DR-0029, #384). DR-0026 and DR-0028
  removed the ungraded SIM legs of T-02, T-04 and T-05. The T-05 load and
  delay measurements remain inputs to T-20 and T-13.
- **Item 6 / analog.** T-10 passes and T-19 fails on the #398 data receiver.
  T-13 and T-14 fail their pooled gates. On both promoted pads, the T-15 and T-16
  controls missed 500 fF at `rxi`. The December 5 10:32Z controls detected
  1.5 pF at `rxp` (DR-0035). T-16 misses its per-corner 7σ gate at two of
  45 corners (DR-0037). T-15 passes the pair gate. Its gaps include resistor and diode
  mismatch (#524, also applies to T-16), extracted column skew (#541), and
  off-typical process statistics (DR-0038 and DR-0039, accepted as a gap under #542, tracked in #558).
- **Item 7 / analog.** The 45-corner `klt pex` delta campaigns ran under klt 0.10.0:
  on the TX and RX pin legs (#226, #554) and on the `channel-eye` and `clock-path`
  link legs with both ends extracted in one run (#226). T-06, T-07, T-11 and T-28
  pass extracted on the pin legs; T-24 and T-08 miss their bounds, and T-24's
  extracted value depends on how the bench references the substrate. T-09, T-15,
  T-16, T-17, T-18 and T-26 pass extracted on the link legs; T-01 misses its bound
  at `mos_ss/1.080V/-40C` (#591, DR-0041). Every post-layout number is a layout-extracted
  estimate on the layout as drawn, which is not the DR-0031 cell, and no record
  models anything between the cells.
- **Item 8, both partitions.** The report follows the records: of 30 rows,
  13 pass, 5 fail (T-09 in L2, T-13, T-14, T-16 and T-19) and 12 are `not-yet-measured`.

Both promoted pads have pre-layout channel simulations over CH-3MM-RC at
nominal R/C and across the ±20 % spread. Column DRC reads `met`. Analog
column LVS awaits the #523 redraw and verified diode extraction.

## Now

Can start today; each is one pull request. #270 is in build.

1. **Bring the README status paragraph and ladder position in line with the
   signoff record** (#270). The README still says no PVT or channel
   simulation exists and that I/O-cell LVS mismatches. Done when both
   statements match the committed record.

Recently landed: the per-corner reading of the three failing Monte Carlo
rows (#269, PR #293), the `.gitignore` cleanup (#260, PR #262), the item 7
analog extraction re-bound to the post-#248 reordered stream (#253,
PR #272), the `gen_redundancy_mux.py` strict-flag conversion and the
PWL-helper consolidation it carried (#256, #257; PR #264), the I/O-column
slot order with both spares at one end (#248, PR #254), and the T-16
margin recovery in `aib_pad_esd` under the ruled option `design` (#251,
PR #332): `XResd` is `w=2u l=1u` (was `l=2u`); the channel-bench T-16
margin at the declared +20 % channel-C (kr = kc = 1.2) corner was
1.331 ps, and the worst over PVT-FULL × the four (kr, kc) spread pairs
is 19.92 ps. The 470-530 ps bound and the corner are unchanged.

## Next

- **Instantiate the shift-redundancy remap ahead of the TX input register**
  (#246), then **re-synthesize and re-place-and-route and confirm the
  `tx_d0`/`tx_d1` path closes setup at 500 MHz** (#247). Both wait on PR
  #249, which carries the decision record placing the remap (closes #232).
- **Loopback follow-ups**, after #176 (PR #188): rename the `l1` port to
  what it selects (#181), draw and extract the L1 TopMetal2 loopback route
  (#182), fix the binding-corner label in `channel_eye_post` (#185).
- **Receiver timing**, after #177 (PR #201): measure the receiver's slew
  sensitivity for T-19 (#198); size `aib_rx_data` for rise/fall symmetry or
  show T-19 closes without it (#190); then the T-20 end-to-end
  sampling-margin confirmation (#194), which also needs T-21.
- **Grade T-03 (wires per direction) in the item 8 report**, after #248. Done
  when `measurements/row-evidence.json` cites an RTL and a layout record for
  N = 20 and the row no longer reads `not-yet-measured`. No issue yet.
- **Pin the AIB 1.2 §3.3.1 shift pattern against the RTL** (#27), after #29.

## Later

- **Post-layout T-01** (#591, diagnosed in DR-0041): with both ends of the link
  extracted, the data receiver closes the DOUT sampling eye at
  `mos_ss/1.080V/-40C`. The parasitics are named: the PMOS mirror load's two
  nodes carry 5.1 fF of wiring (`C_7` on `d2`, `C_8` on `d1`) on a stack that is
  starved at that corner, and the pre-layout margin (0.30 UI) is smaller than
  what they cost. Open: the receiver change, to land with the DR-0031 redraw.
- **Post-layout T-24 and T-08** (#551, #552): T-24's `PEX` leg needs a
  bench that pins the substrate reference before its verdict is read, and the
  driver's extracted output resistance exceeds 80 Ω at the slow corner.
- **Post-layout legs of T-13 and T-14, and the T-30 signoff row**, after
  item 7 / analog. Question: what does the pre-layout campaign (#136) show?
- **A `consumes:` edge to the SG13G2 DLL canary.** Question: does the
  sibling meet the T-21 contract in `spec/dll-interface.md`? DR-0020 records
  the gaps as of the last comparison.
- **2 Gb/s stretch**, not before 1 Gb/s closes (`CLAUDE.md`); **shuttle seat
  and measured silicon**, the last two ladder rungs. Question: which loopback
  subset (L1, L2) a seat can hold.

## Blocked and waiting

Waiting on a maintainer decision:

- **Approved pull requests under a hold**: #168 (T-13/T-14 Monte Carlo and
  the skew definition), #188 (T-29 loopback selection), #201 (T-19 aperture
  referred to the RX pin), #249 (remap placement). Most of Next queues here.
- **#107** rewrites the T-05 shift redundancy and conflicts with `main`; a
  triage note on #29 says a later merged change may have superseded it.
- **Spec questions**: T-21 placement-error allocation (#9); the T-21 SIM
  half, which this repo cannot close without designing a DLL (#195); T-12's disposition
  (DR-0029, proposed) awaits ratification. The T-24/T-25 pad-diode trade that
  once gated the ESD transient was ruled (q210, q314) and is carried by the
  proposed DR-0031 and DR-0034 (#196).
- **Proposed removals** awaiting a decision: #213, #220, #241, #245, #261,
  #285. New `loom:hermit` proposals land between stamps; the live set is the
  tracker's open `loom:operator` queue, not this list.

Item 5 / analog stays `unmet` on its six declared gaps. The spec questions
above hold T-21. The failing T-13, T-14, T-16 and T-19 statistical
measurements and the remaining coverage gaps keep items 6 and 8 open.

## Not planned

- The AIB adapter layer, any protocol above the wires, the interposer or
  package; a conformance claim against the AIB specification (README, Scope).
- Designing a DLL or duty-cycle corrector here; this repo specifies the
  interface only.
- An ESD measurement: T-25 plans no `MEAS` leg.
