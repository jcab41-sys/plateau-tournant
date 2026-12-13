"""Fenêtre de l'appli Scan 3D Plateau."""
import os, sys, json, queue, threading, time, datetime, traceback, subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from .plateau import Plateau
from .moteur import Numerisation, Annule, QUALITES, exporter_stl, chercher_outil, chercher_modele, EXTENSIONS

VERSION = "1.0.0"
ETAPES = ["Préparation des photos", "Détourage de l'objet", "Position des photos",
          "Nuage de points dense", "Surface imprimable"]
CONSEILS_PASSES = [
    "Passe 1 : téléphone bas, presque à hauteur de l'objet (légèrement au-dessus).",
    "Passe 2 : téléphone plus haut, qui regarde l'objet en plongée (environ 40°).",
    "Passe 3 : téléphone très haut, qui voit bien le dessus de l'objet.",
    "Passe 4 : hauteur libre, pour compléter une zone mal vue.",
]


def dossier_donnees():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    d = os.path.join(base, "Scan3D")
    os.makedirs(d, exist_ok=True)
    return d


def apercu(chemin, faces=8000):
    """Modèle allégé pour l'affichage."""
    import numpy as np, trimesh, open3d as o3d
    m = o3d.io.read_triangle_mesh(chemin)
    if len(m.triangles) > faces:
        m = m.simplify_quadric_decimation(faces)
    m.compute_triangle_normals()
    return trimesh.Trimesh(np.asarray(m.vertices), np.asarray(m.triangles), process=False)


def ouvrir(chemin):
    if os.name == "nt":
        os.startfile(chemin)
    else:
        subprocess.Popen(["xdg-open", chemin])


class Appli(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"Scan 3D Plateau  {VERSION}")
        self.geometry("980x700")
        self.minsize(860, 620)
        self.file = queue.Queue()
        self.calcul = None
        self.travail = None
        self.reglages = self.charger_reglages()
        style = ttk.Style(self)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        style.configure("Titre.TLabel", font=("Segoe UI", 12, "bold"))
        style.configure("Grand.TButton", font=("Segoe UI", 11, "bold"), padding=8)

        self.onglets = ttk.Notebook(self)
        self.onglets.pack(fill="both", expand=True, padx=8, pady=8)
        self.creer_prise_de_vue()
        self.creer_calcul()
        self.creer_resultat()
        self.after(100, self.lire_file)
        self.after(400, self.verifier_outils)
        self.protocol("WM_DELETE_WINDOW", self.quitter)

    # ---------------------------------------------------------------- réglages mémorisés
    def charger_reglages(self):
        try:
            with open(os.path.join(dossier_donnees(), "reglages.json"), encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def sauver_reglages(self):
        self.reglages.update(adresse=self.v_adresse.get(), photos=self.v_photos.get(), passes=self.v_passes.get(),
                             dossier=self.v_dossier.get(), qualite=self.v_qualite.get())
        try:
            with open(os.path.join(dossier_donnees(), "reglages.json"), "w", encoding="utf-8") as f:
                json.dump(self.reglages, f, ensure_ascii=False, indent=1)
        except Exception:
            pass

    def verifier_outils(self):
        manque = []
        if not chercher_modele():
            manque.append("u2net.onnx (détourage)")
        if not chercher_outil("DensifyPointCloud"):
            manque.append("OpenMVS (nuage dense)")
        if manque:
            messagebox.showwarning("Outils manquants", "Il manque dans le dossier « outils » :\n- " + "\n- ".join(manque) +
                                   "\n\nRetélécharge le zip complet de l'appli.")

    # ---------------------------------------------------------------- 1. prise de vue
    def creer_prise_de_vue(self):
        f = ttk.Frame(self.onglets, padding=14)
        self.onglets.add(f, text="  1. Prise de vue  ")
        ttk.Label(f, text="Le plateau fait un tour et déclenche le téléphone à chaque arrêt.", style="Titre.TLabel").grid(
            row=0, column=0, columnspan=4, sticky="w")

        ttk.Label(f, text="Adresse du plateau :").grid(row=1, column=0, sticky="w", pady=(14, 4))
        self.v_adresse = tk.StringVar(value=self.reglages.get("adresse", "plateau.local"))
        ttk.Entry(f, textvariable=self.v_adresse, width=24).grid(row=1, column=1, sticky="w", pady=(14, 4))
        ttk.Button(f, text="Se connecter", command=self.connecter).grid(row=1, column=2, sticky="w", padx=6, pady=(14, 4))
        self.l_etat = ttk.Label(f, text="Pas encore connecté.", foreground="#666")
        self.l_etat.grid(row=2, column=0, columnspan=4, sticky="w")

        ttk.Label(f, text="Photos par tour :").grid(row=3, column=0, sticky="w", pady=(16, 4))
        self.v_photos = tk.StringVar(value=str(self.reglages.get("photos", 36)))
        ttk.Combobox(f, textvariable=self.v_photos, values=["24", "36", "48", "72"], width=6, state="readonly").grid(
            row=3, column=1, sticky="w", pady=(16, 4))
        ttk.Label(f, text="Nombre de passes (hauteurs du téléphone) :").grid(row=4, column=0, sticky="w")
        self.v_passes = tk.StringVar(value=str(self.reglages.get("passes", 2)))
        ttk.Spinbox(f, from_=1, to=4, textvariable=self.v_passes, width=5, command=self.maj_passe).grid(
            row=4, column=1, sticky="w")

        cadre = ttk.LabelFrame(f, text=" Avant de lancer ", padding=10)
        cadre.grid(row=5, column=0, columnspan=4, sticky="we", pady=14)
        ttk.Label(cadre, justify="left", text=(
            "• Le téléphone est relié au plateau en Bluetooth (« Plateau Photo ») et l'appareil photo est ouvert.\n"
            "• L'objet est au centre du plateau, il remplit bien l'image sans en sortir.\n"
            "• Lumière douce sans reflets ; un fond uni (drap, carton) derrière le plateau aide beaucoup.\n"
            "• Mise au point et exposition bloquées sur l'objet (appui long sur l'écran du téléphone).")).pack(anchor="w")

        self.l_passe = ttk.Label(f, text="", style="Titre.TLabel", foreground="#1a5fb4")
        self.l_passe.grid(row=6, column=0, columnspan=4, sticky="w", pady=(4, 8))
        self.b_tour = ttk.Button(f, text="Lancer la passe 1", style="Grand.TButton", command=self.lancer_passe)
        self.b_tour.grid(row=7, column=0, sticky="w")
        ttk.Button(f, text="Arrêter", command=self.arreter_plateau).grid(row=7, column=1, sticky="w", padx=6)
        ttk.Button(f, text="Recommencer à la passe 1", command=lambda: self.maj_passe(1)).grid(row=7, column=2, sticky="w")
        self.p_tour = ttk.Progressbar(f, length=520, maximum=100)
        self.p_tour.grid(row=8, column=0, columnspan=4, sticky="w", pady=10)
        self.l_tour = ttk.Label(f, text="")
        self.l_tour.grid(row=9, column=0, columnspan=4, sticky="w")

        cadre2 = ttk.LabelFrame(f, text=" Ensuite ", padding=10)
        cadre2.grid(row=10, column=0, columnspan=4, sticky="we", pady=14)
        ttk.Label(cadre2, justify="left", text=(
            "Branche le téléphone au PC avec le câble USB, choisis « Transfert de fichiers », et copie les photos\n"
            "de cette séance (dossier DCIM > Camera) dans un dossier vide du PC. Puis passe à l'onglet 2.")).pack(anchor="w")
        self.passe = 1
        self.maj_passe(1)

    def plateau(self):
        return Plateau(self.v_adresse.get())

    def connecter(self):
        def tache():
            try:
                e = self.plateau().etat()
                self.file.put(("etat_plateau", e))
            except Exception as ex:
                self.file.put(("erreur_plateau", str(ex)))
        self.l_etat.config(text="Connexion…", foreground="#666")
        threading.Thread(target=tache, daemon=True).start()

    def afficher_etat(self, e):
        ble = "téléphone relié en Bluetooth" if e.get("ble") else "téléphone PAS relié en Bluetooth"
        self.l_etat.config(text=f"Connecté : plateau v{e.get('version')}, accu {e.get('accu')} %, {ble}.",
                           foreground="#26a269" if e.get("ble") else "#c64600")

    def maj_passe(self, n=None):
        if n is not None:
            self.passe = n
        total = int(self.v_passes.get() or 1)
        if self.passe > total:
            self.l_passe.config(text=f"Les {total} passes sont faites. Copie les photos sur le PC (voir dessous).")
            self.b_tour.config(text="Refaire une passe")
        else:
            self.l_passe.config(text=f"Passe {self.passe} sur {total} — " + CONSEILS_PASSES[min(self.passe, 4) - 1].split(" : ")[1])
            self.b_tour.config(text=f"Lancer la passe {self.passe}")

    def lancer_passe(self):
        photos = int(self.v_photos.get())
        self.sauver_reglages()

        def tache():
            try:
                p = self.plateau()
                p.lancer_tour(photos)
                time.sleep(1)
                while True:
                    e = p.etat()
                    self.file.put(("tour", e))
                    if not e.get("enCours"):
                        break
                    time.sleep(0.7)
                self.file.put(("tour_fini", None))
            except Exception as ex:
                self.file.put(("erreur_plateau", str(ex)))
        self.b_tour.state(["disabled"])
        threading.Thread(target=tache, daemon=True).start()

    def arreter_plateau(self):
        threading.Thread(target=lambda: self._essai(lambda: self.plateau().arreter()), daemon=True).start()

    def _essai(self, f):
        try:
            f()
        except Exception as ex:
            self.file.put(("erreur_plateau", str(ex)))

    # ---------------------------------------------------------------- 2. calcul
    def creer_calcul(self):
        f = ttk.Frame(self.onglets, padding=14)
        self.onglets.add(f, text="  2. Calcul 3D  ")
        f.columnconfigure(1, weight=1)
        ttk.Label(f, text="Dossier des photos :").grid(row=0, column=0, sticky="w")
        self.v_dossier = tk.StringVar(value=self.reglages.get("dossier", ""))
        ttk.Entry(f, textvariable=self.v_dossier).grid(row=0, column=1, sticky="we", padx=6)
        ttk.Button(f, text="Parcourir…", command=self.choisir_dossier).grid(row=0, column=2)
        self.l_nb = ttk.Label(f, text="", foreground="#666")
        self.l_nb.grid(row=1, column=1, sticky="w", padx=6)
        self.v_dossier.trace_add("write", lambda *a: self.compter_photos())

        ttk.Label(f, text="Qualité :").grid(row=2, column=0, sticky="w", pady=10)
        self.v_qualite = tk.StringVar(value=self.reglages.get("qualite", "Normal"))
        q = ttk.Frame(f)
        q.grid(row=2, column=1, sticky="w", padx=6)
        for nom, aide in (("Rapide", "≈ 10 min"), ("Normal", "≈ 20-40 min"), ("Précis", "≈ 1 h ou plus")):
            ttk.Radiobutton(q, text=f"{nom} ({aide})", value=nom, variable=self.v_qualite).pack(side="left", padx=(0, 14))

        b = ttk.Frame(f)
        b.grid(row=3, column=0, columnspan=3, sticky="w", pady=6)
        self.b_calcul = ttk.Button(b, text="Lancer le calcul", style="Grand.TButton", command=self.lancer_calcul)
        self.b_calcul.pack(side="left")
        self.b_annuler = ttk.Button(b, text="Annuler", command=self.annuler_calcul, state="disabled")
        self.b_annuler.pack(side="left", padx=8)
        self.l_temps = ttk.Label(b, text="")
        self.l_temps.pack(side="left", padx=8)

        et = ttk.Frame(f)
        et.grid(row=4, column=0, columnspan=3, sticky="we", pady=8)
        self.barres, self.l_etapes = [], []
        for i, nom in enumerate(ETAPES):
            l = ttk.Label(et, text="○  " + nom, width=30)
            l.grid(row=i, column=0, sticky="w")
            p = ttk.Progressbar(et, length=360, maximum=1.0)
            p.grid(row=i, column=1, sticky="w", pady=2)
            self.l_etapes.append(l)
            self.barres.append(p)

        self.journal = tk.Text(f, height=14, wrap="word", font=("Consolas", 9), background="#fafafa")
        self.journal.grid(row=5, column=0, columnspan=3, sticky="nsew", pady=(6, 0))
        f.rowconfigure(5, weight=1)
        self.compter_photos()

    def choisir_dossier(self):
        d = filedialog.askdirectory(title="Dossier des photos", initialdir=self.v_dossier.get() or None)
        if d:
            self.v_dossier.set(d)

    def compter_photos(self):
        d = self.v_dossier.get()
        if d and os.path.isdir(d):
            n = len([x for x in os.listdir(d) if x.lower().endswith(EXTENSIONS)])
            self.l_nb.config(text=f"{n} photos trouvées.", foreground="#26a269" if n >= 20 else "#c64600")
        else:
            self.l_nb.config(text="")

    def ecrire(self, texte):
        self.journal.insert("end", texte + "\n")
        self.journal.see("end")

    def lancer_calcul(self):
        d = self.v_dossier.get()
        if not os.path.isdir(d):
            messagebox.showerror("Dossier", "Choisis le dossier qui contient les photos.")
            return
        self.sauver_reglages()
        self.travail = os.path.join(dossier_donnees(), "calculs", datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S"))
        self.journal.delete("1.0", "end")
        for b, l, nom in zip(self.barres, self.l_etapes, ETAPES):
            b["value"] = 0
            l.config(text="○  " + nom, foreground="")
        self.calcul = Numerisation(d, self.travail, self.v_qualite.get(),
                                   journal=lambda t: self.file.put(("journal", t)),
                                   avancement=lambda e, x: self.file.put(("avance", (e, x))))
        self.t0 = time.time()
        self.b_calcul.state(["disabled"])
        self.b_annuler.state(["!disabled"])

        def tache():
            try:
                self.calcul.executer()
                self.file.put(("fini", None))
            except Annule:
                self.file.put(("annule", None))
            except Exception as ex:
                self.file.put(("erreur", (str(ex), traceback.format_exc())))
        threading.Thread(target=tache, daemon=True).start()
        self.tic()

    def tic(self):
        if self.calcul and self.b_calcul.instate(["disabled"]):
            s = int(time.time() - self.t0)
            self.l_temps.config(text=f"{s // 60} min {s % 60:02d} s")
            self.after(1000, self.tic)

    def annuler_calcul(self):
        if self.calcul:
            self.calcul.annuler()

    # ---------------------------------------------------------------- 3. résultat
    def creer_resultat(self):
        f = ttk.Frame(self.onglets, padding=14)
        self.onglets.add(f, text="  3. Résultat  ")
        f.columnconfigure(0, weight=1)
        f.rowconfigure(1, weight=1)
        haut = ttk.Frame(f)
        haut.grid(row=0, column=0, sticky="we")
        self.l_res = ttk.Label(haut, text="Pas encore de modèle.", style="Titre.TLabel")
        self.l_res.pack(side="left")
        ttk.Button(haut, text="Ouvrir un calcul précédent…", command=self.ouvrir_calcul).pack(side="right")

        self.vue = ttk.Frame(f, relief="sunken")
        self.vue.grid(row=1, column=0, sticky="nsew", pady=8)
        self.canvas = None

        bas = ttk.LabelFrame(f, text=" Taille réelle (mesure l'objet au pied à coulisse) ", padding=10)
        bas.grid(row=2, column=0, sticky="we")
        self.v_mesure = tk.StringVar(value="hauteur")
        ttk.Radiobutton(bas, text="Hauteur", value="hauteur", variable=self.v_mesure).pack(side="left")
        ttk.Radiobutton(bas, text="Largeur maxi", value="largeur", variable=self.v_mesure).pack(side="left", padx=8)
        self.v_mm = tk.StringVar()
        ttk.Entry(bas, textvariable=self.v_mm, width=8).pack(side="left", padx=4)
        ttk.Label(bas, text="mm").pack(side="left")
        ttk.Button(bas, text="Enregistrer le STL…", style="Grand.TButton", command=self.enregistrer).pack(side="left", padx=16)
        self.l_dim = ttk.Label(bas, text="")
        self.l_dim.pack(side="left")

    def ouvrir_calcul(self):
        d = filedialog.askdirectory(title="Dossier d'un calcul", initialdir=os.path.join(dossier_donnees(), "calculs"))
        if d and os.path.exists(os.path.join(d, "modele_brut.ply")):
            self.travail = d
            self.afficher_modele()
        elif d:
            messagebox.showerror("Calcul", "Ce dossier ne contient pas de modèle terminé.")

    def afficher_modele(self):
        import numpy as np
        import trimesh
        import matplotlib
        matplotlib.use("TkAgg")
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection

        tm = apercu(os.path.join(self.travail, "modele_brut.ply"))
        info = json.load(open(os.path.join(self.travail, "modele.json")))
        self.info = info
        self.l_res.config(text="Modèle prêt" + ("" if info["etanche"] else " (surface pas complètement fermée)") +
                          " — fais-le tourner à la souris.")
        if self.canvas:
            self.canvas.get_tk_widget().destroy()
        fig = Figure(figsize=(6, 4.5), dpi=100)
        ax = fig.add_subplot(111, projection="3d")
        tri = tm.vertices[tm.faces]
        lum = np.array([0.3, -0.5, 0.8]); lum /= np.linalg.norm(lum)
        nrm = tm.face_normals
        val = 0.35 + 0.65 * np.clip(nrm @ lum, 0, 1)
        couleurs = np.stack([0.95 * val, 0.6 * val, 0.25 * val, np.ones_like(val)], 1)
        ax.add_collection3d(Poly3DCollection(tri, facecolors=couleurs, edgecolor="none"))
        b = tm.bounds
        m = (b[1] - b[0]).max() / 2
        c = (b[0] + b[1]) / 2
        ax.set_xlim(c[0] - m, c[0] + m); ax.set_ylim(c[1] - m, c[1] + m); ax.set_zlim(c[2] - m, c[2] + m)
        ax.set_box_aspect((1, 1, 1))
        ax.set_axis_off()
        self.canvas = FigureCanvasTkAgg(fig, master=self.vue)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        self.onglets.select(2)

    def enregistrer(self):
        if not self.travail or not os.path.exists(os.path.join(self.travail, "modele_brut.ply")):
            messagebox.showerror("STL", "Pas encore de modèle.")
            return
        try:
            mm = float(self.v_mm.get().replace(",", "."))
            assert 1 <= mm <= 400
        except Exception:
            messagebox.showerror("Taille", "Indique la mesure réelle de l'objet en millimètres (par exemple 87,5).")
            return
        sortie = filedialog.asksaveasfilename(title="Enregistrer le modèle", defaultextension=".stl",
                                              filetypes=[("Fichier STL", "*.stl")], initialfile="objet_scanne.stl")
        if not sortie:
            return
        tm = exporter_stl(self.travail, mm, self.v_mesure.get(), sortie)
        e = tm.extents
        self.l_dim.config(text=f"{e[0]:.1f} x {e[1]:.1f} x {e[2]:.1f} mm enregistré.")
        if messagebox.askyesno("STL enregistré", f"Modèle de {e[0]:.1f} x {e[1]:.1f} x {e[2]:.1f} mm enregistré.\n\n"
                               "Ouvrir le dossier ?"):
            ouvrir(os.path.dirname(sortie))

    # ---------------------------------------------------------------- messages des tâches
    def lire_file(self):
        try:
            while True:
                quoi, x = self.file.get_nowait()
                if quoi == "journal":
                    self.ecrire(x)
                elif quoi == "avance":
                    e, v = x
                    for i in range(e):
                        self.barres[i]["value"] = 1.0
                        self.l_etapes[i].config(text="✔  " + ETAPES[i], foreground="#26a269")
                    self.barres[e]["value"] = v
                    self.l_etapes[e].config(text="▶  " + ETAPES[e], foreground="#1a5fb4")
                elif quoi == "fini":
                    for b, l, nom in zip(self.barres, self.l_etapes, ETAPES):
                        b["value"] = 1.0
                        l.config(text="✔  " + nom, foreground="#26a269")
                    self.fin_calcul()
                    self.afficher_modele()
                elif quoi == "annule":
                    self.ecrire("Calcul annulé.")
                    self.fin_calcul()
                elif quoi == "erreur":
                    self.ecrire("ERREUR : " + x[0])
                    with open(os.path.join(self.travail, "erreur.txt"), "w", encoding="utf-8") as fe:
                        fe.write(x[1])
                    self.fin_calcul()
                    messagebox.showerror("Calcul arrêté", x[0])
                elif quoi == "etat_plateau":
                    self.afficher_etat(x)
                elif quoi == "erreur_plateau":
                    self.l_etat.config(text="Plateau injoignable : " + x[:120] +
                                       "\nVérifie qu'il est allumé et sur le même Wi-Fi que le PC (ou essaie son adresse IP).",
                                       foreground="#c01c28")
                    self.b_tour.state(["!disabled"])
                elif quoi == "tour":
                    t = max(1, x.get("photoTotal") or 1)
                    self.p_tour["value"] = 100 * (x.get("photoNum") or 0) / t
                    self.l_tour.config(text=f"Photo {x.get('photoNum')} / {t}  —  angle {x.get('angle')}°")
                    self.afficher_etat(x)
                elif quoi == "tour_fini":
                    self.p_tour["value"] = 100
                    self.b_tour.state(["!disabled"])
                    self.passe += 1
                    self.maj_passe()
        except queue.Empty:
            pass
        self.after(150, self.lire_file)

    def fin_calcul(self):
        self.b_calcul.state(["!disabled"])
        self.b_annuler.state(["disabled"])

    def quitter(self):
        self.sauver_reglages()
        if self.calcul:
            self.calcul.annuler()
        self.destroy()


def main():
    Appli().mainloop()
