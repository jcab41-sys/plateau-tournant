# Guide de montage de l'électronique du plateau tournant
# Une page A4 paysage par étape : dessin, fils à poser, attention, test.
# Génère schema/guide_montage_electronique.pdf  (python3 guide_montage.py)
import os, subprocess, textwrap
from pypdf import PdfWriter

W, H = 1188, 840
DOSSIER = "/tmp/guide_pt"
os.makedirs(DOSSIER, exist_ok=True)
COUL = {"rouge": "#d62728", "noir": "#111", "orange": "#ff8c00", "bleu": "#1f77b4", "vert": "#2ca02c",
        "jaune": "#c9b300", "violet": "#9467bd", "marron": "#8c564b", "rose": "#e377c2", "gris": "#7f7f7f",
        "cyan": "#17becf", "blanc": "#bbbbbb"}
NB_ETAPES = 10


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Page:
    def __init__(self, num, titre):
        self.num, self.titre, self.o, self.pins = num, titre, [], {}
        self.o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 {W} {H}">')
        self.o.append(f'<rect width="{W}" height="{H}" fill="#fbfaf7"/>')
        self.o.append(f'<rect width="{W}" height="58" fill="#1f3b5c"/>')
        lab = f"ÉTAPE {num} : {titre}" if num > 0 else titre
        self.t(24, 38, lab, 24, "#fff", b=True)
        self.t(W - 24, 38, f"Plateau tournant – montage électronique   {num + 1}/{NB_ETAPES + 1}", 12, "#cfd8e6", "end")

    def t(self, x, y, s, sz=14, c="#222", anc="start", b=False, it=False):
        self.o.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans" font-size="{sz}" fill="{c}" text-anchor="{anc}"'
                      f'{" font-weight=" + chr(34) + "bold" + chr(34) if b else ""}{" font-style=" + chr(34) + "italic" + chr(34) if it else ""}>{esc(s)}</text>')

    def raw(self, s):
        self.o.append(s)

    # composant : boîte + broches nommées sur un côté (g = gauche, d = droite, h = haut, b = bas)
    def comp(self, nom, x, y, w, h, fill, titre, sous="", broches=(), cote="d", pas=30, dep=None, tc="#fff", boite=True):
        if boite:
            self.raw(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fill}" stroke="#222" stroke-width="1.5"/>')
            self.t(x + w / 2, y + 24, titre, 15, tc, "middle", True)
            if sous:
                self.t(x + w / 2, y + 42, sous, 11, tc, "middle")
        d = dep if dep is not None else (y + 70 if cote in "gd" else x + 30)
        for i, b in enumerate(broches):
            if cote in "gd":
                px, py = (x + w if cote == "d" else x), d + i * pas
                self.raw(f'<circle cx="{px}" cy="{py}" r="4.5" fill="#e6e6e6" stroke="#222"/>')
                self.t(px - 9 if cote == "d" else px + 9, py + 5, b, 12, tc, "end" if cote == "d" else "start")
            else:
                px, py = d + i * pas, (y if cote == "h" else y + h)
                self.raw(f'<circle cx="{px}" cy="{py}" r="4.5" fill="#e6e6e6" stroke="#222"/>')
                self.t(px, py + (18 if cote == "h" else -10), b, 11, tc, "middle")
            self.pins[f"{nom}.{b}"] = (px, py)

    def fil(self, pts, c, w=4, txt=None):
        pts = [self.pins[p] if isinstance(p, str) else p for p in pts]
        d = "M" + " L".join(f"{x},{y}" for x, y in pts)
        self.raw(f'<path d="{d}" fill="none" stroke="{COUL[c]}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>')
        for x, y in (pts[0], pts[-1]):
            self.raw(f'<circle cx="{x}" cy="{y}" r="5" fill="{COUL[c]}"/>')
        if txt:
            (x1, y1), (x2, y2) = pts[len(pts) // 2 - 1], pts[len(pts) // 2]
            self.raw(f'<rect x="{(x1 + x2) / 2 - 24}" y="{(y1 + y2) / 2 - 10}" width="48" height="18" rx="4" fill="#fff" stroke="{COUL[c]}"/>')
            self.t((x1 + x2) / 2, (y1 + y2) / 2 + 4, txt, 11, "#222", "middle", True)

    def deja(self, x, y, w, h, txt):
        # composant déjà monté (grisé)
        self.raw(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#e4e4e4" stroke="#aaa" stroke-dasharray="6 4"/>')
        self.t(x + w / 2, y + h / 2 + 5, txt, 12, "#888", "middle", it=True)

    def bloc(self, y, titre, lignes, coul, puce="•", largeur=44):
        x = 800
        self.raw(f'<rect x="{x - 14}" y="{y - 24}" width="{W - x}" height="4" fill="{coul}"/>')
        self.t(x, y, titre, 16, coul, b=True)
        y += 26
        for k, l in enumerate(lignes):
            p = f"{k + 1}." if puce == "n" else puce
            for j, ligne in enumerate(textwrap.wrap(l, largeur)):
                if j == 0:
                    self.t(x, y, p, 13, coul, b=True)
                self.t(x + 24, y, ligne, 13, "#222")
                y += 18
            y += 5
        return y + 26

    def fin(self, relier, attention, test):
        y = 100
        y = self.bloc(y, "À RELIER", relier, "#1f3b5c", "n")
        if attention:
            y = self.bloc(y, "ATTENTION", attention, "#c0392b", "!")
        self.bloc(y, "TEST AVANT DE CONTINUER", test, "#1e8449", "✓")
        self.raw("</svg>")
        f = f"{DOSSIER}/etape_{self.num:02d}"
        open(f + ".svg", "w").write("\n".join(self.o))
        subprocess.run(["rsvg-convert", "-f", "pdf", "-o", f + ".pdf", f + ".svg"], check=True)
        subprocess.run(["rsvg-convert", "-w", "1600", "-o", f + ".png", f + ".svg"], check=True)


def esp(p, x=380, y=150, actives=()):
    G = ["5V", "GND", "3V3", "4", "3", "2", "1", "0"]
    D = ["5", "6", "7", "8", "9", "10", "20", "21"]
    p.comp("E", x, y, 170, 330, "#1f3b5c", "ESP32-C3", "SuperMini, vue de dessus", G, "g", 32)
    p.comp("E", x, y, 170, 330, "#1f3b5c", "ESP32-C3", "SuperMini, vue de dessus", D, "d", 32, boite=False)
    p.raw(f'<rect x="{x + 69}" y="{y + 312}" width="32" height="16" rx="3" fill="#aaa"/>')
    p.t(x + 85, y + 350, "USB-C", 11, "#555", "middle")


def tag(p, pin, lab, cote="g", long=50):
    x, y = p.pins[pin]
    col = {"5V": COUL["rouge"], "GND": COUL["noir"], "3V3": COUL["orange"]}[lab]
    x2 = x - long if cote == "g" else x + long
    p.raw(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y}" stroke="{col}" stroke-width="4"/>')
    rx = x2 - 38 if cote == "g" else x2
    p.raw(f'<rect x="{rx}" y="{y - 11}" width="38" height="22" rx="4" fill="{col}"/>')
    p.t(rx + 19, y + 5, lab, 11, "#fff", "middle", True)


# ======================================================================= 0 : sommaire
p = Page(0, "Plateau tournant – montage de l'électronique pas à pas")
lignes = [
    "1. Accu 18650 et chargeur TP4056",
    "2. Interrupteur MARCHE et MT3608 réglé à 5,0 V",
    "3. Premier envoi du programme dans l'ESP32-C3",
    "4. Alimentation de l'ESP32-C3",
    "5. Écran TFT 1,8\"",
    "6. Touche TTP223",
    "7. Potentiomètre (bouton RÉGLAGE)",
    "8. Carte ULN2003 et moteur 28BYJ-48",
    "9. Mesure de l'accu (facultatif)",
    "10. Rangement, fermeture et premier essai complet",
]
p.t(40, 110, "Les étapes", 18, "#1f3b5c", b=True)
for i, l in enumerate(lignes):
    p.t(50, 145 + i * 30, l, 15)
p.t(40, 470, "Matériel", 18, "#1f3b5c", b=True)
mat = ["ESP32-C3 SuperMini", "Écran TFT 1,8\" 128x160 (ST7735)", "Touche TTP223", "Potentiomètre B10K",
       "Carte ULN2003 + moteur 28BYJ-48 (5 V)", "Accu 18650 + 2 contacts (plat et à ressort)", "TP4056 USB-C, MT3608",
       "Interrupteur à bascule", "2 résistances 100 kΩ (facultatif)", "Fils Dupont ou fil souple 0,25 mm²"]
for i, l in enumerate(mat):
    p.t(50, 505 + i * 26, "• " + l, 14)
p.t(620, 110, "Les règles de tout le guide", 18, "#1f3b5c", b=True)
regles = [
    "Chaque page ne montre que les fils de l'étape. Ce qui est déjà monté est grisé.",
    "Couleurs : rouge = 5 V, orange = 3,3 V, noir = GND (masse). Les autres couleurs sont des signaux.",
    "Tous les GND sont reliés ensemble : c'est la masse commune.",
    "Toujours mettre l'interrupteur sur ARRÊT pendant que tu câbles.",
    "Ne jamais brancher l'USB de l'ESP32 avec l'interrupteur sur MARCHE.",
    "Fais le test de chaque étape avant de passer à la suivante : une panne est bien plus facile à trouver tout de suite.",
    "Les noms des broches sont écrits sur les cartes : fie-toi aux noms, pas à leur ordre, il change selon les fabricants.",
    "Le schéma complet est dans schema/cablage.png.",
]
y = 145
for r in regles:
    for j, l in enumerate(textwrap.wrap(r, 62)):
        p.t(630, y, ("• " if j == 0 else "  ") + l, 14)
        y += 21
    y += 8
p.raw("</svg>")
open(f"{DOSSIER}/etape_00.svg", "w").write("\n".join(p.o))
subprocess.run(["rsvg-convert", "-f", "pdf", "-o", f"{DOSSIER}/etape_00.pdf", f"{DOSSIER}/etape_00.svg"], check=True)
subprocess.run(["rsvg-convert", "-w", "1600", "-o", f"{DOSSIER}/etape_00.png", f"{DOSSIER}/etape_00.svg"], check=True)

# ======================================================================= 1 : accu + TP4056
p = Page(1, "Accu 18650 et chargeur TP4056")
p.raw('<rect x="60" y="200" width="250" height="70" rx="12" fill="#3a7d44" stroke="#222" stroke-width="1.5"/>')
p.raw('<rect x="310" y="222" width="12" height="26" rx="3" fill="#3a7d44" stroke="#222"/>')
p.t(185, 232, "Accu 18650", 16, "#fff", "middle", True); p.t(185, 252, "dans son logement (trappe)", 11, "#fff", "middle")
p.t(330, 214, "+", 22, COUL["rouge"], "middle", True); p.t(48, 214, "−", 26, "#111", "middle", True)
p.pins["A.+"] = (322, 235); p.pins["A.-"] = (60, 235)
p.comp("T", 450, 330, 220, 180, "#14365e", "TP4056", "prise USB-C vers la face avant", ["B+", "B-"], "g", 40)
p.comp("T", 450, 330, 220, 180, "#14365e", "TP4056", "", ["OUT+", "OUT-"], "d", 40, boite=False)
p.fil(["A.+", (380, 235), (380, 400), "T.B+"], "rouge", txt="+")
p.fil(["A.-", (30, 235), (30, 440), "T.B-"], "noir", txt="−")
p.raw('<rect x="530" y="502" width="60" height="16" rx="3" fill="#aaa"/>'); p.t(560, 545, "USB-C (charge)", 12, "#555", "middle")
p.t(560, 300, "OUT+ / OUT− : à l'étape 2", 13, "#888", "middle")
p.t(60, 640, "Contact PLAT côté + de l'accu, contact à RESSORT côté −.", 14, "#333", b=True)
p.fin(
    ["Souder un fil rouge sur le contact plat, puis le glisser dans la fente du logement côté +.",
     "Souder un fil noir sur le contact à ressort, puis le glisser dans la fente côté −.",
     "Fil rouge (+ accu) → B+ du TP4056.",
     "Fil noir (− accu) → B− du TP4056.",
     "Poser le TP4056 dans son emplacement du fond, prise USB-C vers l'avant."],
    ["Ne jamais inverser B+ et B− : le TP4056 grille aussitôt.",
     "Le + de l'accu est le côté avec le téton.",
     "Ne pas souder directement sur l'accu : la chaleur l'abîme. On soude sur les contacts."],
    ["Multimètre entre B+ et B− : entre 3,0 et 4,2 V, positif.",
     "Brancher un chargeur USB-C : sur la plupart des modules, une LED rouge s'allume pendant la charge et devient bleue ou verte quand c'est fini."])

# ======================================================================= 2 : interrupteur + MT3608
p = Page(2, "Interrupteur MARCHE et MT3608 réglé à 5,0 V")
p.deja(60, 330, 200, 140, "TP4056 (étape 1)")
p.pins["T.OUT+"] = (260, 370); p.pins["T.OUT-"] = (260, 430)
for k in ("OUT+", "OUT-"):
    x, y = p.pins["T." + k]; p.raw(f'<circle cx="{x}" cy="{y}" r="4.5" fill="#e6e6e6" stroke="#222"/>'); p.t(x - 9, y + 5, k, 12, "#666", "end")
p.raw('<rect x="330" y="190" width="90" height="110" rx="8" fill="#333" stroke="#222"/>')
p.t(375, 230, "MARCHE", 13, "#fff", "middle", True); p.t(375, 250, "interrupteur", 11, "#ddd", "middle"); p.t(375, 266, "à bascule", 11, "#ddd", "middle")
p.pins["I.1"] = (350, 300); p.pins["I.2"] = (400, 300)
for k in ("I.1", "I.2"):
    x, y = p.pins[k]; p.raw(f'<rect x="{x - 5}" y="{y}" width="10" height="16" fill="#c0a060" stroke="#222"/>'); p.pins[k] = (x, y + 16)
p.t(350, 335, "patte 1", 11, "#444", "middle"); p.t(400, 335, "patte 2", 11, "#444", "middle")
p.comp("M", 500, 330, 220, 170, "#5c2a1f", "MT3608", "survolteur 3,7 V → 5 V", ["VIN+", "VIN-"], "g", 60)
p.comp("M", 500, 330, 220, 170, "#5c2a1f", "MT3608", "", ["VOUT+", "VOUT-"], "d", 60, boite=False)
p.raw('<rect x="590" y="455" width="40" height="22" rx="3" fill="#1d4fa0" stroke="#222"/>'); p.t(610, 492, "vis de réglage", 11, "#fff", "middle")
p.fil(["T.OUT+", (300, 370), (300, 350), (350, 350), "I.1"], "rouge")
p.fil(["I.2", (400, 360), (460, 360), (460, 400), "M.VIN+"], "rouge")
p.fil(["T.OUT-", (300, 430), (300, 520), (470, 520), (470, 460), "M.VIN-"], "noir")
p.raw('<rect x="800" y="0" width="0" height="0"/>')
p.raw('<circle cx="640" cy="640" r="60" fill="#f1c40f" stroke="#222" stroke-width="2"/>'); p.t(640, 636, "Multimètre", 13, "#222", "middle", True); p.t(640, 656, "V continu", 12, "#222", "middle")
p.fil(["M.VOUT+", (760, 400), (760, 600), (690, 610)], "rouge", 2.5); p.fil(["M.VOUT-", (745, 460), (745, 640), (700, 650)], "noir", 2.5)
p.t(60, 120, "VOUT+ et VOUT− : rien d'autre ne doit y être branché pendant le réglage.", 14, "#333", b=True)
p.fin(
    ["OUT+ du TP4056 → patte 1 de l'interrupteur (fil rouge).",
     "Patte 2 de l'interrupteur → VIN+ du MT3608 (fil rouge).",
     "OUT− du TP4056 → VIN− du MT3608 (fil noir).",
     "Monter l'interrupteur dans la façade (découpe MARCHE), « I » vers le haut.",
     "Interrupteur sur MARCHE, multimètre sur VOUT+ / VOUT−, tourner la vis du MT3608 jusqu'à lire 5,0 V."],
    ["Ne branche RIEN sur la sortie du MT3608 avant de l'avoir réglé : à la livraison il peut sortir 12 V ou plus, ce qui grille l'ESP32.",
     "La vis fait souvent 10 à 20 tours avant que la tension bouge : c'est normal.",
     "Ne prends pas B+ / B− pour alimenter le MT3608 : sinon l'interrupteur ne coupe rien."],
    ["Interrupteur sur MARCHE : le multimètre lit entre 4,95 et 5,05 V.",
     "Interrupteur sur ARRÊT : 0 V.",
     "Remettre l'interrupteur sur ARRÊT avant l'étape suivante."])

# ======================================================================= 3 : premier flash
p = Page(3, "Premier envoi du programme dans l'ESP32-C3")
esp(p, 400, 170)
p.raw('<rect x="470" y="505" width="30" height="40" rx="5" fill="#555"/>')
p.raw('<path d="M485,545 L485,700 L320,700" fill="none" stroke="#555" stroke-width="8"/>'); p.t(495, 630, "câble USB-C", 12, "#555")
p.raw('<rect x="120" y="650" width="200" height="100" rx="8" fill="#ccd" stroke="#222"/>'); p.t(220, 705, "PC (Arduino IDE)", 14, "#222", "middle", True)
p.t(60, 120, "L'ESP32 n'est relié à rien d'autre pour cette étape.", 14, "#333", b=True)
p.fin(
    ["Arduino IDE : installer les bibliothèques « Adafruit ST7735 and ST7789 Library », « Adafruit GFX Library », « U8g2_for_Adafruit_GFX » et « NimBLE-Arduino ».",
     "Carte : « ESP32C3 Dev Module ». Outils : USB CDC On Boot = Enabled, Partition Scheme = Minimal SPIFFS (1.9MB APP with OTA).",
     "Ouvrir firmware/PlateauTournant/PlateauTournant.ino et cliquer sur Téléverser.",
     "Si le port n'apparaît pas : garder BOOT appuyé, appuyer sur RESET, relâcher BOOT, puis recommencer."],
    ["Le réglage « Partition Scheme » est indispensable : sans lui le programme est trop gros.",
     "Par la suite, les mises à jour arrivent toutes seules par le Wi-Fi. Le câble ne sert que cette première fois."],
    ["Sur le téléphone, le Wi-Fi « PlateauTournant » apparaît (environ 15 s après le démarrage).",
     "Le Bluetooth du téléphone voit « Plateau Photo ».",
     "Débrancher le câble USB avant l'étape suivante."])

# ======================================================================= 4 : alimentation ESP32
p = Page(4, "Alimentation de l'ESP32-C3")
esp(p, 470, 150)
p.deja(60, 560, 230, 120, "MT3608 réglé à 5 V (étape 2)")
p.pins["M.VOUT+"] = (290, 600); p.pins["M.VOUT-"] = (290, 640)
for k in ("VOUT+", "VOUT-"):
    x, y = p.pins["M." + k]; p.raw(f'<circle cx="{x}" cy="{y}" r="4.5" fill="#e6e6e6" stroke="#222"/>'); p.t(x - 9, y + 5, k, 12, "#666", "end")
p.fil(["M.VOUT+", (380, 600), (380, p.pins["E.5V"][1]), "E.5V"], "rouge", txt="5V")
p.fil(["M.VOUT-", (400, 640), (400, p.pins["E.GND"][1]), "E.GND"], "noir", txt="GND")
p.t(60, 120, "À partir d'ici, le 5 V et le GND de l'ESP32 servent de départ pour les autres cartes.", 14, "#333", b=True)
p.t(60, 145, "Le plus simple : un petit bornier ou deux WAGO « 5V » et « GND » à côté de l'ESP32.", 14, "#333")
p.fin(
    ["VOUT+ du MT3608 → broche 5V de l'ESP32 (fil rouge).",
     "VOUT− du MT3608 → broche G (GND) de l'ESP32 (fil noir).",
     "Poser l'ESP32 dans son emplacement du fond, prise USB-C vers l'arrière (trou du socle)."],
    ["5V et pas 3.3 : le 3.3 de l'ESP32 est une sortie, jamais une entrée.",
     "Vérifier encore une fois les 5,0 V au multimètre avant de brancher."],
    ["Interrupteur sur MARCHE : la LED de l'ESP32 s'allume et le Wi-Fi « PlateauTournant » réapparaît, cette fois sur l'accu.",
     "Multimètre entre 3.3 et G : environ 3,3 V."])

# ======================================================================= 5 : écran
p = Page(5, "Écran TFT 1,8\"")
esp(p, 420, 150)
p.comp("S", 40, 120, 220, 330, "#2a6fb5", "Écran TFT 1,8\"", "vu de dos, côté broches", ["GND", "VCC", "SCL", "SDA", "RES", "DC", "CS", "BL"], "d", 32, dep=190)
p.fil(["S.GND", (320, p.pins["S.GND"][1]), (320, p.pins["E.GND"][1]), "E.GND"], "noir")
p.fil(["S.VCC", (300, p.pins["S.VCC"][1]), (300, p.pins["E.3V3"][1]), "E.3V3"], "orange")
p.fil(["S.BL", (292, p.pins["S.BL"][1]), (292, p.pins["S.VCC"][1])], "orange", 3)
p.fil(["S.SCL", (340, p.pins["S.SCL"][1]), (340, p.pins["E.4"][1]), "E.4"], "marron")
p.fil(["S.RES", (360, p.pins["S.RES"][1]), (360, p.pins["E.2"][1]), "E.2"], "rose")
p.fil(["S.SDA", (266, p.pins["S.SDA"][1]), (266, 500), (650, 500), (650, p.pins["E.6"][1]), "E.6"], "violet")
p.fil(["S.CS", (282, p.pins["S.CS"][1]), (282, 530), (665, 530), (665, p.pins["E.7"][1]), "E.7"], "cyan")
p.fil(["S.DC", (274, p.pins["S.DC"][1]), (274, 515), (680, 515), (680, p.pins["E.8"][1]), "E.8"], "jaune")
p.t(40, 600, "GND du TFT : vers le GND commun (même point que l'étape 4).", 13, "#333")
p.t(40, 622, "BL (rétroéclairage) se relie au 3,3 V avec VCC : l'écran reste allumé.", 13, "#333")
p.fin(
    ["GND → GND commun (noir).", "VCC → 3.3 de l'ESP32 (orange).", "BL → 3.3 aussi (orange, pont avec VCC).",
     "SCL → GPIO 4.", "SDA → GPIO 6.", "RES → GPIO 2.", "DC → GPIO 8.", "CS → GPIO 7.",
     "Clipser l'écran dans son cadre : vitre contre la façade, nappe jaune à gauche (vu de face)."],
    ["SCL et SDA sont ici les fils du bus SPI (et non de l'I2C) : ne pas suivre un schéma I2C.",
     "VCC sur 3.3, pas sur 5V."],
    ["Allumer : l'écran affiche « Plateau tournant », puis l'écran principal.",
     "Si l'écran reste blanc ou décalé : page web → Réglages avancés → Type d'écran (essayer Green tab, puis Red tab).",
     "Si l'image est à l'envers : Orientation → Retournée."])

# ======================================================================= 6 : TTP223
p = Page(6, "Touche TTP223")
esp(p, 470, 150)
p.comp("P", 60, 230, 200, 160, "#7a3d9a", "Touche TTP223", "collée dans la poche de la façade", ["VCC", "I/O", "GND"], "d", 34)
p.fil(["P.VCC", (330, p.pins["P.VCC"][1]), (330, p.pins["E.3V3"][1]), "E.3V3"], "orange")
p.fil(["P.I/O", (360, p.pins["P.I/O"][1]), (360, p.pins["E.3"][1]), "E.3"], "rose", txt="GPIO3")
p.fil(["P.GND", (300, p.pins["P.GND"][1]), (300, p.pins["E.GND"][1]), "E.GND"], "noir")
p.t(60, 580, "Face sensible (côté sans composants) contre la façade : la peau de 1 mm laisse passer le doigt.", 13, "#333")
p.t(60, 602, "Fixation : une goutte de colle chaude sur les bords ou de l'adhésif double face fin.", 13, "#333")
p.fin(
    ["VCC → 3.3 de l'ESP32 (orange).", "I/O → GPIO 3.", "GND → GND commun (noir).",
     "Coller la touche dans sa poche derrière le rond « START »."],
    ["L'ordre des broches change selon les modules : lis VCC, I/O (ou SIG/OUT) et GND sur la carte.",
     "Ne pas souder les ponts A et B du module : le programme attend le réglage d'origine."],
    ["Un appui sur START : l'écran affiche le départ (le moteur n'est pas encore branché, c'est normal).",
     "Un appui long (1 s) : le mode change en haut de l'écran.",
     "Deux appuis rapides : « Téléphone non relié » ou une photo si le téléphone est appairé."])

# ======================================================================= 7 : potentiomètre
p = Page(7, "Potentiomètre (bouton RÉGLAGE)")
esp(p, 470, 150)
p.raw('<circle cx="160" cy="300" r="70" fill="#555" stroke="#222" stroke-width="1.5"/>')
p.raw('<circle cx="160" cy="300" r="18" fill="#999" stroke="#222"/>')
p.t(160, 215, "Potentiomètre B10K", 15, "#222", "middle", True); p.t(160, 235, "vu de dos, pattes vers le bas", 11, "#444", "middle")
for i, nom in enumerate(["gauche", "milieu", "droite"]):
    x = 120 + i * 40
    p.raw(f'<rect x="{x - 5}" y="365" width="10" height="30" fill="#c0a060" stroke="#222"/>')
    p.pins["R." + nom] = (x, 395)
p.fil(["R.gauche", (120, 560), (330, 560), (330, p.pins["E.GND"][1]), "E.GND"], "noir")
p.fil(["R.milieu", (160, 580), (360, 580), (360, p.pins["E.0"][1]), "E.0"], "gris", txt="GPIO0")
p.fil(["R.droite", (200, 450), (300, 450), (300, p.pins["E.3V3"][1]), "E.3V3"], "orange")
p.fin(
    ["Patte du MILIEU (curseur) → GPIO 0.", "Une patte du bout → 3.3 (orange).", "L'autre patte du bout → GND (noir).",
     "Monter le potentiomètre dans la façade (trou RÉGLAGE), serrer l'écrou, puis enfoncer le bouton."],
    ["Si la vitesse baisse quand tu tournes vers la droite : inverse simplement les deux fils des bouts (pas celui du milieu).",
     "Le bouton ne change rien tant qu'on ne le tourne pas : c'est voulu, pour ne pas écraser les réglages de la page web."],
    ["En mode Vidéo : tourner le bouton fait changer « Vitesse … % » à l'écran, de 1 à 100.",
     "En mode Arrêt photo : il fait défiler le nombre de photos (8, 12, 16 … 120)."])

# ======================================================================= 8 : ULN2003 + moteur
p = Page(8, "Carte ULN2003 et moteur 28BYJ-48")
esp(p, 300, 150)
p.comp("U", 590, 200, 130, 300, "#2c8a4b", "ULN2003", "carte verte", ["IN1", "IN2", "IN3", "IN4"], "g", 32, dep=260)
p.comp("U", 590, 200, 130, 300, "#2c8a4b", "ULN2003", "", ["+", "−"], "d", 32, dep=420, boite=False)
p.fil(["E.5", (515, p.pins["E.5"][1]), (515, p.pins["U.IN1"][1]), "U.IN1"], "bleu")
p.fil(["E.10", (530, p.pins["E.10"][1]), (530, p.pins["U.IN2"][1]), "U.IN2"], "vert")
p.fil(["E.20", (545, p.pins["E.20"][1]), (545, p.pins["U.IN3"][1]), "U.IN3"], "orange")
p.fil(["E.21", (560, p.pins["E.21"][1]), (560, p.pins["U.IN4"][1]), "U.IN4"], "rouge")
tag(p, "U.+", "5V", "d", 18); tag(p, "U.−", "GND", "d", 18)
p.raw('<rect x="620" y="560" width="70" height="70" rx="35" fill="#c9a227" stroke="#222"/>'); p.t(655, 650, "28BYJ-48", 12, "#222", "middle", True)
p.raw('<path d="M655,560 L655,500" stroke="#555" stroke-width="7"/>'); p.t(665, 535, "prise 5 fils", 11, "#444")
p.raw('<rect x="650" y="470" width="40" height="14" rx="2" fill="#222"/>'); p.t(640, 482, "cavalier", 10, "#fff", "end")
p.fin(
    ["GPIO 5 → IN1.", "GPIO 10 → IN2.", "GPIO 20 → IN3.", "GPIO 21 → IN4.",
     "+ de l'ULN2003 → 5V commun (rouge), − → GND commun (noir).",
     "Brancher la prise blanche du moteur sur la carte (elle n'entre que dans un sens).",
     "Visser le moteur sous son support (2 vis M3 × 8), pignon engagé dans la couronne."],
    ["Le moteur se branche sur le 5V, jamais sur le 3.3 : il consomme trop.",
     "Vérifie que l'étiquette du moteur indique 5V (il existe des 28BYJ-48 en 12 V).",
     "Laisse le cavalier près des bornes + / − : sans lui la carte n'est pas alimentée.",
     "GPIO 20 et 21 sont aussi notés RX et TX sur certaines cartes : ce sont bien les mêmes broches."],
    ["Appui sur START en mode Vidéo : les 4 LED de la carte clignotent et le plateau tourne.",
     "Le plateau tourne dans le mauvais sens : page web → Sens → Anti-horaire.",
     "Le moteur vibre sans tourner : un des fils IN1 à IN4 est inversé avec son voisin, vérifie l'ordre."])

# ======================================================================= 9 : pont diviseur
p = Page(9, "Mesure de l'accu (facultatif)")
# ce qui est déjà monté (étape 2) : on ne débranche RIEN
p.raw('<rect x="40" y="150" width="90" height="110" rx="8" fill="#333" stroke="#222"/>')
p.t(85, 195, "MARCHE", 13, "#fff", "middle", True); p.t(85, 215, "interrupteur", 10, "#ddd", "middle")
p.raw('<rect x="80" y="260" width="10" height="16" fill="#c0a060" stroke="#222"/>'); p.t(60, 300, "patte 2", 11, "#444", "middle")
p.comp("M", 300, 150, 200, 150, "#5c2a1f", "MT3608", "(étape 2)", ["VIN+", "VIN-"], "g", 50, dep=210)
p.fil([(85, 276), (85, 330), (230, 330), (230, 210), "M.VIN+"], "rouge")
p.t(150, 352, "fil rouge déjà posé à l'étape 2 : on le laisse", 12, "#666", "middle", it=True)
# point A = la pastille VIN+
x, y = p.pins["M.VIN+"]
p.raw(f'<circle cx="{x}" cy="{y}" r="16" fill="none" stroke="#c0392b" stroke-width="4"/>')
p.t(x - 22, y - 22, "A", 24, "#c0392b", "end", True)
p.t(40, 120, "A = la pastille VIN+ du MT3608 : on y soude un 2e fil, à côté de celui qui y est déjà.", 14, "#c0392b", b=True)
# chaîne verticale : A -> R1 -> B -> R2 -> C (GND)
X = 300
p.fil([(x, y), (x - 12, y + 12), (x - 12, 380), (X, 380), (X, 410)], "rouge", txt="2e fil")
p.raw(f'<rect x="{X - 10}" y="410" width="20" height="70" fill="#e8d9a8" stroke="#222" stroke-width="1.5"/>')
for k in range(3): p.raw(f'<rect x="{X - 10}" y="{425 + k * 14}" width="20" height="5" fill="{["#8b4513", "#111", "#e3c800"][k]}"/>')
p.t(X + 22, 450, "R1 = 100 kΩ", 14, "#222", b=True)
p.fil([(X, 480), (X, 540)], "cyan", 3)
p.raw(f'<circle cx="{X}" cy="540" r="16" fill="none" stroke="#17becf" stroke-width="4"/>')
p.t(X - 30, 547, "B", 22, "#17becf", "end", True)
p.fil([(X, 540), (560, 540)], "cyan", txt="GPIO1")
p.raw('<rect x="560" y="515" width="170" height="50" rx="8" fill="#1f3b5c"/>'); p.t(645, 546, "ESP32 : broche 1", 14, "#fff", "middle", True)
p.fil([(X, 540), (X, 590)], "cyan", 3)
p.raw(f'<rect x="{X - 10}" y="590" width="20" height="70" fill="#e8d9a8" stroke="#222" stroke-width="1.5"/>')
for k in range(3): p.raw(f'<rect x="{X - 10}" y="{605 + k * 14}" width="20" height="5" fill="{["#8b4513", "#111", "#e3c800"][k]}"/>')
p.t(X + 22, 630, "R2 = 100 kΩ", 14, "#222", b=True)
p.fil([(X, 660), (X, 720)], "noir")
p.raw(f'<circle cx="{X}" cy="720" r="16" fill="none" stroke="#111" stroke-width="4"/>')
p.t(X - 30, 727, "C", 22, "#111", "end", True)
p.raw(f'<rect x="{X + 30}" y="708" width="150" height="26" rx="5" fill="#111"/>'); p.t(X + 105, 726, "GND commun", 13, "#fff", "middle", True)
p.fil([(X, 720), (X + 30, 720)], "noir", 3)
p.t(40, 800, "Les 2 résistances sont en série (bout à bout). Le fil vers l'ESP32 part de leur point de jonction B.", 13, "#333", b=True)
p.fin(
    ["Ne débranche rien : le fil interrupteur → VIN+ reste en place.",
     "Point A : souder un 2e fil sur la pastille VIN+ du MT3608 (en plus de celui qui y est déjà).",
     "Ce fil → une patte de R1.",
     "Point B : l'autre patte de R1 est soudée à une patte de R2, et on y soude aussi un fil vers la broche 1 de l'ESP32.",
     "Point C : l'autre patte de R2 → GND commun.",
     "Isoler le tout avec de la gaine thermo."],
    ["Les résistances n'ont pas de sens : on peut les tourner comme on veut.",
     "Code couleur d'une 100 kΩ : marron, noir, jaune (puis or ou marron).",
     "Ne jamais relier la broche 1 directement au point A : l'ESP32 ne supporte que 3,3 V."],
    ["Multimètre entre B et GND : environ la moitié de la tension de l'accu (1,6 à 2,1 V), interrupteur sur MARCHE.",
     "Une petite pile s'affiche en haut à droite de l'écran, et « Accu … % » sur la page web.",
     "Sans ce montage, la page web affiche « USB » : tout le reste marche."])

# ======================================================================= 10 : vérifications finales
p = Page(10, "Rangement, fermeture et premier essai complet")
# implantation du fond, vue de dessus (cotes réelles, 1 mm = 1,45 px)
S, CX, CY = 2.5, 390, 400
def P(x, y): return CX + x * S, CY - y * S
import math
pts = []
for a in range(-48, 229):
    x, y = 117.3 * math.cos(math.radians(a)), 117.3 * math.sin(math.radians(a))
    if y >= -87.3: pts.append(P(x, y))
p.raw('<path d="M' + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + ' Z" fill="#e9e9e9" stroke="#555" stroke-width="2"/>')
def rect(cx, cy, w, h, coul, txt):
    x, y = P(cx - w / 2, cy + h / 2)
    p.raw(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w * S:.1f}" height="{h * S:.1f}" rx="3" fill="{coul}" stroke="#222"/>')
    p.t(x + w * S / 2, y + h * S / 2 + 4, txt, 12, "#fff", "middle", True)
rect(-66, -73.5, 17.5, 26, "#14365e", "TP4056")
rect(-81.5, 0, 37, 17, "#5c2a1f", "MT3608")
rect(0, 104.35, 18, 22.5, "#1f3b5c", "ESP32")
rect(57, 56, 35, 32, "#2c8a4b", "ULN2003")
rect(-15, -40, 76.5, 23.4, "#3a7d44", "Accu 18650 (trappe dessous)")
x, y = P(0, 58); p.raw(f'<circle cx="{x}" cy="{y}" r="{14 * S}" fill="none" stroke="#c9a227" stroke-width="3" stroke-dasharray="6 4"/>'); p.t(x, y + 4, "moteur", 10, "#8a6d00", "middle")
x, y = P(0, 0); p.raw(f'<circle cx="{x}" cy="{y}" r="{41 * S}" fill="none" stroke="#4682b4" stroke-width="2" stroke-dasharray="6 4"/>'); p.t(x, y + 4, "couronne", 10, "#4682b4", "middle")
for a in (60, 120, 200, 340):
    x, y = P(108 * math.cos(math.radians(a)), 108 * math.sin(math.radians(a))); p.raw(f'<circle cx="{x}" cy="{y}" r="6" fill="#fff" stroke="#222"/>')
x1, y1 = P(-80, -87.3); x2, _ = P(80, -87.3)
p.raw(f'<line x1="{x1}" y1="{y1 + 8}" x2="{x2}" y2="{y1 + 8}" stroke="#c0392b" stroke-width="3"/>'); p.t((x1 + x2) / 2, y1 + 28, "FACE AVANT (écran, START, RÉGLAGE, MARCHE, CHARGE)", 12, "#c0392b", "middle", True)
p.t(CX, 92, "Le fond vu de dessus (emplacement des cartes)", 15, "#1f3b5c", "middle", True)
p.t(60, 720, "Les fils vers la façade (écran, touche, bouton, interrupteur) doivent être assez longs pour poser le socle à côté du fond.", 12, "#333")
p.fin(
    ["Coller chaque carte dans son emplacement (adhésif double face).",
     "Regrouper les fils avec des colliers, loin de la couronne et du pignon.",
     "Glisser l'accu par la trappe du dessous (+ côté contact plat), visser la trappe.",
     "Poser le fond sous le socle et le visser (4 vis).",
     "Interrupteur sur MARCHE."],
    ["Aucun fil ne doit pouvoir toucher la couronne (cercle bleu) ni le pignon.",
     "Ne pas coincer de fil entre le fond et les tubes de vis."],
    ["Téléphone : Bluetooth → appairer « Plateau Photo », puis ouvrir l'appareil photo.",
     "Page web (réseau PlateauTournant, 192.168.4.1) : renseigner le Wi-Fi de la maison.",
     "Mode Arrêt photo, 8 photos : 8 photos prises, et le plateau revient exactement au départ.",
     "Si le plateau ne revient pas pile au repère 0 : Réglages avancés → Pas pour un tour (augmenter s'il s'arrête avant)."])

# ======================================================================= PDF
w = PdfWriter()
for i in range(NB_ETAPES + 1):
    w.append(f"{DOSSIER}/etape_{i:02d}.pdf")
w.write(os.path.join(os.path.dirname(os.path.abspath(__file__)), "guide_montage_electronique.pdf"))
print("ok")
