# Engineering notes

These notes cover the recorded capture, the reconstructed SPI-to-UART design and how the two relate. `test_evidence.py` recomputes every capture number below, and the clock, divider, UART and frame figures of the design. The per-transaction and per-sweep clock counts come from reading the state machine in `hdl/imu_stream.vhd`. Evidence classes and the audit findings are listed in [evidence.md](evidence.md).

## Measurement provenance

`data/raw_06.csv` holds 16,594 rows of signed counts. Its header line (`tick,ax,ay,az,gx,gy,gz,temp`) is not recorded data; it was presumably added on export (the capture 06 spreadsheet the counts came from is not in this repository). `data/datos_sensores_completos.csv` is the historical conversion to physical units, with 16,593 rows.

- **Row mapping.** Converted row r equals raw row r + 1. Raw rows 1 and 2 are identical, and the historical conversion starts at raw row 2. Why the converter skipped the first record is unknown.
- **Offset check.** An offset of +1 is the only alignment that matches every row. Offsets 0 and +2 each leave more than 8,000 rows unmatched.
- **Single source.** Every historical row derives exactly from `raw_06.csv`. No other capture was spliced in.
- **Verification.** `imu.verified()` checks the duplicated first record and compares every converted value with the historical CSV. All eight columns are kept.
- **Scope of the label.** The label "capture 06" does not by itself establish which test sequence the file represents.

| Field | Historical name | Conversion that reproduces the historical text |
|---|---|---|
| Counter | `Tiempo` | integer, unchanged; its unit is unknown |
| Acceleration X, Y, Z | `AccX_g`, `AccY_g`, `AccZ_g` | count × 0.061 / 1000 g |
| Angular rate X, Y, Z | `GyroX_dps`, `GyroY_dps`, `GyroZ_dps` | count × 8.75 / 1000 °/s |
| Temperature | `Temp_C` | 25 + count / 256 °C |

With these expressions, all 132,744 cells match the historical file as text in Python's shortest representation; for example, `0.09095099999999999` and `-3.465`. `imu.scale` uses × 0.000061 and × 0.00875 instead. These agree within 1e-10 in every cell, but are bitwise equal in only 437 of the 16,593 rows. The viewer and `python imu.py --export` use `imu.scale`.

### What the counter shows

Over the 16,592 transitions:

| Δcounter | Count | Note |
|---|---:|---|
| +1 | 7,164 | single step |
| 0 | 7,938 | 7,911 rows are exact copies of the previous row; 27 repeat only the counter |
| > +1 | 1,476 | 1,462 ordinary jumps of +2 to +56; 13 partners of one-row spikes or dips; 1 at row 3,788 (+257) |
| < 0 | 14 | 13 from a single out-of-context record; 1 at row 4,236 |

That leaves 8,682 distinct consecutive records.

**The 13 out-of-context records.** These are rows 5,896; 12,113; 13,368; 14,004; 14,057; 14,069; 15,386; 15,546; 16,082; 16,119; 16,253; 16,299 and 16,493. In each, the counter and 1 to 6 of the 7 data fields differ from both neighbours by more than 4,000 counts, while the neighbours are ordinary and advance by +3 to +18 across the record. Two of them hold the only temperatures below 20 °C:

- **Row 13,368: −35.86328125 °C.** The temperature word 0xC323 is the byte swap of the GyroZ word 0x23C3. AccY (−574) equals the temperature count of the next row. AccX reads +1.947 g between neighbours near 0 g.
- **Row 14,069: −3.85546875 °C.** The temperature word 0xE325 is the byte swap of 0x25E3, which is GyroZ + 1. AccX reads +1.941 g.

**Row 4,236.** Counter values 0x0A00–0x0AFF never occur, while 0x0B00–0x0BFF occur twice: in rows 3,788–4,235 and again in rows 4,236–4,639. The other channels are continuous across both boundaries.

**Byte fingerprints.** Across the 8,682 distinct records, the byte 0x0A never appears in any field, and 0x42 never appears as a low byte.

**Periodic records.** For k = 0 to 20, 13 of the counter values 0x0424 + 513·k occur, and the k = 3 record appears at 0x0B27 (0x0A27 never occurs, like every value 0x0A00–0x0AFF): 14 records in all, while the other 7 values never occur. Each of the 14 reads 1.27–1.75 °C below its neighbours. One of them, row 1,658 at 20.93359375 °C, is the lowest temperature outside the two rows above.

**Interpretation.** All of this is consistent with a historical chain that recorded 0x0A bytes as 0x0B and dropped or corrupted records that contained 0x42. One mechanism that would leave such fingerprints is a host that treats some byte values as delimiters. This remains a hypothesis: the files cannot prove a cause.

No time-based integration is applied here, and the viewer plays rows, not time. The historical HTML labels the counter in seconds, rotates its cube by gyro × 0.008 per row and offsets it by acceleration × 0.3. Its cube therefore does not estimate a trajectory. For quantitative work, use the recorded channels directly.

## Historical capture versus reconstructed path

| | Historical capture 06 | Reconstructed VHDL path (`hdl/`) |
|---|---|---|
| What it is | recorded counts and their historical conversion | a design written later for this study |
| Host and framing | a LabVIEW program; the framing is unknown | 18-byte frame: A5 5A sync, then little-endian words |
| Clock and rates | unknown | 12 MHz clock, SPI mode 3 at 100 kHz, UART 8N1 at about 115,385 baud, one frame every 10 ms |
| Counter | `Tiempo`, unit unknown | 16-bit frame count that wraps at 65,536 |
| Evidence | 16,594 raw rows and an exactly reproduced conversion | testbench assertions, run by GHDL in CI; no hardware |
| Used to record capture 06 | yes | no |

The historical firmware and host program are not in this repository. The original report (not included) quotes both 100 kHz and 1 MHz for the SPI clock; the reconstruction chooses 100 kHz. The example packets in the viewer and README are re-encodings of recorded rows into the new format; they never existed on the historical wire.

## Simulation contract

- **Reset.** An active-high synchronous reset, held for at least one clock.
- **SPI mode 3 at 100 kHz.** The clock is 12 MHz and the default divider is 60 clocks per half period: 12 MHz / (2 × 60) = 100 kHz. SCK idles high. The master drives MOSI on falling edges and samples MISO on rising edges. Each transaction is 16 bits, MSB first.
- **Transaction timing.** Each transaction takes 34 divider ticks, which is 2,040 clocks or 170 µs, including 60 clocks with CS high.
- **Setup words.** After reset the design writes six setup words: 0x10A0, 0x11A0, 0x1240, 0x148B, 0x1530 and 0x1700.
  - The VHDL comment says they come from the experimental setup. The only other source is the original report, which is not included.
  - Review them against the WSEN-ISDS datasheet and the intended configuration before any hardware use. For example, 0x148B writes 0x8B to register 0x14, whose low bits may select a self-test mode.
- **Read order.** One sweep reads acceleration (0x28–0x2D), angular rate (0x22–0x27) and then temperature (0x20–0x21). Each register is a separate 16-bit transaction: the read bit 0x80 and the address go in the high byte, a dummy 0x00 in the low byte.
  - A sweep of 14 reads takes 28,560 clocks (2.38 ms). The axes are therefore not sampled simultaneously.
  - The first period also includes the six writes, so its sweep takes 40,800 clocks.
- **Frame period.** Acquisition restarts every 120,000 clocks (10 ms).
- **Frame budget.** The design asserts `frame_cycles > 20·35·60 + 180·104 + 4 = 60,724`, a conservative bound. The UART needs 18 bytes × 10 bits × 104 clocks = 18,720 clocks (1.56 ms) per frame.
- **Not included.** There is no FIFO, no data-ready gating, no guarantee of synchronisation between axes and no CRC.

### New serial protocol

UART 8N1 with non-inverted logic, at 104 clocks per bit and 12 MHz: 115,384.6 baud, about 0.16 % above 115,200. The 18-byte frame is a new design. It makes no claim to match the historical LabVIEW framing, which is unknown. It carries every byte value unchanged, with no escaping or byte substitution.

| Offset | Size | Encoding |
|---:|---:|---|
| 0 | 2 | A5 5A sync |
| 2 | 2 | Unsigned frame count, wraps at 65,536 |
| 4 | 6 | Signed X, Y, Z acceleration (registers 0x28–0x2D) |
| 10 | 6 | Signed X, Y, Z angular rate (registers 0x22–0x27) |
| 16 | 2 | Signed temperature (registers 0x20–0x21) |

Every 16-bit field is little-endian. Pass one complete packet to `imu.decode`, which validates the length and the sync bytes. It does not resynchronise an arbitrary serial stream. Historical data is not decoded with this protocol.

### Testbench

`hdl/tb.vhd` runs the design with a 10 ns clock period instead of 83.3 ns. This shortens simulated time only; the cycle counts and ratios are unchanged.

**What it asserts:**

- SCK is high when CS falls;
- the six setup words and the 28 read commands, 34 transactions in all;
- the start and stop bits of all 36 UART bytes in two frames;
- A5 5A, frame counts 0 and 1, and the byte-to-offset mapping, because each register gets a distinct reply byte.

On success it reports a line containing `PASS: two frames, 34 SPI transactions, 36 UART bytes` and then calls `std.env.finish`.

**What it does not check:**

- **The device model echoes the command byte** (`reply := cmd(15 downto 8)`), so every payload byte is in 0xA0–0xAD and is identical in both frames. Register contents, sign handling and stale-payload bugs are never exercised.
- **Timing.** There are no assertions on the SCK period, CS setup and hold, the frame period, or extra SCK pulses.
- **Completion order.** The UART checker prints PASS without waiting for the SPI checker. By construction, the last SPI transaction ends before the second frame is sent, but this is not asserted.
- **Not covered:** a counter wrap at 65,535, reset during operation, data-ready behaviour and real sensor behaviour.

`simulate.sh` analyses, elaborates (`ghdl -e`) and runs the design as three separate steps, the sequence that the LLVM and GCC backends of GHDL require. GHDL was not available where this revision was prepared, so the script has not been run here. CI installs GHDL from the Ubuntu packages and runs it; the first CI run (commit be0e9e8) printed `PASS: two frames, 34 SPI transactions, 36 UART bytes` at 1,672,315 ns of simulated time.

### Notes from reading the RTL

`hdl/*.vhd` are unchanged in this revision. A reading of the RTL found no functional bug for the default generics. Minor points:

- `buffer_in(0..3)` is never written. This is harmless, because the packet overwrites those bytes.
- `pos`, `rx`, `octet` and `bit_no` are not reset. This is also harmless.
- The overrun guards are simulation-only assertions. In hardware an overrun would silently restart the sweep.

No claim is made about FPGA timing closure, a particular board or compatibility with a specific wiring harness. Before any hardware test, check the board schematic, voltage levels, pin constraints, sensor identity and measured timing.
