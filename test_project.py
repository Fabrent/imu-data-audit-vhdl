import unittest, struct
from imu import decode, verified, summary, scale


class Capture(unittest.TestCase):
    def test_full_capture(self):
        self.assertEqual(
            summary(list(verified())),
            dict(rows=16593, equal_ticks=7938, backwards=14, gaps=1476),
        )

    def test_packet(self):
        p = bytes.fromhex("a55a") + struct.pack(
            "<H7h", 65535, -1000, 0, 1000, 200, -200, 0, -512
        )
        self.assertEqual(decode(p), scale((65535, -1000, 0, 1000, 200, -200, 0, -512)))
        self.assertAlmostEqual(decode(p)[1], -0.061)
        self.assertAlmostEqual(decode(p)[4], 1.75)
        self.assertEqual(decode(p)[7], 23)

    def test_reject(self):
        for p in (bytes(18), b"", bytes.fromhex("a55a")):
            with self.assertRaises(ValueError):
                decode(p)
