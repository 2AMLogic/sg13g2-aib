#!/usr/bin/env python3
"""Produce the item 5 and item 7 / digital evidence envelopes with the pinned klt.

Run from the repo root with plain python3 (needs uv, iverilog, openroad, and
PDK_ROOT pointing at an ihp-sg13g2 install for the STA half):

    python3 verification/klt/run_evidence.py

Writes signoff/attest/item5-digital/{fv_*.json,sta_*.json} and, with PDK_ROOT set,
signoff/attest/item7-digital/ (the post-route runs, see item7() below). Every envelope is the
verbatim `klt ... --format json` stdout, except that the three scratch paths in a
functional-verification `environment` block (results_xml, test_log, build_log) are
reduced to their file names: klt emits them absolute, and an absolute host path does
not belong in committed evidence. `klt signoff` reads none of them.

Exit codes of the klt runs are checked against what each request is for: the
positive runs and STA must exit 0; the negative controls must exit exactly 3
(the suite ran and a test failed), never 1 (did not run).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PIN = (ROOT / "signoff" / "KLT_VERSION").read_text().strip()
OUT = ROOT / "signoff" / "attest" / "item5-digital"
SYNTH = "design/synth/aib_channel_dir"
FV = [  # (request stem, expected klt exit code)
    ("shift_redundancy", 0), ("datapath_n20", 0), ("datapath_n8", 0),
    ("neg_shift_edge", 3), ("neg_extra_stage", 3),
]
STA = ["clk", "rx_clk"]
# The DR-0024 point 3 path (#247): tx_d0/tx_d1 -> tx_remap -> slice input register, on
# the routed DEF + SPEF at `input_delay_ns: 0`, so the slack is the budget left to the
# upstream driver. The negative control is the same request without `input_delay_ns`:
# the path must come back unconstrained (`port_paths.*.setup.status: no_paths`), which
# is what proves the recorded slack is this path's and not a register-to-register number.
STA_INPUT = ["clk_input", "clk_input_neg"]

# Item 7 / digital: the post-route functional run. The routed netlist and SDF are
# pinned by hash; a P&R re-run that changes either must be re-cited deliberately.
PNR = ROOT / "layout" / "pnr" / ".klt" / "place-and-route"
OUT7 = ROOT / "signoff" / "attest" / "item7-digital"
PNR_SHA256 = {
    "aib_channel_dir.v": "155b7d20ec700b528cb1f8677df4afadb2b9680ae520c76a2037c39587f422ce",
    "aib_channel_dir_route.sdf": "53680a69021e7498bf1b173ea02a988a02361cd0ff23193d9ef20723628be1d8",
}
FV7 = [("post_route", 0), ("neg_post_route_timing", 3)]  # (request stem, expected exit)
NEG_INSTANCE = r"u_datapath\/g_wire\[0\]\.u_tx\/_3_"  # the mux driving tx_wire[0]
NEG_DELAY_NS = "12.000"  # longer than the 10 ns test period
# Bit-selected input ports of the routed netlist that the post-route bench ties off
# (tx_pos = rx_pos = 0, the no-fault map) instead of exposing as bench ports. klt's
# own zero-delay drop for INTERCONNECT entries sourced from a bit-selected input port
# (its `zero_delay_bus_port_source_interconnect` class) keys on the ports of
# `hdl_toplevel`, the bench, so it never sees these and refuses the run on their
# "Could not find intermodpath!" (2AMLogic/klayout-tools#8380: the set should come from the
# SDF's root celltype). The same rule is applied here for exactly these two ports:
# every delay triple must be zero, so the entry models no delay at any corner and
# dropping it cannot change simulated timing; a non-zero entry is left in place and
# still fails loudly, as in klt.
TIED_BUS_INPUTS = ("tx_pos", "rx_pos")
_TIED_INTERCONNECT_RE = re.compile(
    r"^[ \t]*\(INTERCONNECT (?:(?:" + "|".join(TIED_BUS_INPUTS) + r"))\[\d+\] \S+ "
    r"\(0\.000:0\.000:0\.000\)\)[ \t]*\n",
    re.M,
)


def drop_tied_bus_input_interconnects(text: str) -> tuple[str, int]:
    """Remove the zero-delay INTERCONNECT entries sourced from TIED_BUS_INPUTS bits.

    Returns ``(text with those entries removed, how many were removed)``. The count
    is reported by item7() so the drop is on the record; klt's envelope cannot carry
    it, because klt never sees the entries.
    """
    text, count = _TIED_INTERCONNECT_RE.subn("", text)
    return text, count


def klt(spec: str, *args: str) -> subprocess.CompletedProcess:
    cmd = ["uvx", "--from", f"klayout-tools{spec}=={PIN}", "klt", *args, "--format", "json"]
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)


def scope_sdf(text: str, mutate: bool) -> tuple[str, int]:
    """Re-scope the routed SDF from the netlist top to its instance `dut` in the bench.

    The SDF is written against `aib_channel_dir` as the root; the bench instantiates it
    as `tb_channel_dir_postroute.dut`, which is where klt's $sdf_annotate scope points.
    Two mechanical edits: every (INSTANCE ...) is prefixed with `dut`, and the
    zero-delay INTERCONNECT entries from the bench-tied TIED_BUS_INPUTS bits are
    dropped (drop_tied_bus_input_interconnects). With `mutate`, one arc is also
    inflated (the negative control): every delay of NEG_INSTANCE's cell becomes
    NEG_DELAY_NS. Returns ``(text, dropped entry count)``.
    """
    text = re.sub(r"\(INSTANCE\s*\)", "(INSTANCE dut)", text)
    text = re.sub(r"\(INSTANCE (?!dut\))(\S+)\)", lambda m: f"(INSTANCE dut.{m.group(1)})", text)
    text, dropped = drop_tied_bus_input_interconnects(text)
    if mutate:
        cell = re.compile(r"\(INSTANCE dut\." + re.escape(NEG_INSTANCE) + r"\)\n  \(DELAY.*?\n  \)\n", re.S)
        m = cell.search(text)
        assert m, "negative-control cell not found in the SDF"
        flat = re.sub(r"\(\d+\.\d+:\d+\.\d+:\d+\.\d+\)",
                      f"({NEG_DELAY_NS}:{NEG_DELAY_NS}:{NEG_DELAY_NS})", m.group(0))
        text = text[:m.start()] + flat + text[m.end():]
    return text, dropped


def basename(field) -> object:
    """Reduce one scratch-path field to its file name.

    klt emits these as absolute strings when `-o` is inside the repo, or as a
    `{path, scope}` object whose `path` is already null for an external `-o`
    (an object is left as klt wrote it: it carries no host path to reduce).
    """
    if isinstance(field, str):
        return Path(field).name
    if isinstance(field, dict) and isinstance(field.get("path"), str):
        field["path"] = Path(field["path"]).name
    return field


def item7() -> int:
    """Run the suite on the routed netlist with the routed SDF annotated (positive + control)."""
    for name, want in PNR_SHA256.items():
        got = hashlib.sha256((PNR / name).read_bytes()).hexdigest()
        if got != want:
            print(f"item7: {name} sha256 {got} != pinned {want}; re-cite deliberately", file=sys.stderr)
            return 1
    OUT7.mkdir(parents=True, exist_ok=True)
    raw = (PNR / "aib_channel_dir_route.sdf").read_text()
    sdf = {"@SDF@": OUT7 / "aib_channel_dir_route.tb.sdf",
           "@SDF_NEG@": OUT7 / "aib_channel_dir_route.tb.neg_timing.sdf"}
    pos, dropped = scope_sdf(raw, False)
    neg, _ = scope_sdf(raw, True)
    assert dropped, "TIED_BUS_INPUTS matched no zero-delay INTERCONNECT entry; the rule is stale"
    print(f"item7: dropped {dropped} zero-delay INTERCONNECT entries from "
          f"{'/'.join(TIED_BUS_INPUTS)} bits (bench-tied; see scope_sdf)")
    sdf["@SDF@"].write_text(pos)
    sdf["@SDF_NEG@"].write_text(neg)
    pdk = os.environ["PDK_ROOT"]
    bad = 0
    for stem, want in FV7:
        req = json.loads((ROOT / "verification" / "klt" / f"{stem}.json").read_text()
                         .replace("@PDK_ROOT@", pdk)
                         .replace("@SDF@", str(sdf["@SDF@"])).replace("@SDF_NEG@", str(sdf["@SDF_NEG@"])))
        kdir = ROOT / "verification" / "klt"
        req["sources"] = [s if os.path.isabs(s) else str((kdir / s).resolve()) for s in req["sources"]]
        req["testbench"]["search_path"] = str((kdir / req["testbench"]["search_path"]).resolve())
        with tempfile.TemporaryDirectory() as scratch:
            rp = Path(scratch) / f"{stem}.json"
            rp.write_text(json.dumps(req))
            p = klt("[functional-verification]", "functional-verification", str(rp), "-o", scratch)
            doc = json.loads(p.stdout)
        for k in ("results_xml", "test_log", "build_log"):
            doc["environment"][k] = basename(doc["environment"][k])
        doc["environment"]["sdf"]["file"] = basename(doc["environment"]["sdf"]["file"])
        text = json.dumps(doc, indent=2) + "\n"
        assert str(ROOT) not in text and pdk not in text, "absolute host path left in envelope"
        (OUT7 / f"fv_{stem}.json").write_text(text)
        ok = p.returncode == want
        bad += not ok
        print(f"fv7 {stem}: klt exit {p.returncode} (want {want}) status={doc['status']} "
              f"{doc['passed_count']}/{doc['test_count']} {'ok' if ok else 'UNEXPECTED'}")
    return 1 if bad else 0


def sta() -> int:
    """The item 5 `sta` envelopes: the two netlist-estimate runs and the post-route
    input-path pair (DR-0024 point 3, #247)."""
    bad = 0
    for clk in STA:
        p = klt("", "sta", f"{SYNTH}.sta_{clk}.json", "--pdk", "ihp-sg13g2")
        (OUT / f"sta_{clk}.json").write_text(p.stdout if p.stdout.endswith("\n") else p.stdout + "\n")
        doc = json.loads(p.stdout)
        ok = p.returncode == 0
        bad += not ok
        for c in doc["corners"]:
            print(f"sta {clk} {c['corner']}: {c['timing_status']} setup {c['worst_slack_ns']} "
                  f"hold {c['worst_hold_slack_ns']} {'ok' if ok else 'UNEXPECTED'}")
    for stem in STA_INPUT:
        p = klt("", "sta", f"{SYNTH}.sta_{stem}.json", "--pdk", "ihp-sg13g2")
        (OUT / f"sta_{stem}.json").write_text(p.stdout if p.stdout.endswith("\n") else p.stdout + "\n")
        doc = json.loads(p.stdout)
        neg = stem.endswith("_neg")
        ok = p.returncode == 0 and all(c["timing_status"] == "constrained" for c in doc["corners"])
        for c in doc["corners"]:
            paths = c["port_paths"].values()
            constrained = sum(1 for v in paths if v["setup"]["status"] == "ok")
            if neg:
                # The control must show every reported input port unconstrained.
                ok &= constrained == 0
            else:
                ok &= constrained == len(c["port_paths"])
            worst_setup = min((v["setup"]["slack_ns"] for v in paths if v["setup"]["status"] == "ok"), default=None)
            worst_hold = min((v["hold"]["slack_ns"] for v in paths if v["hold"]["status"] == "ok"), default=None)
            unconst = c["constraint_completeness"]["unconstrained_endpoints"]["count"]
            print(f"sta {stem} {c['corner']}: unconstrained_endpoints {unconst}, input ports "
                  f"constrained {constrained}/{len(c['port_paths'])}, input-path setup {worst_setup} "
                  f"hold {worst_hold} {'ok' if ok else 'UNEXPECTED'}")
        bad += not ok
    return 1 if bad else 0


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    bad = 0
    for stem, want in FV:
        with tempfile.TemporaryDirectory() as scratch:
            p = klt("[functional-verification]", "functional-verification",
                    f"verification/klt/{stem}.json", "-o", scratch)
            doc = json.loads(p.stdout)
        for k in ("results_xml", "test_log", "build_log"):
            doc["environment"][k] = basename(doc["environment"][k])
        (OUT / f"fv_{stem}.json").write_text(json.dumps(doc, indent=2) + "\n")
        ok = p.returncode == want
        bad += not ok
        print(f"fv  {stem}: klt exit {p.returncode} (want {want}) status={doc['status']} "
              f"{doc['passed_count']}/{doc['test_count']} {'ok' if ok else 'UNEXPECTED'}")
    if not os.environ.get("PDK_ROOT"):
        print("PDK_ROOT is not set; STA skipped", file=sys.stderr)
        return 2
    s, i = sta(), item7()
    return 1 if (bad or s or i) else 0


if __name__ == "__main__":
    sys.exit(main())
