"""Design variants for one sample card (front + back), no frame, 3 mm bleed."""
import io, json
import qrcode
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FD = "/home/claude/fonts/"
for name, f in [("CG", "CG-Medium.ttf"), ("CGL", "CG-Lining.ttf"), ("CGS", "CG-SemiBold.ttf"), ("CGI", "CG-Italic.ttf"),
                ("BOD", "Bodoni-Medium.ttf"), ("MR", "Mont-Regular.ttf"), ("MM", "Mont-Medium.ttf"),
                ("ML", "Mont-Light.ttf")]:
    pdfmetrics.registerFont(TTFont(name, FD + f))

URL = "https://harmsalu.github.io/ajatelg/?c={}"
W = H = 65 * mm
B = 3 * mm

THEMES = {
    "A_bordoo": dict(name="Bordoo ja kuld", front="#5a1422", back="#5a1422", ink="#e0b45c", soft="#f3e6d3", qrbg="#f6eee2", qrfg="#3a0c15", year_font="CGL"),
    "B_puuvolv": dict(name="Puuvõõriku roheline", front="#1f3a2c", back="#1f3a2c", ink="#d4b06a", soft="#ece4d2", qrbg="#f1ead9", qrfg="#14261d", year_font="CGL"),
    "C_elevandiluu": dict(name="Elevandiluu ja bordoo", front="#f3ede3", back="#f3ede3", ink="#6b1a28", soft="#6b1a28", qrbg="#f3ede3", qrfg="#4a121c", year_font="BOD", accent="#b08a45"),
    "D_kahevarviline": dict(name="Roheline QR-pool, bordoo vastusepool", front="#1f3a2c", back="#5a1422", ink="#d9b263", soft="#f1e7d6", qrbg="#f1ead9", qrfg="#14261d", year_font="CGL"),
}


def qr_image(text, fg, bg):
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=0, box_size=20)
    q.add_data(text); q.make(fit=True)
    img = q.make_image(fill_color=fg, back_color=bg).convert("RGB")
    buf = io.BytesIO(); img.save(buf, "PNG"); buf.seek(0)
    return ImageReader(buf)


def spaced(c, text, font, size, cx, y, track, color):
    """Centred text with letter spacing (track = fraction of font size)."""
    cs = size * track
    w = pdfmetrics.stringWidth(text, font, size) + cs * (len(text) - 1)
    t = c.beginText(cx - w / 2, y); t.setFont(font, size); t.setCharSpace(cs); t.setFillColor(HexColor(color))
    t.textOut(text); t.setCharSpace(0); c.drawText(t)


def fill(c, x, y, color):
    c.setFillColor(HexColor(color)); c.rect(x - B, y - B, W + 2 * B, H + 2 * B, stroke=0, fill=1)


def front(c, card, x, y, t):
    fill(c, x, y, t["front"])
    cx = x + W / 2
    gold = t.get("accent", t["ink"])
    spaced(c, "MUUSIKA AJATELG", "MM", 6.2, cx, y + H - 11 * mm, 0.32, t["soft"] if t["front"] != "#f3ede3" else t["ink"])
    spaced(c, "JÕULUD", "CGI", 8.5, cx, y + H - 15.5 * mm, 0.12, gold)
    qs = 26 * mm; qx = cx - qs / 2; qy = y + H / 2 - qs / 2 - 2.2 * mm
    if t["qrbg"] != t["front"]:
        pad = 2.2 * mm
        c.setFillColor(HexColor(t["qrbg"])); c.roundRect(qx - pad, qy - pad, qs + 2 * pad, qs + 2 * pad, 1.5 * mm, stroke=0, fill=1)
    c.drawImage(qr_image(URL.format(card["Card ID"]), t["qrfg"], t["qrbg"]), qx, qy, qs, qs)
    spaced(c, "SKÄNNI  ·  KUULA  ·  ARVA", "ML", 5, cx, y + 7.5 * mm, 0.25, gold)


def back(c, card, x, y, t):
    fill(c, x, y, t["back"])
    cx = x + W / 2; tw = W - 14 * mm
    gold = t.get("accent", t["ink"])
    text_col = t["soft"] if t["back"] != "#f3ede3" else t["ink"]
    # artist: letter-spaced caps
    art = card["Artist"].upper(); fs = 6.3
    lines = simpleSplit(art, "MR", fs, tw / 1.25)
    top = y + H - 11.5 * mm
    for i, ln in enumerate(lines[:2]):
        spaced(c, ln, "MR", fs, cx, top - i * fs * 1.5, 0.22, text_col)
    # year: large serif numerals, optically centred
    ys = 38 if t["year_font"] == "CGL" else 34
    face = pdfmetrics.getFont(t["year_font"]).face
    capH = (face.capHeight or 700) / 1000 * ys
    c.setFillColor(HexColor(gold)); c.setFont(t["year_font"], ys)
    c.drawCentredString(cx, y + H / 2 - capH / 2 + 1.5 * mm, str(card["Year"]))
    # thin rule under the year
    c.setStrokeColor(HexColor(gold)); c.setLineWidth(0.35)
    c.line(cx - 4 * mm, y + H / 2 - capH / 2 - 2 * mm, cx + 4 * mm, y + H / 2 - capH / 2 - 2 * mm)
    # title: italic serif
    fs = 10.5
    while fs > 7 and len(simpleSplit(card["Song"], "CGI", fs, tw)) > 2:
        fs -= 0.5
    lines = simpleSplit(card["Song"], "CGI", fs, tw)[:3]
    c.setFillColor(HexColor(text_col)); c.setFont("CGI", fs)
    base = y + 12.5 * mm
    for i, ln in enumerate(lines):
        c.drawCentredString(cx, base + (len(lines) - 1 - i) * fs * 1.15, ln)
    spaced(c, f"{card['Card ID']}", "ML", 4.2, cx, y + 5.5 * mm, 0.3, gold)


if __name__ == "__main__":
    cards = {c["Card ID"]: c for c in json.load(open("cards.json"))}
    card = cards["8137"] if "8137" in cards else next(c for c in cards.values() if c["Song"].startswith("Have Yourself"))
    card2 = next(c for c in cards.values() if c["Song"] == "Fairytale of New York")
    c = canvas.Canvas("kujunduse_variandid.pdf", pagesize=(W + 2 * B, H + 2 * B))
    c.setTitle("Muusika Ajatelg – kujunduse variandid")
    for key, t in THEMES.items():
        for cd in (card, card2):
            front(c, cd, B, B, t); c.showPage()
            back(c, cd, B, B, t); c.showPage()
    c.save()
    print(list(THEMES))


# ---------- final deck (design A) ----------
RULES_FRONT = ("KUIDAS MÄNGIDA", [
    ("Eesmärk", "kogu esimesena 10 kaarti õiges järjekorras oma ajateljele."),
    ("Algus", "igaüks võtab 1 kaardi, aasta üleval. Sellest algab ajatelg."),
    ("1. Skänni", "kaardi QR-kood telefoni kaameraga – lugu hakkab mängima."),
    ("2. Pane", "kaart oma ajateljele: enne, vahele või järele."),
    ("3. Pööra", "Õige koht: kaart jääb. Vale: kaart läheb kasti."),
])
RULES_BACK = ("HEA TEADA", [
    ("Sama aasta", "loeb õigeks mõlemal pool."),
    ("Järg", "liigub päripäeva."),
    ("Kõlar", "äpis saad valida, kas lugu mängib telefonist või kõlarist."),
    ("Uus koht", "kui lugu algab vaiksest kohast, vajuta äpis „Uus koht“."),
    ("Lühem mäng", "mängige 5 või 7 kaardini."),
    ("Paaris", "mängige võistkondades ja arutage koos."),
])


def rules_side(c, x, y, t, content, bg):
    fill(c, x, y, bg)
    cx = x + W / 2
    head, items = content
    spaced(c, head, "MM", 6.6, cx, y + H - 11 * mm, 0.32, t["ink"])
    tx = x + 8 * mm; tw = W - 16 * mm
    fs = 6.6; lead = fs * 1.45
    yy = y + H - 18 * mm
    for label, text in items:
        lab = label.upper(); lfs = fs * 0.8; lcs = lfs * 0.14
        lw = pdfmetrics.stringWidth(lab, "MM", lfs) + lcs * len(lab) + 1.2 * mm
        words = text.split(); lines = []; cur = ""; avail = tw - lw
        for wd in words:
            cand = (cur + " " + wd).strip()
            if pdfmetrics.stringWidth(cand, "ML", fs) <= avail:
                cur = cand
            else:
                lines.append(cur); cur = wd; avail = tw
        lines.append(cur)
        tt = c.beginText(tx, yy); tt.setFont("MM", lfs); tt.setCharSpace(lcs)
        tt.setFillColor(HexColor(t["ink"])); tt.textOut(lab); tt.setCharSpace(0); c.drawText(tt)
        c.setFillColor(HexColor(t["soft"])); c.setFont("ML", fs)
        for i, ln in enumerate(lines):
            c.drawString(tx + (lw if i == 0 else 0), yy, ln); yy -= lead
        yy -= lead * 0.45
    return yy


def build_print(cards, out, t):
    c = canvas.Canvas(out, pagesize=(W + 2 * B, H + 2 * B))
    c.setTitle("Muusika Ajatelg – Jõulud – trükifail 65x65 mm, 3 mm bleed")
    rules_side(c, B, B, t, RULES_FRONT, t["front"]); c.showPage()
    rules_side(c, B, B, t, RULES_BACK, t["back"]); c.showPage()
    for cd in cards:
        front(c, cd, B, B, t); c.showPage()
        back(c, cd, B, B, t); c.showPage()
    c.save()
