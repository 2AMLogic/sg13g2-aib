"""Compose the simulated data RX from its verified raw extraction and measured access.

Only the single omitted diode, selected terminal series legs and the landing's
contribution to CPAD change. The original PDK transistor cards retain their
extracted diffusion geometry. Output is the four-port netlist for AC and CH.
"""

import argparse
import hashlib
import json
import re
from pathlib import Path


def compose(directory, access):
    raw_bytes = (directory / "raw.spice").read_bytes()
    raw = raw_bytes.decode()
    field = json.loads((directory / "field.json").read_text())
    extraction = json.loads((directory / "extraction.json").read_text())
    lvs = json.loads((directory / "lvs-report.json").read_text())
    stream_hash = hashlib.sha256((directory / "rx.gds").read_bytes()).hexdigest()
    stream_id = f"sha256:{stream_hash}"
    reference_bytes = (directory / "rx.ref.spice").read_bytes()
    if (
        field["gds_sha256"] != stream_hash
        or access["gds_sha256"] != stream_hash
        or extraction["provenance"]["input"]["content_hash"] != stream_id
        or lvs["provenance"]["input"]["content_hash"] != stream_id
        or lvs["environment"]["reference_sha256"] != hashlib.sha256(reference_bytes).hexdigest()
        or lvs["status"] != "match"
        or not lvs["provenance"]["runset"]["strict_top_port_mode"]
        or extraction["extraction"]["netlist_sha256"] != hashlib.sha256(raw_bytes).hexdigest()
    ):
        raise ValueError("layout, LVS, extraction, field and access records must describe the same RX")

    # LVS and PEX number anonymous nets independently. Trace the unique PAD
    # isolation resistor in the raw circuit; the same device joins PAD to
    # PADI in the independent reference accepted by strict LVS.
    reference = reference_bytes.decode()
    if not re.search(r"^Resd_Resd PAD PADI VSS rppd .* L=3U W=1U$", reference, re.M):
        raise ValueError("missing PAD-to-PADI isolation resistor in the reference")
    (padi,) = re.findall(r"^X\S+ PAD__t\d+ (\\\$\d+)__t\d+ VSS__t\d+ rppd l=3U w=1U$", raw, re.M)
    raw = re.sub(re.escape(padi) + r"(?=__|\s)", "PADI", raw)
    (cap,) = re.findall(r"^CPAD PAD vsubs (\S+)$", raw, re.M)
    corrected = float(cap) * 1e15 - field["deck_ff"] + field["field_ff"]
    if not 0 < field["field_ff"] < field["deck_ff"] < float(cap) * 1e15:
        raise ValueError("unexpected landing contribution to the extracted PAD shunt")
    raw = raw.replace(f"CPAD PAD vsubs {cap}", f"CPAD PAD vsubs {corrected:.10g}f")

    lines = raw.splitlines()
    replaced = set()
    finger_count = 0
    for i, line in enumerate(lines):
        parts = line.split()
        if (
            not line.startswith("X$")
            or "sg13_lv_nmos" not in parts
            or not any(s.startswith("PAD__") for s in parts)
        ):
            continue
        for j in (1, 3, 4):
            leg = parts[j]
            if not leg.startswith(("VSS__", "PAD__")):
                raise ValueError(f"unrecognised Mn1 terminal {leg}")
            parts[j] = "mn_bulk" if j == 4 else ("mn_pad" if leg.startswith("PAD__") else "mn_src")
            replaced.add(leg)
        lines[i] = " ".join(parts)
        finger_count += 1
    resistors = [line for line in lines if line.startswith("R") and line.split()[1] in replaced]
    if len(resistors) != len(replaced) or len(replaced) != 3 * 8 or finger_count != 8:
        raise ValueError("each replaced Mn1 terminal must have exactly one old series leg")
    lines = [line for line in lines if line not in resistors]
    if (
        "diodevdd_2kv" in raw
        or sum(
            line.startswith("Desd_Dp1 ") and line.endswith(" diodevdd_2kv m=1")
            for line in reference.splitlines()
        )
        != 1
    ):
        raise ValueError("expected one omitted primary diode in the matching reference")
    new = ["* High-current terminal access extracted from the metal and via geometry."]
    for pairs in access["resistors_ohm"].values():
        for pair, value in pairs.items():
            a, b = pair.split()
            new.append(f"Rpath_{a}_{b} {a} {b} {value}")
    new.append("XDp1 dp_vdd dp_pad VSS diodevdd_2kv m=1")
    end = lines.index(".ENDS aib_io_rx")
    circuit = "\n".join(lines[:end] + new + lines[end:]) + "\n"
    if access["feed"] == "edges":
        circuit = circuit.replace(
            ".SUBCKT aib_io_rx DOUT PAD VDDIO VSS",
            ".SUBCKT aib_io_rx DOUT PAD VDDIO VSS vddio_left vddio_right vss_left vss_right",
        )
    return circuit


def instrument(circuit):
    """Expose PADI and insert ideal series ammeters in the four discharge branches."""
    lines = circuit.splitlines()
    secondary_drains = {
        terminal
        for line in lines
        if line.startswith("X$") and " sg13_lv_pmos " in line
        for terminal in (line.split()[1], line.split()[3])
        if terminal.startswith("PADI__")
    }
    if len(secondary_drains) != 2:
        raise ValueError("expected both extracted Mp2 drains")
    for i, line in enumerate(lines):
        nodes = line.split()
        if line.startswith("X$") and "mn_pad" in nodes:
            lines[i] = line.replace("mn_pad", "drain_terminal")
        elif line.startswith("R") and nodes[1] in secondary_drains and nodes[2] == "PADI":
            lines[i] = line.replace(" PADI ", " mp_supply ")
        elif line.startswith("X$") and line.endswith("rppd l=3U w=1U"):
            if not nodes[1].startswith("PAD__") or not nodes[2].startswith("PADI__"):
                raise ValueError("unexpected isolation resistor terminals")
            lines[i] = f"Vseries {nodes[1]} series_terminal 0\n" + line.replace(nodes[1], "series_terminal")
        elif line.startswith("XDp1 "):
            lines[i] = "Vprimary dp_pad dp_terminal 0\n" + line.replace(" dp_pad ", " dp_terminal ")
        elif line.startswith(".SUBCKT aib_io_rx DOUT PAD VDDIO VSS"):
            lines[i] = line.replace("PAD VDDIO VSS", "PAD VDDIO VSS PADI")
        elif line == ".ENDS aib_io_rx":
            lines[i] = "Vlower mn_pad drain_terminal 0\nVsecondary PADI mp_supply 0\n" + line
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("access", type=Path)
    parser.add_argument("--pulse", action="store_true", help="expose PADI and the discharge branch ammeters")
    args = parser.parse_args()
    circuit = compose(args.record, json.loads(args.access.read_text()))
    print(instrument(circuit) if args.pulse else circuit, end="")
