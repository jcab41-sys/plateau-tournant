# Scan 3D Plateau — appli Windows

Elle transforme les photos prises sur le plateau tournant en un modèle 3D
imprimable (fichier STL pour la K2). Tout se calcule sur le PC, sans carte
graphique NVIDIA et sans envoyer les photos sur Internet.

## Installation

1. Page **Releases** du dépôt → `Scan3D_Plateau_Windows.zip`.
2. Décompresse le zip (par exemple dans `Documents`).
3. Lance `Scan3D\Scan3D.exe`. Windows peut afficher « Windows a protégé votre
   ordinateur » : *Informations complémentaires* → *Exécuter quand même*.

Le dossier `outils` doit rester à côté de `Scan3D.exe` (détourage U2Net et OpenMVS).

## 1. Prise de vue

- Le PC et le plateau sont sur le même Wi-Fi. Adresse : `plateau.local`
  (ou l'adresse IP affichée sur la page du plateau).
- Le téléphone est relié en Bluetooth au plateau (« Plateau Photo »),
  l'appareil photo est ouvert, mise au point et exposition bloquées (appui long sur l'objet).
- Fais **2 ou 3 passes** : une basse, une en plongée (~40°), une très haute pour le dessus.
  36 photos par tour suffisent pour un objet de 5 à 15 cm.
- Un fond uni derrière le plateau et une lumière douce donnent de bien meilleurs résultats.
  Les objets brillants, transparents ou tout lisses (une seule couleur, sans motif) se numérisent mal :
  un voile de talc ou de spray mat les rend possibles.

- **Objet sombre, brillant ou sans motif** : imprime `tapis/tapis_de_scan_A4.pdf` à 100 %
  (la règle doit mesurer 100 mm), découpe le disque et pose-le sur le plateau, l'objet au centre.
  Il tourne avec l'objet et donne à l'appli des milliers de points de repère.

Puis copie les photos de la séance du téléphone (DCIM › Camera) dans un dossier vide du PC.

## 2. Calcul 3D

Choisis le dossier, la qualité, puis **Lancer le calcul** :

| Étape | Ce qui se passe |
|---|---|
| Préparation | photos redressées et réduites |
| Détourage | l'objet et le plateau sont gardés, la pièce derrière est cachée |
| Position des photos | COLMAP retrouve d'où chaque photo a été prise |
| Nuage dense | OpenMVS calcule des centaines de milliers de points |
| Surface | surface fermée, mise d'aplomb sur l'axe du plateau, plateau retiré, fond plat |

Chaque calcul est rangé dans `%LOCALAPPDATA%\Scan3D\calculs\` (on peut le rouvrir plus tard).

## 3. Résultat

Le modèle se tourne à la souris. Mesure l'objet réel au pied à coulisse
(hauteur ou plus grande largeur), tape la valeur, puis **Enregistrer le STL**.
Le modèle est déjà posé à plat, prêt pour Creality Print.

## Pour les développeurs

- `scan3d/moteur.py` : chaîne de calcul ; `scan3d/plateau.py` : dialogue avec le plateau
  (`/etat`, `/reglages`, `/action`) ; `scan3d/interface.py` : la fenêtre.
- Le workflow `.github/workflows/appli-pc.yml` fabrique le `.exe`, le teste sur des photos
  de synthèse (`test/generer_photos.py`, objet de 76 × 56 × 100 mm) et publie le zip.
- Test sans fenêtre : `Scan3D.exe --test <photos> <sortie> Rapide 100`.
