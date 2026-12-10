# cocotb UART + FIFO Verification

[![CI](https://github.com/liadbd4/cocotb-uart-fifo-verification/actions/workflows/ci.yml/badge.svg)](https://github.com/liadbd4/cocotb-uart-fifo-verification/actions/workflows/ci.yml)

A Python-based hardware verification environment for two classic digital
building blocks — a **synchronous FIFO** and a **UART** (TX/RX) — written in
Verilog and verified with [cocotb](https://www.cocotb.org/) on the open-source
Icarus Verilog simulator.

The testbench follows the layered architecture used in industry (UVM-style),
implemented in Python: **driver → monitor → scoreboard with a reference model →
functional coverage**, with directed tests, constrained-random traffic, and
automated regression in CI.

## Status

| Block | RTL | Directed tests | Constrained-random | Functional coverage |
|-------|-----|----------------|--------------------|---------------------|
| Synchronous FIFO (8-bit × 16) | ✅ | ✅ fill/drain, overflow, underflow, simultaneous R/W | ✅ 2,000 cycles, 2,008 scoreboard checks | ✅ 11/11 bins (100%) |
| UART TX/RX (8N1) | ✅ | ✅ TX frame decode, back-to-back, RX framing error + recovery, ±3% baud offset | ✅ 50-byte TX→RX loopback, scoreboard-checked | ✅ 11/11 bins (100%) |

## Repository layout

```
rtl/            Verilog RTL (sync_fifo.v, uart_tx.v, uart_rx.v)
tb/fifo/        cocotb environment + tests for the FIFO
tb/uart/        cocotb environment + tests for the UART
docs/           test plan, mutation results
scripts/        mutation-testing runner
.github/        CI: full regression on every push
```

## Running the tests

Requirements: Python 3.10+, [Icarus Verilog](https://github.com/steveicarus/iverilog)
(`brew install icarus-verilog` on macOS, `apt install iverilog` on Debian/Ubuntu).

```bash
pip install cocotb
cd tb/fifo && make    # FIFO regression:  TESTS=3 PASS=3, coverage 11/11
cd ../uart && make    # UART regression:  TESTS=5 PASS=5, coverage 11/11
```

## Verification approach

- **Reference model / scoreboard:** a Python queue predicts `dout`, `full`,
  `empty` and `count` every cycle; every mismatch fails the test immediately.
- **Constrained random:** read/write probabilities are biased by current FIFO
  occupancy so corner cases (full, empty, wrap-around) are hit frequently,
  not just average traffic.
- **Functional coverage:** 11 bins over occupancy regions and operation
  combinations (including illegal operations: write-when-full,
  read-when-empty). Coverage accumulates across the regression and the
  random test asserts 100% closure.
- **Mutation testing:** 8 single-bug RTL mutants (off-by-one full flag,
  missing overflow/underflow protection, MSB-first UART, no framing check,
  wrong baud rate, ...) are injected one at a time; the regression must kill
  every one. Current score: **8/8 (100%)** — see
  [docs/mutation_results.md](docs/mutation_results.md), reproduce with
  `python3 scripts/run_mutation.py`.

## About

Built by Liad Ben David, 3rd-year B.Sc. Electrical Engineering student at
Bar-Ilan University, as a hands-on design-verification project.
Development uses an AI-assisted workflow (LLM pair-programming) with every
test result verified by simulation and CI.
