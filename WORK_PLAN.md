# Work Plan

Backlog snapshot from current GitHub label state, maintained by the Guide role.
Direction lives in the hand-written roadmap: [`ROADMAP.md`](ROADMAP.md).

The body below is a snapshot of GitHub label state as of the last merged docs-maintenance PR — it may lag live labels until the next one merges. `git log -1 -- WORK_PLAN.md` finds the merge that wrote it, and dates the snapshot.

<!-- guide:plan-body:start -->
_Generated: 2026-12-01T01:37:42Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

- **#168**: feat(sim): record T-13/T-14 TX skew Monte Carlo and ratify skew definition (DR-0019) *(held: champion ratification hold)*
- **#188**: feat(spec,sim): decide T-29 loopback selection and add the L1 on-die SIM record *(held: champion ratification hold)*
- **#374**: feat(design,sim): adopt diodevdd_2kv as the primary pad diode (DR-0030) and record the failing 0.5 A T-25 transient *(held: champion ratification hold)*

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

- **#454**: main red: check_no_host_paths flags sim/redundancy-mux/records/20261113T174852Z/report.json.gz (not in host_path_baseline.json) *(held)*

## Important

`loom:important`; taken before unlabelled work.

- **#9**: spec: T-21 placement-error target leaves zero allocation for phase-spacing error *(held)*
- **#194**: T-20 SIM leg: no end-to-end sampling-margin confirmation exists, and two of its inputs are open *(held)*
- **#196**: T-25 SIM leg: the 0.5 A ESD transient is blocked on the T-24/T-25 device trade (DR-0017, DR-0018)

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

_None._

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

- **#136**: T1 item 6 (Monte Carlo): TX skew campaigns T-13/T-14 (klt yield) — open PR #168 (held)
- **#196**: T-25 SIM leg: the 0.5 A ESD transient is blocked on the T-24/T-25 device trade (DR-0017, DR-0018) — open PR #374 (held)

## In Progress

Issues currently being built (`loom:building`).

- **#29**: spec: decide the T-05 shift-redundancy layout (AIB 1.2 shifts two signals, shared spares)
- **#176**: T-29 SIM: no loopback mux exists in design/, so loopback modes L1/L2 are unverifiable
- **#177**: RX receiver buffer adds up to 0.103 UI of DDR half-period off-centring after the pin, where T-16 is graded
- **#247**: Re-synthesize and re-place-and-route with the remap in: confirm the tx_d0/tx_d1 path closes setup at 500 MHz

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

_None._

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides).

- **#168**: feat(sim): record T-13/T-14 TX skew Monte Carlo and ratify skew definition (DR-0019) — closes #136 *(held: champion ratification hold)*
- **#188**: feat(spec,sim): decide T-29 loopback selection and add the L1 on-die SIM record — closes #176 *(held: champion ratification hold)*
- **#374**: feat(design,sim): adopt diodevdd_2kv as the primary pad diode (DR-0030) and record the failing 0.5 A T-25 transient *(held: champion ratification hold)*

## Proposed

Issues carrying `loom:curated`.

- **#3**: Track the gap to T1 (klayout-tools design-evidence-tiers.md) *(curated)*
- **#9**: spec: T-21 placement-error target leaves zero allocation for phase-spacing error *(curated)* *(held)*
- **#27**: Pin down AIB 1.2 §3.3.1 shift pattern against rtl/shift_redundancy.v (T-05) *(curated)* *(held)*
- **#29**: spec: decide the T-05 shift-redundancy layout (AIB 1.2 shifts two signals, shared spares) *(curated)*
- **#136**: T1 item 6 (Monte Carlo): TX skew campaigns T-13/T-14 (klt yield) *(curated)*
- **#176**: T-29 SIM: no loopback mux exists in design/, so loopback modes L1/L2 are unverifiable *(curated)*
- **#177**: RX receiver buffer adds up to 0.103 UI of DDR half-period off-centring after the pin, where T-16 is graded *(curated)*
- **#185**: channel_eye_post's binding-corner label always reads `mixed` instead of the supply voltage *(curated)* *(held)*
- **#195**: T-21 SIM half of the forwarded-clock alignment contract is still a gap after #175 *(curated)* *(held)*
- **#196**: T-25 SIM leg: the 0.5 A ESD transient is blocked on the T-24/T-25 device trade (DR-0017, DR-0018) *(curated)*
- **#226**: T1 item 7 (analog): submit the committed 45-corner pex delta campaign and record delta[] once klt pex can simulate an sg13g2 extraction *(curated)* *(held)*
- **#247**: Re-synthesize and re-place-and-route with the remap in: confirm the tx_d0/tx_d1 path closes setup at 500 MHz *(curated)*
- **#285**: Remove sim/channel-eye/scratch94: the #111 keep premise expired when the committed ESD diode was resized *(curated)* *(held)*
- **#454**: main red: check_no_host_paths flags sim/redundancy-mux/records/20261113T174852Z/report.json.gz (not in host_path_baseline.json) *(curated)* *(held)*

## Proposed (Architect / Hermit)

- **#280**: Move the shared klt sim row summariser out of sim/channel-eye: four families post-process through another family's directory *(hermit)* *(held)*
- **#285**: Remove sim/channel-eye/scratch94: the #111 keep premise expired when the committed ESD diode was resized *(hermit)* *(held)*
- **#450**: Remove the closed #386 rx-threshold-study scaffolding (23 files, 4779 lines) *(hermit)* *(held)*

## Epics

_None._

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 3 |
| Very important | 1 |
| Important | 3 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 0 |
| In Progress (`loom:building`) | 4 |
| Held, no other bucket | 11 |
| PRs awaiting review | 0 |
| Approved PRs awaiting merge | 3 |
| Curated | 14 |
| Architect / Hermit proposals | 3 |
| Active epics | 0 |
<!-- guide:plan-body:end -->
