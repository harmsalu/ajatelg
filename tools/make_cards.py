"""Build Muusika Ajatelg cards as PDF.

proof  -> A4 pages, fronts and backs on separate pages, with gaps (for viewing / home test print)
print  -> one card side per page with 3 mm bleed, front then back (print-shop format)
"""
import json, sys, io
import qrcode
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

F = "/usr/share/fonts/truetype/google-fonts/"
pdfmetrics.registerFont(TTFont("PB", F + "Poppins-Bold.ttf"))
pdfmetrics.registerFont(TTFont("PM", F + "Poppins-Medium.ttf"))
pdfmetrics.registerFont(TTFont("PR", F + "Poppins-Regular.ttf"))
pdfmetrics.registerFont(TTFont("PI", F + "Poppins-Italic.ttf"))

BG = HexColor("#5a1422"); BG2 = HexColor("#3d1018")
GOLD = HexColor("#e8b04a"); CREAM = HexColor("#fbf3e6"); MUTED = HexColor("#d8bfa8")
URL = "https://harmsalu.github.io/ajatelg/?c={}"
TITLE = "MUUSIKA AJATELG"; EDITION = "JÕULUD"


def qr_image(text):
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=0, box_size=20)
    q.add_data(text); q.make(fit=True)
    img = q.make_image(fill_color="#2a0a10", back_color="#fbf3e6").convert("RGB")
    buf = io.BytesIO(); img.save(buf, "PNG"); buf.seek(0)
    return ImageReader(buf)


def fit_lines(text, font, size, width, max_lines, min_size):
    while size >= min_size:
        lines = simpleSplit(text, font, size, width)
        if len(lines) <= max_lines:
            return lines, size
        size -= 0.5
    return simpleSplit(text, font, min_size, width)[:max_lines], min_size


def background(c, x, y, s, bleed):
    c.setFillColor(BG)
    c.rect(x - bleed, y - bleed, s + 2 * bleed, s + 2 * bleed, stroke=0, fill=1)
    # thin gold inner frame
    c.setStrokeColor(GOLD); c.setLineWidth(0.6)
    m = 3.2 * mm
    c.roundRect(x + m, y + m, s - 2 * m, s - 2 * m, 3 * mm, stroke=1, fill=0)


def draw_front(c, card, x, y, s, bleed=0):
    """QR side."""
    background(c, x, y, s, bleed)
    k = s / (65 * mm)
    qs = 34 * mm * k; pad = 2.5 * mm * k
    qx = x + (s - qs) / 2; qy = y + (s - qs) / 2 - 1.5 * mm * k
    c.setFillColor(CREAM)
    c.roundRect(qx - pad, qy - pad, qs + 2 * pad, qs + 2 * pad, 2.5 * mm * k, stroke=0, fill=1)
    c.drawImage(qr_image(URL.format(card["Card ID"])), qx, qy, qs, qs)
    c.setFillColor(CREAM); c.setFont("PB", 7.5 * k)
    c.drawCentredString(x + s / 2, y + s - 9.3 * mm * k, TITLE)
    c.setFillColor(GOLD); c.setFont("PM", 6 * k)
    c.drawCentredString(x + s / 2, y + 6.3 * mm * k, "SKÄNNI  •  KUULA  •  ARVA")


def draw_back(c, card, x, y, s, bleed=0):
    """Answer side: artist, year, title."""
    background(c, x, y, s, bleed)
    k = s / (65 * mm)
    w = s - 12 * mm * k; cx = x + s / 2
    # artist (top)
    lines, fs = fit_lines(card["Artist"], "PM", 9 * k, w, 2, 6 * k)
    c.setFillColor(CREAM); c.setFont("PM", fs)
    top = y + s - 11.5 * mm * k
    for i, ln in enumerate(lines):
        c.drawCentredString(cx, top - i * fs * 1.2, ln)
    # year (middle)
    c.setFillColor(GOLD); c.setFont("PB", 34 * k)
    c.drawCentredString(cx, y + s / 2 - 5.5 * mm * k, str(card["Year"]))
    # title (bottom)
    lines, fs = fit_lines(card["Song"], "PI", 9 * k, w, 3, 6 * k)
    c.setFillColor(CREAM); c.setFont("PI", fs)
    base = y + 15.5 * mm * k
    for i, ln in enumerate(lines):
        c.drawCentredString(cx, base + (len(lines) - 1 - i) * fs * 1.2, ln)
    # card id (small)
    c.setFillColor(MUTED); c.setFont("PR", 5 * k)
    c.drawCentredString(cx, y + 5.6 * mm * k, f"#{card['Card ID']}")


def proof(cards, out, size_mm=65, cols=3, rows=4, gap_mm=4):
    s = size_mm * mm; gap = gap_mm * mm
    pw, ph = A4
    gw = cols * s + (cols - 1) * gap; gh = rows * s + (rows - 1) * gap
    x0 = (pw - gw) / 2; y0 = (ph - gh) / 2
    c = canvas.Canvas(out, pagesize=A4); c.setTitle("Muusika Ajatelg – proovileht")
    per = cols * rows
    for start in range(0, len(cards), per):
        chunk = cards[start:start + per]
        for side in ("front", "back"):
            for i, card in enumerate(chunk):
                r, col = divmod(i, cols)
                if side == "back":  # mirror columns so backs line up when printed double-sided (long-edge flip)
                    col = cols - 1 - col
                x = x0 + col * (s + gap); y = y0 + gh - (r + 1) * s - r * gap
                (draw_front if side == "front" else draw_back)(c, card, x, y, s)
            c.showPage()
    c.save()


def print_file(cards, out, size_mm=65, bleed_mm=3):
    s = size_mm * mm; b = bleed_mm * mm
    c = canvas.Canvas(out, pagesize=(s + 2 * b, s + 2 * b)); c.setTitle("Muusika Ajatelg – trükifail")
    for card in cards:
        for fn in (draw_front, draw_back):
            fn(c, card, b, b, s, bleed=b); c.showPage()
    c.save()


if __name__ == "__main__":
    mode = sys.argv[1]; out = sys.argv[2]
    size = float(sys.argv[3]) if len(sys.argv) > 3 else 65
    cards = json.load(open("cards.json"))
    if len(sys.argv) > 4:
        ids = sys.argv[4].split(",")
        cards = [c for c in cards if c["Card ID"] in ids]
    if mode == "proof":
        proof(cards, out, size)
    else:
        print_file(cards, out, size)
