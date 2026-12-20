# meinCouvert

`python3 couvert.py [--dpi 150] [--debug] [--no-creases]` erzeugt in `out/`:

- `couvert.pdf` – Seite 1 Vorderseite, Seite 2 Rückseite (Duplex: **an der langen Kante wenden**)
- `vorschau_seite1_A.png`, `vorschau_seite2_zu.png`, `vorschau_seite2_Klappe_offen.png`, `vorschau_innen.png` –
  aus den gedruckten Seiten zurückgerechnete Ansichten des gefalteten Couverts (Kontrolle, dass die Teile einer Ebene zusammenpassen)

Bilder: `images/A.png` … `F.png` (oder .jpg); fehlt eins, wird ein Dummybild verwendet.

Falzmodell und Ansichten je Ebene stehen im Kopf von `couvert.py`
(Falze im Winkel 35,26° = A4-Diagonale; A = Seite 1, B1+B2 = Seite 2 mit Klappe, C unter der Klappe,
E = Seitenstreifen innen, F = Innenseite, E4 = Klappenrückseite, D = umgeschlagene Klappenspitze).

## Web-App (docs/index.html)

Mobile Web-App: pro Ebene (A, B, E, F) Foto, PDF, Thema, Text oder leer wählen und direkt im Browser ein A4-Duplex-PDF erzeugen. Alles läuft lokal, nichts wird hochgeladen. Veröffentlicht via GitHub Pages (Ordner `docs/`).
