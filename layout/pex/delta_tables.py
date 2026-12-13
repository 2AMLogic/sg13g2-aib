#!/usr/bin/env python3
"""Write (or --check) the result tables `layout/pex/README.md` carries for a delta record.

The README's "Results" section states every (corner, measurement) pair of the delta
record it cites: one summary row per measurement and four per-corner tables. All of
it is derived here from the record's own `delta[]` and from the request the record
keeps beside it (limits, units, corner order), so the prose cannot drift from the
evidence it cites: a hand edit to a table, or a README that names a record whose
block is missing, is a `--check` failure rather than a quiet misstatement.

The script owns only the lines between two README markers,
`<!-- delta-tables:layout/pex/records/<UTC> -->` and `<!-- /delta-tables -->`,
which are written by hand once per cited record. Everything around them is prose.

From the repo root:
    python3 -I layout/pex/delta_tables.py layout/pex/records/<UTC>          # rewrite the block
    python3 -I layout/pex/delta_tables.py layout/pex/records/<UTC> --check  # exit 1 if stale
    python3 -I layout/pex/delta_tables.py layout/pex/records/<UTC> --print  # tables on stdout
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
README = HERE / "README.md"
BEGIN = "<!-- delta-tables:{} -->"
END = "<!-- /delta-tables -->"
ROWS = ("T-06", "T-07", "T-08", "T-11", "T-24", "T-28", "")
LEG_LABEL = {"aib_io_tx": "TX leg", "aib_io_rx": "RX leg"}
BIAS = (("cap_0", "pad at 0"), ("cap_5", "pad at VDDIO/2"), ("cap_10", "pad at VDDIO"))
LK = (("lk_0", "pad at 0"), ("lk_5", "pad at VDDIO/2"), ("lk_10", "pad at VDDIO"))

CORNER_TABLES = (
    ("Drive levels and output resistance (T-06, T-08; TX leg)",
     (("VOH droop, unloaded", "aib_io_tx", "drv_nl.t06_voh_droop_v"),
      ("VOL, unloaded", "aib_io_tx", "drv_nl.t06_vol_v"),
      ("VOH droop at 1 mA", "aib_io_tx", "drv_ld.t06_voh_droop_v"),
      ("VOL at 1 mA", "aib_io_tx", "drv_ld.t06_vol_v"),
      ("Output resistance, pull-up", "aib_io_tx", "drv_ld.t08_rout_up_ohm"),
      ("Output resistance, pull-down", "aib_io_tx", "drv_ld.t08_rout_dn_ohm"))),
    ("Pin leakage, both legs (T-07), and the weak pulls (T-28; TX leg)",
     tuple((f"TX {label}", "aib_io_tx", f"{step}.t07_t28_ipin_a") for step, label in LK)
     + tuple((f"RX {label}", "aib_io_rx", f"{step}.t07_t28_ipin_a") for step, label in LK)
     + (("Weak pull-up", "aib_io_tx", "pu_on.t28_rpu_ohm"),
        ("Weak pull-down", "aib_io_tx", "pd_on.t28_rpd_ohm"))),
    ("Pad plus ESD capacitance, both legs (T-24)",
     tuple((f"TX {label}", "aib_io_tx", f"{step}.t24_cpin_ff") for step, label in BIAS)
     + tuple((f"RX {label}", "aib_io_rx", f"{step}.t24_cpin_ff") for step, label in BIAS)),
    ("Receiver input thresholds (T-11; RX leg)",
     (("Threshold, rising", "aib_io_rx", "rx_up.vth_up"),
      ("Threshold, falling", "aib_io_rx", "rx_dn.vth_dn"),
      ("VDDIO at the crossing", "aib_io_rx", "rx_up.vddio_v"),
      ("Hysteresis", "aib_io_rx", "t11_hyst_mv"))),
)

LEGEND = ("Each cell is `schematic → extracted (delta %)` and **bold** marks a side that "
          "misses its own limit. `delta %` is `klt pex`'s `100 (extracted − schematic) / "
          "|schematic|`, so it is noise where the schematic value is near zero (leakage at "
          "pA levels, the µV hysteresis). The complete rows, limits and per-side statuses "
          "are in the reports' `delta[]`; the TX pin's T-24 is supplementary to the receiver "
          "pin's.")


def num(v) -> str:
    """Five significant digits, in the exponent spelling a reader expects (1e-12, not 1e-012)."""
    if v is None:
        return "—"
    return f"{v:.5g}".replace("e-0", "e-").replace("e+0", "e+")


def row_of(measurement: str) -> str:
    """The spec row a measurement grades (`t24_cpin_ff` -> `T-24`); "" for an observation."""
    m = re.match(r"t(\d\d)_", measurement)
    return f"T-{m.group(1)}" if m else ""


def key_of(spec_row: str) -> tuple:
    """`(step, measurement)` of a `delta[]` `spec_row` (`lk_0.t07_t28_ipin_a`, `t11_hyst_mv`)."""
    step, _, meas = spec_row.partition(".")
    return (step, meas) if meas else ("", step)


def load(record: Path) -> dict:
    """`{top: {"report": ..., "limits": {(step, name): measurement}}}` of one delta record."""
    meta = json.loads((record / "record.json").read_text())
    if meta.get("mode") != "delta":
        raise SystemExit(f"{record}: mode is {meta.get('mode')!r}, not a delta record")
    legs = {}
    for name in meta["reports"]:
        top = name.split(".")[0]
        request = json.loads((record / f"request_dc_static_{top}.json").read_text())
        limits = {(s["name"], m["name"]): m
                  for s in request["analysis_steps"] for m in s["measurements"]}
        limits.update({("", m["name"]): m for m in request.get("measurements") or []})
        legs[top] = {"report": json.loads((record / name).read_text()), "limits": limits}
    return legs


def _limit_text(m: dict) -> str:
    lim = m.get("limits")
    if not lim:
        return "—"
    unit = f" {m['unit']}" if m.get("unit") else ""
    if lim.get("min") is not None and lim.get("max") is not None:
        return f"{num(lim['min'])} – {num(lim['max'])}{unit}"
    bound = lim["max"] if lim.get("max") is not None else lim["min"]
    return f"{'≤' if lim.get('max') is not None else '≥'} {num(bound)}{unit}"


def _binding(rows: list, m: dict) -> dict:
    """The delta row whose extracted value sits closest to its limit."""
    lim = m.get("limits")
    if not lim:
        return {}

    def margin(d: dict) -> float:
        gaps = [lim["max"] - d["extracted_value"]] if lim.get("max") is not None else []
        if lim.get("min") is not None:
            gaps.append(d["extracted_value"] - lim["min"])
        return min(gaps)

    return min(rows, key=margin)


def _cell(d: dict) -> str:
    """`schematic → extracted (delta %)`, a side that misses its own limit in bold."""
    s, e = num(d["schematic_value"]), num(d["extracted_value"])
    if d["schematic_status"] == "fail":
        s = f"**{s}**"
    if d["extracted_status"] == "fail":
        e = f"**{e}**"
    return f"{s} → {e} ({d['delta_pct'] or 0:+g})"


def _summary(leg: dict) -> list:
    by = {}
    for d in leg["report"]["delta"]:
        by.setdefault(key_of(d["spec_row"]), []).append(d)
    order = {k: i for i, k in enumerate(leg["limits"])}
    out = ["| Row | Measurement | Limit | Pass | Fail | Error | Schematic min … max | "
           "Extracted min … max | Δ min … max | Binding corner (extracted) |",
           "|---|---|---|---:|---:|---:|---|---|---|---|"]
    for key in sorted(by, key=lambda k: (ROWS.index(row_of(k[1])), order.get(k, 0))):
        rows, m = by[key], leg["limits"][key]
        sch = [d["schematic_value"] for d in rows]
        ext = [d["extracted_value"] for d in rows]
        pct = [d["delta_pct"] or 0.0 for d in rows]
        b = _binding(rows, m)
        bind = "—"
        if b:
            v = num(b["extracted_value"])
            if b["extracted_status"] == "fail":
                v = f"**{v}**"
            unit = f" {m['unit']}" if m.get("unit") else ""
            bind = f"{b['corner_id']} ({v}{unit})"
        out.append(f"| {row_of(key[1]) or '—'} | `{'.'.join(x for x in key if x)}` | "
                   f"{_limit_text(m)} | {sum(d['status'] == 'pass' for d in rows)} | "
                   f"{sum(d['status'] == 'fail' for d in rows)} | "
                   f"{sum(d['status'] == 'error' for d in rows)} | "
                   f"{num(min(sch))} … {num(max(sch))} | {num(min(ext))} … {num(max(ext))} | "
                   f"{min(pct):+g} … {max(pct):+g} | {bind} |")
    return out


def _corner_table(title: str, columns: tuple, legs: dict, corners: list) -> list:
    def unit_of(top: str, spec_row: str) -> str:
        return legs[top]["limits"][key_of(spec_row)]["unit"]

    lookup = {(top, d["spec_row"], d["corner_id"]): d
              for top, leg in legs.items() for d in leg["report"]["delta"]}
    head = [f"{label} ({unit_of(top, spec_row)})" for label, top, spec_row in columns]
    out = [f"### {title}", "", "| Corner | " + " | ".join(head) + " |",
           "|---|" + "---|" * len(columns)]
    for c in corners:
        cells = [_cell(lookup[(top, spec_row, c)]) for _, top, spec_row in columns]
        out.append(f"| `{c}` | " + " | ".join(cells) + " |")
    return out


def tables(record: Path, legs: dict = None) -> list:
    """The README block for `record` as a list of lines (between the two markers)."""
    legs = legs or load(record)
    meta = json.loads((record / "record.json").read_text())
    rel = record.resolve().relative_to(ROOT).as_posix()
    corners = []
    for d in next(iter(legs.values()))["report"]["delta"]:
        if d["corner_id"] not in corners:
            corners.append(d["corner_id"])
    tops = [t for t in LEG_LABEL if t in legs]
    out = [f"Source: `{rel}/` ({', '.join(f'`{t}.pex.report.json`' for t in tops)}), klt "
           f"{meta['klt_version']}, input `{meta['layout_sha256'][:8]}…`. Derived from the "
           f"record's `delta[]` by `python3 -I layout/pex/delta_tables.py {rel}`; CI fails "
           "when this block differs from what that prints.", ""]
    for top in tops:
        report = legs[top]["report"]
        out += [f"### {LEG_LABEL[top]} (`{top}`) summary", "",
                f"{len(report['delta'])} delta rows over {report['corner_count']} corners: "
                f"{report['passed']} pass, {report['failed']} fail, {report['errored']} error "
                f"on the extracted side; `schematic_failed` is {report['schematic_failed']}.", ""]
        out += _summary(legs[top])
        out.append("")
    for title, columns in CORNER_TABLES:
        out += _corner_table(title, columns, legs, corners)
        out.append("")
    out += [LEGEND]
    return out


def block_span(text: str, rel: str):
    """`(first, last)` line indexes of the README's `{rel}` block, or None when it is absent."""
    lines = text.split("\n")
    starts = [i for i, ln in enumerate(lines) if ln.strip() == BEGIN.format(rel)]
    if len(starts) != 1:
        return None
    end = next((i for i in range(starts[0] + 1, len(lines)) if lines[i].strip() == END), None)
    return (starts[0], end) if end is not None else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("record",
                    help="a layout/pex/records/<UTC> directory written by `run_pex.sh delta`")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true",
                      help="exit 1 if the README block is stale, writing nothing")
    mode.add_argument("--print", action="store_true", dest="show",
                      help="print the tables instead of rewriting the README block")
    a = ap.parse_args(argv)
    record = Path(a.record)
    want = tables(record)
    if a.show:
        print("\n".join(want))
        return 0
    rel = record.resolve().relative_to(ROOT).as_posix()
    lines = README.read_text().split("\n")
    span = block_span("\n".join(lines), rel)
    if span is None:
        print(f"STALE: layout/pex/README.md has no `{BEGIN.format(rel)}` ... `{END}` block",
              file=sys.stderr)
        return 1
    first, last = span
    got = lines[first + 1:last]
    if got == want:
        return 0
    if not a.check:
        README.write_text("\n".join(lines[:first + 1] + want + lines[last:]))
        return 0
    n = next((i for i in range(min(len(got), len(want))) if got[i] != want[i]),
             min(len(got), len(want)))
    print(f"STALE: layout/pex/README.md block for {rel} differs at block line {n + 1}: "
          f"{got[n] if n < len(got) else '<none>'!r} != {want[n] if n < len(want) else '<none>'!r}",
          file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
