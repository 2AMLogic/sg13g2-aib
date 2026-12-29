#!/usr/bin/env python3
"""Offline self-test for layout/pex: the invariants `klt pex` and item 7 need.

PDK-free, fleet-free, writes nothing. These are the properties that are easy to
break by editing a bench or the generator by hand, and that cost a whole pex run
to discover otherwise.

    python3 -I layout/pex/test_pex_benches.py
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import column_rail_probe as column  # noqa: E402
import delta_tables as dt  # noqa: E402
import extraction_args as args  # noqa: E402
import gen_pex_benches as g  # noqa: E402
import t24_reference_probe as probe  # noqa: E402

DELTA_RECORD = "20261213T160125Z"       # the pin legs' 45-corner delta campaign (#552 stream)
LINK_RECORD = "20261213T161444Z"        # the link legs' 45-corner delta campaign (#552 stream)
EXTRACT_RECORD = "20261123T093102Z"     # the four drawn cells, extraction only
PREV_DELTA_RECORD = "20261210T210852Z"  # the pin-leg campaign on the pre-#552 stream: history
PREV_LINK_RECORD = "20261213T064802Z"   # the link-leg campaign on the pre-#552 stream: history
TIED_PROBE_RECORD = "20261224T022845Z"  # the pin legs with the substrate tied, one corner (#551)
# The stream that probe measured and its extraction record. #609 moved the shipped stream
# afterwards, so the probe is held to these and not to the current GDS.
TIED_PROBE_GDS = "sha256:b5fe8a73b8caffde1533fafa50be36a67518431424c3d4e9f3f4fcbc767af829"
TIED_PROBE_EXTRACTION = "20261221T211917Z"

FAILURES = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"{'ok  ' if ok else 'FAIL'}  {name}" + (f" -- {detail}" if detail and not ok else ""))
    if not ok:
        FAILURES.append(name)


def _lvs_reference():
    """layout/lvs/gen_reference.py, loaded for its own flattener and device forms."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "lvs_gen_reference", ROOT / "layout/lvs/gen_reference.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _include_target(ln: str):
    parts = ln.split(";", 1)[0].strip().split(None, 1)
    if len(parts) != 2 or parts[0].lower() not in (".include", ".inc"):
        return None
    rest = parts[1].strip()
    if rest and rest[0] in "\"'":
        end = rest.find(rest[0], 1)
        return rest[1:end] if end > 1 else None
    return rest.split()[0] if rest else None


def _source_cards_and_includes(text: str) -> tuple[list[str], list[str]]:
    """Collect top-level V/B cards with their verbatim continuation lines."""
    sources, includes = [], []
    depth = 0
    source_lines = None
    for line in text.splitlines():
        content = line.lstrip()
        if not content or content.startswith(("*", "$", "//")):
            continue
        if content.startswith("+"):
            if source_lines is not None:
                source_lines.append(line)
            continue

        source_lines = None
        head = content.split(None, 1)[0].partition(";")[0].lower()
        if head == ".subckt":
            depth += 1
        elif head == ".ends":
            depth = max(depth - 1, 0)
        elif depth == 0:
            if head.startswith(("v", "b")):
                source_lines = [line]
                sources.append(source_lines)
            elif head in (".include", ".inc"):
                includes.append(line)
    return ["\n".join(lines) for lines in sources], includes


def _schematic_cards(path: Path) -> tuple:
    cards, unresolved, seen = [], [], set()
    root_dir = path.resolve().parent

    def walk(p: Path) -> None:
        resolved = p.resolve()
        if resolved in seen:
            return
        seen.add(resolved)
        sources, includes = _source_cards_and_includes(resolved.read_text())
        cards.extend(sources)
        for line in includes:
            inc = _include_target(line)
            if inc is None:
                unresolved.append(f"{resolved.name}: {line.strip()}")
                continue
            target = resolved.parent / inc
            if not target.is_file():
                target = root_dir / inc
            if target.is_file():
                walk(target)
            else:
                unresolved.append(f"{resolved.name}: {inc}")

    walk(path)
    return cards, unresolved


def _cards_carried(cards: list, bench: str, unresolved=()) -> tuple:
    if unresolved:
        return False, f"unresolved .include: {unresolved}"
    if not cards:
        return False, "no V*/B* cards found in schematic bench"
    generated, _ = _source_cards_and_includes(bench)
    missing = [card for card in cards if card not in generated]
    return not missing, f"missing: {missing}"


PROBE_SAMPLE = "CPAD PAD vsubs 90f\n" + probe.DC_TIE + "\n"


def _probe_sample(top: str) -> str:
    return f".SUBCKT {top} PAD\n" + PROBE_SAMPLE + f".ENDS {top}\n"


def _probe_controls(top: str) -> tuple:
    """The control blocks of every CASE x bias deck of leg `top`, and those decks."""
    decks = probe.cases(top, _probe_sample(top), probe.benches(top))
    controls = []
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        net = work / "net.cir"

        def fake_run(cmd, **_kwargs):
            lines = Path(cmd[-1]).read_text().splitlines()
            start = lines.index(".control")
            end = lines.index(".endc", start)
            controls.append(lines[start:end + 1])
            return subprocess.CompletedProcess(cmd, 0, "ctot = 1.0\ncpad = 0.5\n", "")

        with mock.patch.object(probe.subprocess, "run", side_effect=fake_run):
            for _name, _how, net_text, body, _nocap in decks:
                net.write_text(net_text)
                for vpf in probe.BIASES:
                    probe.simulate(work, net, body, top, vpf)
    return controls, decks


def main() -> int:
    # 1. The committed files are what the generator writes.
    for rel, text in g.files().items():
        p = HERE / rel
        check(f"fresh: {rel}", p.exists() and p.read_text() == text,
              "stale -- run python3 -I layout/pex/gen_pex_benches.py")

    for top in g.LEGS:
        bench = (HERE / f"benches/tb_dc_static_{top}.cir").read_text()
        dut = (HERE / f"benches/{top}.dut.spice").read_text()
        req = json.loads((HERE / f"benches/request_dc_static_{top}.json").read_text())

        # 2. Exactly one `.include`/`.inc` per bench body. More is a hard error in
        #    `klt pex` (it cannot tell which one is the DUT); none means there is
        #    no swap point for the extracted netlist.
        incs = [ln for ln in bench.splitlines()
                if ln.strip().lower().startswith((".include", ".inc "))]
        check(f"{top}: exactly one .include", len(incs) == 1, f"found {len(incs)}")

        # 3. ... and it names this top's DUT file, which is what pex re-points.
        check(f"{top}: .include names {top}.dut.spice",
              bool(incs) and f"{top}.dut.spice" in incs[0])

        # 4. The DUT's declared pins are the LVS reference's pins, in order --
        #    the pin list `--pins`/`--rename-declared-pins` reproduces on the
        #    extracted side. A difference here is pin_order/count_mismatch.
        ref = g.ref_pins(top)
        decl = next((ln.split()[2:] for ln in dut.splitlines()
                     if ln.lower().startswith(".subckt") and ln.split()[1] == top), None)
        check(f"{top}: DUT pin list == layout/lvs/{top}.ref.spice", decl == ref,
              f"{decl} != {ref}")
        check(f"{top}: extraction.json pins == DUT pins",
              json.loads((HERE / "benches/extraction.json").read_text())
              ["tops"][top]["pins"] == ref)

        # 5. The DUT is self-contained: a nested include would be a second file
        #    `klt pex` neither reads nor swaps.
        check(f"{top}: DUT has no .include of its own",
              not any(ln.strip().lower().startswith((".include", ".inc "))
                      for ln in dut.splitlines()))

        # 6. Every instance of the top in the bench passes as many nodes as the
        #    DUT declares pins. ngspice 42 silently mis-simulates a mismatch.
        for ln in bench.splitlines():
            t = ln.split()
            if t and t[0].upper().startswith("X") and t[-1] == top:
                check(f"{top}: {t[0]} passes {len(ref)} nodes",
                      len(t) - 2 == len(ref), f"{len(t) - 2} nodes for {len(ref)} pins")

        # 7. Measurement names are the item 5 set, so a row maps the same way
        #    here as it does under 5.analog, and every one is a name the row
        #    split knows about.
        names = [m["name"] for s in req["analysis_steps"] for m in s["measurements"]]
        names += [m["name"] for m in req.get("measurements", [])]
        item5 = {m["name"] for s in g.dc.DC_STEPS for m in s["measurements"]}
        item5 |= {m["name"] for m in g.dc.DC_TOP}
        check(f"{top}: measurement names are the item 5 set",
              set(names) <= item5, f"extra: {sorted(set(names) - item5)}")
        # The PEX legs meter a data pad only: none may carry a clock-pin reading.
        clock = {m["name"] for s in g.dc.clock_cap_steps() for m in s["measurements"]}
        check(f"{top}: no clock-pin measurement", not set(names) & clock,
              f"clock-pin names: {sorted(set(names) & clock)}")
        check(f"{top}: every measurement is declared in MEASUREMENT_NEEDS",
              all(n in g.MEASUREMENT_NEEDS for n in names))

        # 8. ... and this leg only carries measurements its bench can support.
        have = g.LEGS[top]["sources"]
        check(f"{top}: no measurement needs a source this bench lacks",
              all(g.MEASUREMENT_NEEDS[n] <= have for n in names),
              f"{[n for n in names if not g.MEASUREMENT_NEEDS[n] <= have]}")

        # 9. Every source a step alters is one the bench defines.
        defined = {ln.split()[0] for ln in bench.splitlines() if ln.strip()
                   and ln.split()[0][0].upper() in "VIBRCL"}
        for s in req["analysis_steps"]:
            missing = [k for k in s["alter"] if k.split(".")[0] not in defined]
            check(f"{top}: step {s['name']} alters only defined sources",
                  not missing, f"missing {missing}")

        # 9b. The substrate reference (#551). The extraction returns its ground
        #     capacitors through the SPICE-global `vsubs`, whose 1e12 ohm tie is
        #     a DC reference only, so a bench that holds it nowhere reads a pin
        #     capacitance that returns through its other instances' pads. A leg
        #     that reads T-24 holds it at bench VSS with exactly one card; no
        #     bench states another card on `vsubs`.
        ties = g.substrate_ties(bench)
        reads_t24 = "T-24" in g.LEGS[top]["rows"]
        check(f"{top}: at most one substrate tie, the canonical card",
              len(ties) <= 1 and set(ties) <= {g.SUBSTRATE_TIE}, str(ties))
        if reads_t24:
            check(f"{top}: the T-24 leg holds vsubs at bench VSS with exactly one card",
                  ties == [g.SUBSTRATE_TIE], str(ties))
        others = [ln for ln in bench.splitlines() if "vsubs" in ln.split()
                  and not ln.strip().startswith("*") and ln.strip() not in ties]
        check(f"{top}: vsubs is named by the substrate tie alone", not others, str(others))

        # 10. The corner grid is item 5's PVT-FULL, not a narrowed one: the
        #     committed request is the campaign, and run_pex.sh narrows a copy.
        c = req["corners"]
        n = len(c["process"]) * len(c["supply_v"]["vddio"]) * len(c["temperature_c"])
        check(f"{top}: PVT-FULL, 45 corners", n == 45, f"{n} corners")
        check(f"{top}: corner grid == item 5's", c == g.dc.corners())

        # 11. The batch backend and the fleet's mandatory capacity wait.
        check(f"{top}: backend batch", req.get("backend") == "batch")
        check(f"{top}: capacity_wait_s 600",
              (req.get("batch") or {}).get("capacity_wait_s") == 600)
        # A request with no `backend` field hits the dropped-osdi_preload defect
        # (README defect 1), so the field is load-bearing, not decoration.
        check(f"{top}: osdi_preload declared", bool(req["options"].get("osdi_preload")))

    # 11b. The link legs: both ends of a link in one multi-top run. One DUT
    #      declares every drawn cell; each family has one bench and one request.
    dut = (HERE / "benches" / g.LINK_DUT).read_text()
    ex = json.loads((HERE / "benches/extraction.json").read_text())
    declared = {ln.split()[1].lower(): ln.split()[2:] for ln in dut.splitlines()
                if ln.lower().startswith(".subckt")}
    cells = {t.lower() for t in g.EXTRACT_TOPS}
    item1 = {n.lower() for t in g.EXTRACT_TOPS for n in g.TOPS[t]["sources"]}
    check("link.dut.spice declares every extracted cell and only the item 1 cells beside them",
          cells | item1 == set(declared) and len(declared) == sum(
              ln.lower().startswith(".subckt") for ln in dut.splitlines()), sorted(declared))
    check("link.dut.spice has no .include of its own",
          not any(ln.strip().lower().startswith((".include", ".inc "))
                  for ln in dut.splitlines()))
    shared = ex["links"]["channel_eye"]["pins"]
    for top in g.EXTRACT_TOPS:
        ref = g.ref_pins(top)
        check(f"link.dut.spice: {top} declares the LVS reference's pins, in order",
              declared.get(top.lower()) == ref, f"{declared.get(top.lower())} != {ref}")
        check(f"the one --pins set keeps {top}'s reference order",
              [p for p in shared if p in ref] == ref, shared)
    # ... and each cell is the circuit its LVS reference compares the layout
    # against, wiring included: flattened with layout/lvs/gen_reference.py's own
    # flattener under the reference's instance labels, it reproduces the
    # reference's device cards line for line.
    gr = _lvs_reference()
    subs = gr.load()

    def flattened(top: str, text: str) -> list:
        block, inside = [], False
        for ln in text.splitlines():
            t = ln.split()
            if t and t[0].lower() == ".subckt" and t[1].lower() == top.lower():
                inside = True
            elif inside and t and t[0].lower() == ".ends":
                break
            elif inside and t and t[0].upper().startswith("X"):
                block += [ln for card in gr.flatten(subs, t[-1], t[1:-1], t[0][1:] + "/")
                          for ln in card.splitlines()]
        return block

    def reference(top: str) -> list:
        block, inside = [], False
        for ln in (ROOT / "layout/lvs" / f"{top}.ref.spice").read_text().splitlines():
            t = ln.split()
            if t and t[0].upper() == ".SUBCKT":
                inside = True
            elif inside and t and t[0].upper() == ".ENDS":
                break
            elif inside and t and not ln.startswith("*"):
                block.append(ln)
        return block

    for top in g.EXTRACT_TOPS:
        check(f"link.dut.spice: flattened, {top} is its LVS reference's circuit",
              flattened(top, dut) == reference(top),
              "the drawn cell's assembly differs from layout/lvs/gen_reference.py's")
    for top in g.LEGS:
        check(f"{top}.dut.spice: flattened, {top} is its LVS reference's circuit",
              flattened(top, (HERE / f"benches/{top}.dut.spice").read_text()) == reference(top))

    for name, spec in g.LINKS.items():
        bench = (HERE / f"benches/tb_link_{name}.cir").read_text()
        req = json.loads((HERE / f"benches/request_link_{name}.json").read_text())
        incs = [ln for ln in bench.splitlines()
                if ln.strip().lower().startswith((".include", ".inc "))]
        check(f"{name}: exactly one .include", len(incs) == 1, f"found {len(incs)}")
        check(f"{name}: .include names {g.LINK_DUT}", bool(incs) and g.LINK_DUT in incs[0])
        used = {ln.split()[-1].lower() for ln in bench.splitlines()
                if ln.split() and ln.split()[0].upper().startswith("X")}
        check(f"{name}: every extracted cell is instantiated", cells <= used, sorted(cells - used))
        check(f"{name}: the leg extracts every drawn cell behind the shared --pins",
              ex["links"][name]["tops"] == g.EXTRACT_TOPS and ex["links"][name]["pins"] == shared)
        for ln in bench.splitlines():
            t = ln.split()
            if t and t[0].upper().startswith("X") and t[-1].lower() in declared:
                check(f"{name}: {t[0]} passes {len(declared[t[-1].lower()])} nodes",
                      len(t) - 2 == len(declared[t[-1].lower()]),
                      f"{len(t) - 2} nodes for {len(declared[t[-1].lower()])} pins")
        # The channel is the declared model, inlined, and the family's request
        # is its own builder's: nothing under sim/ or spec/ is restated here.
        for rel in g.CHANNEL_MODEL:
            check(f"{name}: {rel} is inlined verbatim", (ROOT / rel).read_text() in bench)
        check(f"{name}: the schematic bench's channel .param is carried",
              g._channel_param(spec["bench"]).strip() in bench.splitlines())
        base = spec["builder"]()
        for key in ("models", "corners", "analysis", "measurements", "stimulus"):
            if key in base:
                check(f"{name}: request {key} is {spec['family']}'s own", req.get(key) == base[key])
        check(f"{name}: osdi_preload is the family's own",
              req["options"]["osdi_preload"] == base["options"]["osdi_preload"])
        cards, unresolved = _schematic_cards(ROOT / spec["bench"])
        ok, detail = _cards_carried(cards, bench, unresolved)
        check(f"{name}: every supply, driver and probe of the schematic bench is carried verbatim",
              ok, detail)
        if name == "channel_eye":
            body = (ROOT / "sim/channel-eye/tb_body.inc").read_text()
            body_cards, _ = _source_cards_and_includes(body)
            check("channel_eye: schematic walk includes every top-level source in tb_body.inc",
                  bool(body_cards) and all(card in cards for card in body_cards))
        # The fleet packs LINK_UNITS_PER_JOB corners per job only while the
        # request's timeout stays under its ceiling (sim/gen_common.py).
        t = req["options"]["timeout_s"]
        check(f"{name}: timeout {t} s packs {g.LINK_UNITS_PER_JOB} units per job",
              (g.gen_common.FLEET_JOB_CEILING_S - g.gen_common.FLEET_JOB_OVERHEAD_S)
              // t >= g.LINK_UNITS_PER_JOB)
        c = req["corners"]
        n = len(c["process"]) * len(next(iter(c["supply_v"].values()))) * len(c["temperature_c"])
        check(f"{name}: PVT-FULL, 45 corners", n == 45, f"{n} corners")
        check(f"{name}: backend batch", req.get("backend") == "batch")
        check(f"{name}: capacity_wait_s 600", (req.get("batch") or {}).get("capacity_wait_s") == 600)
        # A cap below the shard count is what gives each shard its own capacity
        # wait (LINK_MAX_CONCURRENT_JOBS); at or above it every shard draws on one
        # run-wide deadline, which is the loss the cap exists to prevent.
        shards = -(-n // g.LINK_UNITS_PER_JOB)
        check(f"{name}: shard pacing below the {shards} shards of a side",
              (req.get("batch") or {}).get("max_concurrent_jobs") == g.LINK_MAX_CONCURRENT_JOBS
              and 1 <= g.LINK_MAX_CONCURRENT_JOBS < shards,
              f"max_concurrent_jobs={(req.get('batch') or {}).get('max_concurrent_jobs')}")

    driver = "Bdrive out 0 V = v(in)"
    continued = driver + "\n+ * 0.5"
    continued_cards, _ = _source_cards_and_includes(continued)
    check("an empty schematic card list fails the link card comparison",
          not _cards_carried([], driver)[0])
    check("an unresolved schematic .include fails the link card comparison",
          not _cards_carried([driver], driver, ["tb.cir: missing.inc"])[0])
    check("a changed driver expression fails the link card comparison",
          not _cards_carried([driver], "Bdrive out 0 V = v(ref)")[0])
    check("a matching continued driver passes the link card comparison",
          _cards_carried(continued_cards, continued)[0])
    check("a schematic-only driver continuation fails the link card comparison",
          not _cards_carried(continued_cards, driver)[0])
    check("a generated-only driver continuation fails the link card comparison",
          not _cards_carried([driver], continued)[0])

    # 12. The split must preserve every DC measurement, including partial evidence
    #     such as data-pin capacitance while the extracted clock-pin leg is outstanding.
    manifest = json.loads((ROOT / "signoff/block-manifest.json").read_text())
    dc_reports = [e for e in manifest["evidence"]["5.analog"] if "dc-static" in e["file"]]
    measured = set()
    for report in dc_reports:
        digest = (ROOT / report["file"]).with_name("rows.json")
        measured.update(json.loads(digest.read_text())["rows"])
    graded = {row for report in dc_reports for row in report["rows"]}
    gaps = {row["id"] for row in manifest["spec_rows"]["5.analog"] if row.get("gap")}
    claimed = {r for leg in g.LEGS.values() for r in leg["rows"]}
    check("PEX legs cover exactly the rows measured by dc-static", claimed == measured,
          f"missing: {sorted(measured - claimed)}, extra: {sorted(claimed - measured)}")
    check("every credited dc-static row is measured", graded <= measured,
          f"missing: {sorted(graded - measured)}")
    check("uncounted dc-static measurements have a declared item 5 gap", measured - graded <= gaps,
          f"missing gaps: {sorted(measured - graded - gaps)}")

    record = HERE / "records" / DELTA_RECORD
    legs = dt.load(record)
    gds = "sha256:" + hashlib.sha256((ROOT / "layout/aib_io_column.gds").read_bytes()).hexdigest()
    # Keep the DR-0040 campaign pinned to its own stream after the redraw.
    dr0040_gds = "sha256:40c21f25898be6b55b24d66351c19e53903ca8eebcfebbf40d257bfc3dd77d08"
    manifest = json.loads((ROOT / "signoff/block-manifest.json").read_text())
    redraw = column.EXTRACTION_RECORD
    redraw_record = json.loads((redraw / "record.json").read_text())
    check("the redrawn extraction covers all four I/O tops",
          set(redraw_record["reports"])
          == {f"{top}.extract.report.json" for top in g.EXTRACT_TOPS})
    for name in redraw_record["reports"]:
        report = json.loads((redraw / name).read_text())
        check(f"{name}: redraw extraction and record identify the same stream",
              report["provenance"]["input"]["content_hash"] == "sha256:" + redraw_record["layout_sha256"] == gds)
    for entry in manifest["evidence"]["7.analog"]:
        cited = json.loads((ROOT / entry["file"]).read_text())
        check(f"{entry['file']}: cited PEX evidence binds the shipped stream",
              cited["provenance"]["input"]["content_hash"] == entry["content_hash"] == gds)
    prev_gds = "sha256:d44ff0abe1d09c56edef4128a36c10335180f0c0db32bfdb2e90e7bedb530dfe"
    for top, leg in legs.items():
        report = leg["report"]
        names = report["testbenches"][0]["measurement_names"]
        check(f"{top}: 45 corners, one delta row per (corner, measurement)",
              report["corner_count"] == 45 and len(report["delta"]) == 45 * len(names),
              f"{report['corner_count']} corners, {len(report['delta'])} rows, "
              f"{len(names)} measurements")
        check(f"{top}: no delta row errors", report["errored"] == 0,
              f"{report['errored']} error rows")
        check(f"{top}: every device body on a DC bias path",
              report["body_bias"]["status"] == "biased", report["body_bias"]["status"])
        check(f"{top}: DR-0040 delta campaign binds its archived stream",
              report["provenance"]["input"]["content_hash"] == dr0040_gds,
              report["provenance"]["input"]["content_hash"])
        check(f"{top}: ran on the batch fleet with a matching runner",
              all(j.get("runner_compatibility") == "match" and j.get("job_id")
                  for side in report["testbenches"][0]["sides"].values()
                  for j in side["environment"]["remote"]["fleet"]),
              "a fleet job is missing or mismatched")
    # The pre-#552 campaigns stay committed, append-only, and stay bound to the
    # stream they ran on -- never re-labelled to the shipped one.
    for prev in (PREV_DELTA_RECORD, PREV_LINK_RECORD):
        for top, leg in dt.load(HERE / "records" / prev).items():
            check(f"{prev} {top}: history, bound to its own stream",
                  leg["report"]["provenance"]["input"]["content_hash"] == prev_gds,
                  leg["report"]["provenance"]["input"]["content_hash"])

    # 13. The link record: both ends of each link extracted, the families' own
    #     measurement sets, on the fleet, on the shipped stream -- and the unit
    #     cells extracted byte for byte as the pin legs extracted them.
    link = HERE / "records" / LINK_RECORD
    link_legs = dt.load(link)
    check("the link record holds the two link families", sorted(link_legs) == sorted(g.LINKS),
          sorted(link_legs))
    drawn = {f.split(".")[0]: json.load(open(HERE / "records" / EXTRACT_RECORD / f))["extraction"]
             for f in os.listdir(HERE / "records" / EXTRACT_RECORD)
             if f.endswith(".extract.report.json")}
    for top, leg in link_legs.items():
        report = leg["report"]
        names = report["testbenches"][0]["measurement_names"]
        check(f"{top}: 45 corners, one delta row per (corner, measurement)",
              report["corner_count"] == 45 and len(report["delta"]) == 45 * len(names),
              f"{report['corner_count']} corners, {len(report['delta'])} rows, {len(names)} measurements")
        family = json.loads((HERE / f"benches/request_link_{top}.json").read_text())
        check(f"{top}: the measurement set is the family's request",
              names == [m["name"] for m in family["measurements"]])
        # An error row is tolerable only outside the rows the leg declares: the
        # clock-path family's report-only T-02 measurements find no 6th DOUT
        # crossing at one slow corner on the extracted side (README, "The link
        # legs"). Nothing that grades a 7.analog row may be missing a value.
        errored = [d["measurement"] for d in report["delta"] if d["status"] == "error"]
        check(f"{top}: no declared row's measurement errored",
              all(leg["limits"][("", n)].get("spec_row") not in g.LINKS[top]["rows"] for n in errored),
              f"errored on a declared row: {errored}")
        check(f"{top}: no leg left unfinished", report["unfinished"] == [], report["unfinished"])
        check(f"{top}: every device body on a DC bias path",
              report["body_bias"]["status"] == "biased", report["body_bias"]["status"])
        check(f"{top}: DR-0040 delta campaign binds its archived stream",
              report["provenance"]["input"]["content_hash"] == dr0040_gds,
              report["provenance"]["input"]["content_hash"])
        check(f"{top}: ran on the batch fleet with a matching runner",
              all(j.get("runner_compatibility") == "match" and j.get("job_id")
                  for side in report["testbenches"][0]["sides"].values()
                  for j in side["environment"]["remote"]["fleet"]),
              "a fleet job is missing or mismatched")
        tops = {t["top"]: t["extraction"] for t in report["tops"]}
        check(f"{top}: every drawn cell was extracted", sorted(tops) == sorted(g.EXTRACT_TOPS),
              sorted(tops))
        check(f"{top}: each cell's device count is the extraction-only record's",
              all(tops[t]["device_count"] == drawn[t]["device_count"] for t in tops),
              {t: (tops[t]["device_count"], drawn[t]["device_count"]) for t in tops
               if tops[t]["device_count"] != drawn[t]["device_count"]})
        check(f"{top}: the unit cells are the pin legs' extractions, byte for byte",
              all(tops[t]["netlist_sha256"] == legs[t]["report"]["extraction"]["netlist_sha256"]
                  for t in legs),
              "aib_io_tx / aib_io_rx extracted differently from the pin-leg record")
        # `delta` hands `klt pex` the committed request in place. The archived copy is
        # the committed bench, except for the `batch` block: that is the fleet
        # envelope, which never changes what a shard computes (klt's own
        # --submit-only request_sha256 leaves it out), and the link benches gained the
        # shard pacing (LINK_MAX_CONCURRENT_JOBS) after this record ran.
        archived = json.loads((link / f"request_link_{top}.json").read_text())
        current = json.loads((HERE / f"benches/request_link_{top}.json").read_text())
        current["batch"].pop("max_concurrent_jobs", None)
        check(f"{top}: the committed request ran in place", archived == current)

    text = (HERE / "README.md").read_text()
    want = {}
    for rec, rec_legs in ((record, legs), (link, link_legs)):
        rel = f"layout/pex/records/{rec.name}"
        want[rec.name] = dt.tables(rec, rec_legs)
        span = dt.block_span(text, rel)
        check(f"README carries exactly one result-table block for {rec.name}", span is not None,
              f"no `{dt.BEGIN.format(rel)}` ... `{dt.END}` block")
        got = text.split("\n")[span[0] + 1:span[1]] if span else []
        check(f"README result tables reproduce from {rec.name}", got == want[rec.name],
              f"stale -- run python3 -I layout/pex/delta_tables.py {rel}")
    check("a README with no block for the record is rejected",
          dt.block_span("no tables here\n", rel) is None)
    seeded = list(got)
    for i, line in enumerate(seeded):
        if " → " in line:
            seeded[i] = line.replace(" → ", " -> ", 1)
            break
    check("a hand-edited table line differs from the record", seeded != want[rel.split("/")[-1]])
    rx = legs["aib_io_rx"]
    i = next(i for i, d in enumerate(rx["report"]["delta"]) if d["status"] == "pass")
    changed = json.loads(json.dumps(rx["report"]))
    changed["delta"][i]["extracted_value"] = 1e9
    changed["delta"][i]["extracted_status"] = "fail"
    check("a changed delta row changes the tables",
          dt.tables(record, {"aib_io_rx": {"report": changed, "limits": rx["limits"]},
                             "aib_io_tx": legs["aib_io_tx"],
                             "aib_io_tx_clk": legs["aib_io_tx_clk"]})
          != want[record.name])
    for prev in (PREV_DELTA_RECORD, PREV_LINK_RECORD):
        prev_rel = f"layout/pex/records/{prev}"
        check(f"README carries no result-table block for the superseded {prev}",
              dt.block_span(text, prev_rel) is None)
        check(f"README points at --print for the superseded {prev}",
              f"python3 -I layout/pex/delta_tables.py {prev_rel} --print" in text)
        rendered = dt.tables(HERE / "records" / prev)
        check(f"{prev}: the superseded tables still render from the record alone",
              bool(rendered) and all(isinstance(ln, str) for ln in rendered)
              and rendered[0].startswith(f"Source: `{prev_rel}/`"))

    # Change the shared bundle so a private copy of today's tt values fails this check.
    with (
        tempfile.TemporaryDirectory() as tmp,
        mock.patch.dict(g.pvt_full.PROCESS, tt=("res_probe", "dio_probe")),
        mock.patch.object(g.pvt_full, "OSDI", [*g.pvt_full.OSDI, "probe_extra"]),
        mock.patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "", "")),
    ):
        work = Path(tmp)
        probe.simulate(work, work / "net.cir", "", "aib_io_rx", 0)
        lines = (work / "deck.cir").read_text().splitlines()
        model_lines = [line for line in lines if line.startswith((".lib ", "pre_osdi "))]
        root = Path(os.environ.get("PDK_ROOT", ""))
        pdk = root / "ihp-sg13g2"
        tt = g.pvt_full.process(style="explicit", only=["tt"])[0]
        expected = [f'.lib "{pdk / s["lib"]}" {s["section"]}' for s in tt["sections"]]
        expected += [f"pre_osdi {Path(path.replace('$PDK_ROOT', str(root)))}"
                     for path in g.pvt_full.osdi_preload()]
        check("t24_reference_probe: deck follows the shared tt libraries and OSDI preloads",
              model_lines == expected, str(model_lines))

    for top in probe.MEASURED:
        req = json.loads((HERE / f"benches/request_dc_static_{top}.json").read_text())
        ac, ctot = g.gen_common.cap_ac("vacp")
        _, cpad = g.gen_common.cap_ac(f"v.{probe.MEASURED[top].lower()}.vsense")
        ac_cmd = f"{ac['kind']} {ac['args']}"
        cap_steps = {s["alter"]["Vpf"]: s for s in req["analysis_steps"]
                     if s["name"].startswith("cap_")}
        check(f"t24_reference_probe {top}: committed pin request matches shared cap_ac at all 3 biases",
              set(cap_steps) == set(probe.BIASES)
              and all(s["analysis"] == ac
                      and [m["expr"] for m in s["measurements"]] == [ctot]
                      for s in cap_steps.values()))
        controls, decks = _probe_controls(top)
        check(f"t24_reference_probe {top}: emits shared cap_ac across all "
              f"{len(probe.CASES) * len(probe.BIASES)} case/bias decks",
              len(controls) == len(probe.CASES) * len(probe.BIASES)
              and all(ac_cmd in ctrl
                      and f"let ctot = {ctot}" in ctrl
                      and f"let cpad = {cpad}" in ctrl
                      for ctrl in controls))
        with mock.patch.object(g.gen_common, "CAP_AC_MHZ", 400):
            ac400, ctot400 = g.gen_common.cap_ac("vacp")
            _, cpad400 = g.gen_common.cap_ac(f"v.{probe.MEASURED[top].lower()}.vsense")
            ac400_cmd = f"{ac400['kind']} {ac400['args']}"
            controls400 = _probe_controls(top)[0]
        check(f"t24_reference_probe {top}: follows CAP_AC_MHZ=400 in sweep and both conversions",
              len(controls400) == len(probe.CASES) * len(probe.BIASES)
              and all(ac400_cmd in ctrl
                      and f"let ctot = {ctot400}" in ctrl
                      and f"let cpad = {cpad400}" in ctrl
                      and not any("500meg" in ln or "500e6" in ln for ln in ctrl)
                      for ctrl in controls400),
              f"expected {ac400_cmd!r} and 400e6 in both expressions")

        # The substrate reference, probed (#551). The committed bodies each hold
        # `vsubs` with the bench's one card, the pin sub-bench alone included; a
        # released case is the committed body minus that card and nothing else,
        # the extraction's own DC tie untouched; the floating and the tied cases
        # are distinct; and no deck -- netlist and bench together -- puts a
        # second source across `vsubs`.
        bodies = probe.benches(top)
        held = {name: probe.holds_vsubs(body) for name, body in bodies.items()}
        check(f"t24_reference_probe {top}: the committed bench and its pin sub-bench alone "
              "hold vsubs with the bench's one card",
              held == {name: [g.SUBSTRATE_TIE] for name in bodies}, str(held))
        floating = [d for d in decks if d[1] == "floating"]
        tied = [d for d in decks if d[1] == "0 V AC"]
        check(f"t24_reference_probe {top}: a distinct floating case and a distinct tied case",
              len(floating) + len(tied) == len(decks) and floating and tied
              and not ({d[0] for d in floating} & {d[0] for d in tied})
              and all(not probe.holds_vsubs(d[3]) and probe.DC_TIE in d[2] for d in floating)
              and all(probe.holds_vsubs(d[3]) == [g.SUBSTRATE_TIE] for d in tied),
              str([(d[0], d[1]) for d in decks]))
        across = [len(probe.holds_vsubs(d[2])) + len(probe.holds_vsubs(d[3])) for d in decks]
        check(f"t24_reference_probe {top}: no deck puts two sources across vsubs",
              max(across) <= 1, f"sources on vsubs per deck: {across}")
        committed = bodies["committed bench"]
        expected = "\n".join(ln for ln in committed.splitlines() if ln.strip() != g.SUBSTRATE_TIE)
        check(f"t24_reference_probe {top}: a released body is the committed body minus its tie card",
              g.SUBSTRATE_TIE in committed and probe.release(committed) == expected
              and probe.release(expected) == expected and expected != committed)
        check(f"t24_reference_probe {top}: every case is a committed body, as committed or released",
              [d[3] for d in decks] == [bodies[b] if t else probe.release(bodies[b])
                                        for b, t, _ in probe.CASES])
        check(f"t24_reference_probe {top}: the netlist is never rewritten to hold vsubs",
              all(probe.holds_vsubs(d[2]) == [] and probe.DC_TIE in d[2]
                  and "Vsense PAD cps dc 0" in d[2] for d in decks)
              and all(("CPAD cps vsubs" in d[2]) == (not d[4]) for d in decks))
        check("t24_reference_probe: a netlist-level hold beside the committed bench's card "
              "is two sources on vsubs, which the case list never builds",
              len(probe.holds_vsubs(_probe_sample(top).replace(probe.DC_TIE, "Vsub vsubs 0 dc 0")))
              + len(probe.holds_vsubs(bodies["committed bench"])) == 2
              and "Vsub vsubs" not in "".join(d[2] for d in decks))

    # The generator refuses a T-24 bench whose reference is missing, doubled or
    # biased, so the card cannot be edited away by hand.
    for top in ("aib_io_tx", "aib_io_rx"):
        body = g.LEGS[top]["body"]
        for broken, why in ((body.replace(g.SUBSTRATE_TIE + "\n", ""), "no tie"),
                            (body + g.SUBSTRATE_TIE + "\n", "two ties"),
                            (body.replace(g.SUBSTRATE_TIE, "Vvsubs vsubs 0 DC 0.1"), "a biased hold"),
                            (body.replace(g.SUBSTRATE_TIE, "Vvsubs vsubs vddio DC 0"),
                             "a hold on the supply")):
            with mock.patch.dict(g.LEGS, {top: {**g.LEGS[top], "body": broken}}):
                try:
                    g.bench_text(top)
                    refused = ""
                except SystemExit as e:
                    refused = str(e)
            check(f"{top}: a T-24 bench with {why} is refused at generation",
                  "substrate tie cards" in refused, refused or "no SystemExit")

    # 13b. The record of the tied benches (#551) and what is said beside its number. The
    #      probe record is complete, on the stream it names (before #609's rail straps), taken
    #      with the committed benches and on that stream's extraction record's netlists; its data RX T-24 readings are
    #      graded against the bound, so a reading from the deck that extracts no ESD diode
    #      is never recorded as a pass; and the README quotes that record's values with both
    #      limits stated next to them.
    tied = HERE / "records" / TIED_PROBE_RECORD
    meta = json.loads((tied / "record.json").read_text())
    variants = ("named", "envbackend")
    check(f"{TIED_PROBE_RECORD}: a pin-leg probe record under the pinned grader, on the stream it measured",
          meta["record"] == "pex" and meta["mode"] == "probe" and meta["legs"] == "pins"
          and meta["klt_version"] == (ROOT / "signoff/KLT_VERSION").read_text().strip()
          and meta["layout_sha256"] == TIED_PROBE_GDS.removeprefix("sha256:")
          and meta["reports"] == sorted(f"{t}.{v}.pex.report.json"
                                        for t in g.LEGS for v in variants), str(meta["reports"]))
    for top in g.LEGS:
        check(f"{TIED_PROBE_RECORD}: {top} ran the committed bench, its substrate reference included",
              (tied / f"tb_dc_static_{top}.cir").read_text()
              == (HERE / f"benches/tb_dc_static_{top}.cir").read_text())
        pinned = json.loads((HERE / "records" / TIED_PROBE_EXTRACTION / f"{top}.extract.report.json")
                            .read_text())["extraction"]["netlist_sha256"]
        for v in variants:
            report = json.loads((tied / f"{top}.{v}.pex.report.json").read_text())
            names = report["testbenches"][0]["measurement_names"]
            check(f"{TIED_PROBE_RECORD} {top}.{v}: one corner, every row measured, none errored, "
                  "on the measured stream, on its extraction's netlist",
                  report["corner_count"] == 1 and len(report["delta"]) == len(names)
                  and report["errored"] == 0 and report["unfinished"] == []
                  and report["body_bias"]["status"] == "biased"
                  and report["provenance"]["input"]["content_hash"] == TIED_PROBE_GDS
                  and report["extraction"]["netlist_sha256"] == pinned,
                  f"{report['corner_count']} corners, {report['errored']} errored, "
                  f"{report['unfinished']}")
    rx_req = json.loads((HERE / "benches/request_dc_static_aib_io_rx.json").read_text())
    bound = {m["name"]: m["limits"]["max"] for s in rx_req["analysis_steps"] for m in s["measurements"]
             if (m.get("limits") or {}).get("max") is not None}
    rx = json.loads((tied / "aib_io_rx.named.pex.report.json").read_text())
    t24 = [d for d in rx["delta"] if dt.key_of(d["spec_row"])[1] == "t24_cpin_ff"]

    def graded(d: dict, side: str) -> bool:
        return d[f"{side}_value"] is not None and d[f"{side}_status"] == (
            "fail" if d[f"{side}_value"] > bound[dt.key_of(d["spec_row"])[1]] else "pass")

    check(f"{TIED_PROBE_RECORD}: data RX T-24 at all three biases, each side graded against the bound",
          len(t24) == 3 and {d["spec_row"].split(".")[0] for d in t24} == {s for s, _ in dt.BIAS}
          and all(graded(d, "schematic") and graded(d, "extracted") for d in t24),
          str([(d["spec_row"], d["extracted_value"], d["extracted_status"]) for d in t24]))
    quoted = " / ".join(f"{d['extracted_value']:.2f}" for d in t24)
    section = text.split("## Substrate reference of the T-24 benches", 1)
    section = section[1].split("\n## ", 1)[0] if len(section) == 2 else ""
    check(f"README: the substrate-reference section quotes {TIED_PROBE_RECORD}'s data RX T-24 reading",
          f"| committed bench | 0 V AC | {quoted} |" in section, quoted)
    check("README: both limits of the T-24 number are stated beside it -- no ESD diode extracted, "
          "unshielded per-layer pad-stack sum",
          "ESD diode" in section and "unshielded" in section and TIED_PROBE_RECORD in section)

    # 14. One translation of benches/extraction.json into `klt pex`'s arguments
    #     (extraction_args.py): a single top's, and every single-top caller on it
    #     -- the argv interface run_pex.sh reads, and both local probes, which hand
    #     `klt pex` the same list -- and a link leg's, the multi-top arguments
    #     behind the same deck, PDK and label-layer formatting, through the same
    #     argv interface. The stream is the manifest's, and the column probe
    #     reads its geometry from that same resolved path, so an alternate stream
    #     the manifest names reaches the geometry and the extraction alike.
    ex = json.loads((HERE / "benches/extraction.json").read_text())
    stream, alt = HERE / ex["layout"], {**ex, "layout": "alternate-column.gds"}
    alt_stream = HERE / alt["layout"]

    def single_top(manifest: dict, top: str, path: Path) -> list:
        """The manifest's single-top arguments, read straight from its fields."""
        return [str(path), "--deck", manifest["deck"], "--pdk", manifest["pdk"], "--top", top,
                *(f"--label-layer={role}={layer}/{datatype}"
                  for role, (layer, datatype) in manifest["label_layers"].items()),
                "--pins", ",".join(manifest["tops"][top]["pins"]),
                "--tie-declared-pins", "--rename-declared-pins"]

    def link_options(manifest: dict, leg: str) -> list:
        """The manifest's arguments for one multi-top link leg, read straight from its
        fields: what follows the stream."""
        link = manifest["links"][leg]
        return ["--deck", manifest["deck"], "--pdk", manifest["pdk"],
                *(f"--label-layer={role}={layer}/{datatype}"
                  for role, (layer, datatype) in manifest["label_layers"].items()),
                "--pins", ",".join(link["pins"]), "--rename-declared-pins",
                *(arg for top in link["tops"] for arg in ("--top", top))]

    class Stop(Exception):
        pass

    def klt_argv(call) -> list:
        """`call()` with its `klt pex` subprocess captured instead of run: that call's
        argv after `pex`."""
        cmds = []

        def capture(cmd, **_kwargs):
            cmds.append(cmd)
            raise Stop

        with mock.patch.object(subprocess, "run", side_effect=capture):
            try:
                call()
            except Stop:
                pass
        assert len(cmds) == 1, f"{len(cmds)} klt pex calls"
        return cmds[0][cmds[0].index("pex") + 1:]

    def streams_read(geometry, manifest: dict) -> list:
        """The streams `geometry` reads for `manifest`: a klayout.db stand-in records what
        `Layout.read` is given, then stops it."""
        read = []

        class Layout:
            def read(self, path):
                read.append(path)
                raise Stop

        try:
            geometry(type("Db", (), {"Layout": Layout}), args.layout(manifest))
        except Stop:
            pass
        return read

    for top in ex["tops"]:
        want = single_top(ex, top, stream)
        got = args.single_top(ex, top)
        check(f"extraction_args.single_top {top}: stream, deck, PDK, --top, label layers, pins in "
              "order, tie/rename", got == want, str(got))
        check(f"extraction_args.single_top {top}: an alternate manifest stream leads the list",
              args.single_top(alt, top) == single_top(alt, top, alt_stream),
              str(args.single_top(alt, top)))
        cli = subprocess.run([sys.executable, "-I", str(HERE / "extraction_args.py"), "options", top],
                             capture_output=True, text=True, check=False)
        check(f"extraction_args.py options {top}: the argv interface prints what follows the "
              "stream, one argument per line",
              cli.returncode == 0 and cli.stdout == "".join(a + "\n" for a in want[1:]),
              cli.stderr or cli.stdout)
    cli = subprocess.run([sys.executable, "-I", str(HERE / "extraction_args.py"), "layout"],
                         capture_output=True, text=True, check=False)
    check("extraction_args.py layout: the argv interface prints the manifest's stream",
          cli.returncode == 0 and cli.stdout == f"{stream}\n", cli.stderr or cli.stdout)

    for leg in ex["links"]:
        want = link_options(ex, leg)
        got = args.link_options(ex, leg)
        check(f"extraction_args.link_options {leg}: deck, PDK, label layers, the shared pins, "
              "rename, then one --top per drawn cell in order, no tie", got == want, str(got))
        cli = subprocess.run([sys.executable, "-I", str(HERE / "extraction_args.py"), "link", leg],
                             capture_output=True, text=True, check=False)
        check(f"extraction_args.py link {leg}: the argv interface prints what follows the "
              "stream, one argument per line",
              cli.returncode == 0 and cli.stdout == "".join(a + "\n" for a in want),
              cli.stderr or cli.stdout)
    # One formatting for both contracts: a manifest's own deck, PDK, label layers,
    # link tops and pins are what its link options carry, not this manifest's.
    leg = next(iter(ex["links"]))
    other = {**ex, "deck": "other", "pdk": "other-pdk", "label_layers": {"metal9": [999, 7]},
             "links": {leg: {"tops": list(reversed(ex["links"][leg]["tops"])),
                             "pins": list(reversed(ex["links"][leg]["pins"]))}}}
    check("extraction_args.link_options: an alternate manifest's deck, PDK, label layers, tops "
          "and pins are its own", args.link_options(other, leg) == link_options(other, leg),
          str(args.link_options(other, leg)))

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for top in probe.MEASURED:
            got = klt_argv(lambda: probe.extract(top, work, ex))
            want = single_top(ex, top, stream)
            check(f"t24_reference_probe.extract {top}: hands klt pex the shared single-top arguments",
                  got[:len(want)] == want, str(got))
            got = klt_argv(lambda: probe.extract(top, work, alt))
            check(f"t24_reference_probe.extract {top}: an alternate manifest stream reaches klt pex",
                  got[0] == str(alt_stream), str(got[:1]))
        alternate = work / alt["layout"]
        alternate.write_bytes(stream.read_bytes())

        def wrong_netlist(cmd, **_kwargs):
            Path(cmd[-1]).write_text("* unexpected extraction\n")
            return subprocess.CompletedProcess(cmd, 4, "", "")

        for top in ex["tops"]:
            def one(manifest: dict, top=top) -> dict:
                return {**manifest, "tops": {top: manifest["tops"][top]}}
            got = klt_argv(lambda: column.extract(work, ["/nonexistent/klt"], one(ex)))
            want = single_top(ex, top, stream)
            check(f"column_rail_probe.extract {top}: hands klt pex the shared single-top arguments",
                  got[:len(want)] == want, str(got))
            with mock.patch.object(args, "HERE", work):
                got = klt_argv(lambda: column.extract(work, ["/nonexistent/klt"], one(alt)))
            check(f"column_rail_probe.extract {top}: an alternate manifest stream reaches klt pex",
                  got[0] == str(alternate), str(got[:1]))

            with mock.patch.object(subprocess, "run", side_effect=wrong_netlist):
                try:
                    column.extract(work, ["/nonexistent/klt"], one(ex))
                    refused = ""
                except SystemExit as e:
                    refused = str(e)
            check(f"column_rail_probe.extract {top}: rejects a changed netlist",
                  "not the netlist" in refused, refused or "no SystemExit")

        # Follow one alternate manifest through run() to both geometry calls and
        # the first real extraction command, stopping at the subprocess boundary.
        (work / "benches").mkdir()
        (work / "benches/extraction.json").write_text(json.dumps(alt))
        klayout = mock.Mock()
        with (
            mock.patch.dict(sys.modules, {"klayout": klayout, "klayout.db": klayout.db}),
            mock.patch.object(column, "HERE", work),
            mock.patch.object(args, "HERE", work),
            mock.patch.object(column, "slot_plan", return_value={"pitch_um": 55, "slots": {}}) as slots,
            mock.patch.object(column, "rail_width_um", return_value=2.0) as rail,
            mock.patch.object(column, "metal3_sheet_ohm_sq", return_value=0.088),
            mock.patch.object(column, "strap_width_um", return_value=10.0) as strap,
            mock.patch.object(column, "topmetal1_sheet_ohm_sq", return_value=0.018),
            mock.patch.object(column, "corner_decks", return_value=("", "", [])),
        ):
            got = klt_argv(lambda: column.main([]))
        expected_stream = work / alt["layout"]
        for name, geometry in (("slot_plan", slots), ("rail_width_um", rail)):
            check(f"column_rail_probe.run: {name} receives the alternate manifest stream",
                  geometry.call_args_list == [mock.call(klayout.db, expected_stream)],
                  str(geometry.call_args_list))
        check("column_rail_probe.run: strap_width_um measures each rail's strap on the alternate manifest stream",
              strap.call_args_list == [mock.call(klayout.db, expected_stream, net) for net in column.RAILS],
              str(strap.call_args_list))
        check("column_rail_probe.run: klt pex receives the alternate manifest stream",
              got[0] == str(expected_stream), got[0])

        alternate.write_bytes(b"changed layout")
        with mock.patch.object(args, "HERE", work):
            try:
                column.extract(work, ["/nonexistent/klt"], alt)
                refused = ""
            except SystemExit as e:
                refused = str(e)
        check("column_rail_probe.extract: rejects reports for a different stream",
              "different stream" in refused, refused or "no SystemExit")

    for name in ("slot_plan", "rail_width_um"):
        for manifest, path in ((ex, stream), (alt, alt_stream)):
            got = streams_read(getattr(column, name), manifest)
            check(f"column_rail_probe.{name}: reads the stream the manifest names "
                  f"({manifest['layout']})", got == [str(path)], str(got))
    for net in column.RAILS:
        for manifest, path in ((ex, stream), (alt, alt_stream)):
            got = streams_read(lambda db, s, net=net: column.strap_width_um(db, s, net), manifest)
            check(f"column_rail_probe.strap_width_um: reads the stream the manifest names for {net} "
                  f"({manifest['layout']})", got == [str(path)], str(got))

    # 15. The T-15 column-skew leg (#541): the plan is the shipped stream's, the bench is
    #     the probe's column on the composed rails, the request's steps set the feed and
    #     the switching in full, and T-15's limits are the channel-eye family's own.
    plan = json.loads((HERE / "benches" / g.COLUMN_PLAN).read_text())
    gds_bytes = (ROOT / "layout/aib_io_column.gds").read_bytes()
    check("column_plan.json is measured on the shipped stream",
          plan["layout_sha256"] == hashlib.sha256(gds_bytes).hexdigest())
    check("column_plan.json carries the 24 wires over 23 attach points at one pitch",
          sorted(g.column_wires(plan)) == sorted(column.WIRES) and len(plan["slots"]) == column.SLOTS - 1
          and column.lane_slots({s["slot"]: s["wire"] for s in plan["slots"]})[19] == 21,
          str(plan["slots"][:2]))
    with tempfile.TemporaryDirectory() as tmp:
        other = Path(tmp)
        (other / g.COLUMN_PLAN).write_text(json.dumps({**plan, "layout_sha256": "0" * 64}))
        with mock.patch.object(g, "BENCHES", other):
            try:
                g.column_plan()
                refused = ""
            except SystemExit as e:
                refused = str(e)
        check("a plan measured on another stream is refused, naming the probe",
              "column_rail_probe.py --write-plan" in refused, refused or "no SystemExit")

    bench = (HERE / f"benches/tb_link_{g.COLUMN}.cir").read_text()
    lines = bench.splitlines()
    incs = [ln for ln in lines if ln.strip().lower().startswith((".include", ".inc "))]
    check(f"{g.COLUMN}: exactly one .include", len(incs) == 1, f"found {len(incs)}")
    check(f"{g.COLUMN}: .include names {g.LINK_DUT}", bool(incs) and g.LINK_DUT in incs[0])
    for rel in g.CHANNEL_MODEL:
        check(f"{g.COLUMN}: {rel} is inlined verbatim", (ROOT / rel).read_text() in bench)
    check(f"{g.COLUMN}: the single-edge bench's channel .param is carried",
          g._channel_param(g.COLUMN_STIMULUS).strip() in lines
          and g._channel_param(g.COLUMN_STIMULUS).strip().endswith("ch_device_load=1"))
    check(f"{g.COLUMN}: the single-edge bench's two stimulus cards are carried verbatim",
          all(card in lines for card in g._stim_cards()) and len(g._stim_cards()) == 2)
    defined = {ln.split()[0] for ln in lines if ln.split() and ln.split()[0][0].upper() in "VIBRCL"}
    cards = {ln.split()[0]: ln.split()[1:] for ln in lines if ln.split() and ln.split()[0][0] in "RVBCX"}
    width, sheet, pitch = plan["rail_width_um"], plan["metal3_sheet_ohm_sq"], plan["pitch_um"]
    straps, strap_sheet = plan["strap_width_um"], plan["topmetal1_sheet_ohm_sq"]
    want_strip = sheet * pitch * column.SLOTS / width
    check("column_plan.json measures a TopMetal1 strap on every rail, each lowering the strip's per-slot resistance",
          sorted(straps) == sorted(column.RAILS) and strap_sheet > 0
          and all(straps[n] > 0 and g.column_per_slot(plan, n) < sheet * pitch / width for n in column.RAILS),
          f"{straps} at {strap_sheet:g} ohm/sq")
    for rail in ("VDDIO_tx", "VDDIO_rx", "VSS_tx", "VSS_rx"):
        net = rail.split("_")[0]
        segs = {k: float(v[2]) for k, v in cards.items() if k.startswith(f"R{rail}_") and not k.startswith("Rf_")}
        want = g.column_per_slot(plan, net) * column.SLOTS
        check(f"{g.COLUMN}: the {rail} rail is the drawn strip in parallel with its strap, {column.SLOTS} segments end to end",
              len(segs) == column.SLOTS and abs(sum(segs.values()) - want) < 1e-9 * want,
              f"{len(segs)} segments summing to {sum(segs.values()):.6g}, want {want:.6g} "
              f"(strip alone {want_strip:.6g})")
        ladder = g.column_ladder(plan, net)
        check(f"{g.COLUMN}: the {rail} rail is the probe's ladder ({g.column_per_slot(plan, net):.4g} ohm slots, "
              f"half slots at the ends, the pair cell's 1.5)",
              all(abs(segs[f"R{rail}_{a}_{b}"] - r) <= 1e-9 * r for a, b, r in ladder))
    check(f"{g.COLUMN}: the probe's deck and the committed bench put the same rail between the same nodes",
          [(a, b) for a, b, _ in g.column_ladder(plan, column.RAILS[0])] == [(a, b) for a, b, _ in column.rail_ladder(
              {f"s{s['slot']}": s["attach_x_um"] for s in plan["slots"]}, pitch * column.SLOTS, width, sheet,
              column.plan_strap(plan, column.RAILS[0]))])
    feeds = {k[3:]: (float(v[2]), v[0], v[1]) for k, v in cards.items() if k.startswith("Rf_")}
    check(f"{g.COLUMN}: twelve feed resistors, one per tap of each rail and column, fed from the supply or from ground",
          sorted(feeds) == sorted(f"{n}_{s}_{t}" for n, s, t in g.feed_resistors("end"))
          and all(v[0] == (g.FEED_ON_OHM if k.endswith("_end0") else g.FEED_OFF_OHM)
                  and v[1] == g.FEED_SOURCE[k.split("_")[0]] and v[2] == k for k, v in feeds.items()),
          str(sorted(feeds.items())[:2]))
    check(f"{g.COLUMN}: the VSS rail is fed from ground and the VDDIO rail from the supply, as the probe feeds them",
          g.FEED_SOURCE == {"VDDIO": g.COLUMN_SUPPLY, "VSS": "0"})
    pols = {k: v for k, v in cards.items() if k.startswith("Vpol_")}
    dins = {k: v for k, v in cards.items() if k.startswith("Bdin_")}
    wire_of = {w.lower(): w for w in column.WIRES}
    check(f"{g.COLUMN}: one polarity control and one driven DIN per wire, the first step's as netlist defaults",
          sorted(pols) == sorted(f"Vpol_{w}" for w in wire_of) and sorted(dins) == sorted("Bdin_" + k[5:] for k in pols)
          and all(v == [f"pol_{k[5:]}", "0", "DC", str(column.polarities("all_rise")[wire_of[k[5:]]])]
                  for k, v in pols.items())
          and all(dins["Bdin_" + k[5:]] == [f"din_{k[5:]}", "0", "V", "=",
                                            f"v(pol_{k[5:]})*v(d_up)", "+", f"(1-v(pol_{k[5:]}))*v(d_dn)"]
                  for k in pols), str(sorted(pols.items())[:1]))
    for s in plan["slots"]:
        slot, wire = s["slot"], s["wire"]
        tx, rx = cards[f"Xtx{slot}"], cards[f"Xrx{slot}"]
        check(f"{g.COLUMN}: slot {slot} ({wire}) instantiates the drawn cells with the LVS pin counts on its own rail nodes",
              tx[-1] == ("aib_io_tx_clk" if wire == "CLK|CLKB" else "aib_io_tx")
              and rx[-1] == ("aib_io_rx_clk" if wire == "CLK|CLKB" else "aib_io_rx")
              and len(tx) == len(g.ref_pins(tx[-1])) + 1 and len(rx) == len(g.ref_pins(rx[-1])) + 1
              and [n for n in tx if n.startswith("din_")] == (["din_clk", "din_clkb"] if wire == "CLK|CLKB"
                                                              else [f"din_{wire.lower()}"])
              and {f"VDDIO_tx_s{slot}", f"VSS_tx_s{slot}", f"txp{slot}"} <= set(tx)
              and {f"VDDIO_rx_s{slot}", f"VSS_rx_s{slot}", f"rxp{slot}"} <= set(rx), f"{tx} / {rx}")
    check(f"{g.COLUMN}: every wire crosses its own channel to a 5 fF load",
          all(cards[f"Xlnk{i}"] == [f"txp{i}", f"rxp{i}", "0", "link"]
              and cards[f"Cdout{i}"] == [f"dout{i}", "0", "5f"] for i in range(column.SLOTS)))
    lanes = column.lane_slots({s["slot"]: s["wire"] for s in plan["slots"]})
    check(f"{g.COLUMN}: a zero-crossing probe per data lane against its own receiver's rails",
          all(cards[f"Bds{l}"] == [f"ds{l}", "0", "V", "=",
                                   f"v(rxp{s})-0.5*(v(VDDIO_rx_s{s})+v(VSS_rx_s{s}))"]
              for l, s in lanes.items()), str(cards.get("Bds0")))
    check(f"{g.COLUMN}: every extracted cell is instantiated",
          {v[-1].lower() for k, v in cards.items() if k.startswith("X")} >= {t.lower() for t in g.EXTRACT_TOPS})
    check("extraction.json carries the column leg as a multi-top leg behind the shared --pins",
          ex["links"][g.COLUMN] == {"tops": g.EXTRACT_TOPS, "pins": shared, "rows": ["T-15"]})

    req = json.loads((HERE / f"benches/request_link_{g.COLUMN}.json").read_text())
    check(f"{g.COLUMN}: the request names the generated bench", req["netlist"] == f"tb_link_{g.COLUMN}.cir")
    c = req["corners"]
    n = len(c["process"]) * len(c["supply_v"]["vsup"]) * len(c["temperature_c"])
    check(f"{g.COLUMN}: PVT-FULL, 45 corners", n == 45 and c == g.pvt_full.corners(("vsup",)), f"{n} corners")
    check(f"{g.COLUMN}: backend batch", req.get("backend") == "batch")
    check(f"{g.COLUMN}: capacity_wait_s 600", (req.get("batch") or {}).get("capacity_wait_s") == 600)
    check(f"{g.COLUMN}: shards paced like the family link legs",
          (req.get("batch") or {}).get("max_concurrent_jobs") == g.LINK_MAX_CONCURRENT_JOBS)
    check(f"{g.COLUMN}: osdi_preload declared", bool(req["options"].get("osdi_preload")))
    t = req["options"]["timeout_s"]
    check(f"{g.COLUMN}: timeout {t} s packs {g.LINK_UNITS_PER_JOB} units per job",
          (g.gen_common.FLEET_JOB_CEILING_S - g.gen_common.FLEET_JOB_OVERHEAD_S)
          // t >= g.LINK_UNITS_PER_JOB)
    family_t15 = {json.dumps(m["limits"], sort_keys=True) for m in g.ce.measurements("ch")
                  if m.get("spec_row") == "T-15"}
    check(f"{g.COLUMN}: T-15's limits are imported from the channel-eye family, not restated",
          len(family_t15) == 1 and g.t15_limits() == json.loads(family_t15.pop())
          and all(m["limits"] == g.t15_limits() and m["spec_row"] == "T-15" for m in req["measurements"]))
    steps = req["analysis_steps"]
    want_steps = [g.column_step(f, p) for f in column.FEEDS for p in column.PATTERNS]
    check(f"{g.COLUMN}: one step per feed and pattern, in the probe's order",
          [s["name"] for s in steps] == want_steps and len({s["name"].lower() for s in steps}) == len(steps))
    alterable = {k for k in defined if k.startswith(("Rf_", "Vpol_"))} | {"Vsup"}
    for s in steps:
        feed, pattern = s["name"].split("_", 1)
        a = s["alter"]
        check(f"{g.COLUMN}/{s['name']}: the step sets every feed resistor and polarity control, nothing else",
              set(a) == {k for k in defined if k.startswith(("Rf_", "Vpol_"))}
              and a == {**g.column_feed_alter(feed), **{f"Vpol_{w.lower()}": p for w, p in column.polarities(pattern).items()}},
              str(sorted(set(a) ^ set(alterable))))
        on = sorted(k for k, v in a.items() if k.startswith("Rf_") and v == g.FEED_ON_OHM)
        check(f"{g.COLUMN}/{s['name']}: exactly the {feed} taps are fed, {column.feed_taps(feed)}",
              on == sorted(f"Rf_{n}_{side}_{tap}" for n in ("VDDIO", "VSS") for side in ("tx", "rx")
                           for tap in column.feed_taps(feed)), str(on))
        names = [m["name"] for m in s["measurements"]]
        check(f"{g.COLUMN}/{s['name']}: 20 lane crossings with the pattern's polarity, then the rail at D19",
              names == [f"t_d{l}" for l in range(20)] + ["vddio_min_d19", "vss_max_d19"]
              and all(s["measurements"][l]["spice"] == f".meas tran t_d{l} WHEN v(ds{l})=0 {column.stimulus(pattern, l)[1]}=1"
                      for l in range(20)) and "VDDIO_tx_s21" in s["measurements"][20]["spice"]
              and s["analysis"] == {"kind": "tran", "args": g.COLUMN_TRAN} and s.get("reset") is True)
    by_step = {s["name"]: s for s in steps}
    for m in req["measurements"]:
        s = m["name"].removeprefix("t15_column_")
        refs = re.findall(r"(\w+)\.t_d\d+", m["expr"])
        check(f"{g.COLUMN}: {m['name']} is the spread of its own step's 20 arrivals",
              s in by_step and refs == [s] * 40 and m["expr"].startswith("max(") and " - min(" in m["expr"]
              and m["unit"] == "s" and all(len(c.split(",")) == 2 for c in re.findall(r"(?:max|min)\(([^()]*)\)", m["expr"]))
              and len(re.findall(r"max\(", m["expr"])) + len(re.findall(r"min\(", m["expr"])) == 38)
    check("a changed feed tap changes the step's alter", g.column_feed_alter("end") != g.column_feed_alter("both")
          and g.column_feed_alter("centre") != g.column_feed_alter("both"))
    # ngspice's max and min take two arguments: the spread is a balanced binary tree over
    # the 20 arrivals (19 calls each), never a wider call.
    tree = g.gen_common.balanced_extreme("max", [f"x{i}" for i in range(20)])
    check("the spread's extreme is a balanced tree of two-argument calls",
          tree.count("max(") == 19 and tree.count(",") == 19
          and g.gen_common.balanced_extreme("min", ["a", "b"]) == "min(a, b)"
          and g.gen_common.balanced_extreme("max", ["a"]) == "a")

    # #687: replay the PVT estimate from its two fleet inputs. In the direct
    # nominal control the only change from the diode-loaded port is the
    # replacement of the stack's share of CPAD, exactly once at each bias.
    study = HERE / "records/20261229T091612Z"
    field = json.loads((study / "field.json").read_text())
    replay = subprocess.check_output(
        [sys.executable, "-I", HERE / "t24/estimate_pvt.py", study / "field.json"])
    check("T-24: all archived corner/bias estimates reproduce",
          replay == (study / "pvt-estimate.csv").read_bytes() and len(replay.splitlines()) == 136)
    corner, = json.loads((study / "rx-probe.json").read_text())["corners"]
    vals = {m["name"]: m["value"] for m in corner["measurements"]}
    pin_report = HERE / "records/20261228T045443Z/aib_io_rx.pex.report.json"
    raw = {r["measurement"]: r["extracted_value"] for r in json.loads(pin_report.read_text())["delta"]
           if r["corner_id"] == corner["corner_id"]}
    for step, _ in dt.BIAS:
        check(f"T-24 {step}: nominal raw control matches fleet pin",
              vals[f"{step}.raw_ff"] == raw[f"{step}.t24_cpin_ff"])
        correction = vals[f"{step}.corrected_ff"] - vals[f"{step}.diodes_ff"]
        check(f"T-24 {step}: one field-for-deck substitution in the diode-loaded circuit",
              abs(correction - (field["field_ff"] - field["deck_ff"])) < 0.0002)

    print(f"\n{len(FAILURES)} failure(s)" if FAILURES else "\nall checks passed")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
