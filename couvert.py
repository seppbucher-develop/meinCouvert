#!/usr/bin/env python3
"""Couvert-Druckvorlage: A4 -> Briefumschlag (Origami, Ecken auf Gegenecke).

Ausgabe (out/): couvert.pdf (Seite 1 Vorderseite, Seite 2 Rückseite; Duplex:
"Wenden an der LANGEN Kante"), vorderseite.png, rueckseite.png und
Vorschauen des gefalteten Couverts (vorschau_*.png).

FALTMODELL (aus Anleitung + Fotos des gefalteten Couverts)
  Falze liegen parallel/senkrecht zur A4-Diagonale (theta = 35.26 Grad).
  Mittelrechteck R0 (128.6 x 181.9 mm) mit Mittelfalz c1 ("Rücken").
  - A  = obere Hälfte von R0 -> Aussenseite 1.
  - C+B2 = untere Hälfte, hinter A gefaltet -> Aussenseite 2 (C ist das
    Trapez, B2 der Rand darum).
  - B1 = Klappe oben an A, über die Öffnung nach hinten gefaltet, liegt auf
    Seite 2 über C; D = Spitze der Klappe, nach hinten umgeschlagen.
  - E1,E2,E3,E5 = Seitenstreifen, nach hinten gefaltet (innen sichtbar).
  - Rückseite: F = Innenseite von R0, E4 = Rückseite der Klappe.
  Jede Ebene (A-F) hat EIN Bild in einer Ansicht; jeder Abschnitt zeigt den
  Teil des Bildes, der im gefalteten Zustand dort liegt (ohne Versatz).

Bilder: images/A.png ... F.png (jpg geht auch), sonst Dummybild.
Aufruf: python3 couvert.py [--dpi 150] [--debug] [--no-creases] [--blank]
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 210.0, 297.0
TH = math.atan2(W, H); c_, s_ = math.cos(TH), math.sin(TH)      # 35.26 Grad
HERE = os.path.dirname(os.path.abspath(__file__))
IMG_DIR, OUT_DIR = os.path.join(HERE, "images"), os.path.join(HERE, "out")
O = np.array([W / 2, H / 2])
a = (W / 2) / (2 * c_)            # halbe Breite R0  (64.3)
b = a * math.sqrt(2)              # halbe Länge R0   (90.9)
R_ = np.array([c_, -s_])          # "rechts" im Couvert (Blattkoordinaten)
D_ = np.array([s_, c_])           # "unten" im Couvert

def to_flat(p):
    d = np.asarray(p, float) - O
    return np.array([d @ R_, d @ D_])
def from_flat(x, y):
    return tuple(O + x * R_ + y * D_)

# ---------------------------------------------------------------- Geometrie
Q = W / 4
def corner(i, j): return from_flat(i, j)
# R0 in Blattkoordinaten: oben T, links R, unten B, rechts L
TTp, RRp, BBp, LLp = corner(a, -b), corner(-a, -b), corner(-a, b), corner(a, b)
# Kontrolle gegen Foto 2: T=(105,37) R=(0,111) B=(105,260) L=(210,186)
P_e2_top = (W * 0.375, 0.0); P_e4_bot = (W * 0.625, H); P_e3_bot = (Q, H)
P_e1_top = (W - Q, 0.0)
c1_l = from_flat(-a - 30, 0); c1_r = from_flat(a + 30, 0)
M_RB = tuple((np.array(RRp) + np.array(BBp)) / 2)        # Mitte Kante R'B' (c1 trifft)
D_t = (Q, 0.0); D_l = (0.0, Q * math.tan(TH))
yD = to_flat(D_t)[1]                                        # Dog-ear-Linie (y_flat)

def clip_halfplane(poly, fn):
    """Sutherland-Hodgman: behalte Punkte mit fn(p) >= 0."""
    out = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        fp, fq = fn(p), fn(q)
        if fp >= 0: out.append(p)
        if (fp >= 0) != (fq >= 0):
            t = fp / (fp - fq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out

R0 = [TTp, RRp, BBp, LLp]
A_poly = clip_halfplane(R0, lambda p: -to_flat(p)[1])
Chalf = clip_halfplane(R0, lambda p: to_flat(p)[1])

B1_poly = [(Q, 0), P_e2_top, TTp, RRp, D_l]
# C = genau die Fläche, die die geschlossene Klappe B1 auf Seite 2 abdeckt (Foto 2/3)
def uv2_to_sheet(u, v): return from_flat(a - u, b - v)
C_UV = [((a - to_flat(p)[0]), (-b - to_flat(p)[1])) for p in B1_poly]    # Klappe -> Ansicht Seite 2
C_poly = [uv2_to_sheet(*p) for p in C_UV]
D_poly = [(0, 0), D_t, D_l]
E_polys = {
    "E1": [P_e2_top, (W, 0), (W, LLp[1]), TTp],
    "E2": [LLp, BBp, P_e4_bot, (W, H)],
    "E3": [RRp, M_RB, (0.0, H / 2 + (W / 2) * math.tan(TH))],
    "E5": [(0.0, H / 2 + (W / 2) * math.tan(TH)), M_RB, BBp, P_e4_bot, (0, H)],
}
E_polys["E1"] = [P_e2_top, (W, 0), (W, LLp[1]), TTp]
# Foto-2-Ansicht ist x-gespiegelt zur Anleitung: B1/D oben links, E1 oben rechts.

# ---------------------------------------------------------------- Abbildungen
def M(rows):  return np.array(rows, float)
def flat_from_sheet():
    return M([[R_[0], R_[1], -O @ R_], [D_[0], D_[1], -O @ D_], [0, 0, 1]])
def compose(*ms):
    out = np.eye(3)
    for m in ms: out = m @ out
    return out
F2S = flat_from_sheet()
def refl_x(x0):  return M([[-1, 0, 2 * x0], [0, 1, 0], [0, 0, 1]])   # Spiegel an x=x0
def refl_y(y0):  return M([[1, 0, 0], [0, -1, 2 * y0], [0, 0, 1]])
def canvas(ax, bx, ay, by): return M([[ax, 0, bx], [0, ay, by], [0, 0, 1]])
V1 = canvas(1, a, 1, b)                 # Seite 1: (x+a, y+b)
V2 = canvas(-1, a, -1, b)               # Seite 2 (Rückansicht): (a-x, b-y)
V2flap = M([[-1, 0, a], [0, -1, -b], [0, 0, 1]])
V3 = M([[-1, 0, a], [0, 1, b], [0, 0, 1]])        # Rückansicht flach: (a-x, b+y)

PIECES = {   # name: (Ebene, Seite, Polygon im Blattsystem der jeweiligen Seite, Matrix flat->Ansicht)
    "A":  ("A", "f", A_poly, V1),
    "C":  ("B", "f", C_poly, V2),   # C zeigt das B-Bild (wie B1/B2)
    "B2": ("B", "f", Chalf, V2, C_poly),      # untere Hälfte minus C
    "B1": ("B", "f", B1_poly, V2flap),
    "D":  ("D", "f", D_poly, compose(refl_y(yD), V3)),
    "E1": ("E", "f", E_polys["E1"], compose(refl_x(a), V3)),
    "E2": ("E", "f", E_polys["E2"], compose(refl_y(b), V3)),
    "E3": ("E", "f", E_polys["E3"], compose(refl_x(-a), V3)),
    "E5": ("E", "f", E_polys["E5"], compose(refl_x(-a), V3)),
}
def mirror(poly): return [(W - x, y) for x, y in poly]
BACK = {"E4": ("E", "b", mirror(B1_poly), V3),
        "F":  ("F", "b", mirror(R0), V3)}

def apply(m, p):
    v = m @ np.array([p[0], p[1], 1.0]); return (v[0], v[1])

# Ansichts-Leinwand je Ebene (u0,v0,u1,v1) in mm
def uv_poly(name):
    layer, side, poly, mf = (PIECES.get(name) or BACK[name])
    pts = [(W - x, y) if side == "b" else (x, y) for x, y in poly]
    return [apply(mf @ F2S, p) for p in pts]
def bbox(polys):
    pts = [p for pl in polys for p in pl]
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
CANVAS = {
    "A": (0, 0, 2 * a, b), "B": (0, 0, 2 * a, b),
    "C": bbox([C_UV]),
    "D": bbox([uv_poly("D")]),
    "E": bbox([uv_poly(n) for n in ("E1", "E2", "E3", "E5", "E4")]),
    "F": (0, 0, 2 * a, 2 * b),
}
# B2 = untere Hälfte ohne C (Maske), liegt in Ansicht Seite 2

DUMMY_COL = {"A": (255, 200, 200), "B": (200, 220, 255), "C": (200, 255, 210),
             "D": (255, 240, 170), "E": (230, 200, 255), "F": (225, 225, 225)}
def font(sz):
    f = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    return ImageFont.truetype(f, sz) if os.path.exists(f) else ImageFont.load_default()

SLIT_R = 2.0           # Radius der Schlitz-Kreise in mm
FIT = {"E": "width"}   # "width": Bild füllt die Breite, oben/unten weiss; sonst: Fläche füllen

def layer_image(letter, s):
    u0, v0, u1, v1 = CANVAS[letter]
    w, h = max(8, round((u1 - u0) * s)), max(8, round((v1 - v0) * s))
    for ext in (".png", ".jpg", ".jpeg"):
        p = os.path.join(IMG_DIR, letter + ext)
        if os.path.exists(p):
            from PIL import ImageOps
            src = Image.open(p).convert("RGB")
            if FIT.get(letter) == "width":
                nh = round(src.height * w / src.width)
                src = src.resize((w, nh), Image.LANCZOS)
                out = Image.new("RGB", (w, h), "white")
                out.paste(src, (0, (h - nh) // 2))
                return np.asarray(out)
            return np.asarray(ImageOps.fit(src, (w, h)))
    if "--blank" in sys.argv:
        return np.full((h, w, 3), 255, np.uint8)
    im = Image.new("RGB", (w, h), DUMMY_COL[letter]); d = ImageDraw.Draw(im)
    st = 10 * s                      # Gitter alle 10 mm
    k = 0
    while k * st < max(w, h):
        d.line([(k * st, 0), (k * st, h)], fill=(160, 160, 160), width=1)
        d.line([(0, k * st), (w, k * st)], fill=(160, 160, 160), width=1); k += 1
    d.rectangle([0, 0, w - 1, h - 1], outline=(0, 0, 0), width=max(3, w // 90))
    m = min(w, h)
    d.polygon([(w / 2, 6), (w / 2 - m / 14, m / 7), (w / 2 + m / 14, m / 7)], fill=(200, 0, 0))
    d.text((w / 2, h / 2), letter, font=font(int(m * 0.4)), fill=(40, 40, 40), anchor="mm")
    return np.asarray(im)

def render_page(pieces, side, s, imgs):
    wp, hp = round(W * s), round(H * s)
    page = np.full((hp, wp, 3), 255, np.uint8)
    for name, (layer, sd, poly, mf, *extra) in pieces:
        mask = Image.new("L", (wp, hp), 0)
        ImageDraw.Draw(mask).polygon([(x * s, y * s) for x, y in poly], fill=255)
        for sub in extra:    # abzuziehende Polygone
            ImageDraw.Draw(mask).polygon([(x * s, y * s) for x, y in sub], fill=0)
        m = np.asarray(mask) > 0
        ys, xs = np.nonzero(m)
        if len(xs) == 0: continue
        px, py = (xs + 0.5) / s, (ys + 0.5) / s
        if sd == "b": px = W - px                 # Rückseite -> Koordinaten der Vorderseite
        M3 = mf @ F2S
        u = M3[0, 0] * px + M3[0, 1] * py + M3[0, 2]
        v = M3[1, 0] * px + M3[1, 1] * py + M3[1, 2]
        u0, v0, u1, v1 = CANVAS[layer]; img = imgs[layer]
        ix = np.clip(((u - u0) * s).astype(int), 0, img.shape[1] - 1)
        iy = np.clip(((v - v0) * s).astype(int), 0, img.shape[0] - 1)
        page[ys, xs] = img[iy, ix]
    return Image.fromarray(page)

def creases(back):
    lines = [(P_e1_top, RRp), (P_e2_top, LLp), (RRp, P_e4_bot), (LLp, P_e3_bot),
             (from_flat(-a - 60, 0), from_flat(a + 60, 0)), (D_t, D_l)]
    lines = [(p, q) for p, q in lines]
    if back: lines = [((W - p[0], p[1]), (W - q[0], q[1])) for p, q in lines]
    return lines

def preview(views, s, imgs, page_f, page_b, fname, cvs):
    """views: Liste (Stückname, Seite) in Zeichenreihenfolge; cvs=(u0,v0,u1,v1)."""
    u0, v0, u1, v1 = cvs
    wv, hv = round((u1 - u0) * s), round((v1 - v0) * s)
    out = np.full((hv, wv, 3), 235, np.uint8)
    uu, vv = np.meshgrid(u0 + (np.arange(wv) + .5) / s, v0 + (np.arange(hv) + .5) / s)
    for name, sd in views:
        layer, _, poly, mf, *extra = (PIECES.get(name) or BACK[name])
        inv = np.linalg.inv(mf @ F2S)
        px = inv[0, 0] * uu + inv[0, 1] * vv + inv[0, 2]
        py = inv[1, 0] * uu + inv[1, 1] * vv + inv[1, 2]
        mask = Image.new("L", page_f.size, 0)
        ImageDraw.Draw(mask).polygon([(x * s, y * s) for x, y in poly], fill=255)
        for sub in extra: ImageDraw.Draw(mask).polygon([(x * s, y * s) for x, y in sub], fill=0)
        mk = np.asarray(mask) > 0
        sx = (W - px if sd == "b" else px) * s; sy = py * s
        ok = (sx >= 0) & (sx < page_f.size[0]) & (sy >= 0) & (sy < page_f.size[1])
        ix, iy = np.clip(sx.astype(int), 0, page_f.size[0] - 1), np.clip(sy.astype(int), 0, page_f.size[1] - 1)
        ok &= mk[iy, ix]
        src = np.asarray(page_b if sd == "b" else page_f)
        out[ok] = src[iy[ok], ix[ok]]
    Image.fromarray(out).save(os.path.join(OUT_DIR, fname))

def main():
    dpi = int(sys.argv[sys.argv.index("--dpi") + 1]) if "--dpi" in sys.argv else 150
    s = dpi / 25.4
    os.makedirs(OUT_DIR, exist_ok=True)
    imgs = {L: layer_image(L, s) for L in "ABCDEF"}
    front = [(n, v) for n, v in PIECES.items()]
    pf = render_page(front, "f", s, imgs)
    pb = render_page([("F", BACK["F"]), ("E4", BACK["E4"])], "b", s, imgs)
    if "--no-creases" not in sys.argv:
        for pg, back in ((pf, False), (pb, True)):
            d = ImageDraw.Draw(pg)
            for p, q in creases(back):
                d.line([(p[0] * s, p[1] * s), (q[0] * s, q[1] * s)], fill=(90, 90, 90), width=1)
    # Einsteckschlitz fuer die Klappenspitze D: Kreise an beiden Enden der geraden
    # Kante des C-Trapezes (Kante zu B2); Schnitt zwischen den Kreisen.
    d = ImageDraw.Draw(pf)
    for ex, ey in (C_poly[4], C_poly[0]):
        for r, wd, col in ((SLIT_R + 0.35, 0.9, (255, 255, 255)), (SLIT_R, 0.35, (0, 0, 0))):
            d.ellipse([(ex - r) * s, (ey - r) * s, (ex + r) * s, (ey + r) * s], outline=col, width=max(1, round(wd * s)))
    if "--debug" in sys.argv:
        d = ImageDraw.Draw(pf)
        for n, v in front:
            poly = v[2]; d.polygon([(x * s, y * s) for x, y in poly], outline=(0, 0, 0))
            d.text((sum(p[0] for p in poly) / len(poly) * s, sum(p[1] for p in poly) / len(poly) * s), n, font=font(int(7 * s)), fill=(255, 0, 0), anchor="mm")
    pf.save(os.path.join(OUT_DIR, "vorderseite.png")); pb.save(os.path.join(OUT_DIR, "rueckseite.png"))
    pf.save(os.path.join(OUT_DIR, "couvert.pdf"), save_all=True, append_images=[pb], resolution=dpi)
    # Vorschau des gefalteten Couverts (aus den gedruckten Seiten zurückgerechnet)
    pf0 = render_page(front, "f", s, imgs); pb0 = render_page([("F", BACK["F"]), ("E4", BACK["E4"])], "b", s, imgs)
    full = (0, 0, 2 * a, b)
    preview([("A", "f")], s, imgs, pf0, pb0, "vorschau_seite1_A.png", full)
    preview([("C", "f"), ("B2", "f"), ("B1", "f")], s, imgs, pf0, pb0, "vorschau_seite2_zu.png", full)
    preview([("C", "f"), ("B2", "f")], s, imgs, pf0, pb0, "vorschau_seite2_Klappe_offen.png", (0, -b, 2 * a, b))
    preview([("F", "b"), ("E1", "f"), ("E2", "f"), ("E3", "f"), ("E5", "f"), ("E4", "b"), ("D", "f")], s, imgs, pf0, pb0, "vorschau_innen.png", (0, -b, 2 * a, 2 * b))
    print("theta=%.2f a=%.1f b=%.1f -> %s" % (math.degrees(TH), a, b, OUT_DIR))

if __name__ == "__main__":
    main()
