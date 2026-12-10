SIM ?= icarus
TOPLEVEL_LANG ?= verilog
FIFO_RTL ?= $(CURDIR)/../../rtl/sync_fifo.v
VERILOG_SOURCES = $(FIFO_RTL)
TOPLEVEL = sync_fifo
MODULE = test_fifo
include $(shell cocotb-config --makefiles)/Makefile.sim
