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


def background(c, x, y, w, h, bleed, frame=True):
    c.setFillColor(BG)
    c.rect(x - bleed, y - bleed, w + 2 * bleed, h + 2 * bleed, stroke=0, fill=1)
    if not frame:
        return
    # thin gold inner frame
    c.setStrokeColor(GOLD); c.setLineWidth(0.6)
    m = 3.2 * mm
    c.roundRect(x + m, y + m, w - 2 * m, h - 2 * m, 3 * mm, stroke=1, fill=0)


def draw_front(c, card, x, y, w, h, bleed=0):
    """QR side."""
    background(c, x, y, w, h, bleed)
    k = w / (65 * mm)
    qs = (27 if h <= w * 1.05 else 33) * mm * k; pad = 2.5 * mm * k
    qx = x + (w - qs) / 2; qy = y + (h - qs) / 2 - 1.5 * mm * k
    c.setFillColor(CREAM)
    c.roundRect(qx - pad, qy - pad, qs + 2 * pad, qs + 2 * pad, 2.5 * mm * k, stroke=0, fill=1)
    c.drawImage(qr_image(URL.format(card["Card ID"])), qx, qy, qs, qs)
    c.setFillColor(CREAM); c.setFont("PB", 7.5 * k)
    c.drawCentredString(x + w / 2, y + h - 9.3 * mm * k, TITLE)
    c.setFillColor(GOLD); c.setFont("PM", 6.5 * k)
    c.drawCentredString(x + w / 2, y + h - 13.3 * mm * k, EDITION)
    c.setFillColor(GOLD); c.setFont("PM", 6 * k)
    c.drawCentredString(x + w / 2, y + 6.3 * mm * k, "SKÄNNI  •  KUULA  •  ARVA")

def draw_back(c, card, x, y, w, h, bleed=0):
    """Answer side: artist, year, title. No frame here: a frame shows any front/back misalignment."""
    background(c, x, y, w, h, bleed, frame=False)
    k = w / (65 * mm)
    tall = h > w * 1.05
    tw = w - 12 * mm * k; cx = x + w / 2
    # artist (top)
    lines, fs = fit_lines(card["Artist"], "PM", (10 if tall else 9) * k, tw, 3 if tall else 2, 6 * k)
    c.setFillColor(CREAM); c.setFont("PM", fs)
    top = y + h - (14 if tall else 11.5) * mm * k
    for i, ln in enumerate(lines):
        c.drawCentredString(cx, top - i * fs * 1.2, ln)
    # year (middle)
    ys = (38 if tall else 34) * k
    c.setFillColor(GOLD); c.setFont("PB", ys)
    # Poppins Bold digits are 0.745 em tall: put their middle exactly at the card's middle
    # on the square card the year sits a little above centre so the space above and below looks even
    lift = 0 if tall else 3 * mm * k
    c.drawCentredString(cx, y + h / 2 - 0.3725 * ys + lift, str(card["Year"]))
    # title (bottom)
    lines, fs = fit_lines(card["Song"], "PI", (10 if tall else 9) * k, tw, 3, 6 * k)
    c.setFillColor(CREAM); c.setFont("PI", fs)
    base = y + (20 if tall else 15.5) * mm * k
    for i, ln in enumerate(lines):
        c.drawCentredString(cx, base + (len(lines) - 1 - i) * fs * 1.2, ln)
    # card id (small)
    c.setFillColor(MUTED); c.setFont("PR", 5 * k)
    c.drawCentredString(cx, y + 5.6 * mm * k, f"#{card['Card ID']}")

def crop_marks(c, xs, ys, x_lo, x_hi, y_lo, y_hi):
    """Short cut marks outside the card grid, at every card edge."""
    c.setStrokeColorRGB(0, 0, 0); c.setLineWidth(0.25)
    L = 3 * mm
    for x in xs:
        c.line(x, y_hi + 1 * mm, x, y_hi + 1 * mm + L); c.line(x, y_lo - 1 * mm, x, y_lo - 1 * mm - L)
    for y in ys:
        c.line(x_lo - 1 * mm, y, x_lo - 1 * mm - L, y); c.line(x_hi + 1 * mm, y, x_hi + 1 * mm + L, y)


def proof(cards, out, w_mm=65, h_mm=65, gap_mm=None, back_dx_mm=0.0):
    """A4 sheets. Each card is drawn with half the gap as bleed, so a small front/back shift
    does not show. back_dx_mm moves the back pages sideways to cancel the printer's duplex offset."""
    if gap_mm is None:
        gap_mm = 4 if w_mm * 3 + 12 > 205 else 6   # square 65 mm needs a tighter gap to keep 3 per row
    w = w_mm * mm; h = h_mm * mm; gap = gap_mm * mm; bl = gap / 2
    pw, ph = A4
    cols = int((pw - 4 * mm + gap) // (w + gap)); rows = int((ph - 16 * mm + gap) // (h + gap))
    gw = cols * w + (cols - 1) * gap; gh = rows * h + (rows - 1) * gap
    x0 = (pw - gw) / 2; y0 = (ph - gh) / 2
    xs = sorted({x0 + i * (w + gap) for i in range(cols)} | {x0 + i * (w + gap) + w for i in range(cols)})
    ys = sorted({y0 + i * (h + gap) for i in range(rows)} | {y0 + i * (h + gap) + h for i in range(rows)})
    c = canvas.Canvas(out, pagesize=A4); c.setTitle(f"Muusika Ajatelg – proovileht {w_mm:g}×{h_mm:g} mm")
    per = cols * rows
    for start in range(0, len(cards), per):
        chunk = cards[start:start + per]
        for side in ("front", "back"):
            dx = back_dx_mm * mm if side == "back" else 0
            for i, card in enumerate(chunk):
                r, col = divmod(i, cols)
                if side == "back":  # mirror columns so backs line up when printed double-sided (long-edge flip)
                    col = cols - 1 - col
                x = x0 + col * (w + gap) + dx; y = y0 + gh - (r + 1) * h - r * gap
                (draw_front if side == "front" else draw_back)(c, card, x, y, w, h, bleed=bl)
            if side == "front":
                crop_marks(c, xs, ys, x0 - bl, x0 + gw + bl, y0 - bl, y0 + gh + bl)
            c.showPage()
    c.save()

def print_file(cards, out, w_mm=65, h_mm=65, bleed_mm=3):
    w = w_mm * mm; h = h_mm * mm; b = bleed_mm * mm
    c = canvas.Canvas(out, pagesize=(w + 2 * b, h + 2 * b)); c.setTitle("Muusika Ajatelg – trükifail")
    for card in cards:
        for fn in (draw_front, draw_back):
            fn(c, card, b, b, w, h, bleed=b); c.showPage()
    c.save()

if __name__ == "__main__":
    # usage: make_cards.py proof|print OUT.pdf WxH [id1,id2,...]
    mode, out = sys.argv[1], sys.argv[2]
    w_mm, h_mm = (float(v) for v in (sys.argv[3] if len(sys.argv) > 3 else "65x65").split("x"))
    cards = json.load(open("cards.json"))
    if len(sys.argv) > 4:
        ids = sys.argv[4].split(",")
        cards = [c for c in cards if c["Card ID"] in ids]
    if mode == "proof":
        dx = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
        proof(cards, out, w_mm, h_mm, back_dx_mm=dx)
    else:
        print_file(cards, out, w_mm, h_mm)
