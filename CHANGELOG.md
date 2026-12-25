# Changelog

All notable changes to this repository, in the style of Keep a Changelog. The commits are the reference; there are no version numbers.

## [Unreleased]: GitHub presentation and audit fixes

### Added
- `test_evidence.py`, which recomputes the capture numbers quoted in README.md and docs/ and checks the clock, divider, UART and frame constants of the HDL:
  - row accounting, the exact text reproduction and the uniqueness of the +1 alignment;
  - transitions, duplicates, the 14 reversals, the forward jumps, the 13 single-record corruptions and the repeated 0x0B counter block;
  - the byte fingerprints, the temperature and periodic records, and the hand example and tilt values.

  It also checks the SHA-256 of the original files, build reproducibility, the viewer's page title, that `index.html` loads no network resources, the Markdown links and the GIF properties.
- `docs/evidence.md`: evidence register, file hashes and the resolution of the 34 audit findings.
- `docs/decisions.md` and this changelog.
- `.github/workflows/ci.yml`: unit tests, a rebuild check and the GHDL simulation on every push and pull request. The first run (commit be0e9e8) passed; the testbench printed `PASS: two frames, 34 SPI transactions, 36 UART bytes` at 1,672,315 ns of simulated time.
- `tools/capture_media.mjs` and `tools/make_gif.py`: an optional, deterministic recorder for the README media.

### Changed
- **Repository name and title** (owner request, 2026-12-25; decisions 1 and 2):
  - the repository is renamed from `imu-study` to `imu-data-audit-vhdl`; GitHub redirects the old URL, and the CI badge uses the new name;
  - new README H1 "6-axis IMU data audit and 3D tilt viewer, plus a VHDL SPI-to-UART testbench", with a subtitle that gives the 16,593 rows, the 14 counter reversals and the 7,911 duplicates;
  - new viewer title "6-axis IMU data audit and 3D tilt viewer | WSEN-ISDS capture 06", and a new GitHub description and topics.
- **README.md**, rewritten:
  - question, result, limit and how to try it;
  - walkthrough of the real controls, and an architecture with inputs and outputs;
  - results that cite the tests, and the hand example of row 2,460;
  - what the evidence shows and does not show, how to reproduce it, the tests, the limitations, the code structure, next experiments and references.
- **docs/engineering.md**:
  - provenance and counter findings corrected;
  - a table comparing the historical capture with the reconstructed path, plus the timing budget and the testbench's scope and limits;
  - references to material that is not in the repository removed.
- **view.html** (and the rebuilt index.html), text only. Layout, features and embedded data are unchanged.
  - "reconstructed format" wherever bytes are shown, and the example packet described as re-encoded from recorded counts;
  - "recorded counter" instead of "sample counter", and the new page title;
  - a row readout that includes the raw row;
  - the tilt assumptions and the limits of the testbench.
- **docs/tour.gif and docs/detail.png**, re-recorded from the shipped viewer.
- **build.py**: `render()` returns the page so that the tests can rebuild it in memory. The output is written as UTF-8 with LF line endings, byte-identical to before for the same template.
- **imu.py**: the module docstring no longer attributes the packet format to the lab capture, and a comment that stated a hypothesis as fact now says the reason is unknown. Behaviour is unchanged.
- **.gitattributes** (new): `* -text`, so every file is checked out byte-exact on every platform and the SHA-256 checks also pass on Windows clones.
- **simulate.sh**: separate analyse, elaborate and run steps, the sequence that the LLVM and GCC backends of GHDL require (not run locally; CI runs it); it now runs from any directory.
- **.gitignore**: entries from another project removed; GHDL outputs, `.browser-check/`, `.media-frames/`, `*.tmp.gif` and `node_modules/` added.

### Removed
- `README.html`, a stale copy of the README with a Spanish title. GitHub renders README.md.
- `docs/preview.png`. It was not referenced since the second commit, and `docs/tour.gif` and `docs/detail.png` replace it.

## Local extension: commit 3d9e86c (never published on its own; published together with this revision)

### Added
- An offline 3D explorer (`view.html` → `index.html`): a schematic board with a tilt estimate, a playback chart, a byte inspector and a window CSV export.
- `README.html`, `docs/detail.png`, `docs/tour.gif` (not a recording of the shipped viewer), a replaced `docs/preview.png` and `test_replay.py`.

## Published version: commit 21b3eb0

### Added
- **Data:** capture 06 as raw counts and as the historical conversion.
- **Code:** `imu.py` with verification, counter summary and packet decoding; `build.py` and the first viewer.
- **Reconstruction:** the VHDL design and testbench, with `simulate.sh`.
- **Supporting files:** `docs/engineering.md`, `docs/preview.png`, the historical visualizer in `original/` and `test_project.py`.
