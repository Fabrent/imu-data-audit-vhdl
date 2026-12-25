"""Check the recorded WSEN-ISDS capture 06 and decode packets in the reconstructed 18-byte format.

The A5 5A packet layout belongs to the reconstructed VHDL design in hdl/. It was written later and
was never used to record capture 06; the historical framing is unknown.
"""

import csv, math, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HEADERS = "Tiempo,AccX_g,AccY_g,AccZ_g,GyroX_dps,GyroY_dps,GyroZ_dps,Temp_C".split(",")


def scale(raw):
    tick, ax, ay, az, gx, gy, gz, t = raw
    return (
        tick,
        ax * 0.000061,
        ay * 0.000061,
        az * 0.000061,
        gx * 0.00875,
        gy * 0.00875,
        gz * 0.00875,
        25 + t / 256,
    )


def decode(packet):
    if len(packet) != 18 or packet[:2] != bytes.fromhex("a55a"):
        raise ValueError("Expected A5 5A and eight 16-bit words")
    return scale(struct.unpack("<H7h", packet[2:]))


def read(path, cast):
    with path.open() as f:
        r = csv.reader(f)
        next(r)
        for row in r:
            if len(row) != 8:
                raise ValueError(f"Bad width on line {r.line_num}")
            yield tuple(map(cast, row))


def verified():
    raw = read(ROOT / "data/raw_06.csv", int)
    reference = read(ROOT / "data/datos_sensores_completos.csv", float)
    # Raw data rows 1 and 2 are identical and the historical CSV starts at raw row 2
    # (converted row r = raw row r + 1). Why the converter skipped the first record is unknown.
    first = next(raw)
    for line, (source, target) in enumerate(zip(raw, reference, strict=True), start=2):
        if line == 2 and first != source:
            raise ValueError("First two raw records differ")
        actual = scale(source)
        if any(
            not math.isclose(a, b, abs_tol=1e-10, rel_tol=0)
            for a, b in zip(actual, target)
        ):
            raise ValueError(f"Conversion mismatch on CSV line {line}")
        yield actual


def summary(rows):
    ticks = [r[0] for r in rows]
    dt = [b - a for a, b in zip(ticks, ticks[1:])]
    return {
        "rows": len(rows),
        "equal_ticks": dt.count(0),
        "backwards": sum(t < 0 for t in dt),
        "gaps": sum(t > 1 for t in dt),
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--export", type=Path, help="New CSV path, never overwrites")
    args = parser.parse_args()
    rows = list(verified())
    print(summary(rows))
    if args.export:
        with args.export.open("x", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(HEADERS)
            writer.writerows(rows)
