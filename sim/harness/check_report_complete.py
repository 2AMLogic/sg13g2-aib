#!/usr/bin/env python3
"""Refuse a `klt sim` report in which an analysis did not run to completion.

Usage: python3 -I sim/harness/check_report_complete.py REPORT.json[.gz] \
           --request request.json --corners N

klt sim exit codes do not separate the two cases a cold start must tell apart:
exit 3 is "every analysis ran and some limit failed" (a measured result, the
electrical row fails and the bench stays runnable), while exit 4 is "a corner could
not be measured" (an unknown subcircuit, a missing include, a solver abort: no
analysis ran and every graded measurement is an error). A cold start that forwards
the raw exit code, or that accepts 0/3/4 as "a record was produced", gets one of the
two wrong (review of PR #374). This check reads the report instead:

  * the report holds exactly --corners corners, none errored or inconclusive;
  * every analysis step of every corner ran (status ok, never error);
  * every measurement the request declares (`<step>.<name>` for a step-level one,
    `<name>` for a top-level one) is present in every corner with a numeric value and
    a status of pass or fail.

A measured limit violation (status fail with a value) is NOT refused. Exit 0 = the
report is complete, 1 = incomplete (each defect is printed), 2 = unreadable input.
"""
import argparse
import gzip
import json
import math
import sys

OK_STATUS = {"pass", "fail"}
STEP_OK = {"ok", "pass", "fail"}


def load(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def declared_names(request):
    names = []
    for step in request.get("analysis_steps", []):
        for m in step.get("measurements", []):
            names.append(f"{step['name']}.{m['name']}")
    for m in request.get("measurements", []):
        names.append(m["name"])
    return names


def check(report, request, corners):
    problems = []
    got = report.get("corner_count")
    if got != corners or len(report.get("corners", [])) != corners:
        problems.append(f"expected {corners} corners, report has corner_count={got} "
                        f"and {len(report.get('corners', []))} corner entries")
    for key in ("errored", "inconclusive"):
        if report.get(key):
            problems.append(f"report.{key} = {report[key]}")
    want = declared_names(request)
    if not want:
        problems.append("the request declares no measurements: nothing to verify")
    for c in report.get("corners", []):
        cid = c.get("corner_id", "?")
        if c.get("status") not in OK_STATUS:
            problems.append(f"{cid}: corner status {c.get('status')!r}")
        for s in c.get("steps", []):
            if s.get("status") not in STEP_OK:
                problems.append(f"{cid}: step {s.get('name')!r} status {s.get('status')!r}")
        for d in c.get("diagnostics", []):
            if d.get("severity") == "error":
                problems.append(f"{cid}: {d.get('code')}: {str(d.get('message'))[:120]}")
        have = {m.get("name"): m for m in c.get("measurements", [])}
        for name in want:
            m = have.get(name)
            if m is None:
                problems.append(f"{cid}: measurement {name} missing")
            elif m.get("status") not in OK_STATUS or not isinstance(m.get("value"), (int, float)) \
                    or not math.isfinite(m["value"]):
                problems.append(f"{cid}: measurement {name} has no value "
                                f"(status {m.get('status')!r})")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("report")
    ap.add_argument("--request", required=True)
    ap.add_argument("--corners", required=True, type=int)
    args = ap.parse_args(argv)
    try:
        report = load(args.report)
        request = load(args.request)
    except (OSError, ValueError) as exc:
        print(f"check_report_complete: cannot read input: {exc}", file=sys.stderr)
        return 2
    problems = check(report, request, args.corners)
    if problems:
        shown = problems[:20]
        print(f"check_report_complete: {args.report} is incomplete "
              f"({len(problems)} defect(s)):", file=sys.stderr)
        for p in shown:
            print(f"  {p}", file=sys.stderr)
        if len(problems) > len(shown):
            print(f"  ... and {len(problems) - len(shown)} more", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
