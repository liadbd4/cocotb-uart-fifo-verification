# Test Plan

## sync_fifo (WIDTH=8, DEPTH=16)

| # | Feature | Test | Type |
|---|---------|------|------|
| 1 | Fill to full, `full` flag, overflow write ignored | test_fill_and_drain | directed |
| 2 | Drain to empty, `empty` flag, underflow read ignored, data order | test_fill_and_drain | directed |
| 3 | Simultaneous read+write, constant occupancy, pointer wrap-around | test_simultaneous_read_write | directed |
| 4 | Random traffic vs reference model, all flags/count/data checked per cycle | test_constrained_random | constrained-random |
| 5 | Functional coverage closure (11 bins) | asserted in test_constrained_random | coverage |

## uart (8N1, CLKS_PER_BIT=16 in simulation)

| # | Feature | Test | Type |
|---|---------|------|------|
| 1 | TX frame format: start bit, 8 data bits LSB-first, stop bit (monitor decodes waveform) | test_tx_frames | directed |
| 2 | Back-to-back TX frames queued while busy | test_tx_back_to_back | directed |
| 3 | RX reception of bit-banged frames, incl. sender ±3% baud offset | test_rx_frames | directed |
| 4 | Framing error (stop bit low): byte rejected, error pulsed, receiver recovers | test_rx_framing_error | directed |
| 5 | TX→RX loopback, 50 random bytes, scoreboard-checked; coverage closure (11 bins) | test_loopback_random | constrained-random |
