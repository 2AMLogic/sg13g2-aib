#!/usr/bin/env python3
"""Replay the SG13G2 bond-pad regression on the column. Print marker counts as JSON."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter

import klayout.db as db


MAX_RULES = ("Slt.c.M3", "Slt.c.M4", "Slt.c.M5", "Slt.c.TM1", "Slt.c.TM2",
             "Pad.aR", "Pad.a1", "Pad.bR", "Pad.d", "Pad.dR", "Pad.d1R",
             "Pad.gR", "Pad.jR", "Pad.kR")
TABLE_RULES = ("Pas.a", "Pas.b", "Pas.c", "TV2.a", "TV2.b", "TV2.c", "TV2.d",
               "TM2.a", "TM2.b", "TM2.bR", "Pad.i", "Pad.m",
               "Pad.fR_M1", "Pad.fR_M2", "Pad.fR_M3", "Pad.fR_M4",
               "Pad.fR_M5", "Pad.fR_TM1", "Pad.fR_TM2")
TOP = "aib_io_column"


def run_deck(deck, stream, report, rules, switches=()):
    cmd = ["klayout", "-b", "-r", str(deck), "-rd", f"input={stream}",
           "-rd", f"report={report}", "-rd", f"topcell={TOP}", "-rd", "run_mode=flat"]
    for switch in switches:
        cmd.extend(["-rd", switch])
    subprocess.run(cmd, check=True, stdout=sys.stderr)
    tree = ET.parse(report)
    categories = {cat.text for cat in tree.findall("categories/category/name")}
    missing = set(rules) - categories
    if missing:
        raise ValueError(f"{deck.name} did not report {sorted(missing)}")
    counts = Counter(item.text.strip("'") for item in tree.findall("items/item/category"))
    return {"runset": deck.name, "runset_sha256": hashlib.sha256(deck.read_bytes()).hexdigest(),
            "total_markers": sum(counts.values()),
            "markers_by_rule": {rule: counts[rule] for rule in rules}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stream", type=Path, nargs="?", default=Path("layout/aib_io_column.gds"))
    stream = parser.parse_args().stream.resolve()
    decks = Path(os.environ["PDK_ROOT"]) / "ihp-sg13g2/libs.tech/klayout/tech/drc"
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        maximum = run_deck(decks / "rule_decks/sg13g2_maximal.drc", stream,
                           scratch / "maximum.lyrdb", MAX_RULES)
        layout = db.Layout()
        layout.read(str(stream))
        top = layout.cell(TOP)
        bbox = top.bbox()
        # Pas.c operates inside an EdgeSeal. Exercise it without adding a die seal to the IP.
        ring = (db.Region(bbox.enlarged(round(40 / layout.dbu))) -
                db.Region(bbox.enlarged(round(30 / layout.dbu))))
        top.shapes(layout.layer(39, 0)).insert(ring)
        sealed = scratch / "sealed.gds"
        layout.write(str(sealed))
        tables = run_deck(decks / "ihp-sg13g2.drc", sealed, scratch / "sealed.lyrdb", TABLE_RULES,
                          ("tables=passiv topvia2 topmetal2 pad", "no_feol=true", "no_beol=true",
                           "no_offgrid=true", "no_angle=true", "no_pin=true", "no_forbidden=true"))
    print(json.dumps({"stream_sha256": hashlib.sha256(stream.read_bytes()).hexdigest(),
                      "klayout_version": subprocess.check_output(["klayout", "-v"], text=True).strip(),
                      "top": TOP, "maximum_on_shipped_stream": maximum,
                      "tables_with_test_ring": tables}, indent=2))
    # DR-0009 records the remaining Pad.d1R shortfall. A smaller count is an improvement.
    return int(tables["total_markers"] != 0 or any(
        count > (336 if rule == "Pad.d1R" else 0)
        for rule, count in maximum["markers_by_rule"].items()))


if __name__ == "__main__":
    sys.exit(main())
