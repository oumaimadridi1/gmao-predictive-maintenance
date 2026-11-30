# Predictive maintenance (CMMS) for a parcel conveyor: critique and improvement

Master's project (RAIA, ISET Bizerte). The case is a parcel-sorting conveyor at La Poste Tunisienne.

The original project monitors a conveyor belt with four sensors (temperature, vibration, noise, motor current) and an AI model that raises an alert when measurements drift away from normal operation. I reviewed it and found four weaknesses. This repository tests one improvement per weakness on a **simulated conveyor**, and backs each one with numbers.

## Results at a glance

| # | Question | What I did | Result |
|---|---|---|---|
| 1 | Is the original VAE model the right choice? | Compared 6 models on the same data, over 8 simulations | 4 models tie at AUC ≈ 0.80. The VAE is not better, so the simpler **Mahalanobis distance** is kept |
| 2 | Does telling the model what the machine is doing help? | Added the operating regime (belt speed and load) as inputs | AUC **0.81 → 0.97**, a proven gain in all 8 simulations |
| 3 | How can false alarms be avoided? | 30 s smoothing, 99th percentile threshold, 3 min silence after each regime change | **8.6 → 0.27** false alarms per hour on unseen simulations, with 96 % of faults detected |
| 4 | How would technicians use it? | Dashboard with automatic work orders, history, MTBF/MTTR and user roles | Full chain from sensor reading to work order |

## Repository structure

```
amelioration 1/    Model comparison (z-score, Mahalanobis, PCA, Isolation Forest, autoencoder, VAE)
amelioration 2/    Effect of the operating regime on detection (5 input sets, ablation study)
amelioration 3/    Reliable alert rule (smoothing, threshold, silence after regime change, 2 levels)
amelioration 4/    Dashboard: serveur/ (FastAPI server) + frontend/ (React interface), simulation only
requirements.txt   Python libraries
```

Each improvement folder contains its own data generator (`donnees_convoyeur*.py`), its notebook and the saved figures.

## Simulated data

The real conveyor data was not available, so a simulator produces the same four measurements at one per second. It covers 9 operating regimes (3 speeds × 3 loads) and 4 progressive fault types: imbalance, worn bearing, loose belt and partial blockage. Because the fault positions are known, every model can be scored objectively.

> The results show a method and an order of magnitude, not a proof on the real machine.

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
```

## Running

**Improvements 1 to 3:** open the notebooks in Jupyter or VS Code.
- `amelioration 1/travail.ipynb`
- `amelioration 2/travail.ipynb`
- `amelioration 3/alerte.ipynb`

**Improvement 4 (dashboard):**
```bash
cd "amelioration 4/serveur"
python outils/historique_demo.py   # optional, run once: adds example interventions for the indicators
uvicorn app:app
```
Then open http://localhost:8000.

| Account | Password | Can |
|---|---|---|
| `operateur` | `operateur123` | view status, report a problem |
| `technicien` | `technicien123` | also take and close work orders |
| `responsable` | `responsable123` | everything, plus restart the simulation and download a backup |

The simulation replays 1 h 30 of operation at ×30 speed, so a full demo lasts about 3 minutes and contains 3 faults. When an alert becomes critical, a work order is created automatically.

**Check that the dashboard applies exactly the rule from improvement 3:**
```bash
python outils/verifier_moteur.py
```

## Limitations

- All results come from simulated data, and the faults were designed by me.
- The operating regime is assumed to be known. On a real conveyor it must be measured, for example from the speed drive and a load sensor.
- The health index (0 to 100) describes the current state. It is not a remaining-useful-life prediction.
- The system has not been tested on the real conveyor.

## Tech stack

Python · NumPy · pandas · scikit-learn · TensorFlow/Keras · FastAPI · SQLite · React (Vite)

## Author

Dridi Oumaima, Master's in Advanced Robotics and Artificial Intelligence, ISET Bizerte, 2026
