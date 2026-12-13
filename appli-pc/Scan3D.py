"""Scan 3D Plateau : numérisation 3D avec le plateau tournant.

Lancement normal : la fenêtre s'ouvre.
Test sans fenêtre : Scan3D --test <dossier_photos> <dossier_sortie> [qualite] [hauteur_mm]
"""
import sys, os, traceback


def test(photos, sortie, qualite="Rapide", hauteur=100.0):
    from scan3d.moteur import Numerisation, exporter_stl
    os.makedirs(sortie, exist_ok=True)
    log = open(os.path.join(sortie, "journal.txt"), "w", encoding="utf-8")

    def ecrire(t):
        log.write(t + "\n"); log.flush()
        try:
            print(t, flush=True)
        except Exception:
            pass
    try:
        n = Numerisation(photos, os.path.join(sortie, "travail"), qualite, journal=ecrire)
        n.executer()
        tm = exporter_stl(n.travail, float(hauteur), "hauteur", os.path.join(sortie, "objet.stl"))
        e = tm.extents
        ecrire(f"RESULTAT {e[0]:.1f} x {e[1]:.1f} x {e[2]:.1f} mm, ferme={tm.is_watertight}")
        return 0
    except Exception:
        ecrire(traceback.format_exc())
        return 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        sys.exit(test(*sys.argv[2:]))
    from scan3d.interface import main
    main()
