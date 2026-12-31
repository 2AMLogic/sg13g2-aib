# Work Log

Chronological record of merged PRs and closed issues. Maintained by the Guide role.

## Entries

## Archives

- [2026-10](work_log/WORK_LOG_2026-10.md)

### 2026-12-31

- **PR #714**: sim(mc): grade the T-14 predriver resize candidate; recommend adopt (#708)
- **PR #710**: sim(mc): trace the T-14 miss to the TX cell's two output edges
- **Issue #708** (closed): T-14: grade the aib_tx_data predriver resize and decide adoption
- **Issue #706** (closed): T-14: make the pooled SIM-MC gate pass
- **PR #592**: docs(pex): localize the T-01 failure to the extracted receiver
- **PR #705**: Share the L1 and L2 setup in the clock-path runner
- **PR #704**: ci: share first-seen evidence paths between pin and closure checks
- **PR #702**: Use gen_common.seed for T-16 lane edits with one or two anchors
- **PR #703**: sim: share the one-sided sigma bound through gen_common (#696)
- **Issue #577** (closed): T-01 fails post-layout at mos_ss/1.08 V/-40 C with both link ends extracted
- **Issue #692** (closed): Share the L1 and L2 setup in the clock-path runner
- **Issue #694** (closed): Share first-seen evidence paths between pin and netlist closure checks
- **Issue #698** (closed): Use gen_common.seed for T-16 lane edits with one or two anchors
- **Issue #696** (closed): Share the one-sided sigma bound between the per-corner grader and the T-16 screen summary

### 2026-12-30

- **PR #700**: layout/pex: retire the pin probe's duplicate environment-backend run
- **PR #701**: Print archived DR-0040 pin and link tables on demand
- **PR #699**: ci: run the maximum-deck and L1 record checks through their self-tests
- **PR #695**: feat: redraw the data RX pad for the 100 fF pin budget
- **Issue #672** (closed): Retire the PEX pin probe's duplicate environment-backend run
- **Issue #674** (closed): Print archived DR-0040 pin and link tables on demand
- **Issue #671** (closed): Run the maximum-deck and L1 layout record checks once per evidence job

### 2026-12-29

- **PR #689**: signoff: cite the pin campaign under 7.analog; T-24 fails post-layout (#551)
- **PR #691**: sim/mc/t16-diag: T-16 screen reached the fleet; three shards measure the sigma's source
- **PR #690**: Measure the corrected data RX pin load against T-24
- **Issue #551** (closed): T-24 PEX leg: the extracted pin capacitance depends on the bench's substrate reference, not only on the pin (recorded failing at 101.4–116.2 fF)

### 2026-12-28

- **PR #685**: layout/pex: the shipped stream's column campaign lands; T-15 column skew passes extracted at 45 corners (Part of #591)
- **PR #684**: layout/pex: pace the column-skew leg's fleet shards like the link legs; record the two paced refusals (Part of #591)
- **PR #683**: sim/pex: ch-spread, T-19 and the pin legs land on the DR-0042 cell; the allowlist is empty (#591)
- **PR #682**: sim: five DR-0042 re-runs land (dc-static, clock-path CH/L1/L2, channel-eye CH); six allowlist entries drop (#591)
- **PR #681**: layout/pex, sim/mc: T-01 extracted and T-10 Monte Carlo pass on the DR-0042 receiver; the runner refuses a fleet refusal (#591)
- **Issue #591** (closed): Change the data receiver so T-01 holds with both link ends extracted (DR-0041)

### 2026-12-27

- **PR #680**: layout/pex, sim/mc: pace the fleet shards of the link legs and T-10 (#591)

### 2026-12-26

- **PR #678**: refactor(sim): reuse the Monte Carlo batch request builder for T-16 diagnostics
- **PR #676**: refactor(sim): share the balanced ngspice min/max builder between T-01 and T-15
- **PR #673**: refactor: remove unused imports, locals and parameters in the I/O column, PEX table and channel-model scripts
- **PR #669**: diag(mc): read the T-16 nominal skew on the current receiver and record the 2026-12-26 screen fleet refusal (Part of #609)
- **Issue #677** (closed): Reuse the Monte Carlo batch request builder for T-16 diagnostics
- **Issue #675** (closed): Share the balanced ngspice min/max builder across T-01 and T-15
- **Issue #668** (closed): Remove unused imports, locals and parameters in the I/O column, PEX table and channel-model scripts

### 2026-12-25

- **PR #667**: docs(pex): correct the fixture-study receiver claim and record the 2026-12-25 delta links fleet refusal (Part of #591)
- **PR #665**: Replace the two superseded delta-table blocks in layout/pex/README.md with --print pointers
- **PR #664**: feat(measurements): grade T-02, T-03 and T-04 in the item 8 report from RTL, layout and netlist records
- **Issue #621** (closed): Remove the two superseded delta-table blocks from layout/pex/README.md: GitHub truncates the 636 KiB file at 500 KiB
- **Issue #660** (closed): Grade T-02, T-03 and T-04 in the item 8 report from RTL, layout and netlist records
- **Issue #659** (closed): Remove the six archived pre-DR-0031 LVS reports from layout/lvs (3.4 MB; git history keeps them)

### 2026-12-24

- **PR #657**: sim(dc-static): retire the superseded DR-0018 2kv bench leg (diodevdd_2kv is now the design)
- **PR #656**: chore(sim): remove the finished T-16 XDp2 and pad-landing study inputs from channel-eye
- **PR #654**: record(pex): column-skew probe on the shipped stream and the campaign's fleet block (Part of #541)
- **PR #650**: chore(layout): stop committing the unread per-cell klt stats dumps
- **Issue #645** (closed): Retire the superseded DR-0018 2kv bench leg in sim/dc-static (diodevdd_2kv is now the design)
- **Issue #652** (closed): Remove the finished T-16 XDp2 and pad-landing study inputs from sim/channel-eye (records stay)
- **Issue #655** (closed): Remove the 12 superseded diagnostic-reference LVS files from layout/lvs (git history keeps them)
- **Issue #649** (closed): Stop committing the four unread per-cell klt stats dumps in layout/stats (2,072 lines)
- **PR #651**: chore(sim): remove the closed io-cell-study scaffolding and its CI coupling
- **PR #646**: feat(design): adopt the DR-0042 balanced PMOS pair in the data receiver and redraw it (Part of #591)
- **Issue #647** (closed): Remove the closed #196 io-cell-study scaffolding (4 files, 1,217 lines), keeping its README and record
- **PR #644**: diag(mc): name the edge and stage behind the two T-16 SS misses (Part of #609)
- **PR #643**: feat(layout): draw one L1 compensation capacitor per lane and bring the line C into band
- **PR #642**: fix(layout): compare every close L1 lane pair in the --check spacing guard
- **PR #641**: feat(layout): record the L1 lane coupling on klt 0.10.9 and let --check-record carry a compensation capacitor
- **PR #639**: record(mc): add the T-16 MOS-plus-resistor mismatch record and its per-corner reading
- **PR #640**: docs: name the shipped stream b47a2b92 where the evidence narrative binds it
- **Issue #182** (closed): layout: the L1 TopMetal2 loopback route does not exist, so its R/C emulation band is declared, not extracted
- **Issue #634** (closed): layout: check_l1_plan's lane-spacing assert buckets without expanding by the spacing, so a violating pair across a bucket boundary is never compared
- **Issue #635** (closed): layout: L1 route extraction leaves inter-lane coupling unmeasured, and --check-record cannot express a non-zero compensation capacitor
- **Issue #524** (closed): T-15/T-16 item 6 coverage: resistor and diode mismatch is not in the graded spread
- **Issue #636** (closed): docs: three evidence-narrative statements name the superseded stream c98eb155 beside a record that binds b47a2b92
- **PR #637**: docs: propose the balanced PMOS pair for the data receiver (DR-0042)
- **PR #633**: feat(layout): draw the L1 TopMetal2 loopback route and record its R/C
- **PR #628**: fix: hold the extracted substrate at bench VSS in the T-24 benches
- **PR #632**: fix: resolve the LVS deck path so a symlinked PDK directory passes
- **Issue #630** (closed): check_runset_reports.py fails when sim/build/pdk is a symlink
- **PR #629**: test(channel-eye): add a T-01 receiver margin probe
- **PR #627**: feat: strap the I/O column rails on TopMetal1 to cut the lane skew
- **PR #626**: record(sim): add the T-15 poly-resistor mismatch record and reword the item 6 gaps
- **PR #616**: fix: clear the four mandatory maximum-deck rules on the I/O column
- **PR #608**: feat: integrate promoted pad diodes and verify column LVS
- **Issue #614** (closed): Investigate four mandatory maximum-DRC rules omitted by the curated I/O column deck (11,450 markers on main)
- **Issue #523** (closed): Align the LVS reference with the extractor's physical diodevdd_2kv device, then redraw the promoted pad and rerun the four cells and the column (T-22/T-23)

### 2026-12-22

- **PR #620**: refactor(pex): read run_pex.sh leg lists from the extraction manifest
- **Issue #619** (closed): Derive PEX campaign leg lists from the generated extraction manifest

### 2026-12-21

- **PR #617**: refactor(sim): own the fleet job ceiling and overhead in gen_common
- **PR #613**: refactor(pex): build pin-leg requests with the dc-static builder
- **Issue #615** (closed): Share the fleet job ceiling and overhead across simulation generators
- **Issue #610** (closed): Reuse the DC-static request envelope for PEX pin legs
- **PR #527**: feat(lvs): prove the diodevdd_2kv positive control on the PDK runset
- **Issue #564** (closed): sim/channel-eye: run PVT-FULL CH campaign with sampled-bit T-01 grade and cite under item 5
- **Issue #567** (closed): Measure T-17 forwarded-clock duty-cycle distortion under TC loopback loading

### 2026-12-19

- **PR #605**: refactor(pex): share link argument formatting and check its producer
- **PR #604**: test(verification): fault both vacated wires in the T-05 shift bench
- **Issue #603** (closed): Share PEX argument formatting with the multi-top link runner
- **Issue #27** (closed): Pin down AIB 1.2 §3.3.1 shift pattern against rtl/shift_redundancy.v (T-05)
- **Issue #29** (closed): spec: decide the T-05 shift-redundancy layout (AIB 1.2 shifts two signals, shared spares)

### 2026-12-17

- **PR #601**: Bump Repo Skills 0.26.1 -> 0.29.20

### 2026-12-16

- **PR #599**: refactor: use shared tt models in the T-24 reference probe
- **PR #590**: fix(layout): widen TX output metalization to close post-layout T-08
- **Issue #598** (closed): Dedupe PDK model/OSDI set in t24_reference_probe via sim/pvt_full
- **Issue #552** (closed): T-08 fails post-layout at the slow corner: extracted driver output resistance is 83.5 Ω at ss/1.08 V against 40–80 Ω

### 2026-12-15

- **PR #596**: feat(pex): add the T-15 column-skew leg to klt pex benches and runner

### 2026-12-14

- **PR #595**: refactor(pex): share single-top extraction arguments in one module
- **PR #582**: test(sim): consolidate exit-4 batch recorder tests in Python
- **Issue #594** (closed): Share manifest-driven single-top PEX arguments across the runner and probes
- **Issue #580** (closed): Consolidate exit-4 simulation recorder tests in one fixture

### 2026-12-13

- **PR #589**: refactor(pex): reuse gen_common.cap_ac in T-24 substrate probe
- **PR #587**: refactor(sim): derive T-13/T-14 control decks from nominal benches
- **PR #585**: docs(pex): record the T-15 column rail findings and two-corner probe
- **PR #584**: refactor(pex): run every delta leg on its committed request in place
- **PR #581**: fix: resolve schematic bench includes in PEX link card check
- **PR #578**: feat(pex): add both-ends-extracted link legs and record their 45-corner campaign
- **PR #576**: refactor(sim): share record lifecycle with local T-25 runner
- **PR #575**: fix(sim): check internal link subcircuit continuity in clock checker
- **PR #574**: fix(sim): discard batch records with lost_shard diagnostics
- **PR #571**: feat(sim): archive T-17 TC loopback clock-path runs and signoff
- **PR #566**: docs(signoff): reconcile promoted-pad timing and skew evidence
- **Issue #588** (closed): Reuse the shared T-24 AC measurement in the substrate probe
- **Issue #586** (closed): Generate the T-13 and T-14 TX-skew controls from their nominal benches
- **Issue #583** (closed): Use committed PEX requests directly for batch pin legs
- **Issue #579** (closed): test_pex_benches.py's supply/driver/probe check is vacuous for the channel-eye link leg
- **Issue #573** (closed): Share the simulation record lifecycle with the local T-25 runner
- **Issue #572** (closed): Detect an open wire inside the L2 clock loopback subcircuit
- **Issue #570** (closed): sim/harness: a lost_shard corner still deletes ${WORK} and writes a partial record (reproduced on the #564 fleet run)
- **Issue #562** (closed): docs(spec,signoff): reconcile DR-0031/DR-0034 and signoff prose with landed #549 MC records
- **Issue #435** (closed): Re-run channel-eye, clock-path and Monte Carlo records on the promoted diodevdd_2kv pad netlist (DR-0030 follow-up)
- **Issue #226** (closed): T1 item 7 (analog): submit the committed 45-corner pex delta campaign and record delta[] once klt pex can simulate an sg13g2 extraction

### 2026-12-12

- **PR #565**: fix(signoff): cite landed CH and clock-path records under item 5
- **Issue #528** (closed): signoff item 5 analog: cite landed channel-eye and clock-path records and track remaining gaps
- **PR #561**: rtl: rename datapath and channel_dir l1 port to dig_loop
- **Issue #548** (closed): sim(mc): land #496's 94 append-only channel-eye, clock-path and skew MC records in a records-only PR
- **Issue #181** (closed): rtl: aib_datapath's `l1` port names the digital select, not the spec's L1 electrical path
- **PR #568**: feat(sim): record sampled-bit CH runs and cite T-01 under item 5
- **PR #556**: docs(spec): record the T-15 item 6 operator ruling (DR-0039 addendum)
- **Issue #558** (closed): T-15 item 6: decide PDK v.0.4.0 pin bump and off-typical statistics request (successor to #542)
- **Issue #542** (closed): T-15 item 6: process sigma off typical mean is unevidenceable under PDK v0.3.0 — evidence or operator ruling (split from #535)

### 2026-12-11

- **PR #560**: refactor(sim): move shared row summariser into sim/harness
- **PR #559**: fix: emit supply voltage instead of mixed in short_corner
- **Issue #280** (closed): Move the shared klt sim row summariser from sim/channel-eye to sim/harness for all seven record families
- **Issue #185** (closed): channel_eye_post's binding-corner label always reads `mixed` instead of the supply voltage

### 2026-12-10

- **PR #554**: feat(signoff): record the 45-corner pex delta campaign and grade 7.analog on it
- **PR #547**: docs(spec): state the three T-15 item 6 statistical questions and route them to the operator (DR-0039)
- **PR #555**: chore(sim): drop the scratch94 variant-a probe inputs
- **Issue #557** (closed): CI does not run sim/mc/gen_per_corner.py --check: per_corner.md freshness and the T-15 gap prefix are unguarded
- **Issue #285** (closed): Remove sim/channel-eye/scratch94: the #111 keep premise expired when the committed ESD diode was resized

- **PR #550**: feat(sim): add resistor mismatch to T-15 and T-16 campaign requests
- **PR #549**: feat(sim): add 94 channel-eye, clock-path and skew MC run records
- **PR #538**: docs(spec): state why T-15 layout-dependent column skew and off-typical process sigma are not covered (DR-0038)
- **Issue #535** (closed): T-15 item 6: layout-dependent 20-lane column skew and process sigma off typical mean are unquantified
- **PR #544**: chore(signoff): re-pin to klt 0.10.0, run item 9 DC cold start on the fleet
- **PR #545**: refactor(ci): share checker suite registrations with unittest
- **PR #543**: feat(sim): re-run T-13/T-14 TX skew on the current pad (#447)
- **Issue #525** (closed): sim: the batch fleet runner is klt 0.10.0 and the repo pins 0.9.0 -- every fleet submit is refused (batch_runner_version_mismatch)
- **Issue #511** (closed): Use one checker-suite list for evidence CI and the item 10 audit
- **Issue #447** (closed): Re-run T-13 and T-14 TX skew on the current pad cell and retire the two closure exceptions

### 2026-12-09

- **PR #168**: feat(sim): record T-13/T-14 TX skew Monte Carlo and ratify skew definition (DR-0019)
- **Issue #136** (closed): T1 item 6 (Monte Carlo): TX skew campaigns T-13/T-14 (klt yield)
- **PR #537**: feat(sim): re-run T-15/T-16 Monte Carlo at 200/1000 draws per corner with the per-corner window declared (DR-0037)
- **PR #533**: feat(rtl): decode the weak-pull selection into PUN and PD (DR-0036)
- **Issue #518** (closed): T-16 per-corner 7-sigma gate: n=40 per corner cannot resolve the margin; declare window_scope per_corner and raise n
- **Issue #487** (closed): Track RTL control of the T-28 weak pull-up, pull-down and no-pull settings

### 2026-12-08

- **PR #536**: feat(sim): record T-15 process Monte Carlo and four-lane edge coverage
- **Issue #520** (closed): T-15 item 6 coverage: process Monte Carlo and 20-lane array skew are not shown
- **PR #495**: fix(sim): seed the T-15/T-16 negative controls at the receiver pad node (DR-0035)
- **Issue #493** (closed): sim/mc: the T-15/T-16 negative controls no longer detect on the direct-drive TX bench
- **Issue #530** (closed): sim/harness: the other never-ran klt codes (lost_shard, batch_job_timeout, batch_poll_timeout, batch_job_interrupted) still write a record at exit 4
- **Issue #526** (closed): sim/harness: a batch job that fails before running is written as a result (klt exit 4, every measurement error) instead of exit 6 and no record
- **PR #529**: fix: discard a batch record whose corners carry batch_job_failed
- **Issue #522** (closed): Reconcile T-12's 0.1 pF far-end load with T-24's 100 fF target: the promoted pad's pin-plus-landing estimate is about 109 fF
- **PR #531**: sim: record T-16 at the estimated 108.9 fF pin load, state it
- **Issue #457** (closed): sim/channel-eye: pin the l1 (timeout_s, units-per-job) fleet pair in a test, as the spread pair already is
- **PR #521**: refactor: derive the channel-eye l1 timeout/units pair, pin in a test

### 2026-12-07

- **Issue #484** (closed): rtl: no per-group output-enable control for T-28 / T-29 (OE absent from rtl/)
- **PR #485**: feat(rtl): add the per-group output enable at the wire group's pins
- **Issue #176** (closed): T-29 SIM: no loopback mux exists in design/, so loopback modes L1/L2 are unverifiable
- **PR #188**: feat(spec,sim): decide T-29 loopback selection and add the L1 on-die SIM record
- **Issue #519** (closed): ci flake: the ci workflow ends in startup_failure with zero jobs and zero check-runs, so a head can never settle
- **Issue #517** (closed): signoff: item 6.analog cites T-19 with no declared gap while that record grades fail
- **Issue #516** (closed): sim/mc/gen_per_corner.py: one-sided limits raise instead of reporting, and the control refusal paths are untested
- **Issue #512** (closed): Quote 1 Gb/s per wire for T-01 and keep 2 Gb/s as stretch (market F2 on #496)
- **PR #515**: docs: quote 1 Gb/s per wire for T-01, keep 2 Gb/s as stretch
- **Issue #513** (closed): Define the 500 MHz pad capacitance sweep and conversion together
- **PR #514**: refactor(sim): share the pad-capacitance AC sweep and its conversion
- **Issue #506** (closed): Derive the T-15 and T-16 negative-control decks from their nominal benches
- **PR #507**: refactor(sim): derive T-15/T-16 control decks from nominal benches
- **Issue #508** (closed): Re-pin DR-0014 against the merged sibling
- **Issue #501** (closed): Measure the longest individual T-09 excursion in channel-eye simulations
- **Issue #486** (closed): Run seven generator freshness checks once per evidence CI job

### 2026-12-06

- **PR #510**: ci: drop seven duplicate generator freshness checks
- **PR #509**: docs(spec): re-pin DR-0014 sibling citations to the sg13g2-dll PR #8 merge
- **Issue #9** (closed): spec: T-21 placement-error target leaves zero allocation for phase-spacing error
- **PR #503**: fix(sim): grade T-09 on the longest excursion, not the sum of all of them
- **Issue #499** (closed): sim/channel-eye: CH requests still grade T-01 on DOUT edge count after DR-0033 declared it non-probative
- **PR #502**: fix(sim): grade channel-eye T-01 on sampled bits, report the DOUT edge count

### 2026-12-05

- **Issue #494** (closed): sim/channel-eye: T-01 edge count double-counts a boundary fall at the slow-fall corner (65 on the DR-0034 cell)
- **PR #498**: fix(sim): count T-01 DOUT edges in a window no output crossing can reach
- **Issue #336** (closed): sim: PDK sg13g2_io cell transient does not converge, so T-16 with the cell is unmeasured
- **Issue #196** (closed): T-25 SIM leg: the 0.5 A ESD transient is blocked on the T-24/T-25 device trade (DR-0017, DR-0018)
- **PR #492**: feat(design,sim): conducting XDp2 clamp; re-check T-25, T-24, T-16
- **Issue #490** (closed): Make sim/mc/edge_lane_deg.inc include edge_lane.inc instead of copying its lanes
- **PR #491**: refactor(sim): include edge_lane.inc from edge_lane_deg.inc
- **Issue #459** (closed): docs: sync README.md 5.analog and item-8 summary clauses after DR-0031 (PR #374)
- **PR #374**: feat(design,sim): adopt diodevdd_2kv as the primary pad diode (DR-0031) and record the failing 0.5 A T-25 transient

### 2026-12-04

- **PR #483**: test(layout): enforce exact record counts in the PEX self-test
- **Issue #482** (closed): Use one directory glob to check the PEX runner’s one-record contract
- **PR #481**: test(layout): drop the redundant sleep in the pex runner self-test
- **Issue #480** (closed): Remove the redundant timestamp wait from the PEX runner self-test

### 2026-12-03

- **PR #478**: test(layout): skip archived records in the pex self-test fixture
- **Issue #476** (closed): Skip archived PEX records when staging the runner self-test

### 2026-12-02

- **PR #473**: chore(sim): remove the closed rx-threshold-study scaffolding and its CI coupling
- **Issue #450** (closed): Remove the closed #386 rx-threshold-study scaffolding (23 files, 4779 lines)
- **Issue #454** (closed): main red: check_no_host_paths flags sim/redundancy-mux/records/20261113T174852Z/report.json.gz (not in host_path_baseline.json)
- **PR #471**: chore(sim): remove the redundancy-mux single-corner probe request_tt.json
- **Issue #470** (closed): Remove sim/redundancy-mux/request_tt.json: single-corner local probe duplicate of request.json (566 lines)

### 2026-12-01

- **PR #468**: docs: fix two stale artifact paths left by the aib_channel_dir re-synthesis
- **PR #465**: feat(design): synthesize and route aib_channel_dir with the T-05 remap in; time the tx_d0/tx_d1 input path post-route
- **Issue #466** (closed): Stale aib_datapath-era text left after the #247 re-synthesis (3 sites)
- **Issue #247** (closed): Re-synthesize and re-place-and-route with the remap in: confirm the tx_d0/tx_d1 path closes setup at 500 MHz
- **PR #462**: test(sim): assert t05_bound cites no T-20/T-13 term from T-05
- **PR #456**: feat(rtl): wrap the T-05 remap around the 22-wire datapath
- **PR #455**: docs: drop the T-20/T-13 attribution of T-05's remap delay (DR-0024)
- **Issue #461** (closed): No positive guard keeps run_redundancy_mux.sh's t05_bound consistent with DR-0024/DR-0028
- **Issue #403** (closed): T-05 attribution strings still say the remap delay reports into T-20/T-13 after DR-0024
- **Issue #246** (closed): T-05: instantiate the shift-redundancy remap ahead of the TX input register (and mirror it at the RX)

### 2026-11-30

- **PR #458**: fix: baseline the unlisted redundancy-mux host-path record so check_no_host_paths passes
- **PR #249**: evidence(sim): measure two sized remap stages and place the T-05 remap ahead of the TX input register
- **Issue #232** (closed): T-20: one shift-redundancy remap stage adds up to 0.184 UI of data-to-clock delay, exceeding the whole margin target

### 2026-11-24

- **PR #438**: feat(sim): scrub host home paths from new records and fail CI on new ones
- **Issue #427** (closed): Record decks include live design/ netlists by path, so an archived record stops replaying when its cell changes
- **Issue #437** (closed): provenance: committed sim records carry the host's home-directory path, and the new scrub covers one field in one bench

### 2026-11-23

- **PR #432**: refactor(ci): import RECORD_ROOTS directly in the format checker
- **Issue #428** (closed): Remove the AST lookup for RECORD_ROOTS in the evidence-format checker
- **PR #430**: chore: ignore .loom/account-ranking.* daemon state in .gitignore
- **Issue #429** (closed): gitignore: .loom/account-ranking.* daemon state trips check-main-clean.sh on every sweep
- **PR #424**: feat(design): adopt the supply-referenced RX data receiver, split clock legs to aib_rx_inv (T-10 fix)
- **PR #425**: docs(channel-model): state seeded-defect band exit without the unmet 10% margin claim
- **Issue #396** (closed): sim/channel-model README overstates the seeded-defect detection margin (measured: 2 %, not >=10 %)
- **PR #423**: ci: accept freshness-run membership as generator coverage in the completeness check
- **Issue #395** (closed): Use the generator freshness run to establish CI coverage and drop five manual entries
- **Issue #398** (closed): adopt the supply-referenced RX input stage for the `aib_rx_data` data lanes — receive split landed (`aib_rx_inv` carries the committed inverter for the clock legs), T-10 passes on the adopted cell (0/5400 out), layout/DRC/LVS/PEX re-attested, T-19 recorded as the adoption's failing row (#190 tracks the output-stage fix)
- **PR #391**: mc: re-run T-15/T-16 Monte Carlo on the current cells; both rows pass the 7-sigma gate
- **Issue #385** (closed): T1 item 6 (analog): re-run the T-15 / T-16 Monte Carlo campaigns on the current cells — the cited failing records predate two resizes
- **PR #421**: chore(sim): remove the closed T-16 attribution scaffolding
- **Issue #420** (closed): Hoist duplicated PWL stimulus helpers into sim/gen_common.py
- **Issue #418** (closed): Remove the closed T-16 attribution scaffolding from sim/channel-eye (record is self-contained)
- **PR #417**: fix(ci): fail CI when a record deck's .include stops resolving
- **PR #416**: fix: pin content_hash on every pinnable evidence citation in the signoff manifest
- **PR #413**: evidence: re-cite item 5 analog records re-run on the post-e47bb80 pad cell
- **PR #412**: chore(sim): remove the closed T-16 sizing-study scaffolding
- **PR #410**: feat(ci): check cited sim records' netlist closures against the tree
- **PR #399**: evidence(sim): screen and confirm a supply-referenced RX input stage for T-10
- **Issue #415** (closed): signoff/block-manifest.json: 18 of 37 evidence entries carry no content_hash pin
- **Issue #414** (closed): Record bench decks' .include paths are staging-dir-relative, so archived decks can silently stop resolving
- **Issue #411** (closed): Remove the completed #251 T-16 sizing-study scaffolding (12 files, 2576 lines)
- **Issue #408** (closed): T1 item 5 (analog): re-run the cited dc-static, channel-eye and clock-path records on the current cells — each cites aib_pad_esd at its pre-e47bb80 hash
- **Issue #405** (closed): No CI check binds a cited analog record's netlist_closure to the tree, so a design/*.spice change silently staleness-es cited evidence
- **Issue #386** (closed): T-10: receiver threshold fails Monte Carlo on systematic corner shift (8 of 45 corner means outside +-60 mV) — sizing study for the aib_rx_data input stage

### 2026-11-22

- **PR #409**: test: guard test_checkers SUITES and loading against check_local.sh
- **PR #404**: refactor: split scripts/ci/test_checkers.py into four sibling suites
- **Issue #406** (closed): Nothing asserts test_checkers.py's SUITES matches check_local.sh, and no CI job runs the aggregator
- **Issue #401** (closed): Split monolithic scripts/ci/test_checkers.py (2,635 lines) into focused sibling suites
- **PR #402**: docs: correct the Resd PolyRes coordinates in layout/README.md
- **Issue #394** (closed): Correct the Resd PolyRes coordinates recorded in layout/README.md (#387 regeneration)
- **PR #390**: fix(layout,ci): draw Resd at the netlist l=1u and check the device table in CI
- **Issue #387** (closed): layout: the committed I/O column still draws Resd 2 um x 2 um while design/aib_pad_esd.spice is l=1u — regenerate before the item 7 delta campaign

### 2026-11-21

- **PR #393**: feat(sim,signoff): add the T-12 channel-model conformance bench and cite its record
- **Issue #384** (closed): T-12: give the channel-model row a gradable SIM leg (conformance bench for spec/channel/channel_rc.cir) so item 5 / analog can reach met

### 2026-11-20

- **PR #389**: refactor: share the T-16 edge selection and drop the card re-parse in gen_t16attr
- **Issue #388** (closed): Share the T-16 edge selection and remove the SPICE card parser from gen_t16attr
- **PR #382**: docs: fix stale 8-gap count in signoff/README and date the item-5 grader probes
- **Issue #380** (closed): signoff/README.md still says "8 real gaps" for item 5 / analog after DR-0026 and DR-0028 cut the row set to 18/5
- **Issue #379** (closed): Guide docs tick still stages README.md without re-attesting item 10: #284's guard diagnoses the round trip but does not prevent it

### 2026-11-19

- **PR #365**: docs: date DR-0017/DR-0018 staleness prose and retire #140 as the live layout tracker
- **Issue #362** (closed): design/README.md and DR-0017 cite closed #140 as the live tracker for a layout regeneration that e47bb80 made stale again
- **PR #337**: evidence(sim): study the PDK sg13g2_io pad cells against T-24 and T-08
- **PR #371**: check_inventory_klt_pin: compare each ngspice pin to the newest smoke record
- **PR #370**: docs(spec): drop T-05's SIM leg and leave the analog row set (DR-0028)
- **PR #369**: signoff: enforce each inventory's klt pin against its envelope's grader version
- **Issue #368** (closed): Item 9 analog: committed smoke record 20261119T000247Z ran ngspice-47 while the inventory pins ngspice-46
- **Issue #333** (closed): Remove T-05’s standalone SIM leg from analog signoff and preserve its timing evidence
- **Issue #324** (closed): item9-digital inventory pins klt 0.8.0 while its envelope is produced by 0.9.0 (unchecked pin drift)
- **PR #364**: docs: signoff README item 5 gap paragraph counts four pending, two standing gaps
- **PR #363**: docs: restate the ruled #251 T-16 margin question in sim/README.md
- **PR #358**: docs: align signoff/README gap count and tracker list with the manifest; record the ruled #251 decision in ROADMAP
- **Issue #360** (closed): signoff/README.md:144 still says five of the six analog gaps are pending and T-05 is the only standing gap (the manifest says two are standing)
- **Issue #359** (closed): Residual pending-form #251 mentions in sim/README.md after the operator ruling
- **Issue #352** (closed): Residual post-DR-0026 gap-count and closed-tracker citations in signoff/README.md (and ROADMAP.md's #251 bullet)
- **PR #356**: docs: retire T-12's #193 tracker in the three narrative READMEs
- **PR #355**: chore: drop the drifted generated finalist sizing request (request_t16sz_fin_S07.json)
- **PR #353**: signoff: describe T-12's closed trackers (#193, #251) in past tense in both gap strings
- **PR #349**: docs: align item-5 gap prose with the manifest after DR-0026
- **Issue #354** (closed): T-12's tracker is still #193 in three narrative docs after PR #353 corrects the manifest (the #350/#352 scope seam)
- **Issue #351** (closed): Remove sim/channel-eye/request_t16sz_fin_S07.json: unguarded generated request that has drifted from its generator
- **Issue #350** (closed): T-12's declared-gap tracker in block-manifest.json is a closed issue (#193), and its named follow-up #251 is closed too
- **Issue #347** (closed): Live #216 T-05 tracker citations remain outside the signoff/ sim/ spec/ grep scope (layout/pex/README.md, ROADMAP.md)
- **PR #343**: signoff: repoint T-05 standing-gap tracker to #333
- **PR #345**: refactor(sim): read OpenVAF pins from build-osdi.sh --print-pins, drop restated copy
- **Issue #261** (closed): Stop restating the OSDI pins in sim/pdk.json: one of the two copies is wrong about who reads it

### 2026-11-18

- **PR #342**: fix(clock-path): scope clk-pair parser to top-level instances and positional model
- **PR #339**: fix(pdk): name run_smoke.sh as a consumer in the osdi_toolchain _comment
- **Issue #340** (closed): check_clk_pair.py's netlist parser reads .subckt bodies as top-level instances and mis-parses models with trailing parameters
- **PR #338**: spec: grade T-04's clk/clkb arrangement on the clock-path netlist, not RTL
- **PR #335**: docs(verification): drop unenforced pass counts from klt snippet
- **PR #332**: feat(design): shorten aib_pad_esd XResd to 1u for T-16 margin
- **PR #331**: docs: drop unenforced bench pass counts from README repro snippet
- **PR #329**: ci(rtl): assert expected test counts for positive klt benches
- **PR #328**: docs(spec): drop the SIM leg from T-02 and T-04 and leave the analog row set
- **PR #325**: refactor: run RTL benches through the pinned klt, remove local cocotb runner
- **PR #323**: fix(sim): drop runner_version_check warn override from request generators
- **PR #322**: chore: remove superseded Yosys smoke generator, re-attest item 9
- **PR #321**: docs(spec): add DR-0025 recording sibling results as T-21 SIM evidence
- **PR #320**: chore(sim): remove unrecorded channel-eye positive-control bench
- **Issue #334** (closed): Unenforced bench pass counts survive in verification/README.md after #330
- **Issue #330** (closed): README repro snippet carries a second, unenforced copy of the bench pass counts
- **Issue #327** (closed): T-04 RTL leg is not graded under item 6 digital partition
- **Issue #326** (closed): check_local.sh rtl asserts only klt's exit code, not the pass counts its own labels claim
- **Issue #251** (closed): T-16 margin falls to 1.3 ps at the declared +20 % channel C (passes, but the +-20 % spread eats 9.5 of its 10.9 ps)
- **Issue #245** (closed): Remove verification/run_tb.py: run the cocotb benches through the pinned klt functional-verification the evidence already uses
- **Issue #241** (closed): Remove the batch runner_version_check "warn" override from the five request generators
- **Issue #220** (closed): Remove the channel-eye positive-control bench: its TX copy no longer matches design/aib_tx_data.spice
- **Issue #216** (closed): Item 5 / analog can never read `met` while T-02 and T-04 are by-design standing gaps
- **Issue #213** (closed): Remove sim/rtl-synth/run_synth.sh: the Yosys smoke is superseded by klt synthesize (keep its record)

### 2026-11-17

- **PR #316**: ci: cover layout/pex records in the structural evidence check and clean up run_pex.sh aborts
- **PR #314**: fix(pex): stop run_pex.sh recording a klt usage error as a result
- **Issue #315** (closed): layout/pex records are append-only frozen but never structurally checked: a partial records/<stamp>/ with no record.json is committable

### 2026-11-15

- **PR #311**: ci: guard the inline sha256-formula duplication class under scripts/ci
- **PR #309**: ci: catch empty-directory and gitignored writes in the strict-flag refusal test
- **PR #308**: ci: fail check_attested_paths on zero checked paths and require the declared hash_algorithm
- **PR #306**: fix: verify evidence per-path pins without gating on the aggregate hash
- **PR #305**: docs: re-point closed klayout-tools#5493 citations to open gap #5494
- **PR #303**: ci: extend the manifest_pins guard to the scripts/ci generators
- **PR #300**: fix: tolerate a request with no measurements; add --allow-empty-rows
- **PR #298**: docs: state the graded T1 signoff status in the README, checked against the record
- **PR #296**: ci: derive the strict-flag and freshness test subjects from tracked gen_*.py discovery
- **PR #288**: ci: fail fast when a hash-bound attested path drifts from its envelope
- **PR #268**: docs: roadmap as of 2026-11-13
- **Issue #304** (closed): The inline-sha256-formula duplication class under scripts/ci has no guard
- **Issue #307** (closed): The strict-flag write assertion cannot see a gitignored or empty-directory write
- **Issue #301** (closed): check_evidence_pins.py: a multi-source record with no aggregate content_hash skips its per-path pins entirely
- **Issue #299** (closed): check_attested_paths.py: make its own assumptions loud (zero-paths-checked, declared hash_algorithm)
- **Issue #292** (closed): The manifest-pin consolidation guard does not cover gen_*.py: a generator can regrow a private sha()
- **Issue #287** (closed): layout/pex/README.md cites klayout-tools#5493 as an open blocker, but it closed 2026-11-13 (docs-only); the live capability gap is #5494
- **Issue #284** (closed): Guard against docs PRs that edit README.md without re-attesting T1 item 10
- **Issue #281** (closed): run_dc_static.sh esd-diode leg cannot write a record: a KeyError today, and #267's empty-rows refusal once that is fixed
- **Issue #270** (closed): README status and maturity-ladder position contradict the committed signoff record
- **Issue #266** (closed): Derive the strict-flag test's generator set in test_checkers.py: the hand-kept allowlist cannot contain a failing generator
- **PR #297**: ci: check every cited evidence record binds the shipped stream
- **Issue #273** (closed): Pin content_hash on stream-bound signoff evidence so a stale input binding fails a gate
- **PR #295**: ci: fail when a tracked record file is matched by an ignore rule
- **Issue #263** (closed): Add a CI check that no tracked evidence file is silently ignored
- **PR #293**: mc: per-corner reading of the failing T-10, T-15 and T-16 MC records
- **Issue #269** (closed): Monte Carlo: add a per-corner reading of the failing T-10, T-15 and T-16 records (klt yield pools the 45 corners)
- **PR #291**: fix: gen_specs.py parses argv strictly before touching the committed ERC specs
- **Issue #277** (closed): layout/erc/gen_specs.py reads no sys.argv: a mistyped --check silently rewrites both committed ERC specs
- **PR #290**: fix(sim): remove an aborted record dir and refuse record directories with no record.json
- **Issue #276** (closed): A batch run aborted after the record dir is created leaves a committable records/ directory with no record.json
- **PR #289**: refactor: define the manifest pin contract once in scripts/ci/manifest_pins.py
- **Issue #283** (closed): Define the manifest pin check once: two checkers hand-keep the derived_inputs contract and four define sha()
- **PR #286**: refactor: drop dead placement/router plumbing from gen_io_column
- **Issue #274** (closed): Remove the dead placement/router plumbing in layout/gen_io_column.py: the _WIDTH global carries two constants
- **PR #279**: fix(sim): parse gen_t16attr.py's OUTDIR with argparse so --check exits 2
- **Issue #271** (closed): gen_t16attr.py takes --check as an output directory instead of a flag
- **PR #272**: evidence(pex): re-bind item 7.analog extraction to the post-#248 stream
- **Issue #253** (closed): pex: re-run the item 7.analog extraction on the post-#248 stream (the record binds the pre-#248 hash)
- **PR #262**: fix(gitignore): un-ignore rtl-synth Yosys logs, drop two dead rules, re-aim stale comments
- **Issue #260** (closed): Remove four .gitignore rules for paths this repo never had, and point the Yosys-log negation at sim/rtl-synth/records

### 2026-11-14

- **PR #282**: fix(layout): parse attest_item2.py flags strictly so a typo cannot rewrite the envelope
- **Issue #265** (closed): layout/attest_item2.py: strict flag parsing -- a mistyped --check rewrites the committed signoff attestation
- **PR #275**: fix(sim): parse channel_eye_post flags strictly and refuse an ungraded summary
- **Issue #267** (closed): channel_eye_post.py: lenient flag parsing and an unguarded empty rows summary commit a record with no verdicts
- **Issue #257** (closed): Consolidate duplicated PWL stimulus helpers into sim/gen_common.py
- **PR #264**: fix(sim): parse gen_redundancy_mux flags strictly and share the PWL builders
- **Issue #256** (closed): Convert gen_redundancy_mux.py to the shared write-or-check helper: it still regenerates on a mistyped --check
- **PR #258**: fix(ci): base the append-only check on the default branch, not the pre-push head
- **Issue #255** (closed): check_sim_append_only.py: a record's README is frozen, contradicting the checker's own docstring (and the push-event BASE makes it worse)
- **PR #254**: fix(layout): order the I/O-column slots with both spares at one end (DR-0016)
- **Issue #248** (closed): I/O column: put both spares at one end (DR-0016) and check the slot order - the column already draws 22 cells per direction
- **PR #252**: feat(sim): add the T-12 ±20 % channel R/C spread run and report it per spread corner
- **Issue #193** (closed): T-12 gap: no channel record varies kr/kc, so no CH result covers the declared +/-20 % R/C spread
- **PR #250**: test(ci): list the LVS reference check and assert the check list is complete
- **Issue #236** (closed): Two more gaps in the one check list: layout/lvs/gen_reference.py --check is unlisted, and nothing asserts the list is complete

### 2026-11-13

- **Issue #54** (closed): T1 item 5 (analog) family: clock-path PVT-FULL (T-17/T-04/T-02)
- **PR #243**: refactor(pex): reduce gen_pex_benches main() to the shared write-or-check helper
- **Issue #239** (closed): Convert the seventh write-or-check copy: layout/pex/gen_pex_benches.py should use the shared helper
- **PR #237**: feat(verification): refuse a request key run_tb.py does not read
- **Issue #231** (closed): run_tb.py silently ignores request keys it does not read
- **Issue #219** (closed): Run the committed sim self-tests in CI: 18 tests and two generator --check modes are in no check list
- **PR #235**: ci: run the channel-eye and T-19 bench self-tests in the PDK-free list
- **Issue #228** (closed): Record dc-static runs through the shared batch harness: it is the one item 5 family still recorded by hand, and its four records have four shapes
- **PR #242**: feat(sim): record dc-static runs through the shared batch harness
- **Issue #227** (closed): Share one write-or---check helper across the six generators: the loop is copied six times with three behaviours
- **PR #238**: refactor: share one write-or-check helper across the six generators
- **Issue #230** (closed): Item 8 report grades from a hand-kept row map that omits 13 rows the manifest already cites, three of them recorded failures: check the map against the manifest
- **PR #240**: fix(item8): grade every row the manifest cites, flipping item 8 to fail
- **Issue #192** (closed): T-05 SIM leg: no testbench measures the redundancy mux's added load and delay
- **PR #233**: feat(sim,spec): measure the T-05 redundancy mux's added load and delay over PVT-FULL
- **Issue #217** (closed): Define each cocotb bench once: run_tb.py and the klt functional-verification requests hold two copies
- **PR #222**: refactor(verification): define each cocotb bench once, in its klt request
- **Issue #218** (closed): T-22/T-23: layout/stats/t22-t23.json says met but nothing reads it, and the item 8 report says not-yet-measured - wire it in or stop grading there
- **PR #221**: feat(measurements): grade T-22 and T-23 from the layout stats record
- **Issue #81** (closed): T1 item 7 (post-layout verification, analog): klt pex delta report for the I/O cells on the SIM rows
- **PR #225**: feat(layout): add klt pex extraction evidence and benches for T1 item 7 (analog)
- **Issue #184** (closed): Define the PVT-FULL corner bundle once: three copies disagree on the diode section
- **PR #210**: sim: define the PVT-FULL corner bundle once and check every request against it
- **Issue #223** (closed): main is red: sim harness test_clock_path fails on the committed clock-path record's report.json
- **PR #224**: test(sim): exclude a record's decompressed report.json from the bench-file set
- **Issue #189** (closed): Share one batch-run-and-record script between run_channel_eye.sh and run_clock_path.sh (the copies have drifted)
- **PR #211**: refactor(sim): share one batch run-and-record harness between the channel-eye and clock-path runners
- **Issue #42** (closed): T1 item 5 (corner verification, analog): PVT-FULL klt sim envelopes for the I/O-cell SIM rows
- **PR #199**: evidence(signoff): cite three klt sim envelopes for item 5 / analog and declare the full row set
- **Issue #212** (closed): DR-0022's correction about where a wrongly cited T-02 lands does not reproduce on the pinned grader
- **PR #215**: docs(DR-0022): amend the grader-bucket claim for a wrongly cited T-02
- **Issue #203** (closed): Generate the sim/dc-static requests from one description (request_2kv.json is a hand copy of request.json)
- **PR #214**: refactor(sim): generate the three dc-static requests from one description
- **Issue #180** (closed): Draw ESD devices and resistors from the checked device table in gen_io_column.py (drawn values are duplicated literals)
- **PR #207**: layout: draw the ESD devices and TX resistors from the checked device table
- **Issue #202** (closed): Generate the three hand-copied negative controls from their sources (LVS rewired references, T-10 control bench)
- **PR #209**: refactor: generate the three hand-copied negative controls from their sources
- **Issue #173** (closed): Run CI checks through scripts/ci/check_local.sh: the hand-kept mirror has drifted
- **PR #208**: ci: run the PDK-free checks through scripts/ci/check_local.sh
- **Issue #174** (closed): Stop committing the four generated T-16 attribution requests (regenerated by run_t16attr.sh)
- **PR #206**: chore(sim): untrack the four generated T-16 attribution requests
- **Issue #191** (closed): T-02 and T-04 SIM legs have no numeric bound, so their PVT-FULL measurements can only be reported
- **PR #204**: docs(spec): decide the T-02 and T-04 SIM legs as a pointer and a report-only leg
- **Issue #187** (closed): layout: I/O column layout and LVS references still draw the pre-#164 predriver NOR (ng=2); item 4 analog reads met against a stale reference
- **PR #200**: layout: draw the predriver pull-ups at ng = 4 and regenerate the analog evidence
- **Issue #186** (closed): dll-interface.md: move D-9 / G3 off 'pending #54' now that the clock-path record is on main
- **PR #197**: docs(spec): record D-9 / G3 as not triggered, with the T-17 record's scope
- **Issue #175** (closed): T-21 SIM: forwarded-clock alignment contract is a declared gap; compare against the SG13G2 DLL canary
- **PR #179**: docs(spec): re-compare T-21 against the DLL canary at 381d989 and record the gaps as DR-0020
- **PR #178**: feat(sim): record the 45-corner clock-path PVT-FULL run (T-17 pass, T-04/T-02 reported)
- **Issue #146** (closed): T-09: re-run the skew/timing row on the DR-0017 driver
- **Issue #165** (closed): Generate LVS negative-control netlists instead of committing 290 KB near-copies

### 2026-11-12

- **PR #169**: feat(mc): record T-19 capture-window Monte Carlo campaign (passes at 7 sigma)
- **Issue #138** (closed): T1 item 6 (Monte Carlo): capture-window campaign T-19 (klt yield)
- **PR #166**: Bump Repo Skills 0.25.10 -> 0.26.1
- **PR #164**: design: widen TX predriver NOR pull-up to balance rise/fall delay (T-16)
- **Issue #142** (closed): channel-eye: T-16 data-clock skew fails at 29/45 CH corners (binding mos_ss 1.08 V 125 C)
- **Issue #44** (closed): T1 item 6 (Monte Carlo): klt yield campaigns for the STAT rows; not-applicable statement for the digital partition

### 2026-11-11

- **PR #162**: sim: attribute T-16 offset to cell asymmetry and TX loading
- **Issue #161** (closed): Attribute the T-16 systematic offset (65 ps at mos_ss / 1.08 V / 125 C): cell path imbalance, channel, or measurement
- **PR #158**: ci: hash-pin routed SPEF and DEF and fail on drift
- **Issue #126** (closed): Stop committing unreferenced routed SPEF and DEF (~47k lines)

### 2026-11-10

- **PR #155**: docs(sim): align T-16 required N in MC README with recorded 1318
- **Issue #154** (closed): sim/mc: T-16 required N in README (1436) disagrees with record (1318)
- **PR #153**: feat(sim): record T-15/T-16 RX skew Monte Carlo over the channel
- **Issue #137** (closed): T1 item 6 (Monte Carlo): RX skew campaigns T-15/T-16 over the channel (klt yield)
- **PR #150**: feat(sim): channel-eye CH/TC records on the DR-0017 driver, T-09 evidence
- **PR #149**: sim: dedicated ESD diode fails T-24 by 8.9 fF; record DR-0018
- **PR #148**: feat: regenerate I/O column layout for DR-0017 driver and ESD sizing
- **PR #132**: design: size I/O driver and ESD diode jointly to close T-06/T-08/T-24
- **Issue #147** (closed): T-25 ESD: decide the dedicated PDK ESD diode against T-24 pin-capacitance margin
- **Issue #140** (closed): layout: regenerate I/O-cell layout, LVS references and analog DRC/LVS evidence for DR-0017 driver and diode
- **Issue #130** (closed): I/O cell fails DC static rows T-06 (loaded), T-08 and T-24 at PVT-FULL

### 2026-11-08

- **PR #141**: sim: add 45-corner CH and TC channel-eye records
- **PR #139**: sim: T-10 Monte Carlo campaign and item 6 digital not_applicable
- **PR #131**: sim: record 45-corner dc-static PVT-FULL run
- **Issue #53** (closed): T1 item 5 (analog) family: channel eye, overshoot and energy PVT-FULL (T-01/T-09/T-18/T-26)
- **Issue #52** (closed): T1 item 5 (analog) family: DC static characteristics PVT-FULL (T-06/T-07/T-08/T-11/T-24/T-28)

### 2026-11-07

- **PR #128**: Bump Repo Skills 0.25.1 -> 0.25.10

### 2026-11-06

- **PR #124**: refactor(lvs): remove superseded --diagnostic generator path
- **PR #123**: chore(sim): remove four regenerable single-corner request copies
- **Issue #117** (closed): Remove sim/channel-eye/req_commit_*.json: single-corner copies of request_*_1g.json (~1758 lines)
- **Issue #103** (closed): Remove superseded LVS diagnostic set and --diagnostic generator path

### 2026-11-05

- **PR #121**: refactor(signoff): build item 2 envelopes with klt signoff --attest 2
- **PR #119**: feat(signoff): pin klt 0.9.0 and grade item 11 digital met
- **Issue #120** (closed): Replace hand-built item 2 attest scripts with klt signoff --attest 2 (available in pinned 0.9.0)
- **Issue #83** (closed): T1 item 11 (power delivery, digital): re-grade 11.digital under the klt release carrying klayout-tools#4199 (tapless PDN)

### 2026-11-03

- **PR #114**: chore(sim): drop variant-b scratch94 probe inputs, keep variant a
- **Issue #111** (closed): Remove sim/channel-eye/scratch94: superseded #94 probe inputs (~2960 lines)

### 2026-11-02

- **PR #113**: fix(sim): run channel-eye grid as one-unit batch jobs and keep resume dir
- **PR #110**: fix(design): replace pad-ESD Dn1 dantenna with grounded-gate NMOS Mn1 so the channel-eye transient completes
- **Issue #94** (closed): channel-eye: four-lane 1 Gb/s transient aborts (timestep too small) at mos_tt 1.20 V 27 C, CH and TC

### 2026-11-01

- **PR #108**: feat(rtl): rewrite T-05 shift remap to DR-0016 layout, state 22-cell span
- **Issue #105** (closed): T-05 after DR-0016: rewrite the RTL to the two-signal shift with both spares at one end, and state the 22-cell span in the clock-tree record
- **PR #32**: spec: propose two-signal shift with both spares at one end (T-05, DR-0016)
- **PR #101**: Bump Repo Skills 0.24.7 -> 0.25.1

