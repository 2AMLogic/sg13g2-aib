"""Emit the redrawn RX LVS reference from its protection and receiver schematics."""

import argparse
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "lvs"))
from gen_reference import column, flatten, load, parse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--column", action="store_true", help="flatten the complete 48-slot assembly")
    args = parser.parse_args()
    protection = HERE.parents[2] / "design" / "aib_rx_pad.spice"
    receiver = HERE.parents[2] / "design" / "aib_rx_data.spice"
    circuits = parse(protection) | parse(receiver)
    if args.column:
        print("* DR-0043 data pad source sha256:" + hashlib.sha256(protection.read_bytes()).hexdigest())
        print(column(load() | circuits, data_protection="aib_rx_pad"), end="")
        return
    print("* DR-0043 data RX. PDK runset plain-element reference.")
    print(".SUBCKT aib_io_rx DOUT PAD VDDIO VSS")
    print(*flatten(circuits, "aib_rx_pad", ["PAD", "PADI", "VDDIO", "VSS"], "esd/"), sep="\n")
    print(*flatten(circuits, "aib_rx_data", ["PADI", "DOUT", "VDDIO", "VSS"], "rx/"), sep="\n")
    print(".ENDS")


if __name__ == "__main__":
    main()
