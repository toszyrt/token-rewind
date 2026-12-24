"""Palette, sprites and terminal frame for the annual poster."""

from token_rewind.i18n import english

from .canvas import score

WIDTH, HEIGHT = 1080, 1920
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
BG, PANEL, LINE = "0A0E25", "161D3E", "34406A"
INK, DIM, MUTED = "FFF3D8", "B7BDE8", "8795CD"
MINT, GOLD, LILAC, PINK = "5DF8CD", "FFCF68", "B8A0FF", "FF868F"

HEART = [".rr..rr.", "rwrrrrrr", "rrrrrrrr", "rrrrrrrr", ".rrrrrr.", "..rrrr..", "...rr..."]
CHIP = [
    "..v.v.v..",
    ".vvvvvvv.",
    "vv.....vv",
    ".v.vvv.v.",
    "vv.v.v.vv",
    ".v.vvv.v.",
    "vv.....vv",
    ".vvvvvvv.",
    "..v.v.v..",
]
BOLT = [
    "....yy.",
    "...yyy.",
    "..yyy..",
    ".yyy...",
    "yyyyyyy",
    "...yyy.",
    "..yyy..",
    ".yyy...",
    ".yy....",
]
MOON = [
    "...vv....",
    ".vvv.....",
    ".vv......",
    "vvv......",
    "vvv......",
    "vvvv....v",
    ".vvvvvvv.",
    "..vvvvv..",
]
STAR = ["..x..", "..x..", "xxxxx", "..x..", "..x.."]
COLORS = dict(v=LILAC, y=GOLD, r=PINK, w=INK, x=MINT)


def short_date(iso_date):
    return iso_date[5:10].replace("-", ".") if iso_date else "--.--"


def date_label(iso_date):
    """Use month names for English text. Numeric score glyphs use short_date instead."""
    if english() and iso_date:
        return f"{MONTHS[int(iso_date[5:7]) - 1]} {int(iso_date[8:10])}"
    return short_date(iso_date)


def compact(number):
    if number is None:
        return "--"
    for base, suffix in ((10**12, "T"), (10**9, "B"), (10**6, "M"), (10**3, "K")):
        if number >= base:
            scaled = number / base
            decimals = 2 if scaled < 10 else 1
            return f"{scaled:.{decimals}f}".rstrip("0").rstrip(".") + suffix
    return str(round(number))


def dashes(canvas, x, y, width, color=LINE):
    for i in range(x, x + width - 10, 22):
        canvas.rect(i, y, 12, 4, color)


def panel(canvas, y, height):
    """Use staggered rectangles for the stepped corners."""
    for x, dy, width, dh, color in (
        (60, 0, 960, 0, LINE),
        (52, 8, 976, 16, LINE),
        (64, 5, 952, 10, PANEL),
        (57, 13, 966, 26, PANEL),
    ):
        canvas.rect(x, y + dy, width, height - dh, color)


CUP = (
    "..yyyyyyy..",
    "yywwyyyyoyy",
    "y.ywyyyo..y",
    "y.ywyyyoo.y",
    ".y.yyyyo.y.",
    "..y.yyo.y..",
    "....yyo....",
    ".....y.....",
    "....yyy....",
    "...ooooo...",
)


def header(canvas, year, *, combined=False, milestone=""):
    canvas.rect(0, 0, WIDTH, 52, "1B2147")
    canvas.rect(0, 50, WIDTH, 4, "3C4678")
    for x, color in zip([54, 94, 134], [PINK, GOLD, MINT]):
        canvas.rect(x - 11, 20, 22, 12, color)
        canvas.rect(x - 6, 15, 12, 22, color)
    title = "~/token-rewind" + (
        ("  +  history" if english() else "  +  历史补录") if combined else ""
    )
    canvas.text(176, 26, title, 3, DIM, gap=1, limit=540)
    if milestone:
        canvas.text(957, 26, milestone, 3, GOLD, "right", 1, gap=1)
    canvas.text(1022, 26, ">_", 4, MINT, "right", 1)
    for i in range(14):
        color = f"{11 + i // 3:02x}{15 + i // 2:02x}{39 + 3 * i:02x}"
        canvas.rect(0, 54 + i * 8, WIDTH, 8, color)
    score(canvas, 250, 107, year, 12, GOLD, shadow="9C4F42", height=11)
    for y, ink in ((110, "4D427E"), (104, INK)):
        if english():
            canvas.text(685, y, "AI REWIND", 9, ink, "center", 4, 5)
        else:
            canvas.text(484, y, "AI", 9, ink, "center", 4, 5)
            canvas.text(765, y, "编程年报", 7, ink, "center", 3, 8)
    canvas.sprite(60, 94, STAR, 4, COLORS)
    canvas.sprite(1001, 119, STAR, 5, dict(x=GOLD))
    canvas.sprite(981, 78, STAR, 3, dict(x="8274EC"))
    canvas.banner(166, "night")
    # Follow the angle of the shooting stars in the open sky above the CRT.
    canvas.watermark(428, 202, "github.com/toszyrt/token-rewind", -7, "C5C3F4")
