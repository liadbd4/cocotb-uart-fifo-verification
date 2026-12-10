"""Layered cocotb environment for sync_fifo (UVM-style, in Python).

Driver  - drives wr_en/rd_en/din cycle by cycle
Monitor - samples flags/count/dout after each clock edge
Scoreboard (reference model) - a Python queue predicting dout/full/empty/count
Coverage - functional bins over occupancy and operation combinations
"""
from collections import deque

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

DEPTH = 16
WIDTH = 8


class FifoCoverage:
    def __init__(self):
        self.bins = {
            "empty": 0, "full": 0, "almost_full": 0, "almost_empty": 0,
            "mid": 0, "wr_only": 0, "rd_only": 0, "wr_rd_same_cycle": 0,
            "wr_when_full": 0, "rd_when_empty": 0, "wrap_around": 0,
        }
        self._total_writes = 0

    def sample(self, occupancy, wr, rd):
        if occupancy == 0:
            self.bins["empty"] += 1
        elif occupancy == DEPTH:
            self.bins["full"] += 1
        elif occupancy >= DEPTH - 2:
            self.bins["almost_full"] += 1
        elif occupancy <= 2:
            self.bins["almost_empty"] += 1
        else:
            self.bins["mid"] += 1
        if wr and rd:
            self.bins["wr_rd_same_cycle"] += 1
        elif wr:
            self.bins["wr_only"] += 1
        elif rd:
            self.bins["rd_only"] += 1
        if wr and occupancy == DEPTH:
            self.bins["wr_when_full"] += 1
        if rd and occupancy == 0:
            self.bins["rd_when_empty"] += 1
        if wr and occupancy < DEPTH:
            self._total_writes += 1
            if self._total_writes > DEPTH:
                self.bins["wrap_around"] += 1

    def report(self):
        hit = sum(1 for v in self.bins.values() if v > 0)
        pct = 100.0 * hit / len(self.bins)
        lines = [f"Functional coverage: {hit}/{len(self.bins)} bins = {pct:.1f}%"]
        lines += [f"  {k}: {v}" for k, v in self.bins.items()]
        return "\n".join(lines), pct


# Coverage accumulates across the whole regression (all tests in the run),
# the same way a UVM coverage collector merges across a regression.
SHARED_COVERAGE = FifoCoverage()


class FifoEnv:
    def __init__(self, dut):
        self.dut = dut
        self.model = deque()
        self.coverage = SHARED_COVERAGE
        self.checks = 0

    async def start(self):
        cocotb.start_soon(Clock(self.dut.clk, 10, unit="ns").start())
        self.dut.rst_n.value = 0
        self.dut.wr_en.value = 0
        self.dut.rd_en.value = 0
        self.dut.din.value = 0
        await RisingEdge(self.dut.clk)
        await RisingEdge(self.dut.clk)
        self.dut.rst_n.value = 1
        await RisingEdge(self.dut.clk)

    async def cycle(self, wr=False, rd=False, data=0):
        """Drive one cycle, then check DUT against the reference model."""
        occupancy_before = len(self.model)
        self.coverage.sample(occupancy_before, wr, rd)

        self.dut.wr_en.value = int(wr)
        self.dut.rd_en.value = int(rd)
        self.dut.din.value = data & ((1 << WIDTH) - 1)
        await RisingEdge(self.dut.clk)
        await Timer(1, unit="ns")  # let registered outputs settle

        expected_dout = None
        if rd and self.model:
            expected_dout = self.model.popleft()
        if wr and occupancy_before < DEPTH:
            self.model.append(data & ((1 << WIDTH) - 1))

        self.checks += 1
        assert int(self.dut.count.value) == len(self.model), (
            f"count mismatch: dut={int(self.dut.count.value)} model={len(self.model)}")
        assert bool(int(self.dut.empty.value)) == (len(self.model) == 0), "empty flag mismatch"
        assert bool(int(self.dut.full.value)) == (len(self.model) == DEPTH), "full flag mismatch"
        if expected_dout is not None:
            assert int(self.dut.dout.value) == expected_dout, (
                f"dout mismatch: dut={int(self.dut.dout.value):#04x} "
                f"expected={expected_dout:#04x}")
