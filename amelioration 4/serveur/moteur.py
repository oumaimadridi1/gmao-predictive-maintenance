"""L'IA : transforme chaque mesure en niveau d'alerte (règle des améliorations 2 et 3)."""
import numpy as np

COLONNES = ["temperature", "vibration", "bruit", "courant", "vitesse", "charge"]


def calibrer(normal_app, normal_val):
    """Apprend le « normal » (6 h), puis fixe le seuil sur la validation (2 h)."""
    mediane = np.median(normal_app, axis=0)
    dispersion = np.percentile(normal_app, 75, axis=0) - np.percentile(normal_app, 25, axis=0)
    z = (normal_app - mediane) / dispersion
    reglages = {"mediane": mediane, "dispersion": dispersion, "moyenne": z.mean(axis=0),
                "inv_cov": np.linalg.pinv(np.cov(z.T)), "seuil": 1.0}

    m = Moteur(reglages)
    m.silence_actif = False  # le seuil se calcule sur tous les points, comme à l'amélioration 3
    lisses = [m.traiter(ligne)["lisse"] for ligne in normal_val]
    reglages["seuil"] = float(np.percentile(lisses, 99))
    return reglages


class Moteur:
    def __init__(self, reglages):
        self.r = reglages
        self.seuil = reglages["seuil"]
        self.lisse = None
        self.regime = None
        self.silence = 0
        self.silence_actif = True

    def traiter(self, mesure):
        """mesure = [temperature, vibration, bruit, courant, vitesse, charge]"""
        # 1. Score : distance de Mahalanobis (écart au normal, régime compris)
        z = (np.asarray(mesure) - self.r["mediane"]) / self.r["dispersion"] - self.r["moyenne"]
        score = float(z @ self.r["inv_cov"] @ z)

        # 2. Lissage : moyenne mobile exponentielle sur 30 s
        alpha = 2 / (30 + 1)
        self.lisse = score if self.lisse is None else alpha * score + (1 - alpha) * self.lisse

        # 3. Silence de 180 s après un changement de vitesse ou de charge
        regime = (mesure[4], mesure[5])
        if self.silence_actif and self.regime is not None and regime != self.regime:
            self.silence = 180
        self.regime = regime

        # 4. Niveau : avertissement au-dessus du seuil, critique au-dessus de 2 x seuil
        if self.silence > 0:
            self.silence -= 1
            niveau = "normal"
        elif self.lisse > 2 * self.seuil:
            niveau = "critique"
        elif self.lisse > self.seuil:
            niveau = "avertissement"
        else:
            niveau = "normal"

        # 5. Indice de santé : 100 = sain, 50 = seuil, 0 = 2 x seuil
        sante = round(max(0, min(100, 100 * (1 - self.lisse / (2 * self.seuil)))))
        return {"lisse": self.lisse, "niveau": niveau, "sante": sante, "silence": self.silence}
