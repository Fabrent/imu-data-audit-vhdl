# Engineering notes

## Measurement provenance

The original CSV starts with the second row of the headerless capture 06 spreadsheet. Its first two rows are identical. The conversion script verifies this condition and compares every subsequent value with the historical CSV. All eight columns are retained. The capture label alone does not establish which individual test sequence it represents. A separate capture 04 was not spliced in.

| Field | Physical value |
|---|---|
| Tiempo | Original integer counter |
| AccX_g, AccY_g, AccZ_g | Signed counts × 0.000061 g |
| GyroX_dps, GyroY_dps, GyroZ_dps | Signed counts × 0.00875 °/s |
| Temp_C | 25 + signed counts / 256 °C |

There are 7,938 zero counter increments, 14 backward steps and 1,476 forward increments above one. The remaining 7,164 advance by one. These counts describe the file. They do not prove any single cause, such as packet loss. No time-based integration is applied. The original HTML uses a fixed rotation multiplier and illustrative displacement. Its cube does not estimate an absolute trajectory. For quantitative analysis, use the measured channels directly.

## Why the implementation is separate

An earlier laboratory snapshot provides context. Its read index settles on 16, although its comments describe cycling through 7–18. Only one SPI word is actively copied into the main payload alongside the timestamp. This cannot establish the exact firmware used for the complete capture. The archived VHDL toggles the clock after a counter reaches 120. At 12 MHz this gives about 49.6 kHz for a zero-based count. Earlier documentation specifies conflicting rates of 100 kHz and 1 MHz. The reconstruction explicitly chooses the 100 kHz design target.

## Simulation contract

Use an active-high synchronous reset for at least one clock. At 12 MHz, the default 60 clocks per half period give SPI mode 3 at 100 kHz. The master drives MOSI on falling edges and samples MISO on rising edges. Each transaction has 16 bits, MSB first. The six setup words follow the binary values in chapter 4 (10A0, 11A0, 1240, 148B, 1530, 1700 in hex). They require a sensor revision and configuration review before hardware use. Some comments in the historical source disagree with the address bits.

The read sequence covers 0x28–0x2D (acceleration), 0x22–0x27 (gyroscope) and 0x20–0x21 (temperature). Each register is read independently. Acquisition starts every 120,000 cycles after initialization. The first cycle includes configuration and has additional latency. The design has no FIFO, data-ready gating, inter-axis synchronization guarantee or CRC. The testbench models register replies, not the sensor's physical behavior.

### New serial protocol

UART 8N1, non-inverted logic, 104 clocks per bit at 12 MHz (about 115,385 baud). The 18-byte frame is deliberately distinct from the original LabVIEW framing. No byte substitution occurs.

| Offset | Size | Encoding |
|---:|---:|---|
| 0 | 2 | A5 5A sync |
| 2 | 2 | Unsigned frame count, wraps at 65,536 |
| 4 | 6 | Signed X, Y, Z acceleration |
| 10 | 6 | Signed X, Y, Z angular rate |
| 16 | 2 | Signed temperature |

Every 16-bit field is little-endian. Pass one complete packet to `imu.decode`. It validates length and sync. It does not resynchronize an arbitrary serial stream. Historical data is not decoded using this new protocol.

The GHDL testbench accelerates wall-clock simulation with a 10 ns clock and retains the design's cycle ratios. It checks all six writes, two complete read sweeps, the start and stop bits, byte order, both frame counters and the simulated payload. No claim is made about FPGA timing closure or compatibility with a specific wiring harness. Check the board schematic, voltage levels, pin constraints, sensor identity and measured timing before hardware testing.
