"""Per-group enable and weak-pull selection in the TX data-pin model (T-28, DR-0032, DR-0036).

Two aib_wire_group instances share a clock and take one `oe` and one `pull_sel`
each. A group that is on sends PRBS-7 through its pins, a zero-delay wire and back
into its own RX slices (dig_loop = 0, so the path crosses the pins); the other group's
pins stay released (every bit `z`) at every sample and on every change while its
data inputs keep toggling and its serializer keeps running. Then the two
swap. Both buses also read `z` at three samples during reset with both enables low. A
third test feeds each group's RX pins a known pattern that is not its own TX
data (dig_loop = 0) and checks the recovered words follow it. Three more read the
cell-facing `pun` and `pd`: each `pull_sel` code gives its pull while `oe` is low,
`oe` high turns both pulls off whatever is selected, no change between two settings
ever shows both pulls on, and the weak pull-down is read back through reset. The
design RTL under test is the datapath. The bench supplies oe, pull_sel and the
receive clock, and the wrapper models the strong data drivers and the selection of
the weak pulls, not their strength.
"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

import test_datapath as dp

GROUPS = ("a", "b")
FLUSH = 8  # cycles before an enabled group's RX output is read: its pipeline held x while its pins were released
PULL_DOWN, PULL_UP, PULL_NONE = 0b00, 0b01, 0b10  # aib_wire_group's pull_sel codes
CODES = (PULL_DOWN, PULL_UP, PULL_NONE, 0b11)  # 0b11 is unused and selects the weak pull-down
PULLS = {PULL_DOWN: (1, 1), PULL_UP: (0, 0), PULL_NONE: (1, 0), 0b11: (1, 1)}  # (pun, pd) per code with oe low
SETTLE = 2  # ns between a pull_sel or oe change and the reading of (pun, pd); above the 1 ns lag of INJECT_SKEWED_PULLS

_clock = None


def port(dut, name, group):
    return getattr(dut, f"{name}_{group}")


def released(value):
    """True when every bit of a pin bus is high-impedance."""
    return str(value).upper() == "Z" * len(value)


def pull(dut, group):
    """(pun, pd) the group's cells take, as ints."""
    return int(port(dut, "pun", group).value), int(port(dut, "pd", group).value)


def legal(oe, pair):
    """DR-0032 point 6: both pulls off while the group drives; while released, one pull or none."""
    return pair == (1, 0) if oe else pair in PULLS.values()


async def start(dut):
    """Reset with both groups released, their pulls at the reset setting and their inputs at zero;
    the clock keeps running.

    Both buses are read three times while reset is still asserted, and so is each
    group's pull pair.
    """
    global _clock
    if _clock is not None:
        _clock.cancel()
    _clock = cocotb.start_soon(Clock(dut.clk, dp.PERIOD_NS, unit="ns").start())
    dut.sdr.value = 0
    dut.dig_loop.value = 0
    dut.rx_ext_en.value = 0
    dut.rx_ext_a.value = 0
    dut.rx_ext_b.value = 0
    for g in GROUPS:
        port(dut, "oe", g).value = 0
        port(dut, "pull_sel", g).value = PULL_DOWN  # the power-up and reset setting (DR-0036)
        port(dut, "tx_d0", g).value = 0
        port(dut, "tx_d1", g).value = 0
    dut.rst_n.value = 0
    for _ in range(3):
        await Timer(dp.PERIOD_NS, "ns")
        for g in GROUPS:  # enables low, selects at the reset setting: nothing may drive, the weak pull-down must read
            pins = port(dut, "tx_pin", g).value
            assert released(pins), f"group {g} drove its pins during reset with oe low ({pins})"
            assert pull(dut, g) == PULLS[PULL_DOWN], (f"group {g} did not hold the weak pull-down during reset "
                                                      f"with pull_sel {PULL_DOWN:02b} ({pull(dut, g)})")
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
        m.cancel()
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


def rx_streams(n, group):
    """Per-wire PRBS-7 for the RX pins, phased differently from wire_streams (the TX data)."""
    streams = []
    for i in range(n):
        g = dp.prbs7()
        for _ in range((i * 13 + 37 + 29 * GROUPS.index(group)) % dp.PRBS_LEN):
            next(g)
        streams.append(g)
    return streams


@cocotb.test()
async def rx_follows_pins(dut):
    # dig_loop = 0 and the pins fed from outside: the recovered words must follow the pin
    # pattern, not the group's own TX data (which runs in parallel and is different).
    await start(dut)
    n = len(dut.tx_d0_a)
    dut.rx_ext_en.value = 1
    streams = {g: rx_streams(n, g) for g in GROUPS}
    tx = {g: dp.wire_streams(n) for g in GROUPS}
    sent = {g: [] for g in GROUPS}
    got = {g: [] for g in GROUPS}
    for _ in range(FLUSH + dp.CYCLES + dp.MAX_LAG):
        await FallingEdge(dut.rx_clk)
        words = {}
        for g in GROUPS:
            first = dp.pack([next(s) for s in streams[g]])
            second = dp.pack([next(s) for s in streams[g]])
            words[g] = (first, second)
            sent[g].append(words[g])
            port(dut, "rx_ext", g).value = first
            port(dut, "tx_d0", g).value = dp.pack([next(s) for s in tx[g]])
            port(dut, "tx_d1", g).value = dp.pack([next(s) for s in tx[g]])
        await RisingEdge(dut.rx_clk)
        await Timer(1, "ns")
        for g in GROUPS:
            port(dut, "rx_ext", g).value = words[g][1]
            got[g].append((port(dut, "rx_q0", g).value, port(dut, "rx_q1", g).value))
    for g in GROUPS:
        assert all(q0.is_resolvable and q1.is_resolvable for q0, q1 in got[g][FLUSH:]), \
            f"group {g}: unresolved RX output"
        lags = [lag for lag in range(dp.MAX_LAG + 1)
                if all(s == (int(q0), int(q1))
                       for s, (q0, q1) in zip(sent[g][FLUSH:FLUSH + dp.CYCLES], got[g][FLUSH + lag:]))]
        assert len(lags) == 1, (f"group {g}: recovered words do not follow the pin pattern "
                                f"at a single lag (matching lags {lags})")
        dut._log.info(f"rx group={g}: pin pattern x {dp.CYCLES} words recovered, lag {lags[0]} cycles")


@cocotb.test()
async def pull_modes(dut):
    # oe low: each code gives its pull to the group that asked for it, while the other group asks
    # for a different pull at the same time; then the two swap.
    await start(dut)
    for i, code in enumerate(CODES):
        other = CODES[(i + 1) % len(CODES)]
        for sel in ((code, other), (other, code)):
            for g, c in zip(GROUPS, sel):
                port(dut, "pull_sel", g).value = c
            await Timer(SETTLE, "ns")
            for g, c in zip(GROUPS, sel):
                got = pull(dut, g)
                assert got == PULLS[c], (f"group {g}: pull_sel {c:02b} with oe low gives (pun, pd) {got}, "
                                         f"expected {PULLS[c]}")
                dut._log.info(f"pull group={g}: pull_sel={c:02b} gives (pun, pd) {got} with oe low")


@cocotb.test()
async def pulls_off_while_driving(dut):
    # oe high: the pins follow the serializer and both pulls are off, whatever is selected. Releasing
    # the group brings the selected pull back.
    await start(dut)
    for code in CODES:
        for g in GROUPS:
            port(dut, "pull_sel", g).value = code
        for g in GROUPS:
            port(dut, "oe", g).value = 1
        await Timer(SETTLE, "ns")
        for g in GROUPS:
            pins = port(dut, "tx_pin", g).value
            assert not released(pins), f"group {g}: pins released with oe high and pull_sel {code:02b} ({pins})"
            got = pull(dut, g)
            assert got == (1, 0), (f"group {g}: (pun, pd) {got} with oe high and pull_sel {code:02b}: "
                                   "a weak pull is on while the group drives")
        for g in GROUPS:
            port(dut, "oe", g).value = 0
        await Timer(SETTLE, "ns")
        for g in GROUPS:
            got = pull(dut, g)
            assert got == PULLS[code], (f"group {g}: (pun, pd) {got} after release with pull_sel {code:02b}, "
                                        f"expected {PULLS[code]}")
        dut._log.info(f"pull: pull_sel={code:02b} gives (1, 0) while both groups drive, "
                      f"{PULLS[code]} once released")


async def watch_pulls(dut, group, name, seen):
    """Record the time and (oe, pun, pd) 1 ps after every change of the group's `name` pull signal.

    The decode carries no delay, so both of its outputs settle within one simulation
    time: a pair still visible 1 ps after a change was not a delta-cycle artefact.
    Both signals changing together is one record.
    """
    handle = port(dut, name, group)
    while True:
        await handle.value_change
        await Timer(1, "ps")
        now = cocotb.utils.get_sim_time("ps")
        if not seen or seen[-1][0] != now:
            seen.append((now, int(port(dut, "oe", group).value), *pull(dut, group)))


@cocotb.test()
async def pull_changes_stay_legal(dut):
    # Every change between two codes, with the two groups walking the codes in opposite orders, then
    # oe rising and falling under each code: legal at every settled point and on every change between.
    await start(dut)
    seen = {g: [] for g in GROUPS}
    monitors = [cocotb.start_soon(watch_pulls(dut, g, name, seen[g])) for g in GROUPS for name in ("pun", "pd")]
    walk = [c for first in CODES for second in CODES if first != second for c in (first, second)]
    steps = [(0, c, walk[-1 - i]) for i, c in enumerate(walk)]
    steps += [(oe, code, code) for code in CODES for oe in (1, 0)]
    settled = {g: [(0, PULL_DOWN, *pull(dut, g))] for g in GROUPS}  # the reset setting, then one line per step
    for oe, a, b in steps:
        port(dut, "pull_sel", "a").value = a
        port(dut, "pull_sel", "b").value = b
        for g in GROUPS:
            port(dut, "oe", g).value = oe
        await Timer(SETTLE, "ns")
        for g, code in (("a", a), ("b", b)):
            settled[g].append((oe, code, *pull(dut, g)))
    await Timer(SETTLE, "ns")  # the last change reaches its monitor
    for m in monitors:
        m.cancel()
    for g in GROUPS:
        for oe, code, pun, pd in settled[g]:
            assert legal(oe, (pun, pd)), f"group {g}: pull_sel {code:02b} with oe = {oe} gives (pun, pd) {(pun, pd)}"
        for i, (at, oe, pun, pd) in enumerate(seen[g]):
            assert legal(oe, (pun, pd)), (f"group {g}: (pun, pd) {(pun, pd)} with oe = {oe} at {at} ps, "
                                         f"change {i + 1} of {len(seen[g])}: "
                                         + ("both weak pulls on" if (pun, pd) == (0, 1) else
                                            "a weak pull is on while the group drives"))
        pairs = [(pun, pd) for _, _, pun, pd in settled[g]]
        changes = sum(p != q for p, q in zip(pairs, pairs[1:]))
        assert len(seen[g]) >= changes, (f"group {g}: {len(seen[g])} change records for {changes} pull changes: "
                                         "a change went unwatched")
        assert set(pairs) == set(PULLS.values()), f"group {g}: the walk did not reach every pull ({set(pairs)})"
        dut._log.info(f"pull group={g}: legal at all {len(settled[g])} settled points and on all "
                      f"{len(seen[g])} changes, {changes} of them pull changes")
