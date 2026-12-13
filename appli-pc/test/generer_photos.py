"""Fabrique des photos de synthèse d'un objet posé sur le plateau tournant.

Objet de test : un cylindre (Ø56 x 60 mm), une boule (Ø44) posée dessus et un
cube décalé. Hauteur totale : 100 mm. Le fond de la pièce ne bouge pas, seul le
plateau tourne : c'est exactement la situation réelle (et le piège à éviter).

Usage : python generer_photos.py dossier_sortie [nb_par_tour] [largeur]
"""
import sys, os
import numpy as np
import trimesh
from PIL import Image

HAUTEUR_OBJET = 100.0
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- bruit 3D (texture)
GRILLE = rng.random((64, 64, 64)).astype(np.float32)


def bruit(p, taille):
    q = p / taille
    i = np.floor(q).astype(int)
    f = q - i
    f = f * f * (3 - 2 * f)
    r = np.zeros(len(p), np.float32)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                r += w * GRILLE[(i[:, 0] + dx) % 64, (i[:, 1] + dy) % 64, (i[:, 2] + dz) % 64]
    return r


def couleur_objet(p):
    n = 0.45 * bruit(p, 5.0) + 0.3 * bruit(p + 13, 1.6) + 0.25 * bruit(p + 31, 0.6)
    t = np.clip((n - 0.5) * 4.0 + 0.5, 0, 1)
    c1, c2 = np.array([0.85, 0.45, 0.15]), np.array([0.15, 0.25, 0.55])
    return c1 * t[:, None] + c2 * (1 - t[:, None])


def couleur_plateau(p):
    ang = np.degrees(np.arctan2(p[:, 1], p[:, 0])) % 10.0
    trait = (np.minimum(ang, 10 - ang) < 0.35) & (np.hypot(p[:, 0], p[:, 1]) > 95)
    base = 0.55 + 0.35 * bruit(p, 2.0) + 0.1 * bruit(p + 5, 0.7)
    c = np.repeat(base[:, None], 3, 1)
    c[trait] = 0.1
    return c


# ---------------------------------------------------------------- scène
def scene():
    cyl = trimesh.creation.cylinder(28, 60, sections=96)
    cyl.apply_translation([0, 0, 30])
    boule = trimesh.creation.icosphere(4, 22)
    boule.apply_translation([0, 0, HAUTEUR_OBJET - 22])
    cube = trimesh.creation.box([20, 20, 30])
    cube.apply_translation([38, 0, 15])
    objet = trimesh.util.concatenate([cyl, boule, cube])
    plateau = trimesh.creation.cylinder(125, 8, sections=180)
    plateau.apply_translation([0, 0, -4])
    return objet, plateau


def fond(w, h):
    """Pièce immobile derrière le plateau : dégradé + quelques objets."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    img = np.stack([0.55 + 0.2 * y / h, 0.55 + 0.15 * x / w, 0.5 + 0.0 * x], -1)
    r2 = np.random.default_rng(3)
    for _ in range(25):
        x0, y0 = r2.integers(0, w), r2.integers(0, h // 2)
        img[y0:y0 + r2.integers(20, 120), x0:x0 + r2.integers(20, 160)] = r2.random(3)
    return img


def rendre(sortie, nb=24, w=1200):
    h = w * 3 // 4
    os.makedirs(sortie, exist_ok=True)
    objet, plateau = scene()
    ray_o = trimesh.ray.ray_pyembree.RayMeshIntersector(objet) if trimesh.ray.has_embree else objet.ray
    ray_p = trimesh.ray.ray_pyembree.RayMeshIntersector(plateau) if trimesh.ray.has_embree else plateau.ray
    bg = fond(w, h)
    f = 0.85 * w
    jj, ii = np.mgrid[0:h, 0:w]
    dirs_cam = np.stack([(ii - w / 2 + 0.5) / f, (jj - h / 2 + 0.5) / f, np.ones_like(ii, float)], -1).reshape(-1, 3)
    dirs_cam /= np.linalg.norm(dirs_cam, axis=1, keepdims=True)
    lum = np.array([0.4, -0.7, -0.6]); lum /= np.linalg.norm(lum)
    n_img = 0
    for elev in (18.0, 38.0):
        e = np.radians(elev)
        cible = np.array([0, 0, 40.0])
        C = cible + 380 * np.array([0, -np.cos(e), np.sin(e)])
        zc = cible - C; zc /= np.linalg.norm(zc)
        xc = np.cross(zc, [0, 0, 1]); xc /= np.linalg.norm(xc)
        yc = np.cross(zc, xc)
        Rcw = np.stack([xc, yc, zc], 1)            # caméra -> monde
        d_monde = dirs_cam @ Rcw.T
        for k in range(nb):
            th = np.radians(360.0 * k / nb)
            Rz = np.array([[np.cos(th), -np.sin(th), 0], [np.sin(th), np.cos(th), 0], [0, 0, 1]])
            # repère de l'objet : on tourne la caméra à l'envers
            o = np.repeat((Rz.T @ C)[None], len(d_monde), 0)
            d = d_monde @ Rz                         # = (Rz.T @ d.T).T
            img = bg.reshape(-1, 3).copy()
            dist = np.full(len(d), np.inf)
            for maillage, ray, coul in ((objet, ray_o, couleur_objet), (plateau, ray_p, couleur_plateau)):
                loc, idx_r, idx_t = ray.intersects_location(o, d, multiple_hits=False)
                if len(loc) == 0:
                    continue
                t = np.linalg.norm(loc - o[idx_r], axis=1)
                devant = t < dist[idx_r]
                idx_r, idx_t, loc, t = idx_r[devant], idx_t[devant], loc[devant], t[devant]
                dist[idx_r] = t
                nrm = maillage.face_normals[idx_t] @ Rz.T
                ombre = 0.35 + 0.65 * np.clip(-(nrm @ lum), 0, 1)
                img[idx_r] = coul(loc) * ombre[:, None]
            im = np.clip(img.reshape(h, w, 3) * 255, 0, 255).astype(np.uint8)
            n_img += 1
            Image.fromarray(im).save(os.path.join(sortie, f"IMG_{n_img:04d}.jpg"), quality=92)
            print(f"photo {n_img}", flush=True)


if __name__ == "__main__":
    rendre(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 24, int(sys.argv[3]) if len(sys.argv) > 3 else 1200)
