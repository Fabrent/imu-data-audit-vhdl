"""Evidence checks for the numbers quoted in README.md and docs/ (stdlib only, offline).

Row convention: "row" is the 1-based converted row of data/datos_sensores_completos.csv
(16,593 rows); raw row = row + 1 in data/raw_06.csv (16,594 rows).
"""

import csv
import hashlib
import math
import re
import struct
import unittest

import build
from imu import ROOT, decode, verified

RAW = ROOT / "data/raw_06.csv"
HIST = ROOT / "data/datos_sensores_completos.csv"

# Files that keep their original bytes (see docs/evidence.md).
ORIGINAL_SHA256 = {
    "data/raw_06.csv": "aac74e4da36acdedb27ed2d5312a0f6133aad9851688aa6d1c2cc312e4492080",
    "data/datos_sensores_completos.csv": "858f64ad14e1f972f3c0706d22312be7861ee56d44d41aa485a7bb4d96c46a86",
    "hdl/imu_stream.vhd": "0ae43f7b6e65dd825aecb3cbcdcdc427b3f36088f1006da34fb99ce51dd31471",
    "hdl/tb.vhd": "95f1893ccb608d75347bb97be8faae85cd197c462f569d7e77b836769c18695b",
    "original/IMU_DataDisplay.html": "40e35f3f8a56ade86932fb70f6fc362f3d288778151188582948bcb17cf75bf3",
}

REVERSAL_ROWS = [4236, 5897, 12114, 13369, 14004, 14058, 14070, 15387, 15547, 16082, 16120, 16253, 16300, 16494]
CORRUPTED_ROWS = [5896, 12113, 13368, 14004, 14057, 14069, 15386, 15546, 16082, 16119, 16253, 16299, 16493]
# First row of each periodic out-of-context record, with k in counter = 0x0424 + 513 * k.
PERIODIC = {1658: 0, 2474: 1, 3217: 2, 3858: 3, 6047: 6, 8904: 10, 9733: 11, 10494: 12,
            11336: 13, 12118: 14, 12809: 15, 13567: 16, 14199: 17, 16196: 20}


def historical_text(counts):
    """The historical CSV text of one record: mg/LSB and mdps/LSB divided by 1000, Python repr."""
    tick, ax, ay, az, gx, gy, gz, temp = counts
    return ([str(tick)] + [repr(c * 0.061 / 1000) for c in (ax, ay, az)]
            + [repr(c * 8.75 / 1000) for c in (gx, gy, gz)] + [repr(25 + temp / 256)])


def tilt(rows, idx, n=15, exclude=()):
    """Same estimator as view.html: mean acceleration over idx - n//2 .. idx + n//2, clipped.

    `exclude` lists 0-based indices to leave out of that same window (not done by the viewer).
    """
    half = n // 2
    lo, hi = max(0, idx - half), min(len(rows) - 1, idx + half)
    window = [rows[j] for j in range(lo, hi + 1) if j not in exclude]
    x, y, z = (sum(r[k] for r in window) for k in (1, 2, 3))
    return math.degrees(math.atan2(y, z)), math.degrees(math.atan2(-x, math.hypot(y, z)))


def setUpModule():
    global RAW_TEXT, HIST_TEXT, RAW_ROWS, CONV, TICKS, STEPS
    with RAW.open(newline="") as f:
        RAW_TEXT = list(csv.reader(f))
    with HIST.open(newline="") as f:
        HIST_TEXT = list(csv.reader(f))
    RAW_ROWS = [tuple(map(int, r)) for r in RAW_TEXT[1:]]
    CONV = RAW_ROWS[1:]  # counts of converted rows 1..16,593
    TICKS = [r[0] for r in CONV]
    STEPS = [b - a for a, b in zip(TICKS, TICKS[1:])]


class OriginalFiles(unittest.TestCase):
    def test_sha256_unchanged(self):
        for name, digest in ORIGINAL_SHA256.items():
            with self.subTest(name):
                self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), digest)


class RowAccounting(unittest.TestCase):
    def test_raw_and_converted_counts(self):
        self.assertEqual(RAW_TEXT[0], "tick,ax,ay,az,gx,gy,gz,temp".split(","))
        self.assertEqual(len(RAW_ROWS), 16594)
        self.assertEqual(HIST_TEXT[0][0], "Tiempo")
        self.assertEqual(len(HIST_TEXT) - 1, 16593)
        self.assertEqual(RAW_ROWS[0], RAW_ROWS[1])
        self.assertTrue(all(-32768 <= v <= 32767 for r in RAW_ROWS for v in r[1:]))
        self.assertTrue(all(0 <= r[0] <= 65535 for r in RAW_ROWS))

    def test_exact_text_reproduction(self):
        # converted row r = raw row r + 1; all 16,593 x 8 = 132,744 cells equal as text
        mismatches = sum(historical_text(c) != h for c, h in zip(CONV, HIST_TEXT[1:]))
        self.assertEqual(mismatches, 0)
        self.assertEqual(len(CONV) * 8, 132744)

    def test_offset_one_is_the_only_alignment(self):
        for offset in (0, 2):
            bad = sum(historical_text(RAW_ROWS[r + offset]) != HIST_TEXT[r + 1]
                      for r in range(16593 - (offset == 2)))
            self.assertGreater(bad, 8000)

    def test_imu_scale_within_tolerance(self):
        # imu.scale uses x0.000061 and x0.00875: equal within 1e-10, not always bitwise
        rows = list(verified())
        self.assertEqual(len(rows), 16593)
        bitwise = sum(tuple(map(float, h)) == r for h, r in zip(HIST_TEXT[1:], rows))
        self.assertEqual(bitwise, 437)


class CounterTransitions(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(STEPS), 16592)
        self.assertEqual(STEPS.count(1), 7164)
        self.assertEqual(STEPS.count(0), 7938)
        self.assertEqual(sum(s > 1 for s in STEPS), 1476)
        self.assertEqual(sum(s < 0 for s in STEPS), 14)

    def test_duplicates(self):
        exact = sum(a == b for a, b in zip(CONV, CONV[1:]))
        self.assertEqual(exact, 7911)
        self.assertEqual(7938 - exact, 27)  # same counter, different data
        self.assertEqual(len(CONV) - exact, 8682)  # distinct consecutive records
        self.assertEqual(round(100 * exact / len(CONV), 1), 47.7)

    def test_reversal_rows(self):
        self.assertEqual([i + 2 for i, s in enumerate(STEPS) if s < 0], REVERSAL_ROWS)
        pairs = [(TICKS[r - 2], TICKS[r - 1]) for r in REVERSAL_ROWS]  # counter at rows r - 1 and r
        self.assertEqual(pairs, [(3071, 2816), (38415, 3973), (17440, 8240), (32870, 9136), (9625, 164),
                                 (51712, 9668), (32114, 9678), (55296, 10692), (17450, 10799), (11199, 1197),
                                 (57856, 11253), (11363, 1087), (57344, 11413), (17453, 11572)])

    def test_13_reversals_follow_a_single_record_corruption(self):
        for r in CORRUPTED_ROWS:
            i = r - 1
            before, here, after = TICKS[i - 1], TICKS[i], TICKS[i + 1]
            with self.subTest(row=r):
                self.assertFalse(min(before, after) <= here <= max(before, after))
                self.assertTrue(3 <= after - before <= 18)  # neighbours stay ordinary
                self.assertGreaterEqual(min(abs(here - before), abs(here - after)), 5881)
                far = [k for k in range(1, 8)
                       if abs(CONV[i][k] - CONV[i - 1][k]) > 4000 and abs(CONV[i][k] - CONV[i + 1][k]) > 4000]
                self.assertTrue(1 <= len(far) <= 6)
        explained = [r for r in REVERSAL_ROWS if r in CORRUPTED_ROWS or r - 1 in CORRUPTED_ROWS]
        self.assertEqual(len(explained), 13)
        self.assertEqual(sorted(set(REVERSAL_ROWS) - set(explained)), [4236])

    def test_forward_jumps(self):
        jumps = [(i + 2, s) for i, s in enumerate(STEPS) if s > 1]
        spikes = [r for r in CORRUPTED_ROWS if TICKS[r - 1] > TICKS[r - 2]]  # 10 spikes, 3 dips
        partners = [r for r, _ in jumps if r in spikes or r - 1 in CORRUPTED_ROWS and r - 1 not in spikes]
        self.assertEqual((len(jumps), len(spikes), len(partners)), (1476, 10, 13))
        self.assertIn((3788, 257), jumps)
        rest = [s for r, s in jumps if r not in partners and r != 3788]
        self.assertEqual((len(rest), min(rest), max(rest)), (1462, 2, 56))

    def test_row_4236_repeats_the_0x0B_block(self):
        # observation only: 0x0B00-0x0BFF occurs in two passes and 0x0A00-0x0AFF never occurs
        self.assertEqual(TICKS[4234:4236], [3071, 2816])  # rows 4,235 and 4,236
        self.assertFalse(any(0x0A00 <= t <= 0x0AFF for t in TICKS))
        block = [i + 1 for i, t in enumerate(TICKS) if 0x0B00 <= t <= 0x0BFF]
        self.assertEqual(len(block), 852)
        self.assertEqual(block[:1] + block[-1:], [3788, 4639])
        self.assertEqual(len([r for r in block if r < 4236]), 448)  # first pass, rows 3,788-4,235
        self.assertEqual(STEPS[3786], 257)  # row 3,788: +257 jump into the block

    def test_byte_fingerprints_in_distinct_records(self):
        distinct = [CONV[0]] + [b for a, b in zip(CONV, CONV[1:]) if a != b]
        self.assertEqual(len(distinct), 8682)
        low_high = [(v & 0xFF, (v & 0xFFFF) >> 8) for rec in distinct for v in rec]
        self.assertEqual(sum(b == 0x0A for pair in low_high for b in pair), 0)
        self.assertEqual(sum(lo == 0x42 for lo, _ in low_high), 0)


class Temperature(unittest.TestCase):
    def test_two_records_below_20C(self):
        low = [(i + 1, 25 + c[7] / 256) for i, c in enumerate(CONV) if 25 + c[7] / 256 < 20]
        self.assertEqual(low, [(13368, -35.86328125), (14069, -3.85546875)])
        self.assertTrue(all(r in CORRUPTED_ROWS for r, _ in low))
        rest = min((25 + c[7] / 256, i + 1) for i, c in enumerate(CONV) if i + 1 not in (13368, 14069))
        self.assertEqual(rest, (20.93359375, 1658))

    def test_dip_records_copy_other_fields(self):
        r13368, r14069 = CONV[13367], CONV[14068]
        self.assertEqual(r13368, (32870, 31920, -574, 9154, 129, -433, 9155, -15581))
        self.assertEqual(r14069, (32114, 31816, -569, 9697, 129, -425, 9698, -7387))
        swap = lambda v: int.from_bytes((v & 0xFFFF).to_bytes(2, "little"), "big")  # byte-swapped word
        self.assertEqual(swap(r13368[7]), r13368[6])  # temperature 0xC323 <-> GyroZ 0x23C3
        self.assertEqual(swap(r14069[7]), r14069[6] + 1)  # 0xE325 <-> 0x25E3 = GyroZ + 1
        self.assertEqual((r13368[2], r14069[2]), (CONV[13368][7], CONV[14066][7]))  # AccY = a neighbour's temp
        self.assertEqual([round(c[1] * 0.061 / 1000, 3) for c in (r13368, r14069)], [1.947, 1.941])  # AccX, g

    def test_periodic_out_of_context_records(self):
        drops = []
        for r, k in PERIODIC.items():
            i, tick = r - 1, 0x0424 + 513 * k
            with self.subTest(row=r):
                # k = 3 appears at 0x0B27 (0x0A27 never occurs), in the first pass of the 0x0B block
                self.assertEqual(TICKS[i], tick + (0x100 if k == 3 else 0))
                j, e = i, i
                while TICKS[j - 1] == TICKS[i]:
                    j -= 1
                while TICKS[e + 1] == TICKS[i]:
                    e += 1
                drops += [CONV[j - 1][7] - CONV[i][7], CONV[e + 1][7] - CONV[i][7]]
        self.assertEqual(len(PERIODIC), 14)
        values = set(TICKS)
        absent = [k for k in range(21) if 0x0424 + 513 * k + (0x100 if k == 3 else 0) not in values]
        self.assertEqual(absent, [4, 5, 7, 8, 9, 18, 19])  # 14 of the 21 values occur
        self.assertEqual((min(drops), max(drops)), (326, 447))  # 1.27-1.75 degC cooler


class HandExample(unittest.TestCase):
    def test_row_2460(self):
        counts = CONV[2459]
        self.assertEqual(RAW_ROWS[2460], counts)  # raw row 2,461
        self.assertEqual(counts, (1561, 1491, 2886, 16235, -396, -643, 475, -596))
        self.assertEqual(HIST_TEXT[2460], ["1561", "0.09095099999999999", "0.17604599999999998", "0.990335",
                                           "-3.465", "-5.62625", "4.15625", "22.671875"])
        packet = bytes.fromhex("A55A") + struct.pack("<H7h", *counts)
        self.assertEqual(packet.hex(" ").upper(), "A5 5A 19 06 D3 05 46 0B 6B 3F 74 FE 7D FD DB 01 AC FD")
        self.assertEqual(int.from_bytes(bytes.fromhex("ACFD"), "little", signed=True), -596)
        self.assertEqual(0xFDAC - 65536, -596)
        self.assertEqual(25 - 596 / 256, 22.671875)
        self.assertEqual(decode(packet)[0], 1561)

    def test_tilt_row_2460(self):
        rows = list(verified())
        roll, pitch = tilt(rows, 2459, 15)
        self.assertEqual((round(roll, 3), round(pitch, 3)), (10.405, -5.384))
        self.assertEqual((f"{roll:.1f}", f"{pitch:.1f}"), ("10.4", "-5.4"))
        roll1, pitch1 = tilt(rows, 2459, 1)
        self.assertEqual((round(roll1, 3), round(pitch1, 3)), (10.080, -5.167))
        window = rows[2452:2467]  # rows 2,453-2,467: 15 rows, 9 distinct records
        self.assertEqual(len(set(window)), 9)
        means = [round(sum(r[k] for r in window) / 15, 6) for k in (1, 2, 3)]
        self.assertEqual(means, [0.095518, 0.183037, 0.99676])  # g

    def test_one_corrupted_record_moves_the_tilt(self):
        rows = list(verified())
        # pitch at the "Temperature dip" target, row 13,368, with and without that record
        self.assertEqual(round(tilt(rows, 13367)[1], 2), -7.54)
        self.assertEqual(round(tilt(rows, 13367, exclude={13367})[1], 2), -0.26)
        self.assertEqual(round(tilt(rows, 14068)[1], 2), -9.33)  # row 14,069
        self.assertEqual(round(tilt(rows, 14068, exclude={14068})[1], 2), -2.35)


class Reconstruction(unittest.TestCase):
    def test_vhdl_constants_match_the_documentation(self):
        rtl = (ROOT / "hdl/imu_stream.vhd").read_text(encoding="utf-8")
        tb = (ROOT / "hdl/tb.vhd").read_text(encoding="utf-8")
        generics = {k: int(v) for k, v in re.findall(r"(\w+) : positive := (\d+)", rtl)}
        self.assertEqual(generics, {"half_period": 60, "uart_div": 104, "frame_cycles": 120000})
        clock = 12_000_000
        self.assertEqual(clock / (2 * generics["half_period"]), 100_000)
        self.assertEqual(round(clock / generics["uart_div"]), 115_385)
        self.assertEqual(18 * 10 * generics["uart_div"] / clock, 0.00156)
        self.assertEqual(generics["frame_cycles"] / clock, 0.01)
        words = re.findall(r'x"([0-9A-F]{4})"', rtl)
        self.assertEqual(words[:6], ["10A0", "11A0", "1240", "148B", "1530", "1700"])
        self.assertEqual(len(words), 20)
        self.assertIn("for i in 0 to 33 loop", tb)  # 6 writes + 2 x 14 reads = 34
        self.assertIn("for frame in 0 to 1 loop", tb)  # 2 frames x 18 bytes = 36
        self.assertIn("reply := cmd(15 downto 8)", tb)  # the device model echoes the command byte
        self.assertIn('report "PASS: two frames, 34 SPI transactions, 36 UART bytes"', tb)


class Publication(unittest.TestCase):
    def test_build_is_reproducible(self):
        self.assertEqual(build.render().encode("utf-8"), (ROOT / "index.html").read_bytes())

    def test_viewer_title(self):
        # owner-approved page title (docs/decisions.md, decision 1, revised 2026-12-25)
        title = "6-axis IMU data audit and 3D tilt viewer | WSEN-ISDS capture 06"
        for name in ("view.html", "index.html"):
            with self.subTest(name):
                page = (ROOT / name).read_text(encoding="utf-8")
                self.assertEqual(re.findall(r"<title>(.*?)</title>", page), [title])

    def test_index_has_no_network_resources(self):
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        for token in ("http://", "https://", "//cdn", "src=", "<link", "@import", "url(", "fetch(",
                      "XMLHttpRequest", "WebSocket", "EventSource", "sendBeacon", "import("):
            with self.subTest(token=token):
                self.assertNotIn(token, page)

    def test_markdown_links_resolve(self):
        pages = [ROOT / "README.md", ROOT / "CHANGELOG.md", *sorted((ROOT / "docs").glob("*.md"))]
        link = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)|<img[^>]+src=\"([^\"]+)\"")
        for page in pages:
            for m in link.finditer(page.read_text(encoding="utf-8")):
                target = (m.group(1) or m.group(2)).split("#")[0]
                if not target or re.match(r"[a-z]+:", target):
                    continue
                with self.subTest(page=page.name, target=target):
                    self.assertTrue((page.parent / target).exists())

    def test_readme_media(self):
        gif = (ROOT / "docs/tour.gif").read_bytes()
        self.assertEqual(gif[:6], b"GIF89a")
        self.assertLessEqual(len(gif), 3 * 1024 * 1024)
        width = int.from_bytes(gif[6:8], "little")
        self.assertTrue(960 <= width <= 1100)
        self.assertIn(b"NETSCAPE2.0", gif[:2048])  # loops
        total = gif_duration_ms(gif)
        self.assertTrue(6000 <= total <= 10000, total)
        self.assertEqual((ROOT / "docs/detail.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")


def gif_duration_ms(data):
    """Sum of the frame delays of a GIF, walking its block structure."""
    pos, total = 13, 0
    if data[10] & 0x80:
        pos += 3 * 2 ** ((data[10] & 7) + 1)
    while data[pos] != 0x3B:
        if data[pos] == 0x21:
            if data[pos + 1] == 0xF9:
                total += 10 * int.from_bytes(data[pos + 4:pos + 6], "little")
            pos += 2
        else:  # image descriptor
            flags = data[pos + 9]
            pos += 10 + (3 * 2 ** ((flags & 7) + 1) if flags & 0x80 else 0) + 1
        while data[pos]:
            pos += data[pos] + 1
        pos += 1
    return total


if __name__ == "__main__":
    unittest.main()
