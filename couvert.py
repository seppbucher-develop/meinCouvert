#!/usr/bin/env python3
"""Couvert-Druckvorlage: A4 -> Briefumschlag (Origami, Ecken auf Gegenecke).

Erzeugt eine 2-seitige A4-PDF (Seite 1 = Vorderseite, Seite 2 = Rückseite,
Duplex "Wenden an der kurzen Kante") plus PNG-Vorschauen.

GEOMETRIE (exakt, aus der Faltanleitung abgeleitet)
  Die Falze liegen parallel/senkrecht zur A4-Diagonale, also im Winkel
  theta = atan(210/297) = 35.26 Grad (nicht exakt 45 Grad).
  Mittelrechteck R0 (128.6 x 181.9 mm) = Briefumschlag-Körper, dazu vier
  Klappen. Alle Maße sind Bruchteile der Blattgrösse (1/4, 3/8, 5/8).
  Koordinaten: mm, Ursprung oben links, Ansicht wie auf Foto 2 (Vorderseite).

ABSCHNITTE (wie auf den Fotos beschriftet)
  Vorderseite: A, B1, B2, C, D, E1, E2, E3, E5      Rückseite: F, E4
  Jeder Abschnitt zeigt ein GANZES Bild seiner Ebene (A-F), auf die Form des
  Abschnitts zugeschnitten und um theta bzw. theta+180 gedreht, so dass es im
  gefalteten Zustand aufrecht steht.

Bilder: images/A.png ... F.png (jpg geht auch). Fehlt eins -> Dummybild.
Aufruf: python3 couvert.py [--debug] [--dpi 150] [--no-creases] [--user45]
"""
import os, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H = 210.0, 297.0
THETA = math.degrees(math.atan2(W, H))          # 35.26 Grad
HERE = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(HERE, "images")
OUT_DIR = os.path.join(HERE, "out")

# --- Faltgeometrie (Ansicht Foto 2 = an der senkrechten Achse gespiegelt zur Anleitung)
Q, E8 = W / 4, H * 3 / 8
O = (W / 2, H / 2)
a = (W / 2) / (2 * math.cos(math.radians(THETA)))      # halbe Breite  (64.3)
b = a * math.sqrt(2)                                   # halbe Länge   (90.9)

def build_geometry():
    # Ecken von R0 in Foto-2-Ansicht (x gespiegelt gegenüber Anleitung)
    c = math.cos(math.radians(THETA)); s = math.sin(math.radians(THETA))
    Tt = (W / 2, O[1] - b * c - a * s)           # oben
    Rr = (0.0, O[1] - b * c + a * s)             # links   (Foto 2)
    Bb = (W / 2, O[1] + b * c + a * s)           # unten
    Ll = (W, O[1] + b * c - a * s)               # rechts  (Foto 2)
    return Tt, Rr, Bb, Ll

TT, RR, BB, LL = build_geometry()
# Schnittpunkte der Falzlinien mit dem Blattrand (Foto-2-Ansicht)
P_e1_top = (W - Q, 0.0)            # (157.5, 0)
P_e2_top = (W * (1 - 0.625), 0.0)
P_e4_bot = (W * 0.625, H)          # (131.25, 297)
P_e3_bot = (Q, H)                  # (52.5, 297)
c1_left = (0.0, O[1] + (W / 2) * math.tan(math.radians(THETA)))   # c1' trifft links
c1_right = (W, O[1] - (W / 2) * math.tan(math.radians(THETA)))
c2_left = (0.0, O[1] - (W / 2) * math.tan(math.radians(THETA)))
c2_right = (W, O[1] + (W / 2) * math.tan(math.radians(THETA)))
M_R_B = ((RR[0] + BB[0]) / 2, (RR[1] + BB[1]) / 2)      # Mitte Kante R'B'
M_T_L = ((TT[0] + LL[0]) / 2, (TT[1] + LL[1]) / 2)      # Mitte Kante T'L'
D_tri_left = (0.0, E8 * 0.0 + (Q * math.tan(math.radians(THETA))))  # (0, 37.1)

B2_WIDTH = 8.0     # mm, Streifen B2 mittig auf dem Mittelfalz c1

def front_regions():
    d = D_tri_left
    return [
        ("D",  "D", [(0, 0), (Q, 0), d]),
        ("B1", "B", [(Q, 0), P_e2_top, TT, RR, d]),
        ("E1", "E", [P_e2_top, (W, 0), (W, LL[1]), TT]),
        ("A",  "A", None),   # unten gefüllt
        ("B2", "B", None),
        ("C",  "C", None),
        ("E2", "E", [LL, BB, P_e4_bot, (W, H)]),
        ("E3", "E", [RR, M_R_B, c1_left]),
        ("E5", "E", [c1_left, M_R_B, BB, P_e4_bot, (0, H)]),
    ]

def offset_line(p, q, off):
    """Linie p-q um off mm senkrecht verschieben (Hilfsfunktion)."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
    return (p[0] + nx * off, p[1] + ny * off), (q[0] + nx * off, q[1] + ny * off)

def r0_pieces():
    """A (oben), B2 (Mittelstreifen), C (unten) im Mittelrechteck."""
    # Falzrichtung c1 (Foto 2): von links unten nach rechts oben
    dx, dy = c1_right[0] - c1_left[0], c1_right[1] - c1_left[1]
    L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    nx, ny = uy, -ux                       # Normale, zeigt nach "oben" (A)
    h = B2_WIDTH / 2
    # Punkte auf Mitte der Kanten R'B' (M_R_B) und T'L' (M_T_L)
    def sh(p, k): return (p[0] + nx * k, p[1] + ny * k)
    # Schnitt der parallelen Geraden mit den langen Kanten R'B' / T'L'
    # (die Kanten stehen senkrecht auf c1 -> einfache Verschiebung entlang der Kante)
    def along(p, q, t):
        return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    t0 = 0.5
    dt = h / (2 * b)
    a_RB = along(RR, BB, t0 - dt); b_RB = along(RR, BB, t0 + dt)
    a_TL = along(TT, LL, t0 - dt); b_TL = along(TT, LL, t0 + dt)
    A = [TT, RR, a_RB, a_TL]
    B2 = [a_TL, a_RB, b_RB, b_TL]
    C = [b_TL, b_RB, BB, LL]
    return A, B2, C

def regions_front():
    A, B2, C = r0_pieces()
    out = []
    for name, letter, poly in front_regions():
        if name == "A": poly = A
        elif name == "B2": poly = B2
        elif name == "C": poly = C
        out.append((name, letter, poly))
    return out

def regions_back():
    # Rückseite = Vorderseite an der waagrechten Achse gespiegelt (Wenden kurze Kante)
    fl = lambda p: (p[0], H - p[1])
    e4 = [fl(p) for p in [LL, BB, P_e4_bot, (W, H)]]     # Rückseite von E2
    return [("F", "F", [(0, 0), (W, 0), (W, H), (0, H)]), ("E4", "E", e4)]

def creases(front=True):
    lines = [
        (P_e1_top, RR), (P_e2_top, LL), (RR, P_e4_bot), (LL, P_e3_bot),   # e1..e4
        (c1_left, c1_right), (c2_left, c2_right),
        ((Q, 0), D_tri_left),
    ]
    if not front:
        lines = [((p[0], H - p[1]), (q[0], H - q[1])) for p, q in lines]
    return lines

# Bildrotation je Abschnitt (Grad gegen den Uhrzeigersinn). Aus der Lage der
# Beschriftungen auf den Fotos: theta ("45") bzw. theta+180 ("225").
def rotation_for(name, user45=False):
    t = 45.0 if user45 else THETA
    flipped = name in ("B1", "B2", "C", "D", "E2", "E4")
    return t + (180.0 if flipped else 0.0)

OFFSET = {}  # optionale Feinjustierung je Abschnitt in mm {"E5": (dx, dy)}

DUMMY_COL = {"A": (255, 200, 200), "B": (200, 220, 255), "C": (200, 255, 210),
             "D": (255, 240, 170), "E": (230, 200, 255), "F": (225, 225, 225)}

def font(sz):
    f = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    return ImageFont.truetype(f, sz) if os.path.exists(f) else ImageFont.load_default()

def layer_image(letter, w, h):
    for ext in (".png", ".jpg", ".jpeg"):
        p = os.path.join(IMG_DIR, letter + ext)
        if os.path.exists(p):
            return ImageOps.fit(Image.open(p).convert("RGB"), (w, h))
    im = Image.new("RGB", (w, h), DUMMY_COL[letter])
    d = ImageDraw.Draw(im)
    n = 10; st = max(w, h) / n
    for k in range(n * 2):
        d.line([(k * st, 0), (k * st, h)], fill=(150, 150, 150), width=2)
        d.line([(0, k * st), (w, k * st)], fill=(150, 150, 150), width=2)
    d.rectangle([0, 0, w - 1, h - 1], outline=(0, 0, 0), width=max(4, w // 80))
    m = min(w, h)
    d.polygon([(w / 2, 4), (w / 2 - m / 14, m / 7), (w / 2 + m / 14, m / 7)], fill=(200, 0, 0))
    d.text((w / 2, h / 2), letter, font=font(int(m * 0.35)), fill=(40, 40, 40), anchor="mm")
    return im

def render_piece(page, name, letter, poly, s, phi_deg):
    """Ganzes Bild der Ebene `letter`, aufrecht im gefalteten Zustand,
    auf `poly` zugeschnitten. phi = Drehung des Bildes auf dem Blatt (ccw)."""
    phi = math.radians(phi_deg)
    c, sn = math.cos(phi), math.sin(phi)
    g = (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))
    dx, dy = OFFSET.get(name, (0, 0))
    # Blatt -> aufrechtes Bild (y nach unten)
    def up(p):
        x, y = p[0] - g[0], p[1] - g[1]
        return (x * c - y * sn, x * sn + y * c)
    qs = [up(p) for p in poly]
    x0, x1 = min(q[0] for q in qs), max(q[0] for q in qs)
    y0, y1 = min(q[1] for q in qs), max(q[1] for q in qs)
    bw, bh = max(2, round((x1 - x0) * s)), max(2, round((y1 - y0) * s))
    img = layer_image(letter, bw, bh)
    # Hintergrund transparent -> rotieren (ccw sichtbar), expand
    rot = img.convert("RGBA").rotate(phi_deg, expand=True, resample=Image.BICUBIC)
    # Mittelpunkt der Bildbox im Blattsystem
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    px = g[0] + cx * c + cy * sn + dx
    py = g[1] - cx * sn + cy * c + dy
    layer = Image.new("RGBA", page.size, (0, 0, 0, 0))
    layer.paste(rot, (round(px * s - rot.width / 2), round(py * s - rot.height / 2)), rot)
    mask = Image.new("L", page.size, 0)
    ImageDraw.Draw(mask).polygon([(x * s, y * s) for x, y in poly], fill=255)
    page.paste(layer.convert("RGB"), (0, 0), Image.composite(layer.split()[3], Image.new("L", page.size, 0), mask))

def render_side(regions, dpi, debug, show_creases, front, user45):
    s = dpi / 25.4
    page = Image.new("RGB", (round(W * s), round(H * s)), "white")
    for name, letter, poly in regions:
        render_piece(page, name, letter, poly, s, rotation_for(name, user45))
    d = ImageDraw.Draw(page)
    if debug:
        for name, letter, poly in regions:
            d.polygon([(x * s, y * s) for x, y in poly], outline=(0, 0, 0))
            cx = sum(p[0] for p in poly) / len(poly) * s
            cy = sum(p[1] for p in poly) / len(poly) * s
            d.text((cx, cy), name, font=font(int(7 * s)), fill=(255, 0, 0), anchor="mm")
    if show_creases:
        for p, q in creases(front):
            d.line([(p[0] * s, p[1] * s), (q[0] * s, q[1] * s)], fill=(90, 90, 90), width=max(1, round(s / 6)))
    return page

def main():
    dpi = int(sys.argv[sys.argv.index("--dpi") + 1]) if "--dpi" in sys.argv else 150
    debug = "--debug" in sys.argv
    show_creases = "--no-creases" not in sys.argv
    user45 = "--user45" in sys.argv
    os.makedirs(OUT_DIR, exist_ok=True)
    pf = render_side(regions_front(), dpi, debug, show_creases, True, user45)
    pb = render_side(regions_back(), dpi, debug, show_creases, False, user45)
    pf.save(os.path.join(OUT_DIR, "vorderseite.png"))
    pb.save(os.path.join(OUT_DIR, "rueckseite.png"))
    pf.save(os.path.join(OUT_DIR, "couvert.pdf"), save_all=True, append_images=[pb], resolution=dpi)
    print("theta = %.2f Grad; geschrieben nach %s" % (THETA, OUT_DIR))

if __name__ == "__main__":
    main()
