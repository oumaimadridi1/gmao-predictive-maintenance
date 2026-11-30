import { useEffect, useState } from "react";
import { api, heure } from "./api.js";

const ETATS = {
  normal: ["ok", "Tout va bien", "Le convoyeur fonctionne normalement."],
  avertissement: ["attention", "À surveiller", "Les mesures s'écartent du normal."],
  critique: ["danger", "Intervention nécessaire", "Un ordre de travail a été créé."],
};
const MESURES = [["temperature", "Température", "°C"], ["vibration", "Vibration", "mm/s"],
  ["bruit", "Bruit", "dB"], ["courant", "Courant", "A"]];
const CHARGES = ["à vide", "légère", "lourde"];

export default function Supervision() {
  const [e, setE] = useState(null);

  useEffect(() => {  // on redemande l'état au serveur chaque seconde
    const minuteur = setInterval(() => api("/api/etat").then(setE), 1000);
    return () => clearInterval(minuteur);
  }, []);
  if (!e?.derniere) return <h1>Supervision</h1>;

  const d = e.derniere;
  const [classe, titre, texte] = ETATS[d.niveau];
  return (
    <>
      <h1>Supervision</h1>

      <section className={`carte etat ${classe}`}>
        <Jauge sante={d.sante} classe={classe} />
        <div className="etat-texte">
          <div className="etat-titre">{titre}</div>
          {d.silence > 0 ? `Changement de régime : alertes suspendues ${d.silence} s.` : texte}
        </div>
        <div className="etat-droite">
          Simulation : {Math.round(e.position / 60)} / {Math.round(e.total / 60)} min
          {e.ordres_ouverts > 0 && <div className="pastille">{e.ordres_ouverts} ordre(s) à traiter</div>}
        </div>
      </section>

      <section className="grille-5">
        {MESURES.map(([cle, nom, unite]) => (
          <div className="carte" key={cle}>
            <div className="libelle">{nom}</div>
            <div className="chiffre">{d[cle].toFixed(1)} <small>{unite}</small></div>
          </div>
        ))}
        <div className="carte">
          <div className="libelle">Régime</div>
          <div className="chiffre">{d.vitesse} <small>m/s · {CHARGES[d.charge]}</small></div>
        </div>
      </section>

      <section className="carte">
        <div className="entete-carte">
          <h2>Score d'anomalie · 15 dernières minutes</h2>
          <span className="legende"><i className="attention" /> seuil {e.seuil} <i className="danger" /> critique {(2 * e.seuil).toFixed(2)}</span>
        </div>
        <Courbe points={e.courbe} seuil={e.seuil} />
      </section>

      <section className="carte">
        <h2>Dernières alertes</h2>
        <table>
          <thead><tr><th>Début</th><th>Fin</th><th>Niveau</th><th>Ordre de travail</th></tr></thead>
          <tbody>{e.alertes.map((a) => (
            <tr key={a.id}>
              <td>{heure(a.debut)}</td><td>{a.fin ? heure(a.fin) : "en cours"}</td>
              <td><span className={`etiquette ${a.niveau}`}>{a.niveau}</span></td><td>{a.ordre || "—"}</td>
            </tr>
          ))}</tbody>
        </table>
      </section>
    </>
  );
}

// Indice de santé : un anneau rempli de 0 à 100 %
function Jauge({ sante, classe }) {
  const tour = 2 * Math.PI * 34;
  return (
    <svg className={`jauge ${classe}`} viewBox="0 0 84 84">
      <circle cx="42" cy="42" r="34" className="fond" />
      <circle cx="42" cy="42" r="34" className="remplissage" strokeDasharray={tour}
        strokeDashoffset={tour * (1 - sante / 100)} transform="rotate(-90 42 42)" />
      <text x="42" y="46">{sante}</text>
    </svg>
  );
}

// Courbe du score lissé : chaque segment prend la couleur de son niveau
function Courbe({ points, seuil }) {
  const max = Math.max(3 * seuil, ...points.map((p) => p[0]));
  const y = (v) => 200 - (v / max) * 200;
  const debut = 900 - points.length;
  return (
    <svg className="courbe" viewBox="0 0 900 200" preserveAspectRatio="none">
      <line x1="0" x2="900" y1={y(seuil)} y2={y(seuil)} className="seuil attention" />
      <line x1="0" x2="900" y1={y(2 * seuil)} y2={y(2 * seuil)} className="seuil danger" />
      {points.slice(1).map((p, i) => (
        <line key={i} x1={debut + i} x2={debut + i + 1} y1={y(points[i][0])} y2={y(p[0])} className={`trait ${p[1]}`} />
      ))}
    </svg>
  );
}
