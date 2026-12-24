"""A short sponsor credit with a separate call to action beside the QR code."""

from token_rewind.contracts import Sponsor
from token_rewind.i18n import english, text

from .canvas import Canvas
from .style import BG, DIM, INK, MINT, dashes


def footer(canvas: Canvas, sponsor: Sponsor) -> None:
    dashes(canvas, 60, 1778, 788)
    name_x = 193 if english() else 154
    canvas.rect(60, 1809, name_x - 80, 38, "253454")
    canvas.text((40 + name_x) // 2, 1828, text("赞助", "SPONSOR"), 2, DIM, "center", gap=1)
    canvas.text(name_x, 1828, sponsor.name, 3, MINT, weight=1, gap=1, limit=440)
    canvas.text(60, 1878, sponsor.slogan, 3, DIM, gap=1, limit=605)
    words = sponsor.action.split()
    if len(words) > 1:
        parts = [" ".join(words[:-1]), words[-1]]
    elif len(sponsor.action) > 5:
        middle = (len(sponsor.action) + 1) // 2
        parts = [sponsor.action[:middle], sponsor.action[middle:]]
    else:
        parts = [sponsor.action]
    for i, line in enumerate(parts):
        y = 1851 + (2 * i - len(parts) + 1) * 24
        canvas.text(768, y, line, 3, INK, "center", limit=170)
    size = len(sponsor.qr) + 8
    scale = 150 // size
    side = size * scale
    canvas.rect(950 - side // 2, 1836 - side // 2, side, side, INK)
    canvas.sprite(950, 1836, sponsor.qr, scale, {"1": BG})
