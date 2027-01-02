#!/usr/bin/env python3
"""Few-corner probe of T-01's DOUT sampling eye on a candidate data receiver (issue #591).

DR-0041 localizes the post-layout T-01 failure to two wire capacitors of the extracted data
receiver: 2.29 fF at `d2` (the PMOS mirror's diode-connected node) and 2.71 fF at `d1` (the
input pair's output). This probe measures the committed CH-3MM-RC bench, the item 5 channel-eye
request and its T-01 sampling grid unchanged, with a candidate `aib_rx_data` in place of the
committed one and the diagnosed capacitance added to ground inside the cell:

  python3 -I sim/channel-eye/t01_rx_margin_probe.py                                    # committed receiver, binding corner
  python3 -I sim/channel-eye/t01_rx_margin_probe.py --caps d2=2.35f,d1=2.74f            # the issue #591 fixture on it
  python3 -I sim/channel-eye/t01_rx_margin_probe.py --rx cand.spice --caps d2=2.35f,d1=2.76f \\
      --corner ss:1.08:-40 --corner sf:1.08:-40 --backend batch                 # a candidate, on the fleet
  python3 -I sim/channel-eye/t01_rx_margin_probe.py --rx cand.spice --caps d2=2.35f,d1=2.76f \\
      --backend batch --json probe.json --report report.json --keep --corner <15 corners>   # all 45, kept

The third names one corner on each of the 5 processes for each of 3 (supply, temperature) pairs,
which cross to PVT-FULL's 45; `--report` keeps klt's own JSON (every committed measurement of
every corner, so a candidate's reach beyond T-01 can be read) and `--keep` the staged bench.

It stages a copy of the bench tree under sim/build/ (gitignored) with the candidate receiver in
place of design/aib_rx_data.spice and adds the per-phase sample counters of the T-01 grade, so a
short phase cannot read as an open one. The committed measurements themselves are not touched:
`t01_bit_errors` here is the item 5 measurement, per corner.

One corner runs on the local ngspice (`--backend local`, the default; about half a minute on an
idle host). Two or more corners are a grid and go to the batch fleet (`--backend batch`, with
`--wait-for-capacity 600`); the corners named are the product of their processes, supplies and
temperatures.

It is a diagnostic, not a record: few corners. The 45-corner grade of record is the batch family
(`run_channel_eye.sh`). Needs PDK_ROOT (source sim/harness/env.sh) and uvx.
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
SIM = HERE.parent
ROOT = SIM.parent
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(HERE))
import pvt_full  # noqa: E402  (the one PVT-FULL bundle definition; stdlib only)
import gen_channel_eye as ce  # noqa: E402

REQUEST = HERE / "request_ch_1g.json"
KLT_VERSION = (ROOT / "signoff" / "KLT_VERSION").read_text().strip()
PHASES = len(ce.t01_phases())
LOCAL_TIMEOUT_S = 1800
BATCH_TIMEOUT_S = 400      # the spread request's value until #713 (232 s since): ~18x the measured ~22 s per corner
CAPACITY_WAIT_S = 600
STAGED = ("spec/channel/channel_rc.cir", "design/aib_tx_data.spice", "design/aib_rx_inv.spice",
          "design/aib_pad_esd.spice", "sim/harness/channel_link.inc", "sim/channel-eye/tb_ch.cir",
          "sim/channel-eye/tb_body.inc", "sim/channel-eye/prbs7_stim.inc")
RX = "design/aib_rx_data.spice"
SUBCKT = re.compile(r"^\.subckt aib_rx_data .*?^\.ends[ \t]*\n", re.S | re.M)
# Lane A's receiver: Xrx inside `lane` inside Xa (ngspice names it xa.xrx). Report-only; the probe's own rows.
DIAG = {
    "diag_vrn_v": ("v(xa.xrx.vrn)", "avg", "V"),
    "diag_s1_v": ("v(xa.xrx.s1)", "avg", "V"),
    "diag_rx_supply_a": ("-i(vdd_arx)", "avg", "A"),
    "diag_d1_max_v": ("v(xa.xrx.d1)", "max", "V"),
    "diag_d1_min_v": ("v(xa.xrx.d1)", "min", "V"),
    "diag_d2_max_v": ("v(xa.xrx.d2)", "max", "V"),
    "diag_d2_min_v": ("v(xa.xrx.d2)", "min", "V"),
}


def parse_caps(text):
    """{node: farads} from `d2=2.35f,d1=2.74f`; SPICE scale suffixes f,p,n,u,m,k and plain farads."""
    out = {}
    for item in filter(None, (s.strip() for s in (text or "").split(","))):
        node, _, value = item.partition("=")
        m = re.fullmatch(r"([0-9.]+(?:e[+-]?\d+)?)([fpnumk]?)", value.strip(), re.I)
        if not m or not node.strip():
            raise SystemExit(f"t01_rx_margin_probe: bad capacitor '{item}' (node=VALUE[f|p|n|u|m])")
        scale = {"": 1, "f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3}[m.group(2).lower()]
        out[node.strip()] = float(m.group(1)) * scale
    return out


def parse_corner(text):
    """`ss:1.08:-40` -> the corner dict; values must be PVT-FULL points."""
    try:
        p, v, t = text.split(":")
        v, t = float(v), float(t)
    except ValueError:
        p, v, t = None, None, None
    if p not in pvt_full.PROCESS or v not in pvt_full.SUPPLY_V or t not in pvt_full.TEMPERATURE_C:
        raise SystemExit(f"t01_rx_margin_probe: {text} is not a PVT-FULL corner (process:supply:temp)")
    return dict(process=p, supply_v=v, temperature_c=t)


def corner_name(corner):
    """`ss/1.08V/-40C`, the label sim/harness/row_summary.py gives a corner."""
    return f"{corner['process']}/{corner['supply_v']:g}V/{corner['temperature_c']:g}C"


def receiver(text, caps):
    """The candidate `aib_rx_data` block with `caps` {node: farads} added to ground inside it."""
    m = SUBCKT.search(text)
    if not m:
        raise SystemExit("t01_rx_margin_probe: no .subckt aib_rx_data in the candidate")
    added = "".join(f"Cfix_{node} {node} 0 {farads:.6g}\n" for node, farads in caps.items())
    return text[:m.start()] + m.group(0).replace(".ends", added + ".ends") + text[m.end():]


def stage(work: Path, rx_text: str):
    """A bench tree under `work` holding the committed bench and the candidate receiver."""
    if work.exists():
        shutil.rmtree(work)
    for rel in STAGED + (RX,):
        (work / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, work / rel)
    (work / RX).write_text(rx_text)


def request(corners, backend, diagnose):
    """The committed CH request narrowed to `corners`, on `backend`, with the per-phase sample counters.

    The committed T-01 measurements are compared against the generator and refused if they
    differ, so the probe's `t01_bit_errors` is the item 5 measurement.
    """
    r = json.loads(REQUEST.read_text())
    archived = {m["name"]: m for m in r["measurements"]}
    n = f"length({ce.native('time')})"
    t = ce.native("time")
    win = f"({t}[1,{n}-1] ge {ce.T0_NS}e-9)*({t}[1,{n}-1] lt {ce.T1_NS}e-9)"
    for m in ce.t01_bit_compare():
        if m["name"].startswith("t01_bit_err_ph"):
            k = int(m["name"][-2:])
            s = ce.t01_phases()[k]
            sel = f"((({t}*1e12)%1000)[1,{n}-1] ge {s:g})*((({t}*1e12)%1000)[0,{n}-2] lt {s:g})"
            r["measurements"].append(ce.meas(f"t01_samples_ph{k:02d}", spec_row="T-01", unit="count",
                                             expr=f"mean({sel}*{win})*({n}-1)"))
        elif m != archived.get(m["name"]):
            raise SystemExit(f"t01_rx_margin_probe: {m['name']} differs from the committed request")
    if diagnose:
        for name, (expr, fn, unit) in DIAG.items():
            r["measurements"].append(ce.meas(name, unit=unit,
                                             spice=f".meas tran {name} {fn.upper()} par('{expr}') "
                                                   f"FROM={ce.T0_NS}n TO={ce.T1_NS}n"))
    order = list(pvt_full.PROCESS)
    procs = sorted({c["process"] for c in corners}, key=order.index)
    volts = sorted({c["supply_v"] for c in corners})
    temps = sorted({c["temperature_c"] for c in corners})
    r["corners"]["process"] = [p for p in r["corners"]["process"] if p["name"] in {f"mos_{p_}" for p_ in procs}]
    r["corners"]["supply_v"] = {k: volts for k in r["corners"]["supply_v"]}
    r["corners"]["temperature_c"] = temps
    r["backend"] = backend
    r.pop("batch", None)
    r["options"].pop("keep_artifacts", None)
    if backend == "local":
        r["options"]["keep_artifacts"] = True
    r["options"]["timeout_s"] = LOCAL_TIMEOUT_S if backend == "local" else BATCH_TIMEOUT_S
    return r


def sample_counters(measured):
    """Require one sample per UI at every phase, as the grade's `t01_samples_compared` total does."""
    bad = [(k, measured.get(f"t01_samples_ph{k:02d}", {})) for k in range(PHASES)
           if measured.get(f"t01_samples_ph{k:02d}", {}).get("status") != "pass"
           or measured[f"t01_samples_ph{k:02d}"].get("value") != ce.PERIOD]
    if bad:
        k, m = bad[0]
        raise ValueError(f"t01_samples_ph{k:02d}={m.get('value')} ({m.get('status')}), expected {ce.PERIOD} samples")


def row_of(corner, want):
    """One corner's T-01 counts and diagnostic rows, checked for complete sampling."""
    measured = {m["name"]: m for m in corner["measurements"]}
    try:
        sample_counters(measured)
        row = {"t01_bit_errors": int(measured["t01_bit_errors"]["value"]),
               "t01_open_phases": int(measured["t01_open_phases"]["value"]),
               "t01_dout_edges_a": int(measured["t01_dout_edges_a"]["value"]),
               "t01_dout_edges_b": int(measured["t01_dout_edges_b"]["value"]),
               "t01_bit_err_ph": [int(measured[f"t01_bit_err_ph{k:02d}"]["value"]) for k in range(PHASES)]}
        for name in DIAG:
            if measured.get(name, {}).get("value") is not None:
                row[name] = measured[name]["value"]
    except (ValueError, KeyError, TypeError) as e:
        raise SystemExit(f"t01_rx_margin_probe: {want}: incomplete results: {e}") from e
    proc = corner["process"].removeprefix("mos_")
    return f"{proc}/{corner['supply_v']['vdd_arx']:g}V/{corner['temperature_c']:g}C", row


def measure(d: Path, klt: list, backend: str, want: list, report_path: Path = None) -> dict:
    """Run the staged request and return {corner name: row} for exactly the corners `want` names.

    `report_path`, when given, receives klt's own JSON report: every committed measurement of
    every corner, which is what shows a candidate's effect on the rows beside T-01 (T-16, T-18,
    T-26).
    """
    cmd = klt + ["sim", str(d / "request.json"), "--backend", backend, "--format", "json", "-o", str(d / "out")]
    if backend == "batch":
        cmd += ["--wait-for-capacity", str(CAPACITY_WAIT_S)]
    run = subprocess.run(cmd, capture_output=True, text=True, check=False,
                         timeout=(LOCAL_TIMEOUT_S + 120) if backend == "local" else 7200)
    # Exit 3 includes the measured bit-error failure this probe investigates.
    if run.returncode not in (0, 3):
        raise SystemExit(f"t01_rx_margin_probe: klt sim failed (exit {run.returncode})\n" + run.stderr[-3000:]
                         + run.stdout[-3000:])
    try:
        report = json.loads(run.stdout)
    except ValueError as e:
        raise SystemExit("t01_rx_margin_probe: klt sim printed no report\n" + run.stderr[-3000:]) from e
    if report_path is not None:
        Path(report_path).write_text(run.stdout)
    got = dict(row_of(c, w) for c, w in zip(report["corners"], want))
    if [corner_name(c) for c in want] != list(got):
        raise SystemExit(f"t01_rx_margin_probe: klt sim returned {list(got)}, expected {[corner_name(c) for c in want]}")
    return got


def grid_of(corners, backend):
    """The PVT-FULL corners `corners` names: the product of their processes, supplies and temperatures.

    Refused for `local` unless it is exactly one corner: a grid is the fleet's, not this host's.
    """
    grid = [dict(process=p, supply_v=v, temperature_c=t)
            for p in pvt_full.PROCESS for v in pvt_full.SUPPLY_V for t in pvt_full.TEMPERATURE_C
            if any(c["process"] == p for c in corners) and any(c["supply_v"] == v for c in corners)
            and any(c["temperature_c"] == t for c in corners)]
    if backend == "local" and len(grid) != 1:
        raise SystemExit("t01_rx_margin_probe: --backend local takes one corner; two or more are a grid: --backend batch")
    return grid


def selftest() -> int:
    """Exercise the fixture, the request narrowing and the coverage check. No klt, PDK or ngspice."""
    assert parse_caps("") == {}
    def near(got, want):
        return list(got) == list(want) and all(abs(got[k] - want[k]) < 1e-30 for k in want)
    assert near(parse_caps("d2=2.35f,d1=2.74f"), {"d2": 2.35e-15, "d1": 2.74e-15})
    assert near(parse_caps("a=1p, b=2.5e-16 ,c=100"), {"a": 1e-12, "b": 2.5e-16, "c": 100.0})
    for bad in ("d1", "d1=2x", "d1=", "=2f"):
        try:
            parse_caps(bad)
        except SystemExit as exc:
            assert bad in str(exc)
        else:
            raise AssertionError(f"accepted bad capacitor spec {bad!r}")
    text = (ROOT / RX).read_text()
    staged = receiver(text, {"d2": 2.35e-15, "d1": 2.74e-15})
    assert "Cfix_d2 d2 0 2.35e-15\nCfix_d1 d1 0 2.74e-15\n.ends" in staged
    assert staged.count(".subckt aib_rx_data") == 1 and receiver(text, {}) == text
    assert "** klt-netlist-inputs" in staged, "the header is kept: the candidate is the staged cell file"
    try:
        receiver("** no receiver here\n", {})
    except SystemExit as exc:
        assert "aib_rx_data" in str(exc)
    else:
        raise AssertionError("a candidate without aib_rx_data must be refused")
    for bad in ("ss:1.0:-40", "tt:1.08:0", "xx:1.08:-40", "ss:1.08"):
        try:
            parse_corner(bad)
        except SystemExit:
            pass
        else:
            raise AssertionError(f"accepted off-grid corner {bad!r}")
    binding = [parse_corner("ss:1.08:-40")]
    assert [corner_name(c) for c in binding] == ["ss/1.08V/-40C"]
    one = request(binding, "local", False)
    assert one["backend"] == "local" and "batch" not in one and one["options"]["keep_artifacts"] is True
    assert one["options"]["timeout_s"] == LOCAL_TIMEOUT_S
    assert [p["name"] for p in one["corners"]["process"]] == ["mos_ss"]
    assert set(map(tuple, one["corners"]["supply_v"].values())) == {(1.08,)}
    assert one["corners"]["temperature_c"] == [-40]
    names = [m["name"] for m in one["measurements"]]
    committed = [m["name"] for m in json.loads(REQUEST.read_text())["measurements"]]
    assert names[:len(committed)] == committed, "the committed measurements lead, unchanged"
    assert [n for n in names[len(committed):]] == [f"t01_samples_ph{k:02d}" for k in range(PHASES)]
    named = [parse_corner(c) for c in ("ss:1.08:-40", "sf:1.08:27", "fs:1.08:27")]
    three = request(named, "batch", True)
    assert three["backend"] == "batch" and "keep_artifacts" not in three["options"]
    assert three["options"]["timeout_s"] == BATCH_TIMEOUT_S
    assert [p["name"] for p in three["corners"]["process"]] == ["mos_ss", "mos_sf", "mos_fs"]
    assert three["corners"]["temperature_c"] == [-40, 27]
    assert [corner_name(c) for c in grid_of(named, "batch")] == [
        "ss/1.08V/-40C", "ss/1.08V/27C", "sf/1.08V/-40C", "sf/1.08V/27C", "fs/1.08V/-40C", "fs/1.08V/27C"]
    extra = [m["name"] for m in three["measurements"][len(committed) + PHASES:]]
    assert extra == list(DIAG) and all(m["spice"].startswith(".meas tran ") for m in three["measurements"][-len(DIAG):])
    try:
        grid_of([parse_corner(c) for c in ("ss:1.08:-40", "sf:1.08:27")], "local")
    except SystemExit as exc:
        assert "--backend batch" in str(exc)
    else:
        raise AssertionError("a local grid must be refused")
    # A complete phase reads its row; a short phase and a failed total are refused, not read as open.
    def report(ph, status="pass", value=ce.PERIOD):
        meas = [{"name": f"t01_bit_err_ph{k:02d}", "value": float(ph[k])} for k in range(PHASES)]
        meas += [{"name": f"t01_samples_ph{k:02d}", "value": float(value), "status": status} for k in range(PHASES)]
        meas += [{"name": n, "value": v} for n, v in (("t01_bit_errors", 0.0), ("t01_open_phases", 3.0),
                                                     ("t01_dout_edges_a", 57.0), ("t01_dout_edges_b", 57.0))]
        return {"process": "mos_ss", "supply_v": {"vdd_arx": 1.08}, "temperature_c": -40.0, "measurements": meas}
    ph = [0] * 3 + [64] * 17
    name, row = row_of(report(ph), "x")
    assert name == "ss/1.08V/-40C" and row["t01_bit_errors"] == 0 and row["t01_open_phases"] == 3
    assert row["t01_bit_err_ph"] == ph and "diag_vrn_v" not in row
    for bad in (report(ph, value=126), report(ph, status="fail")):
        try:
            row_of(bad, "the probe")
        except SystemExit as exc:
            assert "t01_samples_ph00" in str(exc) and "the probe" in str(exc)
        else:
            raise AssertionError("accepted incomplete sampling coverage")
    # --report keeps klt's own report, every measurement, beside the T-01 rows (a stubbed klt).
    fake = json.dumps({"corners": [report(ph)]})
    real_run = subprocess.run
    subprocess.run = lambda *a, **k: subprocess.CompletedProcess(a, 0, fake, "")
    try:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "report.json"
            got = measure(Path(td), ["klt"], "local", [parse_corner("ss:1.08:-40")], out)
            assert got == {"ss/1.08V/-40C": row} and out.read_text() == fake
    finally:
        subprocess.run = real_run
    print(f"t01_rx_margin_probe.py --selftest: ok ({PHASES} phases, {len(DIAG)} diagnostic rows)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rx", default=str(ROOT / RX), help="spice file carrying the candidate aib_rx_data")
    ap.add_argument("--caps", default="", help="capacitors added to ground inside the receiver, e.g. d2=2.35f,d1=2.74f")
    ap.add_argument("--corner", action="append", help="PVT-FULL corner as process:supply:temp; repeatable (default ss:1.08:-40)")
    ap.add_argument("--backend", choices=("local", "batch"), default="local",
                    help="local for one corner (default); batch for two or more")
    ap.add_argument("--diagnose", action="store_true", help="add report-only operating-point rows of lane A's receiver")
    ap.add_argument("--json", help="also write the results and their provenance to this path")
    ap.add_argument("--report", help="also write klt's own JSON report (every measurement, every corner) to this path")
    ap.add_argument("--keep", action="store_true", help="leave the staged bench tree and its artifacts in place")
    ap.add_argument("--work", default="t01-rx-margin-probe",
                    help="name of the staging directory under sim/build/ (give two concurrent probes different names)")
    ap.add_argument("--selftest", action="store_true", help="exercise the fixture, request and coverage check; run nothing")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if not (Path(os.environ.get("PDK_ROOT", "")) / "ihp-sg13g2/libs.tech/ngspice").is_dir():
        print("t01_rx_margin_probe.py: no sg13g2 PDK under PDK_ROOT; source sim/harness/env.sh", file=sys.stderr)
        return 2
    corners = [parse_corner(c) for c in (args.corner or ["ss:1.08:-40"])]
    grid = grid_of(corners, args.backend)
    rx_text = Path(args.rx).read_text()
    caps = parse_caps(args.caps)
    klt = ["uvx", "--from", f"klayout-tools=={KLT_VERSION}", "klt"]
    staged = receiver(rx_text, caps)
    work = SIM / "build" / args.work
    stage(work, staged)
    d = work / "sim" / "channel-eye"
    (d / "request.json").write_text(json.dumps(request(grid, args.backend, args.diagnose), indent=2) + "\n")
    label = Path(args.rx).name + (f" + {args.caps}" if caps else "")
    print(f"klt {KLT_VERSION}, {args.backend}; receiver {label}; errors per sampling phase 00..{PHASES - 1}", flush=True)
    print(f"{'corner':22s} {'errors':>6s} {'open':>4s} {'edges a/b':>10s}  phases", flush=True)
    results = {}
    try:
        results = measure(d, klt, args.backend, grid, args.report)
        for name, row in results.items():
            print(f"{name:22s} {row['t01_bit_errors']:6d} {row['t01_open_phases']:4d} "
                  f"{row['t01_dout_edges_a']:4d}/{row['t01_dout_edges_b']:<5d} "
                  + " ".join(f"{e:2d}" for e in row["t01_bit_err_ph"]), flush=True)
    finally:
        if args.json:
            Path(args.json).write_text(json.dumps({
                "record": "t01-rx-margin-probe", "diagnostic": True, "klt_version": KLT_VERSION, "backend": args.backend,
                "request": REQUEST.relative_to(ROOT).as_posix(),
                "request_sha256": hashlib.sha256(REQUEST.read_bytes()).hexdigest(),
                "receiver_sha256": hashlib.sha256(staged.encode()).hexdigest(),
                "receiver_source": args.rx, "caps_f": caps, "corners": results}, indent=2) + "\n")
        if not args.keep:
            shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
