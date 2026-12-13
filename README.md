# Plateau tournant photo / scan 3D

Plateau tournant motorisé de Ø250 mm pour les photos produit, la vidéo et le scan 3D au téléphone (photogrammétrie).
Il déclenche lui-même l'appareil photo du téléphone en **Bluetooth**. Les réglages se font depuis une **page web** ou à la main (touche + bouton).

![Vue d'ensemble](boitier/images/assemblage.png)
![Face avant](boitier/images/facade.png)

## Ce qu'il fait

| Mode | Fonctionnement | Pour quoi |
|---|---|---|
| **Vidéo** | rotation continue, vitesse réglable | vidéo, applis de scan qui filment |
| **Arrêt photo** | tourne d'un angle, s'arrête, attend que l'objet ne bouge plus, prend la photo, repart | scan 3D précis |
| **Photo en roulant** | photo tous les X degrés sans s'arrêter | présentation rapide |
| **Intervalle** | photo toutes les X secondes | time-lapse |

- Charge jusqu'à **2 kg** (chemin de billes).
- Au plus vite environ **1 tour en 20 s**, au plus lent environ 10 min par tour.
- Précision : environ 16 300 pas par tour (0,02° par pas).

## Pièces à imprimer (dossier `boitier/stl`)

| Fichier | Qté | Conseil |
|---|---|---|
| `socle.stl` | 1 | déjà à l'envers (le dessus sur le plateau de la K2), 4 périmètres, 20 % |
| `plateau.stl` | 1 | déjà à l'envers (graduations sur le plateau de la K2) |
| `fond.stl` | 1 | à plat |
| `trappe.stl` | 1 | à plat |
| `cage.stl` | 1 | à plat, 0,2 mm |
| `couronne.stl` | 1 | PETG conseillé, 100 % de remplissage |
| `pignon.stl` | 1 | PETG conseillé, 100 % de remplissage |
| `cache.stl` | 1 | cache de la couronne et du pignon, tel quel (fond sur le plateau), PLA 20 % |
| `bouchon.stl` | 1 | couvre la tête de la vis M8 |
| `bouton.stl` + `bouton_repere.stl` | 1 | 2 couleurs : charger les deux fichiers ensemble (le trait repère est en blanc) |

Le fichier source `boitier/plateau_tournant.scad` (OpenSCAD) est entièrement réglable.

## Matériel

- ESP32-C3 SuperMini, carte ULN2003, moteur 28BYJ-48 (5 V)
- Écran TFT 1,8" 128x160 (ST7735), touche TTP223, potentiomètre B10K
- Accu 18650, TP4056 (USB-C), MT3608, interrupteur à bascule (découpe 19 × 12,5 mm)
- 2 résistances de 100 kΩ (facultatif : niveau de l'accu)
- 20 billes de **8 mm**, 1 roulement **608ZZ**
- 1 vis **M8 × 30 à tête hexagonale** + 1 écrou **M8 Nylstop**
- 2 vis M3 × 8 (pattes du moteur), 4 vis M3 × 12 auto-taraudeuses (fond), 2 vis M3 × 8 (trappe)
- 2 contacts pour 18650 (un plat et un à ressort), glissés dans les fentes du logement
- 4 patins autocollants Ø10 mm

## Montage

1. **Roulement** : enfoncer le 608ZZ par-dessous dans le socle (logement au centre).
2. **Couronne** : glisser l'écrou Nylstop dans l'hexagone sous la couronne.
3. **Billes** : poser la cage dans la gorge du socle, mettre une bille dans chaque trou (20).
4. **Plateau** : passer la vis M8 par le dessus (tête dans l'hexagone), la faire descendre à travers le roulement, puis visser la couronne dessous **en la tournant à la main**.
   Serrer juste assez pour qu'il n'y ait plus de jeu en soulevant le bord du plateau, mais qu'il tourne encore librement. L'écrou Nylstop tient le réglage.
5. Coller le **bouchon** sur la tête de vis.
6. **Cache** : le pousser par-dessous sur la couronne, ses 4 pattes fendues s'enfoncent sur les nervures du pont. Il protège la couronne et le pignon des fils.
7. **Moteur** (après le cache) : enfoncer le pignon sur l'axe (méplats), puis visser les pattes du moteur sous le support (2 vis M3 × 8). Le pignon s'engrène avec la couronne.
8. **Façade** : clipser l'écran (vitre contre la façade, nappe à gauche), coller la touche TTP223 dans sa poche (peau de 1 mm), monter l'interrupteur et le potentiomètre, puis le bouton.
9. **Fond** : coller les cartes dans leurs emplacements, câbler, puis visser le fond (4 vis).
10. **Accu** : par la trappe du dessous, + côté contact plat.

## Câblage

![Câblage](schema/cablage.png)

⚠ **Régler le MT3608 sur 5,0 V au multimètre avant de brancher l'ESP32 et le moteur.**

Guide de montage pas à pas (une page par étape, avec dessin, polarités et test) : [schema/guide_montage_electronique.pdf](schema/guide_montage_electronique.pdf)

## Programme

Le premier envoi se fait par le câble USB-C (trou à l'arrière du socle), avec l'Arduino IDE :
- Carte : **ESP32C3 Dev Module**, *USB CDC On Boot* : **Enabled**
- *Partition Scheme* : **Minimal SPIFFS (1.9MB APP with OTA)**
- Bibliothèques : *Adafruit ST7735 and ST7789 Library*, *Adafruit GFX Library*, *U8g2_for_Adafruit_GFX*, *NimBLE-Arduino* (version 2.x)

Ensuite, **les mises à jour se font toutes seules** par le Wi-Fi : au démarrage, le plateau regarde `firmware/version.json` sur GitHub et installe `firmware/PlateauTournant.bin` si la version est plus récente.
Ces deux fichiers sont fabriqués automatiquement par GitHub à chaque modification du programme.

## Utilisation

**Touche (TTP223)**
- 1 appui : départ / arrêt
- 2 appuis rapides : photo test
- appui long (1 s) : mode suivant

**Bouton (potentiomètre)** : règle la vitesse, ou le nombre de photos par tour en mode *Arrêt photo*.
Il ne change rien tant qu'on ne le tourne pas : les réglages faits sur la page web restent.

**Téléphone (photos)** : dans les réglages Bluetooth du téléphone, appairer **« Plateau Photo »** (comme une télécommande), puis ouvrir l'appareil photo.
Le plateau appuie sur « volume + », ce qui prend la photo (Android et iPhone).

**Page web**
- Wi-Fi de la maison : `http://plateau.local` (ou l'adresse affichée en bas de l'écran)
- Sans Wi-Fi maison : se connecter au réseau **PlateauTournant** (mot de passe `plateau123`) puis ouvrir `192.168.4.1`
- Le Wi-Fi de la maison se règle dans la page (*Wi-Fi de la maison*).

## Cotes à vérifier avant d'imprimer

Marquées `(*)` dans le fichier `.scad` :
- 28BYJ-48 : décalage de 8 mm entre l'axe et le centre du corps, hauteur du corps 19 mm
- 8 mm de l'axe du moteur **mesurés depuis le dessus du rond de 9 mm** (sinon modifier `axe_plats_h`)
- écran : épaisseur vitre + cadre (2,8 mm)
- prise USB-C du TP4056 : hauteur de la fente dans la façade
- potentiomètre : diamètre du filetage (trou de 7,4 mm prévu pour un M7) et nombre de dents de la tige (18)
- contacts de l'accu : fentes de 0,9 × 12,6 mm aux deux bouts du logement

## Support de téléphone à bras articulé (Honor 8X)

![Support](boitier/images/support_telephone.png)

Fichier source : `boitier/support_telephone.scad`. Pièces prêtes à imprimer dans `boitier/stl_support/`, déjà orientées pour la K2, **sans support** (PLA, 0,2 mm, 4 parois, 30 % ; pince et coulisseau en PETG de préférence) :

| Fichier | Qté | Remarque |
|---|---|---|
| `pied.stl` + `couvercle_lest.stl` | 1 + 1 | le lest se met dans les 6 cases du pied ; le couvercle fait tout le dessous et se fixe avec 4 vis M3 × 10 fraisées (auto-taraudeuses) |
| `maillon.stl` | 2 | 1, 2 ou 3 selon la longueur voulue (11 cm par maillon) |
| `tete.stl` | 1 | |
| `pince.stl` + `coulisseau.stl` | 1 + 1 | PETG conseillé |
| `molette.stl` | 5 | une par vis (une de plus par maillon ajouté) |

Visserie (avec 2 maillons) : 4 vis M5 × 25 à tête hexagonale (3 articulations + rotation de la pince), 1 vis M5 × 12, 5 écrous M5.
Chaque tête de vis s'enfonce dans une molette. Les écrous se glissent dans les hexagones des joues, de la pince et du coulisseau.

- Le téléphone se tient par ses **2 petits côtés** : aucune touche n'est pressée, et les prises du bas restent libres.
- **Appareil photo côté coulisseau**, en haut : de ce côté, le dos du mors ne monte que de 26 mm.
- La pince tourne sur la tête : paysage ou portrait.
- Cotes du Honor 8X prises chez le constructeur (160,4 × 76,6 × 7,8 mm) : à vérifier avant d'imprimer (`tel_l`, `tel_h`, `tel_e`).

## Appli PC de numérisation 3D (dossier `appli-pc`)

Appli Windows **Scan 3D Plateau** : elle pilote le plateau par le Wi-Fi pour les tours de photos,
puis transforme les photos en modèle 3D imprimable (STL posé à plat, à la bonne taille).
Calcul sur le processeur, sans carte NVIDIA. À télécharger dans **Releases** (`Scan3D_Plateau_Windows.zip`).
Mode d'emploi : [appli-pc/LISEZMOI.md](appli-pc/LISEZMOI.md).

## Licence

CC BY-NC 4.0
