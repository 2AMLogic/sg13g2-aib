"""Build a three-way 500 MHz measurement from the current extraction and stack solve.

Writes klt sim requests to a new scratch directory. 'probe' uses one local TT
corner. 'pvt' uses the archived pin campaign's grid on the batch fleet.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PEX = HERE.parent
PINS = PEX / "records/20261228T045443Z"
TOP = "aib_io_rx"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(netlist, field, out):
    baseline = json.loads((PINS / f"{TOP}.pex.report.json").read_text())
    if digest(netlist) != baseline["extraction"]["netlist_sha256"]:
        raise ValueError("extracted netlist differs from the pin record")
    if field["gds_sha256"] != digest(PEX.parent / "aib_io_column.gds"):
        raise ValueError("field solve differs from the current stream")
    if "sha256:" + field["gds_sha256"] != baseline["provenance"]["input"]["content_hash"]:
        raise ValueError("pin and field records differ in stream")

    if field["stackup_sha256"] != digest(HERE / "stackup.json"):
        raise ValueError("field solve differs from the stackup input")

    raw = netlist.read_text()
    # The record hash fixes the topology. Trace Resd (X$50) to the PADI
    # hub via its star leg, so XDp2 sees the receiver behind that resistor.
    resd = r"X$50 PAD__t0 \$6__t1 VSS__t66 rppd l=1U w=2U"
    protected_leg = r"R_6_t1 \$6__t1 \$6 "
    if resd not in raw or protected_leg not in raw:
        raise ValueError("cannot identify the two Resd terminals")
    # Use the exact schematic cards archived with the pin campaign.
    schematic = (PINS / f"{TOP}.dut.spice").read_text()
    diodes = [line.replace(" PADI ", r" \$6 ") for line in schematic.splitlines()
              if line.startswith(("XDp1 ", "XDp2 "))]
    if len(diodes) != 2 or "diodevdd_2kv" in raw:
        raise ValueError("expected two schematic diodes and none in the extraction")

    end = f".ENDS {TOP}"
    with_diodes = raw.replace(end, "\n".join([*diodes, end]))
    cap, = re.findall(r"^CPAD PAD vsubs (\S+)$", raw, re.M)
    corrected_cap_ff = float(cap) * 1e15 - field["deck_ff"] + field["field_ff"]
    if not (0 < field["field_ff"] < float("inf") and 0 < field["deck_ff"] < float(cap) * 1e15):
        raise ValueError("invalid corrected CPAD")
    corrected = with_diodes.replace(f"CPAD PAD vsubs {cap}", f"CPAD PAD vsubs {corrected_cap_ff:.10g}f")

    # Three independent RX instances share ideal references and the bias
    # generator. Each source senses only its own instance's pin current.
    out.mkdir(parents=True, exist_ok=False)
    bench = ["* T-24 data RX pin comparison", "Vddio vddio 0 dc 1.2", "Vvsubs vsubs 0 dc 0",
             "Vpf pf 0 dc 0", "Bpin pb 0 V=v(pf)*v(vddio)"]
    variants = {"raw": raw, "diodes": with_diodes, "corrected": corrected}
    for name, body in variants.items():
        renamed = body.replace(f".SUBCKT {TOP} ", f".SUBCKT {name} ").replace(end, f".ENDS {name}")
        (out / f"{name}.spice").write_text(renamed)
        bench += [f'.include "{name}.spice"', f"V{name} pad_{name} pb dc 0 ac 1",
                  f"X{name} dout_{name} pad_{name} vddio 0 {name}"]
    (out / "tb.cir").write_text("\n".join(bench) + "\n")

    req = json.loads((PINS / f"request_dc_static_{TOP}.json").read_text())
    req["netlist"] = "tb.cir"
    req["analysis_steps"] = [s for s in req["analysis_steps"] if s["name"].startswith("cap_")]
    for step in req["analysis_steps"]:
        del step["alter"]["Vacp.ac"]
        original, = step["measurements"]
        step["measurements"] = [
            dict(original, name=name + "_ff", expr=original["expr"].replace("vacp", "v" + name))
            for name in variants
        ]
    req["measurements"] = []
    (out / "pvt.json").write_text(json.dumps(req, indent=2) + "\n")
    req.pop("batch")
    req["backend"] = "local"
    req["corners"] = {"process": [p for p in req["corners"]["process"] if p["name"] == "tt"],
                      "supply_v": {"vddio": [1.2]}, "temperature_c": [27]}
    (out / "probe.json").write_text(json.dumps(req, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("netlist", type=Path, help="klt pex --extract-only -o netlist")
    parser.add_argument("field", type=Path, help="JSON output from solve_stack.py")
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.netlist, json.loads(args.field.read_text()), args.out)
