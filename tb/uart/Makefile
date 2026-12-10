SIM ?= icarus
TOPLEVEL_LANG ?= verilog
VERILOG_SOURCES = $(PWD)/../../rtl/uart_tx.v $(PWD)/../../rtl/uart_rx.v $(PWD)/../../rtl/uart.v
TOPLEVEL = uart
MODULE = test_uart
include $(shell cocotb-config --makefiles)/Makefile.sim
