#!/usr/bin/env python3
"""Local one-corner diagnostic for T-01 post-layout (issue #577): which cell's parasitics close the eye.

The link-leg campaign (layout/pex/records/20261213T064802Z/) records `t01_bit_errors` = 32 at
mos_ss / 1.080 V / -40 C with every drawn cell extracted, where the schematic reads 0. This probe
reproduces that corner locally and takes the extraction apart:

  swaps      the committed link bench with one drawn cell at a time replaced by its extraction
             (and with all four, the record's own configuration, and with none, its schematic side);
  receiver   the receiver cell's extraction with one class of parasitic cards removed at a time,
             or with the DR-0031 diodes in place of the antenna diodes the GDS still draws;
  schematic  the schematic receiver with the diagnosed wire capacitors added as lumped capacitors.

Each case uses the campaign's klt version and archived `request_link_channel_eye.json`, narrowed
to the one corner and the local backend exactly as `run_pex.sh probe` narrows it, on a staged copy
of the archived `tb_link_channel_eye.cir` whose one `.include` points at the staged DUT. By default
it loads the four extracted decks from `replay/20261213T064802Z/`. With `--reextract` it generates
them from the archived GDS using the campaign's extraction arguments. Both paths read the GDS
from the campaign's Git revision and verify it and all four decks against the campaign's
`layout_sha256` and `netlist_sha256` pins. Each case measures the sample count at each phase
and requires 127 per phase and 2,540 overall. The wire capacitor
values the schematic cases add are read from the extracted netlist's own `C_7` / `C_8` cards.

It is a diagnostic for reading layout/pex/README.md and DR-0041, not a record: one corner, local
ngspice, about one minute per case. T-01's grade of record is the campaign's.

From the repo root, with `PDK_ROOT` set (sim/README.md) and uvx on PATH:

    python3 -I layout/pex/t01_localization_probe.py [--case NAME ...] [--json OUT]
    python3 -I layout/pex/t01_localization_probe.py --selftest     # no klt, PDK or ngspice
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "sim"))
import pvt_full  # noqa: E402  (the one PVT-FULL bundle definition; stdlib only)
sys.path.insert(0, str(ROOT / "sim" / "channel-eye"))
import gen_channel_eye as ce  # noqa: E402

RECORD = HERE / "records" / "20261213T064802Z"      # the link-leg delta campaign
REPLAY = HERE / "replay" / RECORD.name
REQUEST = RECORD / "request_link_channel_eye.json"
LAYOUT = "layout/aib_io_column.gds"
CAMPAIGN_REV = "0be25a769457e1f81ac77f64a2233303d1a38652"
CELLS = ("aib_io_tx", "aib_io_rx", "aib_io_tx_clk", "aib_io_rx_clk")
RX = "aib_io_rx"
CORNER = dict(process="ss", supply_v=1.08, temperature_c=-40)   # the campaign's failing corner
TIMEOUT_S = 900
PHASES = len(ce.t01_phases())
MIRROR = r"(XMl[pn] [^\n]*?)w=4u l=0.25u ng=4"           # aib_rx_data's PMOS mirror load
NETLIST_MOS = "sg13_lv_nmos"


# --- netlist text ----------------------------------------------------------------
def extracted_block(text: str, top: str) -> str:
    """The one `.SUBCKT <top> ... .ENDS <top>` block of an extracted netlist."""
    m = re.search(rf"^\.SUBCKT {re.escape(top)} .*?^\.ENDS {re.escape(top)}\n", text, re.S | re.M)
    if not m:
        raise SystemExit(f"t01_localization_probe: no .SUBCKT {top} in the extracted netlist")
    return m.group(0)


def hybrid(dut: str, blocks: dict) -> str:
    """`benches/link.dut.spice` with the drawn cells named in `blocks` replaced by their extraction."""
    out = dut
    for top, block in blocks.items():
        if top not in CELLS:
            raise SystemExit(f"t01_localization_probe: {top} is not a drawn cell of the link bench")
        pat = rf"^\.subckt {re.escape(top)} .*?^\.ends[ \t]*\n"
        out, n = re.subn(pat, lambda _m, b=block: b, out, flags=re.S | re.M)
        if n != 1:
            raise SystemExit(f"t01_localization_probe: {n} schematic blocks for {top}, expected 1")
    return (".GLOBAL vsubs\n" if blocks else "") + out


def ablate(block: str, drop=(), no_caps=False, short_res=False, diodes=False, short="1e-3") -> str:
    """An extracted receiver block with parasitic cards removed.

    `drop`: regexes the capacitor cards' names must match to be deleted; `no_caps`: every
    capacitor; `short_res`: every star resistor set to `short` ohm; `diodes`: the antenna
    diodes the GDS draws replaced by the DR-0031 `diodevdd_2kv` the schematic instantiates.
    """
    out = []
    for ln in block.splitlines(True):
        if re.match(r"^C", ln) and (no_caps or any(re.match(p, ln) for p in drop)):
            continue
        if short_res and re.match(r"^R(?!vsubs)", ln):
            ln = re.sub(r" [-\d.e+]+\n$", f" {short}\n", ln)
        if diodes and "dpantenna l=4.5U" in ln:
            ln = "XDp1 VDDIO__t10 PAD__t0 VSS diodevdd_2kv m=1\n"
        elif diodes and "dpantenna l=2U" in ln:
            ln = "XDp2 VDDIO__t9 \\$4__t0 VSS diodevdd_2kv m=1\n"
        out.append(ln)
    return "".join(out)


def wire_cap(block: str, card: str) -> float:
    """Farads of the extracted block's capacitor `card` returned to vsubs (e.g. `C_7`)."""
    m = re.search(rf"^{re.escape(card)} \S+ vsubs ([^\s]+)", block, re.M)
    if not m:
        raise SystemExit(f"t01_localization_probe: no {card} card in the extracted receiver")
    return float(m.group(1))


def schematic_receiver(dut: str, caps: dict, mirror_mult: int = 1) -> str:
    """The schematic receiver with `caps` {node: farads} added to ground inside aib_rx_data, and
    its PMOS mirror load widened by `mirror_mult`."""
    m = re.search(r"^\.subckt aib_rx_data .*?^\.ends[ \t]*\n", dut, re.S | re.M)
    if not m:
        raise SystemExit("t01_localization_probe: no schematic aib_rx_data in the DUT")
    orig, blk = m.group(0), m.group(0)
    if mirror_mult != 1:
        blk, n = re.subn(MIRROR, rf"\1w={4 * mirror_mult}u l=0.25u ng={4 * mirror_mult}", blk)
        if n != 2:
            raise SystemExit(f"t01_localization_probe: {n} mirror-load cards matched, expected 2")
    added = "".join(f"Cprobe_{node} {node} 0 {farads}\n" for node, farads in caps.items())
    return dut.replace(orig, blk.replace(".ends", added + ".ends"))


# --- the cases -------------------------------------------------------------------
def drop(*cards):
    return tuple(rf"^{c} " for c in cards)


def cases(dut: str, rx_block: str) -> dict:
    """{name: (group, DUT text)}; `dut` is the committed schematic assembly."""
    c7, c8 = wire_cap(rx_block, "C_7"), wire_cap(rx_block, "C_8")
    out = {"schematic": ("swaps", ())}
    for top in CELLS:
        out[top] = ("swaps", (top,))
    out["link (all four)"] = ("swaps", CELLS)
    rx = lambda **kw: ablate(rx_block, **kw)  # noqa: E731
    out.update({
        "receiver, as extracted": ("receiver", rx()),
        "receiver, no capacitor": ("receiver", rx(no_caps=True)),
        "receiver, no star resistance": ("receiver", rx(short_res=True)),
        "receiver, no C_7": ("receiver", rx(drop=drop("C_7"))),
        "receiver, no C_8": ("receiver", rx(drop=drop("C_8"))),
        "receiver, no C_7 / C_8": ("receiver", rx(drop=drop("C_7", "C_8"))),
        "receiver, no CPAD": ("receiver", rx(drop=drop("CPAD"))),
        "receiver, no C_4 (PADI)": ("receiver", rx(drop=drop("C_4"))),
        "receiver, no C_6 (vrn)": ("receiver", rx(drop=drop("C_6"))),
        "receiver, no CDOUT": ("receiver", rx(drop=drop("CDOUT"))),
        "receiver, no CVDDIO / CVSS": ("receiver", rx(drop=drop("CVDDIO", "CVSS"))),
        "receiver, DR-0031 diodes": ("receiver", rx(diodes=True)),
        "schematic + C_7 / C_8": ("schematic", schematic_receiver(dut, {"d2": c7, "d1": c8})),
        "schematic, mirror x2": ("schematic", schematic_receiver(dut, {}, mirror_mult=2)),
        "schematic + C_7 / C_8, mirror x2": ("schematic",
                                            schematic_receiver(dut, {"d2": c7, "d1": c8}, mirror_mult=2)),
    })
    return out


def select_cases(table: dict, names) -> dict:
    if not names:
        return table
    unknown = sorted(set(names) - table.keys())
    if unknown:
        raise SystemExit("t01_localization_probe: unknown case(s): " + ", ".join(unknown))
    return {name: spec for name, spec in table.items() if name in names}


# --- what runs -------------------------------------------------------------------
def archived_layout(record: dict) -> bytes:
    """Load the original stream, even after the live layout has been redrawn."""
    try:
        stream = subprocess.run(["git", "show", f"{CAMPAIGN_REV}:{LAYOUT}"], cwd=ROOT,
                                capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"t01_localization_probe: cannot read {LAYOUT} at {CAMPAIGN_REV}; "
                         "replay requires a Git checkout with the campaign revision") from exc
    want_layout = record["layout_sha256"]
    got_layout = hashlib.sha256(stream).hexdigest()
    if got_layout != want_layout:
        raise SystemExit(f"t01_localization_probe: {LAYOUT} at {CAMPAIGN_REV} hashes to {got_layout}, "
                         f"expected {want_layout}")
    return stream


def extract(work: Path, layout: Path, klt: list, ex: dict) -> None:
    """Regenerate the four decks in work using the campaign's extraction arguments."""
    labels = [x for role, (layer, dtype) in ex["label_layers"].items()
              for x in ("--label-layer", f"{role}={layer}/{dtype}")]
    for top in sorted(ex["tops"]):
        out = work / f"{top}.spice"
        run = subprocess.run(klt + ["pex", str(layout), "--deck", ex["deck"], "--pdk", ex["pdk"],
                                    "--top", top, "--pins", ",".join(ex["tops"][top]["pins"]),
                                    "--tie-declared-pins", "--rename-declared-pins", *labels,
                                    "--extract-only", "--outdir", str(work / "klt"), "-o", str(out)],
                             capture_output=True, text=True, check=False, timeout=900)
        if run.returncode not in (0, 3, 4) or not out.exists():
            raise SystemExit(f"t01_localization_probe: {top} extraction failed (exit {run.returncode})\n"
                             + run.stderr[-2000:])


def verified_netlists(directory: Path, record: dict) -> dict:
    tops = record["summary"]["channel_eye.pex.report.json"]["tops"]
    texts = {}
    for top in CELLS:
        path = directory / f"{top}.spice"
        try:
            deck = path.read_bytes()
        except OSError as exc:
            raise SystemExit(f"t01_localization_probe: cannot read {path}: {exc}") from exc
        got = hashlib.sha256(deck).hexdigest()
        want = tops[top]["netlist_sha256"]
        if got != want:
            raise SystemExit(f"t01_localization_probe: {path} hashes to {got}, expected {want}")
        texts[top] = deck.decode("ascii")
    return texts


def stage(work: Path, dut: str) -> Path:
    """A bench directory holding the committed bench, the DUT, and the request narrowed to the corner."""
    d = work / "stage"
    if d.exists():
        shutil.rmtree(d)
    d.mkdir()
    shutil.copy(RECORD / "tb_link_channel_eye.cir", d / "tb_link_channel_eye.cir")
    (d / "link.dut.spice").write_text(dut)
    r = json.loads(REQUEST.read_text())
    # Count the same samples used by each archived error expression. Refuse a
    # different generator before using its phase selectors on this archive.
    archived = {m["name"]: m for m in r["measurements"]}
    for m in ce.t01_bit_compare(count_each_phase=True):
        if m["name"].startswith("t01_samples_ph"):
            r["measurements"].append(m)
        elif m != archived.get(m["name"]):
            raise SystemExit(f"t01_localization_probe: {m['name']} differs from the archived request")
    r["corners"]["process"] = [c for c in r["corners"]["process"]
                               if c["name"] == f"mos_{CORNER['process']}"]
    r["corners"]["supply_v"] = {k: [CORNER["supply_v"]] for k in r["corners"]["supply_v"]}
    r["corners"]["temperature_c"] = [CORNER["temperature_c"]]
    r["backend"] = "local"
    r.pop("batch", None)
    r["options"]["keep_artifacts"] = True
    r["options"]["timeout_s"] = TIMEOUT_S
    (d / "request.json").write_text(json.dumps(r, indent=2) + "\n")
    return d


def sample_counts(case: str, measured: dict) -> list:
    """Require one sample per UI at every phase as well as the archived total."""
    def checked(name, expected):
        m = measured.get(name, {})
        if m.get("status") != "pass" or m.get("value") != expected:
            raise SystemExit(f"t01_localization_probe: {case}: {name}={m.get('value')} "
                             f"({m.get('status')}), expected {expected} samples")
        return int(m["value"])

    checked("t01_samples_compared", ce.PERIOD * PHASES)
    return [checked(f"t01_samples_ph{k:02d}", ce.PERIOD) for k in range(PHASES)]


def measure(d: Path, klt: list, case: str) -> dict:
    """Run one corner and return the T-01 counts only with complete sampling coverage."""
    run = subprocess.run(klt + ["sim", str(d / "request.json"), "--backend", "local", "--format", "json",
                                "-o", str(d / "out")], capture_output=True, text=True, check=False,
                         timeout=TIMEOUT_S + 120)
    # Exit 3 includes the measured bit-error failure this probe investigates.
    if run.returncode not in (0, 3):
        raise SystemExit(f"t01_localization_probe: {case}: klt sim failed (exit {run.returncode})\n"
                         + run.stderr[-2000:])
    try:
        report = json.loads(run.stdout)
        corner, = report["corners"]
        measured = {m["name"]: m for m in corner["measurements"]}
        counts = sample_counts(case, measured)
        return {"t01_bit_errors": int(measured["t01_bit_errors"]["value"]),
                "t01_open_phases": int(measured["t01_open_phases"]["value"]),
                "t01_dout_edges_a": int(measured["t01_dout_edges_a"]["value"]),
                "t01_dout_edges_b": int(measured["t01_dout_edges_b"]["value"]),
                "t01_bit_err_ph": [int(measured[f"t01_bit_err_ph{k:02d}"]["value"]) for k in range(PHASES)],
                "t01_samples_ph": counts, "t01_samples_compared": measured["t01_samples_compared"]["value"]}
    except (ValueError, KeyError, TypeError) as e:
        raise SystemExit(f"t01_localization_probe: {case}: incomplete klt sim results (exit {run.returncode})\n"
                         + run.stderr[-2000:]) from e


def run(args) -> int:
    if not (Path(os.environ.get("PDK_ROOT", "")) / "ihp-sg13g2/libs.tech/ngspice").is_dir():
        print("t01_localization_probe.py: no sg13g2 PDK under PDK_ROOT; source sim/harness/env.sh",
              file=sys.stderr)
        return 2
    record = json.loads((RECORD / "record.json").read_text())
    stream = archived_layout(record)
    report = json.loads((RECORD / "channel_eye.pex.report.json").read_text())
    klayout_version = report["provenance"]["klayout_version"]
    klt = ["uvx", "--from", f"klayout-tools=={record['klt_version']}",
           "--with", f"klayout=={klayout_version}", "klt"]
    dut = (RECORD / "link.dut.spice").read_text()
    with tempfile.TemporaryDirectory(prefix="t01-localization-") as tmp:
        work = Path(tmp)
        directory = REPLAY
        if args.reextract:
            layout = work / Path(LAYOUT).name
            layout.write_bytes(stream)
            extract(work, layout, klt, json.loads((RECORD / "extraction.json").read_text()))
            directory = work
        texts = verified_netlists(directory, record)
        table = select_cases(cases(dut, extracted_block(texts[RX], RX)), args.case)
        results = {}
        print(f"layout {record['layout_sha256'][:8]}..., klt {record['klt_version']}, corner "
              f"mos_{CORNER['process']} / {CORNER['supply_v']:g} V / {CORNER['temperature_c']:g} C; "
              f"errors per sampling phase 00..{PHASES - 1}")
        print(f"{'case':38s} {'errors':>6s} {'open':>4s} {'edges a/b':>10s}  phases")
        for name, (group, spec) in table.items():
            if group == "swaps":
                staged = hybrid(dut, {t: extracted_block(texts[t], t) for t in spec})
            elif group == "receiver":
                staged = hybrid(dut, {RX: spec})
            else:
                staged = spec
            row = {"group": group, **measure(stage(work, staged), klt, name)}
            results[name] = row
            print(f"{name:38s} {row['t01_bit_errors']:6d} {row['t01_open_phases']:4d} "
                  f"{row['t01_dout_edges_a']:4d}/{row['t01_dout_edges_b']:<5d} "
                  + " ".join(f"{e:2d}" for e in row["t01_bit_err_ph"]), flush=True)
        if args.json:
            ok = (CORNER["supply_v"] in pvt_full.SUPPLY_V
                  and CORNER["temperature_c"] in pvt_full.TEMPERATURE_C
                  and f"mos_{CORNER['process']}" in {p["name"] for p in pvt_full.process()})
            doc = {"record": "t01-localization-probe", "item": "7.analog", "diagnostic": True,
                   "klt_version": record["klt_version"], "klayout_version": klayout_version,
                   "layout_sha256": record["layout_sha256"],
                   "netlist_source": "reextracted" if args.reextract else REPLAY.relative_to(ROOT).as_posix(),
                   "request": REQUEST.relative_to(ROOT).as_posix(),
                   "request_sha256": hashlib.sha256(REQUEST.read_bytes()).hexdigest(),
                   "request_modifications": {"corners": "narrowed to mos_ss, every supply 1.080 V, -40 C",
                                             "backend": "local", "batch": "removed",
                                             "measurements_added": "t01_samples_ph00 through t01_samples_ph19",
                                             "options.keep_artifacts": True, "options.timeout_s": TIMEOUT_S},
                   "netlist_sha256": {t: hashlib.sha256(texts[t].encode()).hexdigest() for t in sorted(texts)},
                   "corner": CORNER, "corner_is_pvt_full": ok, "cases": results}
            Path(args.json).write_text(json.dumps(doc, indent=2) + "\n")
    return 0


# --- the offline self-test -------------------------------------------------------
def selftest() -> int:
    """Exercise the DUT builder, ablations and sample coverage without klt, PDK or ngspice."""
    dut = (RECORD / "link.dut.spice").read_text()
    fake = {top: f".SUBCKT {top} P1 P2\nX$1 a b c d {NETLIST_MOS} L=0.13U W=1U\nC_7 n7 vsubs 2.0e-15\n"
                 f"C_8 n8 vsubs 3.0e-15\nCPAD P1 vsubs 9e-14\nR_7_t0 n7__t0 n7 0.5\n"
                 f"X$49 P1__t0 VDDIO__t10 dpantenna l=4.5U w=4.5U\nX$48 P2__t0 VDDIO__t9 dpantenna l=2U w=2U\n"
                 f"Rvsubs_dctie vsubs 0 1e+12\n.ENDS {top}\n" for top in CELLS}
    h = hybrid(dut, {})
    assert h == dut, "no cell selected: the schematic assembly, byte for byte"
    h = hybrid(dut, {RX: fake[RX]})
    assert h.startswith(".GLOBAL vsubs\n") and h.count(".GLOBAL vsubs") == 1
    assert fake[RX] in h and ".subckt aib_io_rx DOUT PAD" not in h
    assert all(f".subckt {t} " in h for t in CELLS if t != RX), "the other drawn cells stay schematic"
    assert h.count(".subckt aib_pad_esd ") == 1 and h.count(".subckt aib_rx_data ") == 1, "item 1 cells untouched"
    h = hybrid(dut, fake)
    assert h.count(".SUBCKT ") == 4 and ".subckt aib_io_" not in h
    try:
        hybrid(dut, {"aib_pad_esd": ""})
    except SystemExit:
        pass
    else:
        raise AssertionError("a cell that is not a drawn cell must be refused")
    a = ablate(fake[RX])
    assert a == fake[RX], "no switch: the block as given"
    a = ablate(fake[RX], no_caps=True)
    assert not any(ln.startswith("C") for ln in a.splitlines()) and "R_7_t0 n7__t0 n7 0.5" in a
    a = ablate(fake[RX], drop=drop("C_7", "C_8"))
    assert "CPAD P1 vsubs 9e-14" in a and "C_7 " not in a and "C_8 " not in a
    a = ablate(fake[RX], short_res=True)
    assert "R_7_t0 n7__t0 n7 1e-3\n" in a and "Rvsubs_dctie vsubs 0 1e+12" in a, "the DC tie is not a star resistor"
    a = ablate(fake[RX], diodes=True)
    assert "diodevdd_2kv" in a and "dpantenna" not in a
    assert wire_cap(fake[RX], "C_7") == 2e-15 and wire_cap(fake[RX], "C_8") == 3e-15
    s = schematic_receiver(dut, {"d1": 2.706568e-15})
    assert "Cprobe_d1 d1 0 2.706568e-15\n.ends" in s and s.count("Cprobe_") == 1 and s != dut
    s = schematic_receiver(dut, {}, mirror_mult=2)
    assert s.count("w=8u l=0.25u ng=8") == 2 and s != dut
    table = cases(dut, fake[RX])
    for removed, retained in (("C_7", "C_8"), ("C_8", "C_7")):
        block = table[f"receiver, no {removed}"][1]
        assert removed + " " not in block and retained + " " in block
    assert select_cases(table, None) == table
    assert list(select_cases(table, [RX])) == [RX]
    try:
        select_cases(table, [RX, "receiver, no capacitors"])
    except SystemExit as exc:
        assert "receiver, no capacitors" in str(exc)
    else:
        raise AssertionError("unknown cases must fail even alongside valid names")
    assert {g for g, _ in table.values()} == {"swaps", "receiver", "schematic"}
    names = list(table)
    assert len(names) == len(set(names)) and "schematic + C_7 / C_8" in names
    assert "Cprobe_d2 d2 0 2e-15\nCprobe_d1 d1 0 3e-15" in table["schematic + C_7 / C_8"][1]

    with tempfile.TemporaryDirectory() as tmp:
        staged = json.loads((stage(Path(tmp), dut) / "request.json").read_text())
        record = json.loads((RECORD / "record.json").read_text())
        archived_layout(record)
        try:
            archived_layout({**record, "layout_sha256": "0" * 64})
        except SystemExit as exc:
            assert CAMPAIGN_REV in str(exc) and "hashes to" in str(exc)
        else:
            raise AssertionError("accepted a stream that differs from the link campaign")
        decks = verified_netlists(REPLAY, record)
        for top, deck in decks.items():
            (Path(tmp) / f"{top}.spice").write_text(deck)
        # Even a receiver-only replay must reject a changed clock deck.
        changed = Path(tmp) / "aib_io_tx_clk.spice"
        with changed.open("a") as f:
            f.write("* changed\n")
        try:
            verified_netlists(Path(tmp), record)
        except SystemExit as exc:
            assert changed.name in str(exc) and "hashes to" in str(exc)
        else:
            raise AssertionError("accepted a deck that differs from the link campaign")
    original = json.loads(REQUEST.read_text())["measurements"]
    assert staged["measurements"][:len(original)] == original
    counters = staged["measurements"][len(original):]
    assert [m["name"] for m in counters] == [f"t01_samples_ph{k:02d}" for k in range(20)]
    samples = {m["name"]: {"status": "pass", "value": 127.0} for m in counters}
    samples["t01_samples_compared"] = {"status": "pass", "value": 2540.0}
    assert sample_counts(RX, samples) == [127] * 20
    # A short phase and a long phase can still give the expected total.
    for bad in ({"t01_samples_compared": {"status": "fail", "value": 2540}},
                {"t01_samples_compared": {"status": "pass", "value": 2539}},
                {"t01_samples_ph05": {"status": "pass", "value": 126},
                 "t01_samples_ph06": {"status": "pass", "value": 128}},
                {"t01_samples_ph08": {}}):
        try:
            sample_counts(RX, {**samples, **bad})
        except SystemExit as exc:
            assert RX in str(exc) and next(iter(bad)) in str(exc)
        else:
            raise AssertionError(f"accepted incomplete coverage: {bad}")
    print(f"t01_localization_probe.py --selftest: ok ({len(table)} cases, "
          f"{sum(1 for g, _ in table.values() if g == 'receiver')} receiver ablations)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--case", action="append", help="run only the named case(s); default: every case")
    ap.add_argument("--reextract", action="store_true", help="regenerate the replay decks from the GDS in a temporary directory")
    ap.add_argument("--json", help="also write the results and their provenance to this path")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    return selftest() if args.selftest else run(args)


if __name__ == "__main__":
    sys.exit(main())
