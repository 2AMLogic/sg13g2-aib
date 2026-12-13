#!/usr/bin/env python3
"""Local one-corner diagnostic: how the extracted T-24 depends on the bench's substrate reference.

The deck's ground capacitors hang off a synthesized substrate net, `vsubs`, which the
extraction ties to ground through 1e12 ohm: a DC reference, not an AC one. The pin
capacitance an AC analysis reads on an extracted netlist therefore depends on what else
shares `vsubs`. Another instance of the extracted cell in the same bench, with a pad of its
own at AC ground, returns part of the measured pad's capacitance to ground. The committed
T-24 benches hold two RX instances and three TX instances, and neither states a substrate tie.

For each leg this extracts the committed stream once (the flags of `benches/extraction.json`),
then runs the same netlist at tt / 1.200 V / 27 C in four benches and prints the pin
capacitance each reads, with the share that flows through the measured pad's own ground
capacitor `CPAD`: the committed bench as recorded; the pin sub-bench alone; the pin sub-bench
with `vsubs` held at 0 V AC; and the pin sub-bench alone with `CPAD` deleted. The first row
equals the record's extracted value at that corner, which is what says the probe runs the
netlist the fleet ran. It is a diagnostic for reading `layout/pex/README.md`, not a record:
one extraction per leg, one corner, local ngspice.

The pin capacitance is the committed T-24 measurement: the single-point AC sweep and the
current-to-femtofarad conversion, for the pad's own current and for the share through the
measured pad's `CPAD`, are `gen_common.cap_ac` -- the same frequency the committed PEX
requests sweep at (#513), so the first row stays the record's value when that moves.

    source sim/harness/env.sh
    python3 -I layout/pex/t24_reference_probe.py
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "sim"))
import gen_common  # noqa: E402

PD = Path(os.environ.get("PDK_ROOT", "")) / "ihp-sg13g2/libs.tech/ngspice"
MEASURED = {"aib_io_rx": "Xrx_p", "aib_io_tx": "Xtx_p"}
SPLIT = {"aib_io_rx": "* -- hysteresis", "aib_io_tx": "* -- tristated pin"}
PIN_FIRST = {"aib_io_rx": True, "aib_io_tx": False}
CASES = (("committed bench", "as recorded", False, False),
         ("pin sub-bench alone", "floating", False, False),
         ("pin sub-bench alone", "0 V AC", True, False),
         ("pin sub-bench alone, `CPAD` deleted", "floating", False, True))
BIASES = (0, 0.5, 1)
LIBS = (("cornerMOSlv.lib", "mos_tt"), ("cornerRES.lib", "res_typ"), ("cornerDIO.lib", "dio_tt"))
OSDI = ("psp103", "psp103_nqs", "r3_cmc", "mosvar")


def extract(top: str, out: Path, ex: dict) -> Path:
    """One local `klt pex --extract-only` with the `benches/extraction.json` flags (exit 4)."""
    pin = (ROOT / "signoff/KLT_VERSION").read_text().strip()
    klt = ["uvx", "--from", f"klayout-tools=={pin}", "klt"]
    labels = [x for role, (layer, dtype) in ex["label_layers"].items()
              for x in ("--label-layer", f"{role}={layer}/{dtype}")]
    netlist = out / f"{top}.spice"
    subprocess.run(klt + ["pex", str(HERE / ex["layout"]), "--deck", ex["deck"], "--pdk", ex["pdk"],
                          "--top", top, "--pins", ",".join(ex["tops"][top]["pins"]),
                          "--tie-declared-pins", "--rename-declared-pins", *labels,
                          "--outdir", str(out / "klt"), "--extract-only", "-o", str(netlist)],
                   capture_output=True, text=True, check=False, timeout=600)
    return netlist


def netlist_text(src: str, top: str, tie: bool, nocap: bool) -> str:
    """The netlist with `vsubs` tied or not, and a sense source in, or instead of, `CPAD`."""
    text = src.replace("CPAD PAD vsubs ", "CPAD cps vsubs ").replace(
        f".ENDS {top}", f"Vsense PAD cps dc 0\n.ENDS {top}")
    if nocap:
        text = re.sub(r"CPAD cps vsubs [^\n]+\n", "", text)
    if tie:
        text = text.replace("Rvsubs_dctie vsubs 0 1e+12", "Vsub vsubs 0 dc 0")
    return text


def benches(top: str) -> dict:
    """The committed bench body, AC stimulus on, and the pin sub-bench alone."""
    text = (HERE / f"benches/tb_dc_static_{top}.cir").read_text().split("\n\n", 1)[1]
    text = text.replace(f'.include "{top}.dut.spice"', "").replace(
        "Vacp pad_p pb dc 0 ac 0", "Vacp pad_p pb dc 0 ac 1")
    pin, _, other = text.partition(SPLIT[top])
    alone = pin if PIN_FIRST[top] else other
    return {"committed bench": text.strip(), "pin sub-bench alone": alone.strip()}


def simulate(work: Path, net: Path, body: str, top: str, vpf: float) -> dict:
    bench = work / "tb.cir"
    bench.write_text(f"Vddio vddio 0 dc 1.2\n.include {net}\n{body}\n")
    ac, ctot = gen_common.cap_ac("vacp")
    _, cpad = gen_common.cap_ac(f"v.{MEASURED[top].lower()}.vsense")
    ctrl = [".control", *[f"pre_osdi {PD}/osdi/{n}.osdi" for n in OSDI],
            "op", f"alter Vpf={vpf}", "alter Vacp ac = 1", "setplot new", f"{ac['kind']} {ac['args']}",
            f"let ctot = {ctot}", "print ctot",
            f"let cpad = {cpad}", "print cpad",
            "quit", ".endc"]
    deck = work / "deck.cir"
    deck.write_text("\n".join([f'.lib "{PD}/models/{f}" {s}' for f, s in LIBS]
                              + [".temp 27", f".include {bench}"] + ctrl) + "\n")
    run = subprocess.run(["ngspice", "-b", str(deck)], capture_output=True, text=True,
                         check=False, timeout=600)
    vals = {m.group(1): float(m.group(2))
            for m in re.finditer(r"^\s*(\S+)\s*=\s*([-+0-9.eE]+)", run.stdout, re.M)}
    vals["error"] = next((ln for ln in (run.stdout + run.stderr).splitlines() if "rror" in ln), "")
    return vals


def main() -> int:
    if not (PD / "models").is_dir():
        print("t24_reference_probe.py: no sg13g2 PDK under PDK_ROOT; source sim/harness/env.sh",
              file=sys.stderr)
        return 2
    ex = json.loads((HERE / "benches/extraction.json").read_text())
    with tempfile.TemporaryDirectory(prefix="t24-reference-") as tmp:
        work = Path(tmp)
        for top in MEASURED:
            src = extract(top, work, ex)
            digest = hashlib.sha256(src.read_bytes()).hexdigest()
            print(f"\n`{top}`, tt / 1.200 V / 27 C, extracted netlist `{digest[:8]}…`; "
                  "pin capacitance in fF at pad = 0 / VDDIO / 2 / VDDIO")
            print("| Bench | `vsubs` | Pin capacitance | Through the measured pad's `CPAD` |")
            print("|---|---|---|---|")
            bodies = benches(top)
            for bench, how, tie, nocap in CASES:
                net = work / "net.cir"
                net.write_text(netlist_text(src.read_text(), top, tie, nocap))
                body = bodies[bench.split(",")[0]]
                rows = [simulate(work, net, body, top, vpf) for vpf in BIASES]
                failed = next((r for r in rows if r["error"]), None)
                if failed:
                    print(f"| {bench} | {how} | did not solve: {failed['error']} | — |")
                    continue
                total = " / ".join(f"{r['ctot']:.2f}" for r in rows)
                share = "—" if nocap else " / ".join(f"{abs(r['cpad']):.2f}" for r in rows)
                print(f"| {bench} | {how} | {total} | {share} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
