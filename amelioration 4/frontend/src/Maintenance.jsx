import { useEffect, useState } from "react";
import { api, heure } from "./api.js";

const ORGANES = ["Moteur", "Roulements", "Courroie", "Tapis et rouleaux", "Capteurs"];
const CAUSES = ["Déséquilibre", "Roulement usé", "Courroie desserrée", "Blocage partiel",
  "Entretien préventif", "Fausse alerte"];

export default function Maintenance({ role }) {
  const [ordres, setOrdres] = useState([]);
  const lire = () => api("/api/ordres").then(setOrdres);
  useEffect(() => { lire(); const m = setInterval(lire, 2000); return () => clearInterval(m); }, []);

  const agir = (chemin, corps) => api(chemin, corps).then(lire).catch((err) => alert(err.message));
  const technicien = role !== "operateur";

  return (
    <>
      <h1>Maintenance</h1>
      <h2>Ordres de travail à traiter</h2>
      <div className="grille-ordres">
        {ordres.filter((o) => o.statut !== "cloture").map((o) => (
          <div key={o.id} className={`carte ordre ${o.origine}`}>
            <div className="entete-carte"><b>{o.numero}</b><span className={`etiquette ${o.statut}`}>{o.statut.replace("_", " ")}</span></div>
            <div className="titre-ordre">{o.titre}</div>
            <p className="aide">{heure(o.cree_le)} · {o.description}</p>

            {technicien && o.statut === "ouvert" &&
              <button className="bouton" onClick={() => agir(`/api/ordres/${o.id}/prendre`, {})}>Prendre en charge</button>}

            {technicien && o.statut === "en_cours" &&
              <form className="formulaire" onSubmit={(e) => {
                e.preventDefault();
                const f = Object.fromEntries(new FormData(e.target));
                agir(`/api/ordres/${o.id}/cloturer`, { ...f, duree_min: +f.duree_min, arret_min: +f.arret_min });
              }}>
                <select name="organe">{ORGANES.map((x) => <option key={x}>{x}</option>)}</select>
                <select name="cause">{CAUSES.map((x) => <option key={x}>{x}</option>)}</select>
                <div className="deux">
                  <input name="duree_min" type="number" min="0" placeholder="Réparation (min)" required />
                  <input name="arret_min" type="number" min="0" placeholder="Arrêt machine (min)" required />
                </div>
                <button className="bouton">Clôturer</button>
              </form>}

            {!technicien && <p className="aide">Traitement réservé au technicien.</p>}
          </div>
        ))}

        <form className="carte formulaire" onSubmit={(e) => {
          e.preventDefault();
          agir("/api/ordres", { titre: e.target.titre.value });
          e.target.reset();
        }}>
          <b>Signaler un problème</b>
          <input name="titre" placeholder="ex. Bruit anormal sur le tapis" required />
          <button className="bouton secondaire">Créer un ordre de travail</button>
        </form>
      </div>

      <h2>Historique des interventions</h2>
      <section className="carte">
        <table>
          <thead><tr><th>Clôturé le</th><th>N°</th><th>Organe</th><th>Cause</th><th>Technicien</th><th>Réparation</th><th>Arrêt</th></tr></thead>
          <tbody>{ordres.filter((o) => o.statut === "cloture").map((o) => (
            <tr key={o.id}><td>{heure(o.cloture_le)}</td><td>{o.numero}</td><td>{o.organe}</td><td>{o.cause}</td>
              <td>{o.technicien}</td><td>{o.duree_min} min</td><td>{o.arret_min} min</td></tr>
          ))}</tbody>
        </table>
      </section>
    </>
  );
}
