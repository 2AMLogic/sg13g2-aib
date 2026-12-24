# Work Plan

Backlog snapshot from current GitHub label state, maintained by the Guide role.
Direction lives in the hand-written roadmap: [`ROADMAP.md`](ROADMAP.md).

The body below is a snapshot of GitHub label state as of the last merged docs-maintenance PR — it may lag live labels until the next one merges. `git log -1 -- WORK_PLAN.md` finds the merge that wrote it, and dates the snapshot.

<!-- guide:plan-body:start -->
_Generated: 2026-12-24T08:07:42Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

- **#592**: docs(pex): localize the T-01 failure to the extracted receiver *(held: champion ratification hold)*
- **#624**: Bump Repo Skills 0.29.20 -> 0.29.29 *(held: champion merge-risk hold)*

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

_None._

## Important

`loom:important`; taken before unlabelled work.

- **#194**: T-20 SIM leg: no end-to-end sampling-margin confirmation exists, and two of its inputs are open *(held)*
- **#195**: T-21 SIM half of the forwarded-clock alignment contract is still a gap after #175 *(held)*
- **#524**: T-15/T-16 item 6 coverage: resistor and diode mismatch is not in the graded spread
- **#541**: T-15 item 6: extracted 20-lane column-skew link bench has no owner (split from #535) *(held)*
- **#551**: T-24 PEX leg: the extracted pin capacitance depends on the bench's substrate reference, not only on the pin (recorded failing at 101.4–116.2 fF)
- **#577**: T-01 fails post-layout at mos_ss/1.08 V/-40 C with both link ends extracted
- **#591**: Change the data receiver so T-01 holds with both link ends extracted (DR-0041)
- **#609**: Receive lane skew 206–929 ps vs 60 ps (AIB Gen1) and T-16 corner misses: split from #608

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

_None._

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

_None._

## In Progress

Issues currently being built (`loom:building`).

- **#177**: RX receiver buffer adds up to 0.103 UI of DDR half-period off-centring after the pin, where T-16 is graded
- **#182**: layout: the L1 TopMetal2 loopback route does not exist, so its R/C emulation band is declared, not extracted
- **#524**: T-15/T-16 item 6 coverage: resistor and diode mismatch is not in the graded spread
- **#551**: T-24 PEX leg: the extracted pin capacitance depends on the bench's substrate reference, not only on the pin (recorded failing at 101.4–116.2 fF)
- **#577**: T-01 fails post-layout at mos_ss/1.08 V/-40 C with both link ends extracted
- **#591**: Change the data receiver so T-01 holds with both link ends extracted (DR-0041)
- **#609**: Receive lane skew 206–929 ps vs 60 ps (AIB Gen1) and T-16 corner misses: split from #608

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

_None._

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides).

- **#592**: docs(pex): localize the T-01 failure to the extracted receiver — closes #577 *(held: champion ratification hold)*
- **#624**: Bump Repo Skills 0.29.20 -> 0.29.29 *(held: champion merge-risk hold)*

## Proposed

Issues carrying `loom:curated`.

- **#3**: Track the gap to T1 (klayout-tools design-evidence-tiers.md) *(curated)*
- **#177**: RX receiver buffer adds up to 0.103 UI of DDR half-period off-centring after the pin, where T-16 is graded *(curated)*
- **#182**: layout: the L1 TopMetal2 loopback route does not exist, so its R/C emulation band is declared, not extracted *(curated)*
- **#195**: T-21 SIM half of the forwarded-clock alignment contract is still a gap after #175 *(curated)* *(held)*
- **#467**: rtl/aib_channel_dir.v:8 header comment is stale after the #247 re-synthesis (fold into the next re-synthesis) *(curated)* *(held)*
- **#524**: T-15/T-16 item 6 coverage: resistor and diode mismatch is not in the graded spread *(curated)*
- **#541**: T-15 item 6: extracted 20-lane column-skew link bench has no owner (split from #535) *(curated)* *(held)*
- **#551**: T-24 PEX leg: the extracted pin capacitance depends on the bench's substrate reference, not only on the pin (recorded failing at 101.4–116.2 fF) *(curated)*
- **#577**: T-01 fails post-layout at mos_ss/1.08 V/-40 C with both link ends extracted *(curated)*
- **#591**: Change the data receiver so T-01 holds with both link ends extracted (DR-0041) *(curated)*
- **#609**: Receive lane skew 206–929 ps vs 60 ps (AIB Gen1) and T-16 corner misses: split from #608 *(curated)*
- **#635**: layout: L1 route extraction leaves inter-lane coupling unmeasured, and --check-record cannot express a non-zero compensation capacitor *(curated)*

## Proposed (Architect / Hermit)

- **#621**: Remove the two superseded delta-table blocks from layout/pex/README.md: GitHub truncates the 636 KiB file at 500 KiB *(hermit)* *(held)*

## Epics

_None._

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 2 |
| Very important | 0 |
| Important | 8 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 0 |
| In Progress (`loom:building`) | 7 |
| Held, no other bucket | 5 |
| PRs awaiting review | 0 |
| Approved PRs awaiting merge | 2 |
| Curated | 12 |
| Architect / Hermit proposals | 1 |
| Active epics | 0 |
<!-- guide:plan-body:end -->
