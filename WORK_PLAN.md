# Work Plan

Backlog snapshot from current GitHub label state, maintained by the Guide role.
Direction lives in the hand-written roadmap: [`ROADMAP.md`](ROADMAP.md).

The body below is a snapshot of GitHub label state as of the last merged docs-maintenance PR — it may lag live labels until the next one merges. `git log -1 -- WORK_PLAN.md` finds the merge that wrote it, and dates the snapshot.

<!-- guide:plan-body:start -->
_Generated: 2026-12-07T23:10:37Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

- **#168**: feat(sim): record T-13/T-14 TX skew Monte Carlo and ratify skew definition (DR-0019) *(held: champion merge-risk hold)*

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

_None._

## Important

`loom:important`; taken before unlabelled work.

- **#136**: T1 item 6 (Monte Carlo): TX skew campaigns T-13/T-14 (klt yield)
- **#194**: T-20 SIM leg: no end-to-end sampling-margin confirmation exists, and two of its inputs are open *(held)*

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

_None._

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

- **#136**: T1 item 6 (Monte Carlo): TX skew campaigns T-13/T-14 (klt yield) — open PR #168 (held)

## In Progress

Issues currently being built (`loom:building`).

- **#29**: spec: decide the T-05 shift-redundancy layout (AIB 1.2 shifts two signals, shared spares)
- **#177**: RX receiver buffer adds up to 0.103 UI of DDR half-period off-centring after the pin, where T-16 is graded
- **#435**: Re-run channel-eye, clock-path and Monte Carlo records on the promoted diodevdd_2kv pad netlist (DR-0030 follow-up)
- **#484**: rtl: no per-group output-enable control for T-28 / T-29 (OE absent from rtl/)
- **#493**: sim/mc: the T-15/T-16 negative controls no longer detect on the direct-drive TX bench

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

- **#485**: feat(rtl): add the per-group output enable at the wire group's pins

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides).

- **#168**: feat(sim): record T-13/T-14 TX skew Monte Carlo and ratify skew definition (DR-0019) — closes #136 *(held: champion merge-risk hold)*

## Proposed

Issues carrying `loom:curated`.

- **#3**: Track the gap to T1 (klayout-tools design-evidence-tiers.md) *(curated)*
- **#27**: Pin down AIB 1.2 §3.3.1 shift pattern against rtl/shift_redundancy.v (T-05) *(curated)* *(held)*
- **#29**: spec: decide the T-05 shift-redundancy layout (AIB 1.2 shifts two signals, shared spares) *(curated)*
- **#136**: T1 item 6 (Monte Carlo): TX skew campaigns T-13/T-14 (klt yield) *(curated)*
- **#177**: RX receiver buffer adds up to 0.103 UI of DDR half-period off-centring after the pin, where T-16 is graded *(curated)*
- **#185**: channel_eye_post's binding-corner label always reads `mixed` instead of the supply voltage *(curated)* *(held)*
- **#195**: T-21 SIM half of the forwarded-clock alignment contract is still a gap after #175 *(curated)* *(held)*
- **#226**: T1 item 7 (analog): submit the committed 45-corner pex delta campaign and record delta[] once klt pex can simulate an sg13g2 extraction *(curated)* *(held)*
- **#285**: Remove sim/channel-eye/scratch94: the #111 keep premise expired when the committed ESD diode was resized *(curated)* *(held)*
- **#435**: Re-run channel-eye, clock-path and Monte Carlo records on the promoted diodevdd_2kv pad netlist (DR-0030 follow-up) *(curated)*
- **#457**: sim/channel-eye: pin the l1 (timeout_s, units-per-job) fleet pair in a test, as the spread pair already is *(curated)*
- **#467**: rtl/aib_channel_dir.v:8 header comment is stale after the #247 re-synthesis (fold into the next re-synthesis) *(curated)* *(held)*
- **#484**: rtl: no per-group output-enable control for T-28 / T-29 (OE absent from rtl/) *(curated)*
- **#493**: sim/mc: the T-15/T-16 negative controls no longer detect on the direct-drive TX bench *(curated)*

## Proposed (Architect / Hermit)

- **#280**: Move the shared klt sim row summariser out of sim/channel-eye: four families post-process through another family's directory *(hermit)* *(held)*
- **#285**: Remove sim/channel-eye/scratch94: the #111 keep premise expired when the committed ESD diode was resized *(hermit)* *(held)*
- **#511**: Use one checker-suite list for evidence CI and the item 10 audit *(hermit)* *(held)*

## Epics

_None._

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 1 |
| Very important | 0 |
| Important | 2 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 0 |
| In Progress (`loom:building`) | 5 |
| Held, no other bucket | 9 |
| PRs awaiting review | 1 |
| Approved PRs awaiting merge | 1 |
| Curated | 14 |
| Architect / Hermit proposals | 3 |
| Active epics | 0 |
<!-- guide:plan-body:end -->
