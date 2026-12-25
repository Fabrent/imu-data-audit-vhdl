#!/bin/sh
set -eu
ghdl -a --std=08 hdl/imu_stream.vhd hdl/tb.vhd
ghdl -r --std=08 tb --assert-level=error
