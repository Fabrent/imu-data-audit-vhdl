#!/bin/sh
# Simulate the reconstructed VHDL design (hdl/) with GHDL. Simulation only; no hardware involved.
# Analyse, elaborate and run as separate steps: the sequence that the LLVM and GCC backends of
# GHDL require (not run where this script was written; CI runs it with the Ubuntu GHDL package).
# On success the testbench prints a line containing
# "PASS: two frames, 34 SPI transactions, 36 UART bytes".
set -eu
cd "$(dirname "$0")"
ghdl -a --std=08 hdl/imu_stream.vhd hdl/tb.vhd
ghdl -e --std=08 tb
ghdl -r --std=08 tb --assert-level=error
