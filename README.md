# FPGA IMU Lab

**From SPI register reads to six-axis motion data.** A bench study of the Würth WSEN-ISDS sensor and the Digilent Cmod A7-35T (Artix-7).

![Sample explorer showing three angular rates](docs/preview.png)

Open [index.html](index.html) locally to inspect 16,593 recorded samples. Switch between acceleration, angular rate and temperature, then drag the cursor or play a window. The viewer works offline.

## What this project demonstrates

The original work investigated inertial acquisition on a drone test bench. The FPGA communicates with the sensor over SPI and forwards readings to the host via UART. LabVIEW was used in the original setup. Here the historical measurements can be checked independently, and an alternative digital implementation can be simulated without the board.

| Component | Origin | Verified scope |
|---|---|---|
| [Browser visualizer](original/IMU_DataDisplay.html) | Original HTML from the original experiment | Load the [historical CSV](data/datos_sensores_completos.csv) manually. Requires Three.js and Chart.js from a CDN. |
| [Raw counts](data/raw_06.csv) | Numeric export of laboratory capture 06 | 16,594 rows, including the repeated first record |
| [Conversion and audit](imu.py) | New Python implementation | Reproduces all 16,593 historical CSV records within 1e-10 |
| [SPI reader and UART transmitter](hdl/imu_stream.vhd) | Independent VHDL-2008 reconstruction | Two frames tested against a simulated SPI device |
| [Offline viewer](index.html) | New implementation | Displays the original acquisition order with no interpolation |

## Run locally

Python 3.10+ and its standard library are enough for the data analysis.

```sh
python imu.py
python -m unittest -v
python imu.py --export rebuilt.csv
python build.py
```

With GHDL installed, run the self-checking bench from this directory:

```sh
./simulate.sh
```

Expected output includes `PASS: two frames, 34 SPI transactions, 36 UART bytes`. See [engineering notes](docs/engineering.md) for wire format, conversion factors and limitations.

The original Vivado project, binary VI and bitstream are excluded. The public HDL is a new bench design. It has not been validated on physical hardware and does not implement flight control. No right to redistribute third-party software is implied.
