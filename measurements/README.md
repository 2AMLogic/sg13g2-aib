# measurements

`characterization-report.md` is the T1 item 8 aggregate: one row for each of
T-01..T-30 of `spec/target-spec.md` (measured value, binding corner, status,
record link) and a digital Fmax / area / power table. Rows with no current
value read `not-yet-measured`; that is a gap, not a pass. Read the header of the
report before reading item 8 `met` as anything more than "the aggregate exists
and no recorded row fails".

Item 8 grades `unmet` / `check_failed` in both partitions. T-09 fails on peak
overshoot in the L2 wire-bond setup, and T-13, T-14 and T-16 fail their skew
checks. T-19 retains the #398 D-pin record's archived fail verdict as historical
evidence. Every above-limit value came from a clipped hold sweep. Only current
RX-pin evidence can grade that row (DR-0021). The December 28 D-pin re-run on
DR-0042 recorded pass and is retained as supporting evidence.
The T-09 status cell breaks out CH, TC L1 and TC L2. Each
setup needs current evidence for both peak and single-excursion duration.
Use `scope: "CH"` for the channel and `scope: "TC"` with `setup` set to `L1`
or `L2` for the loopbacks. Tag a check of either limit with `criterion` set
to `peak` or `single-excursion duration`. The December 5 nominal and spread CH runs supply current measurements awaiting
formal citation in #435. The December 5 L2 run contributes a binding peak. Its cumulative time above threshold cannot grade a single
excursion (#501). The map lists superseded record paths in `historical_records`.
The report displays their readings and excludes them from current row grades.
Issue #435 tracks the channel, clock, mismatch and geometry measurements.

Do not edit the report. It is generated from committed records and
`row-evidence.json` (row id to record, field, corner, comparator). When a record
for a row lands, add an entry there. Use `"supporting_only": true` for a result
that provides context without testing the row's target. The report displays its
value and source. A historical supporting citation displays its raw observation.
A supporting entry that cites a limit must match a current grading entry by
record, field, scope and comparator. A row with supporting entries alone stays
`not-yet-measured`. Regenerate from the repo root:

```bash
python3 -I scripts/ci/gen_characterization_report.py           # rewrites the report and signoff/attest/item8.json
python3 -I scripts/ci/gen_characterization_report.py --check   # what CI runs
```

Re-cite the printed sha256 under `8.analog` and `8.digital` in
`signoff/block-manifest.json` and regenerate the signoff record
(`signoff/README.md`, "Item 8"). `--check` fails when the report, the envelope or
the manifest citation is stale.

Adding the entry is not left to memory. The generator refuses to run — writing
and under `--check` — unless every `(file, row)` pair `signoff/block-manifest.json`
cites under `evidence."5.analog"` and `evidence."6.analog"` is graded by an entry
citing a file in that same record directory. So citing a record for signoff and
forgetting it here is a hard error rather than a row that quietly reads
`not-yet-measured` (issue #230). Two practical consequences:

- Cite the record directory the manifest cites. A sibling digest in it
  (`rows.json`, `yield.json`) is fine and usually easier to grade than the raw
  `klt sim` envelope, but a *superseded* run in a different directory is not.
- Grade a row from every current record the manifest cites for it. A failing
  PVT or mismatch result fails the row. A historical record cannot satisfy a
  manifest citation.

A record the manifest does not cite is bound to its inputs by its own checker,
not by that citation walk: `layout/stats/io_column_slots.json` (T-03, the
wire each slot of each column carries) by `layout/check_io_column.py
--check-record`, and `sim/clock-path/clk_pair_structure.json` (T-04, the clock
pair's netlist connectivity) by `sim/clock-path/check_clk_pair.py
--check-record`. Both are in `scripts/ci/check_local.sh` and fail when the
record is stale against the stream or netlists it was written from, or when a
count or verdict in it does not follow from what it lists. The row is graded
here on the record's readings (`data == 20`, `status == pass`), so a record
that reads 19 fails T-03 and a failing T-04 record fails T-04 (#660).

Grading only a `fail` count is not enough where a record can also report a row
without limits (`verdict: reported`, as the clock-path record does for T-02 and
T-04): grade the record's own `verdict` alongside the count.
