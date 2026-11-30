"""
Générateur de données de convoyeur (simulation) - VERSION 2 : ajoute les colonnes
vitesse (0.5 / 0.9 / 1.2 m/s) et charge (0 vide / 1 légère / 2 lourde).
Les 4 premières colonnes sont IDENTIQUES à la version 1.
Fourni pour l'étape 2 : vous ne le modifiez pas, vous l'utilisez.

make_dataset(seed) renvoie :
  train : DataFrame, 6 h de fonctionnement NORMAL (1 ligne = 1 seconde)
  val   : DataFrame, 2 h de fonctionnement NORMAL (pour régler le seuil)
  test  : DataFrame, 4 h avec 6 défauts cachés
  y     : tableau 0/1 (1 = défaut en cours) de la même longueur que test
  faults: liste des défauts injectés (type, début, fin, sévérité)
"""
import numpy as np
import pandas as pd

FEATURES = ["temperature", "vibration", "bruit", "courant"]
FAULTS = ["desequilibre", "roulement", "courroie", "blocage"]
SECONDS_PER_HOUR = 3600


# ----------------------------------------------------------------------------
# 1. Données simulées
# ----------------------------------------------------------------------------
def _simulate(regimes, durations, faults, rng):
    """regimes: liste (vitesse, charge); durations: secondes; faults: liste
    (type, début, fin, sévérité). Renvoie un DataFrame + labels."""
    n = int(sum(durations))
    speed = np.concatenate([np.full(d, r[0]) for r, d in zip(regimes, durations)])
    load = np.concatenate([np.full(d, r[1]) for r, d in zip(regimes, durations)])
    sev = {f: np.zeros(n) for f in FAULTS}
    label = np.zeros(n, dtype=int)
    for f, a, b, k in faults:
        ramp = np.clip(np.linspace(0, 1.5, b - a), 0, 1) * k   # montée progressive
        sev[f][a:b] = ramp
        label[a:b] = (ramp >= 0.3 * k).astype(int)

    def ar(scale, phi=0.9):
        e = rng.normal(0, scale, n)
        x = np.zeros(n)
        for i in range(1, n):
            x[i] = phi * x[i - 1] + e[i]
        return x

    vib = 1.2 + 1.0 * speed + 0.25 * load + ar(0.05)
    vib += (rng.random(n) < 0.002) * rng.uniform(0.3, 0.8, n)        # chocs colis
    noise = 62 + 6 * speed + 1.5 * load + ar(0.35)
    cur = 2.5 + 1.2 * speed + 1.0 * load + ar(0.06)
    temp_target = 32 + 6 * speed + 2.5 * load
    temp = np.zeros(n)
    temp[0] = temp_target[0]
    tn = rng.normal(0, 0.05, n)
    # effets des défauts
    d, r, c, bl = (sev[f] for f in FAULTS)
    vib += 1.5 * d + 1.2 * r + 0.5 * c + 0.4 * bl
    noise += 2.0 * d + 5.0 * r + 4.0 * c
    cur += 0.1 * d + 0.3 * r + 0.8 * c + 2.5 * bl
    temp_target = temp_target + 10 * r + 8 * bl
    for i in range(1, n):                                   # inertie thermique
        temp[i] = temp[i - 1] + (temp_target[i] - temp[i - 1]) / 300 + tn[i]
    df = pd.DataFrame({"temperature": temp, "vibration": vib,
                       "bruit": noise, "courant": cur,
                       "vitesse": speed, "charge": load.astype(float)})
    return df, label


def make_dataset(seed):
    rng = np.random.default_rng(seed)
    combos = [(s, l) for s in (0.5, 0.9, 1.2) for l in (0, 1, 2)]
    # entraînement : 6 h normal, chaque régime 40 min
    order = rng.permutation(len(combos))
    tr_reg = [combos[i] for i in order]
    tr, _ = _simulate(tr_reg, [2400] * 9, [], rng)
    # validation : 2 h normal, régimes de 10 min
    va_reg = [combos[i] for i in rng.integers(0, 9, 12)]
    va, _ = _simulate(va_reg, [600] * 12, [], rng)
    # test : 4 h, 6 défauts de 5 à 10 min répartis dans l'heure
    te_reg = [combos[i] for i in rng.integers(0, 9, 24)]
    dur = [600] * 24
    faults, types = [], rng.permutation(FAULTS * 2)[:6]
    for j, f in enumerate(types):
        start = j * 2400 + int(rng.integers(300, 1200))
        length = int(rng.integers(300, 600))
        faults.append((f, start, start + length, float(rng.uniform(0.4, 1.0))))
    te, y = _simulate(te_reg, dur, faults, rng)
    return tr, va, te, y, faults



if __name__ == "__main__":
    train, val, test, y, faults = make_dataset(seed=0)
    print("train:", train.shape, "| val:", val.shape, "| test:", test.shape)
    print("part de défauts dans test :", round(y.mean() * 100, 1), "%")
    print(train.describe().round(2))
    print("défauts injectés :", faults)