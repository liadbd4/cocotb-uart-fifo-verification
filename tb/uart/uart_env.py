"""Layered cocotb environment for the UART (8N1).

TX driver   - pulses tx_start with a byte
TX monitor  - decodes the serial tx waveform (start/data/stop, LSB first)
RX driver   - bit-bangs serial frames into rx (with optional framing error
              and baud-rate offset)
RX monitor  - captures rx_valid bytes and framing_error pulses
Coverage    - functional bins over data patterns and error cases
"""
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

CLK_NS = 10
CLKS_PER_BIT = 16
BIT_NS = CLK_NS * CLKS_PER_BIT


class UartCoverage:
    def __init__(self):
        self.bins = {
            "data_00": 0, "data_ff": 0, "data_55": 0, "data_aa": 0,
            "data_random": 0, "tx_back_to_back": 0, "rx_valid": 0,
            "framing_error": 0, "baud_offset_fast": 0, "baud_offset_slow": 0,
            "loopback": 0,
        }

    def sample_data(self, byte):
        key = {0x00: "data_00", 0xFF: "data_ff",
               0x55: "data_55", 0xAA: "data_aa"}.get(byte, "data_random")
        self.bins[key] += 1

    def report(self):
        hit = sum(1 for v in self.bins.values() if v > 0)
        pct = 100.0 * hit / len(self.bins)
        lines = [f"Functional coverage: {hit}/{len(self.bins)} bins = {pct:.1f}%"]
        lines += [f"  {k}: {v}" for k, v in self.bins.items()]
        return "\n".join(lines), pct


SHARED_COVERAGE = UartCoverage()


class UartEnv:
    def __init__(self, dut):
        self.dut = dut
        self.coverage = SHARED_COVERAGE
        self.tx_decoded = []      # bytes decoded from tx pin by monitor
        self.rx_received = []     # bytes captured on rx_valid
        self.framing_errors = 0
        self._loopback = False

    async def start(self):
        cocotb.start_soon(Clock(self.dut.clk, CLK_NS, unit="ns").start())
        self.dut.rst_n.value = 0
        self.dut.tx_start.value = 0
        self.dut.tx_data.value = 0
        self.dut.rx.value = 1
        await RisingEdge(self.dut.clk)
        await RisingEdge(self.dut.clk)
        self.dut.rst_n.value = 1
        await RisingEdge(self.dut.clk)
        cocotb.start_soon(self._tx_monitor())
        cocotb.start_soon(self._rx_monitor())

    # ---------- monitors ----------
    async def _tx_monitor(self):
        while True:
            await FallingEdge(self.dut.tx)          # start bit begins
            await Timer(BIT_NS // 2, unit="ns")     # mid start-bit
            assert int(self.dut.tx.value) == 0, "start bit not low at mid-bit"
            byte = 0
            for i in range(8):
                await Timer(BIT_NS, unit="ns")
                byte |= int(self.dut.tx.value) << i  # LSB first
            await Timer(BIT_NS, unit="ns")
            assert int(self.dut.tx.value) == 1, "stop bit not high"
            self.tx_decoded.append(byte)

    async def _rx_monitor(self):
        while True:
            await RisingEdge(self.dut.clk)
            if int(self.dut.rx_valid.value):
                self.rx_received.append(int(self.dut.rx_data.value))
                self.coverage.bins["rx_valid"] += 1
            if int(self.dut.framing_error.value):
                self.framing_errors += 1
                self.coverage.bins["framing_error"] += 1

    async def _loopback_forwarder(self):
        while self._loopback:
            await RisingEdge(self.dut.clk)
            self.dut.rx.value = int(self.dut.tx.value)

    def set_loopback(self, on):
        self._loopback = on
        if on:
            self.coverage.bins["loopback"] += 1
            cocotb.start_soon(self._loopback_forwarder())

    # ---------- drivers ----------
    async def tx_send(self, byte, wait_done=True):
        self.coverage.sample_data(byte)
        while int(self.dut.tx_busy.value):
            await RisingEdge(self.dut.clk)
        await RisingEdge(self.dut.clk)  # one idle cycle: FSM back in IDLE
        self.dut.tx_data.value = byte
        self.dut.tx_start.value = 1
        await RisingEdge(self.dut.clk)
        self.dut.tx_start.value = 0
        await RisingEdge(self.dut.clk)  # let tx_busy assert before returning
        if wait_done:
            await RisingEdge(self.dut.tx_done)

    async def rx_send_frame(self, byte, stop_bit=1, baud_factor=1.0):
        """Bit-bang one 8N1 frame into rx. baud_factor>1 = sender faster."""
        self.coverage.sample_data(byte)
        if baud_factor > 1.0:
            self.coverage.bins["baud_offset_fast"] += 1
        elif baud_factor < 1.0:
            self.coverage.bins["baud_offset_slow"] += 1
        bit_ps = round(BIT_NS * 1000 / baud_factor)
        self.dut.rx.value = 0                       # start bit
        await Timer(bit_ps, unit="ps")
        for i in range(8):
            self.dut.rx.value = (byte >> i) & 1     # LSB first
            await Timer(bit_ps, unit="ps")
        self.dut.rx.value = stop_bit                # stop bit
        await Timer(bit_ps, unit="ps")
        self.dut.rx.value = 1
        await Timer(BIT_NS, unit="ns")              # idle gap
