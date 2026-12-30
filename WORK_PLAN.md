# Work Plan

Backlog snapshot from current GitHub label state, maintained by the Guide role.
Direction lives in the hand-written roadmap: [`ROADMAP.md`](ROADMAP.md).

The body below is a snapshot of GitHub label state as of the last merged docs-maintenance PR — it may lag live labels until the next one merges. `git log -1 -- WORK_PLAN.md` finds the merge that wrote it, and dates the snapshot.

<!-- guide:plan-body:start -->
_Generated: 2026-12-30T11:57:36Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

- **#592**: docs(pex): localize the T-01 failure to the extracted receiver *(held: champion ratification hold)*

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

_None._

## Important

`loom:important`; taken before unlabelled work.

- **#194**: T-20 sampling margin: end-to-end DDR simulation and per-corner analysis *(held)*
- **#195**: T-21 SIM half of the forwarded-clock alignment contract is still a gap after #175 *(held)*
- **#541**: T-15 item 6: extracted 20-lane column-skew link bench has no owner (split from #535)
- **#577**: T-01 fails post-layout at mos_ss/1.08 V/-40 C with both link ends extracted
- **#609**: Receive lane skew 206–929 ps vs 60 ps (AIB Gen1) and T-16 corner misses: split from #608 *(held)*
- **#670**: T-19 SIM-MC coverage for the falling-edge capture path and TC at the RX pins *(held)*
- **#687**: T-24: redesign the data RX pad network to meet the 100 fF pin-load limit

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

_None._

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

_None._

## In Progress

Issues currently being built (`loom:building`).

- **#177**: RX receiver buffer adds up to 0.103 UI of DDR half-period off-centring after the pin, where T-16 is graded
- **#577**: T-01 fails post-layout at mos_ss/1.08 V/-40 C with both link ends extracted
- **#661**: Sweep the clock receiver pins' capacitance against the T-24 limit over PVT
- **#687**: T-24: redesign the data RX pad network to meet the 100 fF pin-load limit

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

- **#693**: sim/mc/t16-diag: complete T-16 screen, 1,200 of 1,200 draws (#609)
- **#695**: feat: redraw the data RX pad for the 100 fF pin budget

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides), and PRs marked `*(draft: not queued)*` are drafts the Champion queue skips.

- **#592**: docs(pex): localize the T-01 failure to the extracted receiver — closes #577 *(held: champion ratification hold)*

## Proposed

Issues carrying `loom:curated`.

- **#3**: Track the gap to T1 (klayout-tools design-evidence-tiers.md) *(curated)*
- **#177**: RX receiver buffer adds up to 0.103 UI of DDR half-period off-centring after the pin, where T-16 is graded *(curated)*
- **#195**: T-21 SIM half of the forwarded-clock alignment contract is still a gap after #175 *(curated)* *(held)*
- **#467**: rtl/aib_channel_dir.v:8 header comment is stale after the #247 re-synthesis (fold into the next re-synthesis) *(curated)* *(held)*
- **#541**: T-15 item 6: extracted 20-lane column-skew link bench has no owner (split from #535) *(curated)*
- **#577**: T-01 fails post-layout at mos_ss/1.08 V/-40 C with both link ends extracted *(curated)*
- **#609**: Receive lane skew 206–929 ps vs 60 ps (AIB Gen1) and T-16 corner misses: split from #608 *(curated)* *(held)*
- **#661**: Sweep the clock receiver pins' capacitance against the T-24 limit over PVT *(curated)*
- **#687**: T-24: redesign the data RX pad network to meet the 100 fF pin-load limit *(curated)*

## Proposed (Architect / Hermit)

- **#671**: Run the maximum-deck and L1 layout record checks once per evidence job *(hermit)* *(held)*
- **#672**: Retire the PEX pin probe's duplicate environment-backend run *(hermit)* *(held)*
- **#674**: Print archived DR-0040 pin and link tables on demand *(hermit)* *(held)*
- **#692**: Share the L1 and L2 setup in the clock-path runner *(hermit)*
- **#694**: Share first-seen evidence paths between pin and netlist closure checks *(hermit)*
- **#696**: Share the one-sided sigma bound between the per-corner grader and the T-16 screen summary *(hermit)*

## Epics

_None._

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 1 |
| Very important | 0 |
| Important | 7 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 0 |
| In Progress (`loom:building`) | 4 |
| Held, no other bucket | 5 |
| PRs awaiting review | 2 |
| Approved PRs awaiting merge | 1 |
| Curated | 9 |
| Architect / Hermit proposals | 6 |
| Active epics | 0 |
<!-- guide:plan-body:end -->
