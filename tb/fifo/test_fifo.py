import random

import cocotb

from fifo_env import DEPTH, FifoEnv


@cocotb.test()
async def test_fill_and_drain(dut):
    """Directed: fill to full, try overflow write, drain to empty, try underflow read."""
    env = FifoEnv(dut)
    await env.start()
    for i in range(DEPTH):
        await env.cycle(wr=True, data=0xA0 + i)
    await env.cycle(wr=True, data=0xFF)          # overflow attempt: must be ignored
    for _ in range(DEPTH):
        await env.cycle(rd=True)
    await env.cycle(rd=True)                     # underflow attempt: must be ignored
    dut._log.info(env.coverage.report()[0])


@cocotb.test()
async def test_simultaneous_read_write(dut):
    """Directed: steady-state simultaneous read+write keeps occupancy constant."""
    env = FifoEnv(dut)
    await env.start()
    for i in range(4):
        await env.cycle(wr=True, data=i)
    for i in range(40):
        await env.cycle(wr=True, rd=True, data=0x40 + i)
    while env.model:
        await env.cycle(rd=True)
    dut._log.info(env.coverage.report()[0])


@cocotb.test()
async def test_constrained_random(dut):
    """Constrained-random traffic, 2000 cycles, full scoreboard checking."""
    env = FifoEnv(dut)
    await env.start()
    rng = random.Random(20261210)
    for _ in range(2000):
        occ = len(env.model)
        # Bias probabilities by occupancy so corner cases get hit often.
        p_wr = 0.85 if occ < 3 else 0.25 if occ > DEPTH - 3 else 0.55
        p_rd = 0.85 if occ > DEPTH - 3 else 0.25 if occ < 3 else 0.5
        await env.cycle(wr=rng.random() < p_wr,
                        rd=rng.random() < p_rd,
                        data=rng.randint(0, 255))
    while env.model:
        await env.cycle(rd=True)
    report, pct = env.coverage.report()
    dut._log.info(report)
    dut._log.info(f"Scoreboard checks performed: {env.checks}")
    assert pct == 100.0, f"functional coverage not closed: {pct:.1f}%"
