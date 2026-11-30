"""
Outils de l'amélioration 3 : transformer un SCORE d'anomalie en ALERTE fiable.
Fourni pour vous éviter d'écrire la mécanique ; vous, vous testez et comparez les règles.

Fonctions :
  score_mahalanobis_B(train, val, test)  -> score du modèle final (Mahalanobis + régime)
  seuil_et_score(sv, st, span, q)        -> score lissé du test et seuil (calculé sur val)
  regle(sv, st, span, q, N, te, masque)  -> tableau d'alertes (True / False par seconde)
  deux_niveaux(sv, st, te)               -> alerte d'avertissement, alerte critique, seuil, score lissé
  evenements(alerte)                     -> liste des ÉVÉNEMENTS d'alerte (début, fin)
  evaluer_regle(alerte, y, faults)       -> fausses alertes/h, taux de détection, délai (s)
"""
import numpy as np
import pandas as pd
from sklearn.preprocessing import RobustScaler

MESURES = ["temperature", "vibration", "bruit", "courant"]


def score_mahalanobis_B(train, val, test):
    """Modèle final : distance de Mahalanobis sur 4 mesures + vitesse + charge (jeu B)."""
    cols = MESURES + ["vitesse", "charge"]
    sc = RobustScaler().fit(train[cols].values)              # appris sur train seulement
    Xtr, Xva, Xte = (sc.transform(d[cols].values) for d in (train, val, test))
    mu = Xtr.mean(axis=0)
    cov_inv = np.linalg.pinv(np.cov(Xtr.T))
    f = lambda X: np.einsum("ij,jk,ik->i", X - mu, cov_inv, X - mu)
    return f(Xva), f(Xte)


def lisser(score, span):
    """Moyenne mobile exponentielle (EWMA) : span = durée de lissage en secondes."""
    return pd.Series(score).ewm(span=span, adjust=False).mean().values


def persistance(alerte, N):
    """Garde l'alerte seulement après N secondes consécutives au-dessus du seuil."""
    if N <= 1:
        return alerte
    return np.convolve(alerte.astype(int), np.ones(N, int))[:len(alerte)] >= N


def masque_regime(df, duree):
    """True pendant `duree` secondes après chaque changement de vitesse ou de charge."""
    chg = np.flatnonzero((df["vitesse"].diff().fillna(0) != 0) | (df["charge"].diff().fillna(0) != 0))
    m = np.zeros(len(df), bool)
    for c in chg:
        m[c:c + duree] = True
    return m


def seuil_et_score(sv, st, span=1, q=99):
    """Lisse val et test, puis fixe le seuil au percentile q de val (le normal)."""
    a_v = lisser(sv, span) if span > 1 else sv
    a_t = lisser(st, span) if span > 1 else st
    return a_t, np.percentile(a_v, q)


def regle(sv, st, span=1, q=99, N=1, te=None, masque=0):
    """Alerte = score (lissé) > seuil, pendant au moins N secondes, hors temporisation."""
    a_t, seuil = seuil_et_score(sv, st, span, q)
    alerte = persistance(a_t > seuil, N)
    if masque:
        alerte = alerte & ~masque_regime(te, masque)
    return alerte


def deux_niveaux(sv, st, te, span=30, q=99, masque=180, mult=2):
    """Avertissement : score lissé > seuil (percentile q de val).
       Critique      : score lissé > mult x seuil. Temporisation après changement de régime."""
    a_t, seuil = seuil_et_score(sv, st, span, q)
    m = masque_regime(te, masque)
    return (a_t > seuil) & ~m, (a_t > mult * seuil) & ~m, seuil, a_t


def evenements(alerte, ecart=60):
    """Regroupe les secondes d'alerte en événements (fusion si moins de `ecart` s d'écart)."""
    idx = np.flatnonzero(alerte)
    if len(idx) == 0:
        return []
    ev, d, f = [], idx[0], idx[0]
    for i in idx[1:]:
        if i - f <= ecart:
            f = i
        else:
            ev.append((d, f)); d = f = i
    ev.append((d, f))
    return ev


def evaluer_regle(alerte, y, faults):
    """FA/h : fausses alertes (événements) par heure de fonctionnement normal.
       détection : part des défauts qui ont déclenché au moins une alerte.
       délai (s) : temps médian entre l'apparition nette du défaut et la 1re alerte."""
    n = len(y)
    zones = [(a, b + 300) for (_, a, b, _) in faults]          # défaut + 5 min de récupération
    ev = evenements(alerte)
    fausses = [e for e in ev if not any(a <= e[0] <= b for a, b in zones)]
    heures_normales = (n - sum(b - a for a, b in zones)) / 3600
    detectes, delais = 0, []
    for (_, a, b, _) in faults:
        debut_net = a + int(np.argmax(y[a:b] == 1))
        hit = np.flatnonzero(alerte[a:b])
        if len(hit):
            detectes += 1
            delais.append(max(0, a + hit[0] - debut_net))
    return {"FA/h": len(fausses) / heures_normales,
            "détection": detectes / len(faults),
            "délai (s)": float(np.median(delais)) if delais else np.nan}