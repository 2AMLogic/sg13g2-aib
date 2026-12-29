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

**16 of 22 T1 rows meet signoff, five are unmet and one is inapplicable.**

Both partitions meet items 1–4 and 9–11. Digital also meets items 5 and 7,
and digital item 6 is inapplicable. The PDK runset matched all 96 physical
pad diodes on the redrawn column. The remaining rows are recorded below.
[Signoff record](signoff/block-manifest.signoff.json)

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
- **Item 6 / analog.** T-10 passes. T-19 has an RX-pin coverage gap. The
  archived #398 D-pin test reported fail with an unbracketed hold boundary
  in every above-limit draw. The December 28 D-pin re-run on DR-0042 (#591)
  passed its bench.
  T-13 and T-14 fail their pooled gates. On both promoted pads, the T-15 and T-16
  controls missed 500 fF at `rxi`. The December 5 10:32Z controls detected
  1.5 pF at `rxp` (DR-0035). T-16 misses its per-corner 7σ gate at two of
  45 corners (DR-0037), with MOS mismatch alone and with poly-resistor mismatch
  beside the MOS (#524, records of 2026-12-24). T-15 passes the pair gate under
  both. Its gaps include diode mismatch (#524, also applies to T-16), the rail feed and
  lateral coupling of the extracted column (#541; its 45-corner campaign passes on the shipped stream, 45.84 ps at the worst), and
  off-typical process statistics (DR-0038 and DR-0039, accepted as a gap under #542, tracked in #558).
- **Item 7 / analog.** Four extraction reports bind the redrawn stream. The curated
  extractor omits the ESD primitives. The shipped stream's 45-corner pin campaign has run with
  the T-24 benches' substrate reference defined (`layout/pex/records/20261228T045443Z/`):
  T-24 fails extracted on both data pads, so `7.analog` reads `unmet` / `check_failed`; the omitted ESD loads are still missing (#687). The preceding stream's 45-corner pin and link
  campaigns are archived in `layout/pex/records/`.
- **Item 8, both partitions.** The report follows the records: of 30 rows,
  18 pass, 4 fail (T-09 in L2, T-13, T-14 and T-16) and 8 are `not-yet-measured`. T-02, T-03
  and T-04 pass from the RTL round trips, the column's slot record (20 TX and 20 RX data wires)
  and the clock-pair structure record (#660). T-15 moved from `fail` to `not-yet-measured` when
  its column spread came inside the limit at TT on the strapped stream (#609) and at all 45
  corners on the shipped stream (`layout/pex/records/20261228T134223Z/`); its item 6 gap
  stays declared for the rail feed and the lateral-coupling model that campaign cannot supply (#541).

Both promoted pads have pre-layout channel simulations over CH-3MM-RC at
nominal R/C and across the ±20 % spread. Column DRC reads `met`. The promoted layout meets T-22 and T-23 at their target limits.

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
  sensitivity for T-19 (#198); study receiver sizing (#190) and verify
  T-19 at the RX pins for both edges and CH/TC (#670). The DR-0042 D-pin
  re-run (#591) passed on 2026-12-28; then the T-20 end-to-end
  sampling-margin confirmation (#194), which also needs T-21.
- **Grade T-03 (wires per direction) in the item 8 report**, after #248. Done
  when `measurements/row-evidence.json` cites an RTL and a layout record for
  N = 20 and the row no longer reads `not-yet-measured`. Done in #660, which
  also graded T-02 and T-04.
- **Pin the AIB 1.2 §3.3.1 shift pattern against the RTL** (#27), after #29.

## Later

- **Post-layout T-01** (#577): with both ends of the link extracted, the data
  receiver closes the DOUT sampling eye at `mos_ss/1.080V/-40C`. Question: which
  cell's parasitics do it, the receiver's input behind the ESD resistor, its
  output, or the forwarded clock's timing?
- **Post-layout T-24** (#687): the 45-corner re-run with the substrate reference
  pinned fails on the extracted side at 270 of 270 data-pad rows
  (`layout/pex/records/20261228T045443Z/`). Total pin capacitance also rests on
  the ESD loads the curated extractor omits, and the clock pin is unmeasured. (T-08 post-layout closed in
  #552 / DR-0040.)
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
above hold T-21. The failing T-13, T-14 and T-16 statistical
measurements and the remaining coverage gaps, including T-19, keep items 6 and 8 open.

## Not planned

- The AIB adapter layer, any protocol above the wires, the interposer or
  package; a conformance claim against the AIB specification (README, Scope).
- Designing a DLL or duty-cycle corrector here; this repo specifies the
  interface only.
- An ESD measurement: T-25 plans no `MEAS` leg.
