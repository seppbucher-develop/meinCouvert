# meinCouvert

`python3 couvert.py` erzeugt `out/couvert.pdf` (Seite 1 Vorderseite, Seite 2 Rückseite, Duplex: kurze Kante wenden).

- Bilder `images/A.png` … `F.png` ablegen; fehlt eins, wird ein Dummybild verwendet.
- Optionen: `--debug` (Umrisse/Namen), `--no-creases` (Falzlinien aus), `--user45` (45° statt exakt 35,26°), `--dpi N`.
- Geometrie: Falze verlaufen parallel/senkrecht zur A4-Diagonale (35,26°); siehe Kommentar in `couvert.py`.
