import random

import cocotb
from cocotb.triggers import Timer

from uart_env import BIT_NS, UartEnv

PATTERNS = [0x00, 0xFF, 0x55, 0xAA, 0xA5]


@cocotb.test()
async def test_tx_frames(dut):
    """TX: monitor decodes the serial waveform; bytes must match, LSB first."""
    env = UartEnv(dut)
    await env.start()
    for byte in PATTERNS:
        await env.tx_send(byte)
    await Timer(BIT_NS * 2, unit="ns")
    assert env.tx_decoded == PATTERNS, f"tx decoded {env.tx_decoded} != {PATTERNS}"


@cocotb.test()
async def test_tx_back_to_back(dut):
    """TX: queue bytes while busy; all frames emerge in order."""
    env = UartEnv(dut)
    await env.start()
    data = [0x11, 0x22, 0x33, 0x44]
    for byte in data:
        await env.tx_send(byte, wait_done=False)
    await Timer(BIT_NS * 12 * len(data), unit="ns")
    assert env.tx_decoded == data, f"tx decoded {env.tx_decoded} != {data}"
    env.coverage.bins["tx_back_to_back"] += 1


@cocotb.test()
async def test_rx_frames(dut):
    """RX: bit-banged frames are received correctly, incl. baud offsets."""
    env = UartEnv(dut)
    await env.start()
    for byte in PATTERNS:
        await env.rx_send_frame(byte)
    await env.rx_send_frame(0x3C, baud_factor=1.03)   # sender 3% fast
    await env.rx_send_frame(0xC3, baud_factor=0.97)   # sender 3% slow
    await Timer(BIT_NS * 2, unit="ns")
    expected = PATTERNS + [0x3C, 0xC3]
    assert env.rx_received == expected, f"rx {env.rx_received} != {expected}"
    assert env.framing_errors == 0


@cocotb.test()
async def test_rx_framing_error(dut):
    """RX: stop bit low -> framing_error pulse, byte rejected, then recovers."""
    env = UartEnv(dut)
    await env.start()
    await env.rx_send_frame(0x77, stop_bit=0)
    await Timer(BIT_NS * 2, unit="ns")
    assert env.framing_errors == 1, f"expected 1 framing error, got {env.framing_errors}"
    assert env.rx_received == [], f"bad frame must be rejected, got {env.rx_received}"
    await env.rx_send_frame(0x99)
    await Timer(BIT_NS * 2, unit="ns")
    assert env.rx_received == [0x99], "receiver did not recover after framing error"


@cocotb.test()
async def test_loopback_random(dut):
    """Loopback TX->RX with random payloads; scoreboard checks every byte."""
    env = UartEnv(dut)
    await env.start()
    env.set_loopback(True)
    rng = random.Random(20261210)
    data = [rng.randint(0, 255) for _ in range(50)]
    for byte in data:
        await env.tx_send(byte)
    await Timer(BIT_NS * 4, unit="ns")
    env.set_loopback(False)
    assert env.rx_received == data, "loopback data mismatch"
    assert env.framing_errors == 0
    report, pct = env.coverage.report()
    dut._log.info(report)
    assert pct == 100.0, f"functional coverage not closed: {pct:.1f}%"
