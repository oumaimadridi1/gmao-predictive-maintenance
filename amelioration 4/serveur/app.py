import hashlib
import hmac
import secrets
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import gmao
from simulation import Surveillance

gmao.initialiser()
surveillance = Surveillance()
app = FastAPI()

# ---------- Sécurité : jeton signé et rôles ----------
CLE = secrets.token_bytes(32)
NIVEAUX = {"operateur": 1, "technicien": 2, "responsable": 3}


def signer(texte):
    return hmac.new(CLE, texte.encode(), hashlib.sha256).hexdigest()


def role(minimum):
    """À mettre sur une route : refuse l'accès si le rôle est insuffisant."""
    def verifier(authorization: str = Header("")):
        identifiant, role_compte, signature = (authorization.split(":") + ["", "", ""])[:3]
        if not hmac.compare_digest(signature, signer(identifiant + ":" + role_compte)):
            raise HTTPException(401, "Veuillez vous connecter.")
        if NIVEAUX[role_compte] < NIVEAUX[minimum]:
            raise HTTPException(403, "Action non autorisée pour votre rôle.")
        return identifiant
    return verifier


class Connexion(BaseModel):
    identifiant: str
    mot_de_passe: str


@app.post("/api/connexion")
def connexion(d: Connexion):
    compte = gmao.lire("SELECT * FROM comptes WHERE identifiant = ? AND mot_de_passe = ?",
                       (d.identifiant, gmao.hacher(d.mot_de_passe)))
    if not compte:
        raise HTTPException(401, "Identifiant ou mot de passe incorrect.")
    c = compte[0]
    jeton = f"{c['identifiant']}:{c['role']}:{signer(c['identifiant'] + ':' + c['role'])}"
    return {"jeton": jeton, "nom": c["nom"], "role": c["role"]}


# ---------- Supervision ----------
@app.get("/api/etat")
def etat(qui=Depends(role("operateur"))):
    return {**surveillance.etat(),
            "alertes": gmao.lire("SELECT * FROM alertes ORDER BY id DESC LIMIT 5"),
            "ordres_ouverts": len(gmao.lire("SELECT id FROM ordres WHERE statut != 'cloture'"))}


@app.post("/api/relancer")
def relancer(qui=Depends(role("responsable"))):
    surveillance.lancer()


# ---------- Ordres de travail ----------
class Signalement(BaseModel):
    titre: str


class Cloture(BaseModel):
    organe: str
    cause: str
    duree_min: float
    arret_min: float


@app.get("/api/ordres")
def ordres(qui=Depends(role("operateur"))):
    return gmao.lire("SELECT * FROM ordres ORDER BY id DESC")


@app.post("/api/ordres")
def signaler(d: Signalement, qui=Depends(role("operateur"))):
    gmao.creer_ordre(d.titre, "manuelle", f"Signalé par {qui}.")


@app.post("/api/ordres/{id}/prendre")
def prendre(id: int, qui=Depends(role("technicien"))):
    gmao.executer("UPDATE ordres SET statut = 'en_cours', technicien = ? WHERE id = ?", (qui, id))


@app.post("/api/ordres/{id}/cloturer")
def cloturer(id: int, d: Cloture, qui=Depends(role("technicien"))):
    gmao.executer("UPDATE ordres SET statut = 'cloture', cloture_le = ?, organe = ?, cause = ?, duree_min = ?, "
                  "arret_min = ? WHERE id = ?", (gmao.maintenant(), d.organe, d.cause, d.duree_min, d.arret_min, id))


# ---------- Indicateurs et sauvegarde ----------
@app.get("/api/indicateurs")
def indicateurs(qui=Depends(role("operateur"))):
    return gmao.indicateurs()


@app.get("/api/sauvegarde")
def sauvegarde(qui=Depends(role("responsable"))):
    fichier = gmao.sauvegarder()
    return FileResponse(fichier, filename=fichier.name)


# ---------- Le tableau de bord (construit par « npm run build ») ----------
app.mount("/", StaticFiles(directory=Path(__file__).parent.parent / "frontend" / "dist", html=True), name="page")
