#!/usr/bin/env python3
"""Regression for the four mandatory maximum-deck rules the curated deck omits (#614).

M1.c1, pSD.i, M2.d and LU.a are mandatory rules of the foundry's sg13g2_maximal.drc
that the curated `sg13g2` deck never evaluates, so a `clean` drc_analog.json record
says nothing about them. This runs the pinned maximal deck on the I/O column and
fails when any of the four counts exceeds its ceiling in layout/max_drc_ceilings.json.

    python3 -I layout/check_max_drc.py [stream] [-o record.json]
        runs the deck: needs PDK_ROOT (sim/harness/env.sh) and the klayout binary
    python3 -I layout/check_max_drc.py --check-record record.json [stream]
        verifies a committed record against the stream and the ceilings: PDK-free

Counting: one marker per <item> of the flat-mode .lyrdb report, keyed by its
<category>. The deck's own stdout total and its per-rule "Rule X: N error(s)" lines
must agree with the XML, or the run counts as incomplete. Only the four rules are
gated; every other rule with markers is reported beside them for the disclosure.
Exit 0 when every check passes, 1 otherwise (2 is argparse).
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

RULES = ("M1.c1", "pSD.i", "M2.d", "LU.a")
LIMITS = Path(__file__).resolve().with_name("max_drc_ceilings.json")
PDK_PIN = LIMITS.parent.parent / "sim/pdk.json"
DECK = "ihp-sg13g2/libs.tech/klayout/tech/drc/rule_decks/sg13g2_maximal.drc"
COUNTING_METHOD = ("one marker per <item> of the flat-mode .lyrdb report, counted by <category>; "
                   "the deck's stdout total and per-rule lines must equal the XML counts")
PINNED = ("top", "runset", "runset_sha256", "run_mode", "klayout_version", "deck_categories")
REQUIRED = ("stream_sha256", "klayout_version", "top", "runset", "runset_sha256", "run_mode",
            "pdk_release_tag", "deck_categories", "rules_reported", "deck_reported_total",
            "deck_rules_printed", "total_markers", "markers_by_rule", "rule_text",
            "other_markers_by_rule", "counting_method", "xml_counts_by_rule", "stdout_counts_by_rule")


def load_limits(path=LIMITS):
    limits = json.loads(Path(path).read_text())
    for key in PINNED + ("ceilings",):
        if key not in limits:
            raise ValueError(f"{Path(path).name}: no {key}")
    if not is_count(limits["deck_categories"]) or limits["deck_categories"] < len(RULES):
        raise ValueError("deck_categories must pin the complete deck category count")
    ceilings = limits["ceilings"]
    if set(ceilings) != set(RULES):
        raise ValueError(f"{Path(path).name}: ceilings must cover exactly {list(RULES)}")
    for rule, ceiling in ceilings.items():
        if type(ceiling) is not int or ceiling < 0:
            raise ValueError(f"{Path(path).name}: ceiling for {rule} is {ceiling!r}, not a count")
    return limits


def is_count(value):
    return type(value) is int and value >= 0


def run_deck(deck, stream, report, top):
    cmd = ["klayout", "-b", "-r", str(deck), "-rd", f"input={stream}",
           "-rd", f"report={report}", "-rd", f"topcell={top}", "-rd", "run_mode=flat"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write(proc.stdout + proc.stderr)
        raise ValueError(f"the maximal deck exited {proc.returncode}; the run is incomplete")
    return proc.stdout


def parse_report(report, stdout, top):
    root = ET.parse(report).getroot()
    if root.findtext("top-cell") != top:
        raise ValueError(f"the report's top cell is {root.findtext('top-cell')!r}, not {top!r}")
    categories = {}
    for cat in root.findall("categories/category"):
        categories[cat.findtext("name").strip("'")] = (cat.findtext("description") or "").strip()
    counts = Counter(item.findtext("category").strip("'") for item in root.findall("items/item"))
    unknown = set(counts) - set(categories)
    if unknown:
        raise ValueError(f"markers carry categories the deck did not declare: {sorted(unknown)}")
    totals = re.findall(r"^Number of DRC errors for maximum rule set: (\d+)\s*$", stdout, re.M)
    if len(totals) != 1:
        raise ValueError(f"the deck printed {len(totals)} final error totals, expected one; "
                         f"the run is incomplete")
    lines = Counter()
    for rule, n in re.findall(r"^Rule (\S+): (\d+) error\(s\)\s*$", stdout, re.M):
        lines[rule] += int(n)
    if set(lines) != set(categories):
        raise ValueError(f"rule coverage differs: missing on stdout {sorted(set(categories) - set(lines))}, "
                         f"missing in XML {sorted(set(lines) - set(categories))}")
    for rule in categories:
        if lines[rule] != counts[rule]:
            raise ValueError(f"{rule}: {counts[rule]} markers in the report, {lines[rule]} on the deck's stdout")
    if int(totals[0]) != sum(counts.values()):
        raise ValueError(f"{sum(counts.values())} markers in the report, deck total {totals[0]}")
    return categories, counts, int(totals[0]), lines


def make_record(stream, deck, stdout, report_path, limits):
    categories, counts, deck_total, stdout_counts = parse_report(report_path, stdout, limits["top"])
    version = subprocess.check_output(["klayout", "-v"], text=True).strip()
    release = json.loads(PDK_PIN.read_text())["release_tag"]
    record = {
        "stream_sha256": hashlib.sha256(stream.read_bytes()).hexdigest(),
        "klayout_version": version,
        "top": limits["top"],
        "runset": deck.name,
        "runset_sha256": hashlib.sha256(deck.read_bytes()).hexdigest(),
        "run_mode": "flat",
        "pdk_release_tag": release,
        "deck_categories": len(categories),
        "rules_reported": sorted(set(RULES) & set(categories)),
        "deck_reported_total": deck_total,
        "deck_rules_printed": len(stdout_counts),
        "xml_counts_by_rule": {rule: counts[rule] for rule in sorted(categories)},
        "stdout_counts_by_rule": dict(sorted(stdout_counts.items())),
        "total_markers": sum(counts.values()),
        "markers_by_rule": {rule: counts[rule] for rule in RULES},
        "rule_text": {rule: categories.get(rule, "") for rule in RULES},
        "other_markers_by_rule": {rule: counts[rule] for rule in sorted(counts) if rule not in RULES},
        "counting_method": COUNTING_METHOD,
    }
    return record


def check_record(record, stream_sha256, limits):
    """Raise ValueError naming the first failed property, or return None."""
    for key in REQUIRED:
        if key not in record:
            raise ValueError(f"record has no {key}")
    for key in PINNED:
        if record[key] != limits[key]:
            raise ValueError(f"{key} is {record[key]!r}, pinned {limits[key]!r}: the record was not "
                             f"made by the verified deck run")
    if record["stream_sha256"] != stream_sha256:
        raise ValueError(f"stream_sha256: record describes stream {record['stream_sha256'][:8]}, "
                         f"the stream hashes to {stream_sha256[:8]}")
    if record["counting_method"] != COUNTING_METHOD:
        raise ValueError(f"counting_method is {record['counting_method']!r}, not the verified method")
    release = json.loads(PDK_PIN.read_text())["release_tag"]
    if record["pdk_release_tag"] != release:
        raise ValueError(f"pdk_release_tag is {record['pdk_release_tag']!r}, pinned {release!r}")
    if sorted(record["rules_reported"]) != sorted(RULES):
        missing = sorted(set(RULES) - set(record["rules_reported"]))
        raise ValueError(f"the deck reported no category for {missing}: the run is incomplete "
                         f"(LU.a is switched off without $latchUpRules)")
    for key in ("deck_categories", "deck_reported_total", "deck_rules_printed", "total_markers"):
        if not is_count(record[key]):
            raise ValueError(f"{key} is {record[key]!r}, not a count")
    xml_counts, stdout_counts = record["xml_counts_by_rule"], record["stdout_counts_by_rule"]
    for name, counts, expected in (("XML", xml_counts, record["deck_categories"]),
                                   ("stdout", stdout_counts, record["deck_rules_printed"])):
        if not isinstance(counts, dict) or len(counts) != expected or not all(
                isinstance(rule, str) and rule and is_count(n) for rule, n in counts.items()):
            raise ValueError(f"{name} rule counts do not cover all {expected} declared rules")
    if set(xml_counts) != set(stdout_counts) or not set(RULES) <= set(xml_counts):
        raise ValueError("XML and stdout rule coverage differs or a gated rule is missing")
    if xml_counts != stdout_counts:
        raise ValueError("XML and stdout rule counts disagree")
    if record["deck_rules_printed"] != record["deck_categories"]:
        raise ValueError("the deck did not print every declared rule: the run is incomplete")
    if record["total_markers"] != record["deck_reported_total"]:
        raise ValueError(f"record counts {record['total_markers']} markers, the deck reported "
                         f"{record['deck_reported_total']}")
    markers = record["markers_by_rule"]
    if not isinstance(markers, dict) or set(markers) != set(RULES):
        raise ValueError(f"markers_by_rule must carry exactly {list(RULES)}, found {sorted(markers)}")
    others = record["other_markers_by_rule"]
    if not isinstance(others, dict) or set(others) & set(RULES):
        raise ValueError("other_markers_by_rule must hold only rules that are not gated")
    counted = sum(v for v in list(markers.values()) + list(others.values()) if is_count(v))
    if counted != record["total_markers"] or not all(is_count(v) for v in list(markers.values()) + list(others.values())):
        raise ValueError(f"per-rule counts sum to {counted}, not {record['total_markers']}")
    if ({rule: xml_counts[rule] for rule in RULES} != markers
            or {rule: n for rule, n in xml_counts.items() if rule not in RULES and n} != others):
        raise ValueError("record marker counts disagree with the full deck rule counts")
    if set(record["rule_text"]) != set(RULES) or not all(
            isinstance(t, str) and t for t in record["rule_text"].values()):
        raise ValueError("rule_text must quote the deck's description of each gated rule")
    for rule in RULES:
        count, ceiling = markers[rule], limits["ceilings"][rule]
        if not is_count(count):
            raise ValueError(f"{rule}: count is {count!r}, not a count")
        if count > ceiling:
            raise ValueError(f"{rule} has {count} markers, ceiling {ceiling}")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stream", type=Path, nargs="?", default=Path("layout/aib_io_column.gds"))
    parser.add_argument("--check-record", type=Path,
                        help="verify a committed report against the stream and the ceilings, "
                             "without the PDK or klayout")
    parser.add_argument("-o", "--output", type=Path, help="write the record here instead of stdout")
    args = parser.parse_args()
    limits = load_limits()
    stream = args.stream.resolve()
    digest = hashlib.sha256(stream.read_bytes()).hexdigest()
    if args.check_record:
        record = json.loads(args.check_record.read_text())
        check_record(record, digest, limits)
        print(f"maximum-deck record matches stream {digest[:8]}: "
              + ", ".join(f"{rule} {record['markers_by_rule'][rule]}" for rule in RULES)
              + f" (ceilings {', '.join(str(limits['ceilings'][r]) for r in RULES)})")
        return 0
    if "PDK_ROOT" not in os.environ:
        sys.exit("check_max_drc.py: no PDK_ROOT; source sim/harness/env.sh")
    deck = Path(os.environ["PDK_ROOT"]) / DECK
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "maximum.lyrdb"
        stdout = run_deck(deck, stream, report, limits["top"])
        record = make_record(stream, deck, stdout, report, limits)
    if record["runset_sha256"] != limits["runset_sha256"]:
        sys.exit(f"check_max_drc.py: {deck.name} hashes to {record['runset_sha256']}, pinned "
                 f"{limits['runset_sha256']}: the PDK install is not the verified one")
    if record["runset"] != limits["runset"]:
        sys.exit(f"check_max_drc.py: deck is {record['runset']}, pinned {limits['runset']}")
    check_record(record, digest, limits)
    text = json.dumps(record, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(text)
    else:
        sys.stdout.write(text)
    print(f"maximum-deck rules within their ceilings on stream {digest[:8]}: "
          + ", ".join(f"{rule} {record['markers_by_rule'][rule]}" for rule in RULES), file=sys.stderr)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyError, TypeError, ValueError, OSError, ET.ParseError) as exc:
        sys.exit(f"check_max_drc.py: {exc}")
