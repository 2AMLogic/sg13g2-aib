#!/usr/bin/env python3
"""Structural check of T-04's arrangement (DR-0027): a quasi-differential forwarded clock,
clk and clkb both driven at the TX, both carried through the channel, both received at the RX
and converted to single-ended there.

Reads design/aib_tx_clk.spice, design/aib_rx_clk.spice and sim/clock-path/tb_clock_path.cir and
asserts connectivity only. It measures nothing and states no bound: the crossing level stays
reported evidence (DR-0022, DR-0026). It holds for the modeled-channel testbench arrangement,
not for a real die-to-die channel. Since the #398 receive split, both clock legs must use the
committed inverter receiver aib_rx_inv; the supply-referenced aib_rx_data belongs to the data
lanes only and is rejected in a clock leg.

  python3 -I sim/clock-path/check_clk_pair.py [--root DIR]     exit 0 pass, 1 fail
"""
import argparse
import os.path
import re
import sys
from pathlib import Path

SUPPLY = {"0", "vss", "vdd_tx", "vdd_rx", "vddio", "gnd"}
INLINE_COMMENT = re.compile(r";|//|(?<!\S)\$")
CONDITIONAL = re.compile(r"^\.(?:if|elseif|else|endif)\b", re.IGNORECASE)
PARAM_START = re.compile(r"\s+(?:params:(?=\s|$)|[^\s=]+\s*=)", re.IGNORECASE)
# First-two-pin connections supplied by the clock benches' external channel and pad models.
EXTERNAL_CONNECTIONS = {
    "../harness/channel_link.inc": "link",
    "../../spec/channel/channel_rc.cir": "chan_rlc",
    "../../design/aib_pad_esd.spice": "aib_pad_esd",
}


class UnsupportedConditional(ValueError):
    """The static checker cannot determine which branch supplies the wiring."""


def read_netlist(path):
    """Strip comments from physical lines before joining their continuations."""
    out = []
    for number, raw in enumerate(path.read_text().splitlines(), 1):
        s = INLINE_COMMENT.split(raw, maxsplit=1)[0].strip()
        if not s or s.startswith("*"):
            continue
        conditional = CONDITIONAL.match(s)
        if conditional:
            raise UnsupportedConditional(
                f"{path.name}:{number}: unsupported conditional {conditional.group()}, cannot verify clock connectivity"
            )
        if s[0] == "+" and out:
            out[-1] += " " + s[1:].strip()
        else:
            out.append(s)
    return out


def positional_tokens(ln):
    """Stop at PARAMS: or the first assignment, including 'key = value'."""
    return PARAM_START.split(ln, maxsplit=1)[0].split()


def instance(ln):
    """(instance, nodes, model) of one X line, nets and model lower-cased."""
    tok = positional_tokens(ln)
    return (tok[0], [t.lower() for t in tok[1:-1]], tok[-1].lower())


def subckt_body(lines, name):
    """Instance lines of one .subckt, as (instance, nodes, model) with lower-cased nets."""
    inside, body = False, []
    for ln in lines:
        low = ln.lower()
        if low.startswith(".subckt"):
            inside = low.split()[1] == name.lower()
        elif low.startswith(".ends"):
            inside = False
        elif inside and ln[0] in "xX":
            body.append(instance(ln))
    return body


def top_instances(lines):
    """Instances outside every .subckt: a subckt's own formal nets are not testbench nets."""
    depth, body = 0, []
    for ln in lines:
        low = ln.lower()
        if low.startswith(".subckt"):
            depth += 1
        elif low.startswith(".ends"):
            depth = max(depth - 1, 0)
        elif depth == 0 and ln[0] in "xX":
            body.append(instance(ln))
    return body


def subckt_defs(lines):
    """Index definitions by enclosing names. Known included models have no local body."""
    defs, scope = {}, ()
    for ln in lines:
        tok = ln.split()
        head = tok[0].lower()
        if head == ".subckt" and len(tok) >= 2:
            scope += (tok[1].lower(),)
            defs[scope] = ([port.lower() for port in positional_tokens(ln)[2:]], [])
        elif head == ".ends":
            scope = scope[:-1]
        elif scope:
            defs[scope][1].append(ln)
        elif head == ".include" and len(tok) == 2:
            model = EXTERNAL_CONNECTIONS.get(os.path.normpath(tok[1].strip("\"'")))
            if model:
                defs.setdefault((model,), None)
    return defs


def reach(start, edges):
    seen, todo = {start}, [start]
    while todo:
        n = todo.pop()
        for a, b in edges:
            for x, y in ((a, b), (b, a)):
                if x == n and y not in seen:
                    seen.add(y)
                    todo.append(y)
    return seen


def subckt_connects(defs, name, scope=(), seen=frozenset()):
    """Whether .subckt `name` connects its first two ports without passing through
    supply/reference nets. Resolve the nearest visible definition before using
    the pin contract of a known external model."""
    while scope + (name,) not in defs:
        if not scope:
            return False
        scope = scope[:-1]
    path = scope + (name,)
    if defs[path] is None:
        return True
    if path in seen:
        return False
    ports, body = defs[path]
    if len(ports) < 2 or ports[0] == ports[1]:
        return False
    src, dst = ports[0], ports[1]
    blocked = SUPPLY | set(ports[2:])
    if src in blocked or dst in blocked:
        return False
    edges, next_seen = [], seen | {path}
    for ln in body:
        tok = ln.split()
        kind = tok[0][0].lower()
        if kind in ("r", "l", "v") and len(tok) >= 3:
            a, b = tok[1].lower(), tok[2].lower()
        elif kind in ("t", "o") and len(tok) >= 5 and all("=" not in node for node in tok[1:5]):
            # Transmission lines carry a signal between ports. An E source's
            # high-impedance control input cannot establish wire continuity.
            a, b = tok[1].lower(), tok[3].lower()
        elif kind == "x":
            _, nodes, model = instance(ln)
            if len(nodes) < 2 or not subckt_connects(defs, model, path, next_seen):
                continue
            a, b = nodes[0], nodes[1]
        else:
            continue
        if a not in blocked and b not in blocked:
            edges.append((a, b))
    return dst in reach(src, edges)


def check_tb(name, tb):
    errs = []
    inst = top_instances(tb)
    txi = [i for i in inst if i[2] == "aib_tx_clk"]
    rxi = [i for i in inst if i[2] == "aib_rx_clk"]
    if len(txi) != 1 or len(rxi) != 1:
        return [f"{name}: need exactly one aib_tx_clk and one aib_rx_clk"]
    txc, txcb = txi[0][1][5], txi[0][1][6]
    rxc, rxcb, cko, ckbo = rxi[0][1][0:4]
    if txc == txcb:
        errs.append(f"{name}: TX clk and clkb pads are the same net")
    if rxc == rxcb:
        errs.append(f"{name}: RX clk and clkb pins are the same net")
    if cko == ckbo or {cko, ckbo} & SUPPLY:
        errs.append(f"{name}: RX outputs must be two distinct signal nets")
    line_inputs = {nodes[0] for _, nodes, model in inst if model == "link"}
    esd_pads = {nodes[0] for _, nodes, model in inst if model == "aib_pad_esd"}
    if not {txc, txcb} <= (line_inputs & esd_pads):
        errs.append(f"{name}: both clock drivers must drive the channel and ESD PAD directly")
    defs = subckt_defs(tb)
    if not subckt_connects(defs, "link"):
        errs.append(f"{name}: cannot verify continuity between the signal pins of subckt link")
    edges = [(i[1][0], i[1][1]) for i in inst
             if i[2] not in ("aib_tx_clk", "aib_rx_clk", "aib_tx_data", "aib_rx_data")
             and len(i[1]) >= 2
             and subckt_connects(defs, i[2])]
    for a, b, other, leg in ((txc, rxc, rxcb, "clk"), (txcb, rxcb, rxc, "clkb")):
        r = reach(a, edges)
        if b not in r:
            errs.append(f"{name}: TX {leg} ({a}) is not connected through the channel to RX pin {b}")
        if other in r:
            errs.append(f"{name}: the {leg} leg also reaches the other RX pin ({other})")
    return errs


def check(root):
    root = Path(root)
    errs = []
    tx = read_netlist(root / "design/aib_tx_clk.spice")
    rx = read_netlist(root / "design/aib_rx_clk.spice")

    drv = [i for i in subckt_body(tx, "aib_tx_clk") if i[2] == "aib_tx_data"]
    if len(drv) != 2:
        errs.append("aib_tx_clk: expected 2 aib_tx_data drivers, found %d" % len(drv))
    else:
        for k, label in ((0, "DIN"), (4, "PAD")):
            if len({d[1][k] for d in drv}) != 2:
                errs.append("aib_tx_clk: the two drivers share their %s net" % label)
        if {d[1][4] for d in drv} != {"clk_pad", "clkb_pad"}:
            errs.append("aib_tx_clk: drivers must drive exactly CLK_PAD and CLKB_PAD")
        if {d[1][0] for d in drv} != {"clk_d", "clkb_d"}:
            errs.append("aib_tx_clk: drivers must take exactly CLK_D and CLKB_D")

    rcv = [i for i in subckt_body(rx, "aib_rx_clk") if i[2] == "aib_rx_inv"]
    if len(rcv) != 2:
        errs.append("aib_rx_clk: expected 2 aib_rx_inv receivers, found %d" % len(rcv))
    elif {(r[1][0], r[1][1]) for r in rcv} != {("clk_pad", "clk_o"), ("clkb_pad", "clkb_o")}:
        errs.append("aib_rx_clk: receivers must map CLK_PAD->CLK_O and CLKB_PAD->CLKB_O")
    if any(i[2] == "aib_rx_data" for i in subckt_body(rx, "aib_rx_clk")):
        errs.append("aib_rx_clk: a data receiver (aib_rx_data) is instantiated in a clock leg")

    errs += check_tb("tb_clock_path.cir", read_netlist(root / "sim/clock-path/tb_clock_path.cir"))
    for opt in ("tb_clock_path_l1.cir", "tb_clock_path_l2.cir"):
        p = root / "sim/clock-path" / opt
        if p.is_file():
            errs += check_tb(opt, read_netlist(p))
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    try:
        errs = check(ap.parse_args().root)
    except UnsupportedConditional as exc:
        errs = [str(exc)]
    for e in errs:
        print("FAIL:", e, file=sys.stderr)
    if not errs:
        print("T-04 arrangement: clk and clkb both driven, carried and received (structure only)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
