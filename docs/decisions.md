# Decision records

## 1. Title

**Context.** The previous title, "Six-axis motion on FPGA | From SPI registers to a 3D IMU replay", suggested that the recorded motion passed through the FPGA design. It did not: the VHDL is a later reconstruction.

**Options considered:**

1. **Can this six-axis IMU trace be trusted? 16,593 verified samples, 14 counter reversals and a 3D tilt replay**
2. IMU capture audit: verified unit conversion, counter discontinuities and a reconstructed FPGA streamer
3. Six axes, one capture: replaying an IMU trace without hiding its anomalies

**Decision.** Option 1. It states the question and the evidence, makes no hardware or flight claim, and does not attribute the SPI/UART frame to the historical capture.

**Consequences.** "Verified samples" means rows whose conversion is checked. The Result paragraph of the README adds at once that 7,911 of those rows repeat the previous record, which leaves 8,682 distinct records.

### Revised 2026-12-25: search-friendly title (owner request)

**Context.** The owner asked for a title that is found more often in search, and approved renaming the repository.

**Decision.**

- **README H1:** "6-axis IMU data audit and 3D tilt viewer, plus a VHDL SPI-to-UART testbench".
- **Subtitle** (first line under the H1): "Accelerometer and gyroscope data: 16,593 rows reproduced exactly from raw counts, 14 counter reversals, 7,911 duplicates; tilt is roll and pitch only."
- **Viewer title** (`<title>` of `view.html` and `index.html`): "6-axis IMU data audit and 3D tilt viewer | WSEN-ISDS capture 06". `test_evidence.Publication.test_viewer_title` checks it.
- **Repository:** renamed from `imu-study` to `imu-data-audit-vhdl` (same owner). GitHub redirects the old URL with HTTP 301. The CI badge uses the new name.
- **GitHub description** (decision 2): "6-axis IMU accelerometer and gyroscope data audit (WSEN-ISDS) with an offline 3D tilt viewer. Separate reconstructed VHDL SPI-to-UART design and GHDL testbench."
- **Topics (17):** imu, imu-sensor, imu-data, inertial-measurement-unit, accelerometer, gyroscope, wsen-isds, sensor-data, data-visualization, 3d-visualization, vhdl, fpga, spi, uart, ghdl, testbench, python.

**Reason.** Keyword first. The title opens with the searched terms (6-axis IMU, data audit, 3D tilt viewer, then VHDL, SPI and UART). The subtitle opens with accelerometer and gyroscope and carries the evidence numbers. Public repositories per GitHub topic, measured on 2026-12-25: fpga 10,430, vhdl 4,100, uart 3,700, imu 1,891, accelerometer 1,384.

**Consequences.** The constraints behind the first choice still hold. The title makes no hardware or flight claim, and "plus a VHDL SPI-to-UART testbench" keeps the reconstructed frame separate from the recorded data. The subtitle states the 7,911 duplicate rows directly, which option 1 left to the Result paragraph. "Tilt is roll and pitch only" matches the fixed yaw.

## 2. GitHub description

"6-axis IMU accelerometer and gyroscope data audit (WSEN-ISDS) with an offline 3D tilt viewer. Separate reconstructed VHDL SPI-to-UART design and GHDL testbench."

It is 160 characters long, measured with Python, and is set in the repository settings on GitHub (2026-12-25), not in a file. It replaces the earlier 147-character description that began "Audit of a six-axis IMU capture". The topics are listed in decision 1.

## 3. Reduced scope for this revision

**Context.** The goal is a GitHub page that is correct and well presented.

**Decision.**

- Rework the README, the docs, the tests, the media and CI.
- Fix wrong or misleading statements wherever they are.
- In the viewer, change text only. Its layout, features and embedded data stay the same.

**Alternatives.** A full redesign of the viewer (a content security policy, a browser test suite, new panels such as an event table and interval export). Deferred.

**Consequences.** Some usability findings from the audit are documented rather than fixed. For example, the Temperature dip button reaches only row 13,368 (finding 30 in [evidence.md](evidence.md)).

## 4. Remove README.html

**Context.** GitHub renders README.md. The HTML copy had a Spanish title and would go stale with every edit.

**Decision.** Delete it.

**Alternative.** Generate it from README.md in `build.py`, with a test that fails when it is stale. Rejected, because it adds code for a copy that nobody reads on GitHub.

## 5. Regenerate the GIF from the shipped viewer

**Context.** The previous `docs/tour.gif` was not a recording of the shipped viewer. It showed an overlay ("TILT ESTIMATE / ROW n") and a 100 rows/s rate that the viewer does not have.

**Decision.** `tools/capture_media.mjs` opens the built `index.html` in headless Chromium.

- **Offline.** The browser context is offline, and any non-file request fails the run, as do console errors and page errors.
- **Scripted.** It presses Pitch motion, selects 50 rows/s and presses Play.
- **Deterministic.** The page clock is paused and advanced by exactly 100 ms per frame, so the frame list does not depend on machine speed.
- **Assembly.** `tools/make_gif.py` builds the GIF: 80 frames, 8 s, 1,040 px wide, looping, with one 128-colour adaptive palette. Unchanged pixels are transparent, which keeps the file at 1.8 MB, and every decoded frame is checked against its source.

`docs/detail.png` comes from the same build. Both tools are optional; they need Node, Playwright and Pillow.

**Consequences.** The GIF shows the estimator as it really behaves, including the unstable roll near |pitch| = 90°. The README caption says so.

The frame list is deterministic, and `make_gif.py` gives identical bytes for identical frames. Two recordings on the same machine can still differ by one or two intensity levels in a few dozen pixels around the Play button and the rate selector, because of Chromium rasterisation. In the comparisons made so far this affected at most 46 pixels of a frame. Re-recording may therefore change the GIF bytes slightly without changing what it shows.

## 6. Remove docs/preview.png

It has not been referenced by any document since the second commit, and the GIF and `docs/detail.png` cover the same content.

## 7. Continuous integration

**Decision.** `.github/workflows/ci.yml` runs on every push and pull request.

- **Setup.** `ubuntu-latest` with read-only permissions. The actions are pinned by commit SHA: checkout v7.0.1 and setup-python v7.1.0, with Python 3.12.
- **Steps.** Unit tests; `python build.py && git diff --exit-code`; GHDL installed from the Ubuntu packages; then `simulate.sh`, with the PASS line checked by `grep`.
- **Logging.** The simulation output is captured with `2>&1`, because GHDL may print report messages on stderr.

**Consequences.** The VHDL simulation is checked only in CI, because GHDL was not available where this revision was prepared.

## 8. Keep the `imu.scale` factors

**Context.** With × 0.061 / 1000 and × 8.75 / 1000, `verified()` would reproduce the historical CSV bitwise. But the viewer's embedded data and the `--export` output would change.

**Decision.** Keep × 0.000061 and × 0.00875 for backward compatibility. The tests document both the exact text rule and the 1e-10 agreement.

## 9. Portable simulation script

`simulate.sh` is POSIX sh with `set -eu`. It changes to its own directory and runs analyse, elaborate and run as separate steps (`ghdl -a`, `ghdl -e`, `ghdl -r`, all with `--std=08`). This is the sequence that the LLVM and GCC backends of GHDL require. It was not run where this revision was prepared; CI runs it with the Ubuntu GHDL package.

## 10. Original files are never edited

`data/*.csv`, `hdl/*.vhd` and `original/IMU_DataDisplay.html` keep their bytes, and their SHA-256 hashes are pinned by `test_evidence.OriginalFiles`. Where one of them contains a questionable statement, such as the provenance comment in `hdl/imu_stream.vhd`, it is documented in [engineering.md](engineering.md) and [evidence.md](evidence.md) instead of being edited.
