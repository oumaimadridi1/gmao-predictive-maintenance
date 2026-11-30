"""La surveillance : rejoue le convoyeur simulé, passe chaque mesure à l'IA,
ouvre les alertes et crée un ordre de travail au niveau critique."""
import threading
import time
from collections import deque

import numpy as np

import gmao
from donnees_convoyeur_v2 import _simulate, make_dataset
from moteur import COLONNES, Moteur, calibrer

VITESSE = 30  # 30 secondes simulées par seconde réelle : 1 h 30 en 3 minutes

# Scénario : 9 régimes de 10 min (vitesse, charge) et 3 défauts (type, début, fin, gravité)
REGIMES = [(0.9, 1), (1.2, 2), (0.5, 0), (0.9, 2), (1.2, 1), (0.5, 1), (0.9, 0), (1.2, 2), (0.5, 2)]
DUREES = [600] * 8 + [700]
DEFAUTS = [("desequilibre", 700, 1150, 0.9), ("roulement", 2450, 2950, 0.9), ("blocage", 4250, 4700, 0.8)]


class Surveillance:
    def __init__(self):
        # Calibrage, comme à l'amélioration 3 : 6 h d'apprentissage + 2 h de validation
        train, val, *_ = make_dataset(seed=0)
        self.reglages = calibrer(train[COLONNES].values, val[COLONNES].values)
        self.lancer()
        threading.Thread(target=self.boucle, daemon=True).start()

    def lancer(self):
        """(Re)démarre le scénario depuis le début."""
        donnees, _ = _simulate(REGIMES, DUREES, DEFAUTS, np.random.default_rng(3))
        self.donnees = donnees[COLONNES].values
        self.moteur = Moteur(self.reglages)
        self.position, self.derniere, self.alerte, self.calme = 0, None, None, 0
        self.courbe = deque(maxlen=900)  # les 15 dernières minutes

    def boucle(self):
        while True:
            for mesure in self.donnees[self.position:self.position + VITESSE]:
                self.traiter(mesure)
            self.position = min(self.position + VITESSE, len(self.donnees))
            time.sleep(1)

    def traiter(self, mesure):
        r = self.moteur.traiter(mesure)
        self.derniere = {**dict(zip(COLONNES, mesure.round(2).tolist())), **r}
        self.courbe.append([round(r["lisse"], 2), r["niveau"]])

        if r["niveau"] == "normal":
            if r["silence"] == 0:
                self.calme += 1
            if self.alerte and self.calme == 60:  # 60 s de vrai retour au normal : l'alerte se ferme
                gmao.executer("UPDATE alertes SET fin = ? WHERE id = ?", (gmao.maintenant(), self.alerte))
                self.alerte = None
            return
        self.calme = 0
        if not self.alerte:  # premier dépassement : une alerte s'ouvre
            self.alerte = gmao.executer("INSERT INTO alertes (debut, niveau) VALUES (?, ?)",
                                        (gmao.maintenant(), r["niveau"]))
        if r["niveau"] == "critique":
            gmao.alerte_critique(self.alerte, self.derniere)

    def etat(self):
        return {"derniere": self.derniere, "courbe": list(self.courbe), "seuil": round(self.reglages["seuil"], 2),
                "position": self.position, "total": len(self.donnees)}
