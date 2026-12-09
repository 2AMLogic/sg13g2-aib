#!/usr/bin/env python3
"""Aggregate the committed per-row records into the T1 item 8 characterization report.

Reads the T-NN rows of spec/target-spec.md and measurements/row-evidence.json, writes
measurements/characterization-report.md and signoff/attest/item8.json (a bare `generic`
envelope that pins the report's sha256). It only reads committed records; it runs no
simulation.

  python3 -I scripts/ci/gen_characterization_report.py            # write
  python3 -I scripts/ci/gen_characterization_report.py --check    # exit 1 on any diff
"""
import argparse
import gzip
import json
import operator
import posixpath
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from manifest_pins import MANIFEST, sha  # noqa: E402  (the one manifest pin definition, #283, #292)

REPO = Path(__file__).resolve().parent.parent.parent
SPEC = "spec/target-spec.md"
MAP = "measurements/row-evidence.json"
CITED = ("5.analog", "6.analog")
REPORT = "measurements/characterization-report.md"
ENVELOPE = "signoff/attest/item8.json"
OPS = {">=": operator.ge, "<=": operator.le, "==": operator.eq}
STA = [("clk", "signoff/attest/item5-digital/sta_clk.json"),
       ("rx_clk", "signoff/attest/item5-digital/sta_rx_clk.json")]
PNR = "layout/pnr/request.report.json"
NYM = "not-yet-measured"


def load(root, rel):
    if rel.endswith(".gz"):
        with gzip.open(root / rel, "rt") as f:
            return json.load(f)
    return json.loads((root / rel).read_text())


def spec_rows(root):
    rows = []
    for line in (root / SPEC).read_text().splitlines():
        m = re.match(r"\| (T-\d\d) \|", line)
        if m:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            rows.append((cells[0], cells[1]))
    return rows


def manifest_citations(evidence):
    """(record directory, row) pairs the manifest cites as analog per-row evidence."""
    return sorted({(posixpath.dirname(e["file"]), row)
                   for key in CITED for e in evidence.get(key, []) for row in e.get("rows", [])})


def check_map_covers_manifest(evidence, mapping, historical):
    """Every (record, row) the manifest cites for signoff must be graded by the map.

    The manifest is the list of which rows have a record; MAP says how each is graded. An
    entry may cite a sibling of the manifest's file (a rows.json / yield.json digest beside a
    klt sim envelope), so compare record directories, not file paths. Without this the map
    silently omits a cited record and its row reads not-yet-measured (issue #230).
    """
    missing = [f"{row} from {d}/" for d, row in manifest_citations(evidence)
               if not any(posixpath.dirname(e["record"]) == d and e["record"] not in historical
                          and not e.get("supporting_only")
                          for e in mapping.get(row, []))]
    if missing:
        sys.exit(f"{MANIFEST} cites row evidence under {'/'.join(CITED)} that {MAP} does not grade; "
                 f"add an entry citing a file in that record: {', '.join(missing)}")


def pick(obj, path):
    for part in re.findall(r"[^.\[\]]+(?:\[[^\]]+\])?", path):
        m = re.fullmatch(r"(\w+)\[(\w+)=([^\]]+)\]", part)
        if m:
            obj = next(i for i in obj[m.group(1)] if i.get(m.group(2)) == m.group(3))
        else:
            obj = obj[part]
    return obj


def aggregate(rec, spec):
    """Maximum of every per-corner measurement whose name starts with spec["name_prefix"].

    Reads a klt report's corners[].measurements[] directly, for a check whose per-row digest
    (rows.json) does not separate the limits a row is graded on. The reading must cover every
    corner: a short list would otherwise pass silently.
    """
    values = [m["value"] for c in rec["corners"] for m in c["measurements"]
              if m["name"].startswith(spec["name_prefix"])]
    if len(values) != spec["count"]:
        sys.exit(f"aggregate {spec['name_prefix']}*: found {len(values)} readings, expected {spec['count']}")
    return max(values)


def check_supporting_citations(mapping, historical):
    """A supporting citation can repeat a graded check, or display a raw observation."""
    graded = [(row, e) for row, entries in mapping.items() for e in entries
              if not e.get("supporting_only")]
    for row, entries in mapping.items():
        for entry in entries:
            if not entry.get("supporting_only"):
                continue
            owner = re.match(r"^rows\.(T-\d+)\.", entry["field"])
            if "op" not in entry and (not owner or owner[1] == row):
                continue  # Raw observation on its own row, or an ungraded digital test.
            keys = ("record", "field", "scope")
            if "op" in entry:
                if entry["record"] in historical:
                    sys.exit(f"{row} cites a historical limit as supporting evidence; display the raw observation")
                keys += ("op", "value", "value_field")
            if not any((not owner or source == owner[1]) and
                       all(peer.get(k) == entry.get(k) for k in keys) for source, peer in graded):
                source = owner[1] if owner else "the row it grades"
                sys.exit(f"{row} cites {entry['field']} from {entry['record']} as supporting only; "
                         f"cite the same check and scope under {source}")


def evaluate(root, ev):
    rec = load(root, ev["record"])
    got = aggregate(rec, ev["aggregate"]) if "aggregate" in ev else pick(rec, ev["field"])
    if ev.get("supporting_only") and "op" not in ev:
        return got, None, None
    want = pick(rec, ev["value_field"]) if "value_field" in ev else ev["value"]
    return got, want, OPS[ev["op"]](got, want)


def link(rel):
    return f"[`{rel}`](../{rel})"


def grade(checks, incomplete=False):
    if False in checks:
        return "fail"
    return "pass" if checks and not incomplete else NYM


def t09_setup_status(current):
    """T-09 requires both limits in each of the three electrical setups."""
    setups = {"CH": [], "L1": [], "L2": []}
    measured = set()
    criteria = ("peak", "single-excursion duration")
    for entry, passed in current:
        setup = entry.get("setup", entry["scope"])
        if setup not in setups or entry["scope"] != ("CH" if setup == "CH" else "TC"):
            sys.exit(f"{MAP}: T-09 needs CH, TC L1 or TC L2 for {entry['record']}")
        measured.add(setup)
        if not entry.get("supporting_only"):
            setups[setup].append((entry.get("criterion"), passed))

    details = []
    complete = True
    for setup, checks in setups.items():
        grades = {name: grade([ok for criterion, ok in checks if criterion == name])
                  for name in criteria}
        missing = NYM in grades.values()
        complete = complete and not missing
        status = grade([ok for _, ok in checks], incomplete=missing)
        label = setup if setup == "CH" else f"TC {setup}"
        detail = f"{label}: {status}"
        if checks:
            detail += " (" + ", ".join(f"{name}: {result}" for name, result in grades.items()) + ")"
        elif setup in measured:
            detail = f"{label}: measured (awaiting grading citation)"
        details.append(detail)
    return details, complete


def row_table(root, rows, mapping, historical, gaps):
    out = ["| ID | Parameter | Measured | Binding corner | Scope | Status | Record |", "|---|---|---|---|---|---|---|"]
    counts = {"pass": 0, "fail": 0, NYM: 0}
    for rid, name in rows:
        evs = mapping.get(rid, [])
        results = [evaluate(root, e) for e in evs]
        # Historical and supporting-only entries are shown, never graded.
        current = [(e, passed) for e, (_, _, passed) in zip(evs, results)
                   if e["record"] not in historical]
        details, complete = t09_setup_status(current) if rid == "T-09" else ([], True)
        graded = [passed for e, passed in current if not e.get("supporting_only")]
        status = grade(graded, incomplete=rid in gaps or not complete)
        counts[status] += 1
        status_cell = "<br>".join([status, *details])
        if not evs:
            out.append(f"| {rid} | {name} | — | — | — | {status_cell} | — |")
            continue
        readings = []
        for e, (got, want, _) in zip(evs, results):
            label = "Historical " if e["record"] in historical else ""
            need = "supporting only" if e.get("supporting_only") else f"needs {e['op']} {want}"
            readings.append(f"{label}{e['basis']}: {got} ({need})")
        meas = "<br>".join(readings)
        corner = "<br>".join(dict.fromkeys(e["corner"] for e in evs))
        scope = "<br>".join(dict.fromkeys(e["scope"] for e in evs))
        recs = "<br>".join(dict.fromkeys(link(e["record"]) for e in evs))
        notes = " ".join(dict.fromkeys(e["note"] for e in evs if e.get("note")))
        out.append(f"| {rid} | {name} | {meas}<br>_{notes}_ | {corner} | {scope} | {status_cell} | {recs} |")
    return out, counts


def digital_table(root):
    out = ["| Source | Clock / run | Corner | Fmax (MHz) | Worst setup slack (ns) | Power (mW) |", "|---|---|---|---|---|---|"]
    for clk, rel in STA:
        for c in load(root, rel)["corners"]:
            out.append(f"| {link(rel)} | {clk} | {c['corner']} | {c['fmax_mhz']} | {c['worst_slack_ns']} | {c['estimated_power_mw']} |")
    p = load(root, PNR)
    out.append(f"| {link(PNR)} | place-and-route headline | as reported by `klt place-and-route` | {p['fmax_mhz']} | {p['worst_slack_ns']} | {p['estimated_power_mw']} |")
    area = ["| Source | Die area (µm²) | Core area (µm²) | Utilization (%) |", "|---|---|---|---|",
            f"| {link(PNR)} | {p['die_area_um2']} | {p['core_area_um2']} | {p['utilization_pct']} |"]
    return out, area


def build_report(root):
    rows = spec_rows(root)
    if len(rows) != 30:
        sys.exit(f"expected 30 spec rows T-01..T-30, found {len(rows)}")
    evidence = load(root, MAP)
    mapping = evidence["rows"]
    historical = set(evidence.get("historical_records", []))
    unknown = sorted(set(mapping) - {r for r, _ in rows})
    if unknown:
        sys.exit(f"{MAP} names rows not in the spec: {unknown}")
    unused = historical - {e["record"] for entries in mapping.values() for e in entries}
    if unused:
        sys.exit(f"{MAP} lists historical records without a matching entry: {sorted(unused)}")
    manifest = load(root, MANIFEST)
    check_map_covers_manifest(manifest["evidence"], mapping, historical)
    check_supporting_citations(mapping, historical)
    gaps = {row["id"] for key in CITED for row in manifest["spec_rows"][key] if row.get("gap")}
    table, counts = row_table(root, rows, mapping, historical, gaps)
    dig, area = digital_table(root)
    text = "\n".join([
        "# Characterization report (T1 item 8)",
        "",
        "Generated by `scripts/ci/gen_characterization_report.py` from the committed records; do not edit by hand.",
        f"Row-to-record map: {link(MAP)}. Spec: {link(SPEC)}.",
        "",
        f"For the current design, {counts['pass']} of 30 rows pass, {counts['fail']} fail, and "
        f"{counts[NYM]} are `{NYM}`. Historical readings identify the earlier pad or layout and "
        "contribute only to the comparison. A declared item 5 or 6 analog gap keeps a row open even "
        "when its available readings pass. Any failing current reading fails the row and the aggregate.",
        "",
        "Scope labels follow the spec: CH is the modeled die-to-die channel, TC is the test configuration "
        "(loopback, wire bond). A value that exists only for TC is labelled TC.",
        "",
        "## Per-row results (T-01..T-30)",
        "",
        *table,
        "",
        "## Digital partition: Fmax, area, power",
        "",
        "Fmax and power are STA / netlist estimates (`geometry_source: netlist_estimate` for the `sta_*` rows, "
        "ideal clock, default activity), not silicon measurements. Area is the placed-and-routed figure. "
        "Only the two STA corners exist; there is no typical corner in the STA records.",
        "",
        *dig,
        "",
        *area,
        "",
    ])
    return text, counts


def build_envelope(text, counts):
    digest = sha(text.encode())
    env = {
        "schema_version": 1,
        "kind": "generic",
        "status": "fail" if counts["fail"] else "pass",
        "t1_item": 8,
        "summary": (f"T1 item 8 (Characterization report): {counts['pass']} pass, {counts['fail']} fail, "
                    f"{counts[NYM]} {NYM} of 30 spec rows; status pass means no current row fails"),
        "source": REPORT,
        "metrics": {"rows_total": 30, "rows_pass": counts["pass"], "rows_fail": counts["fail"],
                    "rows_not_yet_measured": counts[NYM]},
        "provenance": {"klt_version": None, "input": {"path": {"path": REPORT, "scope": "repo"}, "content_hash": digest}},
    }
    return json.dumps(env, indent=2) + "\n", digest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="regenerate in memory; exit 1 on any diff")
    ap.add_argument("--root", type=Path, default=REPO)
    a = ap.parse_args()
    text, counts = build_report(a.root)
    env, digest = build_envelope(text, counts)
    want = {REPORT: text, ENVELOPE: env}
    if a.check:
        bad = [p for p, t in want.items() if not (a.root / p).is_file() or (a.root / p).read_text() != t]
        if bad:
            print("stale (regenerate, then re-cite the hash in the manifest): " + ", ".join(bad), file=sys.stderr)
            return 1
        man = load(a.root, MANIFEST)["evidence"]
        for k in ("8.analog", "8.digital"):
            if man.get(k, {}).get("content_hash") != digest:
                print(f"manifest {k} does not cite {digest}", file=sys.stderr)
                return 1
        print(f"ok {digest}")
        return 0
    for p, t in want.items():
        (a.root / p).write_text(t)
    print(f"wrote {REPORT}, {ENVELOPE}; cite {digest} under 8.analog and 8.digital")
    return 0


if __name__ == "__main__":
    sys.exit(main())
