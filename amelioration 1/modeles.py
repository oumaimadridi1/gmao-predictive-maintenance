#L'autoencodeur AE 
import numpy as np
import tensorflow as tf
keras = tf.keras
layers = keras.layers

def construire_ae(d=4, cache=16, latent=2):
    entree = keras.Input(shape=(d,))
    h = layers.Dense(cache, activation="tanh")(entree)      # encodeur
    z = layers.Dense(latent)(h)                              # le résumé (2 nombres)
    h2 = layers.Dense(cache, activation="tanh")(z)           # décodeur
    sortie = layers.Dense(d)(h2)                             # 4 mesures reconstruites
    return keras.Model(entree, sortie)

def perte_reconstruction(y_vrai, y_pred):
    # somme des carrés des écarts sur les 4 capteurs
    return tf.reduce_sum(tf.square(y_vrai - y_pred), axis=-1)

#--3-- Définir comment on note et on évalue un modèle avant de les entrainer
from sklearn.metrics import roc_auc_score, average_precision_score, roc_curve

SECONDES_PAR_HEURE = 3600

def evaluer(score_val, score_test, y):
    """score_val : scores sur val (normal)
       score_test : scores sur test
       y : 0/1, la vérité sur test"""
    res = {}

    # --- métriques sans seuil ---
    res["AUC"] = roc_auc_score(y, score_test)
    res["AP"] = average_precision_score(y, score_test)
    fpr, tpr, _ = roc_curve(y, score_test)
    res["Rappel@FPR1%"] = float(np.interp(0.01, fpr, tpr))

    # --- métriques avec seuil ---
    normal = score_test[y == 0]
    for nom, q in (("p95", 95), ("p99", 99)):
        seuil = np.percentile(score_val, q)       # Seuil réglé sur val
        alerte = score_test > seuil               # True = alerte
        vp = (alerte & (y == 1)).sum()            # Compte les cas où le modèle sonne et où c’est un vrai défaut
        fp = (alerte & (y == 0)).sum()
        precision = vp / max(vp + fp, 1)
        rappel = vp / max((y == 1).sum(), 1)
        res[f"Précision@{nom}"] = precision
        res[f"Rappel@{nom}"] = rappel
        res[f"F1@{nom}"] = 2 * precision * rappel / max(precision + rappel, 1e-9)
        res[f"FA/h@{nom}"] = (normal > seuil).mean() * SECONDES_PAR_HEURE
    return res
def score_ae(model, X):
    X_rec = model.predict(X, verbose=0)
    return ((X - X_rec) ** 2).sum(axis=1)

class Echantillonnage(layers.Layer):
    """Tire un point z au hasard dans la zone (moyenne, incertitude)."""
    def call(self, inputs):
        mu, log_var = inputs
        eps = tf.random.normal(tf.shape(mu))
        return mu + tf.exp(0.5 * log_var) * eps

class PenaliteKL(layers.Layer):
    """Ajoute la pénalité β × KL à la perte, et laisse passer mu inchangé."""
    def __init__(self, beta=0.05, **kwargs):
        super().__init__(**kwargs)
        self.beta = beta
    def call(self, inputs):
        mu, log_var = inputs
        kl = -0.5 * tf.reduce_sum(1 + log_var - tf.square(mu) - tf.exp(log_var), axis=-1)
        self.add_loss(self.beta * tf.reduce_mean(kl))
        return mu

def construire_vae(d=4, cache=16, latent=2, beta=0.05):
    entree = keras.Input(shape=(d,))
    h = layers.Dense(cache, activation="tanh")(entree)           # encodeur
    mu_brut = layers.Dense(latent)(h)                            # centre de la zone
    log_var = layers.Dense(latent)(h)                            # largeur de la zone
    mu = PenaliteKL(beta)([mu_brut, log_var])                    # pénalité KL
    z = Echantillonnage()([mu, log_var])                         # point tiré au hasard
    dec1 = layers.Dense(cache, activation="tanh")                # décodeur (couches gardées
    dec2 = layers.Dense(d)                                       #  pour les réutiliser)
    vae = keras.Model(entree, dec2(dec1(z)))
    # modèle de scoring : même décodeur, mais en partant du centre (sans hasard)
    scoring = keras.Model(entree, dec2(dec1(mu_brut)))
    return vae, scoring

