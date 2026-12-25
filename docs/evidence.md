# Evidence register

Every evidence file belongs to one of these four classes; new analysis code, tests, documentation and tooling are labelled as such:

- **Experimental evidence:** recorded measurements and their historical conversion.
- **Recovered:** historical code kept as found.
- **Reconstruction:** written later to approximate the setup.
- **Synthetic or illustrative:** made up for explanation.

New analysis code, tests and documentation are listed separately. The capture numbers are recomputed by `test_evidence.py`, which also checks the clock, divider, UART and frame constants of the HDL. An independent audit of the repository at commit 3d9e86c raised the 34 findings in the register at the end of this page.

## Files

| File | Class | Provenance and notes |
|---|---|---|
| `data/raw_06.csv` | experimental evidence | Recorded signed counts of capture 06: 16,594 rows × 8 integer fields. The header line is not recorded data; it was presumably added on export from a spreadsheet that is not included. Original bytes. |
| `data/datos_sensores_completos.csv` | experimental evidence | Historical conversion to physical units: 16,593 rows. It starts at raw row 2. Original bytes. |
| `original/IMU_DataDisplay.html` | recovered | Historical visualizer. It loads Three.js r128 and Chart.js 3.9.1 from cdnjs, labels the counter in seconds and uses illustrative motion multipliers. Original bytes. |
| `hdl/imu_stream.vhd`, `hdl/tb.vhd` | reconstruction | SPI-to-UART design and testbench, written later. Simulation only; never used to record capture 06 and never run on hardware. Original bytes. |
| `simulate.sh` | reconstruction (tooling) | GHDL analyse, elaborate and run. CI runs it. |
| `imu.py` | new analysis code | Verification of the conversion and the counter summary. `decode` parses the reconstructed packet format. |
| `build.py`, `view.html`, `index.html` | new analysis code | The viewer. The tilt shown is an estimate, not a reference orientation. The motion labels (Rest, Pitch motion, Roll motion) are inferred from the data. |
| Example packets (viewer, `docs/detail.png`, README) | synthetic | Recorded counts re-encoded into the reconstructed 18-byte format. They never existed on the historical wire. |
| `docs/tour.gif`, `docs/detail.png` | synthetic / illustrative (screen recordings of the shipped viewer replaying recorded rows; the packet in `detail.png` is a re-encoding) | Made by `tools/capture_media.mjs` and `tools/make_gif.py`. They show the same estimate and the same re-encoded packet as the viewer. |
| `test_project.py`, `test_replay.py`, `test_evidence.py` | tests | Standard library only. |
| `README.md`, `docs/*.md`, `CHANGELOG.md`, `.github/workflows/ci.yml`, `.gitattributes`, `.gitignore`, `tools/*` | documentation and tooling | `.gitattributes` (`* -text`) keeps every file byte-exact on checkout on every platform, so the SHA-256 checks also pass on Windows clones. |

## SHA-256 of the original files

`test_evidence.OriginalFiles` fails if any of these files changes.

| File | SHA-256 |
|---|---|
| `data/raw_06.csv` | `aac74e4da36acdedb27ed2d5312a0f6133aad9851688aa6d1c2cc312e4492080` |
| `data/datos_sensores_completos.csv` | `858f64ad14e1f972f3c0706d22312be7861ee56d44d41aa485a7bb4d96c46a86` |
| `hdl/imu_stream.vhd` | `0ae43f7b6e65dd825aecb3cbcdcdc427b3f36088f1006da34fb99ce51dd31471` |
| `hdl/tb.vhd` | `95f1893ccb608d75347bb97be8faae85cd197c462f569d7e77b836769c18695b` |
| `original/IMU_DataDisplay.html` | `40e35f3f8a56ade86932fb70f6fc362f3d288778151188582948bcb17cf75bf3` |

## What is established and what is not

**Established from the files, and tested:**

- the row accounting and the exact conversion law;
- the counter statistics;
- the 7,911 duplicate rows;
- the 14 reversals: 13 from single-record corruptions and 1 where the counter block 0x0B00–0x0BFF starts a second pass (0x0A00–0x0AFF never occurs);
- the absence of the byte 0x0A in any field, and of 0x42 as a low byte;
- the two temperature records below 20 °C, with the other fields they copy;
- 14 periodic records that read 1.27–1.75 °C cooler than their neighbours.

**Not established, and stated as hypotheses or unknowns:**

- the cause of the anomalies (framing, host parsing or firmware);
- the historical frame layout and baud rate;
- the time base and sample rate;
- the sensor configuration actually used;
- which firmware produced capture 06;
- motion ground truth.

**Kept as context only.** These statements appeared in earlier versions of this repository but rest on material that is not included:

- the original report (its register settings; an SPI clock quoted as both 100 kHz and 1 MHz);
- an earlier firmware snapshot and archived VHDL, neither included (the snapshot: a read index that settles on 16 and one SPI word copied into the payload; the VHDL: a clock toggled after a count of 120, about 49.6 kHz at 12 MHz);
- the capture 06 spreadsheet that `data/raw_06.csv` was exported from;
- a separate capture 04;
- the Cmod A7-35T board as design target (there are no pin or timing constraints in the repository).

## Contradictions register

The 34 audit findings at commit 3d9e86c, and how this revision resolves each. Types: W = wrong, M = misleading, X = internally inconsistent, U = unverifiable from the repository, L = language.

| # | Where (old) | Finding | Type | Resolution |
|---:|---|---|---|---|
| 1 | README.md:3 | "reproduces 16,593 recorded samples", but 7,911 rows are exact repeats | M | The revised title (decision 1, 2026-12-25) no longer says "verified samples". Its subtitle states the 16,593 rows reproduced exactly and the 7,911 duplicates directly, and the Result paragraph adds the 8,682 distinct records. Tested by `test_duplicates`. |
| 2 | README.md:3 | "An independent timing audit finds 14 counter reversals" presumes a time base | M | Reworded: 13 reversals come from single out-of-context records and 1 from the start of a second pass through the 0x0B counter block. No timing claim. Tested. |
| 3 | README.md:21 | "agree within 1e−10" understates the match | M | The README states exact text reproduction with × 0.061 / 1000, × 8.75 / 1000 and 25 + count / 256, plus the 1e-10 agreement of `imu.scale`. Tested. |
| 4 | README.md:22, view.html:533 | "34 SPI transactions and 36 UART bytes" shown as a result, with no simulation log | U | README, viewer and docs now say the testbench asserts these. GHDL was not run locally; CI runs it, and the first CI run (commit be0e9e8) passed at 1.672 ms simulated time. |
| 5 | README.md:25 | "The recorded values come from the historical laboratory setup." | U | Removed. Replaced by "the historical acquisition chain, which is not in this repository". |
| 6 | README.md:25 | "for a Cmod A7-35T design target" | U | Moved to the README's "Not verifiable from this repository" list and to the list above. |
| 7 | README.md:31 | Image alt "decoded into … little-endian bytes" reverses the direction | M | New alt text and caption: the sample is re-encoded into the reconstructed format, and the packet never existed on the historical wire. |
| 8 | README.md:59 | "The low byte returns the selected register." | M | Removed. engineering.md and the README Limitations state that the device model echoes the command byte. |
| 9 | README.md:62 | "Two acquisition sweeps with predictable replies" | M | Replaced: the replies are an echo of the command byte, identical in both frames. |
| 10 | README.md:77 | "No rows were silently removed to smooth these jumps." | M | The README (below the Results table) and the viewer's capture-quality note say that this repository removes no row. The README states as a hypothesis that records were lost or altered upstream. |
| 11 | README.md:77 | "The file alone cannot distinguish a physical event from a framing or conversion problem." | M | The README shows that, in both records, the counter, the temperature and several motion fields are out of context or copy other fields. This is consistent with record or framing errors; the mechanism is unproven. |
| 12 | README.md:77 | Only the two sub-20 °C values are mentioned | M | The README and engineering.md list the 13 corrupted records and the 14 periodic records. Tested. |
| 13 | README.md:79, view.html:491 | The tilt description omits the centred window, row units, outlier sensitivity and the roll singularity | M | Both now state all four. The README gives −0.26° → −7.54° at row 13,368 (tested); the viewer says that this record shifts pitch by about 7°. |
| 14 | README.md:92 | "The build verifies the counts" | W/M | Removed. The build embeds rows verified one by one; the counts are checked by the tests. |
| 15 | README.md:104 vs engineering.md:18 | Two different names for the same archived material, which is not included | X, U | Both sentences removed. The material is listed as not included, in the README's "Not verifiable from this repository" list and in the context list above. |
| 16 | README.md:5 | The GIF was not recorded from the shipped viewer | M | Re-recorded from the built `index.html` with `tools/capture_media.mjs` (decision 5). |
| 17 | README.md:12 | The showcase reversal at row 4,236 has no interpretation | M | Described as the start of a second pass through the block 0x0B00–0x0BFF, while 0x0A00–0x0AFF never occurs. The 0x0A → 0x0B reading is given only as a hypothesis. Tested. |
| 18 | README.md:13 | The export "preserves all seven physical channels" but writes recomputed floats | M | The README states that exported values come from `imu.scale` (for example `-3.4650000000000003` against the stored `-3.465`). |
| 19 | engineering.md:5 | "headerless capture 06 spreadsheet", which is not in the repository | U, X | engineering.md now says that the header line is not recorded data, that it was presumably added on export, and that the spreadsheet is not included. |
| 20 | engineering.md:5 | "A separate capture 04 was not spliced in." | U | Rephrased: every row derives exactly from `raw_06.csv`. Capture 04 is listed as not included. |
| 21 | engineering.md:14 | "They do not prove any single cause" omits the byte fingerprints | M | The 0x0A / 0x42 fingerprints are documented, worded as a hypothesis. Tested. |
| 22 | engineering.md:18 | Details of an earlier firmware snapshot, archived VHDL and documentation that are not included (read index 16, a single copied SPI word, a 49.6 kHz clock, 100 kHz vs 1 MHz) | U | Removed from engineering.md, except the 100 kHz / 1 MHz note, now attributed to the original report (not included). Kept as context, marked as not included, in the README's "Not verifiable from this repository" list and in the context list above. |
| 23 | engineering.md:22 | The setup words were said to follow a chapter of the original report, and comments in historical source code were said to disagree; neither is included | U | Replaced by "the original report, which is not included". The sentence about the historical source comments is dropped. |
| 24 | engineering.md:22 vs imu_stream.vhd:18 | Two different provenance statements for the setup words | X | engineering.md gives both sources. `imu_stream.vhd` keeps its original bytes, so its comment is left as found. |
| 25 | engineering.md:24 | "The testbench models register replies" | M | Now: the device model echoes the command byte. |
| 26 | engineering.md:28 | "deliberately distinct from the original LabVIEW framing. No byte substitution occurs." | U, M | Now: the frame makes no claim to match the unknown historical framing and carries every byte unchanged. The historical fingerprints are documented separately. |
| 27 | engineering.md:40 | The 10 ns clock "accelerates wall-clock simulation" | W | Now: it shortens simulated time only; the cycle counts are unchanged. |
| 28 | engineering.md:40 | The list of checks gives no limits | M | Added a "What it does not check" list: echo payload, no timing assertions, PASS not tied to the SPI checker, cases not covered. |
| 29 | view.html:428–429 | "sample counter" assigns a semantics | U | The viewer now says "recorded counter (Tiempo)", and its readout says "Counter" instead of "Tick". |
| 30 | view.html:485–486 | "Temperature dip" reaches only row 13,368; "Next reversal" stops after a spike | M | Viewer features are unchanged (decision 3). The viewer's fine print and steps 2 and 3 of the README walkthrough explain where Next reversal stops and name row 14,069; the walkthrough says how to reach it with the slider and the arrow keys. |
| 31 | imu.py:43 | "The historical converter treated the first data row as a header." | U | The comment now says that the reason is unknown. |
| 32 | README.html:1 | Spanish `<title>`, different from README.md | L, X | README.html removed (decision 4). |
| 33 | .gitignore | Entries from another project (`data/kitti/`, `work_dirs/`, `*.pth`) | nit | Removed. |
| 34 | docs/preview.png | Not referenced by any document | nit | Removed (decision 6). |

### Sentences that could be read as attributing the new frame to the historical capture

| Where (old) | Resolution |
|---|---|
| README.md:1 "Six-axis motion on FPGA" | New title (decision 1, revised 2026-12-25). The data audit comes first and the VHDL testbench is named as a separate part: "plus a VHDL SPI-to-UART testbench". |
| README.md:43–52 packet snippet | It now says that the packet is a re-encoding that never existed on the historical wire. |
| view.html:509 "Bytes · LE" | Now "Bytes · LE (reconstructed format)". |
| view.html:519–520 frame description | Now "Reconstructed format: …", and the paragraph above says the packet is re-encoded from the row's recorded counts and that capture 06 was never transmitted in this format. |
| view.html tag "FPGA / WSEN-ISDS" | Now "WSEN-ISDS / Capture 06". |
| imu.py:1 "decode a new 18-byte lab packet" | The docstring now names the reconstructed format and states that it was never used to record capture 06. |
| hdl/imu_stream.vhd:18 "Register values from the experimental setup." | Left as found (original bytes); documented in engineering.md. |

### Other audit notes

- `simulate.sh` ran `ghdl -r` without `ghdl -e`. It now elaborates explicitly, the sequence that the LLVM and GCC backends of GHDL require. It was not run locally; CI runs it.
- Minor RTL points (bytes never written, signals not reset, simulation-only overrun guards) are listed in engineering.md. No functional bug was found for the default generics.
- Privacy: the tracked files, images and commit metadata contain no personal data. The local `.git/` folder of a working copy holds local paths, so archives of the repository should be made with `git archive` or should exclude `.git/`.
