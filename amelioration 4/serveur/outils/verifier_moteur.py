import sys
from pathlib import Path

import numpy as np

ici = Path(__file__).resolve()
sys.path.insert(0, str(ici.parents[1]))                    
sys.path.insert(0, str(ici.parents[4] / "amelioration 3"))  
import outils_alerte  # noqa: E402
from donnees_convoyeur_v2 import make_dataset  
from moteur import COLONNES, Moteur, calibrer  

for graine in range(8):
    train, val, test, y, defauts = make_dataset(graine)
    # Référence : le code de l'amélioration 3
    sv, st = outils_alerte.score_mahalanobis_B(train, val, test)
    avert, crit, _, _ = outils_alerte.deux_niveaux(sv, st, test)
    attendu = np.where(crit, "critique", np.where(avert, "avertissement", "normal"))
    # Tableau de bord : une mesure à la fois
    m = Moteur(calibrer(train[COLONNES].values, val[COLONNES].values))
    obtenu = np.array([m.traiter(ligne)["niveau"] for ligne in test[COLONNES].values])
    print(f"simulation {graine} : {(obtenu != attendu).sum()} différence sur {len(test)} secondes")
