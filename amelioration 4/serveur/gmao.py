import hashlib
import shutil
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path

BASE = Path(__file__).parent / "gmao.db"


def executer(requete, params=()):
    with closing(sqlite3.connect(BASE)) as c, c:
        return c.execute(requete, params).lastrowid


def lire(requete, params=()):
    with closing(sqlite3.connect(BASE)) as c:
        c.row_factory = sqlite3.Row
        return [dict(ligne) for ligne in c.execute(requete, params)]


def maintenant():
    return datetime.now().isoformat(timespec="seconds")


def hacher(mot_de_passe):
    """Le mot de passe n'est jamais stocké en clair."""
    return hashlib.sha256(("gmao-sel-" + mot_de_passe).encode()).hexdigest()


def initialiser():
    executer("CREATE TABLE IF NOT EXISTS comptes (identifiant TEXT PRIMARY KEY, nom TEXT, role TEXT, mot_de_passe TEXT)")
    executer("CREATE TABLE IF NOT EXISTS alertes (id INTEGER PRIMARY KEY, debut TEXT, fin TEXT, niveau TEXT, ordre TEXT)")
    executer("""CREATE TABLE IF NOT EXISTS ordres (id INTEGER PRIMARY KEY, numero TEXT, origine TEXT, titre TEXT,
                description TEXT, statut TEXT, cree_le TEXT, technicien TEXT, cloture_le TEXT,
                organe TEXT, cause TEXT, duree_min REAL, arret_min REAL)""")
    for identifiant, nom, role in [("operateur", "Opérateur", "operateur"),
                                   ("technicien", "Technicien", "technicien"),
                                   ("responsable", "Responsable", "responsable")]:
        executer("INSERT OR IGNORE INTO comptes VALUES (?, ?, ?, ?)",
                 (identifiant, nom, role, hacher(identifiant + "123")))


def creer_ordre(titre, origine, description="", cree_le=None):
    numero = f"OT-{len(lire('SELECT id FROM ordres')) + 1:03d}"
    executer("INSERT INTO ordres (numero, origine, titre, description, statut, cree_le) VALUES (?, ?, ?, ?, 'ouvert', ?)",
             (numero, origine, titre, description, cree_le or maintenant()))
    return numero


def alerte_critique(alerte_id, mesure):
    """Alerte critique : un ordre de travail est créé, sauf si un ordre automatique est déjà ouvert."""
    if lire("SELECT ordre FROM alertes WHERE id = ?", (alerte_id,))[0]["ordre"]:
        return
    ouvert = lire("SELECT numero FROM ordres WHERE origine = 'alerte' AND statut != 'cloture'")
    numero = ouvert[0]["numero"] if ouvert else creer_ordre(
        "Alerte critique : inspecter le convoyeur", "alerte",
        f"Courant {mesure['courant']} A, vibration {mesure['vibration']} mm/s, "
        f"température {mesure['temperature']} °C, bruit {mesure['bruit']} dB.")
    executer("UPDATE alertes SET niveau = 'critique', ordre = ? WHERE id = ?", (numero, alerte_id))


def indicateurs(jours=30, heures_par_jour=16):
    depuis = (datetime.now() - timedelta(days=jours)).isoformat()
    # Une panne = un ordre clôturé, sauf fausse alerte et entretien préventif
    pannes = lire("SELECT * FROM ordres WHERE statut = 'cloture' AND cree_le >= ? "
                   "AND cause NOT IN ('Fausse alerte', 'Entretien préventif')", (depuis,))
    ouverture = jours * heures_par_jour                    # heures d'ouverture du convoyeur
    arret = sum(p["arret_min"] for p in pannes) / 60       # heures d'arrêt
    n = len(pannes)
    return {
        "mtbf": round((ouverture - arret) / n, 1) if n else None,           # heures
        "mttr": round(sum(p["duree_min"] for p in pannes) / n) if n else None,  # minutes
        "disponibilite": round(100 * (ouverture - arret) / ouverture, 1),   # %
        "pannes": n,
        "alertes": len(lire("SELECT id FROM alertes WHERE debut >= ?", (depuis,))),
    }


def sauvegarder():
    """Copie datée de la base de données."""
    copie = BASE.with_name(f"sauvegarde_{datetime.now():%Y-%m-%d_%Hh%M}.db")
    shutil.copy(BASE, copie)
    return copie
