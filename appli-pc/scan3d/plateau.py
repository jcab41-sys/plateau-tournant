"""Dialogue avec le plateau tournant (page web de l'ESP32-C3)."""
import json
import urllib.request
import urllib.parse

MODE_ARRET_PHOTO = 1


class Plateau:
    def __init__(self, adresse="plateau.local"):
        self.adresse = adresse.strip().replace("http://", "").strip("/")

    def _url(self, chemin):
        return f"http://{self.adresse}{chemin}"

    def _get(self, chemin, delai=4):
        with urllib.request.urlopen(self._url(chemin), timeout=delai) as r:
            return json.loads(r.read().decode("utf-8", "replace"))

    def etat(self):
        return self._get("/etat")

    def regler(self, **reglages):
        data = urllib.parse.urlencode(reglages).encode()
        req = urllib.request.Request(self._url("/reglages"), data=data, method="POST")
        with urllib.request.urlopen(req, timeout=4) as r:
            return json.loads(r.read().decode("utf-8", "replace"))

    def action(self, c):
        return self._get("/action?c=" + c)

    def lancer_tour(self, photos):
        """Un tour complet en mode « arrêt photo » : le plateau s'arrête, déclenche, repart."""
        self.regler(mode=MODE_ARRET_PHOTO, photos=photos, tours=1)
        return self.action("start")

    def arreter(self):
        return self.action("stop")
