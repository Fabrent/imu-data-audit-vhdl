# 6-axis IMU data audit and 3D tilt viewer, plus a VHDL SPI-to-UART testbench

Accelerometer and gyroscope data: 16,593 rows reproduced exactly from raw counts, 14 counter reversals, 7,911 duplicates; tilt is roll and pitch only.

![CI](https://github.com/Fabrent/imu-data-audit-vhdl/actions/workflows/ci.yml/badge.svg)

**Question.** Can one recorded capture (capture 06) from a WSEN-ISDS six-axis IMU be trusted as a time series, and what can a 3D replay of it honestly show?

**Result.** All 16,593 rows of the historical physical-unit CSV are reproduced exactly, as text, from the raw counts (raw rows 2–16,594; raw row 1 repeats row 2). The recorded counter is not a clean time base: 7,911 rows repeat the previous row exactly, and 13 of its 14 reversals come from single out-of-context records, which include the only two temperatures below 20 °C (−35.86 °C and −3.86 °C).

**Limit.** These patterns are consistent with record or framing errors in the historical acquisition chain. That chain is not in this repository, so the mechanism remains a hypothesis. The 3D board shows a tilt estimate from the mean acceleration direction, with yaw fixed at 0°. It is not a reference orientation. The VHDL SPI-to-UART design is a later reconstruction. It exists in simulation only, was never run on hardware and was never used to record this capture.

**Try it.** Download the ZIP (**Code → Download ZIP**) and unzip it, or clone the repository, then double-click `index.html`. It runs offline in a web browser, with no server or installation (GitHub itself only shows the HTML source). To recompute the numbers, run `python -m unittest -v` from the repository root (Python 3.10+, standard library only).

![The shipped viewer replaying the pitch motion: a schematic board shows the tilt estimate while the angular-rate chart scrolls under a cursor](docs/tour.gif)

*Recorded from the shipped `index.html` in headless Chromium: Pitch motion, 50 rows/s, Play (converted rows 2,600 to 2,994, 8 s). Near |pitch| = 90° the roll estimate is unstable, so the board swings edge-on.*

## One-minute walkthrough

1. Press **Pitch motion**, choose **50 rows/s** and press **▶ Play**. The board follows the tilt estimate and the chart shows angular rate in °/s around the cursor. Drag the board to orbit the camera, or click the board (or Tab to it) and use the arrow keys; **−**, **+** and **Reset view** change only the camera.
2. Press **Next reversal →**. The first stop is row 4,236, where the counter falls from 3,071 (0x0BFF) to 2,816 (0x0B00). Each press stops on a row where the counter decreases. For the 13 out-of-context records, that is the row after a one-row spike, or the dip itself. Choose **Full capture** in the window menu to see all 16,593 rows.
3. Press **Temperature dip** to jump to row 13,368 with the temperature signal selected. Switch the signal menu to acceleration and angular rate: the same record also stands out in those traces. The second record below 20 °C, row 14,069, has no button. **Next reversal** stops one row after it, at row 14,070. To reach it, drag the slider close to it, then step one row at a time with the ← and → keys.
4. Scroll to **Inspect the selected sample**. Each field of the cursor row appears as a count, as little-endian bytes in the reconstructed 18-byte format, and as a conversion rule and reading.
5. Press **Export window ↓** to download a CSV of the rows in the chart window. `Row` is the converted row (raw row = `Row` + 1) and `Tiempo` is the recorded counter. The seven channels are recomputed from the counts and match the historical CSV within 1e-10 absolute (g, °/s, °C).

## Architecture

```text
Recorded evidence                    Checks and build               Outputs
-----------------                    ----------------               -------
data/raw_06.csv                 -+
  16,594 rows of signed counts   +-> imu.py verified(): convert --> python imu.py
data/datos_sensores_completos.csv+   each raw row, compare with       (counter summary)
  16,593 rows, historical units -+   the historical CSV (1e-10)     python imu.py --export
view.html (editable template)   ---> build.py render()          --> index.html: offline viewer
                                                                    (3D tilt board, playback
                                                                    chart, byte inspector,
                                                                    window CSV export)
all of the above                ---> test_*.py (30 tests)       --> pass / fail, also in CI

Reconstruction, simulation only (never used to record capture 06)
hdl/imu_stream.vhd: SPI mode 3 at 100 kHz -> 18-byte A5 5A frame -> UART 8N1, 115,385 baud
hdl/tb.vhd: device model that echoes the command byte; checks 34 SPI words, 36 UART bytes
simulate.sh: GHDL analyse, elaborate, run -> prints the PASS line (see Reproduce)
imu.decode(): parses one packet in that reconstructed format
```

| Component | Inputs | Outputs | Evidence class |
|---|---|---|---|
| `data/raw_06.csv`, `data/datos_sensores_completos.csv` | historical acquisition (not in this repository) | signed counts; historical physical units | experimental evidence |
| `original/IMU_DataDisplay.html` | historical CSV | historical 3D and chart visualizer (needs network) | recovered |
| `imu.py`, `build.py`, `view.html` → `index.html` | both CSV files | verified rows, offline viewer, CSV export | new analysis code |
| `hdl/imu_stream.vhd`, `hdl/tb.vhd`, `simulate.sh`, `imu.decode` | VHDL constants | simulated SPI words and UART bytes | reconstruction |
| Example packets in the viewer and below | one recorded row | 18 bytes in the reconstructed format | synthetic (re-encoded) |

## Results

| Quantity | Value | Checked by |
|---|---|---|
| Raw data rows in `data/raw_06.csv` (plus a header line, presumably added on export) | 16,594 rows | `test_evidence.RowAccounting` |
| Rows in the historical CSV `data/datos_sensores_completos.csv` | 16,593 rows | `test_evidence.RowAccounting` |
| Row mapping | converted row r = raw row r + 1; raw rows 1 and 2 are identical; offset +1 is the only alignment | `test_offset_one_is_the_only_alignment` |
| Cells reproduced exactly as text with × 0.061 / 1000, × 8.75 / 1000 and 25 + count / 256 | 132,744 of 132,744 | `test_exact_text_reproduction` |
| Agreement of `imu.scale` (× 0.000061, × 0.00875) with the historical CSV | within 1e-10 absolute (g, °/s, °C) in every cell; 437 of 16,593 rows bitwise equal | `test_imu_scale_within_tolerance`, `test_project` |
| Counter transitions | 16,592 | `test_evidence.CounterTransitions` |
| Δcounter = +1 | 7,164 transitions | same |
| Δcounter = 0 | 7,938 transitions; 7,911 rows are exact copies of the previous row, 27 repeat only the counter | `test_duplicates` |
| Distinct consecutive records | 8,682 (47.7 % of rows repeat the previous record) | `test_duplicates` |
| Δcounter > +1 | 1,476 transitions | `test_counts` |
| Δcounter < 0 | 14 transitions: 13 from a single out-of-context record, 1 at row 4,236, where the repeated 0x0B block starts its second pass | `test_13_reversals_follow_a_single_record_corruption`, `test_row_4236_repeats_the_0x0B_block` |
| Temperatures below 20 °C | row 13,368: −35.86328125 °C; row 14,069: −3.85546875 °C | `test_two_records_below_20C` |
| Lowest temperature outside those two rows | 20.93359375 °C at row 1,658 (one of the periodic records below) | `test_two_records_below_20C` |
| Reconstructed SPI clock | 12 MHz / (2 × 60) = 100 kHz, mode 3 | `test_vhdl_constants_match_the_documentation` |
| Reconstructed UART | 12 MHz / 104 = 115,384.6 baud (≈ 115,385), 8N1; 18 bytes × 10 bits × 104 clocks = 1.56 ms of the 10 ms (120,000-clock) frame period | same |
| Testbench scope | 34 SPI transactions (6 setup writes + 2 × 14 reads) and 36 UART bytes (2 frames × 18) | same; GHDL in CI passed on the first run (commit be0e9e8) at 1.672 ms simulated time; not run locally |

No row is removed by this repository. The viewer, the tests and `imu.py --export` use all 16,593 converted rows, including the out-of-context records listed below.

The 14 counter reversals (converted rows; "counter" is the value at rows r − 1 and r):

| # | Row r | Raw row | Counter r − 1 → r | Δ | Pattern |
|---:|---:|---:|---|---:|---|
| 1 | 4,236 | 4,237 | 3,071 → 2,816 (0x0BFF → 0x0B00) | −255 | low byte wraps FF → 00 without a high-byte carry; starts a second pass through 0x0B00–0x0BFF (the first began at row 3,788) |
| 2 | 5,897 | 5,898 | 38,415 → 3,973 | −34,442 | return after an isolated high spike at row 5,896 |
| 3 | 12,114 | 12,115 | 17,440 → 8,240 | −9,200 | return after a spike at row 12,113 |
| 4 | 13,369 | 13,370 | 32,870 → 9,136 | −23,734 | return after a spike at row 13,368 (temperature −35.86 °C) |
| 5 | 14,004 | 14,005 | 9,625 → 164 | −9,461 | isolated low dip at row 14,004, then return |
| 6 | 14,058 | 14,059 | 51,712 → 9,668 | −42,044 | return after a spike at row 14,057 |
| 7 | 14,070 | 14,071 | 32,114 → 9,678 | −22,436 | return after a spike at row 14,069 (temperature −3.86 °C) |
| 8 | 15,387 | 15,388 | 55,296 → 10,692 | −44,604 | return after a spike at row 15,386 |
| 9 | 15,547 | 15,548 | 17,450 → 10,799 | −6,651 | return after a spike at row 15,546 |
| 10 | 16,082 | 16,083 | 11,199 → 1,197 | −10,002 | isolated low dip at row 16,082, then return |
| 11 | 16,120 | 16,121 | 57,856 → 11,253 | −46,603 | return after a spike at row 16,119 |
| 12 | 16,253 | 16,254 | 11,363 → 1,087 | −10,276 | isolated low dip at row 16,253, then return |
| 13 | 16,300 | 16,301 | 57,344 → 11,413 | −45,931 | return after a spike at row 16,299 |
| 14 | 16,494 | 16,495 | 17,453 → 11,572 | −5,881 | return after a spike at row 16,493 |

## A sample you can verify by hand

Converted row 2,460 is raw row 2,461. Its counter is 1,561.

![The viewer's byte inspector at converted row 2,460: an example packet in the reconstructed format and, per field, the count, little-endian bytes, conversion and reading](docs/detail.png)

| Field | Count | 16-bit word | Bytes, low first | Rule | Value | Text in the historical CSV |
|---|---:|---|---|---|---:|---|
| Counter | 1,561 | 0x0619 | 19 06 | unsigned | 1,561 | `1561` |
| Acceleration X | 1,491 | 0x05D3 | D3 05 | × 0.061 / 1000 | 0.090951 g | `0.09095099999999999` |
| Acceleration Y | 2,886 | 0x0B46 | 46 0B | × 0.061 / 1000 | 0.176046 g | `0.17604599999999998` |
| Acceleration Z | 16,235 | 0x3F6B | 6B 3F | × 0.061 / 1000 | 0.990335 g | `0.990335` |
| Angular rate X | −396 | 0xFE74 | 74 FE | × 8.75 / 1000 | −3.465 °/s | `-3.465` |
| Angular rate Y | −643 | 0xFD7D | 7D FD | × 8.75 / 1000 | −5.62625 °/s | `-5.62625` |
| Angular rate Z | 475 | 0x01DB | DB 01 | × 8.75 / 1000 | 4.15625 °/s | `4.15625` |
| Temperature | −596 | 0xFDAC | AC FD | 25 + count / 256 | 22.671875 °C | `22.671875` |

- **Sign and byte order.** The last two bytes AC FD form the little-endian word 0xFDAC = 64,940. As a signed 16-bit value this is 64,940 − 65,536 = −596. The temperature is then 25 − 596 / 256 = 25 − 2.328125 = 22.671875 °C, which is exact in binary.
- **Why the CSV text looks odd.** 1,491 × 0.061 = 90.951 mg, or 0.090951 g. The historical file stores `0.09095099999999999`, which is exactly the double-precision result of 1491 × 0.061 / 1000. The same rules reproduce all 132,744 cells (tested). This suggests, but does not prove, that the converter worked in mg/LSB and mdps/LSB and divided by 1000; the converter is not included.
- **Tilt with one row (N = 1).** roll = atan2(0.176046, 0.990335) = 10.08° and pitch = atan2(−0.090951, √(0.176046² + 0.990335²)) = −5.17°.
- **Tilt as the viewer shows it (N = 15).** The window covers rows 2,453 to 2,467: 15 rows, but only 9 distinct records. The mean acceleration is (0.095518, 0.183037, 0.996760) g. This gives roll = atan2(0.183037, 0.996760) = 10.4° and pitch = atan2(−0.095518, √(0.183037² + 0.996760²)) = −5.4°.
- **The example packet.** The 18 bytes below put the same counts into the reconstructed format. This is a re-encoding made for illustration: capture 06 was never transmitted in this format, and its historical framing is unknown.

```python
from imu import decode

frame = bytes.fromhex("A5 5A 19 06 D3 05 46 0B 6B 3F 74 FE 7D FD DB 01 AC FD")
tick, ax, ay, az, gx, gy, gz, temperature = decode(frame)
assert tick == 1561
assert temperature == 22.671875
```

## What the evidence shows and does not show

**What the files show** (the observations are checked by `test_evidence.py`; the hypothesis is not):

- **13 single-record corruptions.** These are rows 5,896; 12,113; 13,368; 14,004; 14,057; 14,069; 15,386; 15,546; 16,082; 16,119; 16,253; 16,299 and 16,493. In each, the counter (by at least 5,881) and 1–6 of the 7 data fields differ from both neighbours by more than 4,000 counts, while the neighbours themselves advance by +3 to +18. Each one produces one of the reversals: on the next row after the 10 spikes, and on the record itself for the 3 dips.
- **A repeated counter block.** Counter values 0x0A00–0x0AFF never occur. Values 0x0B00–0x0BFF occur in two passes, rows 3,788–4,235 and 4,236–4,639 (852 rows in total). Across the 8,682 distinct records, the byte 0x0A never appears in any field, and 0x42 never appears as a low byte.
  - *Hypothesis:* somewhere in the historical chain, 0x0A bytes were recorded as 0x0B, which would make the first pass a relabelled 0x0A block, and records containing 0x42 were dropped or corrupted. If so, values with a 0x0A byte carry a +1 or +256 LSB bias. For example, AccY counts 2,560–2,815 would appear as 2,816–3,071, a +15.6 mg error. This is not proven.
- **The two sub-20 °C temperatures.** These are corrupted records, not plausible temperature readings. In both, the counter spikes and AccX reads +1.947 g and +1.941 g between neighbours near 0 g. AccY equals a neighbouring row's temperature count, and the temperature word is the byte-swapped GyroZ word (0xC323 ↔ 0x23C3; 0xE325 ↔ 0x25E3, which is GyroZ + 1).
- **14 periodic records.** For k = 0 to 20, 13 of the counter values 0x0424 + 513·k occur, and the k = 3 record appears at 0x0B27, in the first pass of the 0x0B block (0x0A27 never occurs): 14 records in all, while the other 7 values never occur. Each of the 14 reads 1.27–1.75 °C below its neighbours. Row 1,658 is one of them.

**What the files do not show:**

- **The cause.** The historical framing, the LabVIEW host program, the firmware and the sample rate are not in this repository. Every mechanism above is a hypothesis consistent with the data.
- **A time base.** `Tiempo` is a counter of unknown unit. The historical visualizer labels it in seconds, but nothing in the repository confirms that, so playback runs by row.
- **Orientation ground truth.** The Rest, Pitch motion and Roll motion labels in the viewer are inferred from the signals.
- **Hardware behaviour of the VHDL design.**

**Not verifiable from this repository.** Earlier versions of this README and of `docs/engineering.md` cited material that is not included here:

- the original report (its register settings; an SPI clock quoted as both 100 kHz and 1 MHz);
- an earlier firmware snapshot and archived VHDL, neither included (the snapshot: a read index that settles on 16 and one SPI word copied into the payload; the VHDL: a clock toggled after a count of 120, about 49.6 kHz at 12 MHz);
- the capture 06 spreadsheet that `data/raw_06.csv` was exported from;
- a separate capture 04;
- the Cmod A7-35T board as design target (there are no pin or timing constraints in the repository).

These statements are kept as context only, here and in `docs/evidence.md`. Nothing in this repository depends on them.

## Reproduce

Run from the repository root with Python 3.10+ (standard library only):

```sh
python imu.py                        # prints the counter summary:
# {'rows': 16593, 'equal_ticks': 7938, 'backwards': 14, 'gaps': 1476}
python -m unittest -v                # 30 tests, offline, about 2 s
python imu.py --export rebuilt.csv   # 16,593 rows from counts; never overwrites a file
python build.py                      # rebuild index.html; a rerun gives identical bytes
sh simulate.sh                       # needs GHDL; prints a line containing:
# PASS: two frames, 34 SPI transactions, 36 UART bytes
```

Edit `view.html`, not `index.html`, then run `python build.py`. The export writes values from `imu.scale`, such as `-3.4650000000000003` where the historical file stores `-3.465`. The historical text itself stays in `data/datos_sensores_completos.csv`.

GHDL was not available where this revision was prepared, so `simulate.sh` has not been run here. CI installs GHDL from the Ubuntu packages and runs the script on every push and pull request. The first CI run (commit be0e9e8) printed `PASS: two frames, 34 SPI transactions, 36 UART bytes` at 1,672,315 ns of simulated time.

The README media can be regenerated with an optional tool. It needs Node 18+ with `playwright-core`, a Chromium binary and Pillow. The page opens offline through `file://` and any network request makes the run fail.

```sh
NODE_PATH="$(npm root -g)" CHROMIUM_PATH=/path/to/chromium \
  node tools/capture_media.mjs /tmp/imu-frames
python tools/make_gif.py /tmp/imu-frames docs/tour.gif
```

## Tests

`python -m unittest -v` runs 30 tests in three files:

- **`test_project.py`** (original): the counter summary, `decode` on a synthetic packet, and rejection of bad packets.
- **`test_replay.py`** (original): the README packet decodes to row 2,460; the temperature records below 20 °C; the first reversal.
- **`test_evidence.py`** (this revision):
  - SHA-256 of the original data, HDL and historical files;
  - row accounting, exact text reproduction and the uniqueness of the +1 alignment;
  - transition counts, duplicates, the 14 reversal rows and their counter values, and the forward jumps;
  - the 13 single-record corruptions, the repeated 0x0B counter block, the byte fingerprints, and the temperature and periodic records;
  - the hand example and its tilt values, and the effect of one corrupted row on the tilt;
  - VHDL constants against the documented timing;
  - rebuilding `index.html` in memory gives the committed bytes, and its page title is the published one;
  - `index.html` loads no network resources;
  - every relative link and image in the Markdown files exists;
  - the GIF is 6–10 s long, loops and is at most 3 MB.

The tests do not drive the browser. `tools/capture_media.mjs` fails on any console error, page error or non-file request while it records the media, but it is not part of the test suite. The VHDL simulation runs only in CI.

## Limitations

- **Tilt is accelerometer-only.** It is the mean acceleration direction over a centred window of up to 15 rows. The window is non-causal: it uses 7 rows after the cursor.
  - It assumes gravity dominates and uses no gyro fusion. Yaw is fixed at 0°.
  - Roll is ill-conditioned when |pitch| approaches 90°, around rows 2,750–2,950 (visible in the GIF).
  - There is no outlier rejection. The corrupted record at row 13,368 moves the pitch shown at that row from −0.26° to −7.54°; at row 14,069 it goes from −2.35° to −9.33°.
- **Rows are not time.** Playback speed is in rows per second, and duplicates and gaps are replayed as recorded.
- **The conversion factors** are the ones that reproduce the historical CSV. The sensor datasheet and the configuration actually used are not in this repository.
- **The VHDL design is simulation only.**
  - The testbench's device model echoes the command byte, so register values and signs are never exercised, and both frames carry the same payload.
  - There are no timing assertions, and the PASS line does not depend on the SPI checker finishing.
  - The design has no data-ready gating, FIFO or CRC, and the setup words need a datasheet review before any hardware use. It is not a flight controller.
- **The historical visualizer** (`original/IMU_DataDisplay.html`) loads Three.js r128 and Chart.js 3.9.1 from cdnjs, so it needs a network connection. It rotates its cube by gyro × 0.008 per row and offsets it by acceleration × 0.3, which is illustrative. It is kept for traceability only.

## Code structure

- `imu.py`: reads both CSV files, converts and verifies every row (`verified`), summarises the counter (`summary`), decodes the reconstructed packet (`decode`), and provides the CLI `--export`.
- `build.py`: `render()` embeds the verified rows into `view.html`; running it writes `index.html`.
- `view.html`: editable template of the viewer. `index.html` is the built, self-contained viewer; do not edit it by hand.
- `test_project.py`, `test_replay.py`, `test_evidence.py`: unit tests (see above).
- `data/raw_06.csv`, `data/datos_sensores_completos.csv`: recorded counts and their historical conversion, with original bytes. `Tiempo` and `datos_sensores_completos` are the historical (Spanish) names, kept for traceability.
- `original/IMU_DataDisplay.html`: historical visualizer, unchanged.
- `hdl/imu_stream.vhd`, `hdl/tb.vhd`, `simulate.sh`: reconstructed SPI-to-UART design, testbench and GHDL script.
- `tools/capture_media.mjs`, `tools/make_gif.py`: optional recorder for `docs/tour.gif` and `docs/detail.png`.
- `docs/engineering.md`: SPI, clock divider, UART, testbench and the historical versus reconstructed path.
- `docs/evidence.md`: evidence register, file hashes and the resolution of every audit finding.
- `docs/decisions.md`: decision records. `CHANGELOG.md`: version history.
- `.github/workflows/ci.yml`: tests, the rebuild check and the GHDL simulation.

## Next experiments

1. Record a new capture together with a logic-analyser trace of the wire bytes and a reference clock. Then test the 0x0A → 0x0B and 0x42 hypotheses at every reversal and gap.
2. Log the host's raw serial stream next to the parsed CSV, so framing errors can be located.
3. Give the testbench a device model that returns register contents of both signs and changes between frames. Add timing assertions (SCK period, CS setup and hold, frame period) and make PASS wait for the SPI checker.
4. Check the six setup words (0x10A0, 0x11A0, 0x1240, 0x148B, 0x1530, 0x1700) against the sensor datasheet.
5. Only after time alignment, compare a gyro-fused attitude estimate with an independent orientation reference.

## References and attribution

- Würth Elektronik, WSEN-ISDS six-axis IMU, product documentation (public product name; the datasheet is not included and was not used to derive the factors here).
- Three.js (r128) and Chart.js (3.9.1), MIT licence. They are used only by the historical `original/IMU_DataDisplay.html`, which loads them from cdnjs. The offline viewer uses no external library.
- GHDL, the open-source VHDL simulator called by `simulate.sh` and CI.

See [docs/engineering.md](docs/engineering.md), [docs/evidence.md](docs/evidence.md), [docs/decisions.md](docs/decisions.md) and [CHANGELOG.md](CHANGELOG.md).
