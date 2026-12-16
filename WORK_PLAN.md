# Work Plan

Backlog snapshot from current GitHub label state, maintained by the Guide role.
Direction lives in the hand-written roadmap: [`ROADMAP.md`](ROADMAP.md).

The body below is a snapshot of GitHub label state as of the last merged docs-maintenance PR — it may lag live labels until the next one merges. `git log -1 -- WORK_PLAN.md` finds the merge that wrote it, and dates the snapshot.

<!-- guide:plan-body:start -->
_Generated: 2026-12-16T04:36:38Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

- **#527**: feat(lvs): prove the diodevdd_2kv positive control on the PDK runset *(held: champion merge-risk hold)*
- **#590**: fix(layout): widen TX output metalization to close post-layout T-08 *(held: champion ratification hold)*
- **#592**: docs(pex): localize the T-01 failure to the extracted receiver *(held: champion ratification hold)*

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

_None._

## Important

`loom:important`; taken before unlabelled work.

- **#194**: T-20 SIM leg: no end-to-end sampling-margin confirmation exists, and two of its inputs are open *(held)*
- **#195**: T-21 SIM half of the forwarded-clock alignment contract is still a gap after #175 *(held)*
- **#552**: T-08 fails post-layout at the slow corner: extracted driver output resistance is 83.5 Ω at ss/1.08 V against 40–80 Ω
- **#577**: T-01 fails post-layout at mos_ss/1.08 V/-40 C with both link ends extracted

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

_None._

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

_None._

## In Progress

Issues currently being built (`loom:building`).

- **#29**: spec: decide the T-05 shift-redundancy layout (AIB 1.2 shifts two signals, shared spares)
- **#177**: RX receiver buffer adds up to 0.103 UI of DDR half-period off-centring after the pin, where T-16 is graded
- **#523**: Align the LVS reference with the extractor's physical diodevdd_2kv device, then redraw the promoted pad and rerun the four cells and the column (T-22/T-23)
- **#552**: T-08 fails post-layout at the slow corner: extracted driver output resistance is 83.5 Ω at ss/1.08 V against 40–80 Ω
- **#577**: T-01 fails post-layout at mos_ss/1.08 V/-40 C with both link ends extracted

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

_None._

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides).

- **#527**: feat(lvs): prove the diodevdd_2kv positive control on the PDK runset *(held: champion merge-risk hold)*
- **#590**: fix(layout): widen TX output metalization to close post-layout T-08 — closes #552 *(held: champion ratification hold)*
- **#592**: docs(pex): localize the T-01 failure to the extracted receiver — closes #577 *(held: champion ratification hold)*

## Proposed

Issues carrying `loom:curated`.

- **#3**: Track the gap to T1 (klayout-tools design-evidence-tiers.md) *(curated)*
- **#27**: Pin down AIB 1.2 §3.3.1 shift pattern against rtl/shift_redundancy.v (T-05) *(curated)* *(held)*
- **#29**: spec: decide the T-05 shift-redundancy layout (AIB 1.2 shifts two signals, shared spares) *(curated)*
- **#177**: RX receiver buffer adds up to 0.103 UI of DDR half-period off-centring after the pin, where T-16 is graded *(curated)*
- **#195**: T-21 SIM half of the forwarded-clock alignment contract is still a gap after #175 *(curated)* *(held)*
- **#467**: rtl/aib_channel_dir.v:8 header comment is stale after the #247 re-synthesis (fold into the next re-synthesis) *(curated)* *(held)*
- **#523**: Align the LVS reference with the extractor's physical diodevdd_2kv device, then redraw the promoted pad and rerun the four cells and the column (T-22/T-23) *(curated)*
- **#524**: T-15/T-16 item 6 coverage: resistor and diode mismatch is not in the graded spread *(curated)* *(held)*
- **#541**: T-15 item 6: extracted 20-lane column-skew link bench has no owner (split from #535) *(curated)* *(held)*
- **#552**: T-08 fails post-layout at the slow corner: extracted driver output resistance is 83.5 Ω at ss/1.08 V against 40–80 Ω *(curated)*
- **#564**: sim/channel-eye: run PVT-FULL CH campaign with sampled-bit T-01 grade and cite under item 5 *(curated)* *(held)*
- **#567**: Measure T-17 forwarded-clock duty-cycle distortion under TC loopback loading *(curated)* *(held)*
- **#577**: T-01 fails post-layout at mos_ss/1.08 V/-40 C with both link ends extracted *(curated)*

## Proposed (Architect / Hermit)

_None._

## Epics

_None._

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 3 |
| Very important | 0 |
| Important | 4 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 0 |
| In Progress (`loom:building`) | 5 |
| Held, no other bucket | 7 |
| PRs awaiting review | 0 |
| Approved PRs awaiting merge | 3 |
| Curated | 13 |
| Architect / Hermit proposals | 0 |
| Active epics | 0 |
<!-- guide:plan-body:end -->
