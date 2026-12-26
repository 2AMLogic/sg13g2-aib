#!/usr/bin/env python3
"""Local one-corner diagnostic: how the extracted T-24 depends on the bench's substrate reference.

The deck's ground capacitors hang off a synthesized substrate net, `vsubs`, which the
extraction ties to ground through 1e12 ohm: a DC reference, not an AC one. The pin
capacitance an AC analysis reads on an extracted netlist therefore depends on what else
shares `vsubs`. Another instance of the extracted cell in the same bench, with a pad of its
own at AC ground, returns part of the measured pad's capacitance to ground. `vsubs` is
SPICE-global, so one card in the bench, `Vvsubs vsubs 0 DC 0`, holds it for every instance:
that is the committed T-24 benches' reference (#551, layout/pex/README.md, "Substrate
reference"), and the column-skew bench's.

For each leg this extracts the committed stream once (the single-top arguments
`benches/extraction.json` gives, through `extraction_args.py` as `run_pex.sh` has them),
then runs the same netlist at tt / 1.200 V / 27 C in five benches and prints the pin
capacitance each reads, with the share that flows through the measured pad's own ground
capacitor `CPAD`. The bodies are the committed bench's: as committed, and with its `vsubs`
card deleted so that the extraction's 1e12 ohm tie alone holds the net. So the cases are

  1. the committed bench as committed -- the record's value at that corner, which is what
     says the probe runs the netlist and the bench the fleet ran;
  2. the pin sub-bench alone, as committed -- the hysteresis instance removed. Under the
     committed reference it reads row 1: the reading is the pin's, not the bench's;
  3. the committed bench, tie deleted -- the floating substrate the archived campaigns
     (`records/20261213T160125Z/`) were recorded with: part of the pad's capacitance
     returns through the other instance's pad;
  4. the pin sub-bench alone, tie deleted -- the floating substrate of a single instance;
  5. the pin sub-bench alone, as committed, with `CPAD` deleted -- the pin behind the pad's
     own capacitor, with the substrate returned.

The tie is the bench's card and nothing else puts a source on `vsubs`: the netlist is
never rewritten to hold it, so no deck carries two sources across one net. It is a
diagnostic for reading `layout/pex/README.md`, not a record: one extraction per leg, one
corner, local ngspice.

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
sys.path.insert(0, str(HERE))
import extraction_args  # noqa: E402
import gen_common  # noqa: E402
import pvt_full  # noqa: E402

PDK_ROOT = Path(os.environ.get("PDK_ROOT", ""))
MEASURED = {"aib_io_rx": "Xrx_p", "aib_io_tx": "Xtx_p"}
SPLIT = {"aib_io_rx": "* -- hysteresis", "aib_io_tx": "* -- tristated pin"}
PIN_FIRST = {"aib_io_rx": True, "aib_io_tx": False}
# The extraction's own reference, one shunt per top inside its `.SUBCKT`
# (`klt pex --help`, `--substrate-tie-ohms`): what holds `vsubs` in a released case.
DC_TIE = "Rvsubs_dctie vsubs 0 1e+12"
# (body, the bench's `vsubs` card kept, `CPAD` deleted)
CASES = (("committed bench", True, False),
         ("pin sub-bench alone", True, False),
         ("committed bench", False, False),
         ("pin sub-bench alone", False, False),
         ("pin sub-bench alone", True, True))
BIASES = (0, 0.5, 1)


def extract(top: str, out: Path, ex: dict) -> Path:
    """One local `klt pex --extract-only` with the `benches/extraction.json` arguments (exit 4)."""
    pin = (ROOT / "signoff/KLT_VERSION").read_text().strip()
    klt = ["uvx", "--from", f"klayout-tools=={pin}", "klt"]
    netlist = out / f"{top}.spice"
    subprocess.run(klt + ["pex", *extraction_args.single_top(ex, top), "--outdir", str(out / "klt"),
                          "--extract-only", "-o", str(netlist)],
                   capture_output=True, text=True, check=False, timeout=600)
    return netlist


def netlist_text(src: str, top: str, nocap: bool) -> str:
    """The netlist as extracted, with a sense source in, or instead of, `CPAD`."""
    text = src.replace("CPAD PAD vsubs ", "CPAD cps vsubs ").replace(
        f".ENDS {top}", f"Vsense PAD cps dc 0\n.ENDS {top}")
    if nocap:
        text = re.sub(r"CPAD cps vsubs [^\n]+\n", "", text)
    return text


def holds_vsubs(text: str) -> list:
    """The cards of `text` that put a voltage source across `vsubs` (`V<name> vsubs ...`)."""
    return [ln.strip() for ln in text.splitlines()
            if len(ln.split()) > 1 and ln.split()[0][0] in "Vv" and ln.split()[1] == "vsubs"]


def release(body: str) -> str:
    """`body` with its `vsubs` cards deleted: the extraction's 1e12 ohm tie alone holds the net."""
    return "\n".join(ln for ln in body.splitlines() if ln.strip() not in holds_vsubs(body))


def benches(top: str) -> dict:
    """The committed bench body, AC stimulus on, and the pin sub-bench alone."""
    text = (HERE / f"benches/tb_dc_static_{top}.cir").read_text().split("\n\n", 1)[1]
    text = text.replace(f'.include "{top}.dut.spice"', "").replace(
        "Vacp pad_p pb dc 0 ac 0", "Vacp pad_p pb dc 0 ac 1")
    pin, _, other = text.partition(SPLIT[top])
    alone = pin if PIN_FIRST[top] else other
    return {"committed bench": text.strip(), "pin sub-bench alone": alone.strip()}


def case_name(bench: str, tied: bool, nocap: bool) -> str:
    return bench + ("" if tied else ", tie deleted") + (", `CPAD` deleted" if nocap else "")


def cases(top: str, src: str, bodies: dict) -> list:
    """One (name, `vsubs` reference, netlist text, body, `CPAD` deleted) per CASE of leg `top`."""
    out = []
    for bench, tied, nocap in CASES:
        body = bodies[bench] if tied else release(bodies[bench])
        out.append((case_name(bench, tied, nocap), "0 V AC" if holds_vsubs(body) else "floating",
                    netlist_text(src, top, nocap), body, nocap))
    return out


def simulate(work: Path, net: Path, body: str, top: str, vpf: float) -> dict:
    bench = work / "tb.cir"
    bench.write_text(f"Vddio vddio 0 dc 1.2\n.include {net}\n{body}\n")
    ac, ctot = gen_common.cap_ac("vacp")
    _, cpad = gen_common.cap_ac(f"v.{MEASURED[top].lower()}.vsense")
    pdk = PDK_ROOT / "ihp-sg13g2"
    tt = pvt_full.process(style="explicit", only=["tt"])[0]
    models = [f'.lib "{pdk / s["lib"]}" {s["section"]}' for s in tt["sections"]]
    osdi_dir = Path(pvt_full.OSDI_DIR.replace("$PDK_ROOT", str(PDK_ROOT)))
    ctrl = [".control", *[f"pre_osdi {path}" for path in pvt_full.osdi_preload(osdi_dir)],
            "op", f"alter Vpf={vpf}", "alter Vacp ac = 1", "setplot new", f"{ac['kind']} {ac['args']}",
            f"let ctot = {ctot}", "print ctot",
            f"let cpad = {cpad}", "print cpad",
            "quit", ".endc"]
    deck = work / "deck.cir"
    deck.write_text("\n".join(models + [".temp 27", f".include {bench}"] + ctrl) + "\n")
    run = subprocess.run(["ngspice", "-b", str(deck)], capture_output=True, text=True,
                         check=False, timeout=600)
    vals = {m.group(1): float(m.group(2))
            for m in re.finditer(r"^\s*(\S+)\s*=\s*([-+0-9.eE]+)", run.stdout, re.M)}
    vals["error"] = next((ln for ln in (run.stdout + run.stderr).splitlines() if "rror" in ln), "")
    return vals


def main() -> int:
    if not (PDK_ROOT / "ihp-sg13g2" / pvt_full.MODELS).is_dir():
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
            for name, how, net_text, body, nocap in cases(top, src.read_text(), benches(top)):
                net = work / "net.cir"
                net.write_text(net_text)
                rows = [simulate(work, net, body, top, vpf) for vpf in BIASES]
                failed = next((r for r in rows if r["error"]), None)
                if failed:
                    print(f"| {name} | {how} | did not solve: {failed['error']} | — |")
                    continue
                total = " / ".join(f"{r['ctot']:.2f}" for r in rows)
                share = "—" if nocap else " / ".join(f"{abs(r['cpad']):.2f}" for r in rows)
                print(f"| {name} | {how} | {total} | {share} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
