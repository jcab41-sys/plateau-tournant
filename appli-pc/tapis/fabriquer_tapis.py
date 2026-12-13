"""Tapis de scan à imprimer (A4, 100 %) : disque de 194 mm couvert de taches au hasard.
Il tourne avec l'objet et donne des milliers de points de repère à l'appli."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

DPI = 300
MM = DPI / 25.4
W, H = round(210 * MM), round(297 * MM)
R = 97 * MM                       # rayon : disque de 194 mm (marges des imprimantes)
cx, cy = W / 2, H / 2 + 8 * MM
rng = np.random.default_rng(2026)

img = Image.new("L", (W, H), 255)
d = ImageDraw.Draw(img)
# taches de toutes tailles (de 1 à 9 mm), noires et grises, jamais répétées
for taille, nb in ((9, 260), (5, 900), (2.8, 2600), (1.4, 7000)):
    for _ in range(nb):
        a, r = rng.uniform(0, 2 * np.pi), R * np.sqrt(rng.uniform(0, 1))
        x, y = cx + r * np.cos(a), cy + r * np.sin(a)
        rx, ry = taille * MM * rng.uniform(0.4, 1.0) / 2, taille * MM * rng.uniform(0.4, 1.0) / 2
        g = int(rng.choice([0, 0, 0, 90, 160]))
        if rng.random() < 0.7:
            d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=g)
        else:
            d.polygon([(x + rx * np.cos(t), y + ry * np.sin(t)) for t in np.sort(rng.uniform(0, 2 * np.pi, 3))], fill=g)
# tout ce qui dépasse du disque est effacé
y, x = np.mgrid[0:H, 0:W]
a = np.array(img)
a[(x - cx) ** 2 + (y - cy) ** 2 > R ** 2] = 255
img = Image.fromarray(a)
d = ImageDraw.Draw(img)
d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=0, width=3)            # trait de découpe
d.ellipse([cx - 4 * MM, cy - 4 * MM, cx + 4 * MM, cy + 4 * MM], fill=255, outline=0, width=4)  # centre
d.line([cx - 3 * MM, cy, cx + 3 * MM, cy], fill=0, width=3)
d.line([cx, cy - 3 * MM, cx, cy + 3 * MM], fill=0, width=3)
# règle de contrôle de 100 mm
x0, yb = (W - 100 * MM) / 2, 22 * MM
d.line([x0, yb, x0 + 100 * MM, yb], fill=0, width=4)
for k in range(11):
    h = 4 * MM if k % 5 == 0 else 2 * MM
    d.line([x0 + k * 10 * MM, yb - h, x0 + k * 10 * MM, yb], fill=0, width=3)
try:
    f = ImageFont.truetype("DejaVuSans.ttf", round(4 * MM))
except OSError:
    f = ImageFont.load_default()
d.text((W / 2, yb + 3 * MM), "Imprimer à 100 % (taille réelle) : cette règle doit mesurer 100 mm",
       fill=0, font=f, anchor="ma")
d.text((W / 2, H - 14 * MM), "Tapis de scan - découper le disque, le poser sur le plateau, objet au centre",
       fill=0, font=f, anchor="ma")
img.convert("RGB").save("tapis_de_scan_A4.pdf", resolution=DPI)
img.resize((W // 4, H // 4)).save("apercu_tapis.png")
