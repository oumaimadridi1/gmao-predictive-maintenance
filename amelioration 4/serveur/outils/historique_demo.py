import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gmao  

gmao.initialiser()
INTERVENTIONS = [ 
    (25, "Courroie", "Courroie desserrée", 45, 50),
    (20, "Roulements", "Roulement usé", 95, 110),
    (14, "Capteurs", "Fausse alerte", 15, 0),
    (9, "Tapis et rouleaux", "Blocage partiel", 25, 30),
    (4, "Moteur", "Déséquilibre", 70, 80),
]
for jours, organe, cause, duree, arret in INTERVENTIONS:
    jour = (datetime.now() - timedelta(days=jours)).replace(microsecond=0).isoformat()
    numero = gmao.creer_ordre("Intervention (démo)", "manuelle", "Donnée de démonstration.", jour)
    gmao.executer("UPDATE ordres SET statut = 'cloture', technicien = 'technicien', cloture_le = ?, organe = ?, "
                  "cause = ?, duree_min = ?, arret_min = ? WHERE numero = ?", (jour, organe, cause, duree, arret, numero))
print("Historique de démonstration ajouté.")
