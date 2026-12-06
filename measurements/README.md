# measurements

`characterization-report.md` is the T1 item 8 aggregate: one row for each of
T-01..T-30 of `spec/target-spec.md` (measured value, binding corner, status,
record link) and a digital Fmax / area / power table. Rows with no current
value read `not-yet-measured`; that is a gap, not a pass. Read the header of the
report before reading item 8 `met` as anything more than "the aggregate exists
and no recorded row fails".

Item 8 grades `unmet` / `check_failed` in both partitions. The recorded
failures are the T-19 receiver capture window and T-09 peak overshoot in the
L2 wire-bond setup. The T-09 channel measurement is tracked separately in #435. The map lists superseded record paths in `historical_records`.
The report displays their readings and excludes them from current row grades.
Issue #435 tracks the channel, clock, mismatch and geometry measurements.

Do not edit the report. It is generated from committed records and
`row-evidence.json` (row id to record, field, corner, comparator). When a record
for a row lands, add an entry there. Use `"supporting_only": true` for a result
that provides context without testing the row's target. The report displays its
value and source. A raw observation needs only its field. A supporting entry
that cites a limit must have a grading entry with the same record, field,
scope and comparator on the row it grades. Only grading entries contribute to pass or fail, so a row with
supporting entries alone stays `not-yet-measured`. Regenerate from the repo root:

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

Grading only a `fail` count is not enough where a record can also report a row
without limits (`verdict: reported`, as the clock-path record does for T-02 and
T-04): grade the record's own `verdict` alongside the count.
