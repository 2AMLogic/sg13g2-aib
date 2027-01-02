# signoff

`block-manifest.json` declares the block (`sg13g2-aib`, `mixed-signal`) and the
evidence it cites. `block-manifest.signoff.json` is the committed verdict of
record for the pre-resize TX (stream `f9d84ab6…`). The pinned grader credited
16 of 22 T1 rows. Both partitions meet items
1–4 and 9–11. Digital meets items 5 and 7, and digital item 6 is inapplicable.
Analog item 5 has partial coverage and item 6 fails its statistical checks; analog
item 7 fails on extracted T-24 (`layout/pex/records/20261228T045443Z/`).
Both item 8
aggregates fail on T-09 in L2 and on T-13, T-14 and T-16. Grade from
the repository root so evidence paths resolve.

The resized TX has verified physical records, six passing schematic DC screens
and new T-13/T-14 yield grades. Its three clock-path sweeps, the nominal,
spread and L2 wire-bond channel-eye runs and the extracted pin campaign are recorded
and cited, and the characterization report is regenerated from them (21 pass, 1 fail,
8 not yet measured). The channel-eye L1 sweep and the extracted link and
column campaigns still require batch execution before refreshing the
attestations and final verdict. [MC](../sim/mc/README.md) · [PEX](../layout/pex/README.md)

The grader version is pinned in one place, `signoff/KLT_VERSION`; the CI
workflow reads it too. Do not use a dev-build `klt` to generate the record.

### Data RX redesign under DR-0043

T-24 remains open. The electrical numbers here are supplementary local runs that await a fleet replay. With all nearby VDDIO metal in the landing model the versioned candidate reaches
**109.092 fF** at FF, 1.08 V, 125 °C and PAD at VDDIO (derived from the local pin report
and probed at two corners). It exceeds the 100 fF limit in 61 of 135 readings.
[Pin record](../layout/pex/records/20261230T122800Z/README.md)

The remaining results used the earlier TopMetal1-only field model. All 16 local T-25 bounds pass. Through the drawn rail faces
the negative PAD crest reaches 3.020 V with both bank ends fed and 3.359 V with
one end fed, against a 3 V limit. Three corrected channel cases passed all graded limits. Eight
of the 11 selected cases timed out. [Measurement record](../layout/pex/records/20261230T075017Z/README.md) · [DR-0043 disposition](../spec/decisions/0043-data-rx-pin-load.md)

## Regenerate

From the repo root (`klt signoff` exits 3 while rows are unmet; that is expected):

```bash
uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" klt signoff \
  --manifest signoff/block-manifest.json --format json > signoff/block-manifest.signoff.json
```

Run it from the repo root, as CI does: the grader opens each `file` in the
manifest relative to the working directory, not the manifest's directory, so
the manifest's `file` paths are repo-root-relative. Run from anywhere else,
item 1 grades `unmet` / `unreadable_evidence`. Commit the result. Never
hand-edit the record.

## Item 6 (Monte Carlo)

`6.digital` is a `not_applicable` outcome: `scripts/ci/gen_item6_digital.py --regenerate`
derives `item6/digital-spec.json` (a ratified JSON row list for the five deterministic
digital rows) from `spec/target-spec.md` and writes `item6/digital-statement.json`; the
manifest binds both by hash. `spec_rows."6.analog"` declares all six STAT rows.
The manifest cites `klt yield` for T-10 (passes) and T-19 (passes on the DR-0042
cell, `sim/mc/records/20261228T041846Z-t19/`; it failed on the cell before the pair). In the
December 5 09:26Z and 10:16Z runs from #549, all four T-15 and T-16 yield reports on the DR-0031
and DR-0034 pads returned `not_detected` for the 500 fF control at `rxi` behind
`XResd`. Each passed its pooled nominal gate. The [DR-0031 evidence review](../spec/decisions/0031-adopt-diodevdd-2kv-and-t25-transient.md#evidence-review-2026-12-12--promoted-pad-channel-clock-and-skew)
links the reports and the subsequent per-corner runs.

The pre-resize TX passed the T-15 MOS-only pair gate. Typical-mean process and four-lane
mismatch runs add partial coverage (DR-0038). The T-15 campaign with
poly-resistor mismatch beside the MOS passes at all 45 corners and does not
resolve a resistor term (`sim/mc/records/20261224T014451Z-t15-rmm/`, #524).
The T-16 campaign with the same sections misses at the same two corners as its
MOS-only one (`sim/mc/records/20261224T060329Z-t16-rmm/`).
Diode mismatch (#524: the pinned PDK has no per-instance model), the rail feed and lateral
coupling of the extracted column (#541; its 45-corner campaign passes on the pre-resize stream,
`layout/pex/records/20261228T134223Z/`) and process sigma off typical mean (#558) remain open. The three statistical questions behind the last gap,
off-typical sigma, the |`_norm`|·`a` MOS sampling scale and the frozen pmos `muew`, are
stated in [DR-0039](../spec/decisions/0039-t15-item6-statistical-questions-routed-to-operator.md)
and accepted as declared signoff gaps under PDK v0.3.0 by the December 10 ruling
on #542 (option `a`). #558 tracks the PDK follow-up. So the row cites nothing here (a row cannot
both cite and declare a gap); its record stays cited from `measurements/row-evidence.json`.
The December 5 10:32Z controls on DR-0034 detected the 1.5 pF load at the timed
pad `rxp` in both rows, as did the December 8 runs. All 45,000 nominal T-16
draws (1,000 per corner) fell within ±30 ps. Using the binding one-sided 95%
upper bound on σ, the per-corner 7σ window exceeds ±30 ps at two of 45 corners.
Both are at SS/1.08 V, where the window misses by 2.22 ps at 125 °C and
1.67 ps at 27 °C.
The diagnostic point estimates miss by 1.18 ps and 0.68 ps, respectively. The
T-16 campaign with poly-resistor mismatch beside the MOS
(`sim/mc/records/20261224T060329Z-t16-rmm/`, #524) also keeps all 45,000 draws
within ±30 ps and misses at the same two corners, by 2.61 ps and 1.54 ps on
the bound (1.55 ps and 0.55 ps on the point estimates): the resistor term is
below the resolution of 1,000 draws per corner and does not change the grade. See
[the per-corner results](../sim/mc/per_corner.md), DR-0035 and DR-0037. T-13 and T-14 cite the December 31 resize records.
On unloaded schematic pads the pooled 95 % lower bounds are 8.48σ and 7.96σ.
Each 2 pF control detects all 900 degraded draws. T-13 rejects pooled normality.
T-14 misses two point-estimate corner windows and ten bounded corner windows.
The item 6 pins are the SHA-256 digests of the `samples.json` files supplied to
`klt yield`. T-15 and T-16 still have declared gaps. The 1.08 V T-16 screen on
the adopted geometry has a worst bounded margin of −2.48 ps (previously −1.80 ps).
Graded T-16 disposition stays with #609. T-19 passes on the DR-0042 cell (`sim/mc/records/20261228T041846Z-t19/`,
#591: sigma-to-spec 10.63 against 7, 0 of 900 draws over 150 ps, control detected); the
adopted receiver's slow asymmetric output edge had widened its capture aperture past 150 ps
at low-supply ss/sf corners (`sim/mc/records/20261123T094302Z-t19/`, issue #190), and the
balanced PMOS pair DR-0042 added for T-01 removed that edge.

## Item 1 / digital attestation

Item 1 is graded from an artifact-anchored `generic` envelope written by
`scripts/ci/check_design_sources.py`. `attest/item1-digital.inventory.json`
lists the RTL sources and the `klt synthesize` request, report, script and
netlist (`design/synth/`) with sha256 each. `attest/item1-digital.attest.json`
declares `t1_item: 1` and pins the inventory's hash; the manifest key
`1.digital` cites it with the same hash. `scripts/ci/check_design_sources.py
--regenerate` rewrites all three; then regenerate the record (above).

## Attest item 1 (analog)

`attest/item1-analog.inventory.json` lists the design sources and derived
netlists; `attest/item1-analog.json` is the envelope `klt signoff --attest 1`
produced from it (needs klt >= 0.8.0, so the pin). The freshness commands are
`local_only` because CI has no xschem or PDK. Regenerate after any `design/`
edit, then re-cite the new `content_hash` in the manifest and regenerate the record:

```bash
uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" klt signoff --attest 1 \
  --inventory signoff/attest/item1-analog.inventory.json -o signoff/attest/item1-analog.json
```

The manifest cites the envelope under `1.analog` with the inventory file's sha256.

## Item 2 (layout, analog)

`layout/attest_item2.py analog` writes `attest/item2-analog.json` through
`klt signoff --attest 2`: it first regenerates `layout/aib_io_column.gds` into a scratch
directory, requires the same geometry digest as the committed stream and a passing
`layout/check_io_column.py`, and only then passes klt that digest (`--hash-kind geometry`);
klt builds the envelope. The manifest cites it under `2.analog` with the
stream's sha256 (`provenance.input.content_hash`). The envelope is not DRC, LVS or
extraction evidence; see `layout/README.md`. Regenerate after any `layout/` change, then
re-cite the hash and regenerate the record:

```bash
uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" python -I layout/attest_item2.py analog [--check]
```

That sha256 binding is checked, not just declared: the manifest pins a record's
*declared* input hash, so a stream that moves underneath a cited record re-grades
byte-identically — the #248 regeneration left four cited pex reports declaring the
pre-regeneration hash and nothing failed (#273). `scripts/ci/check_evidence_pins.py`
requires every record cited under `evidence` that declares a
`provenance.input.content_hash` to name the shipped stream and to declare its sha256.
The stream is found by a fixed key order (`provenance.input.path`, `file`, `layout`,
`netlist`, `verilog_path` — the first repo-scoped `{path, scope}` object wins, never
`provenance.input.role`, which is not reliable), the item 1 analog envelope per
`paths[]` entry with its aggregate left unrecomputed, and records with no
`provenance.input` block skipped. The population is citation-driven: uncited records
under a `records/` directory may declare stale hashes by design.

## Item 2 (layout, digital)

`layout/attest_item2.py digital` writes `attest/item2-digital.json` through
`klt signoff --attest 2`, anchored on the routed GDS `layout/pnr/.klt/place-and-route/aib_channel_dir.gds` (the P&R report
itself is item 11 evidence, so item 2 cannot cite it). It refuses to write unless
`layout/pnr/request.report.json` is `ok`, `stage_reached: route`, `power.pdn: true`. The manifest
cites it under `2.digital` with the stream's sha256. Regenerate after re-running P&R
(`layout/pnr/README.md`), then re-cite the hash and regenerate the record:

```bash
uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" python -I layout/attest_item2.py digital [--check]
```

## Item 3 (DRC)

`layout/records/<stamp>/drc_{analog,digital}.json` are verbatim `klt drc --deck sg13g2 --format json`
reports, one per partition, from the pinned grader and cited under `3.analog` / `3.digital` with
the input stream's sha256. `claims."3"` in the manifest quotes `coverage.layers_in_stream_without_rules`,
`coverage.rules_skipped` and `coverage.deck_scope` per partition and discloses the unmodeled pad,
latch-up and ESD rules. A re-run adds a new stamped directory and a re-cited manifest; old
records stay. Re-check with `klt drc --check <report>`.

## Item 4 (LVS)

`4.digital` cites the `klt lvs` report `layout/lvs/digital.report.json` directly (an `lvs`-kind
check: `status: match` and `power_connectivity.status` not `mismatch`; here both are `match`).
The analog citation covers the redrawn 48-unit column. The strict PDK runset pairs
all 879 devices, including 96 `diodevdd_2kv`, and all 101 external pins by name.
Rewiring a clamp finger gives a mismatch. The LVS producer, klt 0.10.9,
counts all 96 native three-terminal D cards in its independent source census.
The pinned 0.10.0 grader credits `4.analog`. The four per-cell
reports, the isolated PDK control and their checks are in the LVS directory.
[Column report](../layout/lvs/aib_io_column.runset.report.json) ·
[LVS reproduction](../layout/lvs/README.md) ·
[Source-census issue](https://github.com/2AMLogic/klayout-tools/issues/9814)

## Item 5 / analog evidence

`5.analog` lists ten `klt sim` reports, and
`spec_rows."5.analog"` declares the **full** analog `SIM` row set — 18 rows, twelve covered and
six declared gaps. The item reads **`unmet` / `partial_coverage`** with
`failed_rows: []` and `uncovered_rows: []`: every cited row passes and the gaps keep it
unmet. The simulated data RX pad passes the 100 fF screen at all 45 corners (87.54 fF worst
case on the DR-0042 receiver with the DR-0034 secondary clamp; 86.57 fF before the pair). T-24 awaits clock-pin sweeps
and extraction of the landing and routing. T-25's 0.5 A pulse now passes the 3.5 V PADI screen
in both supply states with the conducting secondary clamp ([DR-0034](../spec/decisions/0034-secondary-diode-xdp2.md),
proposed; the q314 ruling): peak PADI is 2.338 V powered and 1.138 V unpowered, against
6.346 V and 5.146 V on the antenna diode (`sim/esd-transient/records/20261203T175539Z/`).

The pre-resize CH records passed T-09 and T-17 on the DR-0034 pad, re-run on the DR-0042 receiver for the
nominal channel (#591: `20261228T022948Z-ch`, `20261228T023238Z`) with T-09 and T-17 unchanged
to the digit. T-09
retains TC gaps (#446, #182). T-17 also passes the modeled L1 and L2 sweeps.
Its gap covers L1 route extraction (#182), indirect observation in silicon
and the use of assumed L2 package parasitics. For T-16 SIM, the manifest
cites the [declared 100 fF spread](../sim/channel-eye/records/20261205T111232Z-ch-spread/rows.json)
(`ch_device_load=0`, binding edge 493.000 ps). The physical receiver grid
also passes at 493.422 ps (`ch_device_load=1`).
T-20, T-21 and T-29 remain open in #194, #195 and #446.
**T-12 is covered, not a gap** ([DR-0029](../spec/decisions/0029-t12-conformance-leg.md),
proposed; #384): the channel model is a declared input (DR-0005), so the row is cited from
the conformance record `sim/channel-model/records/20261121T000100Z/report.json`, which grades
that the committed netlist implements the declared table (675/675 corners; the R, C and L ratios, each graded on the swept instances and on the subcircuit-default instances).
It does not validate the table against silicon (T-12 is CH only). The ±20 % spread campaign
(`sim/channel-eye/records/20261113T223804Z-ch-spread/`) stays supporting evidence for the six
dependent rows; coverage is derived from `spec_row` tags and it carries no T-12 tag. T-02, T-04 and T-05 are **not** in the declared set: DR-0026 removes the
T-02/T-04 `SIM` legs and DR-0028 removes T-05's (the specification states no bound for any
of the three), so the "plain `SIM` leg" derivation no longer produces them. That removal is
authorised by the records, not a silent deletion of a row; the rows are verified
(T-02 by `RTL`; T-04's clk/clkb arrangement by the clock-path netlist structure check, DR-0027;
T-05's mux function by `RTL`, all 40 single-fault positions) and their consequences are graded
where the numbers live (T-16, T-19, T-20; T-17, T-16, T-06, T-09, T-18; T-05's measured load
and delay are reported inputs to T-20 and T-13, DR-0023).

| envelope | rows | result |
|---|---|---|
| `sim/dc-static/records/20261231T193431Z/report.json.gz` | T-06, T-07, T-08, T-11, T-28 | All five cited rows pass at 45/45 corners on the resized TX and DR-0042 receiver. The record also supplies partial T-24 evidence. Data RX schematic maxima are 64.57 / 72.60 / 87.54 fF at 0 / half / full VDDIO with the DR-0034 secondary clamp and the pair (62.23 / 69.95 / 86.57 fF before the pair; 41.91 / 46.43 / 55.80 fF before the clamp). Full bias at FF, 1.08 V, 125 °C binds. |
| `sim/channel-model/records/20261121T000100Z/report.json` | T-12 | 675/675 corners pass (CH, simulated; netlist vs declared table) |
| `sim/esd-transient/records/20261224T114521Z/report.json` | T-25 | Passes the 3.5 V isolation bound on the DR-0042 cell. On the positive pulse, data RX peak PADI is 2.338 V powered and 1.138 V unpowered; the secondary clamp carries 23.40 mA. All 16 graded measurements pass. |
| `sim/channel-eye/records/20270101T193746Z-ch/report.json.gz` | T-15, T-18, T-26 | All three pass at 45 nominal CH corners on the adopted TX predriver sizing (#713). T-15 binds at -11.83 ps against ±60 ps (-9.70 ps on the previous sizing, `20261228T022948Z-ch`); the T-18 eye is 0.539 V at its binding corner, as before; T-26 reads 0.797 pJ/bit simulated at its binding corner (0.699 before) and 0.576 pJ/bit at TT, 1.20 V, 27 °C (0.523 before). |
| `sim/channel-eye/records/20270102T125505Z-ch-spread/report.json.gz` | T-16 | All 1,440 single-instance timing measurements pass on the declared 100 fF spread with the adopted TX predriver sizing (#713): 23.08 ps worst margin (23.00 ps on the previous sizing, `20261228T043326Z-ch-spread`). |
| `sim/clock-path/records/20270102T001738Z/report.json.gz` | No assigned row | T-17 passes at all 45 CH corners on the adopted TX predriver sizing (#713) and retains its TC gap: signed DCD -0.622 % to +0.165 %, 2.378 pp inside ±3 % at FF, 1.08 V, -40 °C (-0.414 % at SF, 1.08 V, -40 °C on the previous sizing, `20261228T023238Z`). |
| `sim/clock-path/records/20270102T035442Z-l1/report.json.gz`, `sim/clock-path/records/20270101T195523Z-l2/report.json.gz` | No assigned row | Both modeled TC sweeps are on the adopted TX predriver sizing (#713). T-17 passes at all 225 modeled L1 corners: signed DCD -0.671 % to +0.433 %, 2.329 pp inside ±3 % at SF, 1.08 V, -40 °C with kc_l1 = kr_l1 = 0.8 (-0.526 % on the previous sizing, `20261228T031448Z-l1`). It passes at all 45 modeled L2 corners: signed DCD -0.747 % to +1.978 %, 1.022 pp inside ±3 % at SF, 1.32 V, 125 °C (+2.157 % on the previous sizing, `20261228T015247Z-l2`). |
| `sim/channel-eye/records/20270101T193746Z-ch/report.json.gz`, `sim/channel-eye/records/20270102T125505Z-ch-spread/report.json.gz` | T-01 | Both records are on the adopted TX predriver sizing (#713). Nominal: 0 bit errors over 2540 samples at all 45 corners, 5 to 11 open sampling phases, as on the previous sizing. Spread: 0 bit errors at all 180 corners, 5 to 11 open phases. |

The declared row set is every row in `spec/target-spec.md` whose verification column has a
plain `SIM` leg and that is not owned by item 5 / digital or item 6 (`SIM-MC`: T-10, T-13,
T-14, T-19). **Re-derive it from the spec table** when a row changes — see `sim/README.md`
("Item 5 / analog: the declared row set") for the six gaps and their issues.

### Two citation rules this item depends on

Both were verified on 2026-11-13 against the pinned grader (0.9.0) with scratch copies of the
manifest; nothing in the checkout was written.

- **Future channel-eye coverage uses the CH configuration.** The TC record
  (`sim/channel-eye/records/20261110T083756Z-tc/`) uses the bond-pad loaded
  loopback described in `spec/test-configuration.md`. Its results are historical.
- **Grader 0.9.0 rejected `.json.gz` citations as `unreadable_evidence`.** The channel-eye and
  clock-path records hold `report.json.gz`; a decompressed `report.json` was added beside each
  (byte-identical content, no re-run — the `.gz` is untouched, so the `sim/` append-only check
  passes). The earlier manifest cited those decompressed reports. Filed upstream as `2AMLogic/klayout-tools#5452`. The current 0.10.0 pin grades the compressed T-01 and T-16 reports listed above.

### The declared row set is load-bearing, not decorative

The grader does **not** infer the row set. Verified against 0.9.0 on 2026-11-13:

- Omitting a gap entry — or omitting `spec_rows."5.analog"` entirely — makes item 5 / analog
  read **`met`** on the 14 covered rows, with the 4 real gaps silently absent and
  `uncovered_rows` empty. Nothing flags the omission. This is why the full set is committed
  and must be re-derived from the spec table rather than edited by hand.
- The `rows` list on a citation is checked **only where the envelope's measurements carry
  `spec_row` tags** — not on every envelope. The channel-eye and clock-path reports are tagged
  (`T-01, T-09, T-15, T-16, T-18, T-26` and `T-02, T-04, T-17`), and under them a wrong `rows`
  entry is caught: listing a report-only row (T-02, whose measurements carry `limits: null`)
  under the passing clock-path envelope returns `uncovered_rows: ["T-02"]`, not coverage, and
  so does claiming a row that envelope has no measurements for (probed with T-05). **The
  dc-static report's measurements carry no `spec_row` field, and under it the grader accepts
  whatever `rows` says**: the same two probes moved to the dc-static citation both return
  `uncovered_rows: []` with `row_sources` `asserted`. So a row can be listed under an untagged
  envelope that does not measure it and nothing fails. These probes ran against that day's
  manifest, before DR-0026 and DR-0028 removed T-02, T-04 and T-05 from the declared set;
  the reports' `spec_row` tags, including the clock-path's `T-02, T-04, T-17`, predate the
  removals and are unchanged, so the demonstrated checks still apply.
- `detail.row_sources` is what tells the two apart: `derived` where the grader matched the row
  against the envelope's own measurement names, `asserted` where it did not. **An `asserted`
  entry means "the grader did not check this row — verify it by hand", not "checked and
  covered".** Under `5.analog` the five `asserted` rows are exactly the dc-static ones, and they
  are covered on this manifest's word rather than the grader's check. Each was read against
  `sim/dc-static/records/20261123T091724Z/report.json` by hand (repeated on the #408 re-run, the #398 re-run, the DR-0034 re-run
  `20261205T073331Z` and the DR-0042 re-run `20261228T013832Z`: worst 0.0751 V, 0.842 µA, 42.86-75.10 ohm,
  0.0033 mV and 11.57-15.30 kohm; the
  first read was against `20261112T001207Z`); all have bounded, passing
  measurements over the envelope's 45/45 corners:

  | row | measurements | bound |
  | --- | --- | --- |
  | T-06 | `drv_{nl,ld}.t06_vol_v`, `drv_{nl,ld}.t06_voh_droop_v` | `max` 0.1 V |
  | T-07 | `lk_{0,5,10}.t07_t28_ipin_a` | `max` 1 uA |
  | T-08 | `drv_ld.t08_rout_{up,dn}_ohm` | 40-80 ohm |
  | T-11 | `t11_hyst_mv` | `max` 60 mV |
  | T-28 | `pu_on.t28_rpu_ohm`, `pd_on.t28_rpd_ohm`, `lk_*.t07_t28_ipin_a` | 10-20 kohm |

  Re-check this table by hand whenever a dc-static row's `rows` entry changes: the grader will
  not do it. The gap is filed upstream as `2AMLogic/klayout-tools#5462`.

## Item 5 / digital evidence

`attest/item5-digital/` holds the verbatim `klt` envelopes, cited as a list under
`5.digital` (the grader requires both kinds): three `klt functional-verification` runs
(`fv_shift_redundancy` 41/41, `fv_datapath_n20` and `fv_datapath_n8` 8/8) and three
`klt sta` runs (`sta_clk`, `sta_rx_clk`, `sta_clk_input`), each over
`slow_1p08V_125C` and `fast_1p32V_m40C` at a 2.0 ns period (T-01, 500 MHz). Requests live in
`verification/klt/` and `design/synth/aib_channel_dir.sta_*.json`.

- The two negative controls (`fv_neg_shift_edge`, `fv_neg_extra_stage`) are committed
  but **not cited**: they must fail (klt exit 3), and do (39/41, 6/8). The STA negative
  control `sta_clk_input_neg.json` is likewise committed and not cited (below).
- `sta_clk` and `sta_rx_clk` are `geometry_source: netlist_estimate` (the `klt synthesize`
  netlist of `aib_channel_dir`, ideal wires, no SPEF). They time the register-to-register
  paths of each clock domain; they contain the T-05 remap (since #247; the netlist is the
  wrapper `aib_channel_dir`, two `tx_remap` ahead of `aib_datapath #(.N(22))`).
- `klt sta` takes one `clock_port`, and the datapath has two clocks, so there is one
  request per clock. In each, the registers on the other clock are `unclocked` and
  the outputs have no output delay, so every envelope reports
  `constraint_completeness: incomplete` (194 unconstrained endpoints, 88 unclocked
  registers) while `timing_status` is `constrained`. The grader reads the latter.
  The completeness gap is a real limit of this evidence: no I/O budget is
  invented here, and the TX-to-RX path across the two clocks is not timed.
- The klt 0.10.0 functional-verification envelopes declare an aggregate source hash
  in `provenance.input.content_hash` and list the source paths and hashes in
  `environment.sources[]`. Each of the three functional-verification citations
  under `5.digital` pins its envelope’s aggregate in `content_hash`.
  `scripts/ci/check_evidence_pins.py` checks each source against the shipped bytes
  and recomputes the aggregate.

### The `tx_d0`/`tx_d1` input path (DR-0024 point 3, #247)

DR-0024 moved the T-05 remap ahead of the TX input register and said in as many words that
it **does not claim the new path closes**: the remap's delay becomes setup and hold time on
`tx_d0`/`tx_d1` -> `tx_remap` -> the slice input register `a0`/`a1`, inside a 2 ns period.
`sta_clk_input.json` is that path's answer. It is a **post-route** `klt sta` run
(`geometry_source: routed`) on `layout/pnr/.klt/place-and-route/aib_channel_dir.def` with
`aib_channel_dir_route.spef` annotated (868 / 868 design nets, `annotation_complete: true`),
over the two item 5 corners, with **`constraints.input_delay_ns: 0`** and every
`tx_d0`/`tx_d1` bit listed under `constraints.report_ports`, so the envelope carries each
bit's own worst setup and hold path (`port_paths`, 40 per corner).

At zero input delay the reported slack is exactly **the budget left to whatever drives
`tx_d0`/`tx_d1`**. This invents no I/O budget and changes no spec row: the upstream launch
delay is **not modelled**, and "closes" means "positive, and by this much".

| corner | input-path worst setup (of 40) | budget left to the upstream driver | input-path worst hold (of 40) |
|---|---|---|---|
| `slow_1p08V_125C` | `tx_d1[16]` -> `u_datapath/g_wire[18].u_tx/_8_/D` **+1.420 ns** | 1.42 ns of the 2.0 ns period | `tx_d1[0]` -> `u_datapath/g_wire[0].u_tx/_8_/D` **+0.138 ns** |
| `fast_1p32V_m40C` | `tx_d1[16]` -> `u_datapath/g_wire[18].u_tx/_8_/D` **+1.769 ns** | 1.77 ns of the 2.0 ns period | `tx_d1[0]` -> `u_datapath/g_wire[0].u_tx/_8_/D` **+0.061 ns** |

Readings:

- **Setup closes at both corners.** The remap, its route and the flop's setup time take
  0.58 ns of the period at the slow corner and 0.23 ns at the fast one. The worst bit is the
  remap's k + 2 shift path (`tx_d1[16]` to wire 18), as the mux's `k >= pos` compare
  predicts; the no-shift bits sit at 1.61 / 1.85 ns.
- **Hold is the check that moved, and the fast corner binds it** (0.061 ns). The input
  path is now the design's worst hold path, where before the remap the worst was
  register-to-register. That is a real consequence of putting combinational logic in front
  of a flop at zero input delay, and it is positive: an upstream driver that launches
  `tx_d0`/`tx_d1` at the clock edge keeps 61 ps of hold margin at the fast corner. Any
  upstream driver slower than zero-delay only adds to it.
- **The path is constrained, not blank**: `constraint_completeness.unconstrained_endpoints`
  falls from 194 (`sta_clk`, and the negative control) to **150**, the 44 `clk`-domain input
  registers (22 wires x `a0`/`a1`); the remaining 150 are the 62 output ports and the 88
  `rx_clk` registers, the declared limits above.
- **Negative control** (`sta_clk_input_neg.json`, the same request without
  `input_delay_ns`, committed, **not cited**): 194 unconstrained endpoints, every one of the
  40 `port_paths` reads `no_paths` for setup and hold, and the reported worst hold is the
  register-to-register **0.463 / 0.193 ns**, three times the input path's true value. The
  flow as it stood would have under-reported hold by 3x; this is what proves the recorded
  slack is this path's and not a register-to-register number.
- Not shown: the upstream driver's launch delay and wire (zero here, by construction), the
  `rx_en`/`rx_pos` selects' own paths (they are the RX remap's inputs and sit behind the RX
  output register, DR-0024 point 4; not timed), any corner beyond the two, and the SDF
  TIMINGCHECK limits (item 7).

This envelope is cited under `5.digital`, not `7.digital` as #247 words it: the pinned
grader's item 7 / digital accepts only `pex` or `functional-verification` kinds
(`signoff.py` `_ITEM_ALLOWED_KINDS`), so an `sta` envelope there grades `wrong_kind` and
would turn `7.digital` from `met` to `unmet`. Item 5 is where `sta` is an allowed kind, and
the envelope's `geometry_source: routed` is what says it is post-route.

Regenerate (needs `uv`, `iverilog`, `openroad`, and `PDK_ROOT`), then regenerate the record:

```bash
PDK_ROOT=<path containing ihp-sg13g2> python3 verification/klt/run_evidence.py
```

## Item 7 / analog evidence

The pre-resize record grades the item `unmet` / `check_failed` because T-24 fails
in the extracted pin campaign. Its link campaign passes, `layout/pex/records/20261227T232055Z/`
(stream `f9d84ab6…`, #591): `channel_eye.pex.report.json` is cited for T-01, T-09, T-15, T-16,
T-18 and T-26, and `clock_path.pex.report.json` for T-17. Both ends of each link are extracted in
one multi-top run, both citations grade `pass` with `input_verified: true` and
`body_bias: biased`, and `unfinished: []` on both: every one of the 60 shards ran. **The extracted T-01
bit-error test passes at all 45 corners, `t01_bit_errors` = 0 at every one**, `mos_ss/1.080V/-40C`
included, where the preceding streams read 32. T-17 reads -0.229 % to +0.750 % against +/-3 %.
5085 `delta[]` rows, 0 fail, 0 error. The numbers and their three qualifications are in
[`../layout/pex/README.md`](../layout/pex/README.md), "The link campaign on the pre-resize stream";
the first is that the curated deck omits the two pad diodes per unit (`model_mismatch` carries
`diodevdd_2kv` on the schematic side only), so no T-24 reading is in this campaign and total pad
capacitance remains open on #687. The pin legs ran on this stream in
[`20261228T045443Z`](../layout/pex/records/20261228T045443Z/record.json): T-06, T-07, T-08,
T-11 and T-28 pass extracted, and T-24 fails, 217.5-224.1 fF on the data TX pad and
127.3-129.5 fF on the data RX pad against 100 fF; the clock TX leg carries no T-24 row. Item 7
now cites the pin campaign on the resized stream instead,
[`20270102T041115Z`](../layout/pex/records/20270102T041115Z/record.json) (#713): the data RX pad
reads the same 127.3-129.5 fF and the data TX pad 217.4-224.0 fF, the same five rows pass
extracted, and the clock TX report has no failing row. The verdict of record is not yet regraded
on it. On the pre-resize record (#551; the failure is tracked in #687) `aib_io_rx.pex.report.json` and
`aib_io_tx.pex.report.json` grade `check_failed`, on T-24 rows only, and
`aib_io_tx_clk.pex.report.json` grades `met` for T-06 and T-08. The grader grades a whole report,
so T-07, T-11 and T-28 pass in their `delta[]` rows but sit inside failing citations. No citation
is credited for T-24. Its two limits travel with the number: the curated deck extracts neither pad
diode, and it sums the pad stack's plates unshielded, with no field-solver reference
([`../layout/pex/README.md`](../layout/pex/README.md), "Substrate reference of the T-24
benches"). Item 8 cites only the schematic reading for T-24 and reads it `not-yet-measured`. The column-skew
campaign on the same stream ([`20261228T134223Z`](../layout/pex/records/20261228T134223Z/record.json),
#591) is cited for T-15 beside the link campaign: `column_skew.pex.report.json` grades `met` with
`input_verified: true` and `body_bias: biased`, `unfinished: []` (every one of its 30 shards ran),
and all nine T-15 column spreads within +/-60 ps at 45 of 45 corners on both sides, 45.84 ps at
the worst (`end_alternate`, `mos_ss/1.080V/-40C`). Its three qualifications (the feed is the bench's
input and `layout/` draws none; the rails are the composed strip-and-strap ladder; lateral coupling is
unmodelled) are why item 6's T-15 gap stays declared. The
extraction record itself stays cited in `layout/pex/README.md`
([`20261224T110047Z`](../layout/pex/records/20261224T110047Z/record.json)).

### Archived 45-corner campaigns on DR-0040

The five delta reports below measured the preceding stream (`40c21f25…`).
The pin legs
are in `layout/pex/records/20261213T160125Z/`: `aib_io_tx.pex.report.json` for T-06, T-07, T-08
and T-28 (plus supplementary TX capacitance), `aib_io_rx.pex.report.json` for T-07, T-11 and T-24, and
`aib_io_tx_clk.pex.report.json` for T-06 and T-08 on both forwarded-clock TX pins (1620 `delta[]`
rows, 0 error rows). The link legs are in `layout/pex/records/20261213T161444Z/`:
`channel_eye.pex.report.json` for T-01, T-09, T-15, T-16, T-18 and T-26, and
`clock_path.pex.report.json` for T-17 (5085 `delta[]` rows over the two, 4 error rows, all on
report-only T-02 measurements at one corner). A link leg extracts every drawn cell in one run, so
both ends of the link are post-layout. On the extracted side
**T-24 misses its 100 fF bound in all 135 data RX readings** (three biases at each of 45 corners,
101.4–116.2 fF). The supplementary TX bench reads 198.0–210.2 fF with its shared floating
substrate. **T-01 misses its zero-bit-error bound at `mos_ss/1.080V/-40C`**,
where no sampling phase of the DOUT eye is open (32 bit errors; the other 44 corners pass).
**Loaded T-08 and T-06 each pass 270/270 measurements** (two rails on data TX, CLK and CLKB
at 45 corners). T-08 spans 45.21–77.45 Ω pull-up and 47.43–75.81 Ω pull-down against 40–80 Ω
(DR-0040, #552). T-07, T-11, T-28, T-09, T-15, T-16, T-17, T-18 and T-26 also pass.
Those were the two failing rows of that stream. T-24 is still open (#687). The T-01
failure does not carry to the shipped stream: DR-0041 is its diagnosis (the receiver's
mirror-node capacitances) and DR-0042 the receiver change that answered it.

The clock-path citation reads `check_failed` without a failing row. Its report's own status is
`error`: the four report-only T-02 measurements of the family's request, which are not item 7
rows (DR-0026) and carry no bound, find no 6th DOUT crossing of the data lane at
`mos_ss/1.080V/-40C` on the extracted side. T-17, the row the report is cited for, passes at all
45 corners (DCD −0.234 % … +0.784 % against ± 3 %). The grader reads the report, not the row,
and the measurements were kept as the family defines them.

Three qualifications travel with those numbers, each measured and stated in
[`../layout/pex/README.md`](../layout/pex/README.md), "What the campaign measured". The layout
is not the DR-0031 cell: every report carries `model_mismatch` (`diodevdd_2kv` only on the
schematic side), so the deltas are not pure parasitic deltas and the legs are re-run on the
redrawn GDS. T-24's extracted value is not yet a property of the pin: the deck's substrate net
is a DC reference only, and the same netlist reads 71.04 fF or 133.30 fF at `tt/1.200V/27C` in
a bench that does not, or does, hold it at AC ground. The committed pin benches now hold it
(#551; [`../layout/pex/README.md`](../layout/pex/README.md), "Substrate reference of the T-24
benches"); the shipped stream's re-run with them is `20261228T045443Z`, above. And
the pin and link campaigns both handed `klt pex` the committed request in place, so all
three pin citations and both link citations record `input_verified: true`: all four
schematic-side inputs (`request`, `netlist`, `schematic_netlist`, `reference_netlist`)
re-hash to their pins from the committed `layout/pex/benches/` files. `run_pex.sh delta`
hands every leg's committed request to `klt pex` in place, pin and link alike (#583), and
only `probe`, which rewrites the request, stages a copy. The superseded archived pin-leg
reports keep their external paths and are not cited. The link schematic
legs reproduce item 5's cited `channel-eye` and `clock-path` records on every timing value
([`../layout/pex/README.md`](../layout/pex/README.md), "The link legs"), so the link deltas
are the extraction's. In the link netlists the two unit cells are the pin legs' extractions
byte for byte.

`spec_rows."7.analog"` declares the five rows no bench measures — T-12, T-20 (#194), T-21
(#195), T-25 (#196) and T-29 (#446) — with the reason, carried forward as before. The thirteen
measured rows (T-24 among them, failing) are not declared as gaps; each citation's `rows` names them. Today's grader does not consume `spec_rows` for item 7
(only items 5 and 6), so that block is a declaration in the manifest rather than something the
record rolls up; it is kept so the gap list is machine-readable in one place. The extraction
of the two clk tops, which have no bench, stays in `layout/pex/records/20261123T093102Z/`
uncited: an extraction-only citation reads `nothing_checked`, and mixed with graded ones it
made the item's reason follow citation order. The promoted-pad channel and
clock records in DR-0031 are pre-layout simulations.
The klt 0.9.0 history, including the two defects that blocked the campaign and the alternatives
rejected rather than used, is in `layout/pex/README.md`.

## Item 7 / digital evidence

`attest/item7-digital/fv_post_route.json` is the existing cocotb suite
(`verification/test_datapath.py`) run through `klt functional-verification` on
the **post-route** netlist with the routed SDF annotated (8/8). The `7.digital`
citation pins the envelope’s `provenance.input.content_hash`, so the grader can
detect stale evidence even though klt redacts all four external source paths.
The evidence-pin checker skips recomputing this aggregate while all paths are
redacted and external. The runner verifies the hashes in `PNR_SHA256` for
`layout/pnr/.klt/place-and-route/aib_channel_dir.v` and `aib_channel_dir_route.sdf`.
The simulation also reads the `sg13g2_stdcell` Verilog models from `PDK_ROOT`.
The SDF covers the binding corner, `slow_1p08V_125C` (1.08 V, 125 C). klt's
`corner: max` selects the max column at that corner.

- **Negative control** (`fv_neg_post_route_timing`, committed, **not cited**; klt exit 3, 1/8):
  the same run on a copy of the SDF in which every delay of the mux driving `tx_wire[0]`
  (`u_datapath/g_wire[0].u_tx/_3_`) is 12 ns, longer than the 10 ns test period. It fails for
  that reason (round trips lose bit-exactness and the TX marker never reaches the wire); only
  `dig_loop_ignores_rx_wire` still passes.
- **Derived SDF.** `aib_channel_dir_route.tb.sdf` is the routed SDF with two mechanical edits
  by `run_evidence.py`'s `scope_sdf`: every `(INSTANCE ...)` is prefixed with `dut`, because
  the bench instantiates the netlist as `dut` and klt annotates at the bench top; and the
  zero-delay `INTERCONNECT` entries sourced from the `tx_pos[4:0]` / `rx_pos[4:0]` bits (112 of
  them) are removed. The second edit is klt's own rule (`zero_delay_bus_port_source_interconnect`:
  a zero-delay entry models no delay, so dropping it cannot change simulated timing; a non-zero
  one stays and fails loudly) applied to two ports klt's implementation of that rule cannot
  see: it keys on the ports of `hdl_toplevel`, the bench, and the bench ties the repair
  selects off at the no-fault setting rather than exposing them (filed upstream as
  [2AMLogic/klayout-tools#8380](https://github.com/2AMLogic/klayout-tools/issues/8380)). Without the drop klt refuses the run ("SDF back-annotation did
  not fully apply: 101 `Could not find intermodpath!`"). `aib_channel_dir_route.tb.neg_timing.sdf`
  adds the inflated arc. `run_evidence.py` regenerates both from the committed SDF and prints
  the dropped count. Both are kept as committed evidence inputs and pinned by sha256 in the
  manifest's `derived_inputs."7.digital"` block, with the routed SDF they derive from (a
  separate key because the grader reads every `evidence` entry as an envelope).
  `python3 -I scripts/ci/check_item7_sdf.py` (PDK-free, run in CI) fails if the routed SDF is
  not the pinned one, if regeneration does not reproduce the committed bytes, or if the
  committed bytes differ from the pins. If a P&R re-run changes the routed SDF, re-cite
  `PNR_SHA256`, the SDFs and the pins together. The routed SPEF and DEF from the same
  P&R run (the DEF read by `sta_clk_input`, the SPEF by nothing else) are pinned the same way
  under `derived_inputs."pnr.digital"`; `python3 -I scripts/ci/check_pnr_pins.py` fails if
  either differs from its pin, so a re-run re-cites those too.
- **Bench.** `verification/tb_channel_dir_postroute.v` is `tb_datapath_postroute.v`'s
  stimulus and wiring on the routed top `aib_channel_dir`: `tx_en`/`rx_en` and
  `tx_pos`/`rx_pos` are tied to the no-fault setting inside the bench (so each remap is the
  wire map and the suite runs unchanged on the 20 data bits; `tx_wire` is 22 bits and the two
  spares carry 0), and there is no parameter list (klt's SDF wrapper needs a plain `module`
  declaration). It also holds `tx_d0`/`tx_d1` for 1 ns after the clock edge. The suite moves
  them on the edge; the routed clock tree delays the edge at the registers, so without the
  hold the stimulus races it (observed: the latency tests never saw their marker). That is a
  declared input-hold assumption of the bench, not a result about the netlist; the input
  path's own setup and hold are timed by `sta_clk_input` (above), not here.
- **Dropped by the simulator** (recorded in the envelope's `environment.sdf.dropped`): all 175
  `TIMINGCHECK` sections (Icarus does not implement them, so setup/hold/recovery/width limits
  are **not** checked against the SDF; the evidence is delay-annotated function, not timing
  closure), and 78 zero-delay `INTERCONNECT` entries from the `tx_d0`/`tx_d1` bench-port bits
  (klt's own pre-drop, counted in the envelope). The 112 bench-tied entries of the previous
  bullet are dropped before klt sees them and so are **not** in that block; the runner's
  output and this paragraph are their record. `annotated: true`, `partial: true`.
- Not shown: skew across a real I/O column, the TX-to-RX channel (zero-delay wire, `rx_clk`
  a fixed quarter cycle behind `clk`), any fast-corner behaviour, or the remap in any
  repaired setting (the bench holds no-fault; the repaired function is the RTL bench
  `verification/test_channel_dir.py`, 94/94).

Regenerate with the Item 5 command (it now also writes this directory).

## Item 8 (characterization report)

`measurements/characterization-report.md` is generated by
`scripts/ci/gen_characterization_report.py` from the 30 spec rows, the committed
records named in `measurements/row-evidence.json`, and the STA / place-and-route
reports. `attest/item8.json` is a bare `generic` envelope (`t1_item: 8`) whose
`provenance.input.content_hash` is the report's sha256; the manifest cites the
same envelope and hash under `8.analog` and `8.digital`. `status: pass` means no
recorded row fails. Rows without a current record read `not-yet-measured` in the report;
`met` does not say they pass. The script also checks (`--check`, run in CI) that
the report, envelope and manifest hash agree. Regenerate after any change to a
cited record or the mapping, then re-cite the hash and regenerate the record.

The generator also refuses to run — writing and under `--check` — when this
manifest cites per-row evidence the map does not grade. Every `(file, row)` pair
under `evidence."5.analog"` and `evidence."6.analog"` must have an entry in
`row-evidence.json` citing a file in that same record directory (a `rows.json` or
`yield.json` digest beside a `klt sim` envelope counts). So the manifest is the
single list of which rows have a record and the map only says how each is graded;
a record cited for signoff can no longer be missing from the aggregate, which is
how 13 rows — three of them recorded failures — read `not-yet-measured` here
while already being cited for item 5 and item 6 (issue #230). The map may still
carry extra entries the manifest does not cite; the check is one-directional.

**The pre-resize item 8 reads `unmet` / `check_failed`.** That aggregate records 19 passes,
4 failures and 7 `not-yet-measured` rows. T-02 (RTL, `fv_datapath_n20.json`), T-03 (RTL and the
layout slot record `layout/stats/io_column_slots.json`: 20 TX and 20 RX data wires in each) and
T-04 (the netlist structure record `sim/clock-path/clk_pair_structure.json`, which shows
connectivity on the modeled channel and measures nothing) pass from records the manifest does
not cite under items 5 or 6; `check_io_column.py --check-record` and
`check_clk_pair.py --check-record` in `scripts/ci/check_local.sh` keep those two records bound to
the stream and netlists they were written from (#660). T-19 passes on the DR-0042 receiver
(`sim/mc/records/20261228T041846Z-t19/`; it failed on the cell before the pair,
`sim/mc/records/20261123T094302Z-t19/`). T-09 exceeds the peak limit in the direct-drive L2
wire-bond setup on the adopted TX predriver sizing (`sim/channel-eye/records/20270102T055608Z-tc/`, #713:
four pins at 0.266 to 0.268 x VOS against 0.25 at FF, 1.32 V, -40 °C; 0.269 at the worst on the
previous sizing, `20261206T080342Z-tc`); all 360 single-excursion
duration checks pass. The T-13 and T-14 TX records of 2026-12-10 (current pad, #447) fail the pooled gate and the report grades both rows `fail`. T-16 passes both single-instance CH spread fixtures
and misses its per-corner `SIM-MC` gate (DR-0035, DR-0037).
T-15 passes the MOS-only pair gate on the same pad pre-layout and retains an item 6 coverage gap, which is why the report reads it `not-yet-measured`: every current reading passes, the extracted column campaign included (`layout/pex/records/20261228T134223Z/`, PVT-FULL at 45 corners on the pre-resize stream `f9d84ab6…` with the #609 TopMetal1 straps over the rails: all nine column-spread checks inside 60 ps at every corner, 45.84 ps at the worst, and its 207 readings at `mos_tt/1.200V/27C` the single-corner probe's exactly, `layout/pex/records/20261224T160755Z/`; against 929.39 ps on `bb8237d6…` before the straps). The gap it retains is the rail feed `layout/` does not define and the lateral coupling this deck does not model. T-10 passes on the adopted receiver and T-25 passes
on the DR-0034 cell.

## Item 9 attestation

`attest/item9-{analog,digital}.inventory.json` list the testbenches, the
cold-start command and the tool/PDK pins; `attest/item9-{analog,digital}.json`
are the envelopes `klt signoff --attest` wrote from them. The manifest cites each
envelope under `9.analog` / `9.digital` with the inventory's
`provenance.input.content_hash`. Never hand-write an envelope. From the repo root,
after the PDK and OSDI models are built (`sim/README.md`, "Reproduce"):

```bash
for p in analog digital; do
  uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" klt signoff --attest 9 \
    --inventory signoff/attest/item9-$p.inventory.json -o signoff/attest/item9-$p.json
done
```

Then update the two `content_hash` values in the manifest and regenerate the
record. The analog inventory runs the PDK smoke test, the 45-corner
DC request on the batch fleet backend (`--backend batch --wait-for-capacity 600`),
and the single-corner ESD transient (local, one unit). The DC replay uses the same
request as the cited schematic run, through `sim/dc-static/cold_start.sh`.
Both analog cold starts judge whether the analyses ran, not the electrical
verdict: `sim/harness/check_report_complete.py` reads the `klt sim` report and
requires every corner, step and declared measurement to have run and carry a
value. A measured limit violation (klt exit 3; the DR-0031 T-25
record was such a case) passes the cold start and fails its row in item 5. An aborted
analysis (an unknown subcircuit, a missing include, klt exit 4) fails it; the ESD
runner then writes no record. The smoke and ESD runners
write timestamped records. Retain a fresh smoke record when the simulator pin
changes so CI can verify the version. The digital cold start uses
`/usr/bin/python3` to find cocotb. CI carries the recorded `local_only`
command outcomes during `--check` and verifies the file hashes.

Inventories cover only the benches that exist today; extend them (and re-attest)
as new benches land.

## Item 10 attestation

`attest/item10.inventory.json` lists the hygiene artifacts (README, LICENSE, the
CI workflow) and the PDK-free checks (`scripts/ci/test_checkers.py`,
`scripts/ci/check_evidence_format.py`); `attest/item10.json` is the envelope
`klt signoff --attest 10` wrote from it. One envelope is cited under both
`10.analog` and `10.digital`, with the inventory's `content_hash`. The RTL
benches are not repeated here: they are the item 9 cold start and run in the CI
`rtl` job. From the repo root:

```bash
uvx --from "klayout-tools==$(cat signoff/KLT_VERSION)" klt signoff --attest 10 \
  --inventory signoff/attest/item10.inventory.json -o signoff/attest/item10.json
```

A content-only edit of a hashed hygiene member (`README.md`, `LICENSE`, the
workflow file) needs only the re-attest above and a commit of the resulting
`attest/item10.json`: the manifest cites the *inventory's* `content_hash`,
which such an edit does not change, so no manifest edit and no record
regeneration is needed. `scripts/ci/check_attested_paths.py` fails in seconds
and names the path if a re-attest is forgotten. Update the manifest's two
item-10 `content_hash` values and regenerate the record only when the
*inventory itself* changes.

Re-attest as the last step, after `README.md` and `.github/workflows/ci.yml`
are final: both are hashed into the envelope, so any later edit to either
makes the CI `--check` exit 3 (`drifted`).

## What CI checks (`.github/workflows/ci.yml`)

- the pinned grader re-grades the manifest (exit 0 or 3 only) and the output
  matches the committed record byte for byte, so a hand-edited record fails;
- each item-9 envelope re-attests with `--check` (inventoried file hashes, pins
  and the committed cold-start outcome; the cold-start commands themselves are
  skipped, they need the PDK, ngspice and Icarus);
- the item-10 envelope re-attests with `--check`, re-running its two checkers;
- each evidence directory (`spec design rtl verification sim layout
  measurements`) has a `README.md`;
- each `sim/**/records/<stamp>/record.json` has `record`, `utc_stamp` and
  `pdk.release_tag`, and contains no absolute path;
- `sim/` records (files under a `records/` or `corners/` directory, the
  record's own `README.md` included) are append-only once they are on the
  default branch, which DR-0020 ratifies: added files pass, modified, deleted
  or renamed ones fail. Both CI events ask that one question — the base is the
  PR base on a `pull_request`, and the merge-base with the default branch on a
  push to any other branch; a push to the default branch itself compares
  against the pre-push SHA, where a merge-base would be the head (#255);
- `scripts/ci/check_design_sources.py`: every inventory file re-hashes, the RTL
  sources match the synthesis report's input hash, the netlist matches its
  `netlist_sha256`, and the envelope and manifest pin the current inventory;
  edited RTL or a stale netlist fails. It does not re-hash the standard-cell
  liberty (no PDK on the runner); `klt synthesize --check <report> [--rerun]`
  covers that locally (`design/README.md`);
- `scripts/ci/check_evidence_pins.py` verifies cited records against the named
  repository inputs (#273), including individual source hashes and the aggregate
  for functional-verification records. The post-route exception is documented
  under item 7;
- `scripts/ci/check_netlist_closure.py`: every record cited under `evidence`
  from `sim/` binds the netlists it was computed with. A `klt sim` report
  records the sha256 of every netlist in its include closure under
  `environment.netlist_closure`; the checker reads the cited file when it
  carries that closure and otherwise the `report*.json[.gz]` files beside it
  (item 6 cites `yield.json`, whose closure lives in the sibling reports),
  and fails when a `scope: repo` member's hash is not the committed file's
  (#405: #332's `XResd` edit left cited records describing a cell that no
  longer existed, with every check green). A cited `sim/` record that reaches
  no closure is an error. A mismatch already owned by a re-run may sit on the
  dated allowlist beside the checker (`scripts/ci/netlist_closure_allowlist.json`,
  keyed on record, member and recorded hash); an entry that stops mismatching
  fails, so the list only shrinks. It binds nothing else: uncited records, the
  `signoff/attest/` envelopes, `layout/` records and non-`repo` closure
  members are out of population;
- `scripts/ci/check_inventory_klt_pin.py`: every attest inventory that declares
  `pins.tools.klt` pins the same version its paired envelope records as
  `provenance.klt_version` (#324). `--attest` copies pins verbatim and never
  compares them to the grader's own version, so a pin left behind by a grader
  bump attests a version the evidence was not produced with; the comparison is
  inventory-vs-envelope only, never against `signoff/KLT_VERSION`, which is the
  pin for the next attestation, not a retroactive truth about landed evidence.
  The same script compares an inventory's `pins.tools.ngspice` against the
  `tools.ngspice` of the newest `sim/pdk-smoke/records/*/record.json` (#368) —
  only the newest, because committed records are append-only evidence and an
  older record under another simulator is legitimate history; a drifted newest
  record is fixed by re-running the smoke under the pinned ngspice, or by
  bumping the pin and re-attesting, never by editing a committed record;
- `layout/pex/delta_tables.py --check` compares each shipped-stream table block in
  `layout/pex/README.md` with its delta record. For the archived DR-0040 and pre-DR-0040
  pin and link campaigns, the PEX bench self-test exercises the documented `--print`
  commands against all four records.
- each checker passes a self-test, including a seeded-bad input it must
  reject, before it is trusted (`scripts/ci/test_checkers.py`).

## Item 11 (power delivery)

`11.analog` cites `layout/erc/io_cells.erc-report.json` plus item 4's analog LVS report and
reads `met` on the clean ERC and matching analog column LVS. `11.digital` cites `layout/erc/aib_channel_dir.erc-report.json`, the digital LVS report
and the P&R response (`layout/pnr/request.report.json`), and reads `met` (klt 0.9.0). The
standard-cell library ships no tapcell or endcap master, so the routed result has `power.pdn: true`,
`power.tapcell_master: null` and no tapcells; klt 0.9.0 (`2AMLogic/klayout-tools#4199`, fixed by
klayout-tools PR #4250) grades that as `met` when the P&R response states `power.tapless: true`,
which `klt place-and-route` 0.9.0 emits for `sg13g2_stdcell`. Under klt 0.8.0 the row read
`no_pdn`. Getting to `met` took three steps, none of which changes the P&R request or relaxes a
check: the P&R report was regenerated under 0.9.0 (same request; the routed GDS, DEF and
netlist reproduce byte-identically), the digital `klt erc` spec's stackup names were changed to
the PDK's own `Metal1`..`TopMetal2` (0.9.0 matches `power.straps[].layer` against them exactly;
`layout/erc/gen_specs.py`), and the ERC report was re-run. Evidence and caveats:
`layout/erc/README.md`.

## Re-pin to klt 0.9.0

The pin went from 0.8.0 to 0.9.0. Besides item 11 (digital), 0.9.0 binds the item 1 analog
envelope to every file in its input set, and the committed envelope had been generated from an
older `design/aib_pad_esd.sch` / `.spice`, which 0.8.0 did not detect (`klt signoff --attest 1
--check` on 0.8.0 already reported drift). `1.analog` therefore read `stale_evidence` until the
envelope was regenerated and the manifest re-cited with the new input-set digest. The
`item2-analog` and `item2-digital` envelopes were rewritten for the new `klt_version`, then
rebuilt with `klt signoff --attest 2` (see issue 120), which populates `klayout_version`. The
`signoff/attest/` envelopes not named here were not regenerated; they still record the klt that
produced them — except `item9-digital.json`, which issue #217 regenerated under 0.9.0 when
the local cocotb runner (since removed, #245) changed, so it now records `klt_version: 0.9.0`. A `--check` of a
0.8.0-produced envelope under the 0.9.0 pin passes, so
`klt_version` is recorded provenance here, not something the re-attest compares.

## Re-pin to klt 0.10.0

The pin went from 0.9.0 to 0.10.0 so batch fleet submits match the runner (the 0.10.0 runner
refused the 0.9.0 client with `batch_runner_version_mismatch`, #525). What changed:

- `klt signoff --attest 9` for **analog and digital** reported `drifted` under 0.10.0: the
  envelopes pin `klt: 0.9.0`, and 0.10.0 adds `dependency_binding` checks. Both were
  re-attested by the 0.10.0 grader after the inventory pins (and the digital cold-start
  `klayout-tools[functional-verification]` pin) moved to 0.10.0; the manifest cites the new
  inventory `content_hash` values. Items 1 and 10 pass `--check` unchanged and were not
  regenerated; envelopes not named here still record the klt that produced them.
- `sim/dc-static/cold_start.sh` now submits `--backend batch --wait-for-capacity 600` instead of
  `--backend local-parallel`: the 45-corner grid does not run on a dispatch worker, and the
  cited dc-static run used the fleet. The cold start still judges run completeness only
  (`check_report_complete.py`), so no threshold or graded value moves and no decision record
  is needed. The single-corner ESD transient stays local.
- `block-manifest.signoff.json` was regenerated: 0.10.0 adds `spec_rows` and
  `unmet_reason_counts`. One row's reason changed: `7.analog` is still `unmet`, but reads
  `nothing_checked` (was `check_failed`) for the same four `klt pex --extract-only` reports,
  which graded nothing. No row changed between `met` and `unmet`.
- A fleet submit of `sim/dc-static/request.json` under the 0.10.0 client was accepted with
  `runner_compatibility: match` (runner klt 0.10.0), job `klt-sim-3f8f377ca81c`.

## What CI does not check

- that any evidence is true, or that a record's numbers are right;
- that any design meets the spec;
- anything needing the PDK, ngspice or klayout: no workflow installs them.
