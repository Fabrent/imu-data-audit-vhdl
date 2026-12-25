# Six-axis motion on FPGA | From SPI registers to a 3D IMU replay

**Can you trust a sensor trace when its counter goes backwards?** This study follows a WSEN-ISDS inertial sensor from a digital interface to an offline signal explorer. A row-by-row check reproduces **16,593 recorded samples**. An independent timing audit finds **14 counter reversals**. The first check establishes numerical consistency. The second limits what can be inferred about motion over time.

![Estimated sensor tilt during a recorded pitch movement, shown on a schematic board](docs/tour.gif)

[Offline viewer](index.html) · [Capture analysis](imu.py) · [VHDL reader](hdl/imu_stream.vhd) · [Testbench](hdl/tb.vhd) · [Engineering notes](docs/engineering.md)

> **Try it in 60 seconds.** Download and unzip the project. Double-click `index.html` in the project folder. GitHub displays the HTML source. The downloaded viewer runs offline with no server or installation.

1. Choose **Pitch motion**, then press **Play**. Compare the orange Y-axis rate with the estimated tilt. Drag the board to orbit the camera. Reset view restores the camera without moving the cursor.
2. Select **Next reversal**. At row 4,236 the counter falls from 3,071 to 2,816. Switch to the full window to see the rest of the capture.
3. Choose **Temperature dip**, inspect row 13,368 and export a window. The CSV preserves all seven physical channels, the original counter and the one-based row number.
4. Scroll to the packet inspector. Move the slider to compare the signed counts with their engineering units and the new example wire format.

## What was measured and what was simulated

| Evidence | Scope | Result |
|---|---|---|
| Capture 06 | Raw spreadsheet counts exported to [CSV](data/raw_06.csv) | 16,594 raw rows, including a repeated first record |
| Historical conversion | [Physical-unit CSV](data/datos_sensores_completos.csv) compared with independent Python conversion | All 16,593 rows agree within 1e−10 absolute tolerance |
| Digital simulation | Self-checking VHDL-2008 bench with a simulated SPI device | 34 SPI transactions and 36 UART bytes across two frames |
| Interactive replay | Acceleration, angular rate and temperature by acquisition row | 3D tilt estimate, adjustable playback and window export |

The recorded values come from the historical laboratory setup. The VHDL implements a separately reconstructed acquisition path for a Cmod A7-35T design target. It has not been used to reproduce this capture on a physical board. The browser builds example packets from the measurements so the conversion can be inspected without access to the original LabVIEW program.

## A sample you can verify by hand

At **row 2,460** of the converted CSV, the counter is 1,561. The corresponding record is raw row 2,461 because the first two raw records are identical and the original conversion omitted the first.

![Selected sample decoded into physical units and little-endian bytes](docs/detail.png)

| Field | Raw count | Rule | Value |
|---|---:|---|---:|
| Acceleration X | 1,491 | × 0.000061 | 0.090951 g |
| Acceleration Y | 2,886 | × 0.000061 | 0.176046 g |
| Acceleration Z | 16,235 | × 0.000061 | 0.990335 g |
| Angular rate X | −396 | × 0.00875 | −3.465 °/s |
| Angular rate Y | −643 | × 0.00875 | −5.62625 °/s |
| Angular rate Z | 475 | × 0.00875 | 4.15625 °/s |
| Temperature | −596 | 25 + count / 256 | 22.671875 °C |

Here is that sample packed into the reconstructed 18-byte format. Each signed measurement uses two's complement with the low byte first. For example, the last two bytes AC FD give 0xFDAC, or −596 as a signed 16-bit integer.

```python
from imu import decode

frame = bytes.fromhex("A5 5A 19 06 D3 05 46 0B 6B 3F 74 FE 7D FD DB 01 AC FD")
tick, ax, ay, az, gx, gy, gz, temperature = decode(frame)
assert tick == 1561
assert temperature == 22.671875
```

## From SPI to UART

| Block | Design decision | Why it matters |
|---|---|---|
| Clock divider | 12 MHz target clock, 60 cycles per half period | The two half-periods produce a 100 kHz SCK. |
| SPI mode 3 | Six writes at startup, then 14 independent 16-bit register reads per frame | The high byte carries the command. The low byte returns the selected register. |
| Frame builder | A5 5A sync, one unsigned counter, seven signed words | A fixed frame makes sign and byte-order errors straightforward to test. |
| UART 8N1 | 104 clocks per bit, approximately 115,385 baud | 18 bytes × 10 bits take 1.56 ms of the nominal 10 ms frame interval. |
| Simulation | Two acquisition sweeps with predictable replies | Six setup writes + 2 × 14 reads = 34 transactions. The receiver checks every transmitted byte. |

The logic reads acceleration registers 0x28–0x2D, angular rate 0x22–0x27, then temperature 0x20–0x21. It does not guarantee simultaneous sampling across axes. The interface lacks data-ready gating, a FIFO and a CRC. Board-level pin assignments, clock constraints and the actual sensor configuration require verification before physical use. This design does not implement a flight controller.

## What the counter reveals

There are 16,592 transitions between the 16,593 recorded rows.

| Counter difference | Transitions | Interpretation |
|---|---:|---|
| +1 | 7,164 | One counter step |
| 0 | 7,938 | Repeated counter value |
| Greater than +1 | 1,476 | Forward jump |
| Below 0 | 14 | Counter reversal |

No rows were silently removed to smooth these jumps. The temperature channel includes values of −35.8633 °C and −3.8555 °C at rows 13,368 and 14,069. Those values call for inspection of the original acquisition chain. The file alone cannot distinguish a physical event from a framing or conversion problem.

**How the 3D view works.** The local mean acceleration over up to 15 rows gives roll from atan2(ay, az) and pitch from atan2(−ax, √(ay² + az²)). The estimate assumes that gravity dominates linear acceleration. The scene fixes yaw at zero. It does not integrate a trajectory or recover absolute heading. The camera moves independently of the sensor. Playback speed is measured in rows per second.

## Reproduce the checks

Python 3.10+ and the standard library are enough to check the data. Run from the repository root. The optional export refuses to overwrite an existing file.

```sh
python imu.py
python -m unittest -v
python imu.py --export rebuilt.csv
python build.py
```

The build verifies the counts and regenerates [index.html](index.html) from [view.html](view.html). Edit the template before rebuilding. To run the HDL bench with GHDL installed:

```sh
sh simulate.sh
```

Expected completion message:

```text
PASS: two frames, 34 SPI transactions, 36 UART bytes
```

The [engineering notes](docs/engineering.md) document clock assumptions, byte offsets and differences from the earlier hardware snapshot. The [historical visualizer](original/IMU_DataDisplay.html) is retained for comparison. It requires external Three.js and Chart.js resources and uses an illustrative rotation multiplier. Use the root viewer for offline analysis.

## Future validation

Capture a synchronized reference clock and logic-analyzer trace first. Compare the host counter against the wire bytes at each reversal. Only after establishing time alignment should a new trial evaluate drift or compare a fused attitude estimate against an independent orientation reference.
