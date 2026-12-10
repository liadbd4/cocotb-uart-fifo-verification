SIM ?= icarus
TOPLEVEL_LANG ?= verilog
TX_RTL ?= $(CURDIR)/../../rtl/uart_tx.v
RX_RTL ?= $(CURDIR)/../../rtl/uart_rx.v
TOP_RTL ?= $(CURDIR)/../../rtl/uart.v
VERILOG_SOURCES = $(TX_RTL) $(RX_RTL) $(TOP_RTL)
TOPLEVEL = uart
MODULE = test_uart
include $(shell cocotb-config --makefiles)/Makefile.sim
