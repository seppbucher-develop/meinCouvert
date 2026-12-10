#!/usr/bin/env python3
"""Couvert-Druckvorlage: A4 -> Briefumschlag.

Erzeugt eine 2-seitige A4-PDF (Seite 1 = Vorderseite, Seite 2 = Rückseite,
Duplex: "Wenden an der kurzen Kante") plus PNG-Vorschauen.

Je Ebene (A-F) wird ein Bild (images/A.png ... F.png) verwendet. Fehlt es,
wird ein Dummybild erzeugt. Jedes Bild wird um 45° bzw. 225° gedreht und
auf die Polygone seiner Abschnitte (A, B1, B2, ..., E1-E5, F) zugeschnitten.

Koordinaten der Abschnitte: mm, Ursprung oben links, so wie die Seite auf den
Fotos (aufrecht) betrachtet wird. Werte sind aus den Fotos geschätzt ->
in REGIONS nachjustieren (Python-Liste von (x,y)-Punkten).

Aufruf:  python3 couvert.py [--debug] [--dpi 150]
"""
import os, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H = 210.0, 297.0
HERE = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(HERE, "images")
OUT_DIR = os.path.join(HERE, "out")

# Bildrotation je Ebene (Grad, gegen den Uhrzeigersinn aus Sicht des Betrachters)
ROT = {"A": 45, "B": 225, "C": 225, "D": 225, "E": 45, "F": 45}

# Optionaler Versatz des Bildes je Abschnitt (mm), um Teile einer Ebene
# an den Falzkanten bündig zu bekommen.
OFFSET = {}  # z.B. {"E5": (3.0, -2.0)}

DUMMY_COL = {"A": (255, 200, 200), "B": (200, 220, 255), "C": (200, 255, 210),
             "D": (255, 240, 170), "E": (230, 200, 255), "F": (225, 225, 225)}

def px(pts, x0, x1, y0, y1):
    return [((x - x0) / (x1 - x0) * W, (y - y0) / (y1 - y0) * H) for x, y in pts]

# --- Vorderseite (Foto 2, Pixel -> mm) ---
_front = {
 "D":  [(205,125),(410,128),(190,240)],
 "B1": [(190,240),(640,125),(765,300),(135,595)],
 "A":  [(150,650),(780,335),(1010,705),(470,1090)],
 "E1": [(670,135),(1315,245),(1345,1110),(1010,720),(780,335)],
 "E3": [(125,690),(500,1340),(125,1330)],
 "E5": [(125,1340),(545,1385),(805,1810),(80,1815)],
 "B2": [(460,1125),(1095,770),(1370,1175),(730,1130)],
 "C":  [(735,1115),(1370,1175),(880,1690),(720,1580)],
 "E2": [(1350,1265),(1340,1810),(785,1710),(1010,1470)],
}
# --- Rückseite (Foto 1, Pixel -> mm), aufrecht betrachtet ---
_back_E4 = [(1030,195),(1480,180),(1475,830),(1290,885)]

def build():
    front = [(k, "ABCDEF"[["A","B","C","D","E","F"].index(k[0])], px(v,105,1340,115,1820))
             for k, v in _front.items()]
    back = [("F", "F", [(0,0),(W,0),(W,H),(0,H)]),
            ("E4", "E", px(_back_E4,175,1490,45,1985))]
    back = [(n, (l if len(n) > 1 or n != "F" else "F"), p) for n, l, p in
            [("F", "F", back[0][2]), ("E4", "E", back[1][2])]]
    return front, back

def font(sz):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()

def layer_image(letter, size):
    p = os.path.join(IMG_DIR, letter + ".png")
    if not os.path.exists(p):
        p = p[:-4] + ".jpg"
    if os.path.exists(p):
        return ImageOps.fit(Image.open(p).convert("RGB"), (size, size))
    im = Image.new("RGB", (size, size), DUMMY_COL[letter])
    d = ImageDraw.Draw(im)
    step = size // 20
    for i in range(0, size, step):
        c = (150, 150, 150)
        d.line([(i, 0), (i, size)], fill=c, width=2)
        d.line([(0, i), (size, i)], fill=c, width=2)
    d.rectangle([0, 0, size - 1, size - 1], outline=(0, 0, 0), width=8)
    d.polygon([(size//2, 0), (size//2 - size//30, size//12), (size//2 + size//30, size//12)], fill=(200, 0, 0))  # "oben"
    f = font(size // 6)
    d.text((size // 2, size // 2), letter, font=f, fill=(40, 40, 40), anchor="mm")
    return im

def render_side(regions, dpi, debug):
    s = dpi / 25.4
    wp, hp = round(W * s), round(H * s)
    page = Image.new("RGB", (wp, hp), "white")
    diag = int(math.hypot(wp, hp) * 1.05)
    cache = {}
    for name, letter, poly in regions:
        if letter not in cache:  # Bild gedreht, um Blattmitte, deckt die ganze Seite
            im = layer_image(letter, diag)
            im = im.rotate(ROT[letter], expand=False, resample=Image.BICUBIC, fillcolor=(255,255,255))
            cache[letter] = im
        im = cache[letter]
        dx, dy = OFFSET.get(name, (0, 0))
        left = (diag - wp) // 2 - round(dx * s)
        top = (diag - hp) // 2 - round(dy * s)
        crop = im.crop((left, top, left + wp, top + hp))
        mask = Image.new("L", (wp, hp), 0)
        ImageDraw.Draw(mask).polygon([(x * s, y * s) for x, y in poly], fill=255)
        page.paste(crop, (0, 0), mask)
        d = ImageDraw.Draw(page)
        d.polygon([(x * s, y * s) for x, y in poly], outline=(0, 0, 0) if debug else None)
        if debug:
            cx = sum(x for x, _ in poly) / len(poly) * s
            cy = sum(y for _, y in poly) / len(poly) * s
            d.text((cx, cy), name, font=font(int(6 * s)), fill=(255, 0, 0), anchor="mm")
    return page

def main():
    dpi = 150
    if "--dpi" in sys.argv:
        dpi = int(sys.argv[sys.argv.index("--dpi") + 1])
    debug = "--debug" in sys.argv
    os.makedirs(OUT_DIR, exist_ok=True)
    front, back = build()
    pf = render_side(front, dpi, debug)
    pb = render_side(back, dpi, debug)
    pf.save(os.path.join(OUT_DIR, "vorderseite.png"))
    pb.save(os.path.join(OUT_DIR, "rueckseite.png"))
    pf.save(os.path.join(OUT_DIR, "couvert.pdf"), save_all=True, append_images=[pb],
            resolution=dpi)
    print("geschrieben nach", OUT_DIR)

if __name__ == "__main__":
    main()
