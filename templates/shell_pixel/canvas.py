"""Offline pixel drawing and PNG encoding using the Python standard library."""

import gzip
import math
import struct
import zlib
from functools import lru_cache
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"


@lru_cache(maxsize=1)
def _font():
    data = gzip.decompress((ASSETS / "fusion-12.bdf.gz").read_bytes())
    entries = data.split(b"\nENCODING ")[1:]
    return {int(entry.split(b"\n", 1)[0]): entry for entry in entries}


@lru_cache(maxsize=1024)
def _glyph(char):
    """Return the BDF advance and set pixels, measured from the cell's top left."""
    font = _font()
    block = font.get(ord(char), font[ord("?")])
    advance = int(block.split(b"DWIDTH ")[1].split()[0])
    width, height, dx, dy = map(int, block.split(b"BBX ")[1].split(b"\n")[0].split())
    dots = []
    for y, row in enumerate(block.split(b"BITMAP\n")[1].splitlines()[:height]):
        bits = int(row, 16)
        for x in range(width):
            if bits & (1 << (len(row) * 4 - x - 1)):
                dots.append((x + dx, 10 - height - dy + y))
    return advance, dots


def _chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


class Canvas:
    def __init__(self, width, height, background):
        self.width, self.height = width, height
        self.pixels = bytearray(bytes.fromhex(background) * (width * height))

    def rect(self, x, y, width, height, color):
        if width <= 0 or height <= 0:
            return
        if x < 0 or y < 0 or x + width > self.width or y + height > self.height:
            raise ValueError(f"Outside canvas: {x}, {y}, {width}, {height}")
        row = bytes.fromhex(color) * width
        for v in range(y, y + height):
            start = (v * self.width + x) * 3
            self.pixels[start : start + len(row)] = row

    def banner(self, y, name):
        """The bundled 24-bit BMPs have top-down, unpadded BGR rows."""
        bmp = (ASSETS / (name + ".bmp")).read_bytes()
        if bmp[:2] != b"BM" or struct.unpack_from("<iiHHI", bmp, 18) != (
            self.width,
            -360,
            1,
            24,
            0,
        ):
            raise ValueError(f"Expected a top-down {self.width} × 360 uncompressed 24-bit BMP")
        offset = struct.unpack_from("<I", bmp, 10)[0]
        length = self.width * 360 * 3
        rgb = bytearray(bmp[offset : offset + length])
        if len(rgb) != length or y < 0 or y + 360 > self.height:
            raise ValueError("Incomplete banner or invalid position")
        rgb[0::3], rgb[2::3] = rgb[2::3], rgb[0::3]
        start = self.width * y * 3
        self.pixels[start : start + length] = rgb

    @staticmethod
    def text_width(label, scale=1, gap=0):
        return sum(_glyph(c)[0] for c in label) * scale + max(0, len(label) - 1) * gap

    def watermark(self, x, y, label, angle, color):
        """Rotate just the bitmap credit. Sample backwards to keep pixel strokes solid."""
        width = self.text_width(label, 2, 1)
        stamp = Canvas(width, 24, "000000")
        stamp.text(0, 12, label, 2, "FFFFFF", gap=1)
        a = math.radians(angle)
        c, s = math.cos(a), math.sin(a)
        rx = math.ceil(abs(c) * width / 2 + abs(s) * 12)
        ry = math.ceil(abs(s) * width / 2 + abs(c) * 12)
        dots = []
        for dy in range(-ry, ry + 1):
            for dx in range(-rx, rx + 1):
                u = round(dx * c + dy * s) + width // 2
                v = round(dy * c - dx * s) + 12
                if 0 <= u < width and 0 <= v < 24 and stamp.pixels[(v * width + u) * 3]:
                    dots.append((x + dx, y + dy))
        for u, v in dots:
            self.rect(u - 1, v, 3, 3, "16173F")
        for u, v in dots:
            self.rect(u, v, 1, 1, color)

    def text(self, x, y, text, scale, color, align="left", weight=0, gap=0, limit=None):
        """Align horizontally at x and center the 12-pixel character cell at y."""
        run = [_glyph(ch) for ch in text]
        units = sum(width for width, _ in run)
        spacing = max(0, len(run) - 1) * gap
        if limit:
            scale = min(scale, max(1, (limit - spacing) // max(1, units)))
            if units * scale + spacing > limit:
                shortened = text[: max(1, limit // 12 - 3)] + "..."
                return self.text(x, y, shortened, 1, color, align)
        width = units * scale + spacing
        if align == "center":
            x -= width // 2
        elif align == "right":
            x -= width
        y -= 6 * scale
        for advance, dots in run:
            for u, v in dots:
                self.rect(x + u * scale, y + v * scale, scale + weight, scale + weight, color)
            x += advance * scale + gap
        return width

    def sprite(self, x, y, rows, scale, colors):
        x -= len(rows[0]) * scale // 2
        y -= len(rows) * scale // 2
        for j, row in enumerate(rows):
            for i, symbol in enumerate(row):
                if symbol in colors:
                    self.rect(x + i * scale, y + j * scale, scale, scale, colors[symbol])

    def save(self, path):
        """Emit a metadata-free 8-bit RGB PNG. Filter byte zero precedes each row."""
        stride = self.width * 3
        data = b"".join(
            b"\0" + self.pixels[i : i + stride] for i in range(0, len(self.pixels), stride)
        )
        head = struct.pack(">IIBBBBB", self.width, self.height, 8, 2, 0, 0, 0)
        path.write_bytes(
            b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", head)
            + _chunk(b"IDAT", zlib.compress(data, 7))
            + _chunk(b"IEND", b"")
        )


# A heavier display face for the score and compact stats. Width of punctuation is optical.
DIGITS = {
    "0": ("01110", "11011", "11011", "11011", "11011", "11011", "01110"),
    "1": ("00110", "01110", "00110", "00110", "00110", "00110", "11111"),
    "2": ("11110", "00011", "00011", "01110", "11000", "11000", "11111"),
    "3": ("11110", "00011", "00011", "01110", "00011", "00011", "11110"),
    "4": ("00011", "00111", "01111", "11011", "11111", "00011", "00011"),
    "5": ("11111", "11000", "11000", "11110", "00011", "00011", "11110"),
    "6": ("01110", "11000", "11000", "11110", "11011", "11011", "01110"),
    "7": ("11111", "00011", "00110", "00110", "01100", "01100", "01100"),
    "8": ("01110", "11011", "11011", "01110", "11011", "11011", "01110"),
    "9": ("01110", "11011", "11011", "01111", "00011", "00011", "01110"),
    ",": ("00", "00", "00", "00", "00", "11", "11", "10"),
    ".": ("00", "00", "00", "00", "00", "11", "11"),
    ":": ("00", "11", "11", "00", "11", "11", "00"),
    "-": ("0000", "0000", "0000", "1111", "0000", "0000", "0000"),
    "K": ("11011", "11011", "11110", "11100", "11110", "11011", "11011"),
    "M": ("1100011", "1110111", "1111111", "1101011", "1100011", "1100011", "1100011"),
    "B": ("11110", "11011", "11011", "11110", "11011", "11011", "11110"),
    "T": ("111111", "111111", "001100", "001100", "001100", "001100", "001100"),
}


def score(canvas, x, y, value, size, color, limit=980, shadow=None, height=None):
    """Draw a centered number with optional shadow, adjusting its width to fit."""
    run = [DIGITS[ch] for ch in str(value)]
    units = sum(len(glyph[0]) + 1 for glyph in run) - 1
    sx = min(size, max(1, limit // units))
    sy = min(height or size, sx + 4)
    x -= units * sx // 2
    y -= 7 * sy // 2
    for shade, offset in ((shadow, max(3, sy // 2)), (color, 0)):
        if not shade:
            continue
        start = x
        for glyph in run:
            for j, line in enumerate(glyph):
                for i, bit in enumerate(line):
                    if bit == "1":
                        canvas.rect(start + i * sx, y + j * sy + offset, sx, sy, shade)
            start += (len(glyph[0]) + 1) * sx
