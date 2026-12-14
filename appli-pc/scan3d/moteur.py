"""Moteur de numérisation : photos du plateau tournant -> modèle 3D imprimable (STL).

Étapes :
  1. préparation des photos (rotation EXIF, réduction)
  2. détourage automatique (réseau U2Net) : on garde l'objet et le plateau,
     on cache la pièce derrière, qui ne tourne pas
  3. positions de l'appareil photo (COLMAP, sur le processeur)
  4. nuage de points dense (OpenMVS, sur le processeur)
  5. surface fermée (Poisson), mise à plat sur l'axe du plateau, suppression
     du plateau, fond plat, mise à l'échelle -> STL
"""
import os, sys, json, glob, shutil, subprocess, time, threading
import numpy as np
import cv2
from PIL import Image, ImageOps

EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff")

QUALITES = {
    "Rapide": dict(taille=1200, points=4000, niveau=2, finesse=220),
    "Normal": dict(taille=1600, points=6000, niveau=1, finesse=300),
    "Précis": dict(taille=2400, points=8192, niveau=1, finesse=420),
}


def heure_photo(im, chemin):
    """Heure de prise de vue (secondes), d'après les données EXIF (None si absente)."""
    import datetime
    try:
        ex = im.getexif()
        t = ex.get_ifd(0x8769).get(36867) or ex.get(306)
        if t:
            return datetime.datetime.strptime(str(t).strip()[:19], "%Y:%m:%d %H:%M:%S").timestamp()
    except Exception:
        pass
    return None


def boucher_trous(tm):
    """Bouche les petits trous restants : un sommet au centre de chaque trou, relié à son bord."""
    import trimesh
    import networkx as nx
    bords = tm.edges[trimesh.grouping.group_rows(tm.edges_sorted, require_count=1)]
    if len(bords) == 0:
        return tm
    g = nx.Graph()
    g.add_edges_from(bords)
    sommets, faces = [tm.vertices], [tm.faces]
    n = len(tm.vertices)
    for cycle in nx.cycle_basis(g):
        if len(cycle) < 3:
            continue
        # sens du bord tel qu'il apparaît dans les triangles, pour garder les normales cohérentes
        sens = {tuple(e) for e in bords}
        if (cycle[0], cycle[1]) not in sens:
            cycle = cycle[::-1]
        c = tm.vertices[cycle].mean(0)
        sommets.append(c[None])
        faces.append(np.array([[cycle[(i + 1) % len(cycle)], cycle[i], n] for i in range(len(cycle))]))
        n += 1
    return trimesh.Trimesh(np.vstack(sommets), np.vstack(faces), process=True)


SEUIL_COUVERTURE = 0.78    # au-delà, les points suffisent (objet avec des motifs)

REGLAGES_SURFACE = dict(lissage_points=1, sigma=1.0, taubin=8, outliers=2.0)


def lisser_points(P, passes=2, k=16):
    """Débruitage : chaque point est ramené sur le plan moyen de ses voisins (enlève le « grain »)."""
    from scipy.spatial import cKDTree
    for _ in range(passes):
        arbre = cKDTree(P)
        _, idx = arbre.query(P, k=k)
        V = P[idx]                                   # n x k x 3
        c = V.mean(1)
        X = V - c[:, None]
        cov = np.einsum("nki,nkj->nij", X, X)
        _, vecs = np.linalg.eigh(cov)
        n = vecs[:, :, 0]                            # normale = plus petite variation
        P = P - np.einsum("ni,ni->n", P - c, n)[:, None] * n
    return P


def contour_par_tranche(P, org, pas, dims, marge=3):
    """Pour chaque tranche de hauteur : enveloppe convexe des points de l'objet, un peu élargie."""
    ij = np.floor((P - org) / pas).astype(int)
    masque = np.zeros(dims, bool)
    dernier = None
    noyau = np.ones((2 * marge + 1, 2 * marge + 1), np.uint8)
    for k in range(dims[2]):
        sel = ij[np.abs(ij[:, 2] - k) <= 2][:, :2]
        if len(sel) >= 5:
            h = cv2.convexHull(sel[:, ::-1].astype(np.int32))      # (colonne=y, ligne=x)
            img = np.zeros((dims[0], dims[1]), np.uint8)
            cv2.fillConvexPoly(img, h, 1)
            dernier = cv2.dilate(img, noyau).astype(bool)
        if dernier is not None:
            masque[:, :, k] = dernier
    # tranches du bas sans points : on reprend la première tranche connue
    premiers = np.where(masque.any((0, 1)))[0]
    if len(premiers):
        masque[:, :, : premiers[0]] = masque[:, :, premiers[0]][:, :, None]
    else:
        masque[:] = True
    return masque


def peau(plein, origine, pas):
    """Surface fermée et lissée autour d'un volume de petits cubes."""
    import trimesh
    from scipy import ndimage
    from skimage.measure import marching_cubes
    v = ndimage.gaussian_filter(np.pad(plein, 3).astype(np.float32), REGLAGES_SURFACE["sigma"])
    sommets, faces, _, _ = marching_cubes(v, 0.5)
    sommets = (sommets - 3) * pas + origine
    tm = trimesh.Trimesh(sommets, faces[:, ::-1], process=True)
    if tm.volume < 0:
        tm.invert()
    # arêtes partagées par plus de 2 triangles (cas rares) : on retire ces triangles, puis on rebouche
    u, inv, c = np.unique(tm.edges_sorted, axis=0, return_inverse=True, return_counts=True)
    mauvaises = np.where(c > 2)[0]
    if len(mauvaises):
        f_mauv = np.unique(tm.edges_face[np.isin(inv.ravel(), mauvaises)])
        tm.update_faces(~np.isin(np.arange(len(tm.faces)), f_mauv))
        tm.remove_unreferenced_vertices()
        tm = boucher_trous(tm)
    morceaux = tm.split(only_watertight=False)
    if len(morceaux) > 1:
        tm = trimesh.util.concatenate([m for m in morceaux if len(m.faces) >= 0.01 * max(len(x.faces) for x in morceaux)])
    trimesh.smoothing.filter_taubin(tm, iterations=REGLAGES_SURFACE["taubin"])
    return tm


def surface_volume(P, z0, finesse, journal=print):
    """Surface fermée à partir des points : on les épaissit dans une grille de cubes,
    on bouche l'intérieur et le dessous, on ramène l'épaisseur, puis on reconstruit la peau.
    Marche aussi pour les objets creux à parois fines (boîtiers, supports)."""
    import trimesh
    from scipy import ndimage
    from scipy.spatial import cKDTree
    from skimage.measure import marching_cubes
    P = P[P[:, 2] >= z0]
    if REGLAGES_SURFACE["lissage_points"]:
        P = lisser_points(P, REGLAGES_SURFACE["lissage_points"])
    lo, hi = P.min(0), P.max(0)
    pas = float((hi - lo).max()) / finesse
    # écart typique entre points voisins -> épaississement nécessaire pour boucher les trous
    d, _ = cKDTree(P).query(P[:: max(1, len(P) // 20000)], k=4)
    r = int(np.clip(np.ceil(2.0 * np.median(d[:, 3]) / pas), 2, 8))
    bord = r + 3
    origine = np.array([lo[0], lo[1], z0]) - pas * np.array([bord, bord, 0])
    dims = np.ceil((hi - origine) / pas).astype(int) + np.array([bord, bord, bord])
    vol = np.zeros(dims, bool)
    ij = np.floor((P - origine) / pas).astype(int)
    ij = ij[(ij >= 0).all(1) & (ij < dims).all(1)]
    vol[ij[:, 0], ij[:, 1], ij[:, 2]] = True
    # épaissir
    epais = ndimage.distance_transform_edt(~vol) <= r
    # fond : l'empreinte au ras du plateau est bouchée (l'objet y est posé)
    bas = epais[:, :, : r + 1].any(2)
    bas = ndimage.binary_fill_holes(bas)
    epais[:, :, 0] |= bas
    # boucher l'intérieur fermé
    plein = ndimage.binary_fill_holes(epais)
    # ramener l'épaisseur (on garde un peu de matière pour les parois fines)
    plein = ndimage.distance_transform_edt(plein) > max(r - 1, 1)
    plein[:, :, 0] |= bas & ndimage.binary_erosion(bas, iterations=max(r - 1, 1))
    lab, n = ndimage.label(plein)
    if n > 1:
        tailles = ndimage.sum(plein, lab, range(1, n + 1))
        plein = np.isin(lab, 1 + np.where(tailles >= 0.05 * tailles.max())[0])
    journal(f"Volume : grille de {dims[0]} x {dims[1]} x {dims[2]} cubes, {n} morceau(x).")
    return peau(plein, origine, pas)


def ndimage_max(a):
    from scipy import ndimage
    b = np.where(np.isfinite(a), a, -np.inf)
    return ndimage.maximum_filter(b, size=3)


class Annule(Exception):
    pass


def dossier_appli():
    """Dossier où se trouvent les outils (à côté du .exe, ou du script)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def chercher_outil(nom):
    base = dossier_appli()
    for motif in (f"outils/**/{nom}.exe", f"outils/**/{nom}"):
        r = sorted(glob.glob(os.path.join(base, motif), recursive=True))
        r = [p for p in r if os.path.isfile(p)]
        if r:
            return r[0]
    return shutil.which(nom)


def chercher_modele():
    r = glob.glob(os.path.join(dossier_appli(), "outils", "**", "u2net.onnx"), recursive=True)
    return r[0] if r else None


class Numerisation:
    def __init__(self, photos, travail, qualite="Normal", journal=print, avancement=None):
        self.photos = os.path.abspath(photos)
        self.travail = os.path.abspath(travail)
        self.q = QUALITES[qualite]
        self.journal = journal
        self.avancement = avancement or (lambda etape, frac: None)
        self.stop = threading.Event()
        self.proc = None
        os.makedirs(travail, exist_ok=True)

    # ------------------------------------------------------------ outils
    def verifier(self):
        if self.stop.is_set():
            raise Annule()

    def annuler(self):
        self.stop.set()
        if self.proc and self.proc.poll() is None:
            self.proc.kill()

    def chemin(self, *p):
        return os.path.join(self.travail, *p)

    def lancer(self, cmd, etape):
        self.journal("> " + " ".join(os.path.basename(c) if i == 0 else c for i, c in enumerate(cmd)))
        opts = {}
        if os.name == "nt":
            opts["creationflags"] = 0x08000000  # pas de fenêtre noire
        self.proc = subprocess.Popen(cmd, cwd=self.travail, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     text=True, errors="replace", **opts)
        dernieres = []
        for ligne in self.proc.stdout:
            ligne = ligne.rstrip()
            if not ligne:
                continue
            dernieres = (dernieres + [ligne])[-15:]
            if any(m in ligne for m in ("error", "Error", "fail", "Densif", "Estimated depth", "Fused", "Filtered",
                                         "Scene loaded", "saved", "Reading", "Imported")):
                self.journal("   " + ligne[:160])
            if "%" in ligne:
                try:
                    pct = float(ligne.split("%")[0].split("(")[-1].split()[-1])
                    self.avancement(etape, min(pct / 100, 1))
                except ValueError:
                    pass
        code = self.proc.wait()
        self.verifier()
        if code != 0:
            raise RuntimeError(f"{os.path.basename(cmd[0])} s'est arrêté (code {code}) :\n" + "\n".join(dernieres))

    # ------------------------------------------------------------ 1. photos
    def preparer(self):
        noms = sorted(f for f in os.listdir(self.photos) if f.lower().endswith(EXTENSIONS))
        if len(noms) < 8:
            raise RuntimeError(f"Seulement {len(noms)} photos dans le dossier : il en faut au moins 8 (idéal : 36 à 72).")
        dest = self.chemin("images")
        os.makedirs(dest, exist_ok=True)
        self.noms = []
        self.heures = []
        for i, n in enumerate(noms):
            self.verifier()
            brute = Image.open(os.path.join(self.photos, n))
            self.heures.append(heure_photo(brute, os.path.join(self.photos, n)))
            im = ImageOps.exif_transpose(brute).convert("RGB")
            s = self.q["taille"] / max(im.size)
            if s < 1:
                im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
            nom = f"{i + 1:04d}.jpg"
            im.save(os.path.join(dest, nom), quality=95)
            self.noms.append(nom)
            self.avancement(0, (i + 1) / len(noms))
        self.journal(f"{len(noms)} photos préparées ({im.width} x {im.height} pixels).")

    # ------------------------------------------------------------ 2. détourage
    def detourer(self):
        import onnxruntime as ort
        modele = chercher_modele()
        if not modele:
            raise RuntimeError("Fichier u2net.onnx introuvable dans le dossier outils.")
        sess = ort.InferenceSession(modele, providers=["CPUExecutionProvider"])
        entree = sess.get_inputs()[0].name
        dm, dmi = self.chemin("masques"), self.chemin("images_masquees")
        os.makedirs(dm, exist_ok=True)
        os.makedirs(dmi, exist_ok=True)
        moy, ect = np.array([0.485, 0.456, 0.406], np.float32), np.array([0.229, 0.224, 0.225], np.float32)
        surfaces = []
        objets, vignettes = [], []
        for i, nom in enumerate(self.noms):
            self.verifier()
            bgr = cv2.imread(self.chemin("images", nom))
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            x = cv2.resize(rgb, (320, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
            x = (x / max(float(x.max()), 1e-6) - moy) / ect
            p = sess.run(None, {entree: x.transpose(2, 0, 1)[None]})[0][0, 0]
            p = (p - p.min()) / max(float(p.max() - p.min()), 1e-6)
            m = (cv2.resize(p, (rgb.shape[1], rgb.shape[0])) > 0.5).astype(np.uint8)
            # on garde les morceaux importants seulement
            n, lab, st, _ = cv2.connectedComponentsWithStats(m)
            garde = np.zeros(n, np.uint8)
            if n > 1:
                gros = st[1:, cv2.CC_STAT_AREA].max()
                garde[1:] = (st[1:, cv2.CC_STAT_AREA] > 0.05 * gros).astype(np.uint8)
            objets.append(garde[lab])
            v = cv2.resize(bgr, (320, round(320 * bgr.shape[0] / bgr.shape[1])), interpolation=cv2.INTER_AREA)
            vignettes.append(cv2.GaussianBlur(v, (5, 5), 0).astype(np.float32))
            self.avancement(1, 0.8 * (i + 1) / len(self.noms))

        tournants = self.parties_tournantes(vignettes, objets)
        for i, nom in enumerate(self.noms):
            self.verifier()
            bgr = cv2.imread(self.chemin("images", nom))
            m = objets[i]
            k = max(3, bgr.shape[1] // 250)
            noyau = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))
            # masque des points de repère : l'objet + ce qui tourne avec lui (plateau, tapis),
            # un peu rentré pour ne pas prendre de points sur le contour
            reperes = m
            if tournants[i] is not None:
                t = cv2.resize(tournants[i], (bgr.shape[1], bgr.shape[0]), interpolation=cv2.INTER_NEAREST)
                reperes = np.maximum(m, t)
            cv2.imwrite(os.path.join(dm, nom + ".png"), cv2.erode(reperes, noyau) * 255)
            # photo masquée pour le nuage dense : l'objet seul, un peu élargi
            large = cv2.dilate(m, noyau)
            cv2.imwrite(os.path.join(dmi, nom), bgr * large[:, :, None], [cv2.IMWRITE_JPEG_QUALITY, 95])
            surfaces.append(m.mean())
            self.avancement(1, 0.8 + 0.2 * (i + 1) / len(self.noms))
        s = np.median(surfaces)
        self.journal(f"Détourage fait : l'objet et le plateau occupent {s * 100:.0f} % de l'image en moyenne.")
        if s < 0.03:
            self.journal("Attention : l'objet paraît très petit sur les photos. Rapproche le téléphone.")

    def parties_tournantes(self, vign, objets):
        """Repère, passe par passe, ce qui bouge d'une photo à l'autre (le plateau et ce qui est posé dessus).
        Ce qui ne bouge pas est la pièce derrière : on le cache."""
        n = len(vign)
        res = [None] * n
        if n < 6:
            return res
        h, w = vign[0].shape[:2]
        petits = [cv2.resize(o, (w, h), interpolation=cv2.INTER_NEAREST) for o in objets]
        # 1. découpage en passes : le fond change d'un coup quand le téléphone a été déplacé
        d = []
        for i in range(n - 1):
            fond = (petits[i] == 0) & (petits[i + 1] == 0)
            d.append(float(np.abs(vign[i] - vign[i + 1]).max(2)[fond].mean()) if fond.any() else 0.0)
        d = np.array(d)
        heures = getattr(self, "heures", None)
        if heures and len(heures) == n and all(h is not None for h in heures):
            # d'après l'heure des photos : une pause nette = on a déplacé le téléphone
            ecarts = np.diff(np.array(heures))
            seuil = max(3 * np.median(ecarts), 8.0)
            coupes = [0] + [i + 1 for i in range(n - 1) if ecarts[i] > seuil] + [n]
        else:
            seuil = max(4 * np.median(d), 6.0)
            coupes = [0] + [i + 1 for i in range(n - 1) if d[i] > seuil] + [n]
        passes = [(a, b) for a, b in zip(coupes[:-1], coupes[1:])]
        self.journal(f"{len(passes)} passe(s) repérée(s) : " + ", ".join(str(b - a) for a, b in passes) + " photos.")
        # 2. dans chaque passe : différence avec l'image médiane (= la pièce immobile)
        for a, b in passes:
            if b - a < 6:
                continue
            groupe = vign[a:b]
            lum = np.array([g.mean() for g in groupe])
            groupe = [g * (lum.mean() / max(l, 1)) for g, l in zip(groupe, lum)]   # exposition qui varie
            med = np.median(np.stack(groupe), 0)
            for j, g in enumerate(groupe):
                bouge = (np.abs(g - med).max(2) > 18).astype(np.uint8)
                bouge = cv2.morphologyEx(bouge, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
                bouge = cv2.morphologyEx(bouge, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
                if bouge.mean() > 0.9:      # presque tout bouge : téléphone qui a bougé, on ne s'y fie pas
                    continue
                # le plateau ne dépasse pas le haut de l'objet : on ignore ce qui bouge plus haut
                ys = np.where(petits[a + j].any(1))[0]
                if len(ys):
                    bouge[: int(ys[0])] = 0
                res[a + j] = cv2.dilate(bouge, np.ones((5, 5), np.uint8))
        return res

    # ------------------------------------------------------------ 3. positions (COLMAP)
    def positions(self):
        import pycolmap
        base = self.chemin("base.db")
        if os.path.exists(base):
            os.remove(base)
        lecture = pycolmap.ImageReaderOptions()
        lecture.camera_model = "SIMPLE_RADIAL"
        lecture.mask_path = self.chemin("masques")
        extr = pycolmap.FeatureExtractionOptions()
        extr.use_gpu = False
        extr.sift.max_num_features = self.q["points"]
        extr.sift.peak_threshold = 0.004          # plus de points sur les surfaces peu marquées
        extr.max_image_size = self.q["taille"]
        self.journal("Recherche des points de repère sur chaque photo…")
        self.avancement(2, 0.05)
        pycolmap.extract_features(base, self.chemin("images"), camera_mode=pycolmap.CameraMode.SINGLE,
                                  reader_options=lecture, extraction_options=extr, device=pycolmap.Device.cpu)
        self.verifier()
        self.journal("Comparaison des photos deux à deux…")
        self.avancement(2, 0.3)
        corr = pycolmap.FeatureMatchingOptions()
        corr.use_gpu = False
        pycolmap.match_exhaustive(base, matching_options=corr, device=pycolmap.Device.cpu)
        self.verifier()
        self.journal("Calcul de la position du téléphone pour chaque photo…")
        self.avancement(2, 0.6)
        clair = self.chemin("clairseme")
        shutil.rmtree(clair, ignore_errors=True)
        os.makedirs(clair)
        recs = pycolmap.incremental_mapping(base, self.chemin("images"), clair)
        if not recs:
            raise RuntimeError("Impossible de retrouver la position des photos. Il faut plus de photos, "
                               "un objet moins lisse ou plus éclairé, ou un fond plus uni.")
        rec = max(recs.values(), key=lambda r: r.num_reg_images())
        nb = rec.num_reg_images()
        self.journal(f"{nb} photos sur {len(self.noms)} placées, {rec.num_points3D()} points de repère.")
        if nb < 0.6 * len(self.noms):
            self.journal("Attention : beaucoup de photos n'ont pas pu être placées, le modèle risque d'être incomplet.")
        sortie = self.chemin("clairseme_final")
        shutil.rmtree(sortie, ignore_errors=True)
        os.makedirs(sortie)
        rec.write(sortie)
        self.rec = rec
        self.avancement(2, 1)

    # ------------------------------------------------------------ 4. nuage dense (OpenMVS)
    def nuage_dense(self):
        import pycolmap
        dense = self.chemin("dense")
        shutil.rmtree(dense, ignore_errors=True)
        self.journal("Correction de la déformation de l'objectif…")
        pycolmap.undistort_images(dense, self.chemin("clairseme_final"), self.chemin("images_masquees"))
        self.verifier()
        interface = chercher_outil("InterfaceCOLMAP")
        densifier = chercher_outil("DensifyPointCloud")
        if not interface or not densifier:  # ReconstructMesh est facultatif
            raise RuntimeError("Outils OpenMVS introuvables (InterfaceCOLMAP, DensifyPointCloud) dans le dossier outils.")
        for f in glob.glob(self.chemin("scene*")):
            os.remove(f)
        self.lancer([interface, "-i", dense, "-o", self.chemin("scene.mvs"),
                     "--image-folder", os.path.join(dense, "images"), "-w", self.travail], 3)
        self.journal("Calcul du nuage de points dense (c'est l'étape la plus longue)…")
        self.lancer([densifier, "-i", self.chemin("scene.mvs"), "-o", self.chemin("scene_dense.mvs"),
                     "-w", self.travail, "--resolution-level", str(self.q["niveau"]),
                     "--number-views-fuse", "2", "--max-threads", "0"], 3)
        ply = self.chemin("scene_dense.ply")
        if not os.path.exists(ply):
            raise RuntimeError("OpenMVS n'a pas produit de nuage de points.")
        # maillage par OpenMVS : il bouche bien les zones unies (sans motif) que le nuage laisse trouées
        maillage = chercher_outil("ReconstructMesh")
        if maillage:
            try:
                self.journal("Maillage des zones unies…")
                self.lancer([maillage, "-i", self.chemin("scene_dense.mvs"), "-o", self.chemin("maillage.mvs"),
                             "-w", self.travail, "--max-threads", "0"], 3)
                mply = self.chemin("maillage.ply")
                if os.path.exists(mply):
                    import open3d as o3d
                    m = o3d.io.read_triangle_mesh(mply)
                    if len(m.triangles) > 1000:
                        pts = m.sample_points_uniformly(400000)
                        sortie = self.chemin("points_surface.ply")
                        o3d.io.write_point_cloud(sortie, pts)
                        return sortie
            except Annule:
                raise
            except Exception as ex:
                self.journal(f"Maillage OpenMVS impossible ({ex}), on garde le nuage de points.")
        return ply

    # ------------------------------------------------------------ 5. géométrie
    def axe_plateau(self):
        """Axe du plateau dans le repère du calcul, à partir des rotations entre photos voisines."""
        R, C, haut = [], [], []
        for iid in sorted(self.rec.images, key=lambda i: self.rec.images[i].name):
            im = self.rec.images[iid]
            if not im.has_pose:
                continue
            cfw = im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world
            r = np.asarray(cfw.rotation.matrix())
            R.append(r)
            C.append(np.asarray(im.projection_center()))
            haut.append(-r.T @ np.array([0, 1.0, 0]))   # le haut de la photo, dans le repère du calcul
        R, C, haut = np.array(R), np.array(C), np.array(haut)
        axes = []
        for i in range(len(R) - 1):
            M = R[i].T @ R[i + 1]
            ang = np.degrees(np.arccos(np.clip((np.trace(M) - 1) / 2, -1, 1)))
            if 2 < ang < 60:
                a = np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]])
                axes.append(a / np.linalg.norm(a))
        if len(axes) >= 3:
            A = np.array(axes)
            ref = A[0]
            A = A * np.sign(A @ ref)[:, None]
            a = np.median(A, 0); a /= np.linalg.norm(a)
            bons = A[(A @ a) > 0.98]
            if len(bons) >= 3:
                a = bons.mean(0); a /= np.linalg.norm(a)
            self.journal(f"Axe du plateau trouvé ({len(bons)} paires de photos d'accord).")
        else:
            # repli : les positions de l'appareil forment des cercles autour de l'axe
            w, v = np.linalg.eigh(np.cov((C - C.mean(0)).T))
            a = v[:, 0]
            self.journal("Axe du plateau estimé d'après les positions du téléphone.")
        h = haut.mean(0)
        if abs(a @ h) > 0.2 * np.linalg.norm(h):
            a = a * np.sign(a @ h)
        return a, C

    def filtre_silhouettes(self, P, nb_vues=30):
        """Garde les points qui tombent sur l'objet détouré dans la plupart des photos
        (enlève les morceaux de tapis ou de plateau inventés autour)."""
        ims = [im for im in self.rec.images.values() if im.has_pose]
        ims = sorted(ims, key=lambda im: im.name)[:: max(1, len(ims) // nb_vues)]
        dedans = np.zeros(len(P), np.int32)
        vus = np.zeros(len(P), np.int32)
        for im in ims:
            f = self.chemin("images_masquees", im.name)
            if not os.path.exists(f):
                continue
            g = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
            m = cv2.dilate((g > 8).astype(np.uint8), np.ones((15, 15), np.uint8))
            cam = self.rec.cameras[im.camera_id]
            cfw = im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world
            pc = P @ np.asarray(cfw.rotation.matrix()).T + np.asarray(cfw.translation)
            devant = pc[:, 2] > 0
            uv = np.full((len(P), 2), -1.0)
            uv[devant] = cam.img_from_cam(pc[devant])
            u, v = np.round(uv[:, 0]).astype(int), np.round(uv[:, 1]).astype(int)
            ok = devant & (u >= 0) & (v >= 0) & (u < m.shape[1]) & (v < m.shape[0])
            vus += ok
            dedans[ok] += m[v[ok], u[ok]]
        garde = (vus == 0) | (dedans >= 0.8 * vus)
        return garde

    def vues(self):
        """Pour chaque photo placée : matrice, position, paramètres de l'objectif, silhouette de l'objet."""
        if getattr(self, "_vues", None) is not None:
            return self._vues
        res = []
        for im in sorted(self.rec.images.values(), key=lambda im: im.name):
            if not im.has_pose:
                continue
            f = self.chemin("images_masquees", im.name)
            if not os.path.exists(f):
                continue
            g = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
            m = (g > 8).astype(np.uint8)
            m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            k = max(3, m.shape[1] // 250)                       # le détourage avait été élargi de k pixels
            m = cv2.erode(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1)))
            cam = self.rec.cameras[im.camera_id]
            cfw = im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world
            res.append((np.asarray(cfw.rotation.matrix()), np.asarray(cfw.translation), cam, m))
        self._vues = res
        return res

    def enveloppe(self, Rot, lo, hi, z0, n=220):
        """Sculpture par les silhouettes : on garde chaque petit cube qui tombe dans le contour
        de l'objet sur (presque) toutes les photos. Ne dépend pas des motifs de l'objet."""
        lo = np.array([lo[0], lo[1], z0]); hi = np.array(hi, float)
        pas = float((hi - lo).max()) / n
        dims = np.ceil((hi - lo) / pas).astype(int) + 1
        ax = [lo[i] + pas * np.arange(dims[i]) for i in range(3)]
        X, Y, Z = np.meshgrid(*ax, indexing="ij")
        G = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
        Go = G @ Rot                                             # repère du calcul
        dedans = np.zeros(len(G), np.int16)
        vus = np.zeros(len(G), np.int16)
        for R, t, cam, m in self.vues():
            self.verifier()
            pc = Go @ R.T + t
            devant = pc[:, 2] > 1e-6
            uv = np.full((len(G), 2), -1.0)
            uv[devant] = cam.img_from_cam(pc[devant])
            u, v = np.round(uv[:, 0]).astype(int), np.round(uv[:, 1]).astype(int)
            ok = devant & (u >= 0) & (v >= 0) & (u < m.shape[1]) & (v < m.shape[0])
            vus += ok
            dedans[ok] += m[v[ok], u[ok]]
        nv = max(len(self.vues()), 1)
        plein = (vus >= 0.3 * nv) & (dedans >= 0.9 * vus)
        return plein.reshape(dims), lo, pas

    def creuser(self, plein, lo, pas, Rot, Pd, Nd, tol=4):
        """Creuse dans la silhouette les creux que le calcul par points voit nettement
        (écran en retrait, intérieur d'une anse…) : un cube situé devant une surface vue
        par plusieurs photos est forcément vide."""
        idx = np.argwhere(plein)
        G = (lo + pas * idx) @ Rot                               # repère du calcul
        votes = np.zeros(len(G), np.int16)
        valides = np.zeros(len(G), np.int16)
        ech = 4
        for R, t, cam, m in self.vues():
            self.verifier()
            C = -R.T @ t
            face = np.einsum("ij,ij->i", Nd, C - Pd) > 0          # points tournés vers cette photo
            pc = Pd[face] @ R.T + t
            pc = pc[pc[:, 2] > 1e-6]
            uv = cam.img_from_cam(pc) / ech
            h, w = m.shape[0] // ech, m.shape[1] // ech
            u, v = uv[:, 0].astype(int), uv[:, 1].astype(int)
            ok = (u >= 0) & (v >= 0) & (u < w) & (v < h)
            zb = np.full(h * w, np.inf)
            np.minimum.at(zb, v[ok] * w + u[ok], pc[ok, 2])
            # profondeur la plus proche autour (comble les petits manques entre points)
            zb = -ndimage_max(-zb.reshape(h, w))
            gc = G @ R.T + t
            dv = gc[:, 2] > 1e-6
            uvg = np.full((len(G), 2), -1.0)
            uvg[dv] = cam.img_from_cam(gc[dv]) / ech
            ug, vg = uvg[:, 0].astype(int), uvg[:, 1].astype(int)
            okg = dv & (ug >= 0) & (vg >= 0) & (ug < w) & (vg < h)
            z = np.full(len(G), np.inf)
            z[okg] = zb[vg[okg], ug[okg]]
            val = okg & np.isfinite(z)
            valides += val
            votes[val] += (gc[val, 2] < z[val] - tol * pas)
        creux = (votes >= 3) & (votes >= 0.5 * valides)
        out = plein.copy()
        out[tuple(idx[creux].T)] = False
        return out

    def surface_silhouette(self, P, Rot, z0):
        """Forme sculptée par les silhouettes, puis creusée là où les points voient un creux."""
        import open3d as o3d
        from scipy import ndimage
        if len(self.vues()) < 12:
            return None
        lo, hi = P.min(0), P.max(0)
        m = 0.12 * (hi - lo)
        n = min(self.q["finesse"], 240)
        self.journal("Sculpture de la forme par les silhouettes…")
        plein, org, pas = self.enveloppe(Rot, lo - m, hi + m, z0, n)
        if plein.sum() < 2000:
            return None
        # chaque tranche horizontale reste dans le contour des points de l'objet à cette hauteur
        # (évite une « jupe » quand le détourage a gardé un peu du plateau)
        plein &= contour_par_tranche(P, org, pas, plein.shape)
        # les points couvrent-ils bien l'objet ? si oui, ils sont plus précis que la silhouette
        from scipy.spatial import cKDTree
        bord = plein & ~ndimage.binary_erosion(plein)
        cb = org + pas * np.argwhere(bord)
        if len(cb) > 20000:
            cb = cb[np.random.default_rng(0).choice(len(cb), 20000, replace=False)]
        # vrais points mesurés (nuage dense), pas ceux du maillage qui comble les trous
        reference = P
        dense_ply = self.chemin("scene_dense.ply")
        if os.path.exists(dense_ply):
            pts = np.asarray(o3d.io.read_point_cloud(dense_ply).points)
            if len(pts) > 1000:
                reference = pts @ Rot.T
        d, _ = cKDTree(reference).query(cb)
        couverture = float(np.mean(d < 6 * pas))
        self.journal(f"Les points couvrent {couverture * 100:.0f} % de la surface.")
        if couverture >= SEUIL_COUVERTURE:
            return None
        dense = self.chemin("scene_dense.ply")
        if os.path.exists(dense):
            pd = o3d.io.read_point_cloud(dense)
            if pd.has_normals() and len(pd.points) > 1000:
                self.journal("Creusement des creux vus par les photos…")
                plein = self.creuser(plein, org, pas, Rot, np.asarray(pd.points), np.asarray(pd.normals), tol=2)
        lab, k = ndimage.label(plein)
        if k > 1:
            tailles = ndimage.sum(plein, lab, range(1, k + 1))
            plein = lab == (1 + int(np.argmax(tailles)))
        self.journal(f"Volume : grille de {plein.shape[0]} x {plein.shape[1]} x {plein.shape[2]} cubes.")
        return peau(plein, org, pas)

    def surface(self, ply):
        import open3d as o3d
        import trimesh
        self.journal("Mise à plat sur l'axe du plateau…")
        a, C = self.axe_plateau()
        # rotation qui amène l'axe du plateau sur +Z
        z = np.array([0, 0, 1.0])
        v = np.cross(a, z); s = np.linalg.norm(v); c = a @ z
        if s < 1e-8:
            Rot = np.eye(3) if c > 0 else np.diag([1, -1, -1.0])
        else:
            vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
            Rot = np.eye(3) + vx + vx @ vx * ((1 - c) / s ** 2)
        pcd = o3d.io.read_point_cloud(ply)
        if len(pcd.points) < 500:
            raise RuntimeError(f"Nuage trop pauvre ({len(pcd.points)} points).")
        self.journal(f"Nuage de {len(pcd.points)} points.")
        a_normales = pcd.has_normals()
        pcd.rotate(Rot, center=(0, 0, 0))
        Cr = C @ Rot.T
        P = np.asarray(pcd.points)
        # nettoyage : on garde le gros morceau
        diag = np.linalg.norm(np.percentile(P, 98, 0) - np.percentile(P, 2, 0))
        pcd = pcd.voxel_down_sample(diag / 500)
        pcd, _ = pcd.remove_statistical_outlier(20, REGLAGES_SURFACE["outliers"])
        self.verifier()

        # suppression du plateau : grand plan horizontal en bas
        P = np.asarray(pcd.points)
        z_bas = None
        reste = pcd
        for _ in range(3):
            if len(reste.points) < 100:
                break
            plan, inl = reste.segment_plane(diag / 300, 3, 2000)
            n = np.array(plan[:3]); n /= np.linalg.norm(n)
            if abs(n[2]) > 0.95 and len(inl) > 0.08 * len(P):
                zp = -plan[3] / plan[2]
                hors = np.delete(np.asarray(reste.points)[:, 2], inl)
                # l'objet (le reste des points) doit être au-dessus du plan
                if len(hors) and np.mean(hors > zp) > 0.6:
                    z_bas = zp if z_bas is None else max(z_bas, zp)
                    self.journal(f"Plateau repéré ({len(inl)} points), il est retiré.")
                    break
            reste = reste.select_by_index(inl, invert=True)
        haut_tot = P[:, 2].max() - (z_bas if z_bas is not None else P[:, 2].min())
        if z_bas is None:
            z_bas = np.percentile(P[:, 2], 0.5)
            self.journal("Plateau non visible dans le nuage : le bas de l'objet sert de base.")
        marge = 0.008 * haut_tot
        garde = np.where(P[:, 2] > z_bas + marge)[0]
        pcd = pcd.select_by_index(garde)
        # points hors de l'objet (morceaux de tapis inventés autour) : test sur les photos détourées
        hors = ~self.filtre_silhouettes(np.asarray(pcd.points) @ Rot)
        if hors.sum():
            self.journal(f"{hors.sum()} points hors de l'objet retirés.")
            pcd = pcd.select_by_index(np.where(~hors)[0])
        # plus gros morceau
        lab = np.array(pcd.cluster_dbscan(diag / 60, 8))
        if lab.max() >= 0:
            tailles = np.bincount(lab[lab >= 0])
            bons = np.where(tailles >= 0.1 * tailles.max())[0]      # les gros morceaux de l'objet
            pcd = pcd.select_by_index(np.where(np.isin(lab, bons))[0])
        P = np.asarray(pcd.points)
        o3d.io.write_point_cloud(self.chemin("nuage_objet.ply"), pcd)
        self.verifier()

        self.journal("Construction de la surface fermée…")
        self.avancement(4, 0.3)
        tm = None
        try:
            tm = self.surface_silhouette(P, Rot, z_bas + marge)
        except Annule:
            raise
        except Exception as ex:
            self.journal(f"Méthode des silhouettes impossible ({ex}).")
        if tm is None:
            self.journal("Surface construite à partir des points.")
            tm = surface_volume(P, z_bas + marge, self.q["finesse"], self.journal)
        self.verifier()
        b = tm.bounds
        # pose : base à z = 0, centré
        cx, cy = (b[0][0] + b[1][0]) / 2, (b[0][1] + b[1][1]) / 2
        tm.apply_translation([-cx, -cy, -b[0][2]])
        tm.export(self.chemin("modele_brut.ply"))
        ouvert = len(trimesh.grouping.group_rows(tm.edges_sorted, require_count=1))
        info = dict(hauteur=float(tm.extents[2]), largeur=float(max(tm.extents[:2])),
                    etanche=bool(ouvert == 0), faces=int(len(tm.faces)))
        with open(self.chemin("modele.json"), "w") as f:
            json.dump(info, f)
        self.journal(f"Surface : {info['faces']} triangles, {'fermée' if info['etanche'] else 'NON fermée'}.")
        self.avancement(4, 1)
        return tm

    # ------------------------------------------------------------ tout
    def executer(self, depart=0):
        t0 = time.time()
        if depart <= 0:
            self.preparer()
        else:
            self.noms = sorted(os.listdir(self.chemin("images")))
        if depart <= 1:
            self.detourer()
        self.positions()
        ply = self.nuage_dense()
        tm = self.surface(ply)
        self.journal(f"Terminé en {(time.time() - t0) / 60:.1f} min.")
        return tm


def exporter_stl(travail, cible_mm, mesure, sortie):
    """Met le modèle à l'échelle (hauteur ou largeur mesurée au pied à coulisse) et l'enregistre."""
    import trimesh
    tm = trimesh.load(os.path.join(travail, "modele_brut.ply"), force="mesh", process=False)
    ref = tm.extents[2] if mesure == "hauteur" else max(tm.extents[:2])
    tm.apply_scale(cible_mm / ref)
    tm.export(sortie)
    return tm
