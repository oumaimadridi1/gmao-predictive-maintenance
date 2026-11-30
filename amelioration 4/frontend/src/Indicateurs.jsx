import { useEffect, useState } from "react";
import { api } from "./api.js";

export default function Indicateurs() {
  const [k, setK] = useState(null);
  useEffect(() => { api("/api/indicateurs").then(setK); }, []);
  if (!k) return <h1>Indicateurs</h1>;

  const cartes = [
    ["MTBF", k.mtbf, "h", "Temps moyen entre deux pannes", "temps de fonctionnement ÷ nombre de pannes"],
    ["MTTR", k.mttr, "min", "Temps moyen de réparation", "durée des réparations ÷ nombre de pannes"],
    ["Disponibilité", k.disponibilite, "%", "Part du temps sans arrêt", "(temps d'ouverture − arrêts) ÷ temps d'ouverture"],
    ["Pannes", k.pannes, "", "Interventions clôturées", "hors fausses alertes et entretiens préventifs"],
    ["Alertes", k.alertes, "", "Déclenchées par l'IA", "avertissements et critiques"],
  ];
  return (
    <>
      <h1>Indicateurs · 30 derniers jours</h1>
      <div className="grille-3">
        {cartes.map(([nom, valeur, unite, sens, formule]) => (
          <div className="carte" key={nom}>
            <div className="libelle">{nom}</div>
            <div className="chiffre grand">{valeur ?? "—"} <small>{unite}</small></div>
            <div>{sens}</div>
            <div className="aide">{formule}</div>
          </div>
        ))}
      </div>
      <p className="aide">Temps d'ouverture du convoyeur : 30 jours × 16 h = 480 h.</p>
    </>
  );
}
