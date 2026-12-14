#!/usr/bin/env python3
"""benches/extraction.json -> the `klt pex` arguments of one single-top extraction.

run_pex.sh (extract, and probe or delta on a pin leg), t24_reference_probe.py and
column_rail_probe.py each extract drawn cells one `--top` at a time, with the same
arguments. This is the one translation of the manifest into that command line, so a
change to pin or label handling is made once; the launcher, the request, the output
paths, the timeouts and the record stay with each caller. The multi-top link
contract is not here: run_pex.sh keeps it (extract_args_link), one --top per drawn
cell behind one --pins set and no --tie-declared-pins.

    layout(ex)             the stream the manifest names, relative to layout/pex/
    options(ex, top)       what follows the stream for one top: --deck, --pdk, --top,
                          one --label-layer per role, --pins in the manifest's order,
                          --tie-declared-pins and --rename-declared-pins
    single_top(ex, top)    both, the stream first: `klt pex`'s whole argument list
                          for one top, as the two probes pass it

The first two for run_pex.sh, one argument per line (the request it hands `klt pex`
goes after the stream):

    python3 -I layout/pex/extraction_args.py layout
    python3 -I layout/pex/extraction_args.py options <top>
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "benches/extraction.json"


def layout(ex: dict) -> Path:
    return HERE / ex["layout"]


def options(ex: dict, top: str) -> list:
    return ["--deck", ex["deck"], "--pdk", ex["pdk"], "--top", top,
            *(f"--label-layer={role}={layer}/{datatype}"
              for role, (layer, datatype) in ex["label_layers"].items()),
            "--pins", ",".join(ex["tops"][top]["pins"]),
            "--tie-declared-pins", "--rename-declared-pins"]


def single_top(ex: dict, top: str) -> list:
    return [str(layout(ex)), *options(ex, top)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=("layout", "options"))
    ap.add_argument("top", nargs="?", help="the drawn cell `options` names")
    a = ap.parse_args(argv)
    if (a.what == "options") != (a.top is not None):
        ap.error("layout takes no top, and options takes one")
    ex = json.loads(MANIFEST.read_text())
    args = [str(layout(ex))] if a.what == "layout" else options(ex, a.top)
    print("\n".join(args))
    return 0


if __name__ == "__main__":
    sys.exit(main())
