# Test Plan

## sync_fifo (WIDTH=8, DEPTH=16)

| # | Feature | Test | Type |
|---|---------|------|------|
| 1 | Fill to full, `full` flag, overflow write ignored | test_fill_and_drain | directed |
| 2 | Drain to empty, `empty` flag, underflow read ignored, data order | test_fill_and_drain | directed |
| 3 | Simultaneous read+write, constant occupancy, pointer wrap-around | test_simultaneous_read_write | directed |
| 4 | Random traffic vs reference model, all flags/count/data checked per cycle | test_constrained_random | constrained-random |
| 5 | Functional coverage closure (11 bins) | asserted in test_constrained_random | coverage |

## uart_tx / uart_rx (planned)

- Baud-rate generation, start/stop bits, LSB-first data order
- Back-to-back frames, framing-error detection, RX sampling offset tolerance
- Loopback TX→RX with random payloads and scoreboard checking
