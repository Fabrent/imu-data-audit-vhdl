"""Regression checks for the examples shown in the viewer and README."""

import unittest
from imu import verified, decode


class ReplayEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(verified())

    def test_packet_example(self):
        packet = bytes.fromhex("A5 5A 19 06 D3 05 46 0B 6B 3F 74 FE 7D FD DB 01 AC FD")
        self.assertEqual(decode(packet), self.rows[2459])

    def test_temperature_dips(self):
        dips = [i for i, row in enumerate(self.rows, 1) if row[-1] < 20]
        self.assertEqual(dips, [13368, 14069])

    def test_first_backwards_counter(self):
        pairs = zip(self.rows, self.rows[1:])
        first = next(
            (i, a[0], b[0]) for i, (a, b) in enumerate(pairs, 2) if b[0] < a[0]
        )
        self.assertEqual(first, (4236, 3071, 2816))
