"""Per-group output enable at the group's pins (T-28, `RTL` (control) leg; DR-0031).

Two aib_wire_group instances share a clock and take one `oe` each. A group
that is on sends PRBS-7 through its pins, a zero-delay wire and back into its
own RX slices (l1 = 0, so the path crosses the pins); the other group's pins
stay released (every bit `z`) at every sample and on every change while its
data inputs keep toggling and its serializer keeps running. Then the two
swap. The pins stand in for the aib_tx_data output stage's enable: this is
the control, not the cell's leakage or pull strength (T-28's `SIM` leg).
"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

import test_datapath as dp

GROUPS = ("a", "b")
FLUSH = 8  # cycles before an enabled group's RX output is read: its pipeline held x while its pins were released

_clock = None


def port(dut, name, group):
    return getattr(dut, f"{name}_{group}")


def released(value):
    """True when every bit of a pin bus is high-impedance."""
    return str(value).upper() == "Z" * len(value)


async def start(dut):
    """Reset with both groups released and their inputs at zero; the clock keeps running."""
    global _clock
    if _clock is not None:
        _clock.cancel()
    _clock = cocotb.start_soon(Clock(dut.clk, dp.PERIOD_NS, unit="ns").start())
    dut.sdr.value = 0
    dut.l1.value = 0
    for g in GROUPS:
        port(dut, "oe", g).value = 0
        port(dut, "tx_d0", g).value = 0
        port(dut, "tx_d1", g).value = 0
    dut.rst_n.value = 0
    await Timer(3 * dp.PERIOD_NS, "ns")
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1
    await RisingEdge(dut.clk)


async def record_changes(handle, seen):
    """Append the bus on every change, so a drive between two samples is caught too."""
    while True:
        await handle.value_change
        seen.append(handle.value)


async def window(dut, enabled):
    """Run one window with the named groups on and the others released.

    Both groups are sent PRBS-7 throughout. Returns per group the words sent,
    the RX words read (enabled groups only), every pin value seen and the set
    of serializer outputs seen.
    """
    n = len(dut.tx_d0_a)
    for g in GROUPS:
        port(dut, "oe", g).value = int(g in enabled)
    await Timer(1, "ns")
    pin_seen = {g: [port(dut, "tx_pin", g).value] for g in GROUPS}
    monitors = [cocotb.start_soon(record_changes(port(dut, "tx_pin", g), pin_seen[g])) for g in GROUPS]
    din = {g: getattr(dut, f"u_{g}").u_datapath.tx_wire for g in GROUPS}  # ahead of the pins
    din_seen = {g: set() for g in GROUPS}
    streams = {g: dp.wire_streams(n) for g in GROUPS}
    sent = {g: [] for g in GROUPS}
    got = {g: [] for g in enabled}
    for cycle in range(FLUSH + dp.CYCLES + dp.MAX_LAG):
        for g in GROUPS:
            d0 = dp.pack([next(s) for s in streams[g]])
            d1 = dp.pack([next(s) for s in streams[g]])
            port(dut, "tx_d0", g).value = d0
            port(dut, "tx_d1", g).value = d1
            sent[g].append((d0, d1))
        await RisingEdge(dut.rx_clk)
        await Timer(1, "ns")
        for g in GROUPS:
            pin_seen[g].append(port(dut, "tx_pin", g).value)
            din_seen[g].add(str(din[g].value))
        if cycle >= FLUSH:
            for g in enabled:
                got[g].append((port(dut, "rx_q0", g).value, port(dut, "rx_q1", g).value))
    for m in monitors:
        m.kill()
    return sent, got, pin_seen, din_seen


def bit_exact(sent, got, lag):
    """The RX words, shifted by `lag`, repeat the words sent FLUSH cycles earlier."""
    words = zip(sent[FLUSH:FLUSH + dp.CYCLES], got[lag:])
    return all(s[0] == int(q0) and s[1] == int(q1) for s, (q0, q1) in words)


def check(dut, enabled, sent, got, pin_seen, din_seen):
    """Released groups never drove; each enabled group's round trip crossed its pins bit-exactly."""
    for g in GROUPS:
        if g in enabled:
            continue
        driven = [str(v) for v in pin_seen[g] if not released(v)]
        assert not driven, (f"group {g} drove its pins while released "
                            f"(first value {driven[0]}, {len(driven)} of {len(pin_seen[g])} readings)")
        assert len(din_seen[g]) > 1, f"group {g}'s serializer did not run, so its released pins show nothing"
        dut._log.info(f"oe group={g}: released at all {len(pin_seen[g])} readings while its "
                      f"serializer output took {len(din_seen[g])} values")
    for g in enabled:
        unreadable = [i for i, (q0, q1) in enumerate(got[g]) if not (q0.is_resolvable and q1.is_resolvable)]
        assert not unreadable, (f"group {g}: no data reached its RX slices through the pins "
                                f"(word {unreadable[0]} reads {got[g][unreadable[0]][0]})")
        lags = [lag for lag in range(dp.MAX_LAG + 1) if bit_exact(sent[g], got[g], lag)]
        assert len(lags) == 1, (f"group {g}: round trip through the pins is not bit-exact at a single lag "
                                f"(matching lags {lags})")
        dut._log.info(f"oe group={g}: PRBS-7 x {dp.CYCLES} words bit-exact through the pins, lag {lags[0]} cycles")


@cocotb.test()
async def groups_alternate(dut):
    # a on with b released, then the swap: each group drives in its own window only.
    await start(dut)
    for enabled in (("a",), ("b",)):
        check(dut, enabled, *await window(dut, enabled))


@cocotb.test()
async def both_released(dut):
    # The state after reset: neither group drives although both serializers run.
    await start(dut)
    check(dut, (), *await window(dut, ()))
