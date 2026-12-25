#!/usr/bin/env python3
"""benches/extraction.json -> the `klt pex` arguments of one extraction.

run_pex.sh (extract, and probe or delta on any leg), t24_reference_probe.py and
column_rail_probe.py extract drawn cells with the same arguments. This is the one
translation of the manifest into that command line, so a change to deck, PDK, pin
or label handling is made once; the launcher, the request, the output paths, the
timeouts and the record stay with each caller.

    layout(ex)             the stream the manifest names, relative to layout/pex/
    options(ex, top)       a single top, what follows the stream: --deck, --pdk,
                           --top, one --label-layer per role, --pins in the
                           manifest's order, --tie-declared-pins and
                           --rename-declared-pins
    single_top(ex, top)    both, the stream first: `klt pex`'s whole argument list
                           for one top, as the two probes pass it
    link_options(ex, leg)  a multi-top link leg, what follows the stream: --deck,
                           --pdk, one --label-layer per role, the one --pins set
                           every drawn cell of the leg shares, --rename-declared-pins,
                           then one --top per drawn cell in the manifest's order.
                           No --tie-declared-pins: single-top by construction

What run_pex.sh reads off its command line, one argument per line (the request
it hands `klt pex` goes after the stream):

    python3 -I layout/pex/extraction_args.py layout
    python3 -I layout/pex/extraction_args.py options <top>
    python3 -I layout/pex/extraction_args.py link <leg>
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "benches/extraction.json"


def layout(ex: dict) -> Path:
    return HERE / ex["layout"]


def deck_and_pdk(ex: dict) -> list:
    return ["--deck", ex["deck"], "--pdk", ex["pdk"]]


def label_layers(ex: dict) -> list:
    return [f"--label-layer={role}={layer}/{datatype}"
            for role, (layer, datatype) in ex["label_layers"].items()]


def options(ex: dict, top: str) -> list:
    return [*deck_and_pdk(ex), "--top", top, *label_layers(ex),
            "--pins", ",".join(ex["tops"][top]["pins"]),
            "--tie-declared-pins", "--rename-declared-pins"]


def link_options(ex: dict, leg: str) -> list:
    link = ex["links"][leg]
    return [*deck_and_pdk(ex), *label_layers(ex), "--pins", ",".join(link["pins"]),
            "--rename-declared-pins",
            *(arg for top in link["tops"] for arg in ("--top", top))]


def single_top(ex: dict, top: str) -> list:
    return [str(layout(ex)), *options(ex, top)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=("layout", "options", "link"))
    ap.add_argument("name", nargs="?", help="the drawn cell `options` names, or the link leg `link` names")
    a = ap.parse_args(argv)
    if (a.what == "layout") != (a.name is None):
        ap.error("layout takes no name, and options and link take one")
    ex = json.loads(MANIFEST.read_text())
    if a.what == "layout":
        args = [str(layout(ex))]
    else:
        args = link_options(ex, a.name) if a.what == "link" else options(ex, a.name)
    print("\n".join(args))
    return 0


if __name__ == "__main__":
    sys.exit(main())
