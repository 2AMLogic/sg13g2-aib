"""T-05 remap through the 22-wire datapath (DR-0024 points 1 and 4, RTL rows).

aib_channel_dir puts tx_remap ahead of the TX input register and rx_remap
behind the RX output register, so a repaired direction carries DDR data. The
PRBS-7 round-trip and latency helpers are test_datapath.py's, imported: the
data buses are 20 bits as there. With wire `pos` corrupted on the channel (X,
stuck-0, stuck-1) and the same {en, pos} selected on both sides, the DDR round
trip is bit-exact on all 20 data bits for every position 0..19; with no repair
selected, the same fault corrupts it. The channel is a zero-delay wire and
rx_clk is clk delayed a quarter cycle (tb_channel_dir.v), so this is the mux
function in the test configuration, not repair on a real channel.
"""

import cocotb
import test_datapath as dp

DATA_BITS = 20
FAULT_MODES = (0, 1, 2)  # X, stuck-0, stuck-1
EDGE_POS = (0, 18, 19)


def select(dut, tx_en=0, tx_pos=0, rx_en=0, rx_pos=0, fmask=0, fmode=0):
    """Drive both repair selections and the fault injection; test_datapath.start leaves them alone."""
    dut.tx_en.value = tx_en
    dut.tx_pos.value = tx_pos
    dut.rx_en.value = rx_en
    dut.rx_pos.value = rx_pos
    dut.fmask.value = fmask
    dut.fmode.value = fmode


@cocotb.test()
async def no_fault_ddr(dut):
    select(dut)
    await dp.check_mode(dut, sdr=0, dig_loop=0)


@cocotb.test()
async def no_fault_sdr(dut):
    select(dut)
    await dp.check_mode(dut, sdr=1, dig_loop=0)


@cocotb.test()
async def no_fault_l1(dut):
    select(dut)
    await dp.check_mode(dut, sdr=0, dig_loop=1)


@cocotb.parametrize(pos=tuple(range(DATA_BITS)), mode=FAULT_MODES)
async def repair_ddr(dut, pos, mode):
    # Wire `pos` is corrupted on the channel and both ends shift past it.
    select(dut, tx_en=1, tx_pos=pos, rx_en=1, rx_pos=pos, fmask=1 << pos, fmode=mode)
    await dp.check_mode(dut, sdr=0, dig_loop=0)


repair_ddr = cocotb.test()(repair_ddr)


@cocotb.parametrize(pos=tuple(range(DATA_BITS)))
async def repair_l1(dut, pos):
    # Digital loopback samples each slice's own tx_wire, so the RX remap must undo the TX remap.
    select(dut, tx_en=1, tx_pos=pos, rx_en=1, rx_pos=pos)
    await dp.check_mode(dut, sdr=0, dig_loop=1)


repair_l1 = cocotb.test()(repair_l1)


@cocotb.parametrize(pos=EDGE_POS, mode=FAULT_MODES)
async def unrepaired_fault_corrupts(dut, pos, mode):
    # The same fault with en = 0 corrupts the round trip, so the repair tests
    # above pass because of the remap and not because the injection is harmless.
    select(dut, fmask=1 << pos, fmode=mode)
    await dp.start(dut)
    try:
        await dp.round_trip(dut, DATA_BITS, 0, 0)
    except AssertionError:
        return
    assert False, f"fault on wire {pos} (mode {mode}) did not corrupt the round trip with en = 0"


unrepaired_fault_corrupts = cocotb.test()(unrepaired_fault_corrupts)


@cocotb.test()
async def latency_ddr(dut):
    select(dut)
    tx = max([await dp.tx_latency_ui(dut, slot, 0) for slot in (0, 1)])
    rx = max([await dp.rx_latency_ui(dut, slot) for slot in (0, 1)])
    print(f"LATENCY mode=ddr n={DATA_BITS} tx_ui={tx} rx_ui={rx} budget_ui={dp.BUDGET_UI}")
    assert tx <= dp.BUDGET_UI, f"TX sequential latency {tx} UI exceeds {dp.BUDGET_UI} UI (T-27)"
    assert rx <= dp.BUDGET_UI, f"RX sequential latency {rx} UI exceeds {dp.BUDGET_UI} UI (T-27)"


@cocotb.test()
async def latency_sdr(dut):
    select(dut)
    tx = await dp.tx_latency_ui(dut, 0, 1)
    print(f"LATENCY mode=sdr n={DATA_BITS} tx_ui={tx} budget_ui={dp.BUDGET_UI}")
    assert tx <= dp.BUDGET_UI, f"TX sequential latency {tx} UI exceeds {dp.BUDGET_UI} UI (T-27)"
