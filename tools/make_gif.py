"""Assemble docs/tour.gif from the frames written by tools/capture_media.mjs (optional; needs Pillow).

Usage: python tools/make_gif.py FRAME_DIR [OUTPUT]      (OUTPUT defaults to docs/tour.gif)

Frames are read in file-name order (frame_000.png, frame_001.png, ...). One adaptive palette
(median cut over a sample of the frames, no dithering) is shared by all frames so colours do not
flicker. In every frame after the first, pixels that did not change are written with a reserved
transparent index, which keeps the file small. The GIF is decoded again and every frame is
compared with its quantised source frame. The script refuses to write a GIF that is not 6-10 s
long, 960-1100 px wide or at most 3 MB.
"""

import sys
from pathlib import Path

from PIL import Image, ImageChops

FRAME_MS = 100
COLOURS = 128  # palette indices 0..127; index 128 = "unchanged since the previous frame"
MAX_BYTES = 3 * 1024 * 1024


def build_gif(frame_dir, output):
    paths = sorted(Path(frame_dir).glob("frame_*.png"))
    if not paths:
        raise SystemExit(f"no frame_*.png files in {frame_dir}")
    frames = [Image.open(p).convert("RGB") for p in paths]
    size = frames[0].size
    if any(f.size != size for f in frames):
        raise SystemExit("frames differ in size")
    duration = FRAME_MS * len(frames)
    if not (960 <= size[0] <= 1100 and 6000 <= duration <= 10000):
        raise SystemExit(f"{size[0]} px wide and {duration} ms long: outside 960-1100 px or 6-10 s")

    sample = frames[:: max(1, len(frames) // 10)]
    mosaic = Image.new("RGB", (size[0], size[1] * len(sample)))
    for k, frame in enumerate(sample):
        mosaic.paste(frame, (0, k * size[1]))
    palette_image = mosaic.quantize(colors=COLOURS, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    palette = palette_image.getpalette()[: 3 * COLOURS] + [0, 0, 0]
    indexed = [f.quantize(palette=palette_image, dither=Image.Dither.NONE) for f in frames]

    out, previous = [], None
    unchanged = Image.new("L", size, COLOURS)
    for image in indexed:
        current = Image.frombytes("L", size, image.tobytes())  # palette indices as grey levels
        if previous is None:
            delta = current
        else:
            changed = ImageChops.difference(current, previous).point(lambda v: 255 if v else 0)
            delta = Image.composite(current, unchanged, changed)
        previous = current
        frame = Image.frombytes("P", size, delta.tobytes())
        frame.putpalette(palette)
        out.append(frame)

    tmp = Path(output).with_suffix(".tmp.gif")
    out[0].save(tmp, save_all=True, append_images=out[1:], duration=FRAME_MS, loop=0,
                optimize=False, disposal=1, transparency=COLOURS)
    nbytes = tmp.stat().st_size
    if nbytes > MAX_BYTES:
        tmp.unlink()
        raise SystemExit(f"GIF would be {nbytes:,} bytes (> {MAX_BYTES:,})")

    with Image.open(tmp) as gif:  # decode again: every composited frame must match its source
        for k in range(gif.n_frames):
            gif.seek(k)
            if ImageChops.difference(gif.convert("RGB"), indexed[k].convert("RGB")).getbbox():
                tmp.unlink()
                raise SystemExit(f"decoded frame {k} differs from its source frame")
    tmp.replace(output)
    print(f"{output}: {len(frames)} frames, {size[0]}x{size[1]} px, {duration / 1000:.1f} s, {nbytes:,} bytes")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    build_gif(sys.argv[1], sys.argv[2] if len(sys.argv) == 3 else Path(__file__).resolve().parents[1] / "docs/tour.gif")
